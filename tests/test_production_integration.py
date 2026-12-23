"""Local six-scene fixture, no external TTS or renderer."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from test_project_state import ROOT
from test_production_dependencies import board
import make_vo
import production_reuse as reuse
from production_fingerprints import sha, voice_ok


@unittest.skipUnless(shutil.which("ffprobe") and shutil.which("ffmpeg"), "Cần FFmpeg")
class MediaReuse(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="Tái sử dụng 4 ")
        self.addCleanup(temp.cleanup)
        self.p = Path(temp.name).resolve() / "demo"
        for folder in ("tmp/vo/wb", "tmp/c16", "tmp/c916", "tmp/segments",
                       "assets/audio", "assets/images", "output"):
            (self.p / folder).mkdir(parents=True)

    def ff(self, *args):
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", *args], cwd=self.p, check=True)

    def post(self, *args, fail=False):
        start = time.monotonic()
        result = subprocess.run([sys.executable, "-B", str(ROOT / "scripts/hf_post.py"),
                                 str(self.p), *args], capture_output=True, encoding="utf-8")
        self.assertEqual(bool(result.returncode), fail, result.stderr)
        print("Hậu kỳ", round(time.monotonic() - start, 2), result.stdout.strip().replace("\n", ", "))
        return result.stdout

    def test_audio_validation(self):
        base = self.p / "tmp/vo/wb/s01"
        label = "voice|-5%|Xin chào"
        base.with_suffix(".txt").write_text(label, encoding="utf-8")
        times = base.with_suffix(".json")
        times.write_text('[[0,0.2,"Xin"],[0.2,0.3,"chao"]]')
        self.assertFalse(voice_ok(base, label))
        self.ff("-f", "lavfi", "-i", "sine=d=1", str(base.with_suffix(".mp3")))
        self.assertTrue(voice_ok(base, label))
        self.assertFalse(voice_ok(base, label + "!"))
        times.write_text("[]")
        self.assertFalse(voice_ok(base, label))

    def test_only_changed_narration_is_regenerated(self):
        self.ff("-f", "lavfi", "-i", "sine=d=1", "sample.mp3")
        calls = []

        async def fake(text, voice, rate, path):
            calls.append(text)
            shutil.copyfile(self.p / "sample.mp3", path)
            return [[i * .2, .2, word] for i, word in enumerate(text.split())]

        args = SimpleNamespace(project=str(self.p), only=None, force=False, voice=None, rate=None)
        sb = self.p / "storyboard.md"
        sb.write_text(board(), encoding="utf-8")
        with patch.dict(sys.modules, {"edge_tts": SimpleNamespace()}), patch.object(make_vo, "speak", fake):
            def run():
                calls.clear()
                with tempfile.TemporaryDirectory(dir=self.p) as temp:
                    make_vo.produce(args, self.p, Path(temp))
                return list(calls)

            self.assertEqual(len(run()), 3)
            self.assertEqual(run(), [])
            sb.write_text(board().replace("Xin chào 2", "Lời mới"), encoding="utf-8")
            self.assertEqual(run(), ["Lời mới"])
            (self.p / "tmp/vo/wb/s03.mp3").unlink()
            self.assertEqual(run(), ["Xin chào 3"])
            (self.p / "tmp/vo/wb/s02.json").write_text("[]")
            self.assertEqual(run(), ["Lời mới"])

    def test_six_scenes(self):
        text = board(range(1, 7)).replace("method: A", "method: C")
        text = text.replace("## Thumbnail", "## Duyệt phân đoạn\n| Phần | Cảnh |\n"
                            + "".join(f"| {k:02} | {2*k-1:02}–{2*k:02} |\n" for k in range(1, 4))
                            + "\n## Thumbnail")
        sb = self.p / "storyboard.md"
        sb.write_text(text, encoding="utf-8")
        self.ff("-f", "lavfi", "-i", "sine=d=6:f=150", "assets/audio/bgm.wav")
        scenes = []
        for n in range(1, 7):
            base = self.p / f"tmp/vo/wb/s{n:02}"
            self.ff("-f", "lavfi", "-i", f"sine=d=1:f={200+n*50}", str(base.with_suffix(".mp3")))
            base.with_suffix(".txt").write_text(f"Linh|+0%|Xin chào {n}", encoding="utf-8")
            base.with_suffix(".json").write_text(json.dumps([[0, .2, "Xin"], [.2, .2, "chào"], [.4, .3, str(n)]]))
            scenes.append(dict(text=f"Xin chào {n}", dur=1, vo_dur=.7))
            img = f"assets/images/item{n}.png"
            self.ff("-f", "lavfi", "-i", f"color=c=0x{n*300000:06x}:s=160x90", "-frames:v", "1", img)
            for sub, size in (("c16", "160:90"), ("c916", "90:160")):
                self.ff("-loop", "1", "-i", img, "-i", str(base.with_suffix(".mp3")),
                        "-vf", "scale=" + size, "-t", "1", "-r", "30", "-pix_fmt", "yuv420p",
                        "-c:v", "libx264", "-c:a", "aac", f"tmp/{sub}/s{n:02}.mp4")
        (self.p / "tmp/scenes.json").write_text(json.dumps(scenes))
        for sub, ratio, label in (("c16", "16x9", "thumbnail"), ("c916", "9x16", "cover")):
            lines = [f"file '{sub}/s{i:02}.mp4'\n" for i in range(1, 7)]
            def join(rows, target):
                (self.p / "tmp/list.txt").write_text("".join(rows))
                self.ff("-f", "concat", "-i", "tmp/list.txt", "-c", "copy", target)
            join(lines, f"tmp/joined-{ratio}.mp4")
            self.ff("-i", f"tmp/joined-{ratio}.mp4", "-frames:v", "1", f"output/{label}-{ratio}.jpg")
            if sub == "c16":
                for i in range(3):
                    join(lines[i*2:i*2+2], f"tmp/segments/{i+1}.mp4")
        (self.p / "segments.md").write_text("".join(
            f"| {i:02} | x | v1 tmp/segments/{i}.mp4 | 16:9 | x | Chờ duyệt |\n"
            for i in range(1, 4)), encoding="utf-8")
        self.post()
        final = self.p / "output/final-16x9.mp4"
        before = (sha(final), final.stat().st_mtime_ns)
        self.assertEqual(self.post().count("Dùng lại"), 3)
        self.assertEqual(before, (sha(final), final.stat().st_mtime_ns))
        report = reuse.analysis(self.p)
        reuse.record(self.p, report["token"])
        self.assertFalse(reuse.impact(self.p))
        sb.write_text(text.replace("bgm: none", "bgm: assets/audio/bgm.wav"), encoding="utf-8")
        changed = reuse.impact(self.p)
        self.assertIn("final.16x9", changed)
        self.assertNotIn("joined.9x16", changed)
        self.assertIn("Dùng lại phụ đề", self.post())
        self.assertNotEqual(before[0], sha(final))
        sb.write_text(text.replace("dọc 3", "dọc mới"), encoding="utf-8")
        changed = reuse.impact(self.p)
        self.assertIn("scene.03.9x16", changed)
        self.assertNotIn("joined.16x9", changed)
        sb.write_text(text, encoding="utf-8")
        img = self.p / "assets/images/item2.png"
        original = img.read_bytes()
        shutil.copyfile(self.p / "assets/images/item3.png", img)
        changed = reuse.impact(self.p)
        self.assertEqual([k for k in changed if k.startswith("segment.")], ["segment.01"])
        img.write_bytes(original)
        audio = self.p / "tmp/vo/wb/s05.mp3"
        saved = audio.read_bytes()
        shutil.copyfile(self.p / "tmp/vo/wb/s04.mp3", audio)
        changed = reuse.impact(self.p)
        self.assertEqual([k for k in changed if k.startswith("voice.")], ["voice.05"])
        audio.write_bytes(saved)
        joined = self.p / "tmp/joined-9x16.mp4"
        joined.write_bytes(b"truncated")
        stable = sha(final)
        self.post(fail=True)
        self.assertEqual(sha(final), stable)
        self.assertIn("joined.9x16", reuse.impact(self.p))
