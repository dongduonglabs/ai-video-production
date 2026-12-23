"""Run the profile CLI in an isolated project without network access."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class ProfileTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="Video profiles ")
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.episode = self.root / "06_Projects/demo"
        self.episode.mkdir(parents=True)
        for path in ("config", "04_Templates/Formats"):
            shutil.copytree(ROOT / path, self.root / path)
        for path in ("scripts/profile_manager.py", "scripts/make_vo.py", "01_Brand/brand.md",
                     "01_Brand/Fonts/Montserrat-ExtraBold.ttf"):
            dest = self.root / path
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / path, dest)

    def cli(self, *args, fail=False):
        result = subprocess.run([sys.executable, "-B", "scripts/profile_manager.py", *args],
                                cwd=self.root, capture_output=True, encoding="utf-8")
        self.assertNotIn("Traceback", result.stderr)
        if fail:
            self.assertNotEqual(result.returncode, 0, args)
            return
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def test_examples_and_precedence(self):
        self.assertEqual(self.cli("list"), {"profiles": [], "active": None})
        for name in ("travel", "education", "storytelling"):
            self.cli("import", name, f"config/examples/{name}.json")
            self.cli("resolve", "--name", name)
        self.cli("use", "travel")
        options = self.cli("resolve", "--source", '{"duration_sec":60,"tone":"Vui"}',
                           "--values", '{"duration_sec":45}')["options"]
        self.assertEqual((options["duration_sec"], options["tone"], options["method"],
                          options["fps"]), (45, "Vui", "C", 30))
        story = self.cli("resolve", "--values", '{"format":"story"}')["options"]
        self.assertEqual(story["format"], "story")
        self.assertNotIn("template", story)
        self.assertIsNone(self.cli("resolve", "--no-profile")["profile"])
        self.assertEqual(self.cli("show")["settings"]["duration_sec"], 75)

    def test_lifecycle(self):
        self.cli("create", "demo")
        self.cli("create", "demo", fail=True)
        self.cli("edit", "demo", "--values", '{"tone":"Vui"}')
        self.cli("duplicate", "demo", "copy")
        self.cli("use", "copy")
        for action in ("reset", "delete"):
            self.cli(action, "copy", fail=True)
        self.assertEqual(self.cli("show")["settings"]["tone"], "Vui")
        self.cli("reset", "copy", "--confirm")
        self.assertEqual(self.cli("show")["settings"], {"version": 1})
        self.cli("delete", "copy", "--confirm")
        self.assertEqual(self.cli("list"), {"profiles": ["demo"], "active": None})
        self.assertTrue(list((self.root / ".local/trash").glob("copy-*/profile.json")))

    def test_invalid_input(self):
        self.cli("create", "../outside", fail=True)
        for field in ({"unknown": True}, {"tone": "password=example"}, {"duration_sec": True},
                      {"formats": ["9x16", "9x16"]}, {"music": "file"}, {"logo": "assets/../x.png"},
                      {"template": "toy-3d", "method": "A"}, {"template": "chua-co"}, {"version": 2}):
            self.cli("create", "bad", "--values", json.dumps(field), fail=True)
        for field in ({"logo": "assets/a.png"}, {"token": "example"}):
            (self.root / "bad.json").write_text(json.dumps({"version": 1, **field}))
            self.cli("import", "bad", "bad.json", fail=True)
        (self.root / ".local/settings.json").write_text('{"active":"../escape"}')
        self.cli("show", fail=True)

    def test_snapshot_and_portable_export(self):
        self.assertEqual(self.cli("episode", "demo"), {"snapshot": None, "storyboard": {}})
        self.cli("create", "one", "--values", json.dumps({
            "creator": "Personal", "logo": "assets/logo.png", "music": "file",
            "track": "audio/theme.mp3", "voice_rate": "-5%"}))
        self.cli("resolve", "--name", "one", fail=True)
        folder = self.root / ".local/profiles/one"
        for path in ("assets/logo.png", "audio/theme.mp3"):
            (folder / path).write_bytes(b"sample")
        self.cli("duplicate", "one", "two")
        self.cli("export", "two", "portable.json")
        self.cli("export", "two", "portable.json", fail=True)
        portable = self.cli("import", "three", "portable.json")["settings"]
        self.assertEqual(portable, {"version": 1, "voice_rate": "-5%", "music": "ask"})
        self.cli("use", "two")
        draft = self.cli("prepare", "demo")
        brief = self.episode / "brief.md"
        brief.write_text("---\nstatus: draft\n---\n")
        self.cli("snapshot", "demo", fail=True)
        self.cli("episode", "demo", fail=True)
        self.cli("delete", "two", "--confirm")
        self.cli("use", "three")
        brief.write_text("---\nstatus: approved\n---\n")
        self.assertEqual(self.cli("snapshot", "demo"), draft)
        self.cli("prepare", "demo", fail=True)
        fields = self.cli("episode", "demo")["storyboard"]
        self.assertEqual(fields["bgm"], draft["assets"]["track"])
        self.assertEqual(fields["voice_rate"], "-5%")
        (self.episode / fields["bgm"]).write_bytes(b"changed")
        self.cli("episode", "demo", fail=True)
