"""Cấu hình cục bộ và lựa chọn đã duyệt của từng tập. Python 3.9+."""
import argparse
from contextlib import contextmanager
import hashlib
import json
import math
from pathlib import Path
import re
import shutil
import tempfile
import uuid

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ("logo", "watermark", "track")


def series():
    """Series riêng khai báo ở đầu 04_Templates/Formats/series-<mã>.md: template, name, format."""
    found = {}
    for path in sorted((ROOT / "04_Templates/Formats").glob("series-*.md")):
        head = re.match(r"---\n(.*?)\n---\n", path.read_text(encoding="utf-8"), re.S)
        meta = dict(re.findall(r"(?m)^(template|name|format): *(.+?) *$", head[1])) if head else {}
        if len(meta) == 3 and path.name == f"series-{meta['template']}.md":
            found[meta["template"]] = (meta["name"], meta["format"])
    return found


HOSTED = series()               # có người dẫn riêng
SERIES = {"toy-3d": ("3D khối đồ chơi", "explainer"), **HOSTED}  # tên, định dạng đi kèm, luôn dùng cách C
SECRET = re.compile(
    r"(?i)private key-----|(?:api[ _-]?key|token|password|secret|mật khẩu)\s*[:=]|"
    r"(?:sk-|github_pat_|gh[pousr]_|bearer\s+)[\w-]{12,}|://[^/\s]+:[^/\s]+@"
)


def read_json(path):
    try:
        value = json.loads(path.read_text(encoding="utf-8-sig"))
    except json.JSONDecodeError as error:
        raise ValueError(f"{path.name} sai JSON ở dòng {error.lineno}.") from None
    if not isinstance(value, dict):
        raise ValueError(f"{path.name} cần một đối tượng JSON.")
    return value


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=path.parent) as directory:
        temp = Path(directory) / "settings"
        with temp.open("w", encoding="utf-8") as stream:
            json.dump(value, stream, ensure_ascii=False, indent=2, allow_nan=False)
            stream.write("\n")
        temp.replace(path)


def slug(name):
    if not isinstance(name, str) or not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", name):
        raise ValueError("Dùng tên ngắn gồm chữ thường không dấu, số và dấu gạch ngang.")
    return name


def local_path(root, relative):
    path = root / relative
    if path.resolve() != path or not path.is_relative_to(root) or ".." in path.parts:
        raise ValueError("Đường dẫn vượt phạm vi hoặc có liên kết.")
    return path


def validate_value(key, value, spec):
    kind = spec["type"]
    if kind == "array":
        if not isinstance(value, list) or not value:
            raise ValueError(f"{key} cần danh sách có ít nhất một lựa chọn.")
        for item in value:
            validate_value(key, item, spec["items"])
        if len(set(value)) != len(value):
            raise ValueError(f"{key} có lựa chọn trùng.")
        return
    types = {"boolean": (bool,), "integer": (int,), "number": (int, float), "string": (str,)}
    if type(value) not in types[kind]:
        raise ValueError(f"{key} sai kiểu dữ liệu, cần " + (f"một trong {spec['enum']}." if "enum" in spec else f"{kind}."))
    if "const" in spec and value != spec["const"]:
        raise ValueError(f"{key} chỉ hỗ trợ {spec['const']}.")
    if "enum" in spec and value not in spec["enum"]:
        raise ValueError(f"{key} cần một trong {spec['enum']}.")
    if isinstance(value, str):
        if not value.strip() or len(value) > spec.get("maxLength", 500) or SECRET.search(value):
            raise ValueError(f"Kiểm tra độ dài và thông tin nhạy cảm trong {key}.")
        if any(ord(c) < 32 for c in value) or not re.fullmatch(spec.get("pattern", ".*"), value):
            raise ValueError(f"{key} sai định dạng.")
    if kind in ("integer", "number"):
        if not math.isfinite(value) or not spec.get("minimum", value) <= value <= spec.get("maximum", value):
            raise ValueError(f"{key} ngoài phạm vi.")


