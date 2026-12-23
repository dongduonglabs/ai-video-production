"""Bộ dựng HyperFrames dùng chung (cách C) — mỗi dự án chỉ còn viết các hàm cảnh.

Dự án mới: chép scripts/hf_scenes_template.py thành 06_Projects/<slug>/hf/build_hf.py, viết các hàm cảnh, rồi
chạy từ thư mục dự án:   python3 hf/build_hf.py
Dựng riêng một phân đoạn:   python3 hf/build_hf.py --only 1,2 --out tmp/segments/01   (không đụng tới hf/)

Luồng dữ liệu (đều trong thư mục dự án):
  tmp/vo/lines.txt, tmp/vo/wb/sNN.mp3 + sNN.json   ← scripts/make_vo.py (giọng đọc + mốc từng từ)
  hf/16x9/, hf/9x16/  (index.html, compositions/sNN.html, assets/vo/sNN.wav, assets/img/*.png)
  tmp/scenes.json                                   → scripts/make_subs.py --words, scripts/hf_post.py

Một hàm cảnh:  def s01(o, s) -> (html, js, C)
  o  khổ hình (o.W, o.H, o.V = dọc, o.pick(giá_trị_16x9, giá_trị_9x16))
  s  dữ liệu cảnh (s["dur"], s["words"]…);  cue(s, "cụm từ") = giây bắt đầu đọc cụm đó trong cảnh
  C  dict mốc thời gian đưa sang JS;  js dùng biến W, H, D (thời lượng cảnh), C và tl (gsap timeline)
Lớp ảnh:  lay(o, id, file, x, b, s)  — tâm x %, đáy b %, cỡ s % chiều cao khung; file = tên ảnh không đuôi.
Nhân vật cử động:  puppet(...) — như lay(), dùng rig.json trong 02_Assets/Characters/<tên>/ (đầu, đuôi, chân;
  ảnh <file>-blink / -mouth / -open ghép vùng mắt / miệng). JS: wig, rot, hold, blink (xem HELPERS).
Mã riêng của một lớp: C["ten"] = {"script": ("đường/dẫn/từ/gốc.js", "tên-trong-dự-án.js"), …}, chép và nạp một lần cho cả phim.
Tiếng động: C["sfx"] = {"file": "ten.wav", "at": giây, "volume": 0.65}, tìm trong assets/audio/ của tập rồi thư viện chung.
Lớp 3D hoặc canvas dưới mọi cảnh: configure(stage={"script": "assets/3d/canh.js", "files": [...], "data": {...}}).
  Tệp mô-đun vẽ lên <canvas id="stage"> theo sự kiện hf-seek và đọc window.__stage = {W, H, scenes: [[giây, "01"]…], words, data}.
Bản đồ Việt Nam (hành trình, dòng thời gian): scripts/hf_map.py — from hf_map import *.
Ảnh được tự chép vào hf/<khổ>/assets/img/ khi còn thiếu, tìm lần lượt ở:
  assets/images/<file>-fur.png, assets/images/<file>.png, 02_Assets/Characters/*/<file>.png, 02_Assets/*/<file>.png
"""
import argparse, glob, json, math, os, re, shutil, subprocess, unicodedata, wave

KIT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# ---------- cấu hình (dự án gọi configure() để đổi) ----------
VO_OFF = 0.05          # giọng bắt đầu sau 0,05 s kể từ đầu cảnh
TAIL = 0.7             # nghỉ sau câu cuối của mỗi cảnh
TAIL_LAST = 1.8        # cảnh cuối (CTA) giữ thêm
TAILS = {}             # nghỉ thêm của riêng từng cảnh, theo storyboard: {số cảnh: giây}
STAGE = {}
LINES_FILE = "tmp/vo/lines.txt"
THEME = {"ink": "#4A4063", "accent": "#D9668F", "card": "#FFF9F4", "bg": "#FFF9F4"}   # pastel-dreamy
FORMAT = {"h": {"kt_top": 54, "kt_fs": 84, "chip_fs": 42}, "v": {"kt_top": 307, "kt_fs": 80, "chip_fs": 42}}
GSAP_SRC = "https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"
RIG_ON = True
SC, TOTAL = [], 0.0
WHOLE = []            # mọi cảnh của tập khi chỉ dựng một phân đoạn


def configure(**kw):
    """configure(theme={...}, vo_off=, tail=, tail_last=, tails={1: 2.9}, stage={...}, lines=, fmt_h={...}, fmt_v={...}, rig=)"""
    global VO_OFF, TAIL, TAIL_LAST, LINES_FILE, RIG_ON
    if "tails" in kw: TAILS.clear(); TAILS.update(kw["tails"])
    if "stage" in kw: STAGE.clear(); STAGE.update(kw["stage"] or {})
    if "theme" in kw: THEME.update(kw["theme"])
    if "fmt_h" in kw: FORMAT["h"].update(kw["fmt_h"])
    if "fmt_v" in kw: FORMAT["v"].update(kw["fmt_v"])
    VO_OFF = kw.get("vo_off", VO_OFF); TAIL = kw.get("tail", TAIL); TAIL_LAST = kw.get("tail_last", TAIL_LAST)
    LINES_FILE = kw.get("lines", LINES_FILE); RIG_ON = kw.get("rig", RIG_ON)


