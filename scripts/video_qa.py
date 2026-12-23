"""Kiểm tra chất lượng video: kỹ thuật, âm thanh, phụ đề, bố cục, tính liên tục. Python 3.9+, FFmpeg.

Kết quả tự động chỉ gồm những gì đo được. Phần cần mắt và tai luôn nằm riêng trong mục manual.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import difflib
import json
import math
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unicodedata

import production_dependencies as dep
import production_fingerprints as fp
import project_state as ps
import version_manager as vm
from ffmpeg_paths import filter_path
from layout_qa import CAPTION, basis as layout_basis
from make_vo import caption_lines, frontmatter, voice_lines
from production_fingerprints import digest, inside, sha
from profile_manager import read_json, storyboard_defaults, write_json

ROOT = ps.ROOT
QA = "tmp/qa"
REPORT = QA + "/report.json"
DECISIONS = QA + "/decisions.json"
CACHE = "tmp/reuse/qa-measures.json"
MEASURES = 1                        # bump when a measurement below changes its meaning
SIZE = {"16x9": (1920, 1080), "9x16": (1080, 1920)}
CLIPS = {"16x9": "c16", "9x16": "c916"}       # scene clips of method A
TARGET_LUFS, WINDOW = -14, .02
GROUPS = {"technical": "Kỹ thuật", "audio": "Âm thanh", "subtitles": "Phụ đề", "layout": "Bố cục",
          "continuity": "Tính liên tục"}
MARKED = re.compile(r"[ăâđêôơưàáảãạằắẳẵặầấẩẫậèéẻẽẹềếểễệìíỉĩịòóỏõọồốổỗộờớởỡợùúủũụừứửữựỳýỷỹỵ]", re.I)
BROKEN = re.compile(r"\ufffd|Ã[\x80-\xbf]|áº|á»|Æ°|\w\?\w")


# ---------- đo ----------
def ffmpeg(*args, timeout=1800):
    """Run a read-only decode. Returns (stdout, log)."""
    result = subprocess.run(["ffmpeg", "-hide_banner", "-nostdin", "-nostats", "-loglevel", "level+info",
                             "-protocol_whitelist", "file,pipe", *map(str, args)],
                            capture_output=True, timeout=timeout)
    log = result.stderr.decode("utf-8", "replace")
    return result.stdout, log + (f"\n[fatal] mã thoát {result.returncode}" if result.returncode else "")


def errors(log):
    lines = [re.sub(r"^.*?\[(?:error|fatal)\]\s*", "", l) for l in log.splitlines()
             if re.search(r"\[(?:error|fatal)\]", l)]
    return list(dict.fromkeys(l[:160] for l in lines))[:5]


def number(text):
    try:
        value = float(text)
        return value if math.isfinite(value) else None
    except (TypeError, ValueError):
        return None


def probe(path):
    result = subprocess.run(["ffprobe", "-v", "error", "-protocol_whitelist", "file", "-of", "json",
                             "-show_format", "-show_streams", str(path)], capture_output=True, timeout=60)
    try:
        data = json.loads(result.stdout or b"{}")
    except ValueError:
        data = {}
    facts = {"duration": number(data.get("format", {}).get("duration")), "size": path.stat().st_size}
    for kind in ("video", "audio"):
        stream = next((s for s in data.get("streams", []) if s.get("codec_type") == kind
                       and not (s.get("disposition") or {}).get("attached_pic")), None)
        if stream:
            facts[kind] = {k: stream.get(k) for k in ("codec_name", "width", "height", "pix_fmt", "r_frame_rate",
                                                      "avg_frame_rate", "sample_aspect_ratio", "sample_rate",
                                                      "channels", "bit_rate", "duration")}
    return facts


def hear(path):
    """Loudness every 0.1 s, peak, clipping and silence."""
    _, log = ffmpeg("-i", path, "-map", "0:a:0", "-af",
                    "ebur128=peak=true,silencedetect=n=-50dB:d=2.5,volumedetect", "-f", "null", "-")
    summary = log.rpartition("Summary:")[2]
    value = lambda pattern: number((re.search(pattern, summary) or [None, None])[1])
    count = int((re.search(r"n_samples: ([1-9]\d*)", log) or [0, 0])[1])
    hot = int((re.search(r"histogram_0db: (\d+)", log) or [0, 0])[1])
    starts = [float(x) for x in re.findall(r"silence_start: (-?[\d.]+)", log)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", log)]
    return dict(integrated=value(r"I:\s+(-?[\d.]+) LUFS"), range=value(r"LRA:\s+(-?[\d.]+) LU"),
                peak=value(r"Peak:\s+(-?[\d.]+) dBFS"), clipped=round(hot / count, 6) if count else 0,
                momentary=[[round(float(t), 1), number(m)] for t, m in
                           re.findall(r"\bt:\s*([\d.]+)\s+TARGET:\S+ LUFS\s+M:\s*(\S+)", log)],
                silence=[[max(0, s), ends[i] if i < len(ends) else None] for i, s in enumerate(starts)],
                errors=errors(log))


def look(path):
    """Black and frozen intervals plus brightness and colour twice a second. The subtitle band is left out."""
    out, log = ffmpeg("-i", path, "-map", "0:v:0", "-vf",
                      "scale=320:-2,blackdetect=d=0.04,crop=iw:floor(ih*0.64/2)*2:0:0,freezedetect=n=0.001:d=3,"
                      "fps=2,signalstats,metadata=print:file=-", "-f", "null", "-")
    samples, now = [], {}
    for line in out.decode("utf-8", "replace").splitlines():
        if line.startswith("frame:"):
            now = {"t": float(line.rpartition("pts_time:")[2])}
        for key in ("YAVG", "UAVG", "VAVG"):
            if line.startswith(f"lavfi.signalstats.{key}="):
                now[key] = float(line.partition("=")[2])
                if key == "VAVG":
                    samples.append([now["t"], round(now["YAVG"], 1), round(now["UAVG"], 1), round(now["VAVG"], 1)])
    starts = [float(x) for x in re.findall(r"freeze_start: ([\d.]+)", log)]
    ends = [float(x) for x in re.findall(r"freeze_end: ([\d.]+)", log)]
    return dict(black=[[float(a), float(b)] for a, b in re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", log)],
                frozen=[[s, ends[i] if i < len(ends) else None] for i, s in enumerate(starts)],
                samples=samples, errors=errors(log))


def envelope(path):
    """Voice level every 20 ms."""
    out, _ = ffmpeg("-i", path, "-map", "0:a:0", "-af",
                    "aresample=8000,aformat=channel_layouts=mono,asetnsamples=160:p=0,astats=metadata=1:reset=1:"
                    "measure_perchannel=none:measure_overall=RMS_level,"
                    "ametadata=print:key=lavfi.astats.Overall.RMS_level:file=-", "-f", "null", "-")
    levels = [number(x) for x in re.findall(r"RMS_level=(\S+)", out.decode("utf-8", "replace"))]
    top = max((x for x in levels if x is not None), default=-90)
    return [round(max((-90 if x is None else x) - top + 35, 0), 1) for x in levels]


def lag(voice, film, start):
    """Best offset in seconds of a voice file inside the film, and how well both envelopes agree."""
    voice = voice[:600]
    origin, best = round(start / WINDOW), (0, 0.0)
    if len(voice) < 10:
        return None
    mean = sum(voice) / len(voice)
    a = [x - mean for x in voice]
    power = sum(x * x for x in a)
    for shift in sorted(range(-60, 61), key=abs):
        at = origin + shift
        part = film[max(at, 0):at + len(a)]
        if at < 0 or len(part) < len(a) * .8:
            continue
        other = sum(part) / len(part)
        b = [x - other for x in part]
        scale = math.sqrt(power * sum(x * x for x in b))
        score = sum(x * y for x, y in zip(a, b)) / scale if scale else 0
        if score > best[1] + 1e-6:
            best = (shift, score)
    return round(best[0] * WINDOW, 2), round(best[1], 2)


def typeset(path, ratio, fonts=()):
    """Draw every subtitle once on black: chosen fonts, missing glyphs and the box each line really covers."""
    text = path.read_text(encoding="utf-8-sig")
    width, height = (960, 540) if ratio == "16x9" else (540, 960)
    lines, count = [], 0
    for line in text.splitlines():
        if line.startswith("Dialogue:"):
            fields = line.split(",", 9)
            clock = lambda s: f"{s // 3600}:{s % 3600 // 60:02}:{s % 60:02}.00"
            fields[1:3] = [clock(count), clock(count + 1)]
            line, count = ",".join(fields), count + 1
        lines.append(line)
    if not count:
        return dict(boxes=[], fonts=[], glyphs=[])
    with tempfile.TemporaryDirectory() as temp:
        copy = Path(temp) / "once.ass"
        copy.write_text("\n".join(lines) + "\n", encoding="utf-8")
        out, log = ffmpeg("-f", "lavfi", "-i", f"color=black:s={width}x{height}:r=1:d={count}", "-vf",
                          f"ass={filter_path(str(copy))}:fontsdir={filter_path(str(ROOT / '01_Brand/Fonts'))},format=gray",
                          "-f", "rawvideo", "-")
    boxes = []
    for n in range(count):
        frame = out[n * width * height:(n + 1) * width * height]
        rows = [y for y in range(height) if max(frame[y * width:(y + 1) * width], default=0) > 60]
        columns = [x for x in range(width) if max(frame[x::width], default=0) > 60] if rows else []
        boxes.append([round(columns[0] / width, 3), round(rows[0] / height, 3), round((columns[-1] + 1) / width, 3),
                      round((rows[-1] + 1) / height, 3)] if rows else None)
    return dict(boxes=boxes, glyphs=sorted(set(re.findall(r"Glyph 0x([0-9A-Fa-f]+) not found", log))),
                fonts=sorted(set(re.findall(r"fontselect: \((.+?), \d+, \d+\) -> (.+?)(?:, -?\d+, .*)?$", log, re.M))))


class Measures:
    """Results keyed by file content, so only changed files are decoded again."""

    def __init__(self, folder):
        self.path = inside(folder, CACHE)
        try:
            data = read_json(self.path)
            self.old = data["items"] if data.get("version") == MEASURES and isinstance(data.get("items"), dict) else {}
        except (OSError, ValueError, KeyError):
            self.old = {}
        self.used, self.stamps = {}, {}

    def stamp(self, path):
        if path not in self.stamps:
            self.stamps[path] = sha(path)
        return self.stamps[path]

    def get(self, kind, path, *args):
        key = digest([kind.__name__, self.stamp(path), *args])
        if key not in self.used:
            self.used[key] = self.old[key] if key in self.old else kind(path, *args)
        return self.used[key]

    def warm(self, jobs):
        """Decode in parallel, then keep only what this episode still uses."""
        for path in {j[1] for j in jobs}:
            self.stamp(path)
        with ThreadPoolExecutor(4) as pool:
            list(pool.map(lambda j: self.get(*j), jobs))

    def save(self):
        write_json(self.path, {"version": MEASURES, "items": {**self.old, **self.used} if len(self.old) < 200 else self.used})


# ---------- hồ sơ tập ----------
def timeline(folder):
    path = inside(folder, "tmp/scenes.json")
    if not path.is_file():
        return []
    rows, start = [], 0.0
    for n, item in enumerate(json.loads(path.read_text(encoding="utf-8")), 1):
        length = float(item["dur"])
        rows.append(dict(id=f"{int(item.get('id', n)):02}", start=round(start, 3), end=round(start + length, 3),
                         offset=float(item.get("vo_offset", 0)), text=item.get("text", ""), caption=item.get("caption", "")))
        start += length
    return rows


def scene_of(scenes, time):
    if time is None:
        return None
    return next((s["id"] for s in scenes if s["start"] - .001 <= time < s["end"]), None)


def voice_file(folder, scene):
    names = [f"tmp/vo/wb/s{scene}.mp3", f"tmp/vo/s{scene}.wav", f"tmp/vo/s{scene}.mp3"]
    return next((p for p in (inside(folder, n) for n in names) if p.is_file()), None)


def captions(path):
    rows = []
    clock = r"(\d+):(\d\d):(\d\d)[,.](\d{3})"
    for block in re.split(r"\n\s*\n", path.read_text(encoding="utf-8-sig").replace("\r\n", "\n").strip()):
        match = re.search(clock + r"\s*-->\s*" + clock + r"[^\n]*(?:\n(.*))?", block, re.S)
        if not match:
            if block.strip():
                rows.append(dict(start=None, end=None, text=block.strip()))
            continue
        value = [int(x) for x in match.groups()[:8]]
        seconds = lambda v: v[0] * 3600 + v[1] * 60 + v[2] + v[3] / 1000
        rows.append(dict(start=seconds(value[:4]), end=seconds(value[4:]), text=(match[9] or "").strip()))
    return rows


def clip_of(folder, part):
    row = vm.rows(dep.read(folder, "segments.md")).get(part)
    match = re.fullmatch(r"v\d+\s+(.+\.mp4)", row[2]) if row else None
    if not match or not inside(folder, match[1]).is_file():
        raise ValueError(f"Chưa có clip của phân đoạn {part} trong segments.md.")
    return match[1], row[2].split()[0]


def fields_of(folder):
    fm = {**storyboard_defaults(folder), **frontmatter(dep.read(folder, "storyboard.md"))}
    ratios = fm.get("formats") or list(SIZE)
    if isinstance(ratios, str):
        ratios = [x.strip(" '\"") for x in ratios.strip("[]").split(",")]
    if not ratios or not set(ratios) <= set(SIZE):
        raise ValueError("Khổ hình phải là 16x9 hoặc 9x16.")
    return fm, ratios


def targets(folder, ratios, stage="auto", segment=None):
    """[{ratio, stage, path}]. The final film when it exists, else the assembled preview."""
    if segment:
        name, version = clip_of(folder, segment)
        facts = probe(inside(folder, name)).get("video") or {}
        ratio = "9x16" if (facts.get("height") or 0) > (facts.get("width") or 0) else "16x9"
        return [dict(ratio=ratio, stage="segment", path=name, segment=segment, version=version)]
    found = []
    for ratio in ratios:
        final, joined = f"output/final-{ratio}.mp4", f"tmp/joined-{ratio}.mp4"
        if stage == "final" or (stage == "auto" and inside(folder, final).is_file()):
            found.append(dict(ratio=ratio, stage="final", path=final))
        else:
            found.append(dict(ratio=ratio, stage="joined", path=joined))
    return found


def scene_marks(folder):
    """One digest per scene over its text, voice, pictures and both layouts."""
    nodes, stamps, keys = dep.graph(folder), {}, {}
    for name, node in nodes.items():
        root = ROOT if node.get("shared") else folder
        found = []
        for item in node["files"]:
            path = inside(root, item)
            if path not in stamps:
                stamps[path] = sha(path) if path.is_file() else None
            found.append(stamps[path])
        keys[name] = digest([node["input"], [keys[d] for d in node["deps"]], found])
    marks = {}
    for name, node in nodes.items():
        if node.get("scene") and not name.startswith("segment."):
            marks.setdefault(node["scene"], []).append(keys[name])
    return {k: digest(v) for k, v in marks.items()}


# ---------- kiểm tra ----------
class Report:
    def __init__(self, scenes):
        self.scenes, self.findings, self.skipped, self.passed = scenes, [], [], []

    def add(self, level, group, code, title, impact, fix, basis, *, ratio=None, time=None, end=None, scene=None,
            file=None, value=None):
        scene = scene or scene_of(self.scenes, time)
        item = dict(level=level, group=group, code=code, title=title, impact=impact, fix=fix, ratio=ratio, scene=scene,
                    time=None if time is None else round(time, 2), end=None if end is None else round(end, 2),
                    file=file, value=value, basis=digest(basis))
        item["key"] = digest([code, ratio, scene, file, None if time is None else round(time)])[:10]
        if item["key"] not in {f["key"] for f in self.findings}:
            self.findings.append(item)

    def skip(self, group, title, reason, ratio=None):
        self.skipped.append(dict(group=group, title=title, reason=reason, ratio=ratio))

    def done(self, group, title, ratio=None):
        self.passed.append(dict(group=group, title=title, ratio=ratio))


def technical(out, item, facts, seen, heard, stamp, fm):
    ratio, path, stage = item["ratio"], item["path"], item["stage"]
    before = len(out.findings)

    def bad(level, code, title, impact, fix, **more):
        out.add(level, "technical", code, title, impact, fix, stamp, ratio=ratio, file=path, **more)

    picture, sound = facts.get("video"), facts.get("audio")
    rebuild = "Dựng lại bản này bằng hf_post.py hoặc lệnh ghép của tập."
    if not picture:
        bad("fail", "no_video", "Thiếu luồng hình", "Không xem được video.", rebuild)
    if not sound:
        bad("fail", "no_audio", "Thiếu luồng tiếng", "Video không có tiếng.", rebuild)
    broken = [*(seen or {}).get("errors", []), *(heard or {}).get("errors", [])]
    if broken:
        bad("fail", "decode", "Lỗi khi giải mã: " + broken[0], "Có thể đứng hình hoặc bị nền tảng từ chối.", rebuild)
    length = facts.get("duration")
    if not length:
        bad("fail", "duration", "Không đọc được thời lượng", "Tệp có thể bị cắt cụt.", rebuild)
    if picture:
        size = (picture["width"], picture["height"])
        wrong = size != SIZE[ratio] if stage == "final" else abs(size[0] / size[1] - SIZE[ratio][0] / SIZE[ratio][1]) > .01
        if wrong:
            bad("fail", "size", f"Kích thước {size[0]}×{size[1]}, cần {SIZE[ratio][0]}×{SIZE[ratio][1]}",
                "Bị viền đen, cắt hoặc mờ khi đăng.", rebuild, value=list(size))
        if picture["sample_aspect_ratio"] not in (None, "1:1", "0:1", "N/A"):
            bad("fail", "pixel_aspect", f"Điểm ảnh không vuông ({picture['sample_aspect_ratio']})", "Hình bị kéo méo.", rebuild)
        if stage == "final":
            top, bottom = (picture["avg_frame_rate"] or "0/1").split("/")
            fps = float(top) / float(bottom) if float(bottom) else 0
            if abs(fps - 30) > .05:
                bad("fail", "fps", f"{fps:.2f} khung/giây, cần 30", "Chuyển động giật và lệch mốc.", rebuild, value=round(fps, 2))
            if picture["codec_name"] != "h264":
                bad("fail", "codec", f"Hình dùng {picture['codec_name']}, cần H.264", "Một số ứng dụng không phát được.", rebuild)
            if picture["pix_fmt"] != "yuv420p":
                bad("fail", "pixel_format", f"Pixel format {picture['pix_fmt']}, cần yuv420p", "Sai màu hoặc không phát được trên điện thoại.", rebuild)
            rate = number(picture["bit_rate"])
            if rate and not 2e5 <= rate <= 25e6:
                bad("warning", "bitrate", f"Bitrate hình {rate / 1e6:.2f} Mb/s", "Thấp có thể gây vỡ hình, cao làm tệp nặng.",
                    "Xem kỹ vùng nhiều chi tiết ở cảnh nhanh.", value=round(rate / 1e6, 2))
    if sound and stage == "final":
        if sound["codec_name"] != "aac" or str(sound["sample_rate"]) != "48000":
            bad("fail", "audio_format", f"Tiếng {sound['codec_name']} {sound['sample_rate']} Hz, cần AAC 48000 Hz",
                "Nền tảng có thể nén lại hoặc từ chối.", rebuild)
    lengths = [number(s["duration"]) for s in (picture, sound) if s and number(s["duration"])]
    if len(lengths) == 2 and abs(lengths[0] - lengths[1]) > .5:
        bad("warning", "stream_length", f"Hình {lengths[0]:.1f}s nhưng tiếng {lengths[1]:.1f}s", "Cuối video mất hình hoặc mất tiếng.",
            "Xem lại giây cuối.", time=min(lengths))
    if length and stage != "segment":
        planned = number(fm.get("total_duration_sec"))
        if planned and abs(length - planned) > 1:
            bad("warning", "planned_length", f"Dài {length:.1f}s, storyboard ghi {planned:g}s", "Lệch với bản đã duyệt.",
                "Cập nhật thời lượng thật trong storyboard hoặc rút lại.", value=round(length, 2))
        if out.scenes and abs(out.scenes[-1]["end"] - length) > .5:
            bad("warning", "scene_length", f"Tổng các cảnh {out.scenes[-1]['end']:.1f}s, video {length:.1f}s",
                "Mốc phụ đề và cảnh có thể không thuộc bản dựng này.", "Dựng lại từ tmp/scenes.json hiện tại.")
        if length > 180:
            bad("warning", "too_long", f"Dài {length:.0f}s, quá 180 giây", "Vượt thời lượng quy ước.", "Rút bớt hoặc xác nhận giữ nguyên.")
    if len(out.findings) == before:
        out.done("technical", "Thông số tệp và giải mã", ratio)


def average(rows):
    levels = [m for _, m in rows if m is not None and m > -50]
    return 10 * math.log10(sum(10 ** (m / 10) for m in levels) / len(levels)) if levels else None


def audio(out, item, heard, stamp, length):
    ratio, path, stage = item["ratio"], item["path"], item["stage"]
    before = len(out.findings)

    def bad(level, code, title, impact, fix, **more):
        out.add(level, "audio", code, title, impact, fix, stamp, ratio=ratio, file=path, **more)

    level = heard["integrated"]
    if level is None or level <= -60:
        bad("fail", "silent", "Video gần như không có tiếng", "Người xem không nghe được gì.", "Kiểm tra giọng và bước ghép.")
        return
    if stage == "final" and abs(level - TARGET_LUFS) > 1:
        bad("warning", "loudness", f"Âm lượng {level:.1f} LUFS, đích {TARGET_LUFS}", "To hoặc nhỏ hơn video khác trên nền tảng.",
            "Chạy lại hậu kỳ để chuẩn hóa.", value=level)
    if heard["clipped"] > .0005:
        bad("fail", "clipping", f"{heard['clipped']:.2%} mẫu âm chạm trần", "Nghe rè, vỡ tiếng.",
            "Giảm âm lượng nguồn rồi ghép lại.", value=heard["clipped"])
    elif heard["peak"] is not None and heard["peak"] > (-1 if stage == "final" else 0):
        bad("warning", "peak", f"Đỉnh {heard['peak']:.1f} dBTP", "Có thể rè sau khi nền tảng nén lại.", "Hạ nhẹ âm lượng ghép.", value=heard["peak"])
    for start, end in heard["silence"]:
        stop = end if end is not None else length
        if stop is not None and stop - start < 2.5:
            continue
        bad("warning", "silence", f"Im lặng {f'{stop - start:.1f}s' if stop else 'tới hết'}", "Dễ tưởng video bị lỗi tiếng.",
            "Nghe lại. Giữ nếu có chủ ý.", time=start, end=stop)
    if stage != "segment":
        means = [(s, average([r for r in heard["momentary"] if s["start"] + .4 <= r[0] < s["end"]])) for s in out.scenes]
        for (a, x), (b, y) in zip(means, means[1:]):
            if x is not None and y is not None and abs(x - y) > 6:
                bad("warning", "level_jump", f"Âm lượng {'tăng' if y > x else 'giảm'} {abs(y - x):.0f} LU giữa cảnh {a['id']} và {b['id']}",
                    "Người nghe phải chỉnh loa giữa chừng.", "Cân lại giọng hai cảnh.", time=b["start"], value=round(y - x, 1))
    if len(out.findings) == before:
        out.done("audio", "Âm lượng, đỉnh và khoảng lặng", ratio)


def sync(out, folder, item, measures, length):
    """Compare each voice file with the film. This measures timing, never what is said."""
    ratio = item["ratio"]
    path = inside(folder, item["path"])
    clean = inside(folder, f"tmp/joined-{ratio}.mp4")
    if item["stage"] == "final" and clean.is_file():
        other = measures.get(probe, clean)
        if other.get("audio") and other.get("duration") and length and abs(other["duration"] - length) < .15:
            path = clean            # voice without music gives a clearer match
    spoken = [(s, voice_file(folder, s["id"])) for s in out.scenes if s["text"].strip()]
    if not spoken or not all(v for _, v in spoken):
        out.skip("audio", "Đồng bộ lời đọc", "Thiếu tmp/scenes.json hoặc tệp giọng từng cảnh. Nghe bằng tai.", ratio)
        return
    film, count = measures.get(envelope, path), 0
    for scene, voice in spoken:
        lead = 0.0
        times = voice.with_suffix(".json")
        if times.is_file():
            points = json.loads(times.read_text(encoding="utf-8"))
            lead = points[0][0] if fp.timing(points) else 0.0
        start = scene["start"] + scene["offset"] - lead
        found = lag(measures.get(envelope, voice), film, start)
        basis = [measures.stamp(path), measures.stamp(voice), scene["start"], scene["offset"]]
        more = dict(ratio=ratio, scene=scene["id"], time=scene["start"], file=item["path"])
        if found is None:
            continue
        shift, score = found
        if score < .6:
            count += 1
            out.add("fail" if score < .3 else "warning", "audio", "voice_mismatch", f"Tiếng ở cảnh {scene['id']} không khớp tệp giọng",
                    "Có thể thiếu lời, dùng giọng cũ hoặc có tiếng động lớn đè lên lời.",
                    "Nghe cảnh này. Lời rõ và đủ thì giữ, sai thì chạy make_vo.py rồi dựng lại.", basis, value=score, **more)
        elif abs(shift) >= .15:
            count += 1
            out.add("fail" if abs(shift) >= .5 else "warning", "audio", "voice_offset",
                    f"Lời cảnh {scene['id']} {'trễ' if shift > 0 else 'sớm'} {abs(shift):.2f}s so với mốc từ",
                    "Phụ đề và chuyển động lệch lời.", "Dựng lại cảnh từ mốc từ hiện tại.", basis, value=shift, **more)
        source = measures.get(hear, voice)
        if source["clipped"] > .0005:
            count += 1
            out.add("warning", "audio", "voice_clipped", f"Tệp giọng cảnh {scene['id']} bị vỡ từ nguồn", "Hạ âm lượng không sửa được.",
                    "Thu hoặc tạo lại giọng cảnh này.", measures.stamp(voice), scene=scene["id"], time=scene["start"],
                    file=voice.relative_to(folder).as_posix(), value=source["clipped"])
    if not count:
        out.done("audio", "Mốc lời đọc trong video", ratio)


def music(out, folder, fm, measures, length, ratio):
    name = fp.music_path(folder, fm.get("bgm", "none"))
    if not name or name == "none":
        return
    path = inside(ROOT if fp.is_shared(name) else folder, name)
    if not path.is_file():
        out.add("fail", "audio", "music_missing", f"Thiếu nhạc nền {name}", "Không dựng lại được âm thanh.", "Bổ sung tệp hoặc đổi bgm.", name, file=name)
        return
    volume = number(fm.get("bgm_volume")) or .12
    track, facts = measures.get(hear, path), measures.get(probe, path)
    clean = inside(folder, f"tmp/joined-{ratio}.mp4")
    if facts.get("duration") and length and facts["duration"] < length - .5:
        out.add("warning", "audio", "music_loop", f"Nhạc dài {facts['duration']:.0f}s, ngắn hơn video", "Nhạc phải lặp lại giữa chừng.",
                "Nghe chỗ nối. Nếu nhạc dừng hẳn ở đây, chạy lại hf_post.py với --force.",
                [measures.stamp(path), round(length)], time=facts["duration"], file=name)
    if not clean.is_file() or track["integrated"] is None:
        out.skip("audio", "Nhạc so với lời", "Cần bản ghép chỉ có lời để đo. Nghe bằng tai.", ratio)
        return
    voice = measures.get(hear, clean)["integrated"]
    if voice is None:
        return
    gap = voice - track["integrated"] - 20 * math.log10(volume)
    if gap < 10:
        out.add("warning", "audio", "music_level", f"Lời chỉ to hơn nhạc {gap:.0f} LU", "Khó nghe rõ lời.", f"Giảm bgm_volume (đang là {volume:g}).",
                [measures.stamp(path), measures.stamp(clean), volume], ratio=ratio, file=name, value=round(gap, 1))
    else:
        out.done("audio", f"Lời to hơn nhạc {gap:.0f} LU", ratio)


def visual(out, item, seen, stamp, length):
    ratio, path = item["ratio"], item["path"]
    before = len(out.findings)
    cuts = [s["start"] for s in out.scenes] + ([length] if length else [])

    def bad(code, title, impact, fix, **more):
        out.add("warning", "continuity", code, title, impact, fix, stamp, ratio=ratio, file=path, **more)

    for start, end in seen["black"]:
        joint = any(start - .1 <= c <= end + .1 for c in cuts)
        if end - start < (.8 if joint or start < .1 else .04):
            continue            # an ordinary fade between scenes
        bad("black", f"Khung đen {end - start:.2f}s", "Trông như lỗi dựng.", "Xem đoạn này. Giữ nếu có chủ ý.", time=start, end=end)
    for start, end in seen["frozen"]:
        stop = end if end is not None else length
        bad("frozen", f"Hình đứng yên {f'{stop - start:.1f}s' if stop else 'tới hết'}", "Người xem dễ lướt qua hoặc tưởng bị treo.",
            "Thêm chuyển động nhẹ hoặc giữ nếu là thẻ chữ.", time=start, end=stop)
    if item["stage"] != "segment":
        tone = []
        for s in out.scenes:
            rows = [r for r in seen["samples"] if s["start"] + .3 <= r[0] < s["end"] - .3]
            tone.append([sum(r[k] for r in rows) / len(rows) for k in (1, 2, 3)] if rows else None)
        for n, (x, y) in enumerate(zip(tone, tone[1:])):
            if x and y and (abs(x[0] - y[0]) > 90 or math.dist(x[1:], y[1:]) > 80):
                bad("colour_jump", f"Màu hoặc độ sáng đổi mạnh giữa cảnh {out.scenes[n]['id']} và {out.scenes[n + 1]['id']}",
                    "Chuyển cảnh có thể gắt.", "Xem điểm nối ở tốc độ thật.", time=out.scenes[n + 1]["start"])
    if len(out.findings) == before:
        out.done("continuity", "Khung đen, đứng hình và màu ở điểm nối", ratio)


def subtitles(out, folder, measures, ratios, length):
    srt = next((p for p in (inside(folder, n) for n in ("output/subtitles.srt", "tmp/subtitles.srt")) if p.is_file()), None)
    if not srt:
        out.skip("subtitles", "Phụ đề", "Chưa có subtitles.srt.")
        return
    name = srt.relative_to(folder).as_posix()
    board = dep.read(folder, "storyboard.md")
    own = caption_lines(board)
    lines = [(f"{int(n):02}", " ".join(own.get(n, t).replace("|", " ").split())) for n, t in voice_lines(board)]
    basis = [measures.stamp(srt), lines, round(length or 0, 1)]
    before = len(out.findings)

    def bad(level, code, title, impact, fix, row=None, **more):
        if row:
            more.update(time=row["start"], end=row["end"])
        out.add(level, "subtitles", code, title, impact, fix, basis, file=name, **more)

    remake = "Chạy lại make_subs.py từ mốc từ hiện tại."
    rows = captions(srt)
    if not rows:
        bad("fail", "empty", "Tệp phụ đề trống", "Không có chữ để đọc.", remake)
    previous = None
    for n, row in enumerate(rows, 1):
        text = row["text"]
        short = text.replace("\n", " ")[:40]
        if row["start"] is None:
            bad("fail", "timecode", f"Dòng {n} sai định dạng mốc: {short}", "Trình phát bỏ qua dòng này.", remake, scene=str(n))
            continue
        if row["end"] <= row["start"]:
            bad("fail", "reversed", f"Mốc ngược: {short}", "Dòng không hiện.", remake, row)
        if previous and row["start"] < previous["end"] - .001:
            bad("fail", "overlap", f"Chồng với dòng trước: {short}", "Hai dòng đè nhau.", remake, row)
        if length and row["end"] > length + .1:
            bad("fail", "past_end", f"Vượt quá cuối video: {short}", "Phụ đề bị cắt.", remake, row)
        if not text:
            bad("fail", "blank", f"Dòng {n} không có chữ", "Có mốc nhưng trống.", remake, row)
            continue
        if BROKEN.search(text):
            bad("fail", "encoding", f"Chữ bị lỗi mã: {short}", "Hiện ký tự lạ.", "Sửa lời đọc trong storyboard rồi tạo lại.", row)
        elif text != unicodedata.normalize("NFC", text):
            bad("warning", "decomposed", f"Dấu tách rời: {short}", "Một số trình phát hiện dấu lệch.", "Chuẩn hóa lời đọc về NFC.", row)
        words = text.split()
        if len(words) >= 4 and not MARKED.search(unicodedata.normalize("NFC", text)):
            bad("warning", "no_marks", f"Có thể thiếu dấu: {short}", "Sai nghĩa tiếng Việt.", "Đọc lại. Bỏ qua nếu là tiếng nước ngoài.", row)
        parts = text.splitlines()
        if max(map(len, parts)) > 42:
            bad("warning", "long_line", f"{max(map(len, parts))} ký tự một dòng: {short}", "Chữ nhỏ hoặc tự xuống dòng.", "Thêm dấu | trong Lời đọc.", row)
        if len(parts) > 2:
            bad("warning", "many_lines", f"{len(parts)} dòng cùng lúc: {short}", "Che hình.", "Tách thành hai mốc.", row)
        span = row["end"] - row["start"]
        if span > 0 and (span < .6 or len(text) / span > 22):
            bad("warning", "too_fast", f"Hiện {span:.1f}s cho {len(text)} ký tự: {short}", "Không kịp đọc.", "Gộp hoặc rút ngắn dòng.", row)
        previous = row
    spoken = [(scene, w) for scene, text in lines for w in text.split()]
    shown = [w for r in rows for w in r["text"].split()]
    plain = lambda w: unicodedata.normalize("NFC", w).lower().strip(".,;:!?…\"'“”()")
    if spoken:
        match = difflib.SequenceMatcher(None, [plain(w) for _, w in spoken], [plain(w) for w in shown], autojunk=False)
        for kind, a, b, c, d in match.get_opcodes():
            if kind == "equal":
                continue
            scene = spoken[min(a, len(spoken) - 1)][0]
            said, seen = " ".join(w for _, w in spoken[a:b])[:60], " ".join(shown[c:d])[:60]
            bad("fail", "text_differs", f"Cảnh {scene}: " + (f"lời đọc “{said}”, phụ đề “{seen}”" if said and seen else
                                                                  f"phụ đề thiếu “{said}”" if said else f"phụ đề thừa “{seen}”"), "Phụ đề thiếu hoặc khác lời.", remake, scene=scene,
                time=next((s["start"] for s in out.scenes if s["id"] == scene), None))
    if len(out.findings) == before:
        out.done("subtitles", f"{len(rows)} dòng: mốc, độ dài và khớp lời")
    for ratio in ratios:
        display(out, folder, measures, ratio, rows)


def display(out, folder, measures, ratio, rows):
    path = inside(folder, f"tmp/subs-{ratio}.ass")
    if not path.is_file():
        out.skip("subtitles", "Font và vị trí phụ đề", f"Chưa có tmp/subs-{ratio}.ass.", ratio)
        return
    drawn = measures.get(typeset, path, ratio, [sha(p) for p in sorted((ROOT / "01_Brand/Fonts").glob("*.[to]tf"))])
    name, before = path.relative_to(folder).as_posix(), len(out.findings)
    plain = lambda s: re.sub(r"[^a-z0-9]", "", s.lower())

    def bad(level, code, title, impact, fix, **more):
        out.add(level, "subtitles", code, title, impact, fix, measures.stamp(path), ratio=ratio, file=name, **more)

    for wanted, chosen in drawn["fonts"]:
        if plain(wanted) not in plain(chosen) and not drawn["glyphs"]:
            bad("fail", "font", f"Font {wanted} bị thay bằng {Path(chosen).name}", "Sai nhận diện, có thể lỗi dấu.", "Dùng đúng tên font có trong 01_Brand/Fonts.")
    if drawn["glyphs"]:
        shown = " ".join(chr(int(g, 16)) for g in drawn["glyphs"][:8])
        bad("fail", "glyph", f"Font thiếu ký tự: {shown}", "Hiện ô trống hoặc font khác.", "Đổi ký tự hoặc font có đủ dấu.")
    if len(drawn["boxes"]) != len(rows):
        bad("warning", "count", f"{len(drawn['boxes'])} dòng trên hình, {len(rows)} dòng trong srt", "Hai bản phụ đề khác nhau.", "Tạo lại phụ đề.")
    size = number((re.search(r"(?m)^Style: [^,]*,[^,]*,([\d.]+)", path.read_text(encoding="utf-8-sig")) or [0, 54])[1]) or 54
    top, bottom = CAPTION[ratio]
    for n, box in enumerate(drawn["boxes"]):
        row = rows[n] if len(drawn["boxes"]) == len(rows) else {}
        more = dict(time=row.get("start"), end=row.get("end"))
        text = row.get("text", f"dòng {n + 1}").replace("\n", " ")[:40]
        if not box:
            bad("fail", "invisible", f"Không hiện trên hình: {text}", "Người xem không thấy.", "Kiểm tra kiểu chữ trong tệp .ass.", **more)
        elif min(box[0], 1 - box[2], box[1], 1 - box[3]) < .02:
            bad("fail", "cut", f"Chạm mép khung: {text}", "Chữ bị cắt.", "Ngắt dòng bằng dấu |.", **more)
        elif (box[3] - box[1]) * SIZE[ratio][1] > 2.75 * size:
            bad("warning", "wrapped", f"Tự xuống quá 2 dòng: {text}", "Che hình.", "Ngắt dòng bằng dấu |.", **more)
        elif box[1] < top - .02 or box[3] > bottom + .02:
            bad("warning", "outside_band", f"Ngoài vùng phụ đề: {text}", "Có thể đè chữ hoặc bị giao diện che.", "Xem cảnh này ở khổ " + ratio + ".", **more)
    if len(out.findings) == before:
        out.done("subtitles", "Font, dấu và vị trí khi hiện trên hình", ratio)


def run_layout(folder, ratio):
    result = subprocess.run([sys.executable, "-B", str(Path(__file__).with_name("layout_qa.py")), "check",
                             str(inside(folder, "hf/" + ratio)), "--out", str(inside(folder, f"{QA}/layout-{ratio}.json"))],
                            capture_output=True, text=True, encoding="utf-8", errors="replace")
    return (result.stderr or result.stdout).strip()[-200:]


def layout(out, folder, fm, ratio, run=False):
    """Findings of layout_qa.py. Old or missing results never count as a pass."""
    source = inside(folder, "hf/" + ratio)
    path = inside(folder, f"{QA}/layout-{ratio}.json")
    if (source / "index.html").is_file():
        now, note = layout_basis(source), ""

        def load():
            try:
                data = read_json(path)
                return data if data.get("basis") == now and isinstance(data.get("errors"), list) else None
            except (OSError, ValueError):
                return None
        data = load()
        if not data and run:
            path.parent.mkdir(parents=True, exist_ok=True)
            note = run_layout(folder, ratio)
            data = load()
        if not data:
            out.skip("layout", "Chữ, nhân vật và vùng an toàn", ("Không chạy được layout_qa.py: " + note) if note else
                     "Chưa kiểm tra bản HTML hiện tại. Chạy lại với --layout.", ratio)
        else:
            for level, rows in (("fail", data["errors"]), ("warning", data.get("warnings", []))):
                for row in rows:
                    digits = re.search(r"\d+", str(row.get("scene")))
                    out.add(level, "layout", row["code"] + ":" + str(row.get("who")), " ".join(str(x) for x in (row["label"] + ":", row.get("text") and f"“{row['text'][:40]}”" or row.get("who"), row.get("note")) if x),
                            "Khó đọc hoặc mất hình.", row.get("fix") or "Sửa bố cục cảnh rồi dựng lại HTML.", now, ratio=ratio,
                            time=row.get("t"), scene=f"{int(digits[0]):02}" if digits else None, file=f"hf/{ratio}")
            if not data["errors"] and not data.get("warnings"):
                out.done("layout", "Chữ, nhân vật và vùng an toàn", ratio)
    else:
        # Scene clips cannot be measured. The contact sheet is judged by a person, see by_eye.
        source = inside(folder, "tmp/" + CLIPS[ratio])
    sheet = inside(folder, f"{QA}/sheet-{ratio}.jpg")
    if not sheet.is_file():
        out.skip("layout", "Contact sheet", f"Chưa có {QA}/sheet-{ratio}.jpg.", ratio)
    elif not (source / "index.html").is_file() and not any(source.glob("s*.mp4")):
        out.skip("layout", "Contact sheet", "Không còn clip cảnh để biết ảnh thuộc bản nào.", ratio)
    else:
        try:
            fresh = read_json(sheet.with_suffix(".json")).get("basis") == layout_basis(source)
        except (OSError, ValueError):
            fresh = False
        if not fresh:
            out.skip("layout", "Contact sheet", "Ảnh không thuộc bản dựng hiện tại hoặc chưa rõ nguồn. Tạo lại.", ratio)


def continuity(out, folder, ratios, stage):
    from asset_manager import episode_warnings
    from hf_post import outdated_images
    from production_reuse import MANIFEST, impact
    before = len(out.findings)
    for text in episode_warnings(folder):
        missing = text.startswith("Thiếu tệp")
        out.add("fail" if missing else "warning", "continuity", "asset:" + digest(text)[:8], text,
                "Không dựng lại được cảnh." if missing else "Rủi ro khi phát hành.",
                "Dùng video-assets để tìm hoặc bổ sung." if missing else "Đối chiếu nguồn và giấy phép.", text)
    for ratio in ratios:
        old = outdated_images(folder, ratio)
        if old:
            out.add("fail", "continuity", "old_images", f"Ảnh trong bản dựng khác bản nguồn: {', '.join(old)}", "Video dùng ảnh cũ.",
                    "Chạy lại hf/build_hf.py rồi render khổ này.", old, ratio=ratio, file=f"hf/{ratio}")
    if inside(folder, MANIFEST).is_file():
        changed = {k: v for k, v in impact(folder).items() if not k.startswith(("doc.", "asset."))}
        if changed:
            out.add("warning", "continuity", "changed_inputs", "Đầu vào đã đổi sau lần ghi nhận: " + ", ".join(sorted(changed)[:8])
                    + (f" và {len(changed) - 8} mục khác" if len(changed) > 8 else ""), "Video có thể chưa theo bản mới nhất.",
                    "Xem video-reuse để biết phần cần dựng lại.", changed)
    ledger = dep.read(folder, "segments.md")
    if ledger and stage != "segment":
        latest = vm.rows(ledger)
        waiting = sorted({k for k, row in latest.items() if not row[5].lower().startswith("đã duyệt")}
                         | (set(dep.ranges(dep.read(folder, "storyboard.md"))) - set(latest)))
        if waiting:
            out.add("warning", "continuity", "segments", "Phân đoạn chưa duyệt bản mới nhất: " + ", ".join(waiting), "Bản ghép có thể dùng clip chưa duyệt.",
                    "Duyệt hoặc ghép lại đúng phiên bản.", [latest.get(k) for k in waiting])
    if len(out.findings) == before:
        out.done("continuity", "Tài nguyên và phiên bản clip")


def pictures(out, folder, ratios, measures):
    for ratio, name, size in (("16x9", "output/thumbnail-16x9.jpg", (1280, 720)), ("9x16", "output/cover-9x16.jpg", (1080, 1920))):
        if ratio not in ratios:
            continue
        path = inside(folder, name)
        if not path.is_file():
            out.add("warning", "technical", "cover_missing", f"Chưa có {name}", "Thiếu ảnh khi đăng.", "Tạo theo mục Thumbnail của storyboard.", name, ratio=ratio, file=name)
            continue
        facts = measures.get(probe, path).get("video") or {}
        if (facts.get("width"), facts.get("height")) != size:
            out.add("fail", "technical", "cover_size", f"{name} cần {size[0]}×{size[1]}", "Ảnh bị cắt hoặc mờ.", "Tạo lại đúng kích thước.",
                    measures.stamp(path), ratio=ratio, file=name)


def by_eye(scenes, fm, stage, changed):
    """What a person has to judge. It is listed on every report and never marked as passed."""
    rows = []

    def ask(what, look_for, times=()):
        rows.append(dict(title=what, look_for=look_for, times=[dict(scene=s, time=t) for s, t in times]))

    spots = [(s["id"], s["start"]) for s in scenes if changed is None or s["id"] in changed]
    joints = [(b["id"], max(0, round(b["start"] - 1, 2))) for a, b in zip(scenes, scenes[1:])
              if changed is None or {a["id"], b["id"]} & changed]
    ask("Phát âm và cảm xúc giọng đọc", "Tên riêng, con số, ngắt nghỉ, giọng hợp nội dung.", [s for s in spots if any(x["id"] == s[0] and x["text"] for x in scenes)])
    if any(x["caption"] for x in scenes):
        ask("Phụ đề khác lời đọc", "Cùng ý với lời. Lời đã đổi thì sửa lại dòng Phụ đề.", [s for s in spots if any(x["id"] == s[0] and x["caption"] for x in scenes)])
    ask("Nhân vật và hình ảnh", "Giống ảnh chuẩn, đúng màu lông, trang phục, đủ tay chân, không biến dạng.", spots)
    ask("Chuyển động", "Mượt, đúng lúc với lời, không giật ở tốc độ thật.", spots)
    ask("Điểm nối", "Xem một giây mỗi bên: hướng nhìn, ánh sáng, tiếng.", joints)
    ask("Contact sheet hai khổ", "Nhân vật trọn khung, chữ không bị che, vùng phụ đề và vùng an toàn trống.")
    ask("Chữ trên hình", "Ngắt dòng theo nghĩa, không tách cụm từ, không đè mặt, kịp đọc.", spots)
    if str(fm.get("bgm", "none")) not in ("none", ""):
        ask("Nhạc nền", "Hợp cảm xúc, không át lời, chỗ lặp và kết nhạc êm.")
    if stage == "final":
        ask("Thumbnail và ảnh bìa", "Đọc được ở cỡ nhỏ, đúng nội dung.")
    return rows


# ---------- báo cáo ----------
def load_decisions(folder):
    path = inside(folder, DECISIONS)
    if not path.is_file():
        return {"version": 1, "accepted": {}, "seen": None}
    data = read_json(path)
    if data.get("version") != 1 or not isinstance(data.get("accepted"), dict):
        raise ValueError("decisions.json không hợp lệ. Giữ tệp để đối chiếu rồi đổi tên.")
    return data


def verdict(findings, skipped):
    left = {f["level"] for f in findings if not f.get("accepted")}
    return "fail" if "fail" in left else "warning" if left or skipped else "pass"


def check(folder, stage="auto", segment=None, run=False):
    """Measure, compare and write tmp/qa/report.json. Nothing outside tmp/qa is touched."""
    if inside(folder, "tmp/reuse/write.lock").exists():
        raise ValueError("Tập đang được dựng. Kiểm tra lại khi lệnh dựng xong.")
    if not dep.read(folder, "storyboard.md"):
        raise ValueError("Tập chưa có storyboard.md.")
    fm, ratios = fields_of(folder)
    chosen = targets(folder, ratios, stage, segment)
    scenes = [] if segment else timeline(folder)
    decisions, out, measures = load_decisions(folder), Report(scenes), Measures(folder)
    ready = [t for t in chosen if inside(folder, t["path"]).is_file() and inside(folder, t["path"]).stat().st_size]
    for item in chosen:
        if item in ready:
            continue
        if item["stage"] == "final" or any(t["stage"] == "final" for t in ready):
            out.add("fail", "technical", "missing", f"Thiếu {item['path']}", "Chưa có bản để giao.", "Dựng khổ này.", item["path"],
                    ratio=item["ratio"], file=item["path"])
        else:
            out.skip("technical", "Video", f"Chưa có {item['path']}.", item["ratio"])
    paths = {t["path"]: inside(folder, t["path"]) for t in ready}
    measures.warm([(kind, p) for p in paths.values() for kind in (probe, hear, look)])
    length = None
    for item in ready:
        path = paths[item["path"]]
        facts, stamp = measures.get(probe, path), measures.stamp(path)
        heard = measures.get(hear, path) if facts.get("audio") else None
        seen = measures.get(look, path) if facts.get("video") else None
        length = facts.get("duration") or length
        technical(out, item, facts, seen, heard, stamp, fm)
        if heard:
            audio(out, item, heard, stamp, facts.get("duration"))
        if seen:
            visual(out, item, seen, stamp, facts.get("duration"))
        if not segment and heard:
            sync(out, folder, item, measures, facts.get("duration"))
            music(out, folder, fm, measures, facts.get("duration"), item["ratio"])
    now = {t["stage"] for t in ready}
    if not segment:
        subtitles(out, folder, measures, ratios, length)
        for ratio in ratios:
            layout(out, folder, fm, ratio, run)
        continuity(out, folder, ratios, stage)
        if "final" in now:
            pictures(out, folder, ratios, measures)
    marks = scene_marks(folder)
    seen = (decisions["seen"] or {}).get("scenes")
    changed = None if seen is None else {k for k in marks if seen.get(k) != marks[k]}
    for item in out.findings:
        kept = decisions["accepted"].get(item["key"])
        if kept and kept["basis"] == item["basis"]:
            item["accepted"] = kept["reason"]
    order = {"fail": 0, "warning": 1}
    out.findings.sort(key=lambda f: (bool(f.get("accepted")), order[f["level"]], f["time"] if f["time"] is not None else -1))
    open_ = [f for f in out.findings if not f.get("accepted")]
    watched = {p: measures.stamp(v) for p, v in paths.items()}
    for name in ("output/subtitles.srt", "storyboard.md", "tmp/scenes.json", *[f"tmp/subs-{r}.ass" for r in ratios]):
        if not segment and inside(folder, name).is_file():
            watched[name] = sha(inside(folder, name))
    report = dict(schema_version=1, slug=folder.name, time=datetime.now(timezone.utc).isoformat(),
                  stage="segment" if segment else "final" if "final" in now else "joined", targets=ready,
                  verdict=verdict(out.findings, out.skipped),
                  counts=dict(fail=sum(f["level"] == "fail" for f in open_), warning=sum(f["level"] == "warning" for f in open_),
                              accepted=len(out.findings) - len(open_), not_checked=len(out.skipped), passed=len(out.passed)),
                  findings=out.findings, not_checked=out.skipped, passed=out.passed,
                  manual=by_eye(scenes, fm, "final" if "final" in now else "joined", changed) if scenes else [],
                  recheck=dict(basis="cả video" if changed is None else "từ lần xem gần nhất",
                               scenes=sorted(marks if changed is None else changed)),
                  scenes=[{k: s[k] for k in ("id", "start", "end")} for s in scenes], inputs=watched)
    measures.save()
    write_json(inside(folder, f"{QA}/segment-{segment}.json" if segment else REPORT), report)
    return report


def last(folder, segment=None):
    """The saved report, with everything that changed since it was made."""
    path = inside(folder, f"{QA}/segment-{segment}.json" if segment else REPORT)
    if not path.is_file():
        raise ValueError("Chưa có báo cáo. Chạy check trước.")
    data = read_json(path)
    if data.get("schema_version") != 1 or data.get("slug") != folder.name or not isinstance(data.get("inputs"), dict):
        raise ValueError("Báo cáo không hợp lệ. Chạy lại check.")
    data["outdated"] = [n for n, stamp in data["inputs"].items()
                        if not inside(folder, n).is_file() or sha(inside(folder, n)) != stamp]
    if data["outdated"]:
        data["verdict"] = "outdated"
    return data


def accept(folder, key, reason, segment=None):
    """Keep the person's decision for one finding, valid only while its files stay the same."""
    ps.safe(reason)
    if not reason.strip():
        raise ValueError("Ghi lý do chấp nhận.")
    report = last(folder, segment)
    if report["outdated"]:
        raise ValueError("Tệp đã đổi sau báo cáo. Chạy lại check.")
    item = next((f for f in report["findings"] if f["key"] == key), None)
    if not item:
        raise ValueError("Không có mã lỗi này trong báo cáo.")
    data = load_decisions(folder)
    data["accepted"][key] = dict(reason=reason, basis=item["basis"], title=item["title"], level=item["level"],
                                 time=datetime.now(timezone.utc).isoformat())
    write_json(inside(folder, DECISIONS), data)
    item["accepted"] = reason
    report.pop("outdated")
    left = [f for f in report["findings"] if not f.get("accepted")]
    report["counts"].update({k: sum(f["level"] == k for f in left) for k in ("fail", "warning")},
                            accepted=len(report["findings"]) - len(left))
    report["verdict"] = verdict(report["findings"], report["not_checked"])
    write_json(inside(folder, f"{QA}/segment-{segment}.json" if segment else REPORT), report)
    return dict(accepted=key, title=item["title"], verdict=report["verdict"])


