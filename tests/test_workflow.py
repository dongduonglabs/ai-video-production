"""Workflow tests use copies of the kit, never user profiles or real media."""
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
import workflow_manager as wm
import project_state as ps


class Workspace(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="Quy trình ")
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.folder = self.root / "06_Projects/demo"
        self.folder.mkdir(parents=True)
        for name in ("scripts", "config", "01_Brand/Fonts"):
            shutil.copytree(ROOT / name, self.root / name)
        for module in (wm.pm, ps):
            mock = patch.object(module, "ROOT", self.root)
            mock.start()
            self.addCleanup(mock.stop)

    def run_cli(self, *args, tool="workflow_manager", fail=False):
        result = subprocess.run([sys.executable, "-B", "scripts/" + tool + ".py", *args],
                                cwd=self.root, capture_output=True, encoding="utf-8")
        self.assertNotIn("Traceback", result.stderr)
        self.assertEqual(result.returncode == 0, not fail, (args, result.stderr))
        return result.stderr if fail else json.loads(result.stdout)

    def cli(self, *args, **kw):
        return self.run_cli(*args, **kw)

    def profile(self, *args):
        return self.cli(*args, tool="profile_manager")

    def doc(self, key, status="approved", extra="", body=""):
        path = self.folder / (key + ".md")
        path.write_text(f"---\nstatus: {status}\n{extra}\n---\n{body}", encoding="utf-8")
        return path

    def plan(self):
        for key in ("brief", "research", "script"):
            self.doc(key)
        self.doc("storyboard", body="## Duyệt phân đoạn\n| Phần | Cảnh |\n| 01 | 1 | a | b | c | d |\n")
        self.doc("review", extra="verdict: pass")

    def freeze(self, name, inputs=None, values=None):
        data = wm.patch(wm.load(name), values or {})
        proposal = wm.propose(self.folder, data, inputs)
        return wm.snapshot(self.folder, proposal["token"])

    def advance(self, *steps):
        for step in steps:
            state = ps.report(self.folder)
            self.assertEqual(state["step"], step, state)
            result = ps.change(self.folder, step, expected=state["token"])
        return result


class Workflows(Workspace):
    def test_presets(self):
        self.assertEqual(len(self.cli("validate")), 4)
        self.assertEqual(self.cli("resolve")["workflow"]["id"], "standard")
        self.assertEqual(wm.load("guided")["interaction"]["guidance"], "detailed")
        self.assertEqual(wm.load("streamlined")["interaction"]["questions"], "grouped")
        self.assertIn("approvals.voice", self.cli("compare", "standard", "detailed"))
        self.cli("create", "standard", fail=True)
        self.cli("duplicate", "guided", "../outside", fail=True)

    def test_custom_lifecycle(self):
        start = self.cli("create", "personal", "--base", "detailed")
        token = start["token"]
        edit = self.cli("edit", "personal", "--token", token,
                        "--values", '{"approvals":{"voice":false}}')
        self.assertFalse(edit["workflow"]["approvals"]["voice"])
        self.cli("reset", "personal", "--token", edit["token"], fail=True)
        reset = self.cli("reset", "personal", "--token", edit["token"], "--confirm")
        self.assertTrue(reset["workflow"]["approvals"]["voice"])
        self.cli("delete", "personal", "--token", reset["token"], "--confirm")
        self.assertEqual(len(list((self.root / ".local/trash").glob("*.json"))), 1)

    def test_concurrent_edit(self):
        first = self.cli("duplicate", "guided", "travel")
        self.cli("edit", "travel", "--values", '{"name":"Du lịch"}', "--token", first["token"])
        self.cli("edit", "travel", "--values", '{"name":"Cũ"}', "--token", first["token"], fail=True)
        self.assertEqual(wm.load("travel")["name"], "Du lịch")
        (self.root / ".local/profile.lock").mkdir()
        self.cli("create", "other", fail=True)

    def test_errors_name_the_option_and_its_values(self):
        with self.assertRaisesRegex(ValueError, "individual.*assembly"):
            wm.patch(wm.load("standard"), {"approvals": {"segments": True}})
        with self.assertRaisesRegex(ValueError, "template.*approvals"):
            wm.patch(wm.load("standard"), {"template": "place"})

    def test_portability(self):
        self.cli("export", "detailed", "preset.json")
        self.cli("export", "standard", "preset.json", fail=True)
        self.cli("import", "private", "preset.json")
        self.assertEqual(self.cli("compare", "private", "detailed"), {})
        self.cli("export", "private", "../elsewhere.json", fail=True)
        self.cli("import", "bad", "../elsewhere.json", fail=True)

    def test_unsafe_customization(self):
        for update in ({"approvals": {"layout": False}}, {"approvals": {"assembly_preview": False}},
                       {"approval": True}, {"approvals": {"voice": 1}}, {"name": "token=test"},
                       {"interaction": {"questions": "none"}}, {"inputs": {"upload": True}}):
            with self.subTest(update=update), self.assertRaises(ValueError):
                wm.patch(wm.load("standard"), update, rename=True)
        malicious = wm.load("standard")
        malicious["approvals"]["export"] = True
        (self.root / "bad.json").write_text(json.dumps(malicious))
        self.cli("import", "bad", "bad.json", fail=True)

    def test_priority(self):
        profile = {"workflow": "detailed", "review_images": False, "segment_review": False}
        self.assertFalse(wm.resolve(profile)["approvals"]["images"])
        self.assertTrue(wm.resolve(profile, "guided")["approvals"]["images"])
        data = wm.resolve(profile, "guided", {"workflow": "streamlined"},
                          {"approvals": {"voice": True}})
        self.assertEqual(data["id"], "streamlined")
        self.assertTrue(data["approvals"]["voice"])

    def test_multiple_profiles(self):
        self.profile("create", "one")
        self.profile("create", "two")
        self.profile("use", "one")
        self.cli("use", "streamlined")
        self.cli("use", "detailed", "--profile", "two")
        self.assertFalse(self.profile("resolve")["options"]["segment_review"])
        self.assertTrue(self.profile("resolve", "--name", "two")["options"]["review_images"])
        self.assertEqual(self.cli("resolve", "--workflow", "guided")["workflow"]["id"], "guided")
        self.assertEqual(self.profile("show")["settings"]["workflow"], "streamlined")

    def test_linked_profile(self):
        self.profile("create", "one")
        data = self.cli("create", "custom")
        self.cli("use", "custom", "--profile", "one")
        self.cli("delete", "custom", "--token", data["token"], "--confirm", fail=True)
        self.assertEqual(wm.load("custom")["id"], "custom")

    def test_input_validation(self):
        for item in ({"voice": {"path": "../test"}}, {"images": {"path": ".env"}},
                     {"voice": {"path": "C:/user"}}, {"voice": {"status": "verified"}},
                     {"unknown": {}}, {"voice": {"path": "a", "status": "approved"}}):
            with self.assertRaises(ValueError):
                wm.inventory(self.folder, item)
        self.assertEqual(wm.inventory(self.folder, {"voice": {"path": "missing.mp3"}})["voice"], "invalid")
