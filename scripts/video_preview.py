"""Trang xem trước cục bộ: hai khổ cạnh nhau, từng cảnh, phân đoạn và so sánh với phiên bản cũ. Python 3.9+.

Một tệp HTML mở thẳng bằng trình duyệt. Không cần server, không tải gì từ mạng, không duyệt thay người dùng.
"""
import argparse
import json
from pathlib import Path
import shutil
import sys
from urllib.parse import quote

import production_dependencies as dep
import project_state as ps
import version_manager as vm
import video_qa as qa
from production_fingerprints import inside

PAGE = qa.QA + "/preview.html"
COPIES = qa.QA + "/preview"
TEMPLATE = Path(__file__).with_name("video_preview.html")


def link(relative, folder=None):
    """A relative address that survives spaces, Vietnamese names, # and ?, and reloads after a rebuild."""
    address = "../../" + quote(relative)
    if folder:
        path = inside(folder, relative)
        address += f"?v={path.stat().st_mtime_ns}"
    return address


def films(folder, ratios, stage="auto"):
    found = []
    for item in qa.targets(folder, ratios, stage):
        path = inside(folder, item["path"])
        if path.is_file() and path.stat().st_size:
            facts = qa.probe(path)
            found.append(dict(ratio=item["ratio"], src=link(item["path"], folder), label="Bản cuối" if item["stage"] == "final" else "Bản ghép thử",
                              duration=facts["duration"], bytes=facts["size"]))
    return found


def parts(folder):
    """Current clip of every segment, plus each scene clip that exists."""
    rows = []
    for part, row in sorted(vm.rows(dep.read(folder, "segments.md")).items()):
        try:
            name, version = qa.clip_of(folder, part)
        except ValueError:
            continue
        rows.append(dict(id=part, label=f"Phân đoạn {part} · {version} · {row[5].split(';')[0]}", src=link(name, folder)))
    for ratio, sub in qa.CLIPS.items():
        directory = inside(folder, "tmp/" + sub)
        for path in sorted(directory.glob("s[0-9][0-9].mp4")) if directory.is_dir() else []:
            rows.append(dict(id=path.stem[1:], label=f"Cảnh {path.stem[1:]} · {ratio}", src=link(path.relative_to(folder).as_posix(), folder)))
    return rows


def previous(folder, number, ratios):
    """Films and facts of an older version. Browsers need a file extension, so stored bytes are copied."""
    view = vm.View(folder, number)
    changes = vm.compare(folder, number)
    result = dict(label=view.label, films=[], missing=[], sheets={}, changes=dict(
        scenes=changes["scenes"], duration=changes["duration_sec"], documents=sorted(changes["documents"]),
        settings=sorted(changes["settings"]), files=sum(map(len, changes["files"].values()))))
    wanted = []
    for ratio in ratios:
        name = next((n for n in (f"output/final-{ratio}.mp4", f"tmp/joined-{ratio}.mp4") if view.source(n)), None)
        if name:
            wanted.append((ratio, name, "films"))
        else:
            result["missing"].append(ratio)
        sheet = f"{qa.QA}/sheet-{ratio}.jpg"
        if view.source(sheet):
            wanted.append((ratio, sheet, "sheets"))
    base = inside(folder, COPIES)
    vm.need_space(folder, sum(view.files[name][1] for _, name, _ in wanted))
    if base.is_dir():
        shutil.rmtree(base)          # only copies made by this script live here
    for ratio, name, kind in wanted:
        relative = f"{COPIES}/{view.label}/{Path(name).name}"
        target = inside(folder, relative)
        target.parent.mkdir(parents=True, exist_ok=True)
        vm.copy_checked(view.source(name), target, view.files[name][0])
        if kind == "sheets":
            result["sheets"][ratio] = link(relative)
            continue
        facts, heard = qa.probe(target), qa.hear(target)
        result["films"].append(dict(ratio=ratio, src=link(relative), label=view.label, duration=facts["duration"],
                                    bytes=facts["size"], loudness=heard["integrated"]))
    return result


def build(folder, stage="auto", compare=None):
    fm, ratios = qa.fields_of(folder)
    current = films(folder, ratios, stage)
    clips = parts(folder)
    if not current and not clips:
        raise ValueError("Chưa có clip hoặc bản ghép để xem.")
    try:
        report = qa.last(folder)
    except ValueError as error:
        report = dict(verdict="none", note=str(error), findings=[], not_checked=[], manual=[], counts={}, outdated=[])
    try:
        scenes = qa.timeline(folder)
    except (ValueError, KeyError, TypeError):
        scenes = []
    names = {f"{int(m[1]):02}": m[0].splitlines()[0].lstrip("# ") for m in dep.SCENE.finditer(dep.read(folder, "storyboard.md"))}
    segments = []
    for part, ids in dep.ranges(dep.read(folder, "storyboard.md")).items():
        inside_part = [s for s in scenes if s["id"] in ids]
        if inside_part:
            segments.append(dict(id=part, start=inside_part[0]["start"], end=inside_part[-1]["end"]))
    old = previous(folder, compare, ratios) if compare else None
    data = dict(slug=folder.name, films=current, clips=clips, old=old, segments=segments,
                scenes=[dict(id=s["id"], start=s["start"], end=s["end"], name=names.get(s["id"], "Cảnh " + s["id"])) for s in scenes],
                sheets={r: link(f"{qa.QA}/sheet-{r}.jpg", folder) for r in ratios if inside(folder, f"{qa.QA}/sheet-{r}.jpg").is_file()},
                report={k: report.get(k) for k in ("verdict", "note", "findings", "not_checked", "manual", "counts", "outdated", "time")},
                caption=qa.CAPTION, groups=qa.GROUPS)
    page = TEMPLATE.read_text(encoding="utf-8")
    # Story text is data: it cannot close the script block or add markup.
    payload = json.dumps(data, ensure_ascii=False, allow_nan=False)
    for char, code in (("<", "\\u003c"), (">", "\\u003e"), ("&", "\\u0026"), ("\u2028", "\\u2028"), ("\u2029", "\\u2029")):
        payload = payload.replace(char, code)
    target = inside(folder, PAGE)
    target.parent.mkdir(parents=True, exist_ok=True)
    temp = target.with_suffix(".tmp")
    temp.write_text(page.replace("/*DATA*/null", payload), encoding="utf-8")
    temp.replace(target)
    return dict(page=target.relative_to(ps.ROOT).as_posix(), films=[f["ratio"] for f in current], clips=len(clips),
                compared=old and old["label"], unavailable=old["missing"] if old else [], report=report["verdict"],
                copied_bytes=sum(f["bytes"] for f in old["films"]) if old else 0)


def main():
    if sys.platform == "win32":
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("slug")
    parser.add_argument("--stage", choices=("auto", "joined", "final"), default="auto")
    parser.add_argument("--compare", type=vm.number_of, help="Đặt cạnh một phiên bản đã lưu, ví dụ v3")
    a = parser.parse_args()
    print(json.dumps(build(ps.folder_for(a.slug), a.stage, a.compare), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, OSError, KeyError, TypeError) as error:
        sys.exit(f"Lỗi xem trước: {error}")
