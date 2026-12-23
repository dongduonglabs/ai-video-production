#!/usr/bin/env python3
"""Kiểm tra bố cục cho dự án HyperFrames (cách C) — chạy trong video-cook TRƯỚC khi render.

  python3 scripts/layout_qa.py check <hf_dir> [--caption Y0,Y1] [--out report.json]
      Chạy `hyperframes check` với đủ tuỳ chọn bố cục (soi mọi lúc chuyển động, soi giữa TỪNG cảnh xem có
      phần tử thò ra khỏi khung, giữ trống vùng phụ đề, vùng an toàn TikTok cho 9:16),
      lọc báo nhầm lúc chuyển cảnh, in bảng lỗi theo cảnh. Mã thoát 1 nếu còn lỗi phải sửa.

  python3 scripts/layout_qa.py sheet <hf_dir | thư mục clip cảnh> -o sheet.jpg [--caption Y0,Y1] [--per-scene 2]
      Bảng khung hình để NGƯỜI DÙNG duyệt: mỗi cảnh 1–2 khung (giữa và gần cuối cảnh), có nhãn cảnh,
      tô mờ vùng phụ đề (vàng) và vùng bị giao diện ứng dụng che ở 9:16 (đỏ). Cách A: truyền thư mục clip
      từng cảnh (vd. $P/tmp/c16, chứa s01.mp4…) thay cho <hf_dir>. Báo thêm chữ sát mép khung (cách C).

<hf_dir> là thư mục dự án HyperFrames, vd. 06_Projects/<slug>/hf/16x9. Khổ 16:9 / 9:16 tự nhận từ index.html.
Phụ đề (burn-in ở hậu kỳ) mặc định nằm ở dải y = 0.80–0.95 (16:9) và 0.66–0.80 (9:16) của khung; dự án đổi
lề phụ đề thì truyền --caption.
"""
import argparse, glob, json, os, re, shutil, subprocess, sys, tempfile

from ffmpeg_paths import filter_path

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HF = os.path.join(ROOT, ".claude/skills/hyperframes/scripts/plugin-cli.mjs")
FONT = os.path.join(ROOT, "01_Brand/Fonts/Montserrat-ExtraBold.ttf")
NODE_DIRS = [os.path.expanduser("~/.local/opt/nodejs/bin"), "/opt/homebrew/bin", "/usr/local/bin"]

CAPTION = {"16x9": (0.80, 0.95), "9x16": (0.66, 0.80)}
UNSAFE_9x16 = (0.15, 0.80)          # CLAUDE.md: tránh 15% trên, 20% dưới
TRANSIENT_MS = 400                  # bị che/chồng ngắn hơn thế = lúc chuyển cảnh, đổi ô chữ… → bỏ qua
EDGE_S = 0.40                       # phát hiện chỉ nằm trong 0,4 s đầu/cuối cảnh → chuyển cảnh
NOISE = {"duplicate_media_discovery_risk", "canvas_covered", "overlapping_gsap_tweens"}
LABEL = {
    "text_occluded": "chữ bị phần tử khác che",
    "text_overlap": "chữ chồng lên chữ",
    "frame_out_of_frame": "phần tử thò ra ngoài khung",
    "outside_safe_zone": "chữ ngoài vùng an toàn (giao diện ứng dụng che)",
    "caption_zone": "chữ nằm trong vùng phụ đề",
    "text_in_caption_zone": "chữ nằm trong vùng phụ đề",
    "contrast_aa_failure": "chữ thiếu tương phản",
    "text_too_small": "chữ quá nhỏ",
    "text_clipped": "chữ bị cắt",
    "line_unread": "dòng chữ hiện quá ngắn để đọc",
}


def env():
    e = dict(os.environ)
    # Codex và Terminal không tự nạp các biến môi trường của Claude Code.
    with open(os.path.join(ROOT, ".claude/settings.json"), encoding="utf-8") as settings:
        config = json.load(settings)["env"]
    for key in ("HYPERFRAMES_STANDALONE_CLI_VERSION", "HYPERFRAMES_NO_TELEMETRY", "DO_NOT_TRACK"):
        e[key] = config[key]
    if not shutil.which("node", path=e.get("PATH")):          # node không có trong PATH: thử chỗ cài thường gặp
        extra = [d for d in NODE_DIRS if os.path.exists(os.path.join(d, "node"))]
        e["PATH"] = os.pathsep.join(extra + [e.get("PATH", "")])
    return e