def validate(data, *, partial=False):
    schema = read_json(ROOT / "config/profile.schema.json")
    if not partial and "version" not in data:
        raise ValueError("Thiếu version trong profile.")
    for key, value in data.items():
        if key not in schema["properties"]:
            raise ValueError(f"Trường chưa hỗ trợ: {key}")
        if value is None and partial and key != "version":
            continue
        validate_value(key, value, schema["properties"][key])
    if data.get("template", "none") not in {"none", None, *SERIES}:
        raise ValueError("Chưa có mẫu này. Series cần tệp series-<mã>.md với template, name, format ở đầu tệp.")
    if data.get("format") and not (ROOT / "04_Templates/Formats" / f"format-{data['format']}.md").is_file():
        raise ValueError("Định dạng chưa có trong 04_Templates/Formats.")
    if data.get("style"):
        brand = (ROOT / "01_Brand/brand.md").read_text(encoding="utf-8")
        if f"| `{data['style']}` |" not in brand:
            raise ValueError("Phong cách chưa có trong bảng màu thương hiệu.")
    if data.get("font") and not (ROOT / "01_Brand/Fonts" / data["font"]).is_file():
        raise ValueError("Font chưa có trong 01_Brand/Fonts.")
    for field in ASSETS:
        if data.get(field) and ":" in data[field]:
            raise ValueError(f"Đường dẫn {field} không hợp lệ.")
    if partial:
        return
    title, form = SERIES.get(data.get("template"), (None, None))
    if form and (data.get("format", form) != form or data.get("method", "C") != "C"):
        raise ValueError(f"{title} cần format {form} và method C.")
    if data.get("music") == "file" and not data.get("track"):
        raise ValueError("Chọn tệp track trong audio/ hoặc đổi music.")
    if data.get("voice") == "Linh" and (data.get("method") == "C" or form):
        raise ValueError("Cách C cần giọng có mốc từng từ: Edge TTS hoặc VieNeu-TTS.")


def merged(*layers):
    result = {}
    for layer in layers:
        validate(layer, partial=True)
        current = result.get("template")
        form = SERIES.get(current, (None, None))[1]
        if form and (layer.get("format", form) != form or layer.get("method", "C") != "C"
                     or layer.get("template", current) != current):
            for key in ("template", "format", "method") + (
                    ("souvenir", "character", "character_name") if current in HOSTED else ()):
                result.pop(key, None)
        if layer.get("template") in SERIES:
            result.update(format=SERIES[layer["template"]][1], method="C")
        if layer.get("music") and layer["music"] != "file":
            result.pop("track", None)
        for key, value in layer.items():
            if value is None:
                result.pop(key, None)
            else:
                result[key] = value
    validate(result)
    return result


def profile_dir(name):
    return local_path(ROOT, Path(".local/profiles") / slug(name))


def load_profile(name):
    data = read_json(local_path(profile_dir(name), "profile.json"))
    validate(data)
    return data


def active():
    settings = local_path(ROOT, ".local/settings.json")
    if settings.exists():
        name = read_json(settings).get("active")
        if name is not None:
            return slug(name)
    return None


def select(name):
    if name is not None:
        load_profile(name)
    write_json(local_path(ROOT, ".local/settings.json"), {"active": name})


@contextmanager
def mutation():
    directory = local_path(ROOT, ".local")
    directory.mkdir(exist_ok=True)
    lock = directory / "profile.lock"
    try:
        lock.mkdir()
    except FileExistsError:
        raise ValueError("Đang ghi profile. Kiểm tra tiến trình trước khi thử lại.") from None
    try:
        yield
    finally:
        lock.rmdir()


def create(name, data, original=None):
    validate(data)
    folder = profile_dir(name)
    if folder.exists():
        raise ValueError("Tên profile đã tồn tại.")
    folder.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=folder.parent) as temp:
        ready = Path(temp) / "new"
        for subdir in ("assets", "audio"):
            (ready / subdir).mkdir(parents=True, exist_ok=True)
        if original:
            for key in ASSETS:
                if key in data:
                    src = local_path(profile_dir(original), data[key])
                    shutil.copyfile(src, ready / data[key])
        write_json(ready / "profile.json", data)
        ready.rename(folder)


def resolve(name, source, overrides):
    profile = load_profile(name) if name else {}
    defaults = read_json(ROOT / "config/defaults.json")
    options = merged(defaults, profile, source, overrides)
    if options.get("workflow"):
        from workflow_manager import flags, resolve as resolve_workflow

        def preferences(layer):
            values = {key: layer[key] for key in ("workflow",) if layer.get(key)}
            approvals = {}
            if "review_images" in layer:
                approvals["images"] = layer["review_images"]
            if "segment_review" in layer:
                approvals["segments"] = "individual" if layer["segment_review"] else "assembly"
            if approvals:
                values["approvals"] = approvals
            return values

        workflow = resolve_workflow(profile, source=preferences(source), direct=preferences(overrides))
        options.update(flags(workflow))
    if options.get("music") != "file":
        options.pop("track", None)
    for key in ASSETS:
        if options.get(key):
            if not name or not local_path(profile_dir(name), options[key]).is_file():
                raise ValueError(f"Thiếu {key} trong thư mục profile.")
    return {"profile": name, "options": options}


