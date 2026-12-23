"""Kiểm tra và ghi nhận kết quả đã đối chiếu trong một tập."""
import argparse
from collections import Counter
import json
import re
import sys
import time
import uuid

import production_dependencies as dep
from production_fingerprints import check_all, digest, inside, sha, valid, voice_ok, workspace
from profile_manager import ROOT, slug, write_json, read_json

MANIFEST = "production.manifest.json"


def load(folder):
    path = inside(folder, MANIFEST)
    if not path.exists():
        return {}
    data = read_json(path)
    if (data.get("schema_version") != 1 or data.get("slug") != folder.name
            or not isinstance(data.get("nodes"), dict)):
        raise ValueError("Danh mục không hợp lệ. Xem trước rebuild-index.")
    for key, item in data["nodes"].items():
        if (not re.fullmatch(r"[\w.-]+", key) or not isinstance(item, dict)
                or not isinstance(item.get("files"), dict) or not isinstance(item.get("deps"), list)
                or not all(isinstance(item.get(f), str) and re.fullmatch("[0-9a-f]{64}", item[f])
                           for f in ("key", "input", "output"))):
            raise ValueError("Sai dấu nhận diện kết quả.")
        if (not all(isinstance(d, str) for d in item["deps"]) or
                not all(isinstance(h, str) and re.fullmatch("[0-9a-f]{64}", h) for h in item["files"].values())
                or digest(item["files"]) != item["output"]):
            raise ValueError("Danh mục có tệp không hợp lệ.")
        for path in item["files"]:
            inside(ROOT if item.get("shared") else folder, path)
    return data["nodes"]


def inspect(folder, board=None, rebuild=False, quick=False):
    start = time.monotonic()
    old = {} if rebuild else load(folder)
    graph = dep.graph(folder, board)
    results, entries, cache = {}, {}, {}
    speaker = dep.speaker(folder, board)
    if not quick:
        paths = [inside(ROOT if n.get("shared") else folder, p) for n in graph.values() for p in n["files"]]
        check_all([p for p in paths if p.is_file()])
    for name, node in graph.items():
        reasons, files = [], {}
        status = "valid"
        prior = old.get(name)
        for path in node["files"]:
            actual = inside(ROOT if node.get("shared") else folder, path)
            if not actual.is_file():
                status = "missing"
                reasons.append(path)
                continue
            if actual not in cache:
                stamp = sha(actual)
                known = prior and prior.get("files", {}).get(path) == stamp
                cache[actual] = (stamp, (quick and known) or valid(actual))
            stamp, ok = cache[actual]
            files[path] = stamp
            if not ok:
                status = "corrupt"
                reasons.append(path)
        if prior:
            for previous in prior["files"].keys() - set(node["files"]):
                if (name.startswith(("scene.", "layout.", "timeline")) and
                        not inside(folder, previous).is_file()):
                    status = "missing"
                    reasons.append(previous)
        if name.startswith("voice.") and len(files) == 3 and status == "valid" and not quick:
            base = inside(folder, node["files"][0]).with_suffix("")
            line = base.with_suffix(".txt").read_text(encoding="utf-8")
            from make_vo import voice_lines
            lines = dict(voice_lines(board if board is not None else dep.read(folder, "storyboard.md")))
            text = " ".join(lines.get(int(node["scene"]), "").replace("|", " ").split())
            expected = "|".join([*speaker, text])
            if not voice_ok(base, line):
                status = "corrupt"
                reasons.append("timing")
            elif line != expected:
                status = "stale"
                reasons.append("speech mismatch")
        upstream = {k: entries[k]["key"] for k in node["deps"]}
        output = digest(files)
        key = digest([node["input"], upstream, output])
        entries[name] = dict(node, files=files, key=key, output=output)
        if prior and prior["input"] != node["input"]:
            reasons.append("input")
        if prior and prior["output"] != output:
            reasons.append("files")
        changed = [k for k in upstream if results[k]["status"] != "valid"]
        reasons.extend(changed)
        if status == "valid":
            if any(results[k]["status"] in ("missing", "corrupt", "blocked") for k in changed):
                status = "blocked"
            elif not prior:
                status = "untracked"
            elif prior["key"] != key or changed:
                status = "needs_review" if name.startswith(("doc.", "asset.", "image.")) else "stale"
            if name.startswith("segment.") and not files:
                status = "untracked"
        results[name] = {"status": status, "reasons": reasons}
    for name in old.keys() - graph.keys():
        results[name] = {"status": "needs_review", "reasons": ["removed"]}
    path = inside(folder, MANIFEST)
    token = digest([sha(path) if path.exists() else None, entries])
    return results, entries, token, round(time.monotonic() - start, 4)