def _rgb(hexc):
    h = hexc.lstrip("#"); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def norm(s):
    s = unicodedata.normalize("NFC", s.lower())
    return re.sub(r"[^\w ]", "", s).strip()


# ---------- giọng đọc + mốc từ ----------
def load_scenes():
    """Đọc tmp/vo/wb/sNN.json (+ lines.txt) → SC (start, dur, words, text), TOTAL."""
    global TOTAL
    files = sorted(glob.glob("tmp/vo/wb/s[0-9][0-9].json"))
    if not files:
        raise SystemExit("chưa có tmp/vo/wb/sNN.json — chạy scripts/make_vo.py trước")
    raw = open(LINES_FILE, encoding="utf-8").read().splitlines()
    ids = _scene_order(raw, files)
    files = [f"tmp/vo/wb/s{i:02d}.json" for i in ids]
    if not set(TAILS) <= set(ids) or any(extra < 0 for extra in TAILS.values()):
        raise SystemExit("tails chỉ nhận số giây từ 0 trở lên cho cảnh có trong storyboard.")
    SC.clear()
    from make_vo import caption_lines
    captions = {}
    if os.path.exists("storyboard.md"):
        with open("storyboard.md", encoding="utf-8") as handle:
            captions = caption_lines(handle.read())
    for k, (i, f) in enumerate(zip(ids, files)):
        words = json.load(open(f, encoding="utf-8"))
        se = words[-1][0] + words[-1][1]
        last = k == len(files) - 1
        dur = round(VO_OFF + se + (TAIL_LAST if last else TAIL) + TAILS.get(i, 0), 3)
        line = raw[k] if k < len(raw) else ""
        _check_spoken(i, line)
        SC.append({"i": i, "words": words, "se": se, "dur": dur, "text": " ".join(line.replace("|", " ").split()),
                   "breaks": line if "|" in line else "", "caption": captions.get(i, "")})
    _place()
    return SC


def _place():
    global TOTAL
    t = 0.0
    for s in SC:
        s["start"] = round(t, 3); t += s["dur"]
    TOTAL = round(t, 3)


def _scene_order(raw, files):
    """Mã cảnh theo storyboard. Tập cũ chưa có order.json thì theo tên tệp giọng."""
    order_file = "tmp/vo/order.json"
    found = [int(os.path.basename(f)[1:3]) for f in files]
    if LINES_FILE != "tmp/vo/lines.txt" or not os.path.exists(order_file):
        if len(raw) != len(found):
            raise SystemExit(f"{len(found)} tệp giọng nhưng lines.txt có {len(raw)} dòng — chạy lại scripts/make_vo.py")
        return found
    with open(order_file, encoding="utf-8") as handle:
        ids = json.load(handle)
    from make_vo import voice_lines
    if os.path.exists("storyboard.md"):
        with open("storyboard.md", encoding="utf-8") as handle:
            if voice_lines(handle.read()) != list(zip(ids, raw)):
                raise SystemExit("Lời đọc hoặc thứ tự cảnh đã đổi — chạy lại scripts/make_vo.py")
    if len(ids) != len(raw) or not set(ids) <= set(found):
        raise SystemExit("Thiếu giọng của cảnh trong storyboard — chạy lại scripts/make_vo.py")
    return ids


def _check_spoken(i, line):
    """sNN.txt ghi giọng|tốc độ|lời đã đọc. Dừng khi tệp giọng thuộc lời khác."""
    path = f"tmp/vo/wb/s{i:02d}.txt"
    if os.path.exists(path):
        with open(path, encoding="utf-8") as handle:
            spoken = handle.read().split("|", 2)[-1]
        if spoken.split() != line.replace("|", " ").split():
            raise SystemExit(f"Giọng cảnh {i} không khớp lời đọc — chạy lại scripts/make_vo.py")


def cue(s, phrase, nth=0):
    """Thời điểm (tính từ đầu cảnh) giọng bắt đầu đọc `phrase`."""
    toks = [norm(w[2]) for w in s["words"]]
    target = norm(phrase)
    hits = []
    for k in range(len(toks)):
        joined = ""
        for j in range(k, len(toks)):
            joined = (joined + " " + toks[j]).strip()
            if joined.startswith(target) or target.startswith(joined) and joined == target:
                hits.append(k); break
            if not target.startswith(joined):
                break
    if len(hits) <= nth:
        raise SystemExit(f"cue không thấy: cảnh {s['i']} '{phrase}' trong {toks}")
    return round(VO_OFF + s["words"][hits[nth]][0], 3)


