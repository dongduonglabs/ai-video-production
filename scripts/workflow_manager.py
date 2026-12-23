"""Quy trình cá nhân và bản chốt theo tập. Python 3.9+."""
import argparse
from contextlib import nullcontext
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import re
import sys
import uuid

import profile_manager as pm
from make_vo import frontmatter

BUILTINS = ("guided", "standard", "streamlined", "detailed")
GROUPS = ("interaction", "inputs", "approvals")
KINDS = ("idea", "research", "script", "storyboard", "images", "video", "voice", "music", "subtitles")
DRAFT = "workflow.draft.json"
SNAPSHOT = "workflow.snapshot.json"


def validate(data, spec=None):
    if spec is None:
        spec = pm.read_json(pm.ROOT / "config/workflow.schema.json")
    if not isinstance(data, dict) or data.keys() != spec["properties"].keys():
        raise ValueError("Sai trường quy trình. Chỉ dùng các mục trong workflow.schema.json.")
    for k, rule in spec["properties"].items():
        if rule["type"] == "object":
            validate(data[k], rule)
        else:
            pm.validate_value(k, data[k], rule)
    if "approvals" in data:
        gates = data["approvals"]
        if not gates["assembly_preview"]:
            raise ValueError("Cần duyệt bản ghép trước khi duyệt bố cục.")
        if "/" in data["name"] or "\\" in data["name"]:
            raise ValueError("Tên hiển thị không chứa đường dẫn.")
    return data


def location(name, write=False):
    pm.slug(name)
    if (name in BUILTINS or name == "current") and write:
        raise ValueError("Mẫu đi kèm chỉ đọc. Hãy sao chép trước.")
    directory = "config/workflows" if name in BUILTINS else ".local/workflows"
    return pm.local_path(pm.ROOT, f"{directory}/{name}.json")


def load(name):
    data = validate(pm.read_json(location(name)))
    if data["id"] != name or (name in BUILTINS and data["base"] != name):
        raise ValueError("Mã quy trình không khớp tên tệp.")
    return data


def patch(data, changes, rename=False):
    result = deepcopy(data)
    if not isinstance(changes, dict):
        raise ValueError("Cần đối tượng JSON.")
    for k, v in changes.items():
        if k == "name" and rename:
            result[k] = v
        elif k in GROUPS and isinstance(v, dict):
            result[k].update(v)
        else:
            raise ValueError(f"Quy trình không có mục {k}. Chỉ nhận {', '.join(GROUPS)}, mỗi mục là một nhóm tùy chọn.")
    return validate(result)


def differences(old, new):
    return {f"{group}.{key}": [old[group][key], value]
            for group in GROUPS for key, value in new[group].items() if old[group][key] != value}


def resolve(profile, selection=None, source=None, direct=None):
    """Start with the profile preset. Each explicit preset replaces lower preferences."""
    data = load(profile.get("workflow", "standard"))
    if "segment_review" in profile:
        data["approvals"]["segments"] = "individual" if profile["segment_review"] else "assembly"
    if "review_images" in profile:
        data["approvals"]["images"] = profile["review_images"]
    for layer in ({"workflow": selection} if selection else {}, source or {}, direct or {}):
        layer = dict(layer)
        if "workflow" in layer:
            data = load(layer.pop("workflow"))
        data = patch(data, layer)
    return data


def flags(data):
    a = data["approvals"]
    return {"segment_review": a["segments"] == "individual", "review_images": a["images"]}