def analysis(folder, scene=None, segment=None, board=None, rebuild=False):
    results, entries, token, elapsed = inspect(folder, board, rebuild)
    selected = set(entries)
    if scene or segment:
        ids = [scene] if scene else entries.get("segment." + segment, {}).get("scenes", [])
        selected = {k for k, v in entries.items() if v.get("scene") in ids}
        if not selected:
            raise ValueError("Không tìm thấy cảnh hoặc phân đoạn.")
        for k, v in entries.items():
            if selected.intersection(v["deps"]):
                selected.add(k)
        results = {k: v for k, v in results.items() if k in selected}
    for name, item in results.items():
        if name in entries:
            item["files"] = list(entries[name]["files"])
            item["dependencies"] = entries[name]["deps"]
    groups = {}
    for k, v in results.items():
        group = groups.setdefault(k.split(".")[0], Counter())
        group[v["status"]] += 1
    affected = [k for k, v in results.items() if v["status"] != "valid"]
    parts = [k for k in entries if k.startswith("segment.")]
    edges = [[a, b] for a, b in zip(parts, parts[1:]) if a in affected or b in affected]
    files = {path for k in selected if not entries[k].get("shared") for path in entries[k]["files"]}
    size = sum(inside(folder, path).stat().st_size for path in files if path.startswith("tmp/"))
    return dict(slug=folder.name, token=token, elapsed_sec=elapsed, intermediate_bytes=size, groups=groups,
                actions=affected, check_joins=edges, results=results)


def product(key, node):
    """Files made from the node's inputs, leaving out HTML sources listed next to a render."""
    files = node["files"]
    if key.startswith("joined."):
        return {p: h for p, h in files.items() if p.startswith("tmp/joined-")}
    if key.startswith("scene."):
        return {p: h for p, h in files.items() if not p.endswith(".html")}
    return files


def unchanged_outputs(prior, current, chosen):
    """Results whose inputs moved while their own bytes stayed the same: not remade, or not yet proven."""
    found = []
    for key in sorted(chosen):
        old, new = prior.get(key), current[key]
        if not old or old["key"] == new["key"] or key.startswith(("asset.", "doc.")):
            continue
        made = product(key, new)
        if key.startswith("scene.") and not made:
            # HTML only names its images, so it may stay the same unless the scene text moved.
            if new["files"] and old["input"] != new["input"] and old["files"] == new["files"]:
                found.append(key)
        elif made and made == product(key, old):
            found.append(key)
    return found


def record(folder, expected, selected=None, rebuild=False, accept_unchanged=False):
    """Only called for explicitly verified results, never as a side effect of inspection."""
    with workspace(folder):
        state_lock = folder / ".state.lock"
        state_lock.mkdir()
        try:
            return _record(folder, expected, selected, rebuild, accept_unchanged)
        finally:
            state_lock.rmdir()


def _record(folder, expected, selected, rebuild, accept_unchanged=False):
    lock = inside(folder, "tmp/reuse")
    results, current, token, _ = inspect(folder, rebuild=rebuild)
    if expected != token:
        raise ValueError("Dữ liệu vừa đổi. Phân tích lại trước khi ghi.")
    path = inside(folder, MANIFEST)
    try:
        prior = load(folder)
    except ValueError:
        if not rebuild:
            raise
        prior = {}
    old = {} if rebuild else dict(prior)
    chosen = set(selected or current)
    if not chosen <= current.keys():
        raise ValueError("Mã kết quả không có trong tập.")
    for key in chosen:
        if ("speech mismatch" in results[key]["reasons"]
                or results[key]["status"] in ("missing", "corrupt", "blocked")):
            raise ValueError("Chưa thể ghi nhận " + key)
        if any(d not in chosen and results[d]["status"] != "valid" for d in current[key]["deps"]):
            raise ValueError("Cần đối chiếu đầu vào của " + key)
        if key.startswith("segment.") and not current[key]["files"]:
            raise ValueError("Chưa có clip " + key)
    same = unchanged_outputs(prior, current, chosen)
    for key in same:
        if key.startswith("segment.") and current[key]["version"] <= prior[key].get("version", 0):
            raise ValueError(f"Đầu vào của {key} đã đổi. Thêm dòng phiên bản mới trong segments.md và duyệt lại.")
    if same and not (accept_unchanged and selected):
        raise ValueError("Đầu vào đã đổi nhưng tệp kết quả còn nguyên: " + ", ".join(same) +
                         ". Dựng lại, hoặc xem lại rồi ghi từng --node kèm --accept-unchanged.")
    if not selected:
        old.clear()
    old.update({k: current[k] for k in chosen})
    if path.exists() and rebuild:
        with (lock / ("manifest-" + uuid.uuid4().hex + ".bak")).open("xb") as backup:
            backup.write(path.read_bytes())
    write_json(path, dict(schema_version=1, slug=folder.name, nodes=old))
    return {"recorded": sorted(chosen)}