# ---------- ảnh: tự chép vào hf/<khổ>/assets/img/ ----------
def _find_image(name):
    for p in (f"assets/images/{name}-fur.png", f"assets/images/{name}.png"):
        if os.path.exists(p):
            return p
    hits = []
    for pat in (f"02_Assets/Characters/*/{name}.png", f"02_Assets/*/{name}.png", f"02_Assets/*/*/{name}.png",
                f"02_Assets/*/*/*/{name}.png"):
        hits += [p for p in sorted(glob.glob(os.path.join(KIT_ROOT, pat))) if p not in hits]
    if len(hits) > 1 and name not in _AMBIGUOUS:
        _AMBIGUOUS.add(name)
        print(f"⚠️  '{name}' có ở nhiều nơi trong 02_Assets, đang dùng {os.path.relpath(hits[0], KIT_ROOT)}. "
              f"Chép bản cần dùng vào assets/images/ của tập nếu chưa đúng.")
    if hits:
        return hits[0]
    return None


def check_cutout(icon):
    """Kiểm tra ảnh PNG trong suốt dùng làm mô hình hoặc sticker riêng của tập."""
    with icon.open("rb") as stream:
        if stream.read(8) != b"\x89PNG\r\n\x1a\n":
            raise ValueError(f"{icon} cần là ảnh PNG nền trong.")
    alpha = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(icon), "-frames:v", "1", "-vf",
         "format=rgba,alphaextract,scale=128:128:flags=area", "-f", "rawvideo", "-pix_fmt", "gray", "-"],
        capture_output=True,
    )
    if alpha.returncode or not alpha.stdout or min(alpha.stdout) == 255 or max(alpha.stdout) == 0:
        raise ValueError(f"{icon} cần có cả phần nền trong suốt và nội dung nhìn thấy được.")


def stage(name, newer=False):
    """Chép ảnh nguồn vào hai khổ, chép lại khi nội dung nguồn đã đổi. newer giữ để tương thích mã cũ."""
    from pathlib import Path
    from production_fingerprints import sha
    src = _find_image(name)
    ok = False
    for d in ("hf/16x9", "hf/9x16"):
        dst = f"{d}/assets/img/{name}.png"
        if os.path.exists(dst) and not (src and sha(Path(dst)) != sha(Path(src))):
            ok = True; continue
        if src:
            os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copyfile(src, dst); ok = True
    if not ok and name not in _MISSING and not re.search(r"-(blink|mouth|open)$", name):
        _MISSING.add(name)
        print(f"⚠️  thiếu ảnh '{name}': đặt vào assets/images/{name}.png (hoặc 02_Assets/…)")
    return ok


_MISSING, _AMBIGUOUS = set(), set()


# ---------- HTML helpers ----------
class O:
    def __init__(self, k):
        self.k = k; self.V = k == "v"
        self.W, self.H = (1080, 1920) if self.V else (1920, 1080)
        f = FORMAT[k]
        self.kt_top, self.kt_fs, self.chip_fs = f["kt_top"], f["kt_fs"], f["chip_fs"]

    def pick(self, h, v):
        return v if self.V else h


def px(v):
    return f"{v:.1f}px"


def bg(o, id, file, cls="bgimg"):
    """Ảnh nền toàn khung; dùng bản riêng <file>-16x9 / <file>-9x16 nếu có."""
    name = f"{file}-{'9x16' if o.V else '16x9'}"
    if not stage(name):
        name = file; stage(name)
    return f'<img class="{cls}" id="{id}" src="assets/img/{name}.png" alt="">'


def lay(o, id, file, x, b, s, z=10, inner="", style=""):
    stage(file)
    S = s * o.H / 100; left = x * o.W / 100 - S / 2; bottom = b * o.H / 100
    return (f'<div class="lay" id="{id}" style="left:{px(left)};bottom:{px(bottom)};width:{px(S)};height:{px(S)};z-index:{z};{style}">'
            f'<div class="in" id="{id}-i"><img src="assets/img/{file}.png" alt="">{inner}</div></div>')


def center_of(o, x, b, s, fy=0.5):
    """tâm (px, tính từ trên) của lớp [x,b,s]; fy = phần chiều cao tính từ đáy lớp."""
    S = s * o.H / 100
    return x * o.W / 100, o.H - (b * o.H / 100 + S * fy)


def anc(o, id, x, y, inner, cls="chip", z=30, align="center", style=""):
    jc = {"center": "center", "left": "flex-start", "right": "flex-end"}[align]
    return (f'<div class="anc" style="left:{px(x * o.W / 100)};top:{px(y * o.H / 100)};justify-content:{jc};z-index:{z}">'
            f'<div class="{cls}" id="{id}" style="{style}">{inner}</div></div>')


def kt(o, id, html, z=40, style="", top=None):
    top = o.kt_top if top is None else top
    return (f'<div class="ktw" style="top:{px(top)};z-index:{z}"><div class="kt" id="{id}" style="{style}">{html}</div></div>')


