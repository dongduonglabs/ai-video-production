"""Phiên bản của từng tập: lưu mốc, so sánh, khôi phục và tách tập. Python 3.9+."""
import argparse
from contextlib import contextmanager
import difflib
import json
import os
from pathlib import Path
import re
import shutil
import sys
import tempfile

import production_dependencies as dep
import project_state as ps
from make_vo import frontmatter
from production_fingerprints import digest, inside, install, sha, workspace
from profile_manager import read_json, slug, write_json

STORE = "versions"
MANIFEST = "production.manifest.json"
DOCS = ("source", "research", "brief", "script", "storyboard", "review", "review-output", "segments")
# Current bookkeeping. A restore moves history forward, so these are never put back.
MANAGED = re.compile(r"(?:project\.(?:state|events)\..+|production\.manifest\.json|workflow\..+\.json|"
                     r"tmp/qa/(?:report|decisions|segment-\d+)\.json|"
                     r"profile\..+\.json|tmp/reuse/.*)")
RENDERS = "tmp/reuse/post.json"      # checksums of finished renders, compared again before every reuse
VOLATILE = (ps.STATE, ps.LOG, MANIFEST, RENDERS, "tmp/qa/report.json", "tmp/qa/decisions.json")
TEXT = (".md", ".json", ".jsonl", ".txt", ".srt", ".ass", ".html", ".css", ".js", ".py", ".sha256", ".svg")
SMALL = 5 * 1024 * 1024
RESERVE = 500 * 1024 * 1024
SKIPPED = ("versions", "tmp/reuse", "tmp/qa/preview")
GENERATED = ("output/", "tmp/", "hf/")


# ---------- kho ----------
def collect(folder):
    """{đường dẫn: [sha, dung lượng]} của tập, và các mục không theo dõi được."""
    files, skipped = {}, []
    for base, dirs, names in os.walk(folder):
        here = Path(base)
        dirs[:] = sorted(d for d in dirs if not d.startswith((".", "__")) and not (here / d).is_symlink()
                         and d != "node_modules" and (here / d).relative_to(folder).as_posix() not in SKIPPED)
        for name in sorted(names):
            path = here / name
            if name.startswith(".") or name.endswith((".bak", ".pyc")):
                continue
            relative = path.relative_to(folder).as_posix()
            try:
                inside(folder, relative)
                files[relative] = [sha(path), path.stat().st_size]
            except (ValueError, OSError):
                skipped.append(relative)
    post = folder / RENDERS
    if post.is_file():
        files[RENDERS] = [sha(post), post.stat().st_size]
    return files, skipped


def wanted(files, kind, extra=()):
    """Files whose bytes are stored. The rest is recorded by checksum only."""
    return [p for p, (_, size) in files.items()
            if p in extra or (p.endswith(TEXT) and size <= SMALL and not p.startswith("assets/refs/"))
            or (kind == "full" and not p.startswith("assets/refs/"))]


def object_path(folder, stamp):
    if not re.fullmatch("[0-9a-f]{64}", stamp):
        raise ValueError("Mã nội dung không hợp lệ.")
    return folder / STORE / "objects" / stamp[:2] / stamp


def stored(folder, entry):
    path = object_path(folder, entry[0])
    return path.is_file() and path.stat().st_size == entry[1]


def copy_checked(source, target, stamp):
    """Copy bytes, never link: FFmpeg may later rewrite the working file in place."""
    shutil.copyfile(source, target)
    if sha(target) != stamp:
        target.unlink()
        raise ValueError(f"{Path(source).name} thay đổi hoặc bị hỏng khi sao chép.")


def need_space(folder, size):
    if shutil.disk_usage(folder).free < size + RESERVE:
        raise ValueError(f"Không đủ dung lượng: cần thêm {size / 1e6:.0f} MB. Chưa thay đổi gì.")


@contextmanager
def locked(folder):
    root = folder / STORE
    if root.is_symlink():
        raise ValueError("Kho phiên bản không được là liên kết.")
    root.mkdir(exist_ok=True)
    lock = root / ".lock"
    try:
        lock.mkdir()
    except FileExistsError:
        raise ValueError("Kho phiên bản đang được ghi. Kiểm tra versions/.lock.") from None
    try:
        yield root
    finally:
        lock.rmdir()


def name_of(number):
    return f"v{number:04}.json"


