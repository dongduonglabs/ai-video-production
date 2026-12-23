"""Hậu kỳ cách C: (render HyperFrames) → phụ đề theo mốc từ + nhạc nền + chuẩn âm lượng −14 LUFS.

Cách dùng (từ thư mục gốc bộ công cụ):
    python3 scripts/hf_post.py 06_Projects/<slug> [--render] [--only 16x9|9x16]

  --render  render lại hf/16x9 và hf/9x16 → tmp/joined-<khổ>.mp4 trước (mỗi bản ~1–3 phút)
  --segment NN  xuất clip duyệt của một phân đoạn đã dựng bằng build_hf.py --only … --out tmp/segments/NN
                → tmp/segments/NN-v1-<khổ>.mp4, số phiên bản tự tăng, có phụ đề, không trộn nhạc nền
Nhạc: storyboard frontmatter bgm: (đường dẫn từ gốc bộ công cụ, hoặc none) và bgm_volume: (mặc định 0.12).
Nhạc vào nhẹ 0,5 s, tắt dần 1,5 s cuối. Ghi output/final-<khổ>.mp4 và output/subtitles.srt.
"""
import argparse, glob, os, re, subprocess, sys
from pathlib import Path
import json
import shutil
from production_fingerprints import digest, inside, install, is_shared, music_path, sha, valid, visible, workspace

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HF = os.path.join(ROOT, ".claude/skills/hyperframes/scripts/plugin-cli.mjs")
FONTS = os.path.join(ROOT, "01_Brand/Fonts")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from layout_qa import env  # PATH có node  # noqa: E402
from ffmpeg_paths import filter_path
from make_vo import frontmatter  # noqa: E402


def run(cmd, **kw):
    r = subprocess.run(cmd, **kw)
    if r.returncode:
        raise SystemExit(f"lỗi khi chạy: {' '.join(cmd[:3])}…")


def outdated_images(folder, fmt):
    """Bản sao ảnh trong dự án HyperFrames không còn giống ảnh nguồn của tập."""
    names = []
    for copy in visible(inside(folder, f"hf/{fmt}/assets/img")):
        source = next((p for p in (folder / "assets/images" / (copy.stem + "-fur.png"),
                                   folder / "assets/images" / copy.name) if p.is_file()), None)
        if not source:
            # A shared image counts only when its name is unambiguous.
            shared = [p for pattern in ("*/", "*/*/", "*/*/*/") for p in (Path(ROOT) / "02_Assets").glob(pattern + glob.escape(copy.name))]
            source = shared[0] if len(shared) == 1 else None
        if source and sha(source) != sha(copy):
            names.append(copy.name)
    return names


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("project"); ap.add_argument("--render", action="store_true"); ap.add_argument("--only")
    ap.add_argument("--force", action="store_true", help="Bỏ qua kết quả hậu kỳ đã lưu")
    ap.add_argument("--segment", help="Mã phân đoạn, ví dụ 01")
    a = ap.parse_args()
    folder = Path(a.project).resolve()
    with workspace(folder) as staging:
        (preview_segment if a.segment else process)(a, folder, staging)


def render(project, target, quality):
    # A page with its own 3D layer needs the graphics chip, or every frame takes seconds.
    drawn = 'id="stage"' in (project / "index.html").read_text(encoding="utf-8")
    run(["node", HF, "render", "--quality", quality, *(["--browser-gpu"] if drawn else []), "-o", str(target)],
        cwd=project, env=env())


LEVEL = "loudnorm=I=-14:TP=-1.5:LRA=11"