def veil(id, color, z=90):
    return f'<div class="veil" id="{id}" style="background:{color};z-index:{z}"></div>'


def glow(o, id, cx, cy, wpct, z=5, color="255,220,130", a=0.75):
    S = wpct * o.W / 100
    return (f'<div class="glow" id="{id}" style="left:{px(cx - S / 2)};top:{px(cy - S / 2)};width:{px(S)};height:{px(S)};z-index:{z}">'
            f'<div class="in" id="{id}-i" style="background:radial-gradient(circle, rgba({color},{a}) 0%, rgba({color},0) 68%)"></div></div>')


STAR = '<svg viewBox="-10 -10 20 20"><path d="M0-10 Q1.6-1.6 10 0 Q1.6 1.6 0 10 Q-1.6 1.6 -10 0 Q-1.6-1.6 0-10Z" fill="{c}"/></svg>'


def sparkles(o, pre, pts, color=None, z=35):
    color = color or THEME["card"]
    out = []
    for n, (cx, cy, size) in enumerate(pts):
        out.append(f'<div class="spk" id="{pre}{n}" style="left:{px(cx - size / 2)};top:{px(cy - size / 2)};width:{px(size)};height:{px(size)};z-index:{z}">'
                   + STAR.format(c=color) + '</div>')
    return "".join(out)


def bokeh(o, pre, n, seed, color="255,255,255", z=2):
    import random
    r = random.Random(seed); out = []
    for k in range(n):
        S = r.uniform(0.05, 0.16) * min(o.W, o.H); x = r.uniform(0, o.W) - S / 2; y = r.uniform(0, o.H) - S / 2
        a = r.uniform(0.25, 0.5)
        out.append(f'<div class="bk" id="{pre}{k}" style="left:{px(x)};top:{px(y)};width:{px(S)};height:{px(S)};z-index:{z};'
                   f'background:radial-gradient(circle, rgba({color},{a:.2f}) 0%, rgba({color},{a / 3:.2f}) 55%, rgba({color},0) 70%)"></div>')
    return "".join(out)


# ---------- nhân vật cử động (mức 1 tách bộ phận, mức 2 ghép mắt / miệng) ----------
def _load_rigs():
    rigs, faces = {}, {}
    # Nhân vật riêng nằm trong _personal/<tên>/, đọc sau nên được ưu tiên.
    found = [f for place in ("*", "_personal/*")
             for f in sorted(glob.glob(os.path.join(KIT_ROOT, "02_Assets/Characters", place, "rig.json")))]
    for f in found:
        with open(f, encoding="utf-8") as handle:
            d = json.load(handle)
        for file, parts in d.get("rigs", {}).items():
            rigs[file] = [(p["name"], [tuple(q) for q in p["poly"]], tuple(p["pivot"]), p.get("layer", "front")) for p in parts]
        for file, vs in d.get("faces", {}).items():
            faces[file] = {v: [tuple(e) for e in ells] for v, ells in vs.items()}
    return rigs, faces


RIGS, FACES = _load_rigs()      # dự án có thể RIGS.update({...}) / FACES.update({...}) để thử toạ độ mới


def _variant_ready(file, v):   # noqa: thiếu biến thể thì im lặng bỏ qua
    """Ảnh biến thể <file>-<v> có thì chép vào hai dự án HyperFrames; chưa có thì bỏ qua lớp đó."""
    return stage(f"{file}-{v}", newer=True)


def _face_layers(id, file, S):
    out = ""
    for v, ells in FACES.get(file, {}).items():
        if not _variant_ready(file, v):
            continue
        m = ", ".join(f"radial-gradient(ellipse {rx * S / 100:.1f}px {ry * S / 100:.1f}px at {cx * S / 100:.1f}px {cy * S / 100:.1f}px, #000 55%, transparent 100%)"
                      for cx, cy, rx, ry in ells)
        out += (f'<div class="fx" id="{id}-{v}" style="opacity:0;-webkit-mask-image:{m};mask-image:{m}">'
                f'<img src="assets/img/{file}-{v}.png" alt=""></div>')
    return out


def _poly_path(pts, S, grow=1.0):
    cx = sum(x for x, _ in pts) / len(pts); cy = sum(y for _, y in pts) / len(pts)
    q = [((cx + (x - cx) * grow) * S / 100, (cy + (y - cy) * grow) * S / 100) for x, y in pts]
    return "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in q) + " Z"