def inventory(folder, records):
    """Candidates are never verified based on their presence alone."""
    if not isinstance(records, dict) or not records.keys() <= set(KINDS):
        raise ValueError("Loại đầu vào không hợp lệ.")
    states = {}
    for kind in KINDS:
        item = records.get(kind, {})
        if not isinstance(item, dict) or not item.keys() <= {"path", "status"}:
            raise ValueError("Đầu vào cần path và status.")
        status = item.get("status", "provided" if "path" in item else "missing")
        if status not in ("provided", "verified", "invalid", "missing", "not_required"):
            raise ValueError("Trạng thái đầu vào không hợp lệ.")
        path = item.get("path")
        if path is not None:
            if status in ("missing", "not_required"):
                raise ValueError("Chỉ gắn đường dẫn cho đầu vào đã cung cấp.")
            if (not isinstance(path, str) or not path or "\\" in path or ":" in path
                    or Path(path).is_absolute() or pm.SECRET.search(path)
                    or any(x.startswith(".") for x in path.split("/"))
                    or any(ord(c) < 32 for c in path)):
                raise ValueError("Cần đường dẫn tương đối an toàn trong tập.")
            target = pm.local_path(folder, path)
            if not target.is_file() or not target.stat().st_size:
                status = "invalid" if status != "missing" else "missing"
            elif kind == "voice" and target.suffix.lower() not in (".mp3", ".wav", ".m4a", ".aac", ".flac"):
                status = "invalid"
        elif status in ("provided", "verified"):
            raise ValueError("Thiếu đường dẫn đầu vào.")
        states[kind] = status
    return states


def candidates(folder):
    found = {}
    for kind, name in (("idea", "source.md"), ("script", "script.md"), ("research", "research.md"),
                       ("storyboard", "storyboard.md"), ("subtitles", "subtitles.srt")):
        if pm.local_path(folder, name).is_file():
            found[kind] = [name]
    for area in ("images", "audio", "video"):
        directory = pm.local_path(folder, "assets/" + area)
        paths = [p.relative_to(folder).as_posix() for p in sorted(directory.glob("*"))
                 if not p.is_symlink() and p.is_file() and not p.name.startswith(".")]
        if paths:
            found[area] = paths
    return found


def episode(folder, draft=False):
    path = pm.local_path(folder, DRAFT if draft else SNAPSHOT)
    if not path.exists():
        return None
    data = pm.read_json(path)
    if (set(data) != {"slug", "revision", "workflow", "inputs", "previous"}
            or data["slug"] != folder.name or type(data["revision"]) is not int or data["revision"] < 1
            or not isinstance(data["previous"], str)):
        raise ValueError("Hồ sơ quy trình của tập không hợp lệ.")
    validate(data["workflow"])
    inventory(folder, data["inputs"])
    return data


def token(data):
    return hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()


def propose(folder, workflow, records):
    old = episode(folder)
    if records is None:
        records = old["inputs"] if old else {}
    inventory(folder, records)
    proposal = dict(slug=folder.name, revision=old["revision"] + 1 if old else 1,
                    workflow=workflow, inputs=records, previous=token(old))
    pm.write_json(pm.local_path(folder, DRAFT), proposal)
    return preview(folder)


def milestones(data, states):
    gates = data["approvals"]
    steps = ["research", "brief"]
    steps += ["script", "storyboard"] if gates["plan"] == "separate" else ["plan_review"]
    steps += ["review", "assets"]
    if gates["images"]:
        steps.append("images")
    if states["voice"] not in ("verified", "not_required"):
        steps.append("voice")
    if gates["voice"] and states["voice"] != "not_required":
        steps.append("voice_review")
    if gates["composite"]:
        steps.append("composite")
    if gates["segments"] == "individual":
        steps.append("segment_review")
    return steps + ["assembly", "preview", "layout", "render", "final", "export"]


def preview(folder):
    old, draft = episode(folder), episode(folder, True)
    data = draft or old
    result = {"current": old, "proposal": draft, "candidates": candidates(folder)}
    if data:
        result.update(token=token(data), flags=flags(data["workflow"]), inputs=inventory(folder, data["inputs"]))
        result["steps"] = milestones(data["workflow"], result["inputs"])
    if old and draft:
        result["changes"] = differences(old["workflow"], draft["workflow"])
        result["changed_inputs"] = [k for k in KINDS if old["inputs"].get(k) != draft["inputs"].get(k)]
        result["review_stops_changed"] = any(k.startswith("approvals.") for k in result["changes"])
        if pm.local_path(folder, "production.manifest.json").exists():
            from production_reuse import impact
            result["current_media_changes"] = sorted(impact(folder))
    return result