def episode_dir(name):
    folder = local_path(ROOT, Path("06_Projects") / slug(name))
    if not folder.is_dir():
        raise ValueError("Chưa có thư mục tập.")
    return folder


def prepare(name, episode, source, overrides):
    folder = episode_dir(episode)
    draft = local_path(folder, "profile.draft.json")
    if (folder / "profile.snapshot.json").exists():
        raise ValueError("Tập đã có snapshot. Dùng hồ sơ đã duyệt.")
    result = resolve(name, source, overrides)
    assets = {}
    for key in ASSETS:
        if key not in result["options"]:
            continue
        src = local_path(profile_dir(name), result["options"][key])
        raw = src.read_bytes()
        digest = hashlib.sha256(raw).hexdigest()
        kind = "audio" if key == "track" else "images"
        relative = f"assets/{kind}/profile-{key}-{digest}{src.suffix}"
        target = local_path(folder, relative)
        target.parent.mkdir(parents=True, exist_ok=True)
        if not target.exists():
            with tempfile.TemporaryDirectory(dir=target.parent) as directory:
                temp = Path(directory) / "asset"
                temp.write_bytes(raw)
                temp.replace(target)
        if target.read_bytes() != raw:
            raise ValueError(f"Tệp {key} của tập đã thay đổi.")
        assets[key] = relative
    result["assets"] = assets
    write_json(draft, result)
    return result


def snapshot(episode):
    from make_vo import frontmatter

    folder = episode_dir(episode)
    target = local_path(folder, "profile.snapshot.json")
    if target.exists():
        return read_episode(folder)
    brief = local_path(folder, "brief.md").read_text(encoding="utf-8")
    if frontmatter(brief).get("status") != "approved":
        raise ValueError("Chỉ lưu snapshot sau khi duyệt brief.")
    draft = local_path(folder, "profile.draft.json")
    result = read_episode(folder, draft=True)
    draft.rename(target)
    return result


def read_episode(folder, *, draft=False):
    filename = "profile.draft.json" if draft else "profile.snapshot.json"
    path = local_path(folder, filename)
    if not draft and not path.exists():
        if (folder / "profile.draft.json").exists():
            raise ValueError("Có cấu hình nháp. Duyệt brief và lưu snapshot trước khi tiếp tục.")
        return None
    data = read_json(path)
    options = data.get("options")
    assets = data.get("assets")
    if not isinstance(options, dict) or not isinstance(assets, dict):
        raise ValueError(f"{filename} thiếu options hoặc assets.")
    validate(options)
    if data.get("profile") is not None:
        slug(data["profile"])
    if set(assets) != set(ASSETS).intersection(options):
        raise ValueError("Danh sách tài nguyên của tập không khớp cấu hình.")
    for key in ASSETS:
        if key not in options:
            continue
        relative = assets.get(key, "")
        kind = "audio" if key == "track" else "images"
        if not isinstance(relative, str) or not re.fullmatch(
                rf"assets/{kind}/profile-{key}-[0-9a-f]{{64}}\.[a-z0-9]+", relative):
            raise ValueError(f"Đường dẫn {key} không hợp lệ.")
        src = local_path(folder, relative)
        if not src.is_file() or hashlib.sha256(src.read_bytes()).hexdigest() != src.stem.split("-")[-1]:
            raise ValueError(f"Thiếu hoặc sai nội dung {key} đã lưu trong tập.")
    return data


def storyboard_defaults(folder):
    data = read_episode(Path(folder).resolve())
    if not data:
        return {}
    options = data["options"]
    fields = {key: options[key] for key in ("format", "method", "style", "voice", "voice_rate",
              "bgm_volume", "formats", "segment_review", "template", "souvenir") if key in options}
    if local_path(Path(folder).resolve(), "workflow.snapshot.json").exists():
        import workflow_manager as wm
        fields.update(wm.flags(wm.episode(Path(folder).resolve())["workflow"]))
    if fields.get("template") == "none":
        del fields["template"]
    if options.get("music") in ("external", "none", "file"):
        fields["bgm"] = data["assets"]["track"] if options["music"] == "file" else "none"
    return fields