def index(folder):
    path = folder / STORE / "index.json"
    data = {"schema_version": 1, "slug": folder.name, "next": 1, "versions": {}}
    if path.exists():
        data = read_json(path)
        if (data.get("schema_version") != 1 or not isinstance(data.get("versions"), dict)
                or type(data.get("next")) is not int
                or any(not re.fullmatch(r"[1-9]\d*", k) for k in data["versions"])):
            raise ValueError("Danh sách phiên bản bị hỏng. Giữ kho và đổi tên versions/index.json để lập lại.")
    # A crash between the two writes leaves a complete version file outside the index.
    for item in sorted((folder / STORE).glob("v[0-9]*.json")):
        number = re.fullmatch(r"v(\d+)\.json", item.name)
        if number and str(int(number[1])) not in data["versions"]:
            data["versions"][str(int(number[1]))] = sha(item)
            data["next"] = max(data["next"], int(number[1]) + 1)
    return data


def load(folder, number, listing=None):
    listing = listing or index(folder)
    path = folder / STORE / name_of(number)
    if str(number) not in listing["versions"] or not path.is_file():
        raise ValueError(f"Không có phiên bản v{number}.")
    if sha(path) != listing["versions"][str(number)]:
        raise ValueError(f"Tệp mô tả v{number} đã bị sửa hoặc hỏng.")
    data = read_json(path)
    if (data.get("schema_version") != 1 or data.get("id") != number or not isinstance(data.get("files"), dict)
            or not isinstance(data.get("done"), list) or not isinstance(data.get("documents"), dict)):
        raise ValueError(f"v{number} không hợp lệ.")
    for relative, entry in data["files"].items():
        if (not isinstance(entry, list) or len(entry) != 2 or type(entry[1]) is not int
                or not isinstance(entry[0], str)):
            raise ValueError(f"v{number} có tệp không hợp lệ.")
        inside(folder, relative)
        object_path(folder, entry[0])
    return data


def last_event(folder):
    lines = ps.read(folder, ps.LOG).splitlines()
    try:
        event = json.loads(lines[-1]) if lines else {}
        return event if isinstance(event, dict) else {}
    except ValueError:
        return {}


def create(folder, reason="", kind="light", trigger="manual", extra=(), restored_from=None):
    """Store a version. Identical content returns the previous version instead of a new one."""
    ps.safe(reason)
    with locked(folder) as root:
        files, skipped = collect(folder)
        event = last_event(folder)
        progress = event.get("progress") or {}
        documents = {k: frontmatter(ps.read(folder, k + ".md")).get("status", "missing") for k in ps.DOCS}
        approved = (event.get("segments") or {}).get("approved") or 0
        done = list(progress.get("done") or [])
        content = digest([{p: e for p, e in files.items() if p not in VOLATILE}, documents, done])
        listing = index(folder)
        keep = wanted(files, kind, extra)
        missing = {files[p][0]: p for p in keep if not stored(folder, files[p])}
        need_space(folder, sum(files[p][1] for p in missing.values()))
        for stamp, relative in missing.items():
            target = object_path(folder, stamp)
            target.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.TemporaryDirectory(dir=root) as temp:
                copy_checked(folder / relative, Path(temp) / "object", stamp)
                (Path(temp) / "object").replace(target)
        previous = None
        if listing["versions"]:
            try:
                previous = load(folder, max(map(int, listing["versions"])), listing)
            except ValueError:
                pass
        if previous and previous["content"] == content and (kind == "light" or previous["kind"] == "full"):
            return dict(id=previous["id"], created=False, reason=previous["reason"], skipped=skipped)
        number = listing["next"]
        record = dict(schema_version=1, slug=folder.name, id=number, reason=reason, kind=kind, trigger=trigger,
                      time=ps.now(), step=event.get("step"), documents=documents, done=done, content=content,
                      # Approved or exported content needs an explicit unlock before it can be pruned.
                      locked=bool(done or approved or {"approved", "exported"} & set(documents.values())),
                      restored_from=restored_from, files=files)
        write_json(root / name_of(number), record)
        listing["versions"][str(number)] = sha(root / name_of(number))
        listing["next"] = number + 1
        write_json(root / "index.json", listing)
        return dict(id=number, created=True, reason=reason, skipped=skipped,
                    added_bytes=sum(files[p][1] for p in missing.values()))


def history(folder):
    rows = []
    listing = index(folder)
    for number in sorted(map(int, listing["versions"])):
        try:
            item = load(folder, number, listing)
            absent = [p for p, e in item["files"].items() if not stored(folder, e)]
            rows.append({k: item[k] for k in ("id", "time", "reason", "kind", "trigger", "step", "documents",
                                              "done", "locked", "restored_from")} | {"checksum_only": len(absent)})
        except (ValueError, KeyError) as error:
            rows.append({"id": number, "damaged": str(error)})
    return rows