def level(inputs, sound):
    """Filter that brings this sound to -14 LUFS. Measuring the whole mix first matters:
    in a single pass one loud effect near the start leaves the rest of the film too quiet."""
    log = subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", *inputs, "-filter_complex",
                          f"{sound},{LEVEL}:print_format=json[a]", "-map", "[a]", "-f", "null", "-"],
                         stdout=subprocess.DEVNULL, stderr=subprocess.PIPE).stderr.decode("utf-8", "replace")
    try:
        found = json.loads(log[log.rindex("{"):log.rindex("}") + 1])
        values = {name: float(found[key]) for name, key in (
            ("measured_I", "input_i"), ("measured_TP", "input_tp"), ("measured_LRA", "input_lra"),
            ("measured_thresh", "input_thresh"), ("offset", "target_offset"))}
    except (ValueError, KeyError):
        return LEVEL
    if not all(-99 <= v <= 99 for v in values.values()) or max(values["measured_I"], values["measured_thresh"]) > 0:
        return LEVEL            # a silent film has nothing to measure
    return LEVEL + "".join(f":{name}={value}" for name, value in values.items())


def preview_segment(a, folder, staging):
    if not re.fullmatch(r"[\w-]+", a.segment):
        raise SystemExit("Mã phân đoạn chỉ gồm chữ, số và dấu gạch.")
    base = inside(folder, f"tmp/segments/{a.segment}")
    fmts = [a.only] if a.only else [f for f in ("9x16", "16x9") if (base / f / "index.html").is_file()]
    if not fmts or not all((base / f / "index.html").is_file() for f in fmts) or not (base / "scenes.json").is_file():
        raise SystemExit(f"Chưa dựng phân đoạn {a.segment}. Chạy hf/build_hf.py --only … --out tmp/segments/{a.segment}")
    run([sys.executable, str(Path(ROOT) / "scripts/make_subs.py"), str(base / "scenes.json"), str(staging),
         "Montserrat ExtraBold", "--words", str(inside(folder, "tmp/vo/wb"))], stdout=subprocess.DEVNULL)
    made = [int(m[1]) for p in base.parent.glob("*.mp4") if (m := re.match(re.escape(a.segment) + r"-v(\d+)\b", p.name))]
    version = max(made, default=0) + 1
    for fmt in fmts:
        raw, name = staging / f"raw-{fmt}.mp4", f"{a.segment}-v{version}-{fmt}.mp4"
        render(base / fmt, raw, "standard")
        run(["ffmpeg", "-v", "error", "-y", "-i", str(raw), "-filter_complex",
             f"[0:v]ass={filter_path(str(staging / f'subs-{fmt}.ass'))}:fontsdir={filter_path(FONTS)}[v];"
             f"[0:a]{level(['-i', str(raw)], '[0:a]anull')},aresample=48000[a]", "-map", "[v]", "-map", "[a]", "-c:v", "libx264",
             "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p", "-r", "30", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
             "-movflags", "+faststart", str(staging / name)])
        if not valid(staging / name):
            raise SystemExit(f"Clip {name} bị lỗi.")
        install(folder, [(staging / name, base.parent / name)])
        print(f"tmp/segments/{name} xong")


