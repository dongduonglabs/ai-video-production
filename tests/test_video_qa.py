"""Quality checks on real FFmpeg media: a clean episode has no findings, one defect at a time is caught."""
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import asset_manager
import layout_qa
import make_subs
import video_qa as qa

LINES = {1: "Chào bạn đến với phố cổ Hội An", 2: "Đêm nay đèn lồng sáng khắp sông Hoài"}
STEP, LENGTH = .3, 3.4


def ff(*args):
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", *map(str, args)], check=True)


@unittest.skipUnless(shutil.which("ffprobe") and shutil.which("ffmpeg"), "Cần FFmpeg")
class Episode(unittest.TestCase):
    """One clean episode is made once. Each test breaks its own copy."""

    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory(prefix="Kiểm tra ")
        cls.addClassCleanup(temp.cleanup)
        cls.clean = Path(temp.name).resolve() / "mau"
        p = cls.clean
        for name in ("tmp/vo/wb", "tmp/qa", "output", "assets/images", "tmp/c16", "tmp/c916"):
            (p / name).mkdir(parents=True)
        scenes = []
        for n, line in LINES.items():
            words = [[round(.1 + i * STEP, 2), .25, w] for i, w in enumerate(line.split())]
            tone = "+".join(f"between(t,{a},{a + b * (.6 + .1 * (i * n % 4))})*sin(2*PI*{200 + 40 * (i * 7 % 5)}*t)"
                            for i, (a, b, _) in enumerate(words))
            ff("-f", "lavfi", "-i", f"aevalsrc='0.35*({tone})':d={words[-1][0] + .4}:s=48000", p / f"tmp/vo/wb/s{n:02}.mp3")
            (p / f"tmp/vo/wb/s{n:02}.json").write_text(json.dumps(words, ensure_ascii=False), encoding="utf-8")
            scenes.append(dict(id=n, text=line, dur=LENGTH, vo_dur=2.6, vo_offset=.15, breaks=""))
        (p / "tmp/scenes.json").write_text(json.dumps(scenes, ensure_ascii=False), encoding="utf-8")
        (p / "brief.md").write_text("---\nstatus: approved\n---\n# Brief\n", encoding="utf-8")
        (p / "storyboard.md").write_text(
            f"---\nstatus: approved\nmethod: A\nbgm: none\ntotal_duration_sec: {LENGTH * 2}\n---\n"
            + "".join(f'### Cảnh {n:02} — Phần {n}\n- **Lời đọc:** "{t}"\n\n' for n, t in LINES.items()), encoding="utf-8")
        cls.film(p)
        for ratio in qa.SIZE:
            size = "1280x720" if ratio == "16x9" else "1080x1920"
            ff("-f", "lavfi", "-i", f"color=orange:s={size}", "-frames:v", "1",
               p / f"output/{'thumbnail' if ratio == '16x9' else 'cover'}-{ratio}.jpg")
            clip = p / f"tmp/{qa.CLIPS[ratio]}/s01.mp4"
            clip.write_bytes(b"clip " + ratio.encode())
            (p / f"tmp/qa/sheet-{ratio}.jpg").write_bytes(b"sheet")
            (p / f"tmp/qa/sheet-{ratio}.json").write_text(json.dumps({"basis": layout_qa.basis(clip.parent)}), encoding="utf-8")
        cls.titles(p)
        with cls.rooted(p.parent):
            cls.baseline = qa.check(p)

    @staticmethod
    def rooted(root):
        """Fonts and shared folders still come from the kit. Only the episode registry moves."""
        return patch.object(asset_manager, "episode_warnings", lambda folder: [])

    @classmethod
    def film(cls, p, ratios=("16x9", "9x16"), picture="testsrc2=s={s}:r=30:d={d}", shift=0, sound=None, volume=1.0,
             output=("-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", "-c:a", "aac", "-ar", "48000")):
        total = LENGTH * 2
        for ratio in ratios:
            w, h = qa.SIZE[ratio]
            inputs = [x for n in LINES for x in ("-i", p / f"tmp/vo/wb/s{n:02}.mp3")]
            mix = "".join(f"[{n}:a]adelay={round(((n - 1) * LENGTH + .05 + shift) * 1000)}:all=1[a{n}];" for n in LINES)
            mix += "[a1][a2]amix=inputs=2:normalize=0" + (f",volume={volume}" if sound else ",loudnorm=I=-14:TP=-1.5") + (sound or "") + \
                   f",aresample=48000,apad,atrim=0:{total}[a]"
            ff("-f", "lavfi", "-i", picture.format(s=f"{w}x{h}", d=total), *inputs, "-filter_complex", mix,
               "-map", "0:v", "-map", "[a]", *output, p / f"output/final-{ratio}.mp4")

    @staticmethod
    def titles(p, font="Montserrat ExtraBold"):
        subprocess.run([sys.executable, "-B", str(ROOT / "scripts/make_subs.py"), str(p / "tmp/scenes.json"), str(p / "tmp"), font,
                        "--words", str(p / "tmp/vo/wb")], check=True, capture_output=True)
        shutil.copyfile(p / "tmp/subtitles.srt", p / "output/subtitles.srt")

    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="Kiểm tra ")
        self.addCleanup(temp.cleanup)
        self.p = Path(temp.name).resolve() / "mau"
        shutil.copytree(self.clean, self.p)
        guard = self.rooted(self.p.parent)
        guard.start()
        self.addCleanup(guard.stop)

    def codes(self, **options):
        self.report = qa.check(self.p, **options)
        return {(f["level"], f["code"].split(":")[0]) for f in self.report["findings"]}

    def found(self, code):
        return next(f for f in self.report["findings"] if f["code"].startswith(code))

    def srt(self, change):
        path = self.p / "output/subtitles.srt"
        path.write_text(change(path.read_text(encoding="utf-8-sig")), encoding="utf-8")


