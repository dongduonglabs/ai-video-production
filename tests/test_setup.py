"""Exercise ZIP preparation without installing tools or touching real projects."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class PrepareTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="Video kit ")
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root / "scripts").mkdir()
        for name in ("setup.sh", "setup.ps1", "scripts/new_project.sh"):
            shutil.copyfile(ROOT / name, self.root / name)
        self.skills = list((ROOT / ".claude/skills").glob("*/SKILL.md"))
        for skill in self.skills:
            dest = self.root / skill.relative_to(ROOT)
            dest.parent.mkdir(parents=True)
            shutil.copyfile(skill, dest)
        self.skills = [skill for skill in self.skills if skill.parent.name != "setup"]
        self.entry = self.root / ".agents/skills/setup/SKILL.md"
        self.entry.parent.mkdir(parents=True)
        shutil.copyfile(ROOT / ".agents/skills/setup/SKILL.md", self.entry)

    def prepare(self, *args):
        if os.name == "nt":
            command = ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass",
                       "-File", str(self.root / "setup.ps1"), "-Prepare"]
        else:
            command = ["bash", str(self.root / "setup.sh"), "--prepare"]
        return subprocess.run([*command, *args], capture_output=True, text=True)

    def test_repeat_preserves_episode_and_links(self):
        for _ in range(2):
            result = self.prepare()
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            for skill in self.skills:
                link = self.root / ".agents/skills" / skill.parent.name
                self.assertTrue((link / "SKILL.md").samefile(self.root / skill.relative_to(ROOT)))
            episode = self.root / "06_Projects/my-test"
            if not episode.exists():
                episode.write_text("keep")
            self.assertEqual(episode.read_text(), "keep")
            self.assertFalse((self.root / ".env").exists())

    def test_conflicting_file_is_preserved(self):
        link = self.root / ".agents/skills/video-plan"
        link.parent.mkdir(parents=True, exist_ok=True)
        link.write_text("keep")
        self.assertNotEqual(self.prepare().returncode, 0)
        self.assertEqual(link.read_text(), "keep")

    def test_check_cannot_be_combined_with_prepare(self):
        if os.name == "nt":
            self.assertNotEqual(self.prepare("-Check").returncode, 0)
        else:
            self.assertEqual(self.prepare("--check").returncode, 2)
        self.assertFalse((self.root / "06_Projects").exists())

    def test_missing_setup_entry_is_reported(self):
        self.entry.unlink()
        result = self.prepare()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(".agents/skills/setup/SKILL.md", result.stdout)

    @unittest.skipIf(os.name == "nt", "setup.sh dành cho macOS và Linux")
    def test_ffmpeg_without_subtitles_points_to_the_full_one(self):
        def fake(folder, filters):
            folder.mkdir(parents=True)
            for name in ("ffmpeg", "ffprobe"):
                (folder / name).write_text(f'#!/bin/sh\ncase "$*" in *filters*) echo "{filters}";; *) echo "ffmpeg version 9.1";; esac\n')
                (folder / name).chmod(0o755)

        def check():
            env = {**os.environ, "HOMEBREW_PREFIX": str(self.root / "brew"), "PATH": f"{self.root / 'bin'}:{os.environ['PATH']}"}
            return subprocess.run(["bash", str(self.root / "setup.sh"), "--check"], capture_output=True, encoding="utf-8", env=env).stdout

        self.prepare()
        fake(self.root / "bin", " loudnorm x zoompan x lut3d x ")
        self.assertRegex(check(), "❌ ffmpeg thiếu filter 'ass'")
        fake(self.root / "brew/opt/ffmpeg-full/bin", " ass x drawtext x loudnorm x zoompan x lut3d x ")
        self.assertIn(f'❌ ffmpeg đủ bộ lọc đã cài nhưng chưa được dùng. Thêm vào ~/.zshrc rồi mở lại ứng dụng:  export PATH="{self.root}/brew/opt/ffmpeg-full/bin:$PATH"', check())
        (self.root / "bin/ffmpeg").unlink()
        os.symlink(self.root / "brew/opt/ffmpeg-full/bin/ffmpeg", self.root / "bin/ffmpeg")
        self.assertIn("✅ ffmpeg 9.1", check())

    @unittest.skipIf(os.name == "nt", "setup.sh dành cho macOS và Linux")
    def test_extras_are_optional_and_wait_for_a_yes(self):
        code = (ROOT / "setup.sh").read_text(encoding="utf-8")
        body = code[code.index("\nextra() {"):code.index("\n}\n", code.index("\nextra() {")) + 3]
        (self.root / "scripts/fake.py").write_text(
            "import pathlib, sys\nready = pathlib.Path('ready')\n"
            "if sys.argv[1] == 'status': sys.exit(not ready.exists())\n"
            "pathlib.Path('asked').write_text(' '.join(sys.argv[1:]))\nif 'fail' in sys.argv: sys.exit(1)\nready.touch()\n")

        def run(answer, *call):
            script = ('MISSING=0; say_ok() { echo "OK $1"; }; say_warn() { echo "WARN $1"; }; say_no() { MISSING=1; }\n'
                      f'ask() {{ echo "ASK $1"; return {answer}; }}\n{body}\nextra "$@"; echo "missing $MISSING"')
            return subprocess.run(["bash", "-c", script, "setup", *call], cwd=self.root, capture_output=True, encoding="utf-8").stdout

        said = run(1, "fake.py", "Giọng", "Tải 650 MB?", "setup", "--model", "turbo")
        self.assertIn("ASK    Tải 650 MB?", said)
        self.assertIn("python3 scripts/fake.py setup --model turbo --yes", said)
        self.assertIn("missing 0", said)
        self.assertFalse((self.root / "asked").exists())
        self.assertIn("missing 0", run(0, "fake.py", "Giọng", "Tải?", "fail"))
        self.assertIn("OK Giọng", run(0, "fake.py", "Giọng", "Tải?", "setup", "--model", "turbo"))
        self.assertEqual((self.root / "asked").read_text(), "setup --model turbo --yes")
        self.assertNotIn("ASK", run(0, "fake.py", "Giọng", "Tải?", "setup"))
        self.assertEqual(run(0, "khong-co.py", "Giọng", "Tải?", "setup"), "missing 0\n")
        for part in ("three.js? Khoảng 0,7 MB, giấy phép MIT", "Khoảng 650 MB, giấy phép Apache 2.0"):
            self.assertIn(part, code)

    def test_setup_available_before_links(self):
        self.assertFalse(self.entry.is_symlink())
        self.assertIn(".claude/skills/setup/SKILL.md", self.entry.read_text())
        self.assertTrue((self.root / ".claude/skills/setup/SKILL.md").is_file())
        self.assertFalse((self.root / ".agents/skills/video-plan").exists())
        before = self.entry.read_bytes()
        self.assertEqual(self.prepare().returncode, 0)
        self.assertEqual(self.entry.read_bytes(), before)