def project(hf_dir):
    html = open(os.path.join(hf_dir, "index.html"), encoding="utf-8").read()
    W = int(re.search(r'id="root"[^>]*data-width="(\d+)"', html).group(1))
    H = int(re.search(r'id="root"[^>]*data-height="(\d+)"', html).group(1))
    total = float(re.search(r'id="root"[^>]*data-duration="([\d.]+)"', html).group(1))
    scenes = []
    for tag in re.findall(r"<div[^>]*data-composition-src=[^>]*>", html):
        g = lambda a: re.search(a + r'="([^"]+)"', tag).group(1)
        scenes.append({"id": g("data-composition-id"), "start": float(g("data-start")), "dur": float(g("data-duration"))})
    fmt = "9x16" if H > W else "16x9"
    return {"W": W, "H": H, "total": total, "scenes": scenes, "fmt": fmt}


def basis(folder):
    """Mã nội dung của HTML hoặc các clip cảnh, để biết kết quả còn thuộc bản hiện tại."""
    from pathlib import Path
    from production_fingerprints import digest, sha, visible
    folder = Path(folder)
    if (folder / "index.html").is_file():
        files = [folder / "index.html"]
        for part in ("compositions", "assets"):
            files += visible(folder / part) if (folder / part).is_dir() else []
    else:
        files = sorted(folder.glob("s*.mp4"))
    return digest([[p.relative_to(folder).as_posix(), sha(p)] for p in files])


def scene_at(p, t):
    for s in p["scenes"]:
        if s["start"] - 1e-3 <= t < s["start"] + s["dur"] + 1e-3:
            return s
    return None


def hf(args, cwd):
    return subprocess.run(["node", HF] + args, cwd=cwd, env=env(), capture_output=True, encoding="utf-8")


def parse_json(text):
    i = text.find("{")
    if i < 0:
        raise SystemExit("hyperframes không trả JSON:\n" + text[-2000:])
    return json.JSONDecoder().raw_decode(text[i:])[0]


def findings(d):
    out = []
    def walk(x):
        if isinstance(x, dict):
            if "code" in x and "severity" in x:
                out.append(x)
            for v in x.values():
                walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)
    walk(d)
    return out


def is_transient(p, f):
    times = f.get("times") or ([f["time"]] if f.get("time") is not None else [])
    held = f.get("heldMs")
    if held is not None and held < TRANSIENT_MS and f.get("code") != "frame_out_of_frame":
        return True
    if not times:
        return False
    for t in times:
        s = scene_at(p, t)
        if s is None:
            return False
        if EDGE_S < t - s["start"] < s["dur"] - EDGE_S:
            return False          # có ít nhất một lần nằm giữa cảnh → lỗi thật
    return True


_ALPHA = {}


def alpha_box(path):
    """Khung phần ảnh không trong suốt (x0,y0,x1,y1 theo 0–1) + kích thước ảnh."""
    if path in _ALPHA:
        return _ALPHA[path]
    res = None
    try:
        wh = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=width,height", "-of", "csv=p=0", path],
                            capture_output=True, text=True).stdout.strip().split(",")
        W, H = int(wh[0]), int(wh[1])
        out = subprocess.run(["ffmpeg", "-hide_banner", "-i", path, "-vf",
                              "alphaextract,format=gray,cropdetect=limit=24:round=1:reset=0:skip=0", "-f", "null", "-"],
                             capture_output=True, text=True).stderr
        m = re.findall(r"crop=(\d+):(\d+):(\d+):(\d+)", out)
        if m:
            w, h, x, y = map(int, m[-1])
            res = ((x / W, y / H, (x + w) / W, (y + h) / H), W, H)
        else:
            res = ((0, 0, 1, 1), W, H)
    except Exception:
        pass
    _ALPHA[path] = res
    return res


def img_src(hf_dir, f):
    """Tìm file ảnh của selector kiểu '#s02-dog-tail > img:nth-of-type(1)' hoặc '#s01-bg'."""
    m = re.match(r"#([\w-]+)", f.get("selector", ""))
    if not m or not f.get("sourceFile"):
        return None
    html = open(os.path.join(hf_dir, f["sourceFile"]), encoding="utf-8").read()
    i = html.find(f'id="{m.group(1)}"')
    if i < 0:
        return None
    j = html.rfind("<", 0, i)
    src = re.search(r'<img[^>]*src="([^"]+)"', html[j:j + 3000])
    return os.path.normpath(os.path.join(hf_dir, src.group(1))) if src else None


