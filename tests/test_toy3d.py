"""Mẫu 3D khối đồ chơi: cài three.js, tạo tệp khởi đầu, dựng ví dụ đi kèm."""
import contextlib
import hashlib
import io
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import profile_manager
import toy3d

FAKE = {"build/three.module.min.js": b"export const REVISION = '170';\n", "LICENSE": b"MIT\n"}
FILES = {name: (path, hashlib.sha256(FAKE[path]).hexdigest()) for name, (path, _) in toy3d.FILES.items()}


class Toy(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="Bộ thử ")
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.asked = []
        for name, value in dict(ROOT=self.root, HOME=self.root / ".local/three/0", FILES=FILES).items():
            change = patch.object(toy3d, name, value)
            change.start()
            self.addCleanup(change.stop)

    def run_tool(self, call, *, damage=b"", **args):
        def fetch(url, timeout):
            self.asked.append(url)
            return io.BytesIO(FAKE[url[len(toy3d.SOURCE):]] + damage)
        with patch.object(toy3d.urllib.request, "urlopen", fetch), contextlib.redirect_stdout(io.StringIO()) as said:
            code = call(SimpleNamespace(**args))
        return code, said.getvalue()

    def episode(self):
        folder = self.root / "06_Projects/tau-sat"
        folder.mkdir(parents=True)
        return folder

    def test_nothing_is_downloaded_without_consent(self):
        self.assertEqual(self.run_tool(toy3d.status)[0], 1)
        code, said = self.run_tool(toy3d.install, yes=False)
        self.assertEqual((code, self.asked, (self.root / ".local").exists()), (0, [], False))
        for part in ("MIT", "0,7 MB", "jsdelivr", "--yes"):
            self.assertIn(part, said)

    def test_install_checks_every_file_and_runs_once(self):
        self.assertEqual(self.run_tool(toy3d.install, yes=True)[0], 0)
        self.assertEqual((toy3d.HOME / "three.module.min.js").read_bytes(), FAKE["build/three.module.min.js"])
        self.assertTrue(all(url.startswith("https://") for url in self.asked))
        self.assertEqual((len(self.asked), self.run_tool(toy3d.install, yes=True)[0], len(self.asked)), (2, 0, 2))
        self.assertEqual(self.run_tool(toy3d.status)[0], 0)

    def test_a_changed_download_is_refused(self):
        with self.assertRaisesRegex(ValueError, "mã kiểm tra"):
            self.run_tool(toy3d.install, yes=True, damage=b"x")
        self.assertEqual([p for p in toy3d.HOME.parent.rglob("*")], [])
        self.assertEqual(self.run_tool(toy3d.status)[0], 1)

    def test_a_damaged_copy_is_not_ready_and_is_repaired(self):
        self.run_tool(toy3d.install, yes=True)
        (toy3d.HOME / "three.module.min.js").write_bytes(b"hong")
        self.assertEqual(self.run_tool(toy3d.status)[0], 1)
        self.assertEqual(self.run_tool(toy3d.install, yes=True)[0], 0)

    def test_start_needs_three_and_an_episode(self):
        with self.assertRaisesRegex(ValueError, "Chưa có tập"):
            self.run_tool(toy3d.start, slug="tau-sat")
        self.episode()
        with self.assertRaisesRegex(ValueError, "toy3d.py install"):
            self.run_tool(toy3d.start, slug="tau-sat")
        with self.assertRaises(ValueError):
            self.run_tool(toy3d.start, slug="../ngoai")

    def test_start_keeps_the_work_already_there(self):
        folder = self.episode()
        self.run_tool(toy3d.install, yes=True)
        self.run_tool(toy3d.start, slug="tau-sat")
        made = {p.relative_to(folder).as_posix() for p in folder.rglob("*") if p.is_file()}
        self.assertEqual(made, {"assets/3d/three.module.min.js", "assets/3d/LICENSE-three.txt", "assets/3d/toy-stage.js",
                                "assets/3d/canh.js", "hf/build_hf.py", "assets/CREDITS.md"})
        (folder / "assets/3d/canh.js").write_text("// của tôi", encoding="utf-8")
        credits = (folder / "assets/CREDITS.md").read_bytes()
        self.assertIn("MIT".encode(), credits)
        said = self.run_tool(toy3d.start, slug="tau-sat")[1]
        self.assertEqual((said.count("Giữ nguyên"), (folder / "assets/3d/canh.js").read_text(encoding="utf-8")), (5, "// của tôi"))
        self.assertEqual((folder / "assets/CREDITS.md").read_bytes(), credits)

    def test_credits_already_written_by_the_creator_stay(self):
        folder = self.episode()
        (folder / "assets").mkdir()
        head = "# Nguồn\n\n| File | Dùng ở cảnh | Nguồn | Tác giả | Giấy phép | Cần ghi công? |\n|---|---|---|---|---|---|\n| `a.mp3` | 1 | x | y | z | Có |\n"
        (folder / "assets/CREDITS.md").write_text(head, encoding="utf-8")
        self.run_tool(toy3d.install, yes=True)
        self.run_tool(toy3d.start, slug="tau-sat")
        text = (folder / "assets/CREDITS.md").read_text(encoding="utf-8")
        self.assertTrue(text.startswith(head + "| `assets/3d/three.module.min.js`"), text)
        self.assertEqual(text.count("\n|---"), 1)


