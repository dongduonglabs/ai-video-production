"""Tạo phụ đề tiếng Việt (SRT + 2 file ASS để burn-in) — đã chạy thử với ffmpeg 7.1 + libass.

Cách dùng:
    python3 scripts/make_subs.py <scenes.json> <thư_mục_ra> ["<Tên font>"] [--words <thư_mục_wb>]

  --words  (cách C, giọng edge-tts) đọc mốc từng từ tmp/vo/wb/sNN.json (do scripts/make_vo.py ghi): phụ đề khớp
           đúng lúc đọc. Không có --words (cách A) thì chia thời gian theo số từ.

Tên font: tên họ font ghi BÊN TRONG file (không phải tên file), mặc định "Montserrat ExtraBold"
(01_Brand/Fonts/Montserrat-ExtraBold.ttf). Khi burn-in phải chỉ thư mục font cho ffmpeg:
    ffmpeg ... -vf "ass=06_Projects/<slug>/tmp/subs-16x9.ass:fontsdir=01_Brand/Fonts" ...

scenes.json — mỗi cảnh theo đúng thứ tự trong storyboard:
    [{"text": "Lời đọc cảnh 1", "vo_dur": 3.02, "dur": 3.42, "vo_offset": 0, "breaks": "Lời đọc | cảnh 1"}, ...]
    text      lời đọc (để "" nếu cảnh không lời)
    vo_dur    thời lượng giọng đọc của cảnh (giây)
    dur       thời lượng cảnh trong video (giây)
    vo_offset (tuỳ chọn) giọng bắt đầu sau bao nhiêu giây kể từ đầu cảnh
    id        (tuỳ chọn) mã cảnh trong storyboard để chọn wb/sNN.json; không có thì lấy theo vị trí
    caption   (tuỳ chọn) chữ phụ đề khi muốn khác lời đọc, có thể kèm dấu "|". Mốc vẫn theo giọng đang có, không đọc lại.
              Trong storyboard ghi ở dòng "Phụ đề", đặt trong ngoặc kép.
    breaks    (tuỳ chọn) lời đọc có dấu "|" tại chỗ muốn xuống dòng phụ đề mới (ghi trong storyboard "Lời đọc");
              không có thì tự chia dòng cân bằng ≤ 42 ký tự, tránh dòng 1–2 từ, ưu tiên ngắt sau dấu phẩy.

Ghi ra trong thư mục đích:
    subtitles.srt   — file phụ đề riêng (copy sang output/)
    subs-16x9.ass   — burn-in cho 1920×1080 (dải y ≈ 0,80–0,95)
    subs-9x16.ass   — burn-in cho 1080×1920 (dải y ≈ 0,70–0,80, trên vùng giao diện app che)
Dải phụ đề phải khớp CAPTION trong scripts/layout_qa.py — đổi STY thì đổi cả hai.
"""
import difflib, itertools, json, math, os, re, sys, unicodedata

MAXC = 42
BOLD = 0  # font đã có độ đậm riêng; -1 sẽ bắt libass làm đậm giả
#            W     H    cỡ  lề trái/phải  lề dưới (MarginV)
STY = {"16x9": (1920, 1080, 54, 120, 70), "9x16": (1080, 1920, 56, 90, 420)}


def ts_srt(t):
    h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
    ms = int(round((s - int(s)) * 1000))
    if ms == 1000: s, ms = int(s) + 1, 0
    return f"{h:02}:{m:02}:{int(s):02},{ms:03}"


def ts_ass(t):
    h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
    return f"{h}:{m:02}:{s:05.2f}"


def best_split(words):
    """Chia câu thành các dòng ≤ MAXC ký tự, cân bằng, tránh dòng 1–2 từ, ưu tiên ngắt sau dấu phẩy."""
    n = len(words)
    k = max(1, math.ceil(len(" ".join(words)) / MAXC))
    best = None
    for kk in (k, k + 1, k + 2):
        for cuts in itertools.combinations(range(1, n), kk - 1):
            parts = [words[a:b] for a, b in zip((0,) + cuts, cuts + (n,))]
            lens = [len(" ".join(p)) for p in parts]
            if max(lens) > MAXC: continue
            score = max(lens) - min(lens)
            score -= 8 * sum(1 for p in parts[:-1] if re.search(r"[,;:]$", p[-1]))
            score += 12 * sum(1 for p in parts if len(p) < 3)
            if best is None or score < best[0]: best = (score, cuts)
        if best: break
    if not best:                       # một từ dài hơn MAXC: để nguyên
        return [words]
    return [words[a:b] for a, b in zip((0,) + best[1], best[1] + (n,))]


def chunks_of(sc):
    if sc.get("caption"):
        cs = [c.split() for c in sc["caption"].split("|") if c.strip()]
        return cs if len(cs) > 1 else best_split(sum(cs, []))
    if sc.get("breaks"):
        cs = [c.split() for c in sc["breaks"].split("|") if c.strip()]
        assert sum(cs, []) == sc["text"].split(), f"breaks khác lời đọc: {sc['breaks']!r}"
        return cs
    cs = best_split(sc["text"].split())
    if len(cs) > 1:
        print("⚠️  tự ngắt dòng (chưa có dấu | trong Lời đọc) — kiểm tra từ ghép bị tách: "
              + " | ".join(" ".join(c) for c in cs), file=sys.stderr)
    return cs