# ---------- đọc nội dung ----------
class View:
    """One stored version, or the working files when number is None."""

    def __init__(self, folder, number=None):
        self.folder, self.number = folder, number
        self.data = load(folder, number) if number else None
        self.files = self.data["files"] if number else collect(folder)[0]
        self.label = f"v{number}" if number else "hiện tại"

    def source(self, relative):
        """A readable file holding these exact bytes, or None."""
        entry = self.files.get(relative)
        if not entry:
            return None
        if self.number and stored(self.folder, entry):
            return object_path(self.folder, entry[0])
        current = inside(self.folder, relative)
        return current if current.is_file() and sha(current) == entry[0] else None

    def text(self, relative):
        path = self.source(relative)
        if not path:
            return ""
        raw = path.read_bytes()
        if self.number and digest_bytes(raw) != self.files[relative][0]:
            raise ValueError(f"Bản lưu của {relative} bị hỏng.")
        return raw.decode("utf-8-sig")

    def json(self, relative):
        try:
            return json.loads(self.text(relative) or "null")
        except ValueError:
            return None


def digest_bytes(raw):
    return ps.digest(raw)


def scenes(board):
    result = {}
    for match in dep.SCENE.finditer(board):
        key = f"{int(match[1]):02}"
        if key in result:
            raise ValueError(f"Trùng mã cảnh {key}.")
        result[key] = match[0]
    return result


def fields(block):
    found = dict(re.findall(r"(?m)^- \*\*([^*\n]+?):\*\*[ \t]*(.*)$", block))
    found["Tên cảnh"] = block.splitlines()[0].lstrip("# ") if block else ""
    return found


def flat(value, prefix=""):
    if isinstance(value, dict):
        return {k: v for key, item in value.items() for k, v in flat(item, f"{prefix}{key}.").items()}
    return {prefix.rstrip("."): value}


def changed_fields(old, new):
    old, new = flat(old or {}), flat(new or {})
    return {k: [old.get(k), new.get(k)] for k in sorted(old.keys() | new.keys()) if old.get(k) != new.get(k)}


def rows(ledger):
    """Latest row of every segment, tolerant of older ledgers."""
    latest = {}
    for line in ledger.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if line.startswith("|") and len(cells) == 6 and cells[0].isdigit():
            latest[cells[0]] = cells
    return latest


def seconds(view):
    items = view.json("tmp/scenes.json")
    try:
        return round(sum(float(s["dur"]) for s in items), 2)
    except (TypeError, KeyError, ValueError):
        value = frontmatter(view.text("storyboard.md")).get("total_duration_sec", "")
        return float(value) if re.fullmatch(r"\d+(?:\.\d+)?", value) else None


def compare(folder, first, second=None):
    a, b = View(folder, first), View(folder, second)
    boards = [v.text("storyboard.md") for v in (a, b)]
    old, new = map(scenes, boards)
    common = [k for k in old if k in new]
    edited = {}
    for key in common:
        difference = changed_fields(fields(old[key]), fields(new[key]))
        if difference or old[key].strip() != new[key].strip():
            edited[key] = difference
    documents = {}
    for name in DOCS:
        texts = [v.text(name + ".md") for v in (a, b)]
        if texts[0] != texts[1]:
            lines = [l for l in difflib.unified_diff(*(t.splitlines() for t in texts), lineterm="", n=0)
                     if not l.startswith(("---", "+++", "@@"))]
            documents[name + ".md"] = dict(added=sum(l[0] == "+" for l in lines), removed=sum(l[0] == "-" for l in lines),
                                           lines=lines[:60], truncated=len(lines) > 60)
    parts = [rows(v.text("segments.md")) for v in (a, b)]
    media = {"added": [], "removed": [], "changed": []}
    for path in sorted(a.files.keys() | b.files.keys()):
        if MANAGED.fullmatch(path) or path.endswith(".md"):
            continue
        before, after = a.files.get(path), b.files.get(path)
        if before != after:
            media["added" if not before else "removed" if not after else "changed"].append(path)
    done = [v.data["done"] if v.data else list((last_event(folder).get("progress") or {}).get("done") or [])
            for v in (a, b)]
    return dict(
        slug=folder.name, first=a.label, second=b.label, documents=documents,
        scenes=dict(added=[k for k in new if k not in old], removed=[k for k in old if k not in new],
                    moved=common != [k for k in new if k in old], edited=edited),
        duration_sec=[seconds(a), seconds(b)],
        segments={k: [parts[0].get(k, [None] * 6)[2::3], parts[1].get(k, [None] * 6)[2::3]]
                  for k in sorted(parts[0].keys() | parts[1].keys()) if parts[0].get(k) != parts[1].get(k)},
        settings={name: difference for name, difference in (
            ("storyboard", changed_fields(*map(frontmatter, boards))),
            ("workflow", changed_fields(*(v.json("workflow.snapshot.json") for v in (a, b)))),
            ("profile", changed_fields(*(v.json("profile.snapshot.json") for v in (a, b))))) if difference},
        approvals=done, files=media)


