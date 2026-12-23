"""Voice, build and post-processing keep finished work and stop on outdated sources."""
import asyncio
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

from test_production_safety import ready, scene
from test_project_state import ROOT
import hf_post
import make_subs
import make_vo
import production_fingerprints as fp
import production_reuse as reuse
import version_manager
import video_qa


@unittest.skipUnless(shutil.which("ffprobe") and shutil.which("ffmpeg"), "Cần FFmpeg")
class Production(unittest.TestCase):
    """make_vo → hf_kit → hf_post with a stand-in voice service and renderer."""

    @classmethod
    def setUpClass(cls):
        cls.samples = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.samples.cleanup)
        cls.voice = Path(cls.samples.name) / "voice.mp3"
        cls.ff("-f", "lavfi", "-i", "sine=d=1", cls.voice)
        for color in ("red", "blue", "green"):
            cls.ff("-f", "lavfi", "-i", f"color={color}:s=32x32", "-frames:v", "1", cls.voice.with_name(color + ".png"))
        for ratio, size in (("16x9", "64x36"), ("9x16", "36x64")):
            cls.ff("-f", "lavfi", "-i", f"color=red:s={size}:d=2:r=30", "-i", cls.voice, "-pix_fmt", "yuv420p",
                   cls.voice.with_name(ratio + ".mp4"))

    @staticmethod
    def ff(*args):
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", *map(str, args)], check=True)

    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="Dựng thử ")
        self.addCleanup(temp.cleanup)
        self.p = Path(temp.name).resolve() / "demo"
        (self.p / "assets/images").mkdir(parents=True)
        self.calls, self.renders, self.fail, self.stuck = [], [], set(), []

    def board(self, *order, lines=None, head=""):
        text = "".join(scene(n, (lines or {}).get(n), f"bg{n}.png") for n in order)
        (self.p / "storyboard.md").write_text(
            f"---\nstatus: approved\nmethod: C\nvoice: A\nbgm: none\n{head}---\n{text}", encoding="utf-8")

    def speak(self, **options):
        async def fake(text, voice, rate, path):
            self.calls.append(text)
            if text in self.fail:
                raise OSError
            if text in self.stuck:
                self.stuck.remove(text)
                await asyncio.sleep(60)
            shutil.copyfile(self.voice, path)
            return [[i * .2, .2, w] for i, w in enumerate(text.split())]

        self.calls.clear()
        args = SimpleNamespace(**{**dict(project=str(self.p), only=None, force=False, voice=None, rate=None), **options})
        with patch.dict(sys.modules, edge_tts=SimpleNamespace()), patch.object(make_vo, "speak", fake), \
                patch.object(make_vo.time, "sleep", lambda s: None), fp.workspace(self.p) as staging:
            make_vo.produce(args, self.p, staging)
        return list(self.calls)

    def build(self, *order, configure="", cues=None, args=()):
        body = "".join(f"def s{n:02}(o, s): return bg(o, 's{n:02}-bg', 'bg{n}'), '', {(cues or {}).get(n, {})!r}\n"
                       for n in order)
        code = (f"import sys\nsys.path.insert(0, {str(ROOT / 'scripts')!r})\nimport hf_kit as kit\nfrom hf_kit import *\n"
                f"kit.configure({configure})\nkit.load_scenes()\n{body}kit.main([{', '.join(f's{n:02}' for n in order)}])\n")
        return subprocess.run([sys.executable, "-B", "-c", code, *args], cwd=self.p, capture_output=True, encoding="utf-8")

    def built(self, *order, **options):
        result = self.build(*order, **options)
        self.assertEqual(result.returncode, 0, result.stderr)

    def post(self, **options):
        real = hf_post.run

        def run(cmd, **kw):
            if cmd[0] != "node":
                return real(cmd, **kw)
            ratio = Path(kw["cwd"]).name
            self.renders.append(ratio)
            self.commands.append(cmd)
            if ratio in self.fail:
                raise SystemExit("render")
            shutil.copyfile(self.voice.with_name(ratio + ".mp4"), cmd[-1])

        self.renders.clear()
        self.commands = []
        args = SimpleNamespace(**{**dict(project=str(self.p), only=None, force=False, render=True), **options})
        with patch.object(hf_post, "run", run), fp.workspace(self.p) as staging:
            (hf_post.preview_segment if options.get("segment") else hf_post.process)(args, self.p, staging)
        return list(self.renders)

    def ready(self):
        for n, color in ((1, "red"), (2, "blue")):
            shutil.copyfile(self.voice.with_name(color + ".png"), self.p / f"assets/images/bg{n}.png")
        self.board(1, 2)
        self.speak()
        self.built(1, 2)

    def record(self, **options):
        report = reuse.analysis(self.p)
        return reuse.record(self.p, report["token"], ready(report), **options)

    def test_finished_voices_survive_a_failure(self):
        self.board(1, 2, 3)
        self.fail.add("Câu số 3")
        with self.assertRaises(SystemExit):
            self.speak()
        self.assertFalse((self.p / "tmp/vo/lines.txt").exists())
        self.fail.clear()
        self.assertEqual(self.speak(), ["Câu số 3"])

    def test_a_silent_connection_is_tried_again(self):
        self.board(1, 2)
        self.stuck = ["Câu số 2"]
        with patch.object(make_vo, "patience", lambda text: .2):
            self.assertEqual(self.speak(), ["Câu số 1", "Câu số 2", "Câu số 2"])
        self.assertTrue((self.p / "tmp/vo/lines.txt").exists())

    def test_one_voice_at_a_time(self):
        self.board(1, 2)
        self.assertEqual(self.speak(only=2), ["Câu số 2"])
        self.assertFalse((self.p / "tmp/vo/lines.txt").exists())
        self.assertEqual(self.speak(only=1), ["Câu số 1"])
        self.assertTrue((self.p / "tmp/vo/lines.txt").exists())
        with self.assertRaises(SystemExit):
            self.speak(only=9)

    def test_scene_ids_survive_delete_and_move(self):
        self.board(1, 2, 3)
        self.speak()
        for order in ((1, 3), (3, 1, 2)):
            self.board(*order)
            self.assertNotEqual(self.build(*order).returncode, 0, "chưa cập nhật thứ tự giọng")
            self.assertEqual(self.speak(), [])
            self.built(*order)
            scenes = json.loads((self.p / "tmp/scenes.json").read_text(encoding="utf-8"))
            self.assertEqual([(s["id"], s["text"]) for s in scenes], [(n, f"Câu số {n}") for n in order])
            events = make_subs.events_by_words(scenes, str(self.p / "tmp/vo/wb"))
            self.assertEqual([text for _, _, text in events], [f"Câu số {n}" for n in order])
        self.assertNotEqual(self.build(1, 2, 3).returncode, 0, "sai thứ tự hàm cảnh")

    def test_legacy_voice_folder(self):
        self.board(1, 2)
        self.speak()
        (self.p / "tmp/vo/order.json").unlink()
        self.built(1, 2)
        (self.p / "tmp/vo/lines.txt").write_text("Câu số 1\nLời khác\n", encoding="utf-8")
        self.assertIn("không khớp", self.build(1, 2).stderr)

    def test_finished_render_survives_a_failure(self):
        self.ready()
        self.fail.add("9x16")
        with self.assertRaises(SystemExit):
            self.post()
        self.assertTrue((self.p / "tmp/joined-16x9.mp4").exists())
        self.assertFalse((self.p / "output/final-16x9.mp4").exists())
        self.fail.clear()
        self.assertEqual(self.post(), ["9x16"])

    def test_previous_film_is_kept_and_restored(self):
        self.ready()
        self.post()
        self.assertFalse((self.p / "versions").exists())
        first = fp.sha(self.p / "output/final-16x9.mp4")
        self.ff("-f", "lavfi", "-i", "sine=d=2:f=200", self.p / "assets/bgm.wav")
        path = self.p / "storyboard.md"
        path.write_text(path.read_text(encoding="utf-8").replace("bgm: none", "bgm: assets/bgm.wav"), encoding="utf-8")
        self.assertEqual(self.post(), [])
        self.assertNotEqual(first, fp.sha(self.p / "output/final-16x9.mp4"))
        self.assertEqual([v["trigger"] for v in version_manager.history(self.p)], ["rerender"])
        self.post()
        self.assertEqual(len(version_manager.history(self.p)), 1)
        plan = version_manager.plan_restore(self.p, 1, "asset", "output/final-16x9.mp4")
        version_manager.restore(self.p, 1, "asset", "output/final-16x9.mp4", plan.token())
        self.assertEqual(first, fp.sha(self.p / "output/final-16x9.mp4"))
        self.assertTrue(fp.valid(self.p / "output/final-16x9.mp4"))

    def test_new_captions_in_a_fork_keep_the_finished_picture(self):
        self.ready()
        self.post()
        finished = self.p
        before = {p: fp.sha(p) for p in finished.rglob("*.mp4")}
        version_manager.create(finished, kind="full")
        version_manager.fork(finished, 1, "demo-2")
        self.p = finished.parent / "demo-2"
        path = self.p / "storyboard.md"
        text = path.read_text(encoding="utf-8")
        path.write_text(re.sub(r"(\*\*Lời đọc:\*\*.*)", r'\1\n- **Phụ đề:** "Chữ khác hẳn"', text, count=1), encoding="utf-8")
        self.assertEqual(self.speak(), [])
        self.built(1, 2)
        self.assertEqual(self.post(), [])
        self.assertIn("Chữ khác hẳn", (self.p / "output/subtitles.srt").read_text(encoding="utf-8"))
        self.assertNotEqual(fp.sha(self.p / "output/final-9x16.mp4"), before[finished / "output/final-9x16.mp4"])
        self.assertEqual({p: fp.sha(p) for p in before}, before)
        # A picture that no longer matches its record is rendered again.
        shutil.copyfile(self.voice.with_name("16x9.mp4"), self.p / "tmp/joined-9x16.mp4")
        self.assertEqual(self.post(), ["9x16"])

    def test_short_music_repeats_until_the_end(self):
        self.ready()
        self.ff("-f", "lavfi", "-i", "sine=d=0.4:f=6000", self.p / "assets/bgm.wav")
        path = self.p / "storyboard.md"
        path.write_text(path.read_text(encoding="utf-8").replace("bgm: none", "bgm: assets/bgm.wav\nbgm_volume: 0.5"), encoding="utf-8")
        self.post()
        # The voice is a 440 Hz tone. Only the repeated track is this high.
        log = subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-ss", "0.5", "-t", "0.4", "-i", str(self.p / "output/final-16x9.mp4"),
                              "-map", "0:a", "-af", "highpass=f=4000,highpass=f=4000,volumedetect", "-f", "null", "-"], capture_output=True, encoding="utf-8").stderr
        self.assertGreater(float(log.partition("mean_volume: ")[2].split()[0]), -50)

    def test_a_loud_start_does_not_leave_the_film_quiet(self):
        (self.p / "tmp").mkdir(exist_ok=True)
        loud = self.p / "tmp/loud.wav"      # two hard hits, then a voice-like tone with gaps
        self.ff("-f", "lavfi", "-i", "aevalsrc='if(lt(t,1),.75*random(0),.09*sin(1400*t)*gt(sin(3*t),-.3))':d=20:s=48000", loud)

        def heard(chain, source=loud):
            log = subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-i", str(source), "-af", chain + ",ebur128", "-f", "null", "-"],
                                 stderr=subprocess.PIPE).stderr.decode("utf-8", "replace")
            return float(log[log.rindex("I:") + 2:].split()[0])

        self.assertGreater(abs(heard(hf_post.LEVEL) + 14), .7)
        self.assertLess(abs(heard(hf_post.level(["-i", str(loud)], "[0:a]anull")) + 14), .6)
        silent = self.p / "tmp/silent.wav"
        self.ff("-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-t", 2, silent)
        self.assertEqual(hf_post.level(["-i", str(silent)], "[0:a]anull"), hf_post.LEVEL)
        self.assertEqual(hf_post.level(["-i", str(self.p / "tmp/none.wav")], "[0:a]anull"), hf_post.LEVEL)

    def test_new_caption_wording_keeps_the_voice_and_the_picture(self):
        self.ready()
        self.post()
        rows = lambda: video_qa.captions(self.p / "output/subtitles.srt")
        first, board = rows(), self.p / "storyboard.md"
        text = board.read_text(encoding="utf-8")
        said = make_vo.voice_lines(text)[0][1]
        words = said.replace("|", " ").split()
        own = " ".join(["Chữ", *words[1:]])
        line = re.search(r"(?m)^.*\*\*Lời đọc:\*\*.*$", text)[0]
        for placeholder in ("(mặc định = lời đọc)", "theo lời đọc", ""):
            self.assertEqual(make_vo.caption_lines(text.replace(line, f"{line}\n- **Phụ đề:** {placeholder}", 1)), {})
        board.write_text(text.replace(line, f'{line}\n- **Phụ đề:** "{own}"', 1), encoding="utf-8")
        self.assertEqual(self.speak(), [])
        self.built(1, 2)
        self.assertEqual(self.post(), [])
        now = rows()
        self.assertEqual(" ".join(r["text"] for r in now if r["end"] <= first[-1]["start"]), own)
        self.assertEqual([(r["start"], r["end"]) for r in now], [(r["start"], r["end"]) for r in first])
        found = video_qa.Report(video_qa.timeline(self.p))
        video_qa.subtitles(found, self.p, SimpleNamespace(stamp=lambda path: str(path)), [], None)
        self.assertNotIn("text_differs", [f["code"] for f in found.findings])
        board.write_text(text, encoding="utf-8")            # the film still shows the other wording
        found = video_qa.Report(video_qa.timeline(self.p))
        video_qa.subtitles(found, self.p, SimpleNamespace(stamp=lambda path: str(path)), [], None)
        self.assertIn("text_differs", [f["code"] for f in found.findings])

    def test_caption_with_more_or_fewer_words_follows_the_voice(self):
        words = "Chỉ có chừng ba giờ nước đứng".split()
        (self.p / "s01.json").write_text(json.dumps([[k, .8, w] for k, w in enumerate(words)]), encoding="utf-8")
        scene = dict(id=1, text=" ".join(words), dur=8, vo_offset=0)
        spans = lambda caption: [(round(a, 2), round(b, 2), c) for a, b, c in make_subs.events_by_words([{**scene, "caption": caption}], str(self.p))]
        self.assertEqual(spans("Chỉ có khoảng 3 giờ | nước đứng"), [(0, 5, "Chỉ có khoảng 3 giờ"), (5, 7.15, "nước đứng")])
        self.assertEqual([r[0] for r in spans("Chỉ ≈ 3 giờ | nước đứng yên")], [0, 5])
        for caption in ("Hoàn toàn | khác hẳn | lời kia", "Chỉ có chừng ba giờ nước đứng | (rất ngắn)", "Một"):
            rows = spans(caption)
            self.assertEqual(" ".join(r[2] for r in rows), " ".join(caption.replace("|", " ").split()))
            self.assertTrue(all(b - a >= .3 for a, b, _ in rows), rows)
            self.assertTrue(all(x[1] <= y[0] for x, y in zip(rows, rows[1:])), rows)

    def test_replaced_background_is_rendered(self):
        self.ready()
        self.post()
        self.record()
        shutil.copyfile(self.voice.with_name("green.png"), self.p / "assets/images/bg1.png")
        report = reuse.analysis(self.p)
        reuse.record(self.p, report["token"], [k for k in report["results"] if k.startswith(("asset.", "image."))])
        with self.assertRaisesRegex(SystemExit, "khác bản nguồn"):
            self.post()
        self.built(1, 2)
        for ratio in ("16x9", "9x16"):
            self.assertEqual((self.p / f"hf/{ratio}/assets/img/bg1.png").read_bytes(),
                             (self.p / "assets/images/bg1.png").read_bytes())
        self.assertEqual(self.post(), ["16x9", "9x16"])

    def test_changed_text_needs_new_html(self):
        self.ready()
        self.post()
        self.record()
        path = self.p / "storyboard.md"
        path.write_text(path.read_text(encoding="utf-8") + "- **Chữ trên màn hình:** MỚI\n", encoding="utf-8")
        with self.assertRaisesRegex(SystemExit, "chưa dựng lại"):
            self.post()
        report = reuse.analysis(self.p)
        reuse.record(self.p, report["token"], ["doc.storyboard", "scene.02.16x9", "scene.02.9x16"],
                     accept_unchanged=True)
        self.assertEqual(self.post(), [])

    def stage(self):
        (self.p / "assets/3d").mkdir()
        (self.p / "assets/3d/canh.js").write_text("export {};\n", encoding="utf-8")
        return "tails={1: 1.5}, stage={'script': 'assets/3d/canh.js', 'data': {'samples': 8}}"

    def data(self, folder):
        page = (self.p / folder / "index.html").read_text(encoding="utf-8")
        return page, json.loads(page.split("window.__stage = ", 1)[1].split(";</script>", 1)[0].replace("<\\/", "</"))

    def test_scene_pauses_move_the_following_scene(self):
        self.ready()
        before = json.loads((self.p / "tmp/scenes.json").read_text(encoding="utf-8"))
        self.built(1, 2, configure="tails={1: 1.5}")
        after = json.loads((self.p / "tmp/scenes.json").read_text(encoding="utf-8"))
        self.assertAlmostEqual(after[0]["dur"] - before[0]["dur"], 1.5, places=3)
        self.assertEqual(after[1]["dur"], before[1]["dur"])
        for wrong in ("{9: 1}", "{1: -1}"):
            result = self.build(1, 2, configure=f"tails={wrong}")
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("tails chỉ nhận", result.stderr)

    def test_shared_layer_knows_every_scene(self):
        self.ready()
        layer = self.stage()
        self.built(1, 2, configure=layer)
        page, data = self.data("hf/9x16")
        self.assertIn('<canvas id="stage" width="1080" height="1920"', page)
        self.assertEqual((self.p / "hf/9x16/assets/stage/canh.js").read_text(encoding="utf-8"), "export {};\n")
        self.assertEqual([name for _, name in data["scenes"]], ["01", "02"])
        self.assertEqual(data["scenes"][1][0], data["ends"]["01"])
        self.assertEqual(data["data"], {"samples": 8})
        self.assertEqual([w[2] for w in data["words"]["02"]], ["Câu", "số", "2"])
        self.assertNotIn(str(self.p), page)
        result = self.build(1, 2, configure="stage={'script': 'assets/3d/khong-co.js'}")
        self.assertIn("Thiếu tệp của lớp nền", result.stderr)
        result = self.build(1, 2, configure="stage={'script': '../ngoai.js'}")
        self.assertNotEqual(result.returncode, 0)
        self.assertNotIn("Traceback", result.stderr)

    def test_episode_sound_comes_before_the_shared_library(self):
        self.ready()
        (self.p / "assets/audio").mkdir()
        self.ff("-i", self.voice, self.p / "assets/audio/sfx-thu.wav")
        self.built(1, 2, cues={1: {"sfx": {"file": "sfx-thu.wav", "at": 0, "volume": .3}}})
        page = (self.p / "hf/16x9/index.html").read_text(encoding="utf-8")
        self.assertIn('data-volume="0.3"', page)
        for effect, message in (({"file": "khong-co.wav", "at": 0}, "không thấy khong-co.wav"),
                                ({"file": "sfx-thu.wav", "at": 0, "volume": 3}, "âm lượng hiệu ứng"),
                                ({"file": "../sfx-thu.wav", "at": 0}, "kiểm tra lại tên WAV")):
            result = self.build(1, 2, cues={1: {"sfx": effect}})
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(message, result.stderr)
            self.assertNotIn("Traceback", result.stderr)

    def test_one_segment_is_built_and_rendered_apart(self):
        self.ready()
        master = (self.p / "hf/9x16/index.html").read_bytes(), (self.p / "tmp/scenes.json").read_bytes()
        part = ("--only", "2", "--out", "tmp/segments/02")
        self.built(1, 2, configure=self.stage(), args=part)
        self.assertEqual(((self.p / "hf/9x16/index.html").read_bytes(), (self.p / "tmp/scenes.json").read_bytes()), master)
        _, data = self.data("tmp/segments/02/9x16")
        self.assertEqual(data["scenes"], [[0, "02"]])
        self.assertEqual(sorted(data["words"]), ["01", "02"])               # cảnh liền trước vẫn cho mốc để nối máy
        self.assertEqual(sorted(data["ends"]), ["01", "02"])
        self.assertEqual([s["id"] for s in json.loads((self.p / "tmp/segments/02/scenes.json").read_text(encoding="utf-8"))], [2])
        for args, message in ((("--only", "2"), "đi cùng nhau"), (("--only", "2", "--out", "hf"), "tmp/segments/"),
                              (("--only", "2,1", "--out", "tmp/segments/02"), "liền nhau"),
                              (("--only", "2", "--out", "tmp/segments/../x"), "tmp/segments/")):
            self.assertIn(message, self.build(1, 2, args=args).stderr)
        self.assertEqual(self.post(segment="02"), ["9x16", "16x9"])
        self.assertTrue(all("--browser-gpu" in c for c in self.commands))
        self.assertEqual(self.post(segment="02", only="9x16"), ["9x16"])
        self.assertEqual(sorted(p.name for p in (self.p / "tmp/segments").glob("*.mp4")),
                         ["02-v1-16x9.mp4", "02-v1-9x16.mp4", "02-v2-9x16.mp4"])
        self.assertFalse((self.p / "output").exists())
        with self.assertRaisesRegex(SystemExit, "Chưa dựng phân đoạn 07"):
            self.post(segment="07")

    def test_a_busy_episode_stops_the_build_with_a_plain_message(self):
        self.ready()
        with fp.workspace(self.p):
            for stamp in (self.p / "tmp/reuse").glob("*.sha256"):
                stamp.unlink()
            result = self.build(1, 2)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Tập đang được xử lý", result.stderr)
        self.assertNotIn("Traceback", result.stderr)


if __name__ == "__main__":
    unittest.main()