def judge_out_of_frame(hf_dir, p, f):
    """None = bỏ qua (chỉ viền trong suốt thò ra, hoặc nằm hẳn ngoài khung chờ vào/đã ra);
    ngược lại trả mô tả phần NHÌN THẤY bị cắt."""
    r = f.get("rect")
    if not r:
        return "?"
    L, T, Wd, Ht = r["left"], r["top"], r["width"], r["height"]
    src = img_src(hf_dir, f) if f.get("text") == "img" else None
    ab = alpha_box(src) if src and os.path.exists(src) else None
    if ab:
        (ax0, ay0, ax1, ay1), iw, ih = ab
        sc = min(Wd / iw, Ht / ih)                 # object-fit: contain
        ox, oy = L + (Wd - iw * sc) / 2, T + (Ht - ih * sc) / 2
        x0, y0, x1, y1 = ox + ax0 * iw * sc, oy + ay0 * ih * sc, ox + ax1 * iw * sc, oy + ay1 * ih * sc
    else:
        x0, y0, x1, y1 = L, T, L + Wd, T + Ht
    FW, FH = p["W"], p["H"]
    if x1 <= 0 or y1 <= 0 or x0 >= FW or y0 >= FH:
        return None                               # hoàn toàn ngoài khung: chưa vào / đã ra
    cut = {"trái": -x0, "phải": x1 - FW, "trên": -y0, "dưới": y1 - FH}
    cut = {k: v for k, v in cut.items() if v > 0.01 * (FW if k in ("trái", "phải") else FH)}
    if not cut:
        return None
    area = max(1e-6, (x1 - x0) * (y1 - y0))
    vis = (min(x1, FW) - max(x0, 0)) * (min(y1, FH) - max(y0, 0)) / area
    return f"thấy {vis:.0%}; bị cắt " + ", ".join(f"{k} {v:.0f}px" for k, v in cut.items())