# ---------- khôi phục ----------
def unapprove(text):
    """Restored text is a proposal: old approvals stay in the version, not in the document."""
    match = re.match(r"(---\n)(.*?)(\n---)", text, re.S)
    if not match:
        return text
    head = re.sub(r"(?m)^status:[ \t]*(?:approved|exported)\b", "status: draft", match[2])
    head = re.sub(r"(?m)^(approved|reviewed):[^\n]*$", r"\1:", head)
    return match[1] + head + match[3] + text[match.end():]


def reopen_rows(text):
    result = []
    for line in text.splitlines(keepends=True):
        cells = line.rstrip("\n").split("|")
        if line.startswith("|") and len(cells) == 8 and cells[1].strip().isdigit():
            cells[6] = re.sub(r"^(\s*)đã duyệt\b", r"\1Cần duyệt lại", cells[6], flags=re.I)
            line = "|".join(cells) + "\n"
        result.append(line)
    return "".join(result)


def gate_of(path):
    """Earliest production gate that depends on a restored file."""
    if path.startswith("assets/audio/"):
        return "assembly"
    if path.startswith("assets/"):
        return "assets"
    if path.startswith("tmp/vo/"):
        return "voice"
    if path.startswith(("output/", "tmp/joined-")):
        return "render"
    return "layout" if path.startswith(("tmp/subs-", "tmp/subtitles", "tmp/qa/")) else "assembly"


