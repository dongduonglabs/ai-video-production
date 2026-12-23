"""Build an episode graph from approved production references and scene-level fields."""
import json
import re

from make_vo import RATE, VOICE, frontmatter, voice_lines
from profile_manager import ROOT, storyboard_defaults
from production_fingerprints import digest, inside, is_shared, music_path, visible

RATIOS = ("16x9", "9x16")
ADMIN = {"approved", "status", "created", "reviewed", "workflow", "segment_review", "review_images"}
POST = {"bgm", "bgm_volume", "lufs"}
SPEECH = {"voice", "voice_rate"}
STYLES = {"subtitle_color", "subtitle_position", "subtitle_font", "subtitle_size"}
# Bump an entry only when that script changes what it produces from the same inputs.
# Hashing the source instead would reopen approvals after every harmless toolkit update.
RECIPES = {"make_vo": 1, "hf_kit": 1, "hf_post": 1, "make_subs": 1, "layout_qa": 1}
MEDIA = (".png", ".jpg", ".jpeg", ".webp", ".svg", ".gif", ".mp4", ".mov", ".webm",
         ".mp3", ".wav", ".m4a", ".json")
# Earliest production gate that a changed node sends back for review.
STEPS = (("assets", ("visual", "image.", "art", "mark")),
         ("voice", ("voice.", "doc.script")),
         ("assembly", ("scene.", "timeline", "timing.", "joined.", "segment.", "music")),
         ("layout", ("ass.", "srt", "caption.", "layout.")),
         ("render", ("final.", "thumbnail", "cover")))
# Written after the layout approval. Their bytes never reopen earlier gates.
RENDERED = ("output/", "tmp/joined-", "tmp/subs-", "tmp/subtitles", "tmp/qa/")
SCENE = re.compile(r"^### Cảnh (\d+)\b.*?(?=^###? |\Z)", re.S | re.M)


def read(folder, name):
    path = inside(folder, name)
    return path.read_text(encoding="utf-8-sig") if path.exists() else ""


def body(text):
    return re.sub(r"\A---\n.*?\n---\n?", "", text, flags=re.S).strip()


def semantic(text):
    return [{k: v for k, v in frontmatter(text).items() if k not in ADMIN}, body(text)]


def ranges(board):
    section = board.partition("## Duyệt phân đoạn")[2].split("\n## ", 1)[0]
    result = {}
    for line in section.splitlines():
        cells = [s.strip() for s in line.strip().strip("|").split("|")]
        if not cells[0].isdigit() or len(cells) < 2:
            continue
        if cells[1] in ("…", "..."):
            continue
        if cells[0] in result:
            raise ValueError("Phạm vi phân đoạn không hợp lệ.")
        ids = []
        for part in re.split(r"\s*(?:[,;+]|\bvà\b)\s*", cells[1]):
            match = re.fullmatch(r"(?:Cảnh )?(\d+)(?:\s*[-–—]\s*(?:Cảnh )?(\d+))?", part, re.I)
            if not match:
                raise ValueError("Cần xác định phạm vi cảnh của phân đoạn.")
            first, last = int(match[1]), int(match[2] or match[1])
            if first > last or last > 9999:
                raise ValueError("Phạm vi phân đoạn không hợp lệ.")
            ids += [f"{n:02}" for n in range(first, last + 1)]
        result[cells[0]] = ids
    return result


def refs(text):
    quoted = re.findall(r"\x60((?:assets|01_Brand|02_Assets|03_Audio)/[^\x60\n]+)\x60", text)
    plain = re.findall(r"(?<![\w/\x60])((?:assets|01_Brand|02_Assets|03_Audio)/[^\s\x60|]+?\.\w{2,5})(?=[\s,;)]|$)", text)
    # Template placeholders are not references.
    return sorted(x for x in set(quoted + plain) if not re.search(r"[<>…*]|\.\.\.", x))


def gate(name):
    """The production gate that owns a node, or None when a change only needs a source check."""
    return next((step for step, names in STEPS for n in names
                 if name == n or (n.endswith(".") and name.startswith(n))), None)


def gate_marks(entries):
    """One digest per gate covering everything its approval was based on."""
    keys, marks = {}, {}
    for name, node in entries.items():
        files = {p: h for p, h in node["files"].items() if not p.startswith(RENDERED)}
        keys[name] = digest([node["input"], [keys[d] for d in node["deps"]], files])
        step = gate(name)
        if step:
            marks.setdefault(step, {})[name] = keys[name]
    return {step: digest(marks.get(step, {})) for step, _ in STEPS}