class Checks(Episode):
    # ---------- bản đúng ----------
    def test_clean_episode_passes_and_still_asks_for_eyes_and_ears(self):
        self.assertEqual((self.baseline["findings"], self.baseline["not_checked"], self.baseline["verdict"]), ([], [], "pass"))
        self.assertTrue({"Phát âm và cảm xúc giọng đọc", "Chuyển động"} <= {m["title"] for m in self.baseline["manual"]})
        self.assertEqual(self.baseline["recheck"]["scenes"], ["01", "02"])
        self.assertFalse(list((self.p / "tmp/qa").glob("*.tmp")))

    def test_report_matches_its_schema(self):
        self.film(self.p, ["16x9"], picture="color=gray:s={s}:r=24:d={d}")
        self.codes()
        schema = json.loads((ROOT / "config/qa.schema.json").read_text(encoding="utf-8"))

        def valid(value, rule, where="report"):
            if "$ref" in rule:
                rule = schema["$defs"][rule["$ref"].rpartition("/")[2]]
            if "const" in rule:
                self.assertEqual(value, rule["const"], where)
            if "enum" in rule:
                self.assertIn(value, rule["enum"], where)
            kinds = {"object": dict, "array": list, "string": str, "integer": int, "number": (int, float), "null": type(None)}
            if "type" in rule:
                names = [rule["type"]] if isinstance(rule["type"], str) else rule["type"]
                self.assertTrue(any(isinstance(value, kinds[n]) for n in names), where)
            if "pattern" in rule:
                self.assertRegex(value, rule["pattern"], where)
            if isinstance(value, dict):
                self.assertFalse(set(rule.get("required", [])) - set(value), where)
                known = rule.get("properties", {})
                for key, item in value.items():
                    extra = rule.get("additionalProperties", True)
                    self.assertTrue(key in known or extra is not False, f"{where}.{key}")
                    valid(item, known.get(key) or (extra if isinstance(extra, dict) else {}), f"{where}.{key}")
            for n, item in enumerate(value if isinstance(value, list) else []):
                valid(item, rule.get("items", {}), f"{where}[{n}]")
        valid(self.report, schema)
        self.assertTrue(self.report["findings"])

    # ---------- kỹ thuật ----------
    def test_wrong_rate_size_codec_and_pixels(self):
        w, h = 1280, 720
        ff("-i", self.p / "output/final-16x9.mp4", "-vf", f"scale={w}:{h},fps=25", "-c:v", "mpeg4", "-pix_fmt", "yuv420p",
           "-c:a", "libmp3lame", "-ar", "44100", self.p / "tmp/x.mp4")
        (self.p / "tmp/x.mp4").replace(self.p / "output/final-16x9.mp4")
        ff("-i", self.p / "output/final-9x16.mp4", "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv444p", "-c:a", "copy",
           self.p / "tmp/y.mp4")
        (self.p / "tmp/y.mp4").replace(self.p / "output/final-9x16.mp4")
        self.assertTrue({("fail", c) for c in ("size", "fps", "codec", "audio_format", "pixel_format")} <= self.codes())
        self.assertEqual(self.report["verdict"], "fail")

    def test_missing_streams_files_and_truncation(self):
        ff("-i", self.p / "output/final-16x9.mp4", "-an", "-c", "copy", self.p / "tmp/x.mp4")
        (self.p / "tmp/x.mp4").replace(self.p / "output/final-16x9.mp4")
        (self.p / "output/final-9x16.mp4").unlink()
        found = self.codes()
        self.assertTrue({("fail", "no_audio"), ("fail", "missing")} <= found, found)
        whole = (self.clean / "output/final-9x16.mp4").read_bytes()
        (self.p / "output/final-9x16.mp4").write_bytes(whole[:len(whole) // 2])
        self.assertIn("fail", {level for level, code in self.codes() if code in ("decode", "no_video", "duration")})
        # Index first, data missing at the end: the header looks fine, only decoding tells.
        ff("-i", self.clean / "output/final-9x16.mp4", "-c", "copy", "-movflags", "+faststart", self.p / "tmp/fast.mp4")
        whole = (self.p / "tmp/fast.mp4").read_bytes()
        (self.p / "output/final-9x16.mp4").write_bytes(whole[:len(whole) * 2 // 3])
        self.assertIn(("fail", "decode"), self.codes())

    def test_length_against_the_plan(self):
        board = self.p / "storyboard.md"
        board.write_text(board.read_text(encoding="utf-8").replace("total_duration_sec: 6.8", "total_duration_sec: 12"), encoding="utf-8")
        self.assertIn(("warning", "planned_length"), self.codes())

    # ---------- âm thanh ----------
    def test_quiet_mix_and_silence(self):
        self.film(self.p, ["9x16"], volume=.1, sound=",volume=enable='lt(t,3.4)':volume=0")
        found = self.codes()
        self.assertTrue({("warning", "loudness"), ("warning", "silence")} <= found, found)

    def test_clipped_sound_fails(self):
        self.film(self.p, ["16x9"], volume=1, sound=",volume=20,alimiter=limit=1:level=disabled,volume=2,aformat=s16")
        self.assertIn(("fail", "clipping"), self.codes())

    def test_voice_late_by_a_known_amount(self):
        self.film(self.p, ["16x9"], shift=.3)
        self.assertIn(("warning", "voice_offset"), self.codes())
        self.assertAlmostEqual(self.found("voice_offset")["value"], .3, delta=.05)
        self.film(self.p, ["16x9"], shift=.7)
        self.assertIn(("fail", "voice_offset"), self.codes())

    def test_replaced_voice_is_noticed(self):
        words = "between(t,0.1,1.3)*sin(2*PI*300*t)+between(t,1.9,2.0)*sin(2*PI*300*t)"
        ff("-f", "lavfi", "-i", f"aevalsrc='0.3*({words})':d=2.8:s=48000", self.p / "tmp/vo/wb/s02.mp3")
        self.codes()
        self.assertEqual(self.found("voice_mismatch")["scene"], "02")

    def test_music_level_loop_and_absence(self):
        ff("-f", "lavfi", "-i", "anoisesrc=color=pink:a=0.5:d=3", self.p / "assets/nhạc.wav")
        for ratio in qa.SIZE:
            shutil.copyfile(self.p / f"output/final-{ratio}.mp4", self.p / f"tmp/joined-{ratio}.mp4")
        board = self.p / "storyboard.md"
        text = board.read_text(encoding="utf-8")
        board.write_text(text.replace("bgm: none", "bgm: assets/nhạc.wav\nbgm_volume: 0.9"), encoding="utf-8")
        found = self.codes()
        self.assertTrue({("warning", "music_level"), ("warning", "music_loop")} <= found, found)
        board.write_text(text.replace("bgm: none", "bgm: assets/không có.wav"), encoding="utf-8")
        self.assertIn(("fail", "music_missing"), self.codes())

    # ---------- hình ----------
    def test_black_flash_and_freeze(self):
        self.film(self.p, ["16x9"], picture="testsrc2=s={s}:r=30:d={d},drawbox=c=black:t=fill:enable='between(t,1.5,1.7)'")
        self.film(self.p, ["9x16"], picture="testsrc2=s={s}:r=30:d=2,tpad=stop_mode=clone:stop_duration=4.8")
        self.assertTrue({("warning", "black"), ("warning", "frozen")} <= self.codes())
        self.assertAlmostEqual(self.found("black")["time"], 1.5, delta=.1)
        self.assertAlmostEqual(self.found("frozen")["time"], 2, delta=.2)

    def test_colour_jump_at_a_joint_but_not_a_plain_fade(self):
        self.film(self.p, ["16x9"], picture="testsrc2=s={s}:r=30:d={d},fade=out:st=3.2:d=0.2:enable='lt(t,3.4)',fade=in:st=3.4:d=0.2:enable='gte(t,3.4)'")
        self.film(self.p, ["9x16"], picture="color=blue:s={s}:r=30:d={d},drawbox=c=yellow:t=fill:enable='gte(t,3.4)',noise=alls=8:allf=t")
        self.codes()
        self.assertEqual({(f["code"], f["ratio"]) for f in self.report["findings"] if f["group"] == "continuity"}, {("colour_jump", "9x16")})

    # ---------- phụ đề ----------
    def test_broken_cues(self):
        def change(text):
            first, second = re.split(r"\n\s*\n", text.strip())[:2]
            return "\n\n".join([first, second.replace("00:00:03", "00:00:01").replace("00:00:06", "00:00:09")])
        self.srt(change)
        self.assertTrue({("fail", "overlap"), ("fail", "past_end")} <= self.codes())

    def test_changed_missing_and_unmarked_words(self):
        self.srt(lambda t: t.replace("Hội An", "Hoi An").replace("đèn lồng ", ""))
        found = self.codes()
        self.assertIn(("fail", "text_differs"), found)
        self.assertEqual({f["scene"] for f in self.report["findings"] if f["code"] == "text_differs"}, {"01", "02"})
        self.srt(lambda t: re.sub(r"Chào.*", "Chao ban den voi pho co Hoi An", t))
        self.assertIn(("warning", "no_marks"), self.codes())
        self.srt(lambda t: re.sub(r"Chao.*", "Chào bạn đến với phố cổ Há»™i An", t))
        self.assertIn(("fail", "encoding"), self.codes())

    def test_long_lines_and_replaced_font(self):
        self.srt(lambda t: t.replace("Chào bạn", "Chào bạn đang xem video của chúng tôi hôm nay nhé bạn ơi"))
        for ratio in qa.SIZE:
            path = self.p / f"tmp/subs-{ratio}.ass"
            path.write_text(path.read_text(encoding="utf-8").replace("Montserrat ExtraBold", "Font Không Tồn Tại"), encoding="utf-8")
        found = self.codes()
        self.assertTrue({("warning", "long_line"), ("fail", "font")} <= found, found)

    def test_subtitle_outside_its_band_and_frame(self):
        path = self.p / "tmp/subs-9x16.ass"
        text = path.read_text(encoding="utf-8")
        path.write_text(text.replace(",,Chào", ",,{\\an8}Chào"), encoding="utf-8")
        self.assertIn(("warning", "outside_band"), self.codes())
        path.write_text(text.replace(",,Chào", ",,{\\pos(80,1400)}Chào"), encoding="utf-8")
        self.assertIn(("fail", "cut"), self.codes())

    # ---------- bố cục, tài nguyên ----------
    def test_layout_results_only_count_for_the_current_build(self):
        hf = self.p / "hf/16x9"
        hf.mkdir(parents=True)
        (hf / "index.html").write_text("<p>1</p>", encoding="utf-8")
        self.codes()
        self.assertEqual(self.report["verdict"], "warning")
        self.assertEqual({s["title"] for s in self.report["not_checked"]}, {"Chữ, nhân vật và vùng an toàn", "Contact sheet"})
        row = dict(scene="s02", t=4.1, code="text_occluded", label="Chữ bị che", who="#title", fix="Đổi thứ tự lớp")
        result = self.p / "tmp/qa/layout-16x9.json"
        result.write_text(json.dumps(dict(basis=layout_qa.basis(hf), errors=[row], warnings=[])), encoding="utf-8")
        self.assertIn(("fail", "text_occluded"), self.codes())
        self.assertEqual(self.found("text_occluded")["scene"], "02")
        (hf / "index.html").write_text("<p>2</p>", encoding="utf-8")
        self.assertNotIn(("fail", "text_occluded"), self.codes())
        self.assertEqual(self.report["verdict"], "warning")

    def test_unapproved_segments_and_wrong_cover(self):
        board = self.p / "storyboard.md"
        board.write_text(board.read_text(encoding="utf-8").replace("### Cảnh 01", "| Phần | Cảnh |\n|---|---|\n| 01 | 01 |\n| 02 | 02 |\n\n### Cảnh 01"), encoding="utf-8")
        (self.p / "segments.md").write_text("| 01 | 01 | v2 tmp/a.mp4 | nay | | Chờ duyệt |\n| 02 | 02 | v1 tmp/b.mp4 | nay | | Đã duyệt |\n", encoding="utf-8")
        ff("-f", "lavfi", "-i", "color=red:s=640x360", "-frames:v", "1", self.p / "output/thumbnail-16x9.jpg")
        found = self.codes()
        self.assertTrue({("warning", "segments"), ("fail", "cover_size")} <= found, found)
        self.assertIn(": 01", self.found("segments")["title"])

    def test_one_segment_is_checked_alone(self):
        ff("-i", self.p / "output/final-9x16.mp4", "-t", "3", "-vf", "scale=540:960", "-c:v", "libx264", "-preset", "ultrafast", self.p / "assets/đoạn 1.mp4")
        (self.p / "segments.md").write_text("| 01 | 01 | v1 assets/đoạn 1.mp4 | nay | | Chờ duyệt |\n", encoding="utf-8")
        report = qa.check(self.p, segment="01")
        self.assertEqual((report["stage"], report["targets"][0]["ratio"], report["findings"]), ("segment", "9x16", []))
        self.assertTrue((self.p / "tmp/qa/segment-01.json").is_file())
        with self.assertRaises(ValueError):
            qa.check(self.p, segment="07")

    # ---------- báo cáo ----------
    def test_acceptance_belongs_to_the_exact_file(self):
        self.film(self.p, ["16x9"], picture="testsrc2=s={s}:r=30:d=2,tpad=stop_mode=clone:stop_duration=4.8")
        self.codes()
        with self.assertRaises(ValueError):
            qa.accept(self.p, self.found("frozen")["key"], " ")
        self.assertEqual(qa.accept(self.p, self.found("frozen")["key"], "Thẻ chữ có chủ ý")["verdict"], "pass")
        self.codes()
        self.assertEqual((self.report["verdict"], self.report["counts"]["accepted"]), ("pass", 1))
        self.film(self.p, ["16x9"], picture="testsrc2=s={s}:r=30:d=2.1,tpad=stop_mode=clone:stop_duration=4.7")
        self.assertEqual(qa.last(self.p)["verdict"], "outdated")
        with self.assertRaises(ValueError):
            qa.accept(self.p, self.found("frozen")["key"], "x")
        self.codes()
        self.assertEqual((self.report["verdict"], self.report["counts"]["accepted"]), ("warning", 0))

    def test_only_changed_scenes_return_to_the_viewing_list(self):
        qa.check(self.p)
        self.assertEqual(qa.seen(self.p), {"seen": ["01", "02"]})
        self.codes()
        self.assertEqual(self.report["recheck"]["scenes"], [])
        shutil.copyfile(self.p / "tmp/vo/wb/s01.mp3", self.p / "tmp/vo/wb/s02.mp3")
        self.codes()
        self.assertEqual(self.report["recheck"]["scenes"], ["02"])
        voice = next(m for m in self.report["manual"] if m["title"].startswith("Phát âm"))
        self.assertEqual([t["scene"] for t in voice["times"]], ["02"])

    def test_unchanged_media_is_not_decoded_again(self):
        with patch.object(qa, "ffmpeg", side_effect=AssertionError("đã giải mã lại")):
            self.assertEqual(self.codes(), set())

    def test_running_build_and_missing_storyboard_are_refused(self):
        lock = self.p / "tmp/reuse/write.lock"
        lock.parent.mkdir(parents=True, exist_ok=True)
        lock.write_text("1", encoding="utf-8")
        with self.assertRaises(ValueError):
            qa.check(self.p)
        lock.unlink()
        (self.p / "storyboard.md").unlink()
        with self.assertRaises(ValueError):
            qa.check(self.p)


class TextCards(unittest.TestCase):
    """Thẻ chữ này lấn lên dấu tiếng Việt của thẻ kia."""
    def elements(self, top):
        return [{"kind": "block", "selector": "#s03-kt", "label": "TRÀNG AN", "box": [.29, .224, .71, .275]},
                {"kind": "text", "selector": "#s03-kt > b:nth-of-type(1)", "label": "TRÀNG AN", "box": [.29, .224, .71, .275]},
                {"kind": "text", "selector": "#s03-c2", "label": "Khoảng 3 giờ", "box": [.34, top, .65, top + .06]}]

    def test_padding_of_a_card_over_another_text(self):
        import hf_kit
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / "compositions").mkdir()
            o = hf_kit.O("v")
            (Path(folder) / "compositions/s03.html").write_text(
                f"<style>{hf_kit.css(o)}</style>" + hf_kit.kt(o, "s03-kt", "<b>TRÀNG AN</b>")
                + hf_kit.anc(o, "s03-c2", 50, 31, "Khoảng 3 giờ", style="font-size:50px"), encoding="utf-8")
            pads = layout_qa.cards(folder)
        self.assertEqual(set(pads), {"#s03-kt", "#s03-c2"})
        self.assertAlmostEqual(pads["#s03-c2"][1], 9)
        self.assertEqual(layout_qa.covered(self.elements(.284), pads, 1080, 1920), [("TRÀNG AN", "Khoảng 3 giờ")])
        self.assertEqual(layout_qa.covered(self.elements(.31), pads, 1080, 1920), [])

if __name__ == "__main__":
    unittest.main()