def places(shown, spoken):
    """Vị trí của từng từ phụ đề trong lời đọc (số lẻ khi nằm giữa hai từ), thêm một mốc cuối."""
    if shown == spoken:
        return list(range(len(spoken) + 1))
    plain = lambda ws: [re.sub(r"[^\w]", "", unicodedata.normalize("NFC", w).lower()) for w in ws]
    at = []
    for _, a, b, c, d in difflib.SequenceMatcher(None, plain(shown), plain(spoken), autojunk=False).get_opcodes():
        at += [c + k * (d - c) / (b - a) for k in range(b - a)]
    return at + [len(spoken)]


def events_by_words(scenes, wb_dir):
    events = []; t0 = 0.0
    for i, sc in enumerate(scenes, 1):
        words = sc.get("text", "").split()
        if words:
            i = sc.get("id", i)
            with open(os.path.join(wb_dir, f"s{i:02d}.json"), encoding="utf-8") as handle:
                wb = json.load(handle)
            from production_fingerprints import timing
            if not timing(wb):
                raise SystemExit(f"Cảnh {i}: dữ liệu mốc từ không hợp lệ")
            if len(wb) != len(words):
                raise SystemExit(f"cảnh {i}: {len(wb)} mốc từ nhưng lời đọc có {len(words)} từ — chạy lại make_vo.py")
            base = t0 + sc.get("vo_offset", 0) - wb[0][0]
            se = wb[-1][0] + wb[-1][1]
            cs = chunks_of(sc)
            shown = sum(cs, [])

            def moment(p):
                k = int(p)
                return se if k >= len(wb) else wb[k][0] + (p - k) * ((wb[k + 1][0] if k + 1 < len(wb) else se) - wb[k][0])

            def times(at):
                a, out = 0, []
                for c in cs:
                    out.append((moment(at[a]), moment(at[a + len(c)]))); a += len(c)
                return out
            spans = times(places(shown, words))
            if shown != words and min(b - a for a, b in spans) < .3:       # dòng chỉ gồm chữ không có trong lời
                spans = times([k * len(words) / len(shown) for k in range(len(shown) + 1)])
            for n, (c, (a, b)) in enumerate(zip(cs, spans)):
                end = base + (b if n + 1 < len(cs) else se + 0.35)
                events.append((base + a, min(end, t0 + sc["dur"] - 0.05), " ".join(c)))
        t0 += sc["dur"]
    return events


def events_by_length(scenes):
    events = []; t0 = 0.0
    for sc in scenes:
        vo = sc.get("text", "").strip(); vd = sc.get("vo_dur", 0)
        if vo and vd:
            cs = chunks_of(sc); total = sum(len(c) for c in cs); t = t0 + sc.get("vo_offset", 0)
            for c in cs:
                d = vd * len(c) / total; events.append((t, t + d, " ".join(c))); t += d
        t0 += sc["dur"]
    return events


def main():
    args = sys.argv[1:]
    wb_dir = None
    if "--words" in args:
        k = args.index("--words"); wb_dir = args[k + 1]; del args[k:k + 2]
    if len(args) < 2:
        raise SystemExit(__doc__)
    scenes = json.load(open(args[0], encoding="utf-8")); out = args[1]
    font = args[2] if len(args) > 2 else "Montserrat ExtraBold"
    events = events_by_words(scenes, wb_dir) if wb_dir else events_by_length(scenes)
    with open(f"{out}/subtitles.srt", "w", encoding="utf-8") as f:
        for i, (a, b, c) in enumerate(events, 1):
            f.write(f"{i}\n{ts_srt(a)} --> {ts_srt(b)}\n{c}\n\n")
    for key, (W, H, fs, ml, mv) in STY.items():
        with open(f"{out}/subs-{key}.ass", "w", encoding="utf-8") as f:
            f.write(f"[Script Info]\nScriptType: v4.00+\nPlayResX: {W}\nPlayResY: {H}\nWrapStyle: 0\nScaledBorderAndShadow: yes\n\n[V4+ Styles]\n"
                    "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n"
                    f"Style: Default,{font},{fs},&H00FFFFFF,&H000000FF,&H00000000,&H80000000,{BOLD},0,0,0,100,100,0,0,1,3,1,2,{ml},{ml},{mv},1\n\n"
                    "[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n")
            for a, b, c in events:
                f.write(f"Dialogue: 0,{ts_ass(a)},{ts_ass(b)},Default,,0,0,0,,{c}\n")
    for a, b, c in events:
        print(f"{a:6.2f}-{b:6.2f} ({b - a:4.2f}s, {len(c):2d}) {c}")
    print(len(events), "dòng phụ đề")


if __name__ == "__main__":
    main()