def snapshot(folder, expected):
    draft = episode(folder, True)
    old = episode(folder)
    if not draft or token(draft) != expected or draft["previous"] != token(old):
        raise ValueError("Đề xuất đã thay đổi. Xem lại preview.")
    for key in ("brief", "storyboard", "review"):
        path = pm.local_path(folder, key + ".md")
        if key != "brief" and not path.exists():
            continue
        fields = frontmatter(path.read_text(encoding="utf-8-sig"))
        if key == "brief" and fields.get("status") != "approved":
            raise ValueError("Cần duyệt brief trước.")
        if key == "brief" and fields.get("workflow", draft["workflow"]["id"]) != draft["workflow"]["id"]:
            raise ValueError("Cập nhật mã workflow trong brief đã duyệt.")
        if fields.get("status") == "exported":
            raise ValueError("Không đổi quy trình tập đã xuất.")
        for flag, value in flags(draft["workflow"]).items():
            if flag in fields and fields[flag].lower() != str(value).lower():
                raise ValueError(f"Đối chiếu {flag} trong {key}.md trước khi chốt.")
    states = inventory(folder, draft["inputs"])
    if any(states[k] == "invalid" for k in draft["inputs"]):
        raise ValueError("Đầu vào không hợp lệ.")
    if old:
        import version_manager
        version_manager.create(folder, f"Trước khi đổi quy trình, bản chốt {old['revision']}", trigger="workflow")
        backup = pm.local_path(folder, f"workflow.snapshot.v{old['revision']}.json")
        if backup.exists() and pm.read_json(backup) != old:
            raise ValueError("Đã có bản lưu khác cùng phiên bản.")
        if not backup.exists():
            pm.write_json(backup, old)
    pm.local_path(folder, DRAFT).replace(pm.local_path(folder, SNAPSHOT))
    return draft


