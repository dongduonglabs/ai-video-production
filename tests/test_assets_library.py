"""The published library entries, the real command line and the privacy boundary."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import asset_manager as am


class PublicLibrary(unittest.TestCase):
    def test_entries_match_the_files(self):
        for path, meta in am.library(am.PUBLIC).items():
            with self.subTest(path=path):
                self.assertTrue((ROOT / path).is_file())
                self.assertTrue(meta["builtin"] and meta["name"] and meta["description"])
                if "sha256" in meta:
                    self.assertEqual(am.sha(ROOT / path), meta["sha256"])

    def test_characters_are_complete(self):
        found = am.character_problems()
        self.assertEqual(found, {})

    def test_personal_files_stay_out(self):
        self.assertIn("0[1-5]_*/**/_personal/", (ROOT / ".gitignore").read_text(encoding="utf-8"))

    @unittest.skipUnless(shutil.which("git") and (ROOT / ".git").exists(), "Cần bản Git")
    def test_git_ignores_personal_files(self):
        for path in ("02_Assets/Props/_personal/a.png", "02_Assets/Characters/dog/_personal/b.png", ".local/assets/library.json"):
            self.assertEqual(subprocess.run(["git", "check-ignore", "-q", path], cwd=ROOT).returncode, 0, path)

    def test_command_line(self):
        def run(*args):
            return subprocess.run([sys.executable, "-B", str(ROOT / "scripts/asset_manager.py"), *args],
                                  capture_output=True, text=True, encoding="utf-8")
        palette = "01_Brand/ColorPalette/palette-vibrant.png"
        found = json.loads(run("search", "palette", "vibrant").stdout)
        self.assertIn(palette, [a["path"] for a in found["assets"]])
        plan = json.loads(run("remove", palette).stdout)
        self.assertIn("Đang được dùng", plan["blocked"])
        failed = run("remove", palette, "--apply", "--token", plan["token"], "--accept-possible")
        self.assertEqual(failed.returncode, 1)
        self.assertIn("Lỗi tài nguyên", failed.stderr)
        self.assertTrue((ROOT / palette).is_file())
        self.assertNotEqual(run("add", "x.png", "--apply").returncode, 0)


if __name__ == "__main__":
    unittest.main()
