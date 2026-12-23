"""Exercise the production FFmpeg filters with local media and tricky filenames."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "FFmpeg is needed")
class MediaPathsTest(unittest.TestCase):
    def test_subtitles_and_contact_sheet(self):
        with tempfile.TemporaryDirectory(prefix="Góc nhìn, [thử] '1' ") as folder:
            episode = Path(folder)
            tmp = episode / "tmp"
            words = tmp / "vo/wb"
            words.mkdir(parents=True)
            (episode / "storyboard.md").write_text("---\nbgm: none\n---\n", encoding="utf-8")
            (tmp / "scenes.json").write_text(
                json.dumps([{"text": "Xin chào", "vo_dur": 1, "dur": 2}]), encoding="utf-8"
            )
            (words / "s01.json").write_text(
                json.dumps([[0, 0.4, "Xin"], [0.4, 0.5, "chào"]]), encoding="utf-8"
            )
            clip = tmp / "joined-9x16.mp4"
            subprocess.run([
                "ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=c=blue:s=108x192:r=30",
                "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=48000",
                "-t", "2", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", str(clip),
            ], check=True)
            subprocess.run([
                sys.executable, "-X", "utf8", str(ROOT / "scripts/hf_post.py"),
                str(episode), "--only", "9x16",
            ], check=True)
            output = episode / "output"
            self.assertIn("Xin chào", (output / "subtitles.srt").read_text(encoding="utf-8"))
            final = output / "final-9x16.mp4"
            self.assertGreater(final.stat().st_size, 0)
            shutil.copyfile(final, tmp / "s01.mp4")
            sheet = output / "bảng duyệt.jpg"
            subprocess.run([
                sys.executable, "-X", "utf8", str(ROOT / "scripts/layout_qa.py"),
                "sheet", str(tmp), "-o", str(sheet),
            ], check=True)
            self.assertGreater(sheet.stat().st_size, 0)