class Plan:
    def __init__(self, folder, number):
        self.folder, self.old, self.now = folder, View(folder, number), View(folder)
        self.texts, self.copies, self.removed = {}, {}, []
        self.missing, self.notes, self.workflow = [], [], None

    def media(self, path, target=None):
        target = target or path
        entry = self.old.files[path]
        if self.now.files.get(target, [None])[0] == entry[0]:
            return
        if not self.old.source(path):
            self.missing.append(path)
            return
        self.copies[target] = path

    def document(self, name):
        path = name + ".md"
        old, now = self.old.text(path), self.now.text(path)
        if path not in self.old.files:
            raise ValueError(f"{self.old.label} không có {path}.")
        if now and dep.semantic(old) == dep.semantic(now):
            return
        self.texts[path] = unapprove(old)

    def scene(self, key):
        board = self.now.text("storyboard.md")
        old, now = scenes(self.old.text("storyboard.md")), scenes(board)
        if key not in old or key not in now:
            raise ValueError(f"Cảnh {key} chỉ có ở một phía. So sánh hai phiên bản rồi khôi phục storyboard.md nếu cần.")
        # A separator after the last scene belongs to the document, not to the scene.
        content, current = (re.sub(r"\s*(?:\n---)?\s*\Z", "", block) for block in (old[key], now[key]))
        if content != current:
            tail = now[key][len(current):]
            self.texts["storyboard.md"] = unapprove(board.replace(now[key], content + tail, 1))
            self.notes.append("Đối chiếu script.md với lời đọc của cảnh.")
        number = int(key)
        names = set(dep.refs(old[key]))
        names |= {p for p in self.old.files if re.fullmatch(
            rf"assets/(?:images|video)/s{key}(?:-[\w-]+)?\.\w+|tmp/vo/(?:wb/)?s{key}\.\w+|tmp/c(?:16|916)/s{key}\.mp4", p)}
        for path in sorted(names & self.old.files.keys()):
            self.media(path)
            users = [k for k, block in now.items() if k != key and path in dep.refs(block)]
            if path in self.copies and users:
                self.notes.append(f"{path} còn dùng ở cảnh {', '.join(users)}.")
        if any(p.startswith("tmp/vo/wb/") for p in self.copies) or "storyboard.md" in self.texts:
            self.notes.append("Chạy lại make_vo.py để cập nhật thứ tự lời đọc, giọng còn khớp sẽ được dùng lại.")
        if any(p.startswith("hf/") for p in self.old.files):
            self.notes.append(f"Hàm s{number:02} trong hf/build_hf.py không tự đổi. Đối chiếu rồi dựng lại HTML.")

    def segment(self, part):
        ledger = self.now.text("segments.md")
        old, now = rows(self.old.text("segments.md")).get(part), rows(ledger)
        clip = re.fullmatch(r"v\d+\s+(.+\.mp4)", old[2]) if old else None
        if not clip or clip[1] not in self.old.files:
            raise ValueError(f"{self.old.label} không có clip cho phân đoạn {part}.")
        if part in now and clip[1] in now[part][2] and self.now.files.get(clip[1]) == self.old.files[clip[1]]:
            return
        used = [int(m) for m in re.findall(rf"(?m)^\|\s*{part}\s*\|[^|]*\|\s*v(\d+)", ledger)]
        version = max(used, default=0) + 1
        while f"tmp/segments/{part}-v{version}.mp4" in self.now.files:
            version += 1
        target = f"tmp/segments/{part}-v{version}.mp4"
        self.media(clip[1], target)
        row = "| " + " | ".join([part, old[1], f"v{version} {target}", old[3], old[4],
                                 f"Cần duyệt lại; khôi phục từ {self.old.label}"]) + " |\n"
        lines = ledger.splitlines(keepends=True)
        last = [i for i, line in enumerate(lines) if re.match(r"\|\s*\d+\s*\|", line) and line.count("|") == 7]
        if not last:
            old_lines = self.old.text("segments.md").splitlines(keepends=True)
            first = next(i for i, line in enumerate(old_lines) if re.match(r"\|\s*\d+\s*\|", line))
            lines, last = old_lines[:first], [first - 1]
        if not lines[last[-1]].endswith("\n"):
            lines[last[-1]] += "\n"
        lines.insert(last[-1] + 1, row)
        self.texts["segments.md"] = "".join(lines)

    def asset(self, path):
        if path not in self.old.files:
            raise ValueError(f"{self.old.label} không có {path}.")
        if MANAGED.fullmatch(path) or path.endswith(".md"):
            raise ValueError("Khôi phục tài liệu bằng --document. Cấu hình và tiến độ không khôi phục riêng.")
        self.media(path)

    def everything(self):
        for name in DOCS[:-1]:
            if name + ".md" in self.old.files:
                self.document(name)
            elif name + ".md" in self.now.files:
                self.notes.append(f"{name}.md không có ở {self.old.label}, giữ bản hiện tại.")
        ledger = self.old.text("segments.md")
        if ledger and ledger != self.now.text("segments.md"):
            self.texts["segments.md"] = reopen_rows(ledger)
        for path in self.old.files:
            if not MANAGED.fullmatch(path) and not (path.endswith(".md") and "/" not in path):
                self.media(path)
        profile = "profile.snapshot.json"
        if profile in self.old.files and self.old.files[profile] != self.now.files.get(profile):
            self.copies[profile] = profile
            self.reapprove_brief("Cấu hình kênh của tập thay đổi, cần duyệt lại brief.")
        frozen, current = (v.json("workflow.snapshot.json") for v in (self.old, self.now))
        if frozen and current and any(frozen[k] != current[k] for k in ("workflow", "inputs")):
            self.workflow = frozen
            self.notes.append("Quy trình cũ được đưa vào workflow.draft.json. Xem trước và chốt bằng video-workflow.")
        for path in self.now.files:
            if path in self.old.files or MANAGED.fullmatch(path):
                continue
            if path.startswith(GENERATED):
                self.removed.append(path)
        extra = [p for p in self.now.files if p.startswith("assets/") and p not in self.old.files]
        if extra:
            self.notes.append(f"Giữ {len(extra)} tệp trong assets/ không có ở {self.old.label}.")

    def reapprove_brief(self, note):
        text = self.texts.get("brief.md") or self.now.text("brief.md")
        if text:
            self.texts["brief.md"] = unapprove(text)
        self.notes.append(note)

    def cutoff(self):
        affected = [gate_of(p) for p in [*self.copies, *self.removed] if not MANAGED.fullmatch(p)]
        if set(self.texts) - {"segments.md"}:
            affected.append("assets")
        if "segments.md" in self.texts:
            affected.append("assembly")
        return min(affected, key=ps.GATES.index) if affected else None

    def token(self):
        return digest([self.old.data["content"], self.old.number, self.texts, self.copies, self.removed,
                       self.missing, self.workflow, self.now.files, ps.token(self.folder)])

    def describe(self):
        return dict(slug=self.folder.name, version=self.old.label, token=self.token(),
                    replace=sorted(p for p in [*self.texts, *self.copies] if p in self.now.files),
                    add=sorted(p for p in [*self.texts, *self.copies] if p not in self.now.files),
                    set_aside=self.removed, unavailable=self.missing, reopen_from=self.cutoff(),
                    needs_approval=sorted(self.texts), notes=list(dict.fromkeys(self.notes)))