def cmd_check(a):
    if a.out:
        os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    p = project(a.hf_dir)
    source = basis(a.hf_dir)
    y0, y1 = a.caption or CAPTION[p["fmt"]]
    seek = lambda frac: ",".join(f"{(s['start'] + s['dur'] * frac) / p['total']:.4f}" for s in p["scenes"])
    # Lượt A: bố cục, chồng lấn/che chữ (mọi lúc chuyển động), vùng phụ đề, vùng an toàn, thò khung giữa cảnh.
    a_args = ["check", "--json", "--no-cache", "--at-transitions",
              f"--frame-check=severity=error;tol=4;seek={seek(0.5)}",
              f"--caption-zone=x0=0.06;y0={y0};x1=0.94;y1={y1};severity=error",
              "--safe-zone=off" if p["fmt"] == "16x9" else "--safe-zone=tiktok"]
    # Lượt B: thò khung ở ~88% mỗi cảnh (nhân vật đã vào chỗ). check chỉ báo mỗi phần tử một lần mỗi lượt,
    # nên phải tách lượt để lúc "chờ ngoài khung" ở lượt A không che mất lỗi thật.
    b_args = ["check", "--json", "--no-cache", "--no-contrast", "--no-craft",
              f"--frame-check=severity=error;tol=4;seek={seek(0.88)}"]
    print(f"[layout_qa] {a.hf_dir} ({p['fmt']}, {len(p['scenes'])} cảnh, {p['total']:.1f}s) — đang kiểm tra (~1–2 phút)…", flush=True)
    procs = [subprocess.Popen(["node", HF] + x, cwd=a.hf_dir, env=env(), stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, text=True) for x in (a_args, b_args)]
    raw = []
    for pr in procs:
        out, err = pr.communicate()
        d = parse_json(out if "{" in out else err)
        if d.get("error"):
            raise SystemExit(f"hyperframes check lỗi: {d['error']}")
        raw += findings(d)
    keep, skipped, seen = [], 0, set()
    for f in raw:
        code = f.get("code")
        if code in NOISE or f.get("severity") == "info":
            continue
        if code == "rotation_pivot_drift" and re.search(r"-(tail|head|paw)$", f.get("selector", "")):
            continue                            # bộ phận nhân vật xoay quanh khớp — có chủ ý
        if code == "text_over_line" and re.match(r"#s\d+-labs\b", f.get("selector", "")):
            continue                            # nhãn quần đảo và Biển Đông của hf_map — vị trí cố định theo luật bản đồ
        note = None
        if code == "frame_out_of_frame":
            note = judge_out_of_frame(a.hf_dir, p, f)
            if note is None:
                skipped += 1
                continue
        elif is_transient(p, f):
            skipped += 1
            continue
        t = f.get("firstSeen", f.get("time")) or 0
        s = scene_at(p, t)
        key = (code, s["id"] if s else "?", re.sub(r"-(tail|head|body|paw)\b", "", f.get("selector", "")))
        if key in seen:
            continue                            # một nhân vật rig = nhiều mảnh: báo một lần
        seen.add(key)
        keep.append({"severity": f["severity"], "code": code, "label": LABEL.get(code, code),
                     "scene": s["id"] if s else "?", "t": round(t, 2),
                     "local": round(t - s["start"], 2) if s else None,
                     "held_s": round(f.get("heldMs", 0) / 1000, 2) if f.get("heldMs") else None,
                     "selector": f.get("selector"),
                     "who": re.sub(r"-(tail|head|body|paw)$", "", re.sub(r"\s*>.*$", "", f.get("selector", ""))),
                     "text": f.get("text"), "note": note,
                     "message": f.get("message"), "fix": f.get("fixHint")})
    # Soi lại các lỗi "thò ra khung" bằng snapshot: check đôi khi đo lúc GSAP chưa đặt xong vị trí.
    oof = [k for k in keep if k["code"] == "frame_out_of_frame"]
    if oof:
        tmp = tempfile.mkdtemp(prefix="qa-")
        elj = os.path.join(tmp, "el.json")
        hf(["snapshot", "--at", ",".join(f"{k['t']:g}" for k in oof), "--no-end", "--elements", elj, "-o", tmp], a.hf_dir)
        try:
            frames = json.load(open(elj, encoding="utf-8"))["frames"]
        except Exception:
            frames = []
        for k in oof:
            fr = min(frames, key=lambda f: abs(f["time"] - k["t"]), default=None)
            el = next((e for e in (fr or {}).get("elements", []) if e["selector"] == k["selector"]), None)
            sides = k["note"].split("bị cắt ", 1)[-1]
            box = el["box"] if el else None
            touch = box and (("trái" in sides and box[0] < .003) or ("trên" in sides and box[1] < .003)
                             or ("phải" in sides and box[2] > .997) or ("dưới" in sides and box[3] > .997))
            if not touch:
                keep.remove(k)
                skipped += 1
        shutil.rmtree(tmp, ignore_errors=True)
    keep.sort(key=lambda x: (x["severity"] != "error", x["scene"], x["t"]))
    errs = [k for k in keep if k["severity"] == "error"]
    warns = [k for k in keep if k["severity"] != "error"]
    for title, rows in (("LỖI PHẢI SỬA", errs), ("CẢNH BÁO (sửa, hoặc ghi lý do giữ)", warns)):
        print(f"\n{title}: {len(rows)}")
        for k in rows:
            held = f", kéo dài {k['held_s']}s" if k["held_s"] else ""
            txt = f' "{k["text"]}"' if k["text"] and k["text"] != "img" else ""
            extra = f" ({k['note']})" if k["note"] else ""
            print(f"  - {k['scene']} @ {k['local']}s{held}: {k['label']} — {k['who']}{txt}{extra}")
    print(f"\n(bỏ qua {skipped} phát hiện: lúc chuyển cảnh / đổi ô chữ, viền trong suốt của ảnh, nhân vật chờ ngoài khung, đo nhầm không lặp lại khi soi lại)")
    if a.out:
        json.dump({"fmt": p["fmt"], "basis": source, "errors": errs, "warnings": warns, "skipped": skipped},
                  open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    sys.exit(1 if errs else 0)


def clips_project(d):
    """Cách A: thư mục clip từng cảnh (tmp/c16, tmp/c916) gồm s01.mp4, s02.mp4…"""
    clips = sorted(glob.glob(os.path.join(glob.escape(d), "s*.mp4")))
    if not clips:
        raise SystemExit(f"{d}: không có index.html (HyperFrames) cũng không có clip s*.mp4")
    probe = lambda c, e: subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", e,
                                         "-of", "csv=p=0", c], capture_output=True, text=True).stdout.strip()
    W, H = map(int, probe(clips[0], "stream=width,height").split(",")[:2])
    scenes = [{"id": os.path.basename(c)[:-4], "clip": c,
               "dur": float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of",
                                            "csv=p=0", c], capture_output=True, text=True).stdout)} for c in clips]
    return {"W": W, "H": H, "scenes": scenes, "fmt": "9x16" if H > W else "16x9"}