def manage(args):
    cmd = args.command
    name = getattr(args, "name", None)
    if cmd in ("list", "validate"):
        directory = pm.local_path(pm.ROOT, ".local/workflows")
        names = [*BUILTINS, *sorted(p.stem for p in directory.glob("*.json"))]
        return [{"id": i, "name": load(i)["name"], "builtin": i in BUILTINS} for i in names]
    if cmd == "show":
        data = load(name)
        return {"workflow": data, "token": token(data)}
    if cmd == "compare":
        return differences(load(name), load(args.other))
    if cmd == "export":
        data = load(name)
        if not re.fullmatch(r"[a-zA-Z0-9_-]+\.json", args.file):
            raise ValueError("Dùng tên tệp JSON mới trong thư mục gốc.")
        with pm.local_path(pm.ROOT, args.file).open("x", encoding="utf-8") as stream:
            json.dump(data, stream, indent=2, ensure_ascii=False)
        return {"exported": args.file}
    if cmd == "use":
        profile = args.profile or pm.active()
        if not profile:
            raise ValueError("Chọn hồ sơ kênh trước.")
        load(name)
        updated = pm.merged(pm.load_profile(profile), {"workflow": name})
        pm.write_json(pm.local_path(pm.profile_dir(profile), "profile.json"), updated)
        return {"profile": profile, "effective": resolve(updated)}
    if cmd == "preview":
        return preview(pm.episode_dir(args.episode))
    if cmd == "snapshot":
        if not args.confirm:
            raise ValueError("Chỉ chốt sau khi người dùng duyệt.")
        folder = pm.episode_dir(args.episode)
        lock = pm.local_path(folder, ".state.lock")
        lock.mkdir()
        try:
            return snapshot(folder, args.token)
        finally:
            lock.rmdir()
    if cmd in ("resolve", "prepare", "apply"):
        folder = pm.episode_dir(args.episode) if cmd != "resolve" else None
        old = episode(folder) if folder else None
        if old and cmd == "prepare":
            raise ValueError("Tập đã chốt. Dùng apply để đề xuất thay đổi.")
        profile = None if args.no_profile or name else args.profile or pm.active()
        settings = pm.load_profile(profile) if profile and not name else {}
        source = pm.parse_options(args.source)
        direct = pm.parse_options(args.values)
        if cmd == "apply" and name == "current" and old:
            if source:
                raise ValueError("Dùng --values để sửa bản chốt.")
            data = patch(old["workflow"], direct)
        else:
            data = resolve(settings, name, source, direct)
        if not folder:
            return {"workflow": data, "flags": flags(data)}
        current = episode(folder, True)
        if current and token(current) != args.token:
            raise ValueError("Đã có nháp. Dùng token của preview khi sửa.")
        records = pm.parse_options(args.inputs) if args.inputs else None
        if current and records is None:
            records = current["inputs"]
        if records is not None:
            prior = current or old or {}
            records = {**prior.get("inputs", {}), **records}
        return propose(folder, data, records)
    target = location(args.other if cmd == "duplicate" else name, write=True)
    if cmd in ("create", "duplicate", "import"):
        if target.exists():
            raise ValueError("Mã quy trình đã tồn tại.")
        if cmd == "import":
            if not re.fullmatch(r"[a-zA-Z0-9_-]+\.json", args.file):
                raise ValueError("Dùng tên tệp JSON trong thư mục gốc.")
            data = validate(pm.read_json(pm.local_path(pm.ROOT, args.file)))
        else:
            data = load(name if cmd == "duplicate" else args.base)
            data["name"] = target.stem
            data = patch(data, pm.parse_options(args.values), rename=True)
        data["id"] = target.stem
    else:
        data = load(name)
        if args.token != token(data):
            raise ValueError("Quy trình đã đổi. Đọc lại show.")
        if cmd == "edit":
            data = patch(data, pm.parse_options(args.values), rename=True)
        elif not args.confirm:
            raise ValueError("Cần xác nhận đặt lại hoặc xóa.")
        elif cmd == "delete":
            trash = pm.local_path(pm.ROOT, ".local/trash")
            trash.mkdir(exist_ok=True)
            root = pm.local_path(pm.ROOT, ".local/profiles")
            linked = [p.parent.name for p in root.glob("*/profile.json")
                      if pm.load_profile(p.parent.name).get("workflow") == name]
            if linked:
                raise ValueError("Chuyển hồ sơ sang quy trình khác trước khi xóa: " + ", ".join(linked))
            target.rename(trash / f"workflow-{name}-{uuid.uuid4().hex}.json")
            return {"archived": name}
        else:
            data = dict(load(data["base"]), id=name, name=data["name"])
    pm.write_json(target, validate(data))
    return {"workflow": data, "token": token(data)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for cmd in ("list", "validate", "show", "compare", "create", "duplicate", "edit", "reset",
                "delete", "import", "export", "use", "resolve", "prepare", "preview", "apply", "snapshot"):
        sub = commands.add_parser(cmd)
        sub.add_argument("--json", action="store_true", help="JSON là định dạng mặc định.")
        if cmd in ("prepare", "preview", "apply", "snapshot"):
            sub.add_argument("episode", type=pm.slug)
        if cmd not in ("list", "validate", "preview", "snapshot"):
            if cmd in ("resolve", "prepare"):
                sub.add_argument("--workflow", dest="name", type=pm.slug)
            else:
                sub.add_argument("name", type=pm.slug)
        if cmd in ("compare", "duplicate"):
            sub.add_argument("other", type=pm.slug)
        if cmd in ("import", "export"):
            sub.add_argument("file")
        if cmd == "create":
            sub.add_argument("--base", choices=BUILTINS, default="standard")
        if cmd in ("use", "resolve", "prepare", "apply"):
            group = sub.add_mutually_exclusive_group()
            group.add_argument("--profile", type=pm.slug)
            if cmd != "use":
                group.add_argument("--no-profile", action="store_true")
                sub.add_argument("--source")
        if cmd in ("create", "duplicate", "edit", "resolve", "prepare", "apply"):
            sub.add_argument("--values")
        if cmd in ("prepare", "apply"):
            sub.add_argument("--inputs")
            sub.add_argument("--token")
        if cmd in ("edit", "reset", "delete", "snapshot"):
            sub.add_argument("--token", required=True)
        if cmd in ("reset", "delete", "snapshot"):
            sub.add_argument("--confirm", action="store_true")
    args = parser.parse_args()
    readonly = ("show", "list", "compare", "validate", "resolve", "preview", "export")
    with nullcontext() if args.command in readonly else pm.mutation():
        result = manage(args)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, OverflowError) as error:
        sys.exit(f"Lỗi quy trình: {error}")