class Template(unittest.TestCase):
    def test_the_template_brings_its_format_and_method(self):
        chosen = profile_manager.merged({"version": 1, "voice": "vieneu:Quốc Tuấn"}, {"template": "toy-3d"})
        self.assertEqual((chosen["format"], chosen["method"]), ("explainer", "C"))
        for wrong in ({"format": "place"}, {"method": "A"}, {"voice": "Linh"}):
            with self.subTest(wrong=wrong), self.assertRaises(ValueError):
                profile_manager.validate({"version": 1, "template": "toy-3d", **wrong})

    def test_switching_away_drops_only_what_the_template_brought(self):
        toy = {"version": 1, "template": "toy-3d", "character": "cat"}
        story = profile_manager.merged(toy, {"format": "story"})
        self.assertEqual((story.get("template"), story.get("method"), story["character"]), (None, None, "cat"))
        plain = profile_manager.merged(toy, {"template": "none", "format": "place"})
        self.assertEqual((plain["template"], plain["format"], plain.get("method")), ("none", "place", None))
        back = profile_manager.merged(plain, {"template": "toy-3d"})
        self.assertEqual((back["template"], back["format"], back["method"]), ("toy-3d", "explainer", "C"))

    def test_the_template_is_offered_everywhere(self):
        for path in ("README.md", "docs/user-guide.md"):
            text = (ROOT / path).read_text(encoding="utf-8")
            self.assertRegex(text, r"\*\*\[3D khối đồ chơi\]\(\S*templates/toy-3d\.md\)\*\*")
        self.assertIn("(`template: toy-3d`", (ROOT / "04_Templates/Formats/format-explainer.md").read_text(encoding="utf-8"))
        for path in ("video-brainstorm/templates/brief.md", "video-plan/templates/storyboard.md", "video-review/templates/review.md"):
            self.assertIn("# template: toy-3d", (ROOT / ".claude/skills" / path).read_text(encoding="utf-8"))


class Example(unittest.TestCase):
    """Ví dụ đi kèm phải dựng được bằng đúng bộ dựng hiện tại."""

    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="Ví dụ ")
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        for name in ("scripts", "01_Brand/Fonts"):
            shutil.copytree(ROOT / name, self.root / name, ignore=shutil.ignore_patterns("__pycache__"))
        self.p = self.root / "06_Projects/vi-du"
        (self.p / "assets/3d").mkdir(parents=True)
        (self.p / "hf").mkdir()
        kit = ROOT / "04_Templates/3D"
        for name in ("toy-stage.js", "vi-du/canh.js"):
            shutil.copy(kit / name, self.p / "assets/3d")
        (self.p / "assets/3d/three.module.min.js").write_text("export {};\n")
        shutil.copy(kit / "vi-du/build_hf.py", self.p / "hf")
        shutil.copy(kit / "vi-du/storyboard.md", self.p)
        self.lines = re.findall(r'\*\*Lời đọc:\*\* "(.+)"', (kit / "vi-du/storyboard.md").read_text(encoding="utf-8"))
        voice = self.p / "tmp/vo/wb"
        voice.mkdir(parents=True)
        for k, line in enumerate(self.lines, 1):
            words = line.replace("|", "").split()
            (voice / f"s{k:02d}.json").write_text(json.dumps([[i * .25, .2, w] for i, w in enumerate(words)], ensure_ascii=False), encoding="utf-8")
        (self.p / "tmp/vo/lines.txt").write_text("\n".join(self.lines) + "\n", encoding="utf-8")

    @unittest.skipUnless(shutil.which("ffmpeg"), "Cần FFmpeg")
    def test_the_example_builds_for_both_ratios(self):
        for k in range(len(self.lines)):
            subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "anullsrc=r=48000", "-t", "3",
                            str(self.p / f"tmp/vo/wb/s{k + 1:02d}.mp3")], check=True)
        for ratio in ("16x9", "9x16"):
            (self.p / "hf" / ratio).mkdir()
        result = subprocess.run([sys.executable, "-B", "hf/build_hf.py"], cwd=self.p, capture_output=True, encoding="utf-8")
        self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
        for ratio, title in (("16x9", "SẮT CHÌM, <b>"), ("9x16", "SẮT CHÌM,<br><b>")):
            page = (self.p / "hf" / ratio / "index.html").read_text(encoding="utf-8")
            built = page + "".join(f.read_text(encoding="utf-8") for f in (self.p / "hf" / ratio).glob("compositions/*.html"))
            self.assertIn(title, built)
            self.assertIn('id="s02-n-l"', built)
            for name in ("canh.js", "toy-stage.js", "three.module.min.js"):
                self.assertTrue((self.p / "hf" / ratio / "assets/stage" / name).is_file(), name)

    def test_every_cue_in_the_example_is_spoken(self):
        code = (ROOT / "04_Templates/3D/vi-du/canh.js").read_text(encoding="utf-8")
        cues = re.findall(r'cue\("(\d\d)", "([^"]+)"', code)
        self.assertTrue(cues)
        for scene, phrase in cues:
            self.assertIn(phrase, self.lines[int(scene) - 1])

    def test_pictures_depend_only_on_time(self):
        for name in ("toy-stage.js", "vi-du/canh.js"):
            code = re.sub(r"//.*", "", (ROOT / "04_Templates/3D" / name).read_text(encoding="utf-8"))
            self.assertNotRegex(code, r"Math\.random|Date\.now|new Date|performance\.now|https?://")

    @unittest.skipUnless(shutil.which("node"), "Cần Node.js")
    def test_scripts_are_valid_modules(self):
        for name in ("toy-stage.js", "vi-du/canh.js"):
            copy = self.root / (Path(name).stem + ".mjs")
            shutil.copy(ROOT / "04_Templates/3D" / name, copy)
            result = subprocess.run(["node", "--check", str(copy)], capture_output=True, encoding="utf-8")
            self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == "__main__":
    unittest.main()