def puppet(o, id, file, x, b, s, z=10, inner=""):
    """Như lay(), nhưng ảnh có rig được tách thành thân + bộ phận xoay được (#id-tail, #id-head, #id-paw)."""
    if not RIG_ON or file not in RIGS:
        return lay(o, id, file, x, b, s, z=z)
    stage(file)
    S = s * o.H / 100; left = x * o.W / 100 - S / 2; bottom = b * o.H / 100
    img = f'<img src="assets/img/{file}.png" alt="">'
    parts = RIGS[file]
    holes = " ".join(_poly_path(pts, S) for _, pts, _, _ in parts)
    body = f'<div class="pp" id="{id}-body" style="clip-path:path(evenodd, \'M0 0 L{S:.1f} 0 L{S:.1f} {S:.1f} L0 {S:.1f} Z {holes}\')">{img}</div>'

    def part(name, pts, piv):
        extra = _face_layers(id, file, S) if name == "head" else ""
        return (f'<div class="pp" id="{id}-{name}" data-pivot="{piv[0]}% {piv[1]}%" '
                f'style="clip-path:path(\'{_poly_path(pts, S, 1.06)}\')">{img}{extra}</div>')
    # Mọi bộ phận nằm SAU thân (thân đục lỗ đúng chỗ bộ phận): mép cắt luôn bị thân che,
    # lỗ chỉ để lộ chính bộ phận (đã phóng 6%) -> không lộ nền, không viền tóc.
    under = "".join(part(n, pts, piv) for n, pts, piv, _ in parts)
    return (f'<div class="lay" id="{id}" style="left:{px(left)};bottom:{px(bottom)};width:{px(S)};height:{px(S)};z-index:{z}">'
            f'<div class="in rig" id="{id}-i">{under}{body}{inner}</div></div>')


CSS = """
@font-face { font-family: "MontEB"; src: url("assets/fonts/Montserrat-ExtraBold.ttf") format("truetype"); }
#root { position: absolute; inset: 0; overflow: hidden; font-family: "MontEB", sans-serif; color: %(INK)s; }
#root .full { position: absolute; left: 0; top: 0; width: 100%%; height: 100%%; }
#root .bgimg { position: absolute; left: 0; top: 0; width: 100%%; height: 100%%; object-fit: cover; }
#root .lay { position: absolute; }
#root .in { position: absolute; left: 0; top: 0; width: 100%%; height: 100%%; }
#root .pp { position: absolute; left: 0; top: 0; width: 100%%; height: 100%%; }
#root .lay img { width: 100%%; height: 100%%; object-fit: contain; filter: drop-shadow(0 %(SH)dpx %(SB)dpx rgba(%(SHC)s,.22)); }
#root .rig { filter: drop-shadow(0 %(SH)dpx %(SB)dpx rgba(%(SHC)s,.22)); }
#root .lay .pp img { filter: none; }
#root .fx { position: absolute; left: 0; top: 0; width: 100%%; height: 100%%; -webkit-mask-repeat: no-repeat; mask-repeat: no-repeat; }
#root .anc { position: absolute; width: 0; height: 0; display: flex; align-items: center; }
#root .chip { white-space: nowrap; background: rgba(%(CARD)s,.92); border-radius: 18px; padding: .18em .55em; font-size: %(CF)dpx; line-height: 1.15; text-align: center; }
#root .chip small { font-size: .62em; }
#root .ktw { position: absolute; left: 0; right: 0; display: flex; justify-content: center; }
#root .kt { background: rgba(%(CARD)s,.93); border-radius: 36px; padding: .42em .85em; font-size: %(KF)dpx; line-height: 1.15; text-align: center; %(KTX)s }
#root .kt b, #root .chip b { color: %(ACC)s; font-weight: inherit; }
#root .kt span, #root .cta span { display: inline-block; }
#root .veil { position: absolute; left: 0; top: 0; width: 100%%; height: 100%%; opacity: 0; }
#root .glow, #root .spk, #root .bk { position: absolute; }
#root .spk svg { width: 100%%; height: 100%%; display: block; }
#root .bk { border-radius: 50%%; }
#root svg.ov { position: absolute; left: 0; top: 0; width: 100%%; height: 100%%; overflow: visible; }
"""


def css(o):
    return CSS % {"INK": THEME["ink"], "ACC": THEME["accent"], "SH": 14 if not o.V else 12, "SB": 12, "CF": o.chip_fs,
                  "KF": o.kt_fs, "SHC": ",".join(map(str, _rgb(THEME["ink"]))), "CARD": ",".join(map(str, _rgb(THEME["card"]))),
                  "KTX": "max-width: 840px; white-space: normal;" if o.V else "white-space: nowrap;"}