def plan_restore(folder, number, scope, target=None):
    plan = Plan(folder, number)
    if scope == "all":
        plan.everything()
    elif scope == "document":
        name = target[:-3] if target.endswith(".md") else target
        if name not in DOCS[:-1]:
            raise ValueError("Chọn một tài liệu của tập. Sổ phân đoạn khôi phục bằng --segment.")
        plan.document(name)
    else:
        getattr(plan, scope)(target)
    return plan


def editable(folder):
    if frontmatter(ps.read(folder, "storyboard.md")).get("status") == "exported":
        raise ValueError("Tập đã xuất. Dùng fork để tách thành tập mới.")


def restore(folder, number, scope, target=None, expected=None, partial=False):
    """Checkpoint the working files, reopen approvals, then swap in the old content or change nothing."""
    editable(folder)
    with workspace(folder) as staging:
        plan = plan_restore(folder, number, scope, target)
        if plan.token() != expected:
            raise ValueError("Tập đã thay đổi từ lúc xem trước. Xem lại restore.")
        if plan.missing and not partial:
            raise ValueError("Bản này chỉ ghi mã kiểm tra, không còn nội dung của: " + ", ".join(plan.missing[:8]) +
                             ". Dùng --partial nếu chấp nhận giữ các tệp hiện tại.")
        cutoff = plan.cutoff()
        if not cutoff and not plan.copies and not plan.workflow:
            return dict(plan.describe(), restored=False)
        need_space(folder, sum(plan.old.files[s][1] for s in plan.copies.values()))
        pairs = []
        for i, (path, source) in enumerate(plan.copies.items()):
            copy_checked(plan.old.source(source), staging / str(i), plan.old.files[source][0])
            pairs.append((staging / str(i), folder / path))
        for i, (path, text) in enumerate(plan.texts.items()):
            temp = staging / f"text-{i}"
            temp.write_text(text, encoding="utf-8")
            pairs.append((temp, folder / path))
        touched = [str(dest.relative_to(folder).as_posix()) for _, dest in pairs]
        before = create(folder, f"Trước khi khôi phục {plan.old.label}", trigger="before-restore",
                        extra=[p for p in [*touched, *plan.removed] if p in plan.now.files])
        # Gates reopen first. A crash after this point can only ask for more review, never for less.
        label = {"scene": "cảnh ", "segment": "phân đoạn "}.get(scope, "") + (target or "toàn tập")
        # Named in the journal so an interrupted restore can be undone in a later session.
        note = f"Khôi phục {label} từ {plan.old.label}, bản trước đó là v{before['id']}"
        ps.change(folder, "restore", note=note, cutoff=cutoff)
        lock = folder / ".state.lock"
        try:
            lock.mkdir()
        except FileExistsError:
            raise ValueError("Tập đang được ghi. Kiểm tra .state.lock.") from None
        aside = []
        try:
            if any(plan.now.files.get(p, [None])[0] != (sha(folder / p) if (folder / p).is_file() else None)
                   for p in [*touched, *plan.removed]):
                raise ValueError("Có tệp vừa thay đổi. Chưa khôi phục.")
            try:
                for i, path in enumerate(plan.removed):
                    (folder / path).replace(staging / f"aside-{i}")
                    aside.append((staging / f"aside-{i}", folder / path))
                install(folder, pairs, keep=False)
            except BaseException:
                for temp, path in reversed(aside):
                    temp.replace(path)
                raise
        finally:
            lock.rmdir()
        report = plan.describe()
        if plan.workflow:
            import workflow_manager as wm
            try:
                wm.propose(folder, plan.workflow["workflow"], weaker_inputs(plan.workflow["inputs"]))
            except ValueError as error:
                report["notes"].append(f"Chưa đưa được quy trình cũ vào bản nháp: {error}")
        ps.change(folder, "save", note=note)
    after = create(folder, note, trigger="restore", restored_from=number)
    return dict(report, restored=True, before=before["id"], version_now=after["id"])


def weaker_inputs(inputs):
    """An input verified earlier needs checking again in its restored context."""
    return {k: dict(v, status="provided") if v.get("status") == "verified" else dict(v) for k, v in inputs.items()}


