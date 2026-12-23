"""Tiến độ từng tập. Tài liệu đã duyệt quyết định bước tiếp theo."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path, PureWindowsPath
import re
import sys
import uuid

from make_vo import frontmatter
from profile_manager import ROOT, SECRET, local_path, read_episode, slug, write_json

STATE = "project.state.json"
LOG = "project.events.jsonl"
DOCS = ("research", "brief", "script", "storyboard", "review")
STAGES = ("brainstorm", "brainstorm", "plan", "plan", "review")
HOLDS = ("paused", "awaiting_input", "changes_requested", "failed", "blocked")
STEPS = {
    "research": "Xác định nhu cầu nghiên cứu và chuẩn bị tư liệu",
    "brief": "Lập brief", "script": "Viết kịch bản", "storyboard": "Lập storyboard",
    "review": "Kiểm tra kế hoạch", "assets": "Kiểm tra quyền và chuẩn bị tài nguyên",
    "images": "Duyệt ảnh", "voice": "Chuẩn bị lời đọc theo lựa chọn của tập",
    "voice_review": "Duyệt bản giọng đọc", "composite": "Duyệt khung ghép lớp",
    "plan_review": "Duyệt kịch bản và storyboard",
    "segment": "Dựng phân đoạn", "segment_review": "Duyệt toàn bộ clip",
    "assembly": "Ghép thử và rà điểm cắt", "preview": "Duyệt bản ghép thử",
    "layout": "Duyệt bảng khung hình", "render": "Dựng bản cuối và kiểm tra đầu ra",
    "final": "Duyệt bản cuối", "export": "Chờ yêu cầu xuất bản đã duyệt",
    "exported": "Đã xuất", "repair": "Đối chiếu hồ sơ của tập",
}
GATES = ("assets", "images", "voice", "voice_review", "composite", "assembly", "preview", "layout", "render", "final")


def now():
    return datetime.now(timezone.utc).isoformat()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def safe(value):
    if (not isinstance(value, str) or len(value) > 500 or SECRET.search(value)
            or any(ord(c) < 32 for c in value) or re.search(r"(?:^|\s)(?:/|[A-Za-z]:[\\/])", value)):
        raise ValueError("Dữ liệu cần một dòng ngắn, không chứa thông tin xác thực.")
    return value


def folder_for(name):
    path = local_path(ROOT, Path("06_Projects") / slug(name))
    if not path.is_dir():
        raise ValueError("Chưa có thư mục tập.")
    return path


def read(folder, name):
    path = local_path(folder, name)
    return path.read_text(encoding="utf-8-sig") if path.exists() else ""


def table(body):
    """Read the first 'Phần' table only, preserving its order."""
    active = False
    for line in body.splitlines():
        line = line.strip()
        if not active:
            active = line.startswith("| Phần |")
        elif not line.startswith("|"):
            break
        elif not line.startswith("|---"):
            cells = [v.strip() for v in line.strip("|").split("|")]
            if len(cells) != 6 or not re.fullmatch(r"[0-9]+", cells[0]):
                raise ValueError("Cần đối chiếu dòng phân đoạn.")
            yield cells


def segments(folder, board, ledger):
    plan = [row[0] for row in table(board.partition("## Duyệt phân đoạn")[2])]
    if not plan or len(set(plan)) != len(plan):
        raise ValueError("Thiếu danh sách phân đoạn rõ ràng trong storyboard.")
    latest = {}
    for part, _, clip, layouts, _, decision in table(ledger):
        version = re.match(r"v(\d+)\b", clip)
        num = int(version[1]) if version else 0
        if part not in plan or (part in latest and num <= latest[part][0]):
            raise ValueError("Sai mã hoặc thứ tự phiên bản phân đoạn.")
        latest[part] = (num, clip, layouts, decision.split(";", 1)[0].strip().lower())
    result = {"total": len(plan), "approved": 0, "current": None, "version": None}
    for part in plan:
        num, clip, layouts, decision = latest.get(part, (0, "", "", "chưa dựng"))
        target = re.fullmatch(r"v\d+\s+(.+\.mp4)", clip)
        if target:
            if PureWindowsPath(target[1]).drive or ":" in target[1] or "\\" in target[1] or Path(target[1]).is_absolute():
                raise ValueError("Đường dẫn clip không hợp lệ.")
            local_path(folder, target[1])
        if decision in ("đã duyệt", "chờ duyệt", "cần duyệt lại"):
            if not num or not target:
                raise ValueError(f"Cần xác minh clip phần {part} (vN đường-dẫn.mp4).")
            path = local_path(folder, target[1])
            if not path.is_file() or not path.stat().st_size:
                raise ValueError(f"Thiếu clip phần {part} v{num}.")
        if decision == "đã duyệt":
            if not re.search("16[:x]9|9[:x]16", layouts):
                raise ValueError(f"Thiếu khổ đã xem phần {part}.")
            result["approved"] += 1
        elif result["current"] is None:
            status = {"chờ hình": "awaiting_input", "chưa dựng": "in_progress",
                      "chờ duyệt": "awaiting_approval", "cần sửa": "changes_requested",
                      "cần duyệt lại": "awaiting_approval"}.get(decision)
            if not status:
                raise ValueError(f"Cần xác minh quyết định phần {part}. Cột cuối của segments.md bắt đầu bằng: chờ hình, "
                                 "chưa dựng, chờ duyệt, cần sửa, đã duyệt hoặc cần duyệt lại, rồi dấu chấm phẩy.")
            result.update(current=part, version=num or None, status=status,
                          clip=safe(target[1]) if target else None)
    return result


def output_files(folder, formats, suffix=""):
    name = folder.name + suffix
    horizontal, vertical = "Horizontal_16x9/", "Vertical_9x16/"
    pairs = {"subtitles.srt": horizontal + name + ".srt"}
    if "16x9" in formats:
        pairs.update({"final-16x9.mp4": horizontal + name + "_16x9.mp4",
                      "thumbnail-16x9.jpg": horizontal + name + "_thumbnail.jpg"})
    if "9x16" in formats:
        pairs.update({"final-9x16.mp4": vertical + name + "_9x16.mp4",
                      "cover-9x16.jpg": vertical + name + "_cover.jpg"})
    return pairs


def fingerprint(path):
    if not path.is_file() or not path.stat().st_size:
        raise ValueError(f"Thiếu {path.name}.")
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def documents(folder):
    raw = {k: read(folder, k + ".md") for k in DOCS}
    meta = {k: frontmatter(v) for k, v in raw.items()}
    for key, fields in meta.items():
        if len(re.findall(r"(?m)^status:", raw[key].split("\n---", 1)[0])) > 1:
            raise ValueError(f"Trùng trạng thái trong {key}.md.")
        if fields.get("slug", folder.name) != folder.name:
            raise ValueError(f"Sai mã tập ở {key}.md.")
        if raw[key] and fields.get("status") not in (
                ["draft", "approved", "exported"] if key == "storyboard" else ["draft", "approved"]):
            raise ValueError(f"Cần kiểm tra status trong {key}.md.")
    draft = not local_path(folder, "profile.snapshot.json").exists()
    profile = read_episode(folder, draft=draft) if not draft or local_path(
        folder, "profile.draft.json").exists() else None
    if draft and profile and meta["brief"].get("status") == "approved":
        raise ValueError("Brief đã duyệt, cần chốt profile.snapshot.json.")
    options = (profile or {}).get("options", {})
    fields = {**options, **meta["research"], **meta["storyboard"], **meta["brief"]}
    if not raw["brief"]:
        source = read(folder, "source.md")
        choice = re.search(r"(?m)^\| Template \(tuỳ chọn\) \| *([a-z0-9-]+) *\|", source)
        if choice and not meta["research"].get("template"):
            fields["template"] = choice[1]
    elif "template" not in meta["brief"] and "template" not in meta["storyboard"] and fields.get("format"):
        fields.pop("template", None)
    title = re.search(r"^# (?:Brief:\s*)?(.+)$", raw["brief"], re.M)
    supplied = fields.get("formats", ["16x9", "9x16"])
    formats = ([v.strip(" \'\"") for v in supplied.strip("[]").split(",")]
               if isinstance(supplied, str) else supplied)
    if not formats or not set(formats) <= {"16x9", "9x16"} or len(set(formats)) != len(formats):
        raise ValueError("Khổ hình không hợp lệ.")
    docs = {k: v.get("status", "missing") for k, v in meta.items()}
    if docs["research"] == "missing" and (
            re.search(r"(?im)^\s*(?:[-*] )?Không nghiên cứu:\s*\S", raw["brief"])
            or meta["brief"].get("research") in ("skip", "khong-can")
            # An older episode whose later documents are all approved has already passed this step.
            or (all(docs[k] == "approved" for k in ("brief", "script", "review"))
                and docs["storyboard"] in ("approved", "exported"))):
        docs["research"] = "skipped"
    state = dict(title=safe(title[1]) if title else folder.name, documents=docs,
                 profile_id=(profile or {}).get("profile"), formats=formats,
                 template=safe(fields.get("template") or fields.get("format") or ""),
                 method=safe(fields.get("method") or ""), verdict=safe(meta["review"].get("verdict", "")))
    return state, raw, fields, meta


def locate(folder, state, progress, action=None, suffix=""):
    info, raw, fields, meta = documents(folder)
    state.update(info)
    docs = info["documents"]
    state["stage"] = "brainstorm"

    def at(step, status="in_progress", description=None):
        state.update(step=step, status=status, next_action=description or STEPS[step])

    gates = {}
    workflow = None
    if any(local_path(folder, "workflow." + part + ".json").exists() for part in ("snapshot", "draft")):
        import workflow_manager as wm
        frozen = wm.episode(folder)
        if not frozen and docs["brief"] == "approved":
            raise ValueError("Cần chốt quy trình sau khi duyệt brief.")
        workflow = frozen or wm.episode(folder, True)
        config = workflow["workflow"]
        gates = config["approvals"]
        state.update(workflow=config["id"], workflow_revision=workflow["revision"],
                     inputs=wm.inventory(folder, workflow["inputs"]))
        if frozen:
            if meta["brief"].get("workflow", config["id"]) != config["id"]:
                raise ValueError("Quy trình trong brief không khớp bản chốt.")
            for key, value in wm.flags(config).items():
                for doc in ("brief", "storyboard", "review"):
                    if key in meta[doc] and meta[doc][key].lower() != str(value).lower():
                        raise ValueError(f"Đối chiếu {key} với quy trình đã duyệt.")
                fields[key] = value
            if "invalid" in state["inputs"].values():
                raise ValueError("Kiểm tra đầu vào bị thiếu hoặc sai của quy trình.")
    elif (fields.get("workflow") or progress.get("policy")) and docs["brief"] == "approved":
        raise ValueError("Thiếu workflow.snapshot.json.")
    for key, stage in zip(DOCS, STAGES):
        if key == "script" and gates.get("plan") == "joint" and docs[key] == "draft":
            state["stage"] = "plan"
            if docs["storyboard"] == "missing":
                return at("storyboard")
            if docs["storyboard"] == "draft":
                return at("plan_review", "awaiting_approval")
        state["stage"] = stage
        if key == "review" and info["verdict"] == "fail":
            return at("review", "changes_requested", "Xem review.md và sửa phần được chỉ định")
        if docs[key] == "draft":
            return at(key, "awaiting_approval", f"Xem và duyệt {key}.md")
        if docs[key] == "missing":
            return at(key, "not_started" if key == "research" and not any(raw.values()) else "in_progress")
    if meta["review"].get("mode", "plan") != "plan" and docs["storyboard"] != "exported":
        raise ValueError("Đối chiếu review đầu ra với review kế hoạch trước khi tiếp tục.")
    if info["verdict"] not in ("pass", "pass-with-notes"):
        raise ValueError("Thiếu kết luận review hợp lệ.")
    for key in ("template", "segment_review", "host", "host_version", "passport", "souvenir"):
        if len({meta[k][key] for k in ("brief", "storyboard", "review") if key in meta[k]}) > 1:
            raise ValueError(f"Các tài liệu chưa thống nhất {key}.")
    for key in ("segment_review", "review_images"):
        if str(fields.get(key, False)).lower() not in ("true", "false"):
            raise ValueError(f"Cần xác định {key}.")
    state["stage"] = "cook"
    formats = info["formats"]
    if docs["storyboard"] == "exported":
        if progress.get("tracked") and "final" not in progress["done"]:
            raise ValueError("Chưa có mốc duyệt bản cuối.")
        if not re.fullmatch(r"(?:_v[0-9]+)?", suffix):
            raise ValueError("Hậu tố xuất không hợp lệ.")
        for source, dest in output_files(folder, formats, suffix).items():
            actual = fingerprint(local_path(folder, "output/" + source))
            if (actual != progress.get("files", {}).get(source, actual)
                    or actual != fingerprint(local_path(ROOT, "07_Exports/" + dest))):
                raise ValueError(f"Bản xuất khác {source}.")
        return at("exported", "exported")

    ledger = read(folder, "segments.md")
    parts = str(fields.get("segment_review", False)).lower() == "true"
    if parts:
        state["segments"] = segments(folder, raw["storyboard"], ledger)
    # Bind downstream milestones to the approved plan and current clip rows.
    plan_docs = raw
    if workflow:
        # Decisions about review frequency alone do not change the approved content.
        plan_docs = {key: re.sub(r"(?m)^(?:segment_review|review_images|workflow):[^\n]*\n", "", content)
                     for key, content in raw.items()}
    plan = digest(json.dumps(plan_docs, sort_keys=True).encode())
    changes, marks, affected = {}, {}, set()
    tracked = local_path(folder, "production.manifest.json").exists()
    if tracked:
        import production_reuse as reuse
        changes, marks = reuse.tracked_changes(folder)
        # The marks cover every scene, also results that were never recorded in the manifest.
        # They are compared with the last saved state, so recording first cannot hide a change.
        saved = progress.get("reuse_marks")
        affected = ({k for k, v in marks.items() if saved.get(k) != v} if saved
                    else {reuse.dep.gate(k) for k in changes} - {None})
        # Keep a separate semantic baseline so administrative dates do not reopen approvals.
        semantic = {k: reuse.digest(reuse.dep.semantic(v)) for k, v in plan_docs.items()}
        previous_docs = progress.get("reuse_docs", {})
        edited = {k for k, value in semantic.items() if value != previous_docs.get(k)}
        state["reuse_changes"] = sorted(changes)
    if progress.get("plan") != plan:
        if (not tracked or not progress.get("reuse_plan") or
                edited.intersection(("brief", "research", "review")) or
                ("script" in edited and "doc.script" not in changes) or
                ("storyboard" in edited and not affected)):
            progress.clear()
            progress.update(done=[], tracked=True)
        progress["plan"] = plan
    if tracked:
        progress.update(reuse_plan=True, reuse_docs=semantic, reuse_marks=marks)
        if affected:
            cutoff = min(GATES.index(k) for k in affected)
            progress["done"] = [k for k in progress["done"] if GATES.index(k) < cutoff]
            progress.pop("files", None)
    elif progress.get("reuse_plan"):
        raise ValueError("Thiếu production.manifest.json. Đối chiếu trước khi tiếp tục.")
    rows = digest(str(list(table(ledger)) if parts else []).encode())
    done = progress["done"]
    if workflow:
        policy = {"gates": gates, "inputs": workflow["inputs"]}
        previous = progress.get("policy")
        if previous and (not isinstance(previous, dict) or not isinstance(previous.get("gates"), dict)
                         or not isinstance(previous.get("inputs"), dict)):
            raise ValueError("Kiểm tra quy trình trong nhật ký.")
        if previous and previous != policy:
            # Revisit the earliest affected task. Interaction preferences are independent.
            cutoff = "assembly"
            changed_inputs = {k for k in wm.KINDS if previous["inputs"].get(k) != policy["inputs"].get(k)}
            if changed_inputs - {"voice"}:
                cutoff = "assets"
            elif gates["images"] and not previous["gates"]["images"]:
                cutoff = "images"
            elif changed_inputs:
                cutoff = "voice"
            elif gates["voice"] and not previous["gates"]["voice"]:
                cutoff = "voice_review"
            elif gates["composite"] and not previous["gates"]["composite"]:
                cutoff = "composite"
            done[:] = [k for k in done if GATES.index(k) < GATES.index(cutoff)]
            progress.pop("files", None)
        progress["policy"] = policy
    if progress.get("rows") != rows:
        done[:] = [k for k in done if k in ("assets", "images", "voice", "voice_review", "composite")]
        progress["rows"] = rows

    def pending(step):
        if step in done:
            return False
        at(step, "awaiting_approval" if step in ("images", "voice_review", "composite", "preview", "layout", "final")
           else "in_progress")
        return True

    if parts and state["segments"]["approved"] and not done:
        # Preserve legacy clip decisions; confirm missing prerequisite records explicitly.
        state["legacy_hint"] = "Đã có clip duyệt. Đối chiếu mốc tư liệu và lời đọc, không tạo lại."
    if pending("assets"):
        if any(value == "provided" for key, value in state.get("inputs", {}).items() if key != "voice"):
            state.update(status="awaiting_input", next_action="Xác minh các đầu vào đã cung cấp trước khi dựng")
        return
    if str(fields.get("review_images", False)).lower() == "true" and pending("images"):
        return
    voice = state.get("inputs", {}).get("voice")
    if voice not in ("verified", "not_required") and pending("voice"):
        if voice == "provided":
            state.update(status="awaiting_input", next_action="Kiểm tra giọng đã cung cấp trước khi tạo giọng")
        return
    if voice != "not_required" and gates.get("voice") and pending("voice_review"):
        return
    if gates.get("composite") and pending("composite"):
        return
    if parts and state["segments"]["current"]:
        part = state["segments"]
        step = "segment_review" if part["status"] == "awaiting_approval" else "segment"
        return at(step, part["status"], f"{STEPS[step]} {part['current']}" +
                  (f" v{part['version']}" if part["version"] else ""))
    if parts and any(k.startswith("segment.") for k in changes):
        part = next(k for k in changes if k.startswith("segment."))
        return at("segment", "changes_requested", f"Đối chiếu phiên bản và duyệt lại {part}")
    if pending("assembly") or ((parts or gates.get("assembly_preview")) and pending("preview")) or pending("layout"):
        return
    if changes and action == "render":
        raise ValueError("Cần đối chiếu kết quả và cập nhật danh mục trước khi chốt render.")
    if "render" not in done and action != "render":
        return at("render")
    files = {k: fingerprint(local_path(folder, "output/" + k)) for k in output_files(folder, formats)}
    if action == "render" and "render" not in done:
        progress["files"] = files
        return at("render")
    if files != progress.get("files"):
        raise ValueError("Đầu ra đã đổi. Kiểm tra và mở lại mốc render.")
    output_review = read(folder, "review-output.md")
    if output_review:
        review = frontmatter(output_review)
        if review.get("verdict") == "fail":
            return at("review_output", "changes_requested", "Xử lý lỗi trong review-output.md")
        if review.get("status") != "approved" or review.get("verdict") not in ("pass", "pass-with-notes"):
            return at("review_output", "awaiting_approval", "Đối chiếu và duyệt review-output.md")
    if not pending("final"):
        at("export", "completed")


def journal(folder):
    events = []
    for line in read(folder, LOG).splitlines():
        item = json.loads(line)
        if (not isinstance(item, dict) or item.get("revision") != len(events) + 1
                or item.get("slug") != folder.name or not isinstance(item.get("progress"), dict)
                or not isinstance(item["progress"].get("done", []), list)
                or any(k not in GATES for k in item["progress"].get("done", []))):
            raise ValueError("Nhật ký không hợp lệ.")
        if not isinstance(item.get("step"), str) or not isinstance(item.get("action"), str):
            raise ValueError("Thiếu bước trong nhật ký.")
        if item.get("status") not in (*HOLDS, "not_started", "in_progress", "awaiting_approval", "completed", "exported"):
            raise ValueError("Trạng thái nhật ký không hợp lệ.")
        if item.get("hold") not in (*HOLDS, None) or not isinstance(item.get("time"), str):
            raise ValueError("Mốc nhật ký không hợp lệ.")
        safe(item.get("note"))
        safe(item.get("suffix"))
        if not re.fullmatch(r"(?:_v[0-9]+)?", item["suffix"]):
            raise ValueError("Hậu tố trong nhật ký không hợp lệ.")
        done = item["progress"].get("done", [])
        if ("files" in item["progress"] and not isinstance(item["progress"]["files"], dict)):
            raise ValueError("Danh sách đầu ra sai trong nhật ký.")
        if done != [gate for gate in GATES if gate in done]:
            raise ValueError("Sai thứ tự mốc trong nhật ký.")
        previous = events[-1]["progress"].get("done", []) if events else []
        added = [gate for gate in done if gate not in previous]
        if added and added != [item["action"]]:
            raise ValueError("Thiếu quyết định trong nhật ký.")
        events.append(item)
    return events


def inspect(folder, events, action=None, note="", hold=None, suffix="", cutoff=None):
    last = events[-1] if events else {}
    progress = dict(last.get("progress", {}))
    progress["done"] = list(progress.get("done", []))
    if action == "init":
        progress["tracked"] = True
    if action == "restore" and cutoff:
        progress["done"] = [k for k in progress["done"] if GATES.index(k) < GATES.index(cutoff)]
        progress.pop("files", None)
    if action == "reopen":
        progress["done"] = [k for k in progress["done"] if k not in ("render", "final")]
        progress.pop("files", None)
    state = dict(schema_version=1, slug=folder.name, stage="brainstorm", blockers=[],
                 updated_at=last.get("time"), revision=len(events),
                 resume_note=note or last.get("note", ""), progress=progress,
                 suffix=suffix or last.get("suffix", ""))
    try:
        locate(folder, state, progress, action, state["suffix"])
    except (ValueError, OSError, TypeError, KeyError) as err:
        reason = str(err) if isinstance(err, ValueError) else "Kiểm tra tệp và quyền đọc của tập."
        if SECRET.search(reason):
            reason = "Kiểm tra lại dữ liệu nhạy cảm trong tập."
        state.update(step="repair", status="blocked", blockers=[reason], next_action=STEPS["repair"])
    if action in GATES:
        if action != state["step"] or state["blockers"] or state["status"] == "awaiting_input":
            raise ValueError(f"Chưa thể chốt {action}. {' '.join(state['blockers']) or state['next_action']}")
        progress["done"].append(action)
        # Re-evaluate the next gate without modifying the previous event.
        new = dict(last, progress=progress, note=state["resume_note"], hold=None)
        return inspect(folder, [*events, new], "advance") | {"revision": len(events)}
    if action is None:
        hold = last.get("hold")
    if hold and state["status"] != "exported":
        state["hold"] = hold
    if hold and not state["blockers"] and state["status"] != "exported":
        state["status"] = hold
        if hold in ("blocked", "failed", "awaiting_input"):
            state["blockers"].append(state["resume_note"])
    return state


def token(folder):
    h = hashlib.sha256()
    for name in (STATE, LOG, "workflow.snapshot.json", "workflow.draft.json", "production.manifest.json"):
        path = local_path(folder, name)
        if path.exists():
            h.update(name.encode() + path.read_bytes())
    return h.hexdigest()


def report(folder):
    before = token(folder)
    events = journal(folder)
    state = inspect(folder, events)
    path = local_path(folder, STATE)
    warnings = []
    needs_rebuild = False
    if path.exists():
        try:
            old = json.loads(read(folder, STATE))
        except ValueError:
            old = None
        if (not isinstance(old, dict) or old.get("slug") != folder.name or old.get("schema_version") != 1
                or not {"revision", "stage", "status", "step", "progress", "next_action"} <= old.keys()):
            needs_rebuild = True
            warnings.append("State bị lỗi. Xem trước rebuild.")
        elif old != state:
            warnings.append("State lệch với tài liệu hoặc nhật ký. Đối chiếu trước khi lưu.")
    elif events:
        needs_rebuild = True
        warnings.append("Thiếu state. Xem trước rebuild.")
    if path.exists() and not events:
        needs_rebuild = True
        warnings.insert(0, "Thiếu nhật ký. Xem trước rebuild.")
    if before != token(folder):
        raise ValueError("Tiến độ vừa thay đổi. Đọc lại status.")
    state.update(warnings=warnings, token=before, needs_rebuild=needs_rebuild)
    return state


def commit_event(folder, events, state, action):
    state["updated_at"] = now()
    state["revision"] = len(events) + 1
    event = {k: state.get(k) for k in ("slug", "revision", "stage", "step", "status",
                                       "hold", "progress", "suffix", "documents", "segments", "workflow", "workflow_revision", "inputs")}
    event.update(time=state["updated_at"], action=action, note=state["resume_note"])
    # Journal first: a crash before updating the cache can be recovered from it.
    temp = folder / (".events-" + uuid.uuid4().hex)
    try:
        with temp.open("x", encoding="utf-8") as stream:
            for row in [*events, event]:
                stream.write(json.dumps(row, ensure_ascii=False) + "\n")
            stream.flush()
            os.fsync(stream.fileno())
        temp.replace(folder / LOG)
    finally:
        temp.unlink(missing_ok=True)
    write_json(folder / STATE, state)
    return report(folder)


def checkpoint(folder, events, state, action, result):
    """Keep a light version of each new decision. A full disk must not lose the decision itself."""
    last = events[-1] if events else {}
    approved = {k for k, v in state["documents"].items() if v in ("approved", "exported")} if "documents" in state else set()
    before = last.get("documents") or {}
    news = (action in GATES or any(before.get(k) != state["documents"][k] for k in approved)
            or any((last.get("progress") or {}).get(k) != state["progress"].get(k) for k in ("plan", "rows")))
    if action != "restore" and news and (approved or state["progress"].get("done")):
        try:
            import version_manager
            result["version"] = version_manager.create(
                folder, state["resume_note"] or STEPS.get(action, "Quyết định mới"), trigger="approval")["id"]
        except (ValueError, OSError) as error:
            result["version_warning"] = f"Chưa lưu được phiên bản: {error}"
    return result


def change(folder, action, *, expected=None, note="", hold=None, suffix="", cutoff=None):
    safe(note)
    if suffix and not re.fullmatch(r"_v[0-9]+", suffix):
        raise ValueError("Dùng hậu tố _v2, _v3…")
    lock = local_path(folder, ".state.lock")
    before = token(folder)
    try:
        lock.mkdir()
    except FileExistsError:
        raise ValueError("Tập đang được ghi. Kiểm tra .state.lock.") from None
    try:
        if (expected or before) != token(folder):
            raise ValueError("Phiên khác đã cập nhật tập. Đọc lại status.")
        events = journal(folder)
        current = report(folder)
        path = folder / STATE
        if action == "rebuild":
            if not expected:
                raise ValueError("Xem trước rebuild để lấy token.")
            if path.exists():
                backup = folder / (STATE + "." + uuid.uuid4().hex + ".bak")
                with backup.open("xb") as stream:
                    stream.write(path.read_bytes())
        elif current["needs_rebuild"]:
            raise ValueError(current["warnings"][0])
        if action == "init" and (events or path.exists()):
            raise ValueError("Đã có trạng thái.")
        if action == "reopen" and current["step"] not in ("render", "final", "export", "repair", "review_output"):
            raise ValueError("Chỉ mở lại khi đang xử lý bản cuối.")
        if action in ("save", "restore") and not hold:
            hold = current.get("hold")
        if action in GATES and current.get("hold"):
            raise ValueError("Cần resume trước khi chốt mốc.")
        if action == "pause":
            hold = "paused"
        if hold and hold not in HOLDS:
            raise ValueError("Trạng thái không hợp lệ.")
        if hold and hold != "paused" and not note:
            raise ValueError("Cần ghi lý do.")
        if action == "rebuild":
            hold = current.get("hold")
        state = inspect(folder, events, action, note, hold, suffix, cutoff)
        if action == "resume" and current.get("hold") in ("failed", "blocked", "awaiting_input") and not note:
            raise ValueError("Xác minh đã xử lý vướng mắc và ghi --note trước khi tiếp tục.")
        if action == "init" and state["blockers"]:
            raise ValueError(state["blockers"][0])
        if action == "resume" and state["blockers"]:
            raise ValueError(state["blockers"][0])
        if state["status"] == "exported" and action in ("pause", "reopen"):
            raise ValueError("Tập đã xuất.")
        if events and state == {k: v for k, v in current.items() if k not in ("token", "warnings", "needs_rebuild")} \
                and not current["warnings"] and action != "rebuild":
            return current
        result = commit_event(folder, events, state, action)
        return checkpoint(folder, events, state, action, result)
    finally:
        lock.rmdir()


def listing(args):
    root = local_path(ROOT, "06_Projects")
    rows = []
    if not root.is_dir():
        return rows
    for path in root.iterdir():
        if not re.fullmatch("[a-z0-9]+(-[a-z0-9]+)*", path.name) or not path.is_dir():
            continue
        try:
            folder = folder_for(path.name)
            row = report(folder)
        except (ValueError, OSError) as err:
            row = dict(slug=path.name, status="blocked", blockers=[str(err)])
        if not row.get("updated_at"):
            row["updated_at"] = datetime.fromtimestamp(path.lstat().st_mtime, timezone.utc).isoformat()
        if all(not v or row.get(k) == v for k, v in (
                ("status", args.status), ("template", args.template), ("profile_id", args.profile))):
            if not args.since or row["updated_at"][:10] >= args.since:
                rows.append(row)
    return sorted(rows, key=lambda row: row["updated_at"], reverse=True)


def main():
    if sys.platform == "win32":
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for cmd in ("list", "init", "status", "history", "check", "resume", "pause",
                "save", "finish", "reopen", "rebuild"):
        sub = commands.add_parser(cmd)
        sub.add_argument("--json", action="store_true")
        if cmd == "list":
            for key in ("status", "template", "profile", "since"):
                sub.add_argument("--" + key)
            continue
        sub.add_argument("slug")
        if cmd == "finish":
            sub.add_argument("gate", choices=GATES)
        if cmd == "save":
            sub.add_argument("--hold", choices=HOLDS)
            sub.add_argument("--suffix", default="")
        if cmd == "rebuild":
            sub.add_argument("--apply", action="store_true")
        if cmd not in ("status", "check", "history"):
            sub.add_argument("--note", default="")
            sub.add_argument("--token", required=cmd in ("finish", "reopen", "save"))
    args = parser.parse_args()
    cmd = args.command
    if cmd == "list":
        result = listing(args)
    else:
        folder = folder_for(args.slug)
        if cmd == "history":
            result = journal(folder)
        elif cmd in ("status", "check") or (cmd == "rebuild" and not args.apply):
            result = report(folder)
            if cmd != "rebuild":
                import asset_manager
                result["asset_warnings"] = asset_manager.episode_warnings(folder)
        else:
            result = change(folder, getattr(args, "gate", cmd), expected=args.token,
                            note=args.note, hold=getattr(args, "hold", None),
                            suffix=getattr(args, "suffix", ""))
    if args.json or not isinstance(result, list):
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        for row in result:
            print(row.get("updated_at") or row.get("time"), row["slug"], row.get("template", ""),
                  row["status"], row.get("step", ""), row.get("action", ""), row.get("note", ""))
    if cmd == "check" and (result["warnings"] or result["blockers"]):
        return 1
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, OSError) as error:
        sys.exit(f"Lỗi: {error}")