def process(a, folder, staging):
    P = os.path.abspath(a.project)
    fm = frontmatter(inside(folder, "storyboard.md").read_text(encoding="utf-8-sig"))
    from profile_manager import storyboard_defaults
    defaults = storyboard_defaults(P)
    fm = {**defaults, **fm}
    bgm = fm.get("bgm", "none")
    volume = fm.get("bgm_volume")
    vol = 0.12 if volume in ("", None) else float(volume)
    if bgm and bgm != "none":
        bgm = music_path(folder, bgm)
        bgm = str(inside(Path(ROOT) if is_shared(bgm) else folder, bgm))
        if not os.path.exists(bgm):
            raise SystemExit(f"không thấy nhạc nền {bgm}")
    else:
        bgm = None
    fmts = fm.get("formats") or ["16x9", "9x16"]
    if isinstance(fmts, str):
        fmts = [item.strip().strip("\"'") for item in fmts.strip("[]").split(",")]
    if a.only:
        fmts = [a.only]
    if not fmts or len(fmts) != len(set(fmts)) or any(fmt not in ("16x9", "9x16") for fmt in fmts):
        raise SystemExit("Khổ hình phải là 16x9 hoặc 9x16.")
    cache = inside(folder, "tmp/reuse/post.json")
    try:
        old = json.loads(cache.read_text(encoding="utf-8")) if cache.exists() else {}
        if not isinstance(old, dict):
            old = {}
    except ValueError:
        old = {}
    pairs = []

    def cached(name, key, paths):
        # Bytes previously decoded successfully can be compared without decoding again.
        return (not a.force and all(p.is_file() and p.stat().st_size for p in paths)
                and old.get(name) == [key, [sha(p) for p in paths]])

    def save(name, key, files):
        if not all(valid(src) for src, _ in files):
            raise SystemExit(f"Kết quả {name} không hợp lệ.")
        old[name] = [key, [sha(src) for src, _ in files]]
        pairs.extend(files)

    def tree(directory):
        return [(p.relative_to(directory).as_posix(), sha(inside(folder, p.relative_to(folder).as_posix())))
                for p in visible(directory)]

    kept = []

    def protect():
        """Store the previous finished video before the first replacement of this run."""
        if kept or not any(inside(folder, f"output/final-{f}.mp4").is_file() for f in ("16x9", "9x16")):
            return
        kept.append(True)
        import version_manager
        extra = [p.relative_to(folder).as_posix() for part in ("output", "tmp") for p in (folder / part).glob("*.*")
                 if p.is_file() and (part == "output" or p.name.startswith("joined-"))]
        try:
            saved = version_manager.create(folder, "Trước khi dựng lại bản cuối", trigger="rerender", extra=extra)
            print(f"Đã giữ bản cuối trước đó trong v{saved['id']} ({saved.get('added_bytes', 0) / 1e6:.0f} MB)")
        except (ValueError, OSError) as error:
            print(f"⚠️  Chưa lưu được phiên bản: {error} Bản cũ vẫn được giữ trong tmp/reuse/previous.")

    def keep_metadata():
        metadata = staging / "post.json"
        metadata.write_text(json.dumps(old), encoding="utf-8")
        return metadata, cache

    state_path = inside(folder, "project.state.json")
    if fm.get("status") == "exported" or (state_path.exists() and
            "final" in json.loads(state_path.read_bytes()).get("progress", {}).get("done", [])):
        raise SystemExit("Bản cuối đã duyệt. Giữ nguyên và tạo bản sửa riêng.")
    tracked = inside(folder, "production.manifest.json").exists()
    if a.render:
        for fmt in fmts:
            old_images = outdated_images(folder, fmt)
            if old_images and tracked:
                raise SystemExit(f"Ảnh trong hf/{fmt} khác bản nguồn: {', '.join(old_images)}. Chạy lại hf/build_hf.py.")
            if old_images:
                print(f"⚠️  Ảnh trong hf/{fmt} khác bản nguồn: {', '.join(old_images)}. Kiểm tra trước khi dùng.")
    if tracked:
        from production_reuse import impact, unbuilt
        changed = impact(folder)
        waiting = sorted(k for k in changed if k.startswith(("voice.", "timing.", "image.")))
        if waiting:
            raise SystemExit("Đối chiếu giọng, timing và hình trước khi hậu kỳ: " + ", ".join(waiting) + ".\n"
                             "Nghe và xem lại các mục này. Khi đã đúng, lấy token bằng production_reuse.py inspect rồi ghi nhận bằng\n"
                             f"record {folder.name} --verified --token TOKEN " + " ".join("--node " + k for k in waiting))
        for fmt in fmts if a.render else []:
            waiting = unbuilt(folder, fmt)
            if waiting:
                raise SystemExit(f"Storyboard đã đổi nhưng HTML {fmt} chưa dựng lại: {', '.join(waiting)}. Chạy lại "
                                 "hf/build_hf.py. Nếu HTML vẫn đúng, ghi nhận cảnh đó với --accept-unchanged.")
        if not a.render and any("joined." + fmt in changed for fmt in fmts):
            raise SystemExit("Bản dựng trung gian đã đổi. Kiểm tra trước khi dùng lại.")
    script = Path(ROOT) / "scripts/make_subs.py"
    scenes = inside(folder, "tmp/scenes.json")
    words = inside(folder, "tmp/vo/wb")
    key = digest([sha(script), sha(scenes), [(p.name, sha(inside(words, p.name)))
                  for p in sorted(words.glob("s*.json"))]])
    subtitles = [inside(folder, "tmp/" + name) for name in ("subtitles.srt", "subs-16x9.ass", "subs-9x16.ass")]
    if not cached("subs", key, subtitles):
        run([sys.executable, str(script), str(scenes), str(staging),
             "Montserrat ExtraBold", "--words", str(words)], stdout=subprocess.DEVNULL)
        save("subs", key, [(staging / p.name, p) for p in subtitles])
        subtitles = [staging / p.name for p in subtitles]
    else:
        print("Dùng lại phụ đề")
    for o in fmts:
        joined = inside(folder, f"tmp/joined-{o}.mp4")
        src = joined
        project = inside(folder, "hf/" + o)
        if a.render:
            render_key = digest([tree(project), sha(Path(HF)), "delivery"])
            if not cached("render." + o, render_key, [joined]):
                protect()
                src = staging / joined.name
                render(project, src, "delivery")
                save("render." + o, render_key, [(src, joined)])
                # A finished render is expensive. Keep it even when the other ratio fails.
                pairs.remove((src, joined))
                install(folder, [(src, joined), keep_metadata()])
                src = joined
            else:
                print(f"Dùng lại bản dựng {o}")
        if not src.is_file():
            raise SystemExit(f"Thiếu hoặc lỗi bản dựng {o}")
        ass = subtitles[1 if o == "16x9" else 2]
        target = inside(folder, f"output/final-{o}.mp4")
        post_key = digest([sha(src), sha(ass), sha(Path(bgm)) if bgm else None, vol,
                           sha(Path(__file__)), [sha(f) for f in sorted(Path(FONTS).glob("*.ttf"))]])
        if cached("final." + o, post_key, [target]):
            print(f"Dùng lại {target.name}")
            continue
        protect()
        if not valid(src):
            raise SystemExit(f"Bản dựng {o} bị lỗi")
        src = str(src)
        T = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", src],
                                 capture_output=True, text=True).stdout)
        sub = f"[0:v]ass={filter_path(str(ass))}:fontsdir={filter_path(FONTS)}[v]"
        if bgm:
            sound = (f"[1:a]atrim=0:{T},asetpts=PTS-STARTPTS,volume={vol},afade=t=in:st=0:d=0.5,"
                     f"afade=t=out:st={T - 1.5}:d=1.5,aresample=48000[m];[0:a]aresample=48000[vo];"
                     "[vo][m]amix=inputs=2:duration=first:dropout_transition=0:normalize=0")
            inputs = ["-i", src, "-stream_loop", "-1", "-i", bgm]     # a short track repeats until the film ends
        else:
            sound, inputs = "[0:a]anull", ["-i", src]
        fc = f"{sub};{sound},{level(inputs, sound)},aresample=48000[a]"
        run(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", fc, "-map", "[v]", "-map", "[a]",
             "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p", "-r", "30",
             "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", str(staging / target.name)])
        save("final." + o, post_key, [(staging / target.name, target)])
        print(f"final-{o}.mp4 xong")
    srt = staging / "delivery.srt"
    shutil.copyfile(subtitles[0], srt)
    pairs.append((srt, inside(folder, "output/subtitles.srt")))
    install(folder, pairs + [keep_metadata()])


if __name__ == "__main__":
    try:
        main()
    except ValueError as error:
        raise SystemExit(f"Lỗi hậu kỳ: {error}")
