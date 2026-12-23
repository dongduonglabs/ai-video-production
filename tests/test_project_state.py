"""Mỗi ca chạy trong bản sao tối thiểu, không dùng hồ sơ thật."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import project_state as ps


class Episode(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="Thư mục video ")
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.folder = self.root / "06_Projects/hoi-an"
        self.folder.mkdir(parents=True)
        change = patch.object(ps, "ROOT", self.root)
        change.start()
        self.addCleanup(change.stop)

    def write(self, name, value):
        path = self.folder / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(value, encoding="utf-8")
        return path

    def doc(self, key, status="approved", extra="", body=""):
        return self.write(key + ".md", f"---\nstatus: {status}\n{extra}\n---\n{body}")

    def plan(self, parts=False, review_images=False):
        self.doc("research")
        self.doc("brief", extra=f"segment_review: {str(parts).lower()}\nreview_images: {str(review_images).lower()}",
                 body="# Brief: Hội An")
        self.doc("script")
        rows = "".join(f"| {i:02} | a | b | c | d | e |\n" for i in range(1, 8))
        self.doc("storyboard", extra="formats: [9x16]\nmethod: C",
                 body="## Duyệt phân đoạn\n| Phần | Cảnh |\n" + rows)
        self.doc("review", extra="verdict: pass-with-notes")

    def status(self):
        return ps.report(self.folder)

    def save(self, action="save", **kwargs):
        return ps.change(self.folder, action, **kwargs)

    def cli(self, *args, success=True):
        scripts = self.root / "scripts"
        scripts.mkdir(exist_ok=True)
        for name in ("project_state.py", "profile_manager.py", "make_vo.py", "version_manager.py",
                     "production_dependencies.py", "production_fingerprints.py", "asset_manager.py"):
            shutil.copy(ROOT / "scripts" / name, scripts)
        result = subprocess.run([sys.executable, "-B", str(scripts / "project_state.py"),
                                 *args, "--json"], capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(result.returncode == 0, success, result.stderr)
        return json.loads(result.stdout) if success else result.stderr


class StateTests(Episode):
    def test_read_only_legacy_and_filters(self):
        self.plan()
        (self.folder.parent / "_archive/abc").mkdir(parents=True)
        (self.folder.parent / "other").mkdir()
        initial = set(self.folder.iterdir())
        self.assertEqual(len(self.cli("list")), 2)
        self.assertEqual(self.cli("list", "--status", "not_started")[0]["slug"], "other")
        self.assertFalse(self.cli("list", "--since", "2999-01-01"))
        self.assertEqual(self.cli("check", "hoi-an")["title"], "Hội An")
        self.assertEqual(self.cli("history", "hoi-an"), [])
        self.assertEqual(set(self.folder.iterdir()), initial)

    def test_cli_sessions_and_move(self):
        self.cli("init", "hoi-an")
        self.cli("init", "hoi-an", success=False)
        self.doc("research")
        self.doc("brief", "draft")
        self.cli("pause", "hoi-an", "--note", "Bổ sung ảnh")
        self.root = self.root.rename(self.root.parent / (self.root.name + " moved"))
        self.addCleanup(shutil.rmtree, self.root)
        self.assertEqual(self.cli("status", "hoi-an")["status"], "paused")
        state = self.cli("resume", "hoi-an")
        self.assertEqual((state["step"], state["status"]), ("brief", "awaiting_approval"))
        self.assertEqual(state["resume_note"], "Bổ sung ảnh")
        self.assertEqual(len(self.cli("history", "hoi-an")), 3)

    def test_concurrent_and_duplicate_writes(self):
        token = self.save("init")["token"]
        self.save("pause", expected=token)
        with self.assertRaises(ValueError):
            self.save("resume", expected=token)
        self.save("pause")
        self.assertEqual(len(ps.journal(self.folder)), 2)
        (self.folder / ".state.lock").mkdir()
        with self.assertRaises(ValueError):
            self.save("resume")

    def test_crash_between_journal_and_cache(self):
        self.save("init")
        with patch.object(ps, "write_json", side_effect=OSError):
            with self.assertRaises(OSError):
                self.save("pause", note="Đang sửa")
        self.assertTrue(self.status()["warnings"])
        self.assertEqual(self.status()["status"], "paused")
        self.assertFalse(self.save("rebuild", expected=self.status()["token"])["warnings"])

    def test_preview_and_backup(self):
        self.save("pause")
        path = self.write(ps.STATE, "{")
        preview = self.cli("rebuild", "hoi-an")
        self.assertEqual(path.read_bytes(), b"{")
        self.cli("resume", "hoi-an", success=False)
        self.cli("rebuild", "hoi-an", "--apply", "--token", preview["token"])
        self.assertEqual(next(self.folder.glob("*.bak")).read_bytes(), b"{")
        self.assertEqual(self.status()["status"], "paused")

    def test_scope_and_secrets(self):
        for name in ("../other", "x/y", "Hội An", "_archive"):
            with self.assertRaises(ValueError):
                ps.folder_for(name)
        with self.assertRaises(ValueError):
            self.save("pause", note="token=example")
        self.assertFalse((self.folder / ps.LOG).exists())
        try:
            (self.folder / ps.STATE).symlink_to(self.root / "outside")
        except OSError:
            self.skipTest("Không có quyền tạo symlink")
        with self.assertRaises(ValueError):
            self.save("init")
        self.assertFalse((self.root / "outside").exists())

    def test_invalid_journal_preserved(self):
        path = self.write(ps.LOG, "{")
        self.cli("resume", "hoi-an", success=False)
        self.assertEqual(path.read_bytes(), b"{")
        self.assertEqual(self.cli("list")[0]["status"], "blocked")

    def test_input_and_failure(self):
        for hold in ("awaiting_input", "failed", "blocked"):
            self.save(hold=hold, note="Thiếu hình")
            with self.assertRaises(ValueError):
                self.save("resume")
            self.assertEqual(self.save("resume", note="Đã bổ sung")["blockers"], [])

    def test_snapshot_only(self):
        self.plan()
        self.write("profile.snapshot.json", json.dumps(
            {"profile": "travel", "options": {"version": 1, "template": "toy-3d"}, "assets": {}}))
        self.write("../../.local/active.json", '{"profile":"other"}')
        self.assertEqual(self.status()["profile_id"], "travel")
        self.assertEqual(self.status()["template"], "toy-3d")

    def test_new_project(self):
        if sys.platform == "win32":
            self.skipTest("Bash")
        self.cli("list")
        shutil.copy(ROOT / "scripts/new_project.sh", self.root / "scripts")
        base = ".claude/skills/video-brainstorm/templates"
        shutil.copytree(ROOT / base, self.root / base)
        for expected in (0, 1):
            result = subprocess.run(["bash", str(self.root / "scripts/new_project.sh"), "da-lat"],
                                    capture_output=True)
            self.assertEqual(result.returncode, expected, result.stderr)
        self.assertEqual(self.cli("status", "da-lat")["revision"], 1)


    def test_template_filter_before_research(self):
        self.write("source.md", "| Template (tuỳ chọn) | toy-3d |")
        self.assertEqual(self.cli("list", "--template", "toy-3d")[0]["slug"], "hoi-an")

    def test_edited_journal_cannot_insert_approvals(self):
        self.plan()
        self.save()
        event = json.loads((self.folder / ps.LOG).read_bytes())
        event["progress"]["done"] = ["assets", "voice", "layout"]
        self.write(ps.LOG, json.dumps(event))
        with self.assertRaises(ValueError):
            self.save("resume")

    def test_rebuild_incomplete_state(self):
        self.save("init")
        self.write(ps.STATE, '{"schema_version":1, "slug":"hoi-an"}')
        self.assertTrue(self.status()["needs_rebuild"])
        with self.assertRaises(ValueError):
            self.save("resume")