def seen(folder, note=""):
    """Remember which scenes the person has watched, so the next list only names changed ones."""
    ps.safe(note)
    if last(folder)["outdated"]:
        raise ValueError("Tệp đã đổi sau báo cáo. Chạy lại check rồi xem bản mới.")
    data = load_decisions(folder)
    data["seen"] = dict(time=datetime.now(timezone.utc).isoformat(), note=note, scenes=scene_marks(folder))
    write_json(inside(folder, DECISIONS), data)
    return dict(seen=sorted(data["seen"]["scenes"]))


def stamp(time):
    return "" if time is None else f"{int(time // 60)}:{time % 60:04.1f}"


def show(report):
    names = {"pass": "PASS", "warning": "WARNING", "fail": "FAIL", "outdated": "ĐÃ CŨ, CẦN KIỂM TRA LẠI"}
    count = report["counts"]
    print(f"{report['slug']} · {report['stage']} · {names[report['verdict']]}")
    print(f"Fail {count['fail']} · Warning {count['warning']} · Đã chấp nhận {count['accepted']} · "
          f"Chưa kiểm tra {count['not_checked']} · Đạt {count['passed']}")
    for f in report["findings"]:
        place = " ".join(x for x in (f["ratio"], f"cảnh {f['scene']}" if f["scene"] else "", stamp(f["time"])) if x)
        label = "ĐÃ CHẤP NHẬN" if f.get("accepted") else f["level"].upper()
        print(f"\n[{label}] {GROUPS[f['group']]} · {f['title']}  ({f['key']})")
        print(f"  Vị trí: {place or f['file'] or 'toàn tập'}\n  Ảnh hưởng: {f['impact']}\n  Xử lý: {f.get('accepted') or f['fix']}")
    if report["not_checked"]:
        print("\nCHƯA KIỂM TRA (không tính là đạt)")
        for s in report["not_checked"]:
            print(f"  - {GROUPS[s['group']]} {s['ratio'] or ''}: {s['title']}. {s['reason']}")
    if report["manual"]:
        print("\nCẦN XEM VÀ NGHE (máy không đánh giá được)")
        for m in report["manual"]:
            places = ", ".join(f"{t['scene']} ({stamp(t['time'])})" for t in m["times"][:12])
            print(f"  - {m['title']}: {m['look_for']}" + (f" Cảnh {places}" if places else ""))