def speaker(folder, board=None):
    """Voice and rate that make_vo.py uses for this storyboard."""
    board = read(folder, "storyboard.md") if board is None else board
    fm = {**storyboard_defaults(folder), **frontmatter(board)}
    return fm.get("voice") or VOICE, fm.get("voice_rate") or RATE


def graph(folder, board=None):
    if board is None:
        board = read(folder, "storyboard.md")
    fm = {**storyboard_defaults(folder), **frontmatter(board)}
    supplied = fm.get("formats", RATIOS)
    ratios = [x.strip(" \'\"") for x in supplied.strip("[]").split(",")] if isinstance(supplied, str) else supplied
    if not ratios or not set(ratios) <= set(RATIOS) or len(set(ratios)) != len(ratios):
        raise ValueError("Không xác định được khổ hình.")
    workflow = json.loads(read(folder, "workflow.snapshot.json") or "{}")
    records = workflow.get("inputs", {})
    nodes = {}

    def add(key, value, deps=(), files=(), **labels):
        nodes[key] = dict(input=digest(value), deps=list(dict.fromkeys(deps)),
                          files=list(files), **labels)
        return key

    def asset(name):
        shared = is_shared(name)
        root = ROOT if shared else folder
        path = inside(root, name.rstrip("/"))
        key = "asset." + digest(name)[:16]
        if key not in nodes:
            files = [name]
            if path.is_dir():
                files = [p.relative_to(root).as_posix() for p in visible(path)
                         if p.suffix.lower() in MEDIA]
            add(key, name, files=files, shared=shared)
        return key

    def selected(kind):
        item = records.get(kind, {})
        return [asset(item["path"])] if item.get("path") else []

    for name in ("research", "brief", "script", "review"):
        add("doc." + name, semantic(read(folder, name + ".md")))
    add("doc.storyboard", semantic(board))
    add("doc.source", semantic(read(folder, "source.md")))
    add("doc.credits", semantic(read(folder, "assets/CREDITS.md")))
    profile = json.loads(read(folder, "profile.snapshot.json") or "{}")
    for name, key in (("art", "logo"), ("mark", "watermark")):
        if key in profile.get("assets", {}):
            add(name, key, [asset(profile["assets"][key])])
    global_fields = {k: v for k, v in fm.items()
                     if k not in ADMIN | POST | SPEECH | STYLES | {"formats", "total_duration_sec", "scene_count"}}
    header = body(board).split("### Cảnh ", 1)[0]
    header = re.sub(r"(?m)^- Nhạc nền:.*$", "", header)
    common = add("visual", [header, global_fields], selected("images") + selected("video") +
                 [asset(x) for x in refs(header)] + [k for k in ("art", "mark") if k in nodes])
    bgm = music_path(folder, fm.get("bgm", "none"))
    add("music", {k: fm.get(k) for k in POST},
        [asset(bgm)] if bgm and bgm != "none" else selected("music"))
    font_dir = ROOT / "01_Brand/Fonts"
    font_keys = [asset(p.relative_to(ROOT).as_posix()) for p in sorted(font_dir.glob("*"))
                 if p.suffix.lower() in (".ttf", ".otf")]
    speech = records.get("voice", {}).get("status")
    order, timing, captions = [], [], []
    tools = RECIPES
    for match in SCENE.finditer(board):
        sid = f"{int(match[1]):02}"
        if sid in order:
            raise ValueError("Trùng mã cảnh.")
        order.append(sid)
        text = match[0].strip().removesuffix("---").strip()
        lines = voice_lines(text)
        spoken = lines[0][1] if lines else ""
        normalized = " ".join(spoken.replace("|", " ").split())
        base = "tmp/vo/wb/s" + sid
        supplied = speech in ("verified", "provided", "not_required")
        files = [] if supplied or not normalized else [base + ext for ext in (".mp3", ".json", ".txt")]
        if not supplied and normalized and fm.get("method") in ("A", "B", "D"):
            alternatives = [f"tmp/vo/s{sid}{ext}" for ext in (".wav", ".mp3")]
            files = [p for p in alternatives if inside(folder, p).exists()] or files
        voice = add("voice." + sid, [normalized, speech, tools["make_vo"],
                    None if supplied else {k: fm.get(k) for k in SPEECH}], selected("voice"), files, scene=sid)
        durations = re.findall(r"(?m)^.*\*\*Thời gian:\*\*.*$", text)
        timing.append(add("timing." + sid, durations, [voice], scene=sid))
        captions.append(add("caption." + sid, [spoken, re.findall(r"(?m)^.*\*\*Phụ đề:\*\*.*$", text)],
                            [timing[-1]], scene=sid))
        visual = re.sub(r"(?m)^.*\*\*(?:Lời đọc|Phụ đề|Thời gian|Bản 9:16|Bản 16:9):\*\*.*$", "", text)
        implicit = [f"assets/images/s{sid}{ext}" for ext in (".png", ".jpg", ".webp")]
        implicit += [f"assets/video/s{sid}.mp4"]
        paths = set(refs(visual)) | {p for p in implicit if inside(folder, p).exists()}
        image = add("image." + sid, re.findall(r"(?m)^.*\*\*(?:Prompt AI|Hình ảnh|Nguồn hình):\*\*.*$", text),
                    [asset(x) for x in sorted(paths)], scene=sid)
        for ratio in ratios:
            layout = re.findall(r"(?m)^.*\*\*Bản " + ratio.replace("x", ":") + r":\*\*.*$", text)
            html = f"hf/{ratio}/compositions/s{sid}.html"
            clip = f"tmp/{ratio}/s{sid}.mp4"
            method_a = f"tmp/{'c16' if ratio == '16x9' else 'c916'}/s{sid}.mp4"
            outputs = [p for p in (html, clip, method_a) if inside(folder, p).exists()]
            add(f"scene.{sid}.{ratio}", [visual, layout, tools["hf_kit"]], [common, image, timing[-1]] +
                [asset(x) for x in refs("\n".join(layout))], outputs, scene=sid, ratio=ratio)
    plan = ranges(board)
    if plan and [s for group in plan.values() for s in group] != order:
        raise ValueError("Đối chiếu thứ tự cảnh và phạm vi phân đoạn.")
    ledger = read(folder, "segments.md")
    for part, ids in plan.items():
        rows = [line.split("|") for line in ledger.splitlines() if line.startswith("| " + part + " |")]
        clip = re.fullmatch(r"v\d+\s+(.+\.mp4)", rows[-1][3].strip()) if rows and len(rows[-1]) >= 7 else None
        version = re.match(r"v(\d+)\b", rows[-1][3].strip()) if rows and len(rows[-1]) >= 7 else None
        add("segment." + part, ids, [f"scene.{s}.{r}" for s in ids for r in ratios] +
            ["caption." + s for s in ids] + (["music"] if rows and "bgm:mixed" in rows[-1][4] else []), [clip[1]] if clip else [],
            segment=part, scenes=ids, version=int(version[1]) if version else 0)
    timeline = add("timeline", order, timing, ["tmp/scenes.json"] if inside(folder, "tmp/scenes.json").exists() else [])
    add("srt", tools["make_subs"], [timeline] + captions + selected("subtitles"), ["output/subtitles.srt"])
    thumb = board.partition("## Thumbnail")[2].split("\n## ", 1)[0]
    for ratio in ratios:
        scene_keys = [f"scene.{s}.{ratio}" for s in order]
        hf = inside(folder, "hf/" + ratio)
        sources = []
        for sub in ("assets", "compositions"):
            sources += [p.relative_to(folder).as_posix() for p in visible(inside(hf, sub))]
        if inside(hf, "index.html").exists():
            sources.append(f"hf/{ratio}/index.html")
        joined = add("joined." + ratio, [order, tools["hf_kit"]], scene_keys + [timeline],
                     [f"tmp/joined-{ratio}.mp4", *sources], ratio=ratio, scenes=order)
        ass = add("ass." + ratio, [tools["make_subs"], {k: fm.get(k) for k in STYLES}],
                  ["srt"] + font_keys, [f"tmp/subs-{ratio}.ass"], ratio=ratio)
        sheet = f"tmp/qa/sheet-{ratio}.jpg"
        add("layout." + ratio, tools["layout_qa"], scene_keys + [ass],
            [sheet] if inside(folder, sheet).exists() else [], ratio=ratio)
        add("final." + ratio, tools["hf_post"], [joined, ass, "music"], [f"output/final-{ratio}.mp4"], ratio=ratio)
        label = "thumbnail" if ratio == "16x9" else "cover"
        thumb_scenes = [f"image.{int(n):02}" for n in re.findall(r"cảnh(?: số)? (\d+)", thumb, re.I)]
        art = re.sub(r"(?m)^.*\*\*Bản " + ("bìa 9:16" if ratio == "16x9" else "16:9") + r".*$", "", thumb)
        add(label, [art, fm.get("style")], [asset(x) for x in refs(art)] +
            [k for k in ("art", "mark", *thumb_scenes) if k in nodes], [f"output/{label}-{ratio}.jpg"], ratio=ratio)
    return nodes
