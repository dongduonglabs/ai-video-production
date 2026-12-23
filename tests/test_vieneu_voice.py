"""Local VieNeu voices: word times, clear stops, and the same episode files as Edge voices."""
import array
import contextlib
import io
import json
import math
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import wave

from test_production_safety import scene
from test_project_state import ROOT  # noqa: F401  (adds scripts/ to the path)
import make_vo
import production_fingerprints as fp
import profile_manager
import vieneu_voice as vn
import word_times


def spoken(path, text, pause=.3, beat=.2):
    """A tone per word with a short dip between words and a real pause after punctuation."""
    pcm, starts, at = array.array("h"), [], .1
    pcm.extend([0] * int(16000 * at))
    for word in text.split():
        starts.append(at)
        length = beat * word_times.syllables(word)
        n = int(16000 * length)
        pcm.extend(int(9000 * math.sin(math.pi * i / n) ** .5 * math.sin(i * .09)) for i in range(n))
        gap = pause if word_times.pauses_after(word) else 0
        pcm.extend([0] * int(16000 * gap))
        at += length + gap
    with wave.open(str(path), "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(16000)
        out.writeframes(pcm.tobytes())
    return starts


class Fake:
    """Stands in for the model process."""
    slips, spoke, closed = 0, [], 0

    def __init__(self, model):
        type(self).model = model

    def say(self, text, name, path):
        type(self).spoke.append((name, text))
        if type(self).slips:
            type(self).slips -= 1
            text = "Lỡ lời."
        spoken(path, text)

    def stopped(self):
        return False

    def close(self):
        type(self).closed += 1


@unittest.skipUnless(shutil.which("ffprobe") and shutil.which("ffmpeg"), "Cần FFmpeg")
class WordTimes(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="Giọng thử ")
        self.addCleanup(temp.cleanup)
        self.d = Path(temp.name).resolve()

    def test_times_follow_the_sound(self):
        text = "Giữa sông không có trụ nào. Bỏ chiếc lá đi, cây cầu này còn đứng nổi không?"
        starts = spoken(self.d / "a.wav", text)
        found = word_times.times(self.d / "a.wav", text)
        self.assertEqual([w for *_, w in found], text.split())
        for (start, length, word), real in zip(found, starts):
            self.assertLess(abs(start + word_times.LEAD - real), .08, word)
            self.assertGreater(length, 0)
        self.assertTrue(fp.timing(found, 6, len(text.split())))

    def test_a_different_text_is_refused(self):
        spoken(self.d / "a.wav", "Lỡ lời.")
        with self.assertRaisesRegex(ValueError, "không khớp"):
            word_times.times(self.d / "a.wav", "Một câu dài hơn hẳn so với tiếng nói trong tệp")

    def test_silence_and_broken_files_are_refused(self):
        with wave.open(str(self.d / "a.wav"), "wb") as out:
            out.setparams((1, 2, 16000, 0, "NONE", ""))
            out.writeframes(bytes(32000))
        with self.assertRaisesRegex(ValueError, "không có tiếng"):
            word_times.times(self.d / "a.wav", "Một câu")
        (self.d / "b.wav").write_bytes(b"x")
        with self.assertRaisesRegex(ValueError, "không đọc được"):
            word_times.times(self.d / "b.wav", "Một câu")

    def test_names_and_numbers_count_more_than_one_syllable(self):
        self.assertEqual([word_times.syllables(w) for w in ("nguyên", "Takashi", "1.400", "—")], [1, 3, 4, 1])


class Settings(unittest.TestCase):
    def test_only_vieneu_voices_are_local(self):
        self.assertEqual(vn.parse("vieneu:Mai Anh"), ("turbo", "Mai Anh"))
        self.assertEqual(vn.parse("vieneu-nano:Trúc Ly"), ("nano", "Trúc Ly"))
        for other in ("vi-VN-HoaiMyNeural", "Linh", "vieneu:", "", None):
            self.assertIsNone(vn.parse(other))

    def test_rate(self):
        self.assertEqual([vn.factor(r) for r in ("+0%", "+20%", "-10%")], [1, 1.2, .9])
        for wrong in ("nhanh", "+300%", "-80%"):
            with self.assertRaises(ValueError):
                vn.factor(wrong)

    def test_profiles_accept_vieneu_and_refuse_unknown_voices(self):
        for voice in ("vieneu:Mai Anh", "vieneu-nano:Trúc Ly", "vi-VN-NamMinhNeural", "Linh"):
            profile_manager.validate({"version": 1, "voice": voice})
        profile_manager.validate({"version": 1, "voice": "vieneu:Mai Anh", "method": "C"})
        for voice in ("vieneu:", "alloy", "vieneu:a|b"):
            with self.assertRaises(ValueError):
                profile_manager.validate({"version": 1, "voice": voice})

    def test_setup_downloads_nothing_without_consent(self):
        with tempfile.TemporaryDirectory() as temp, patch.object(vn, "HOME", Path(temp) / "vieneu"), \
                patch.object(vn.subprocess, "run") as run, contextlib.redirect_stdout(io.StringIO()) as said:
            vn.setup(SimpleNamespace(model="both", yes=False))
            self.assertFalse(run.called)
            self.assertFalse((Path(temp) / "vieneu").exists())
        for part in ("Apache 2.0", "550 MB", "280 MB", "--yes"):
            self.assertIn(part, said.getvalue())

    def test_status_tells_whether_the_suggested_voice_is_ready(self):
        with tempfile.TemporaryDirectory() as temp, patch.object(vn, "HOME", Path(temp)), \
                contextlib.redirect_stdout(io.StringIO()) as said:
            self.assertEqual(vn.status(None), 1)
            vn.interpreter().parent.mkdir(parents=True)
            vn.interpreter().touch()
            (Path(temp) / "nano.ready").touch()
            self.assertEqual(vn.status(None), 1)
            self.assertNotIn("voice_rate", said.getvalue())
            (Path(temp) / "turbo.ready").touch()
            self.assertEqual(vn.status(None), 0)
        self.assertIn("voice: vieneu:Quốc Tuấn, voice_rate: +10%", said.getvalue())

    def test_the_model_runs_offline_and_without_a_token(self):
        with patch.dict(vn.os.environ, HF_TOKEN="x"):
            env = vn.environment()
        self.assertEqual((env["HF_HUB_OFFLINE"], env["HF_HUB_DISABLE_TELEMETRY"]), ("1", "1"))
        self.assertNotIn("HF_TOKEN", env)
        self.assertTrue(env["HF_HOME"].startswith(str(vn.HOME)))


@unittest.skipUnless(shutil.which("ffprobe") and shutil.which("ffmpeg"), "Cần FFmpeg")
class Episode(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="Tập thử ")
        self.addCleanup(temp.cleanup)
        self.p = Path(temp.name).resolve() / "demo"
        self.p.mkdir()
        Fake.slips, Fake.spoke, Fake.closed = 0, [], 0

    def speak(self, voice="vieneu:Mai Anh", rate="+0%", fake=Fake, checked=True):
        text = "".join(scene(n, f"Đây là câu số {n}, | đọc trên máy.", "") for n in (1, 2))
        (self.p / "storyboard.md").write_text(
            f"---\nstatus: approved\nmethod: C\nvoice: {voice}\nvoice_rate: {rate}\n---\n{text}", encoding="utf-8")
        args = SimpleNamespace(project=str(self.p), only=None, force=False, voice=None, rate=None)
        with patch.object(vn, "Speaker", fake), patch.object(vn, "check", vn.check if not checked else lambda v: None), \
                contextlib.redirect_stdout(io.StringIO()), fp.workspace(self.p) as staging:
            make_vo.produce(args, self.p, staging)

    def test_files_match_an_edge_episode(self):
        self.speak()
        wb = self.p / "tmp/vo/wb"
        self.assertEqual(sorted(f.name for f in wb.iterdir()),
                         sorted(f"s{n:02}{e}" for n in (1, 2) for e in (".mp3", ".json", ".txt", ".sha256")))
        self.assertTrue(fp.voice_ok(wb / "s01", "vieneu:Mai Anh|+0%|Đây là câu số 1, đọc trên máy."))
        self.assertEqual([w for *_, w in json.loads((wb / "s01.json").read_text(encoding="utf-8"))],
                         "Đây là câu số 1, đọc trên máy.".split())
        self.assertEqual((Fake.model, Fake.closed), ("turbo", 1))
        self.speak()
        self.assertEqual(len(Fake.spoke), 2, "finished scenes are not read again")

    def test_a_slip_is_read_again(self):
        Fake.slips = 1
        self.speak()
        self.assertEqual(len(Fake.spoke), 3)

    def test_repeated_slips_stop_and_close_the_model(self):
        Fake.slips = 9
        with self.assertRaisesRegex(SystemExit, "Không tạo được giọng s01"):
            self.speak()
        self.assertEqual((len(Fake.spoke), Fake.closed), (4, 1))
        self.assertFalse((self.p / "tmp/vo/lines.txt").exists())

    def test_a_new_pace_keeps_the_reading_and_the_pauses(self):
        def sound():
            audio = self.p / "tmp/vo/wb/s01.mp3"
            level = word_times.levels(audio)
            loud = [i for i, x in enumerate(level) if x > .12]
            gaps = word_times.silences(level, loud[0], loud[-1] + 1)
            words = json.loads((self.p / "tmp/vo/wb/s01.json").read_text(encoding="utf-8"))
            return audio.read_bytes(), len(loud) / 100, [(b - a) / 100 for a, b in gaps.items()], words, audio
        self.speak()
        first, speech, pauses, *_ = sound()
        self.speak(rate="+50%")
        _, faster, kept, words, audio = sound()
        self.assertAlmostEqual(faster, speech / 1.5, delta=.08)
        self.assertEqual(len(kept), 1)
        self.assertAlmostEqual(kept[0], pauses[0], delta=.03)
        for told, heard in zip(words, word_times.times(audio, " ".join(w for *_, w in words))):
            self.assertAlmostEqual(told[0], heard[0], delta=.12)
        self.speak(rate="-20%")
        self.assertAlmostEqual(sound()[1], speech / .8, delta=.08)
        self.speak()
        self.assertEqual(sound()[0], first, "the natural reading comes back unchanged")
        self.assertEqual(len(Fake.spoke), 2, "a new pace never reads again")

    def test_missing_install_and_bad_rate_stop_before_any_work(self):
        with patch.object(vn, "HOME", self.p / "none"), self.assertRaisesRegex(ValueError, "chưa cài"):
            self.speak(checked=False)
        with self.assertRaisesRegex(ValueError, r"\+20%"):
            self.speak(rate="nhanh")
        self.assertEqual(Fake.spoke, [])

    def test_model_process_answers_and_reports_errors(self):
        """The real worker loop with a stand-in library that prints notices of its own."""
        library = self.p / "lib"
        library.mkdir()
        (library / "vieneu.py").write_text(
            "import wave\nprint('thông báo của thư viện')\n"
            "class Vieneu:\n    sample_rate = 100\n    def __init__(self, mode): self.mode = mode\n"
            "    def infer(self, text, voice):\n        print('đang đọc')\n"
            "        if voice == 'Lỗi': raise RuntimeError('hỏng')\n        return [0] * 250\n"
            "    def save(self, audio, path): open(path, 'w', encoding='utf-8').write(self.mode)\n", encoding="utf-8")
        with patch.object(vn, "interpreter", lambda: Path(sys.executable)), \
                patch.object(vn, "environment", lambda: {**vn.os.environ, "PYTHONPATH": str(library), "PYTHONUTF8": "1"}):
            with vn.Speaker("nano") as speaker:
                self.assertEqual(speaker.say("Chào bạn", "Trúc Ly", self.p / "a.wav"), 2.5)
                self.assertEqual((self.p / "a.wav").read_text(encoding="utf-8"), "v3nano")
                with self.assertRaisesRegex(ValueError, "hỏng"):
                    speaker.say("Chào bạn", "Lỗi", self.p / "b.wav")
                self.assertFalse(speaker.stopped())
            self.assertTrue(speaker.stopped())
            (library / "vieneu.py").write_text("raise ImportError('thiếu thư viện')", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "thiếu thư viện"):
                vn.Speaker("turbo")


if __name__ == "__main__":
    unittest.main()