def cards(hf_dir):
    """Đệm (ngang, dọc) px của từng thẻ chữ kt / chip, đọc từ HTML của cảnh."""
    out = {}
    for path in glob.glob(os.path.join(glob.escape(hf_dir), "compositions", "*.html")):
        html = open(path, encoding="utf-8").read()
        rule = {m[1]: m for m in re.finditer(r"#root \.(kt|chip) \{[^}]*?padding: ([\d.]+)em ([\d.]+)em; font-size: ([\d.]+)px", html)}
        for cls, id, style in re.findall(r'<div class="(kt|chip)" id="([^"]+)" style="([^"]*)"', html):
            if cls in rule:
                own = re.search(r"font-size:\s*([\d.]+)px", style)
                size = float(own[1] if own else rule[cls][4])
                out["#" + id] = (float(rule[cls][3]) * size, float(rule[cls][2]) * size)
    return out


def covered(elements, pads, W, H):
    """Cặp (thẻ, chữ) mà nền thẻ này lấn vào chữ của thẻ khác. hyperframes check chỉ soi giữa dòng nên bỏ sót
    chỗ đè lên dấu tiếng Việt ở mép trên."""
    hits = []
    for card in elements:
        if card["selector"] not in pads:
            continue
        px, py = pads[card["selector"]]
        x0, y0, x1, y1 = card["box"]
        box = (x0 - px / W, y0 - py / H, x1 + px / W, y1 + py / H)
        for e in elements:
            if e["kind"] != "text" or not e.get("label") or e["selector"].split(" ")[0] == card["selector"]:
                continue
            u0, v0, u1, v1 = e["box"]
            if min(box[2], u1) - max(box[0], u0) > 2 / W and min(box[3], v1) - max(box[1], v0) > 2 / H:
                hit = (card.get("label") or "", e["label"])
                if hit not in hits and hit[::-1] not in hits:
                    hits.append(hit)
    return hits