# Hàm JS dùng trong mọi cảnh (W, H, D, C, tl có sẵn):
#   sparkle(tl,"#pre",n,t)  lấp lánh;  drift(tl,"#pre",n,D) đốm trôi;  swap(tl,a,b,w,t) đổi ô chữ a→b, nảy w
#   wig(tl,sel,độ,chu_kỳ,t0,t1) lắc quanh khớp;  rot(tl,sel,độ,t,d) xoay tới góc;  hold(tl,sel,t0,t1) hiện lớp mắt/miệng
#   blink(tl,sel,[t…]) chớp mắt;  drawPath(tl,"#path","#đầu_mũi_tên",t,d) vẽ đường
HELPERS = """
function sparkle(tl,pre,n,t){for(let k=0;k<n;k++){tl.fromTo(pre+k,{scale:0,rotation:0,opacity:0},{keyframes:[{scale:1.1,rotation:45,opacity:1,duration:.25,ease:"back.out(2)"},{scale:0,rotation:90,opacity:0,duration:.35,ease:"power2.in"}]},t+k*.09);}}
function drift(tl,pre,n,D){for(let k=0;k<n;k++){tl.fromTo(pre+k,{x:0,y:0},{x:(k%2?1:-1)*W*0.02*(1+k%3),y:-H*0.03*(1+k%2),duration:D,ease:"none"},0);}}
function swap(tl,a,b,w,t){tl.to(a,{opacity:0,duration:.14,ease:"none"},t);tl.fromTo(b,{opacity:0},{opacity:1,duration:.14,ease:"none"},t);tl.fromTo(w,{scale:.6},{scale:1,duration:.4,ease:"back.out(2.5)"},t);}
function wig(tl,sel,amp,per,t0,t1){const el=document.querySelector(sel);if(!el)return;const o=el.dataset.pivot;const n=Math.max(1,Math.floor((t1-t0)/per));tl.fromTo(sel,{rotation:-amp,transformOrigin:o},{rotation:amp,transformOrigin:o,duration:per,ease:"sine.inOut",yoyo:true,repeat:n-1},t0);tl.to(sel,{rotation:0,duration:.2,ease:"sine.out"},t0+n*per);}
function rot(tl,sel,deg,t,d){const el=document.querySelector(sel);if(!el)return;tl.to(sel,{rotation:deg,transformOrigin:el.dataset.pivot,duration:d,ease:"back.out(2)"},t);}
function hold(tl,sel,t0,t1){if(!document.querySelector(sel))return;tl.fromTo(sel,{opacity:0},{opacity:1,duration:.04,ease:"none"},t0);tl.to(sel,{opacity:0,duration:.06,ease:"none"},t1);}
function blink(tl,sel,ts){if(!document.querySelector(sel))return;for(const t of ts){if(t>D-.35)continue;tl.fromTo(sel,{opacity:0},{opacity:1,duration:.03,ease:"none"},t);tl.to(sel,{opacity:0,duration:.04,ease:"none"},t+.12);}}
function drawPath(tl,p,h,t,d){const el=document.querySelector(p);const L=el.getTotalLength();tl.fromTo(el,{strokeDasharray:L,strokeDashoffset:L},{strokeDashoffset:0,duration:d,ease:"power2.out"},t);tl.fromTo(h,{opacity:0},{opacity:1,duration:.12},t+d-.08);}
"""


# ---------- ghi dự án HyperFrames ----------
def _ensure_project(d, o):
    """Dự án HF chưa có thì tạo khung tối thiểu (font, thư mục); có rồi thì giữ nguyên."""
    os.makedirs(f"{d}/compositions", exist_ok=True); os.makedirs(f"{d}/assets/vo", exist_ok=True)
    os.makedirs(f"{d}/assets/img", exist_ok=True); os.makedirs(f"{d}/assets/fonts", exist_ok=True)
    font = f"{d}/assets/fonts/Montserrat-ExtraBold.ttf"
    if not os.path.exists(font):
        shutil.copyfile(os.path.join(KIT_ROOT, "01_Brand/Fonts/Montserrat-ExtraBold.ttf"), font)


def _sfx_clip(d, sid, s, effect):
    """Một hiệu ứng WAV của tập hoặc từ thư viện chung, định thời theo mốc trong cảnh."""
    name, at, volume = effect["file"], effect["at"], effect.get("volume", .65)
    if not re.fullmatch(r"[a-zA-Z0-9_-]+\.wav", name) or not 0 <= at < s["dur"] or not 0 < volume <= 1:
        raise ValueError(f"{sid}: kiểm tra lại tên WAV, mốc và âm lượng hiệu ứng.")
    shared = os.path.join(KIT_ROOT, "03_Audio", "SoundEffects")
    places = [os.path.join(p, name) for p in ("assets/audio", shared, os.path.join(shared, "_personal"))]
    src = next((p for p in places if os.path.exists(p)), None)
    if not src:
        raise SystemExit(f"{sid}: không thấy {name} trong assets/audio/ và 03_Audio/SoundEffects/.")
    with wave.open(src, "rb") as audio:
        length = min(audio.getnframes() / audio.getframerate(), s["dur"] - at)
    os.makedirs(f"{d}/assets/sfx", exist_ok=True)
    shutil.copyfile(src, f"{d}/assets/sfx/{name}")
    return (f'      <audio id="sfx-{sid}" class="clip" src="assets/sfx/{name}" '
            f'data-start="{round(s["start"] + at, 3)}" data-duration="{round(length, 3)}" '
            'data-track-index="3" data-volume="' + str(volume) + '"></audio>')