def impact(folder):
    """Return only changed tracked results for the production state machine."""
    return tracked_changes(folder)[0]


def unbuilt(folder, ratio):
    """Scenes whose storyboard changed while the HTML of this ratio did not."""
    prior = load(folder)
    _, entries, _, _ = inspect(folder, quick=True)
    stale = []
    for key, node in entries.items():
        if node.get("ratio") != ratio or not key.startswith("scene."):
            continue
        html = f"hf/{ratio}/compositions/s{node['scene']}.html"
        old = prior.get(key)
        if (old and html in node["files"] and old["input"] != node["input"]
                and old["files"].get(html) == node["files"][html]):
            stale.append(key)
    index = inside(folder, f"hf/{ratio}/index.html")
    if index.exists():
        built = re.findall(r'data-composition-src="compositions/s(\d+)\.html"', index.read_text(encoding="utf-8"))
        if built and built != entries["joined." + ratio]["scenes"]:
            stale.append("index.html")
    return stale


def tracked_changes(folder):
    """Changed tracked results plus the current basis of every production gate."""
    prior = load(folder)
    results, entries, _, _ = inspect(folder, quick=True)
    changed = [k for k in prior if results[k]["status"] != "valid"]
    if "doc.storyboard" in prior:
        changed.extend(k for k in entries if k not in prior and k.startswith("scene.")
                       and any(n.startswith("scene.") for n in prior))
    changes = {k: entries[k]["key"] if k in entries else "removed" for k in sorted(changed)}
    return changes, dep.gate_marks(entries)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("inspect", "check", "changes", "plan", "report",
                                            "record", "rebuild-index"))
    parser.add_argument("slug", type=slug)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--scene", type=lambda s: f"{int(s):02}")
    group.add_argument("--segment")
    parser.add_argument("--storyboard", help="Bản đề xuất trong thư mục tập")
    parser.add_argument("--token")
    parser.add_argument("--verified", action="store_true")
    parser.add_argument("--node", action="append")
    parser.add_argument("--accept-unchanged", action="store_true",
                        help="Đã xem lại và xác nhận tệp cũ vẫn đúng với đầu vào mới, dùng kèm --node")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--save-report", action="store_true")
    a = parser.parse_args()
    folder = inside(ROOT, "06_Projects/" + a.slug)
    if not folder.is_dir():
        parser.error("Không có tập.")
    rebuild = a.command == "rebuild-index"
    if a.command == "record" or (rebuild and a.verified):
        if not a.verified or not a.token or a.storyboard or a.scene or a.segment:
            parser.error("Chỉ ghi sau kiểm tra thực tế với --verified --token TOKEN.")
        if a.accept_unchanged and not a.node:
            parser.error("Chọn từng --node khi dùng --accept-unchanged.")
        report = record(folder, a.token, a.node, rebuild, a.accept_unchanged)
    else:
        board = None
        if a.storyboard:
            if not a.storyboard.endswith(".md"):
                parser.error("Chọn storyboard Markdown.")
            board = inside(folder, a.storyboard).read_text(encoding="utf-8-sig")
        report = analysis(folder, a.scene, a.segment, board, rebuild)
        if a.command == "changes":
            report["results"] = {k: report["results"][k] for k in report["actions"]}
        if a.command == "report":
            report.pop("results")
        if a.save_report:
            write_json(inside(folder, "tmp/reuse/analysis.json"), report)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return int(a.command == "check" and bool(report["actions"]))


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, OSError, TypeError, KeyError, AttributeError) as error:
        sys.exit(f"Lỗi danh mục: {error}")
