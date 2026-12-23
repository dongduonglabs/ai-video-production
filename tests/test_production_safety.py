"""Regressions found while reviewing Phase 4: nothing outdated may keep or regain an approval."""
import json
import unittest
from unittest.mock import patch

from test_project_state import Episode
import production_dependencies as dep
import production_fingerprints as fp
import production_reuse as reuse

GATES = ("assets", "voice", "assembly", "layout")


def ready(report):
    """Every result that can be recorded together with its inputs."""
    chosen = []
    for key, item in report["results"].items():
        if (item["status"] not in ("missing", "corrupt", "blocked")
                and all(d in chosen for d in item["dependencies"])):
            chosen.append(key)
    return chosen


def scene(n, line=None, image=None):
    return (f'### Cảnh {n:02} — Phần {n}\n- **Lời đọc:** "{line or f"Câu số {n}"}"\n- **Hình ảnh:** nền {n}\n'
            f'- **Nguồn hình:** \x60assets/images/{image or f"item{n}.txt"}\x60\n')


class Approvals(Episode):
    """Gate decisions follow the current content, not the order of save and record."""

    def setUp(self):
        super().setUp()
        self.plan()
        for n in (1, 2, 3):
            self.write(f"assets/images/item{n}.txt", f"image {n}")
            base = self.write(f"tmp/vo/wb/s{n:02}.mp3", f"voice {n}").with_suffix("")
            base.with_suffix(".txt").write_text(f"A|+0%|Câu số {n}", encoding="utf-8")
            base.with_suffix(".json").write_text(json.dumps([[0, .2, w] for w in ("Câu", "số", str(n))]))
        self.clip = self.write("tmp/segments/01.mp4", "clip one")
        for target in (patch.object(reuse, "valid", lambda p: True),
                       patch.object(reuse, "voice_ok", lambda base, line: True)):
            target.start()
            self.addCleanup(target.stop)
        self.board()

    def board(self, scenes=(1, 2), extra="", tail="", lines=None):
        self.doc("storyboard", extra="formats: [9x16]\nmethod: C\n" + (extra or "voice: A"),
                 body="".join(scene(n, (lines or {}).get(n)) for n in scenes) + tail)

    def record(self, *keys, **options):
        report = reuse.analysis(self.folder)
        keys = keys or ready(report)
        return reuse.record(self.folder, report["token"], list(keys), **options)

    def approve(self):
        self.record()
        for step in GATES:
            self.save(step)
        self.assertEqual(self.status()["step"], "render")

    def done(self):
        return self.status()["progress"]["done"]

    def test_recording_before_saving_cannot_hide_a_replaced_image(self):
        self.approve()
        self.write("assets/images/item1.txt", "new image")
        self.record()
        self.assertEqual(self.done(), [])

    def test_rebuilt_index_cannot_hide_a_change(self):
        self.approve()
        self.write("assets/images/item1.txt", "new image")
        report = reuse.analysis(self.folder, rebuild=True)
        reuse.record(self.folder, report["token"], ready(report), rebuild=True)
        self.assertEqual(self.done(), [])

    def test_new_scene_needs_its_image_and_voice(self):
        self.approve()
        self.board((1, 2, 3))
        self.assertEqual(self.done(), [])

    def test_partial_manifest_still_sees_narration(self):
        self.record("doc.storyboard", "music")
        for step in GATES:
            self.save(step)
        self.board(extra="voice: A\nbgm_volume: 0.3", lines={1: "Hoàn toàn khác"})
        self.assertEqual(self.done(), ["assets"])

    def test_reverting_a_file_reopens_what_was_approved_since(self):
        self.approve()
        self.write("assets/images/item1.txt", "new image")
        self.save()
        for step in GATES:
            self.save(step)
        self.write("assets/images/item1.txt", "image 1")
        self.assertEqual(self.done(), [])

    def test_render_files_do_not_reopen_the_layout(self):
        self.approve()
        for name in ("tmp/joined-9x16.mp4", "tmp/subs-9x16.ass", "output/final-9x16.mp4"):
            self.write(name, "rendered")
        self.record()
        self.write("tmp/joined-9x16.mp4", "rendered again")
        self.assertEqual(self.done(), list(GATES))

    def test_credits_note_keeps_gates(self):
        self.write("assets/CREDITS.md", "one")
        self.approve()
        self.write("assets/CREDITS.md", "one\ntwo")
        self.assertEqual(self.done(), list(GATES))
        self.assertIn("doc.credits", self.status()["reuse_changes"])

    def test_toolkit_edit_keeps_gates_until_the_recipe_changes(self):
        self.approve()
        with patch.dict(dep.RECIPES, make_vo=99):
            self.assertEqual(self.done(), ["assets"])
        self.assertEqual(self.done(), list(GATES))

    def test_voice_of_another_speaker_is_refused(self):
        self.approve()
        self.board(extra="voice: B")
        with self.assertRaises(ValueError):
            self.record("voice.01", accept_unchanged=True)

    def test_unchanged_segment_needs_a_new_version(self):
        self.doc("brief", extra="segment_review: true", body="# Brief: Hội An")
        self.board(tail="## Duyệt phân đoạn\n| Phần | Cảnh | a | b | c | d |\n|---|---|---|---|---|---|\n"
                        "| 01 | 01, 02 | a | b | c | d |\n")
        head = "| Phần | Cảnh | c | k | g | t |\n|---|---|---|---|---|---|\n"
        first = "| 01 | x | v1 tmp/segments/01.mp4 | 9:16 | x | Đã duyệt |\n"
        self.write("segments.md", head + first)
        self.record()
        self.write("assets/images/item1.txt", "new image")
        keys = [k for k in ready(reuse.analysis(self.folder)) if k != "segment.01"]
        self.record(*keys)
        with self.assertRaisesRegex(ValueError, "phiên bản mới"):
            self.record("segment.01", accept_unchanged=True)
        self.write("segments.md", head + first + first.replace("v1", "v2"))
        with self.assertRaisesRegex(ValueError, "accept-unchanged"):
            self.record("segment.01")
        self.record("segment.01", accept_unchanged=True)
        self.assertEqual(reuse.analysis(self.folder)["results"]["segment.01"]["status"], "valid")

    def test_old_render_is_refused_when_only_sources_moved(self):
        self.write("hf/9x16/index.html", "one")
        self.write("tmp/joined-9x16.mp4", "render")
        self.record()
        self.write("hf/9x16/index.html", "two")
        with self.assertRaisesRegex(ValueError, "joined.9x16"):
            self.record()
        self.write("tmp/joined-9x16.mp4", "new render")
        self.record()

    def test_hidden_files_and_folders(self):
        self.write("hf/9x16/assets/.DS_Store", "x")
        self.write("assets/images/lop/a.png", "x")
        self.write("assets/images/lop/.DS_Store", "x")
        self.board(tail="\n- Lớp: \x60assets/images/lop/\x60, \x60assets/images/<file>.png\x60\n")
        nodes = dep.graph(self.folder)
        files = [f for node in nodes.values() for f in node["files"]]
        self.assertIn("assets/images/lop/a.png", files)
        self.assertFalse([f for f in files if "DS_Store" in f or "<" in f])
        self.assertNotIn("blocked", [v["status"] for k, v in reuse.analysis(self.folder)["results"].items()
                                     if k.startswith("scene.")])

    def test_style_reaches_cover(self):
        before = dep.graph(self.folder)["cover"]["input"]
        self.board(extra="voice: A\nstyle: teal-orange")
        self.assertNotEqual(before, dep.graph(self.folder)["cover"]["input"])

    def test_segment_ranges(self):
        rows = "## Duyệt phân đoạn\n| 01 | 01, 03 |\n| 02 | Cảnh 04 – Cảnh 05 |\n| 03 | … |\n"
        self.assertEqual(dep.ranges(rows), {"01": ["01", "03"], "02": ["04", "05"]})
        with self.assertRaises(ValueError):
            dep.ranges("## Duyệt phân đoạn\n| 01 | đoạn mở |\n")

    def test_music_paths(self):
        self.assertEqual(fp.music_path(self.folder, "06_Projects/hoi-an/assets/audio/a.mp3"), "assets/audio/a.mp3")
        self.assertEqual(fp.music_path(self.folder, str(self.folder / "assets/a.mp3")), "assets/a.mp3")
        self.assertEqual(fp.music_path(self.folder, "03_Audio/a.mp3"), "03_Audio/a.mp3")
        with self.assertRaises(ValueError):
            fp.music_path(self.folder, str(self.root.parent / "a.mp3"))


if __name__ == "__main__":
    unittest.main()