def _stage_layer(d, o):
    """Lớp vẽ chung nằm dưới mọi cảnh. Trả (canvas, script)."""
    if not STAGE:
        return "", ""
    from pathlib import Path
    from production_fingerprints import inside
    os.makedirs(f"{d}/assets/stage", exist_ok=True)
    for name in [STAGE["script"], *STAGE.get("files", [])]:
        src = inside(Path.cwd().resolve(), name)
        if not src.is_file():
            raise SystemExit(f"Thiếu tệp của lớp nền: {name}")
        shutil.copyfile(src, f"{d}/assets/stage/{src.name}")
    data = {"W": o.W, "H": o.H, "scenes": [[s["start"], f"{s['i']:02d}"] for s in SC], "data": STAGE.get("data", {}),
            "words": {f"{s['i']:02d}": s["words"] for s in WHOLE or SC}, "ends": {f"{s['i']:02d}": s["dur"] for s in WHOLE or SC}, "voice": VO_OFF}
    blob = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    return (f'      <canvas id="stage" width="{o.W}" height="{o.H}" style="position:absolute;left:0;top:0"></canvas>\n',
            f'    <script>window.__stage = {blob};</script>\n'
            f'    <script type="module" src="assets/stage/{os.path.basename(STAGE["script"])}"></script>\n')


def _stage_voice(sid, wav, vd):
    from pathlib import Path
    from production_fingerprints import digest, sha, valid, workspace, install
    folder = Path.cwd().resolve()
    target = folder / wav
    audio = folder / f"tmp/vo/wb/{sid}.mp3"
    key = digest([sha(audio), vd, sha(Path(__file__))])
    where = [p for p in Path(wav).parts[:-3] if p != "hf"]          # khổ hình, kèm thư mục phân đoạn nếu có
    stamp = folder / "tmp/reuse" / ("-".join(where + [sid]) + ".sha256")
    if stamp.exists() and valid(target) and stamp.read_text() == key + sha(target):
        return
    with workspace(folder) as temp:
        result = temp / target.name
        subprocess.run(["ffmpeg", "-v", "error", "-i", str(audio), "-t", str(vd),
                        "-af", "afade=t=out:st=%.3f:d=0.15" % (vd - 0.15),
                        "-ar", "48000", "-ac", "2", str(result)], check=True)
        if not valid(result):
            raise ValueError(f"Không đọc được giọng {sid}.")
        proof = temp / stamp.name
        proof.write_text(key + sha(result))
        install(folder, [(result, target), (proof, stamp)])


def build(k, scenes, folder="hf"):
    o = O(k); d = f"{folder}/{'16x9' if k == 'h' else '9x16'}"
    _ensure_project(d, o)
    if len(scenes) != len(SC):
        raise SystemExit(f"{len(scenes)} hàm cảnh nhưng có {len(SC)} file giọng đọc")
    hosts, audios = [], []
    scripts = {}
    for s, fn in zip(SC, scenes):
        sid = f"s{s['i']:02d}"
        named = re.fullmatch(r"s(\d+)", getattr(fn, "__name__", ""))
        if named and int(named[1]) != s["i"] and os.path.exists("tmp/vo/order.json"):
            raise SystemExit(f"Hàm {fn.__name__} đang đứng ở vị trí cảnh {s['i']} — sắp lại SCENES theo storyboard")
        html, js, C = fn(o, s)
        short = C["zoomed"] + 1 - s["dur"] if isinstance(C, dict) and "zoomed" in C else 0
        if short > 0.05:
            print(f"⚠️  Cảnh {s['i']}: bản đồ hiện tên ở giây {C['zoomed']:.1f} mà cảnh chỉ dài {s['dur']:.1f} s nên chưa kịp đọc. "
                  f"Thêm {s['i']}: {TAILS.get(s['i'], 0) + math.ceil(short * 10) / 10:.1f} vào configure(tails={{…}}) hoặc viết lời dài hơn.")
        for part in C.values() if isinstance(C, dict) else ():
            if isinstance(part, dict) and part.get("script"):
                source, name = part["script"]
                if scripts.setdefault(name, source) != source:
                    raise SystemExit(f"Hai lớp dùng chung tên mã {name}")
                shutil.copyfile(os.path.join(KIT_ROOT, source), f"{d}/assets/{name}")
        if isinstance(C, dict) and C.get("sfx"):
            audios.append(_sfx_clip(d, sid, s, C["sfx"]))
        doc = (f'<template>\n<style>{css(o)}</style>\n'
               f'<div id="root" data-composition-id="{sid}" data-width="{o.W}" data-height="{o.H}" data-layout-allow-overlap data-layout-allow-overflow>\n{html}\n</div>\n'
               f'<script>\n(() => {{\nconst W={o.W}, H={o.H}, D={s["dur"]}, C={json.dumps(C)};\n{HELPERS}\nconst tl = gsap.timeline({{ paused: true }});\n{js}\n'
               f'window.__timelines["{sid}"] = tl;\n}})();\n</script>\n</template>\n')
        with open(f"{d}/compositions/{sid}.html", "w", encoding="utf-8") as handle:
            handle.write(doc)
        hosts.append(f'      <div id="{sid}" data-composition-id="{sid}" data-composition-src="compositions/{sid}.html" data-start="{s["start"]}" '
                     f'data-duration="{s["dur"]}" data-track-index="1" data-track-kind="graphics" data-width="{o.W}" data-height="{o.H}"></div>')
        vd = round(s["se"] + 0.25, 3)
        audios.append(f'      <audio id="vo-{sid}" class="clip" src="assets/vo/{sid}.wav" data-start="{round(s["start"] + VO_OFF, 3)}" '
                      f'data-duration="{vd}" data-track-index="2" data-volume="1"></audio>')
        wav = f"{d}/assets/vo/{sid}.wav"
        _stage_voice(sid, wav, vd)
    canvas, stage_script = _stage_layer(d, o)
    layer_scripts = "".join(f'\n    <script src="assets/{name}"></script>' for name in scripts)
    index = f"""<!doctype html>
<html lang="vi" data-resolution="{'portrait' if o.V else 'landscape'}">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width={o.W}, height={o.H}" />
    <script src="{GSAP_SRC}"></script>{layer_scripts}
    <style>
      * {{ margin: 0; padding: 0; box-sizing: border-box; }}
      html, body {{ margin: 0; width: {o.W}px; height: {o.H}px; overflow: hidden; background: {THEME["bg"]}; }}
      #root {{ position: relative; width: 100%; height: 100%; }}
    </style>
  </head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-duration="{TOTAL}" data-width="{o.W}" data-height="{o.H}">
{canvas}{chr(10).join(hosts)}
{chr(10).join(audios)}
    </div>
    <script>
      window.__timelines["main"] = gsap.timeline({{ paused: true }});
    </script>
{stage_script}  </body>
</html>
"""
    with open(f"{d}/index.html", "w", encoding="utf-8") as handle:
        handle.write(index)