def cmd_sheet(a):
    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    is_hf = os.path.exists(os.path.join(a.hf_dir, "index.html"))
    source = basis(a.hf_dir)
    p = project(a.hf_dir) if is_hf else clips_project(a.hf_dir)
    y0, y1 = a.caption or CAPTION[p["fmt"]]
    times, labels, locs = [], [], []
    fracs = (0.5,) if a.per_scene == 1 else (0.45, 0.8)
    numbers = [int(m[1]) if (m := re.fullmatch(r"s(\d+)", s["id"])) else n for n, s in enumerate(p["scenes"], 1)]
    for n, s in zip(numbers, p["scenes"]):
        for fr in fracs:
            if is_hf:
                times.append(round(s["start"] + s["dur"] * fr, 2))
            locs.append((s, round(s["dur"] * fr, 2)))
            labels.append(f"Cảnh {n:02d} · {s['dur'] * fr:.1f}s")
    if a.scenes:
        # Keep original scene IDs and absolute timestamps for focused QA.
        wanted = {int(x) for x in a.scenes.split(",")}
        width = len(fracs)
        if not wanted or not wanted <= set(numbers):
            raise SystemExit("Cảnh ngoài phạm vi.")
        times, labels, locs = [[v for i, v in enumerate(seq) if numbers[i // width] in wanted]
                               for seq in (times, labels, locs)]
    tmp = tempfile.mkdtemp(prefix="sheet-")
    elj = os.path.join(tmp, "elements.json")
    if is_hf:
        r = hf(["snapshot", "--at", ",".join(f"{t:g}" for t in times), "--no-end", "--elements", elj, "-o", tmp], a.hf_dir)
        frames = sorted(glob.glob(os.path.join(glob.escape(tmp), "frame-*.png")))
        if len(frames) != len(labels):
            raise SystemExit(f"snapshot trả {len(frames)}/{len(labels)} khung:\n{(r.stdout + r.stderr)[-1500:]}")
    else:
        frames = []
        for k, (s, t) in enumerate(locs):
            f = os.path.join(tmp, f"frame-{k:02d}.png")
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t}", "-i", s["clip"], "-frames:v", "1", f], check=True)
            frames.append(f)
    near, over = [], []                         # chữ sát mép khung (< 3%): nên chừa lề ≥ 4%; thẻ này đè chữ thẻ kia
    try:
        pads = cards(a.hf_dir) if is_hf else {}
        for fr, lab in zip(json.load(open(elj, encoding="utf-8"))["frames"], labels):
            over += [f'{lab}: "{x[:30]}" và "{y[:30]}"' for x, y in covered(fr["elements"], pads, p["W"], p["H"])]
            for e in fr["elements"]:
                if e["kind"] == "text" and e.get("label"):
                    x0, y0_, x1, y1_ = e["box"]
                    if min(x0, y0_, 1 - x1, 1 - y1_) < 0.03:
                        near.append(f"{lab}: \"{e['label'][:30]}\" ({e['selector']})")
    except Exception:
        pass
    W, H = p["W"], p["H"]
    tw = 480 if p["fmt"] == "16x9" else 270
    th = round(tw * H / W)
    cols = 4 if p["fmt"] == "16x9" else 6
    cols = min(cols, len(frames))
    tiles = []
    for k, (f, lab) in enumerate(zip(frames, labels)):
        o = os.path.join(tmp, f"t{k:02d}.png")
        vf = [f"drawbox=x=0:y=ih*{y0}:w=iw:h=ih*{y1 - y0:.3f}:color=yellow@0.22:t=fill"]
        if p["fmt"] == "9x16":
            vf += [f"drawbox=x=0:y=0:w=iw:h=ih*{UNSAFE_9x16[0]}:color=red@0.18:t=fill",
                   f"drawbox=x=0:y=ih*{UNSAFE_9x16[1]}:w=iw:h=ih*{1 - UNSAFE_9x16[1]:.2f}:color=red@0.18:t=fill"]
        lt = os.path.join(tmp, f"l{k:02d}.txt")
        open(lt, "w", encoding="utf-8").write(lab)
        vf += [f"scale={tw}:{th}", "pad=iw+6:ih+36:3:33:white",
               f"drawtext=fontfile={filter_path(FONT)}:textfile={filter_path(lt)}:x=6:y=7:fontsize=20:fontcolor=0x4A4063"]
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f, "-vf", ",".join(vf), o], check=True)
        tiles.append(o)
    while len(tiles) % cols:
        blank = os.path.join(tmp, f"blank{len(tiles)}.png")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"color=c=white:s={tw + 6}x{th + 36}",
                        "-frames:v", "1", blank], check=True)
        tiles.append(blank)
    inp = []
    for t in tiles:
        inp += ["-i", t]
    lay = "|".join(f"{(k % cols) * (tw + 6)}_{(k // cols) * (th + 36)}" for k in range(len(tiles)))
    subprocess.run(["ffmpeg", "-v", "error", "-y", *inp, "-filter_complex",
                    f"xstack=inputs={len(tiles)}:layout={lay}", "-q:v", "3", a.out], check=True)
    shutil.rmtree(tmp, ignore_errors=True)
    if not a.scenes:
        with open(os.path.splitext(a.out)[0] + ".json", "w", encoding="utf-8") as note:
            json.dump({"basis": source}, note)
    print(f"[layout_qa] bảng khung hình: {a.out} ({len(frames)} khung; vàng = vùng phụ đề"
          + ("; đỏ = vùng giao diện ứng dụng che" if p["fmt"] == "9x16" else "") + ")")
    for n in dict.fromkeys(near):
        print("  ⚠️ chữ sát mép khung —", n)
    for n in dict.fromkeys(over):
        print("  ⚠️ ô chữ đè lên chữ khác —", n)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("check", "sheet"):
        s = sub.add_parser(name)
        s.add_argument("hf_dir")
        s.add_argument("--caption", type=lambda v: tuple(float(x) for x in v.split(",")), help="dải phụ đề y0,y1 (0–1)")
        if name == "check":
            s.add_argument("--out")
        else:
            s.add_argument("-o", "--out", required=True)
            s.add_argument("--scenes", help="Xem riêng cảnh 1,3,5; vẫn cần bảng đầy đủ trước bản cuối")
            s.add_argument("--per-scene", type=int, choices=(1, 2), default=2)
    a = ap.parse_args()
    if a.cmd == "check" and not os.path.exists(os.path.join(a.hf_dir, "index.html")):
        raise SystemExit(f"không thấy {a.hf_dir}/index.html")
    (cmd_check if a.cmd == "check" else cmd_sheet)(a)


if __name__ == "__main__":
    main()