def main():
    if sys.platform == "win32":
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("check", "report", "accept", "seen"):
        sub = commands.add_parser(name)
        sub.add_argument("slug")
        if name != "seen":
            sub.add_argument("--segment", type=lambda s: s if s.isdigit() else parser.error("Mã phân đoạn là số."))
            sub.add_argument("--json", action="store_true")
        if name == "check":
            sub.add_argument("--stage", choices=("auto", "joined", "final"), default="auto")
            sub.add_argument("--layout", action="store_true", help="Chạy layout_qa.py khi kết quả cũ hoặc thiếu (cách C)")
        if name == "accept":
            sub.add_argument("key")
            sub.add_argument("--reason", required=True)
        if name == "seen":
            sub.add_argument("--note", default="")
    a = parser.parse_args()
    folder = ps.folder_for(a.slug)
    if a.command in ("accept", "seen"):
        result = accept(folder, a.key, a.reason, a.segment) if a.command == "accept" else seen(folder, a.note)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    report = check(folder, a.stage, a.segment, a.layout) if a.command == "check" else last(folder, a.segment)
    if a.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        show(report)
    return int(report["verdict"] in ("fail", "outdated"))


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, OSError, KeyError, TypeError, subprocess.TimeoutExpired) as error:
        sys.exit(f"Lỗi kiểm tra: {error}")