def fork(folder, number, name, partial=False):
    """An independent episode made from one version, starting without any approval."""
    target = folder.parent / slug(name)
    if target.exists():
        raise ValueError(f"Đã có tập {name}.")
    old = View(folder, number)
    sources = {p: old.source(p) for p in old.files
               if not MANAGED.fullmatch(p) or p in ("profile.snapshot.json", "profile.draft.json", RENDERS)}
    missing = [p for p, source in sources.items() if not source]
    if missing and not partial:
        raise ValueError("Thiếu nội dung: " + ", ".join(missing[:8]) + ". Dùng --partial để tách phần còn lại.")
    need_space(folder, sum(old.files[p][1] for p, s in sources.items() if s))
    temp = Path(tempfile.mkdtemp(prefix=".fork-", dir=folder.parent))
    try:
        for path, source in sources.items():
            if not source:
                continue
            dest = temp / ("profile.draft.json" if path == "profile.snapshot.json" else path)
            if path == "profile.draft.json" and "profile.snapshot.json" in sources:
                continue
            dest.parent.mkdir(parents=True, exist_ok=True)
            copy_checked(source, dest, old.files[path][0])
            if path.endswith(".md"):
                text = dest.read_text(encoding="utf-8-sig").replace(f"06_Projects/{folder.name}/", f"06_Projects/{name}/")
                if "/" not in path:
                    text = reopen_rows(text) if path == "segments.md" else unapprove(text)
                    head, mark, rest = text.partition("\n---")
                    text = re.sub(r"(?m)^slug:[^\n]*", f"slug: {name}", head) + mark + rest
                dest.write_text(text, encoding="utf-8")
        frozen = old.json("workflow.snapshot.json") or old.json("workflow.draft.json")
        temp.chmod(0o755)
        temp.rename(target)
    except BaseException:
        shutil.rmtree(temp, ignore_errors=True)
        raise
    result = dict(slug=name, origin=f"{folder.name} {old.label}", unavailable=missing)
    try:
        if frozen:
            import workflow_manager as wm
            wm.propose(target, frozen["workflow"], weaker_inputs(
                {k: v for k, v in frozen["inputs"].items() if v.get("path") not in missing}))
        state = ps.change(target, "init", note=f"Tách từ {folder.name} {old.label}")
        result["step"] = state["step"]
    except ValueError as error:
        result["warning"] = f"Đã tách tệp, cần đối chiếu hồ sơ: {error}"
    return result


# ---------- kiểm tra và dung lượng ----------
def verify(folder):
    listing, damaged, references = index(folder), [], {}
    for number in sorted(map(int, listing["versions"])):
        try:
            for path, entry in load(folder, number, listing)["files"].items():
                references.setdefault(entry[0], []).append(f"v{number}:{path}")
        except ValueError as error:
            damaged.append({"version": number, "problem": str(error)})
    for path in objects(folder):
        if sha(path) != path.name:
            damaged.append({"object": path.name, "used_by": references.get(path.name, [])[:5]})
    return {"slug": folder.name, "ok": not damaged, "damaged": damaged}


def objects(folder):
    return [p for p in sorted((folder / STORE / "objects").glob("*/*")) if re.fullmatch("[0-9a-f]{64}", p.name)]


def usage(folder):
    listing = index(folder)
    owners, loaded = {}, {}
    for number in sorted(map(int, listing["versions"])):
        try:
            loaded[number] = load(folder, number, listing)
        except ValueError:
            continue
        for entry in loaded[number]["files"].values():
            owners.setdefault(entry[0], set()).add(number)
    sizes = {p.name: p.stat().st_size for p in objects(folder)}
    per_version = [dict(id=n, locked=v["locked"], total_bytes=sum(sizes.get(e[0], 0) for e in v["files"].values()),
                        only_here_bytes=sum(size for stamp, size in sizes.items() if owners.get(stamp) == {n}))
                   for n, v in loaded.items()]
    files, _ = collect(folder)
    full = {files[p][0]: files[p][1] for p in wanted(files, "full") if files[p][0] not in sizes}
    previous = folder / "tmp/reuse/previous"
    return dict(slug=folder.name, store_bytes=sum(sizes.values()),
                saved_by_sharing_bytes=sum(v["total_bytes"] for v in per_version) - sum(
                    sizes[s] for s in sizes if s in owners),
                next_full_version_bytes=sum(full.values()), free_bytes=shutil.disk_usage(folder).free,
                replaced_files_bytes=sum(p.stat().st_size for p in previous.rglob("*") if p.is_file()),
                versions=per_version)


