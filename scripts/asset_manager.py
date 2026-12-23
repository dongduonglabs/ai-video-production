"""Thư viện tài nguyên: tìm kiếm, nơi dùng, giấy phép, đưa vào kho chung và thùng rác cục bộ. Python 3.9+."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from datetime import datetime, timezone
import fnmatch
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata
import uuid

import production_dependencies as dep
import production_fingerprints as fp
import profile_manager as pm
from make_vo import frontmatter
from production_fingerprints import digest, sha

ROOT = pm.ROOT
PUBLIC = "config/asset-library.json"
LOCAL = ".local/assets"
LIBRARY = LOCAL + "/library.json"
CACHE = LOCAL + "/cache.json"
TRASH = LOCAL + "/trash"
STAGING = LOCAL + "/staging"
CREDITS = "08_Licenses/CREDITS.md"
OWN_CREDITS = LOCAL + "/CREDITS.md"
PERSONAL = "_personal"          # ignored by Git and refused by the community build
CHARACTER = re.compile(rf"02_Assets/Characters/(?:{PERSONAL}/)?(?!{PERSONAL}/)([^/]+)/")
SHARED = ("01_Brand", "02_Assets", "03_Audio", "04_Templates", "05_AI")
IMAGES = (".png", ".jpg", ".jpeg", ".webp", ".gif", ".svg")
AUDIO = (".mp3", ".wav", ".m4a", ".aac", ".flac", ".ogg")
VIDEO = (".mp4", ".mov", ".webm", ".mkv")
FONTS = (".ttf", ".otf")
TEXTS = (".md", ".txt", ".json", ".js", ".cube", ".ass")
TYPES = {"image": "Hình ảnh", "character": "Nhân vật", "background": "Background phông nền bối cảnh",
         "prop": "Props đồ vật đạo cụ", "overlay": "Overlay lớp phủ", "video": "Video clip", "music": "Nhạc nền",
         "sfx": "SFX hiệu ứng âm thanh tiếng động", "voice": "Voice giọng đọc", "logo": "Logo",
         "watermark": "Watermark", "font": "Font chữ", "template": "Template mẫu", "prompt": "Prompt lời nhắc",
         "reference": "Ảnh tham chiếu", "data": "Dữ liệu đi kèm"}
FOLDERS = {"image": "02_Assets/Images", "character": "02_Assets/Characters", "background": "02_Assets/Backgrounds",
           "prop": "02_Assets/Props", "overlay": "02_Assets/Overlays", "video": "02_Assets/Videos",
           "music": "03_Audio/BackgroundMusic", "sfx": "03_Audio/SoundEffects", "voice": "03_Audio/VoiceOver",
           "logo": "01_Brand/Logos", "watermark": "01_Brand/Watermarks", "reference": "05_AI/StyleReferences",
           "prompt": "05_AI/Prompts"}
PLACES = {**{v: k for k, v in FOLDERS.items()}, "02_Assets/Environments": "background", "02_Assets/Maps": "image",
          "02_Assets": "image", "03_Audio/Ambience": "sfx", "03_Audio": "music", "01_Brand/ColorPalette": "reference",
          "01_Brand/Fonts": "font", "01_Brand": "image", "04_Templates": "template", "05_AI": "data"}
RIGHTS = ("source", "author", "license", "credit_required")
UNKNOWN = re.compile(r"^\W*(?:|chưa rõ|không rõ|unknown|n/?a|none|\?+)\W*$", re.I)
VARIANT = re.compile(r"-(?:blink|mouth|open|fur)$")
COPY = re.compile(r"(?:[ _-]*\(\d+\)|[ _-]+copy(?:[ _-]*\d+)?|[ _-]+bản sao)$", re.I)
DYNAMIC = re.compile(r"""(?:lay|puppet|stage|_find_image|bg|img)\([^)\n]*\bf["'][^"'\n]*\{""")
ROLES = {"music": "nhạc nền", "visual": "toàn video", "art": "logo", "mark": "watermark", "ass": "font phụ đề",
         "srt": "phụ đề", "thumbnail": "thumbnail", "cover": "ảnh bìa"}


def fold(text):
    text = unicodedata.normalize("NFD", str(text).lower().replace("đ", "d"))
    return "".join(c for c in text if not unicodedata.combining(c))


def words(text):
    return re.findall(r"\w+", unicodedata.normalize("NFC", str(text).lower()).replace("_", " "))


def slugify(text):
    return re.sub(r"[^a-z0-9]+", "-", fold(text)).strip("-")


def at(relative):
    """A path inside the kit, refusing links and parent folders."""
    return pm.local_path(ROOT, relative)


def personal(path):
    return not path.startswith(tuple(d + "/" for d in SHARED)) or PERSONAL in path.split("/")


def scope_of(path):
    parts = path.split("/")
    if parts[0] == "06_Projects":
        return "episode:" + ("_archive/" + parts[2] if parts[1] == "_archive" else parts[1])
    if parts[0] == ".local":
        return "profile:" + parts[2]
    return "personal" if personal(path) else "shared"


# ---------- quét tệp ----------
def walk(top, found, skipped):
    if not top.is_dir() or top.is_symlink():
        return
    for base, dirs, names in os.walk(top):
        here = Path(base)
        for name in list(dirs):
            if name.startswith(".") or (here / name).is_symlink():
                dirs.remove(name)
        dirs.sort()
        for name in sorted(names):
            path = here / name
            ext = path.suffix.lower()
            if name.startswith(".") or name in ("README.md", "CREDITS.md", "brand.md"):
                continue
            relative = path.relative_to(ROOT).as_posix()
            if path.is_symlink():
                skipped.append(relative)
            elif ext in IMAGES + AUDIO + VIDEO + FONTS + TEXTS:
                found.append(relative)


def episodes():
    root = ROOT / "06_Projects"
    found = []
    for base in (root, root / "_archive"):
        if base.is_dir() and not base.is_symlink():
            found += [p for p in sorted(base.iterdir()) if p.is_dir() and not p.is_symlink()
                      and re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", p.name)]
    return found


def episode_key(folder):
    return scope_of(folder.relative_to(ROOT).as_posix() + "/x")[8:]


def profiles():
    root = ROOT / ".local/profiles"
    return [p for p in sorted(root.iterdir()) if p.is_dir() and not p.is_symlink()
            and (p / "profile.json").is_file()] if root.is_dir() else []


def files():
    found, skipped = [], []
    for name in SHARED:
        walk(ROOT / name, found, skipped)
    for folder in episodes():
        walk(folder / "assets", found, skipped)
    for folder in profiles():
        for sub in ("assets", "audio"):
            walk(folder / sub, found, skipped)
    return found, skipped


def classify(path):
    ext, name = Path(path).suffix.lower(), Path(path).name.lower()
    if path.startswith("04_Templates/"):
        return "template"
    if path.startswith("05_AI/Prompts/"):
        return "prompt"
    if ext in FONTS:
        return "font"
    if ext in TEXTS:
        return "data"
    if scope_of(path) in ("shared", "personal"):
        kind = next(PLACES[p] for p in sorted(PLACES, key=len, reverse=True) if path.startswith(p + "/"))
        return "reference" if kind == "data" else kind
    if "/assets/refs/" in path:
        return "reference"
    match = re.match(r"(?:profile-)?(logo|watermark)\b", name)
    if match and ext in IMAGES:
        return match[1]
    if ext in AUDIO:
        if re.search(r"(?:^|[-_ ])(?:sfx|fx|whoosh|stamp|click|pop)(?:[-_ .]|$)", name):
            return "sfx"
        return "voice" if re.search(r"(?:^|[-_ ])(?:vo|voice|giong)(?:[-_ .]|$)", name) else "music"
    return "video" if ext in VIDEO else "image"


def header(path):
    """Width, height and duration from the media header, without decoding."""
    if path.suffix.lower() == ".png":
        with path.open("rb") as stream:
            head = stream.read(24)
        if head[:8] != b"\x89PNG\r\n\x1a\n" or head[12:16] != b"IHDR":
            return {}
        return dict(width=int.from_bytes(head[16:20], "big"), height=int.from_bytes(head[20:24], "big"))
    try:
        result = subprocess.run(["ffprobe", "-v", "error", "-protocol_whitelist", "file", "-of", "json",
                                 "-show_entries", "format=duration:stream=codec_type,width,height", str(path)],
                                capture_output=True, timeout=30)
        data = json.loads(result.stdout or b"{}")
        info = {}
        picture = next((s for s in data.get("streams", []) if s.get("width")), None)
        if picture:
            info.update(width=picture["width"], height=picture["height"])
        if path.suffix.lower() in AUDIO + VIDEO:
            info["duration"] = round(float(data["format"]["duration"]), 2)
        return info
    except (OSError, ValueError, KeyError, TypeError, subprocess.TimeoutExpired):
        return {}


def measure(paths, full=False):
    """{path: size, sha256, width, height, duration}. Unchanged files come from the local cache."""
    try:
        old = pm.read_json(at(CACHE)).get("files", {})
    except (ValueError, OSError, AttributeError):
        old = {}

    def one(path):
        stat = (ROOT / path).stat()
        stamp = [stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns]
        entry = old.get(path)
        if isinstance(entry, dict) and entry.get("stamp") == stamp and isinstance(entry.get("sha256"), str):
            return path, entry
        info = header(ROOT / path) if Path(path).suffix.lower() in IMAGES + AUDIO + VIDEO else {}
        return path, dict(stamp=stamp, size=stat.st_size, sha256=sha(ROOT / path), **info)

    with ThreadPoolExecutor(8) as pool:
        result = dict(pool.map(one, paths))
    kept = result if full else {**old, **result}
    if kept != old:
        try:
            pm.write_json(at(CACHE), {"version": 1, "files": kept})
        except (OSError, ValueError):
            pass
    return result


# ---------- metadata và CREDITS ----------
def spec():
    return pm.read_json(ROOT / "config/asset.schema.json")["$defs"]["asset"]["properties"]


def check_fields(values):
    rules = spec()
    for key, value in values.items():
        if key not in rules:
            raise ValueError(f"Trường chưa hỗ trợ: {key}")
        pm.validate_value(key, value, rules[key])
    return values


def library(name):
    path = at(name)
    if not path.exists():
        return {}
    data = pm.read_json(path)
    entries = data.get("assets")
    if data.get("version") != 1 or not isinstance(entries, dict):
        raise ValueError(f"{name} không hợp lệ. Giữ tệp này để đối chiếu trước khi sửa.")
    for key, value in entries.items():
        if not isinstance(value, dict):
            raise ValueError(f"{name}: mục {key} không hợp lệ.")
        try:
            check_fields(value)
        except ValueError as error:
            raise ValueError(f"{name}: {key}: {error}") from None
    return entries


def save_library(name, entries):
    pm.write_json(at(name), {"version": 1, "assets": dict(sorted(entries.items()))})


def cells(line):
    return [c.strip().replace("\\|", "|") for c in re.split(r"(?<!\\)\|", line.strip().strip("|"))]


def credits(path):
    """Rows of a CREDITS.md table, by the meaning of its header."""
    rows, columns = [], None
    text = path.read_text(encoding="utf-8-sig") if path.is_file() else ""
    for number, line in enumerate(text.splitlines()):
        if not line.lstrip().startswith("|"):
            columns = None
            continue
        row = cells(line)
        if columns is None:
            columns = {}
            for key, label in (("file", "file"), ("source", "nguồn"), ("author", "tác giả"),
                               ("license", "giấy phép"), ("credit", "cần ghi công"), ("scenes", "dùng ở cảnh")):
                position = next((i for i, c in enumerate(row) if c.lower().startswith(label)), None)
                if position is not None:
                    columns[key] = position
            continue
        if "file" not in columns or not row or re.fullmatch(r"[:\- ]*", "".join(row)):
            continue
        item = {k: row[i] if i < len(row) else "" for k, i in columns.items()}
        name = re.sub(r"^\[[^\]]*\]\(([^)]+)\)$", r"\1", item["file"].strip()).strip("`").removeprefix("./")
        if name and name != "…":
            rows.append({**item, "file": name, "line": number + 1})
    return rows


def row_for(path, rows, prefix=""):
    """An exact file, a glob or a folder row."""
    names = [path]
    if prefix and path.startswith(prefix):
        short = path[len(prefix):]
        names += [short, short.split("/", 1)[-1], Path(short).name]
    for test in (lambda f: f in names, lambda f: "*" in f and any(fnmatch.fnmatchcase(n, f) for n in names),
                 lambda f: f.endswith("/") and any(n.startswith(f) for n in names)):
        hit = next((r for r in reversed(rows) if test(r["file"])), None)
        if hit:
            return hit
    return None


def rights(row):
    """Metadata fields a CREDITS row states. Free text such as 'Kiểm tra…' is not a yes or a no."""
    result = {k: row[k] for k in ("source", "author", "license") if row.get(k) and not UNKNOWN.match(row[k])}
    answer = fold(row.get("credit", ""))
    if re.match(r"(?:co|khong)\b", answer):
        result["credit_required"] = answer.startswith("co")
    return result


def flags(row):
    """Points in a row that a person still has to settle."""
    found = []
    text = " ".join(row.get(k, "") for k in ("source", "author", "license", "credit"))
    if UNKNOWN.match(row.get("license", "")):
        found.append("Chưa rõ giấy phép")
    if re.search(r"kiểm tra|cần xác nhận", text, re.I):
        found.append("Cần kiểm tra trước khi phát hành")
    if re.search(r"content id", text, re.I):
        found.append("Có đăng ký Content ID, video có thể bị nhận bản quyền")
    return found


def all_credits():
    return credits(ROOT / OWN_CREDITS) + credits(ROOT / CREDITS)


def catalog(paths=None):
    """Every known asset with its merged metadata. A CREDITS row wins for source and licence."""
    full = paths is None
    paths = files()[0] if full else paths
    facts, public, own, rows = measure(paths, full), library(PUBLIC), library(LIBRARY), all_credits()
    local = {}
    result = {}
    for path in paths:
        scope = scope_of(path)
        meta = {**public.get(path, {}), **own.get(path, {})}
        if scope.startswith("episode:"):
            base = path.partition("/assets/")[0]
            if base not in local:
                local[base] = credits(ROOT / base / "assets/CREDITS.md")
            row = row_for(path, local[base], base + "/")
        else:
            row = row_for(path, rows)
        if row:
            meta.update(rights(row))
        character = CHARACTER.match(path)
        info = {k: v for k, v in facts[path].items() if k != "stamp"}
        item = dict(path=path, name=meta.get("name") or Path(path).stem, type=meta.get("type") or classify(path),
                    scope=scope, format=Path(path).suffix.lower()[1:], **info)
        if character:
            item["character"] = character[1]
        item.update({k: v for k, v in meta.items() if k not in ("name", "type", "sha256")})
        if meta.get("sha256") and meta["sha256"] != info["sha256"]:
            item["changed_outside"] = True
        item["unknown"] = [k for k in ("description", *RIGHTS) if item.get(k) in (None, "")]
        result[path] = item
    return result


# ---------- tìm kiếm ----------
def search(items, query="", **filters):
    terms = words(query)
    found = []
    for item in items.values():
        if any(value and not match(item, key, value) for key, value in filters.items()):
            continue
        fields = [(3, item["name"]), (3, " ".join(item.get("tags", []))), (2, item.get("description", "")),
                  (2, TYPES[item["type"]]), (1, item["path"]),
                  (1, " ".join(str(item.get(k, "")) for k in ("character", "author", "source", "model", "usage_note")))]
        pools = [(weight, words(text), words(fold(text))) for weight, text in fields]
        score = 0
        for term in terms:
            plain = fold(term)
            best = max((weight + (2 if any(w.startswith(term) for w in exact) else 0)
                        + (1 if plain in loose else 0)
                        for weight, exact, loose in pools if any(w.startswith(plain) for w in loose)), default=0)
            if not best:
                break
            score += best
        else:
            found.append((-score, item["path"]))
    return [items[path] for _, path in sorted(found)]


def match(item, key, value):
    if key == "episode":
        return item["scope"] == "episode:" + value
    if key == "tag":
        return fold(value) in map(fold, item.get("tags", []))
    if key == "license" and fold(value) in ("chua ro", "unknown"):
        return "license" in item["unknown"]
    if key in ("type", "scope"):
        return item[key] == value
    return fold(value) in fold(item.get(key, ""))


# ---------- nơi dùng ----------
def blank():
    return dict(scenes=set(), segments=set(), roles=set(), possible=set(), versions=set(), versions_without_copy=set())


def quoted(stem, text):
    return stem in text and re.search(r"""[`"']""" + re.escape(stem) + r"""(?:\.png)?[`"']""", text) is not None


class Usage:
    """Who needs each file. Anything that cannot be proven stays 'possible' and is never called unused."""

    def __init__(self, paths):
        self.paths = set(paths)
        self.episodes, self.toolkit, self.profiles, self.uncertain = {}, {}, {}, {}
        self.toolkit_references()
        for folder in episodes():
            key = episode_key(folder)
            try:
                self.episode(folder, key)
            except (ValueError, OSError, KeyError, TypeError, AttributeError) as error:
                self.uncertain[key] = f"Chưa đọc đủ hồ sơ tập: {error}"
        for folder in profiles():
            try:
                data = pm.read_json(folder / "profile.json")
            except (ValueError, OSError):
                # A damaged profile may still need every file in its folder.
                prefix = folder.relative_to(ROOT).as_posix() + "/"
                for path in self.paths:
                    if path.startswith(prefix):
                        self.profiles.setdefault(path, set()).add(folder.name)
                continue
            for field in pm.ASSETS:
                if isinstance(data.get(field), str):
                    self.profiles.setdefault(f".local/profiles/{folder.name}/{data[field]}", set()).add(folder.name)
            if data.get("font"):
                self.profiles.setdefault("01_Brand/Fonts/" + str(data["font"]), set()).add(folder.name)

    def toolkit_references(self):
        texts = {}
        sources = [*(ROOT / "scripts").glob("*.py"), *(ROOT / "docs").rglob("*.md"),
                   *(ROOT / ".claude/skills").glob("video-*/**/*.md"), *(ROOT / "config").glob("*.json"),
                   *[ROOT / n for n in ("CLAUDE.md", "AGENTS.md", "README.md", "release/files.txt")]]
        for name in SHARED:
            sources += [p for ext in ("md", "json", "js") for p in (ROOT / name).rglob("*." + ext)]
        for path in sources:
            relative = path.relative_to(ROOT).as_posix()
            if path.is_file() and not path.is_symlink() and relative != PUBLIC:
                try:
                    texts[relative] = path.read_text(encoding="utf-8-sig")
                except (UnicodeError, OSError):
                    pass
        shared = [p for p in self.paths if scope_of(p) in ("shared", "personal")]
        names = [Path(p).name for p in shared]
        builtin = {p for p, meta in library(PUBLIC).items() if meta.get("builtin")}
        for path in shared:
            name, folder = Path(path).name, Path(path).parent.as_posix()
            own = folder.replace("/" + PERSONAL, "")
            unique = names.count(name) == 1
            stem = Path(path).stem
            hits = ["thành phần của bộ công cụ"] if path in builtin else []
            for source, text in texts.items():
                if source == path:
                    continue
                here = Path(source).parent.as_posix() in (folder, own)
                if (path in text or ((unique or here) and name in text and re.search(rf"(?<![\w.-]){re.escape(name)}(?![\w-])", text))
                        or (here and quoted(stem, text))
                        or (PERSONAL not in path and folder.count("/") >= 2
                            and folder in text and re.search(re.escape(folder) + r"(?![\w-])", text))):
                    hits.append(source)
            if hits:
                self.toolkit[path] = sorted(hits)

    def of(self, path, key):
        return self.episodes.setdefault(path, {}).setdefault(key, blank())

    def episode(self, folder, key):
        base = folder.relative_to(ROOT).as_posix() + "/"

        def full(name):
            return name if fp.is_shared(name) else base + name

        board = dep.read(folder, "storyboard.md")
        docs = {p.name: p.read_text(encoding="utf-8-sig") for p in sorted(folder.glob("*.md"))
                if p.is_file() and not p.is_symlink()}
        code = "\n".join(p.read_text(encoding="utf-8-sig", errors="replace")
                         for p in sorted((folder / "hf").rglob("*.py")) if "node_modules" not in p.parts)
        settings = "\n".join(p.read_text(encoding="utf-8-sig", errors="replace") for p in sorted(folder.glob("*.json"))
                             if not p.name.startswith(("production.manifest", "project.state")))
        if DYNAMIC.search(code):
            self.uncertain[key] = "Mã dựng ghép tên ảnh lúc chạy, cần kiểm tra bằng tay."
        try:
            nodes = dep.graph(folder, board) if board else {}
        except (ValueError, OSError, KeyError, TypeError) as error:
            nodes = {}
            self.uncertain[key] = f"Chưa phân tích được storyboard: {error}"
        holders = {}
        for name, node in nodes.items():
            if name.startswith("segment."):
                for scene in node["scenes"]:
                    holders[scene] = node["segment"]
        for name, node in nodes.items():
            for link in node["deps"]:
                if not link.startswith("asset."):
                    continue
                for file in nodes[link]["files"]:
                    entry = self.of(full(file), key)
                    if node.get("scene"):
                        entry["scenes"].add(node["scene"])
                        if node["scene"] in holders:
                            entry["segments"].add(holders[node["scene"]])
                    else:
                        entry["roles"].add(ROLES.get(name.split(".")[0], name))
        front = " ".join(str(v) for k, v in {**frontmatter(docs.get("brief.md", "")), **frontmatter(board)}.items()
                         if k.startswith(("host", "character")))
        used_credits = {r["file"] for r in credits(folder / "assets/CREDITS.md")}
        for path in self.paths:
            mine = path.startswith(base)
            if not mine and scope_of(path) not in ("shared", "personal"):
                continue
            name = path[len(base):] if mine else path
            stem, picture = Path(path).stem, path.startswith("02_Assets/") and path.endswith(".png")
            found = set()
            if name in code or name in settings or (Path(path).suffix.lower() in IMAGES + AUDIO and quoted(stem, code)
                                                    and not (picture and self.overridden(folder, stem))):
                self.of(path, key)["roles"].add("mã dựng hoặc cấu hình")
            character = CHARACTER.match(path)
            if character and re.search(rf"(?<![\w-]){re.escape(character[1])}(?![\w-])", front):
                self.of(path, key)["roles"].add("nhân vật của tập")
            for doc, text in docs.items():
                if name in text or (picture and quoted(stem, text) and not self.overridden(folder, stem)):
                    found.add(doc)
            if not mine and name in used_credits:
                found.add("assets/CREDITS.md")
            if mine and re.match(r"assets/(?:images|video|audio)/(?:s\d{2}|thumb|cover|profile-)", name):
                found.add("tên tệp theo quy ước")
            if found and not (path in self.episodes and key in self.episodes[path]
                              and (self.episodes[path][key]["scenes"] or self.episodes[path][key]["roles"])):
                self.of(path, key)["possible"] |= found
        self.versions(folder, key, base)

    @staticmethod
    def overridden(folder, stem):
        """An episode image with this name hides the shared one."""
        return any((folder / "assets/images" / (stem + end)).is_file() for end in ("-fur.png", ".png"))

    def versions(self, folder, key, base):
        if not (folder / "versions").is_dir():
            return
        import version_manager as vm
        listing = vm.index(folder)
        for number in sorted(map(int, listing["versions"])):
            view = vm.View(folder, number)
            board = view.text("storyboard.md")
            names = set(dep.refs(board))
            music = frontmatter(board).get("bgm", "none")
            if music not in ("", "none"):
                names.add(fp.music_path(folder, music))
            for name in names:
                if fp.is_shared(name):
                    for path in self.paths:
                        if path == name or path.startswith(name.rstrip("/") + "/"):
                            self.of(path, key)["versions"].add(number)
            for name, entry in view.files.items():
                if name.startswith("assets/") and base + name in self.paths:
                    self.of(base + name, key)["versions"].add(number)
                    if not vm.stored(folder, entry):
                        self.of(base + name, key)["versions_without_copy"].add(number)

    def report(self, path):
        used, possible = [], []
        for name in self.toolkit.get(path, []):
            used.append("bộ công cụ: " + name)
        for name in sorted(self.profiles.get(path, [])):
            used.append("hồ sơ kênh: " + name)
        detail = {}
        for key, entry in sorted(self.episodes.get(path, {}).items()):
            detail[key] = {k: sorted(v) for k, v in entry.items() if v}
            if entry["scenes"] or entry["roles"]:
                used.append(f"tập {key}: " + ", ".join([*(["cảnh " + ", ".join(sorted(entry["scenes"]))]
                                                         if entry["scenes"] else []), *sorted(entry["roles"])]))
                continue
            if entry["possible"]:
                possible.append(f"tập {key}: nhắc tới trong {', '.join(sorted(entry['possible']))}")
        for key, entry in sorted(self.episodes.get(path, {}).items()):
            # A stored version keeps its own copy of episode files, but only names shared ones.
            open_versions = entry["versions_without_copy"] if path.startswith("06_Projects/") else entry["versions"]
            if open_versions:
                possible.append(f"tập {key}: phiên bản " + ", ".join(f"v{n}" for n in sorted(open_versions))
                                + " còn cần tệp này")
        own = scope_of(path)[8:] if path.startswith("06_Projects/") else None
        for key, reason in sorted(self.uncertain.items()):
            if own in (None, key) and not path.startswith(".local/"):
                possible.append(f"tập {key}: {reason}")
        status = "used" if used else "check" if possible else "unused"
        return dict(path=path, status=status, used=used, possible=possible, episodes=detail)


# ---------- báo cáo ----------
def duplicates(items):
    groups = {}
    for item in items.values():
        if item["size"]:
            groups.setdefault(item["sha256"], []).append(item["path"])
    same = [dict(files=g, wasted_bytes=items[g[0]]["size"] * (len(g) - 1),
                 note="Bản sao hồ sơ kênh trong tập là chủ đích, giữ lại."
                 if any("/profile-" in p for p in g) else "Xem nơi dùng trước khi bỏ bản nào.")
            for g in groups.values() if len(g) > 1]
    hints = {}
    for item in items.values():
        ext = Path(item["path"]).suffix.lower()
        if ext in AUDIO + VIDEO and item.get("duration", 0) >= 1:
            key = ("cùng thời lượng và khung hình", ext in VIDEO, item["duration"], item.get("width"), item.get("height"))
        elif ext in IMAGES and item.get("width"):
            key = ("cùng tên và kích thước", fold(COPY.sub("", Path(item["path"]).stem)), item["width"], item["height"])
            if key[1] in ("sheet",) or re.fullmatch(r"s\d{2}|thumb|cover", key[1]):
                continue
        else:
            continue
        hints.setdefault(key, []).append(item["path"])
    similar = [dict(files=g, reason=k[0]) for k, g in hints.items()
               if len({items[p]["sha256"] for p in g}) > 1]
    return dict(identical=same, similar=similar, name_conflicts=conflicts(items))


def conflicts(items):
    """Shared PNGs that hf_kit looks up by name only. The first folder wins silently."""
    names = {}
    for path in items:
        if path.startswith("02_Assets/") and path.endswith(".png"):
            names.setdefault(Path(path).stem, []).append(path)
    return {name: paths for name, paths in sorted(names.items()) if len(paths) > 1}


def licenses(items, slug=None):
    rows = all_credits()
    trashed = {r["path"] for r in trash()}
    missing, companions, review, episode = [], [], [], {}
    for path, item in items.items():
        if item["scope"] in ("shared", "personal") and Path(path).suffix.lower() != ".md" and item["type"] != "template":
            if not row_for(path, rows):
                (companions if item["type"] == "data" else missing).append(path)
    for row in rows:
        if flags(row):
            review.append(dict(file=row["file"], notes=flags(row)))
    absent = [dict(file=r["file"], in_trash=r["file"] in trashed) for r in rows
              if r["file"].startswith(tuple(d + "/" for d in SHARED)) and "*" not in r["file"]
              and not (ROOT / r["file"]).exists()]
    for folder in episodes():
        key = episode_key(folder)
        if slug and key != slug:
            continue
        found = episode_warnings(folder)
        if found:
            episode[key] = found
    return dict(missing_rows=missing, companions_without_row=companions, listed_but_missing=absent, needs_review=review,
                credit_required=[p for p, i in items.items() if i.get("credit_required")], episodes=episode)


def episode_warnings(folder):
    """Fast check for video-status: referenced files and their rows only, no hashing and no writes."""
    try:
        nodes = dep.graph(folder) if dep.read(folder, "storyboard.md") else {}
        used = sorted({f for name, node in nodes.items() if name.startswith("asset.") for f in node["files"]})
        rows = credits(folder / "assets/CREDITS.md")
        shared = all_credits()
    except (ValueError, OSError, KeyError, TypeError) as error:
        return [f"Chưa kiểm tra được tài nguyên: {error}"]
    found = []
    absent = [p for p in used if not ((ROOT if fp.is_shared(p) else folder) / p).is_file()]
    if absent:
        found.append("Thiếu tệp: " + ", ".join(absent[:5]) + (f" và {len(absent) - 5} tệp khác" if len(absent) > 5 else ""))
    present = [p for p in used if p not in absent]
    # Fonts have shared licence rows. Notes such as brand.md never appear in the film.
    unlisted = [p for p in present if not row_for(p, rows, "assets/") and not p.lower().endswith((*FONTS, ".md"))]
    if unlisted:
        found.append(f"Chưa ghi nguồn trong assets/CREDITS.md: {', '.join(unlisted[:5])}"
                     + (f" và {len(unlisted) - 5} tệp khác" if len(unlisted) > 5 else ""))
    for path in present:
        row = row_for(path, rows, "assets/") or (row_for(path, shared) if fp.is_shared(path) else None)
        notes = set(flags(row) if row else [])
        if fp.is_shared(path):
            notes |= set(flags(row_for(path, shared) or {"license": "có"}))
        if notes:
            found.append(f"{path}: {'; '.join(sorted(notes))}")
    return found


def character_problems():
    found = {}
    root = ROOT / "02_Assets/Characters"
    for folder in [f for place in (root, root / PERSONAL) if place.is_dir() for f in sorted(place.iterdir())]:
        if not folder.is_dir() or folder.name.startswith((".", PERSONAL)):
            continue
        notes = []
        if not (folder / "character.md").is_file():
            notes.append("Thiếu character.md mô tả cố định.")
        wanted = {"sheet.png"}
        for name in ("manifest.json", "rig.json"):
            if not (folder / name).is_file():
                continue
            try:
                data = pm.read_json(folder / name)
                if name == "manifest.json":
                    wanted = {data[k] for k in ("sheet", "atlas") if isinstance(data.get(k), str)}
                else:
                    wanted |= {f"{pose}.png" for pose in {**data.get("rigs", {}), **data.get("faces", {})}}
                    wanted |= {f"{pose}-{kind}.png" for pose, kinds in data.get("faces", {}).items() for kind in kinds}
            except (ValueError, OSError, AttributeError, TypeError):
                notes.append(f"{name} không đọc được.")
        absent = sorted(n for n in wanted if not (folder / n).is_file())
        if absent:
            notes.append("Thiếu ảnh: " + ", ".join(absent))
        if notes:
            found[folder.name] = notes
    return found


def check(items):
    entries = {**library(PUBLIC), **library(LIBRARY)}
    by_hash = {i["sha256"]: p for p, i in items.items()}
    trashed = {r["path"] for r in trash()}
    lost = [dict(path=p, moved_to=by_hash.get(m.get("sha256"))) for p, m in entries.items()
            if p not in items and p not in trashed]
    broken = {}
    for folder in profiles():
        try:
            data = pm.read_json(folder / "profile.json")
            notes = [f"Thiếu {k}: {data[k]}" for k in pm.ASSETS if data.get(k) and not (folder / str(data[k])).is_file()]
            if data.get("font") and not (ROOT / "01_Brand/Fonts" / str(data["font"])).is_file():
                notes.append(f"Thiếu font: {data['font']}")
        except (ValueError, OSError) as error:
            notes = [str(error)]
        if notes:
            broken[folder.name] = notes
    return dict(profiles=broken, characters=character_problems(), metadata_without_file=lost,
                changed_outside=[p for p, i in items.items() if i.get("changed_outside")],
                name_conflicts=conflicts(items), skipped_links=files()[1])


def weight(path):
    total = 0
    for base, dirs, names in os.walk(path):
        dirs[:] = [d for d in dirs if not (Path(base) / d).is_symlink()]
        for name in names:
            try:
                total += (Path(base) / name).lstat().st_size
            except OSError:
                pass
    return total


def storage(items):
    kinds, places, proposals = {}, {}, []
    for item in items.values():
        kinds[item["type"]] = kinds.get(item["type"], 0) + item["size"]
    usage = Usage(items)

    def propose(level, target, size, advice):
        if size:
            proposals.append(dict(level=level, target=target, bytes=size, advice=advice))

    for folder in episodes():
        key = episode_key(folder)
        places[key] = {d: weight(folder / d) for d in ("assets", "hf", "tmp", "output", "versions") if (folder / d).is_dir()}
        base = folder.relative_to(ROOT).as_posix()
        busy = (folder / "tmp/reuse/write.lock").exists()
        if not busy:
            propose("safe", base + "/tmp/reuse/staging", weight(folder / "tmp/reuse/staging"),
                    "Tệp dở của lần dựng bị ngắt. Có thể bỏ khi không có lệnh dựng nào đang chạy.")
        propose("review", base + "/tmp/reuse/previous", weight(folder / "tmp/reuse/previous"),
                "Bản trước của tệp đã thay. Bỏ khi đã hài lòng với bản hiện tại.")
        propose("review", base + "/versions", places[key].get("versions", 0),
                "Dùng video-version để xem và bỏ từng phiên bản, không xóa tay.")
        brief = frontmatter((folder / "brief.md").read_text(encoding="utf-8-sig")) if (folder / "brief.md").is_file() else {}
        if brief.get("status") == "exported" or key.startswith("_archive/"):
            propose("careful", base + "/tmp", places[key].get("tmp", 0),
                    "Tập đã xong. Bỏ tmp thì lần sửa sau phải tạo lại giọng và clip.")
    for path, item in items.items():
        if item["scope"] != "shared" and usage.report(path)["status"] == "unused":
            propose("review", path, item["size"], "Chưa thấy nơi dùng. Xem tệp rồi chuyển vào thùng rác nếu đồng ý.")
    for group in duplicates(items)["identical"]:
        if "chủ đích" not in group["note"]:
            propose("review", group["files"], group["wasted_bytes"], "Trùng nội dung. Chọn bản giữ lại.")
    if not (ROOT / LOCAL / ".lock").exists():
        propose("safe", STAGING, weight(ROOT / STAGING), "Tệp dở của lần thêm bị ngắt.")
    propose("careful", TRASH, weight(ROOT / TRASH), "Thùng rác. Bạn tự xóa thư mục này khi chắc chắn không cần khôi phục.")
    propose("review", "dist", weight(ROOT / "dist"), "Bản xem thử đã đóng gói, tạo lại được.")
    return dict(by_type=dict(sorted(kinds.items(), key=lambda x: -x[1])), episodes=places,
                exports_bytes=weight(ROOT / "07_Exports"), free_bytes=shutil.disk_usage(ROOT).free, proposals=proposals)


# ---------- thay đổi có xem trước ----------
@contextmanager
def locked():
    root = at(LOCAL)
    root.mkdir(parents=True, exist_ok=True)
    try:
        (root / ".lock").mkdir()
    except FileExistsError:
        raise ValueError("Thư viện đang được ghi. Kiểm tra .local/assets/.lock.") from None
    try:
        yield
    finally:
        (root / ".lock").rmdir()


def known(path):
    path = Path(path).as_posix()
    paths = files()[0]
    if path not in paths:
        raise ValueError(f"Không có trong danh mục: {path}. Dùng đường dẫn từ kết quả tìm kiếm.")
    return path, paths


def content(name):
    path = at(name)
    return path.read_bytes() if path.is_file() else None


def put(name, data):
    """Replace a small file atomically, or remove it when there was none before."""
    path = at(name)
    if data is None:
        path.unlink(missing_ok=True)
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=path.parent) as temp:
        (Path(temp) / "new").write_bytes(data)
        (Path(temp) / "new").replace(path)


def seal(plan, *names):
    """A preview token covering the plan and every small file that applying it would touch."""
    plan["token"] = digest([plan, [[n, digest((content(n) or b"").hex())] for n in names]])
    return plan


HEADER = ("# Nguồn và giấy phép — tài nguyên cá nhân\n\nTệp này chỉ nằm trên máy bạn và không vào Git.\n\n"
          "| File | Nguồn (link) | Tác giả | Giấy phép | Cần ghi công? | Ngày thêm |\n|---|---|---|---|---|---|\n")


def with_row(name, row):
    """CREDITS bytes with one row added after the last row of its table. Other bytes stay as they are."""
    raw = content(name)
    text = raw.decode("utf-8") if raw is not None else HEADER
    if any(r["file"] == cells(row)[0] for r in credits(at(name))):
        return raw
    end = "\r\n" if "\r\n" in text else "\n"
    lines = text.splitlines(keepends=True)
    start = next((i for i, l in enumerate(lines) if l.startswith("|") and cells(l)[0].lower() == "file"), None)
    if start is None:
        raise ValueError(f"{name} không còn bảng có cột File.")
    last = start
    while last + 1 < len(lines) and lines[last + 1].lstrip().startswith("|"):
        last += 1
    if not lines[last].endswith(("\n", "\r\n")):
        lines[last] += end
    lines.insert(last + 1, row + end)
    return "".join(lines).encode("utf-8")


def make_row(path, meta):
    values = [path, meta["source"], meta["author"], meta["license"], "Có" if meta["credit_required"] else "Không",
              datetime.now().strftime("%Y-%m-%d")]
    return "| " + " | ".join(str(v).replace("|", "\\|") for v in values) + " |"


def plan_add(file, kind=None, name=None, character=None, public=False, replaces=None, **meta):
    given = Path(os.path.abspath(file if Path(file).is_absolute() else ROOT / file))
    if given.is_symlink() or not given.is_file() or given.name.startswith("."):
        raise ValueError("Chọn một tệp thật, không phải liên kết hay tệp ẩn.")
    items = catalog()
    real = given.resolve()
    origin = real.relative_to(ROOT).as_posix() if real.is_relative_to(ROOT) else None
    before = items.get(origin, {})
    old = None
    if replaces:
        replaces, _ = known(replaces)
        old = items[replaces]
        if old["scope"] not in ("shared", "personal"):
            raise ValueError("Chỉ tạo bản thay cho tài nguyên trong thư viện chung.")
        kind, character, name = kind or old["type"], character or old.get("character"), name or old["name"]
    kind = kind or before.get("type")
    if kind not in FOLDERS:
        raise ValueError("Loại này thêm bằng tay theo docs/assets.md." if kind in TYPES else "Chọn loại tài nguyên.")
    ext = given.suffix.lower()
    allowed = {"music": AUDIO, "sfx": (".wav",), "voice": AUDIO, "video": VIDEO, "overlay": IMAGES + VIDEO,
               "prompt": (".md", ".txt")}.get(kind, IMAGES)
    if ext not in allowed:
        raise ValueError(f"{TYPES[kind]} cần tệp {', '.join(allowed)}.")
    inherited = {k: v for k, v in (old or {}).items() if k in ("description", "tags", "usage", "usage_note")}
    inherited.update({k: before[k] for k in spec() if k in before and k not in ("builtin", "sha256", "type")})
    fields = {**inherited, **{k: v for k, v in meta.items() if v is not None}, "name": name or before.get("name") or given.stem}
    lacking = [k for k in RIGHTS if fields.get(k) in (None, "") or (isinstance(fields[k], str) and UNKNOWN.match(fields[k]))]
    if lacking:
        labels = dict(source="nguồn", author="tác giả", license="giấy phép", credit_required="cần ghi công hay không")
        raise ValueError("Cần xác nhận " + ", ".join(labels[k] for k in lacking) + " trước khi đưa vào thư viện.")
    folder = FOLDERS[kind]
    stem = slugify(fields["name"])
    if kind == "character":
        if not character or not (ROOT / folder / pm.slug(character)).is_dir():
            raise ValueError("Chọn nhân vật đã có trong 02_Assets/Characters. Nhân vật mới cần character.md trước.")
        folder += "/" + character
        fields["character"] = character
        if not stem.startswith(character + "-"):
            stem = f"{character}-{stem}"
    if old:
        base = re.sub(r"-v\d+$", "", Path(replaces).stem)
        folder = Path(replaces).parent.as_posix().replace("/" + PERSONAL, "")
        number = 2
        while any(Path(p).stem == f"{base}-v{number}" for p in items):
            number += 1
        stem = f"{base}-v{number}"
    if not stem:
        raise ValueError("Tên cần có chữ hoặc số.")
    target = f"{folder}/{'' if public else PERSONAL + '/'}{stem}{ext}"
    stamp = sha(given)
    twin = next((p for p, i in items.items() if i["sha256"] == stamp and i["scope"] in ("shared", "personal")), None)
    if twin and not (public and i_personal(twin)):
        raise ValueError(f"Thư viện đã có tệp giống hệt: {twin}")
    if (ROOT / target).exists():
        raise ValueError(f"Đã có {target}. Chọn tên khác hoặc dùng --replaces.")
    clash = [p for p in conflicts({**{p: 1 for p in items if p != twin}, target: 1}).get(stem, []) if p != target]
    if clash and target.startswith("02_Assets/"):
        raise ValueError(f"Tên {stem} đã dùng ở {clash[0]}, bước dựng có thể lấy nhầm. Chọn tên khác.")
    if ext in TEXTS:
        if pm.SECRET.search(given.read_text(encoding="utf-8-sig")):
            raise ValueError("Tệp có vẻ chứa thông tin xác thực.")
    elif ext != ".svg" and not fp.valid(given):
        raise ValueError("Không đọc được media. Kiểm tra lại tệp.")
    if shutil.disk_usage(ROOT).free < given.stat().st_size + 500 * 1024 * 1024:
        raise ValueError("Không đủ dung lượng. Chưa thay đổi gì.")
    fields.update(type=kind, sha256=stamp)
    if not public and origin:
        fields["origin"] = scope_of(origin)
    else:
        fields.pop("origin", None)
    check_fields(fields)
    book = CREDITS if public else OWN_CREDITS
    store = PUBLIC if public else LIBRARY
    notes = []
    if public:
        notes.append("Tệp, metadata và dòng nguồn sẽ vào Git ở lần commit tới. Danh sách phát hành không tự đổi.")
    if old:
        notes.append(f"Giữ nguyên {replaces}. Đổi đường dẫn trong storyboard của tập muốn dùng bản mới rồi duyệt lại.")
    if fields.get("usage") == "reference":
        notes.append("Chỉ dùng tham khảo, không đưa vào video.")
    row = make_row(target, fields)
    return seal(dict(action="add", source=origin or given.name, target=target, bytes=given.stat().st_size,
                     visibility="public" if public else "personal", metadata=fields, credits_file=book, credits_row=row,
                     library=store, notes=notes), book, store)


def i_personal(path):
    return PERSONAL in path.split("/")


def add(file, token, **options):
    with locked():
        plan = plan_add(file, **options)
        confirm(plan, token)
        given = Path(file) if Path(file).is_absolute() else ROOT / file
        target = at(plan["target"])
        saved = {n: content(n) for n in (plan["credits_file"], plan["library"])}
        made = not target.parent.exists()
        target.parent.mkdir(parents=True, exist_ok=True)
        try:
            # Outside the library folders, so leftovers of a killed run are never taken for assets.
            at(STAGING).mkdir(exist_ok=True)
            with tempfile.TemporaryDirectory(dir=at(STAGING)) as temp:
                copy = Path(temp) / target.name
                shutil.copyfile(given, copy)
                if sha(copy) != plan["metadata"]["sha256"]:
                    raise ValueError("Tệp nguồn thay đổi khi sao chép.")
                # The file goes last: an interrupted run can be repeated and never leaves an unlicensed file.
                put(plan["credits_file"], with_row(plan["credits_file"], plan["credits_row"]))
                save_library(plan["library"], {**library(plan["library"]), plan["target"]: plan["metadata"]})
                move(copy, target, plan["metadata"]["sha256"])
        except BaseException:
            for name, data in saved.items():
                put(name, data)
            if made:
                try:
                    target.parent.rmdir()
                except OSError:
                    pass
            raise
        return dict(added=plan["target"], credits_file=plan["credits_file"], notes=plan["notes"], reference=f"`{plan['target']}`")


def confirm(plan, token):
    if plan.get("blocked"):
        raise ValueError(plan["blocked"])
    if token != plan["token"]:
        raise ValueError("Tệp hoặc nơi dùng đã thay đổi. Xem trước lại.")


def guard(path, paths, accept):
    """Dependents of a file about to leave its path."""
    state = Usage(paths).report(path)
    result = dict(path=path, sha256=sha(ROOT / path), usage={k: state[k] for k in ("status", "used", "possible")},
                  accept_possible=accept)
    if path.startswith("06_Projects/"):
        folder = ROOT / path.partition("/assets/")[0]
        if any((folder / n).exists() for n in ("tmp/reuse/write.lock", ".state.lock")):
            result["blocked"] = "Tập đang được dựng hoặc ghi. Thử lại sau."
            return result
    if state["used"]:
        result["blocked"] = "Đang được dùng: " + "; ".join(state["used"][:6]) + ". Tạo bản mới bằng --replaces thay vì sửa tệp này."
    elif state["possible"] and not accept:
        result["blocked"] = ("Chưa chắc là không dùng: " + "; ".join(state["possible"][:6])
                             + ". Kiểm tra các nơi này, chỉ thêm --accept-possible khi người dùng đồng ý.")
    return result


def plan_remove(path, accept=False):
    path, paths = known(path)
    plan = dict(action="remove", **guard(path, paths, accept), bytes=(ROOT / path).stat().st_size,
                notes=["Tệp chuyển vào thùng rác cục bộ và khôi phục được. Dung lượng chưa giảm.",
                       "Dòng nguồn trong CREDITS.md được giữ nguyên."])
    return seal(plan, LIBRARY, PUBLIC)


def move(source, target, stamp):
    target.parent.mkdir(parents=True, exist_ok=True)
    try:
        os.link(source, target)      # fails instead of overwriting when the target appeared meanwhile
    except FileExistsError:
        raise ValueError("Đích đã có tệp.") from None
    except OSError:
        with target.open("xb") as out, source.open("rb") as data:
            shutil.copyfileobj(data, out)
    if sha(target) != stamp:
        target.unlink()
        raise ValueError("Tệp thay đổi khi di chuyển.")
    try:
        source.unlink()
    except OSError:
        target.unlink()
        raise


def remove(path, token, accept=False):
    with locked():
        plan = plan_remove(path, accept)
        confirm(plan, token)
        path = plan["path"]
        code = datetime.now(timezone.utc).strftime("%Y%m%d-") + uuid.uuid4().hex[:8]
        folder = at(f"{TRASH}/{code}")
        metas = {name: library(name) for name in (LIBRARY, PUBLIC)}
        record = dict(id=code, path=path, file=Path(path).name, sha256=plan["sha256"], bytes=plan["bytes"],
                      time=datetime.now(timezone.utc).isoformat(),
                      metadata={name: entries[path] for name, entries in metas.items() if path in entries})
        pm.write_json(folder / "record.json", record)
        try:
            move(ROOT / path, folder / record["file"], plan["sha256"])
        except BaseException:
            if (ROOT / path).is_file():
                shutil.rmtree(folder)
            raise
        for name, entries in metas.items():
            if entries.pop(path, None) is not None:
                save_library(name, entries)
        return dict(removed=path, trash_id=code)


def trash():
    root = ROOT / TRASH
    rows = []
    for item in sorted(root.glob("*/record.json")) if root.is_dir() else []:
        try:
            row = pm.read_json(item)
            fp.inside(item.parent, row["file"])
            if (item.parent / row["file"]).is_file() and re.fullmatch(r"[\w-]+", row["id"]) and row["id"] == item.parent.name:
                rows.append({k: row[k] for k in ("id", "path", "file", "sha256", "bytes", "time", "metadata")})
        except (ValueError, OSError, KeyError, TypeError):
            continue
    return rows


def restore(code):
    with locked():
        row = next((r for r in trash() if r["id"] == code), None)
        if not row:
            raise ValueError("Không có mục này trong thùng rác.")
        path = row["path"]
        if (not path.startswith(tuple(d + "/" for d in SHARED)) and "/assets/" not in path and "/audio/" not in path
                or Path(path).name != row["file"]):
            raise ValueError("Bản ghi thùng rác không hợp lệ.")
        target = at(path)
        if target.exists():
            raise ValueError(f"Đã có tệp khác tại {path}. Đổi tên tệp đó trước.")
        move(at(f"{TRASH}/{code}/{row['file']}"), target, row["sha256"])
        for name, meta in row["metadata"].items():
            if name in (LIBRARY, PUBLIC):
                save_library(name, {**library(name), path: check_fields(meta)})
        (ROOT / TRASH / code / "record.json").unlink()
        (ROOT / TRASH / code).rmdir()
        return dict(restored=path)


def plan_rename(path, name, accept=False):
    path, paths = known(path)
    old = Path(path)
    stem = slugify(Path(name).stem if Path(name).suffix.lower() == old.suffix.lower() else name)
    target = (old.parent / (stem + old.suffix)).as_posix()
    if not stem or target == path:
        raise ValueError("Chọn tên mới khác tên hiện tại.")
    plan = dict(action="rename", target=target, **guard(path, paths, accept), notes=[])
    if (ROOT / target).exists():
        plan["blocked"] = f"Đã có {target}."
    clash = [p for p in conflicts({**{p: 1 for p in paths if p != path}, target: 1}).get(stem, []) if p != target]
    if clash and target.startswith("02_Assets/"):
        plan["blocked"] = f"Tên {stem} đã dùng ở {clash[0]}."
    book = OWN_CREDITS if i_personal(path) else CREDITS if scope_of(path) == "shared" else None
    row = row_for(path, credits(ROOT / book)) if book else None
    if row and row["file"] == path:
        plan["credits_file"] = book
        plan["notes"].append("Dòng nguồn cá nhân được đổi theo tên mới." if book == OWN_CREDITS else
                             "Thêm một dòng nguồn cho tên mới, dòng cũ giữ nguyên để bạn tự rà.")
    elif not book:
        plan["notes"].append("Cập nhật tên trong assets/CREDITS.md của tập nếu đã ghi.")
    return seal(plan, LIBRARY, PUBLIC, *([book] if book else []))


def rename(path, name, token, accept=False):
    with locked():
        plan = plan_rename(path, name, accept)
        confirm(plan, token)
        path, target = plan["path"], plan["target"]
        names = [LIBRARY, PUBLIC] + ([plan["credits_file"]] if "credits_file" in plan else [])
        saved = {n: content(n) for n in names}
        try:
            for store in (LIBRARY, PUBLIC):
                entries = library(store)
                if path in entries:
                    entries[target] = entries.pop(path)
                    save_library(store, entries)
            if "credits_file" in plan:
                book = plan["credits_file"]
                lines = saved[book].decode("utf-8").splitlines(keepends=True)
                number = row_for(path, credits(ROOT / book))["line"] - 1
                line = lines[number].replace(path, target, 1)
                if book == OWN_CREDITS:
                    lines[number] = line
                    put(book, "".join(lines).encode("utf-8"))
                else:
                    put(book, with_row(book, line.rstrip("\r\n")))
            move(ROOT / path, ROOT / target, plan["sha256"])
        except BaseException:
            for item, data in saved.items():
                put(item, data)
            raise
        return dict(renamed=path, to=target, notes=plan["notes"])


def set_meta(path, values, clear=()):
    """Personal notes on any asset. They never reach Git, even for shared files."""
    path, _ = known(path)
    item = catalog([path])[path]
    fixed = [k for k in RIGHTS if k in values]
    if fixed and item["scope"] in ("shared", "personal") and row_for(path, all_credits()):
        raise ValueError("Nguồn và giấy phép của tệp này nằm trong CREDITS.md. Sửa dòng đó để có một nơi đối chiếu.")
    check_fields(values)
    with locked():
        entries = library(LIBRARY)
        entry = {k: v for k, v in entries.get(path, {}).items() if k not in clear}
        entry.update(values)
        if Path(path).suffix.lower() not in TEXTS:
            entry["sha256"] = item["sha256"]
        entries[path] = entry
        save_library(LIBRARY, entries)
    return catalog([path])[path]


def show(path):
    path, paths = known(path)
    item = catalog([path])[path]
    item["used_by"] = Usage(paths).report(path)
    if item["scope"] in ("shared", "personal"):
        item["reference"] = f"`{path}`"
        values = [path, "…", *[str(item.get(k) or "chưa rõ").replace("|", "\\|") for k in ("source", "author", "license")],
                  {True: "Có", False: "Không"}.get(item.get("credit_required"), "chưa rõ")]
        item["episode_credits_row"] = "| " + " | ".join(values) + " |"
    return item


# ---------- lệnh ----------
def brief(item):
    keep = ("path", "name", "type", "scope", "description", "tags", "character", "width", "height", "duration",
            "size", "license", "unknown")
    return {k: item[k] for k in keep if item.get(k) not in (None, "", [])}


def main():
    if sys.platform == "win32":
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)

    def command(name, *positional, help=None):
        sub = commands.add_parser(name, help=help)
        for item in positional:
            sub.add_argument(item)
        return sub

    def describe(sub):
        for key in ("description", "source", "author", "license", "usage-note", "model", "prompt", "seed"):
            sub.add_argument("--" + key)
        sub.add_argument("--credit", choices=("yes", "no"), help="Có cần ghi công không")
        sub.add_argument("--usage", choices=("commercial", "noncommercial", "internal", "reference"))
        sub.add_argument("--tag", action="append", dest="tags")
        sub.add_argument("--reference", action="append", dest="references")

    sub = commands.add_parser("search", help="Tìm tiếng Việt có dấu hoặc không dấu")
    sub.add_argument("query", nargs="*")
    sub.add_argument("--type", choices=TYPES)
    sub.add_argument("--scope", choices=("shared", "personal"))
    for key in ("tag", "license", "character", "episode"):
        sub.add_argument("--" + key)
    sub.add_argument("--limit", type=int, default=30)
    command("show", "path", help="Metadata, nơi dùng và dòng nguồn cho tập")
    for name in ("duplicates", "storage", "check", "trash"):
        command(name)
    command("licenses").add_argument("--episode")
    sub = command("set", "path", help="Ghi chú cá nhân cho một tài nguyên")
    describe(sub)
    sub.add_argument("--name")
    sub.add_argument("--type", choices=TYPES)
    sub.add_argument("--clear", action="append", default=[])
    sub = command("add", "file", help="Đưa tệp vào thư viện chung")
    describe(sub)
    sub.add_argument("--name")
    sub.add_argument("--type", choices=TYPES)
    sub.add_argument("--character")
    sub.add_argument("--replaces")
    sub.add_argument("--public", action="store_true", help="Người dùng muốn tệp này vào Git và CREDITS.md công khai")
    changes = [sub, command("rename", "path", "new_name"), command("remove", "path")]
    for sub in changes[1:]:
        sub.add_argument("--accept-possible", action="store_true")
    for sub in changes:
        sub.add_argument("--apply", action="store_true")
        sub.add_argument("--token")
    command("restore", "id")
    a = parser.parse_args()
    if getattr(a, "apply", False) and not a.token:
        parser.error("Xem trước để lấy token.")

    def values():
        found = {k: getattr(a, k) for k in ("name", "type", "description", "source", "author", "license", "usage_note",
                                            "model", "prompt", "seed", "usage", "tags", "references")}
        found["credit_required"] = {"yes": True, "no": False}.get(a.credit)
        return {k: " ".join(v.split()) if isinstance(v, str) and k != "source" else v
                for k, v in found.items() if v is not None}

    if a.command == "search":
        found = search(catalog(), " ".join(a.query), **{k: getattr(a, k) for k in
                                                       ("type", "scope", "tag", "license", "character", "episode")})
        result = dict(total=len(found), assets=[brief(i) for i in found[:max(a.limit, 0)]])
    elif a.command == "show":
        result = show(a.path)
    elif a.command in ("duplicates", "storage", "check"):
        result = globals()[a.command](catalog())
    elif a.command == "licenses":
        result = licenses(catalog(), a.episode)
    elif a.command == "trash":
        result = [{k: r[k] for k in ("id", "path", "bytes", "time")} for r in trash()]
    elif a.command == "set":
        result = set_meta(a.path, values(), a.clear)
    elif a.command == "add":
        options = dict(values(), character=a.character, public=a.public, replaces=a.replaces)
        options["kind"] = options.pop("type", None)
        result = add(a.file, a.token, **options) if a.apply else plan_add(a.file, **options)
    elif a.command == "rename":
        result = (rename(a.path, a.new_name, a.token, a.accept_possible) if a.apply
                  else plan_rename(a.path, a.new_name, a.accept_possible))
    elif a.command == "remove":
        result = remove(a.path, a.token, a.accept_possible) if a.apply else plan_remove(a.path, a.accept_possible)
    else:
        result = restore(a.id)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, OSError, KeyError, TypeError) as error:
        sys.exit(f"Lỗi tài nguyên: {error}")