def parse_options(raw):
    if raw is None:
        return {}
    data = json.loads(raw)
    if not isinstance(data, dict):
        raise ValueError("Cần một đối tượng JSON.")
    return data


def manage(args):
    action = args.action
    name = getattr(args, "name", None)
    if action == "list":
        root = local_path(ROOT, ".local/profiles")
        return {"active": active(), "profiles": sorted(p.parent.name for p in root.glob("*/profile.json"))}
    if action == "show":
        name = name or active()
        return {"profile": name, "settings": load_profile(name) if name else {}}
    if action == "use":
        select(name)
        return {"active": name}
    if action == "create":
        create(name, {"version": 1, **parse_options(args.values)})
    elif action == "import":
        data = read_json(args.file)
        if any(key in data for key in ASSETS):
            raise ValueError("Chọn lại tài nguyên sau khi nhập profile.")
        create(name, data)
    elif action == "duplicate":
        create(args.new_name, load_profile(name), name)
        name = args.new_name
    elif action == "edit":
        data = merged(load_profile(name), parse_options(args.values))
        write_json(profile_dir(name) / "profile.json", data)
    elif action == "export":
        data = load_profile(name)
        for key in (*ASSETS, "creator"):
            data.pop(key, None)
        if data.get("music") == "file":
            data["music"] = "ask"
        with args.file.open("x", encoding="utf-8") as stream:
            json.dump(data, stream, indent=2, ensure_ascii=False)
        return {"exported": str(args.file)}
    elif action in ("reset", "delete"):
        if not args.confirm:
            raise ValueError("Cần xác nhận trước khi đặt lại hoặc xóa profile.")
        folder = profile_dir(name)
        if not folder.is_dir():
            raise ValueError("Profile không tồn tại.")
        if action == "delete":
            if active() == name:
                select(None)
            trash = local_path(ROOT, ".local/trash")
            trash.mkdir(exist_ok=True)
            folder.rename(trash / f"{name}-{uuid.uuid4().hex}")
            return {"archived": name}
        write_json(local_path(folder, "profile.json"), {"version": 1})
    elif action in ("resolve", "prepare"):
        name = None if args.no_profile else name or active()
        source = parse_options(args.source)
        overrides = parse_options(args.values)
        if action == "prepare":
            return prepare(name, args.episode, source, overrides)
        return resolve(name, source, overrides)
    elif action == "snapshot":
        return snapshot(args.episode)
    elif action == "episode":
        folder = episode_dir(args.episode)
        data = read_episode(folder)
        return {"snapshot": data, "storyboard": storyboard_defaults(folder) if data else {}}
    return {"profile": name, "settings": load_profile(name)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("list")
    commands.add_parser("show").add_argument("name", nargs="?")
    for action in ("use", "duplicate", "create", "edit", "import", "export", "reset", "delete"):
        command = commands.add_parser(action)
        command.add_argument("name", type=slug)
        if action == "duplicate":
            command.add_argument("new_name", type=slug)
        if action in ("create", "edit"):
            command.add_argument("--values", help="Các trường cấu hình JSON")
        if action in ("import", "export"):
            command.add_argument("file", type=Path)
        if action in ("reset", "delete"):
            command.add_argument("--confirm", action="store_true")
    for action in ("resolve", "prepare", "snapshot", "episode"):
        command = commands.add_parser(action)
        command.set_defaults(name=None)
        if action != "resolve":
            command.add_argument("episode", type=slug)
        if action in ("resolve", "prepare"):
            group = command.add_mutually_exclusive_group()
            group.add_argument("--name", type=slug)
            group.add_argument("--no-profile", action="store_true")
            command.add_argument("--source", help="Lựa chọn đã đọc từ source.md, dạng JSON")
            command.add_argument("--values", help="Ghi đè cho riêng tập này, dạng JSON")
    args = parser.parse_args()
    if args.action in ("list", "show", "episode", "resolve", "export"):
        result = manage(args)
    else:
        with mutation():
            result = manage(args)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, OverflowError) as exc:
        raise SystemExit(f"Lỗi cấu hình: {exc}") from None