def prune(folder, chosen, expected=None):
    """Preview without a token. Never touches locked versions or content another version refers to."""
    with locked(folder) as root:
        listing = index(folder)
        chosen = sorted(set(chosen))
        kept = set()
        for number in map(int, listing["versions"]):
            data = load(folder, number, listing)
            if number in chosen and data["locked"]:
                raise ValueError(f"v{number} có nội dung đã duyệt. Cần mở khóa riêng trước khi xóa.")
            if number not in chosen:
                kept |= {e[0] for e in data["files"].values()}
        for number in chosen:
            if str(number) not in listing["versions"]:
                raise ValueError(f"Không có phiên bản v{number}.")
        doomed = [p for p in objects(folder) if p.name not in kept]
        report = dict(versions=chosen, objects=len(doomed), bytes=sum(p.stat().st_size for p in doomed),
                      token=digest([listing, chosen, [p.name for p in doomed]]))
        if expected is None:
            return report
        if expected != report["token"]:
            raise ValueError("Kho đã thay đổi. Xem lại prune.")
        # Index first, bytes last: after an interruption index() finds the version file again, still complete.
        for number in chosen:
            del listing["versions"][str(number)]
        write_json(root / "index.json", listing)
        for number in chosen:
            (root / name_of(number)).unlink()
        for path in doomed:
            path.unlink()
        return dict(report, pruned=True)


def unlock(folder, number):
    with locked(folder) as root:
        listing = index(folder)
        data = load(folder, number, listing)
        data["locked"] = False
        del listing["versions"][str(number)]
        write_json(root / "index.json", listing)
        write_json(root / name_of(number), data)
        listing["versions"][str(number)] = sha(root / name_of(number))
        write_json(root / "index.json", listing)
        return {"id": number, "locked": False}


def number_of(value):
    match = re.fullmatch(r"v?0*([1-9]\d*)", value)
    if not match:
        raise argparse.ArgumentTypeError("Dùng số phiên bản, ví dụ v3.")
    return int(match[1])


def main():
    if sys.platform == "win32":
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for cmd in ("list", "save", "compare", "restore", "fork", "verify", "size", "prune", "unlock"):
        sub = commands.add_parser(cmd)
        sub.add_argument("slug")
        if cmd == "save":
            sub.add_argument("--full", action="store_true", help="Lưu cả ảnh, giọng, clip và video")
            sub.add_argument("--reason", default="")
        if cmd == "compare":
            sub.add_argument("first", type=number_of)
            sub.add_argument("second", type=number_of, nargs="?", help="Bỏ trống để so với bản hiện tại")
        if cmd in ("restore", "fork", "unlock"):
            sub.add_argument("version", type=number_of)
        if cmd in ("restore", "fork"):
            sub.add_argument("--partial", action="store_true", help="Chấp nhận thiếu các tệp không còn nội dung")
        if cmd == "restore":
            scope = sub.add_mutually_exclusive_group(required=True)
            scope.add_argument("--document")
            scope.add_argument("--scene", type=lambda s: f"{int(s):02}")
            scope.add_argument("--segment", type=lambda s: s if s.isdigit() else parser.error("Mã phân đoạn là số."))
            scope.add_argument("--asset")
            scope.add_argument("--all", action="store_true")
        if cmd == "fork":
            sub.add_argument("new_slug")
        if cmd == "prune":
            sub.add_argument("versions", type=number_of, nargs="+")
        if cmd in ("restore", "prune"):
            sub.add_argument("--apply", action="store_true")
            sub.add_argument("--token")
        if cmd == "unlock":
            sub.add_argument("--confirm", action="store_true", help="Người dùng đã đồng ý mở khóa phiên bản này")
    a = parser.parse_args()
    folder = ps.folder_for(a.slug)
    if getattr(a, "apply", False) and not a.token:
        parser.error("Xem trước để lấy token.")
    if a.command == "list":
        result = history(folder)
    elif a.command == "save":
        result = create(folder, a.reason or "Lưu theo yêu cầu", "full" if a.full else "light")
    elif a.command == "compare":
        result = compare(folder, a.first, a.second)
    elif a.command == "restore":
        scope = next(k for k in ("document", "scene", "segment", "asset", "all") if getattr(a, k))
        target = None if scope == "all" else getattr(a, scope)
        if a.apply:
            result = restore(folder, a.version, scope, target, a.token, a.partial)
        else:
            editable(folder)
            result = plan_restore(folder, a.version, scope, target).describe()
    elif a.command == "fork":
        result = fork(folder, a.version, a.new_slug, a.partial)
    elif a.command == "verify":
        result = verify(folder)
    elif a.command == "size":
        result = usage(folder)
    elif a.command == "prune":
        result = prune(folder, a.versions, a.token if a.apply else None)
    else:
        if not a.confirm:
            parser.error("Chỉ mở khóa sau khi người dùng đồng ý, dùng --confirm.")
        result = unlock(folder, a.version)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return int(a.command == "verify" and not result["ok"])


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, OSError, KeyError, TypeError) as error:
        sys.exit(f"Lỗi phiên bản: {error}")