def main(scenes, argv=None):
    """Gọi ở cuối build_hf.py của dự án: main([s01, s02, …]). Chạy từ thư mục dự án."""
    ap = argparse.ArgumentParser(allow_abbrev=False)
    ap.add_argument("--only", help="các số cảnh liền nhau của một phân đoạn, ví dụ 3,4,5")
    ap.add_argument("--out", help="thư mục riêng của phân đoạn, ví dụ tmp/segments/02")
    a, _ = ap.parse_known_args(argv)
    if bool(a.only) != bool(a.out):
        raise SystemExit("--only và --out đi cùng nhau.")
    if not SC:
        load_scenes()
    folder, table = "hf", "tmp/scenes.json"
    if a.only:
        from pathlib import Path
        from production_fingerprints import inside
        if not re.fullmatch(r"tmp/segments/[\w-]+", a.out.rstrip("/")):
            raise SystemExit("--out nằm trong tmp/segments/.")
        inside(Path.cwd().resolve(), a.out)
        want, ids = [int(x) for x in a.only.split(",")], [s["i"] for s in SC]
        if len(scenes) != len(SC):
            raise SystemExit(f"{len(scenes)} hàm cảnh nhưng có {len(SC)} file giọng đọc")
        if not any(ids[k:k + len(want)] == want for k in range(len(ids))):
            raise SystemExit("--only cần các cảnh liền nhau theo thứ tự trong storyboard.")
        scenes = [fn for fn, s in zip(scenes, SC) if s["i"] in want]
        WHOLE[:] = SC                                           # lớp nền vẫn cần mốc của cảnh liền trước, liền sau
        SC[:] = [s for s in SC if s["i"] in want]
        _place()
        folder, table = a.out.rstrip("/"), f"{a.out.rstrip('/')}/scenes.json"
    try:
        for k in ("h", "v"):
            build(k, scenes, folder)
    except ValueError as error:
        raise SystemExit(str(error)) from None
    out = []
    for s in SC:
        e = {"id": s["i"], "text": s["text"], "vo_dur": round(s["se"] - s["words"][0][0], 3), "dur": s["dur"],
             "vo_offset": round(VO_OFF + s["words"][0][0], 3)}
        if s["breaks"]:
            e["breaks"] = s["breaks"]
        if s["caption"]:
            e["caption"] = s["caption"]
            print(f"s{s['i']:02d} phụ đề riêng: {s['caption']}")
        out.append(e)
    json.dump(out, open(table, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for s in SC:
        print(f"s{s['i']:02d} start {s['start']:6.2f} dur {s['dur']:5.2f} speech {s['words'][0][0]:.2f}-{s['se']:.2f}")
    print("TOTAL", TOTAL)
