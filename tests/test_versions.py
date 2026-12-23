"""Stored versions, comparison, restore and fork on temporary episodes."""
import json
import shutil
from unittest.mock import patch

from test_project_state import Episode
import production_fingerprints as fp
import production_reuse as reuse
import project_state as ps
import version_manager as vm


def scene(n, line, extra=""):
    return (f'### Cảnh {n:02} — Phần {n}\n- **Lời đọc:** "{line}"\n'
            f'- **Nguồn hình:** \x60assets/images/s{n:02}.png\x60\n{extra}\n')


class VersionCase(Episode):
    def setUp(self):
        super().setUp()
        self.plan()
        self.lines = {1: "Xin chào", 2: "Câu hai"}
        self.board()
        for n in (1, 2):
            self.write(f"assets/images/s{n:02}.png", f"image {n}")
            self.write(f"tmp/vo/wb/s{n:02}.mp3", f"voice {n}")
        self.write("output/final-9x16.mp4", "film one")
        self.write("assets/refs/movie.mp4", "reference")

    def board(self, order=(1, 2), extra="", status="approved"):
        self.doc("storyboard", status, extra="formats: [9x16]\nmethod: C\n" + extra,
                 body="".join(scene(n, self.lines[n]) for n in order) + "---\n\n## Nguồn\n")

    def text(self, name):
        return (self.folder / name).read_text(encoding="utf-8")

    def tree(self, skip=("versions/", "tmp/reuse/")):
        return {p.relative_to(self.folder).as_posix(): p.read_bytes() for p in sorted(self.folder.rglob("*"))
                if p.is_file() and not p.relative_to(self.folder).as_posix().startswith(skip)}

    def approve(self, *steps):
        for step in steps or ("assets", "voice", "assembly", "layout"):
            self.save(step)

    def restore(self, number, scope, target=None, **options):
        token = vm.plan_restore(self.folder, number, scope, target).token()
        return vm.restore(self.folder, number, scope, target, token, **options)


class Store(VersionCase):
    def test_preview_commands_create_nothing(self):
        before = self.tree(())
        self.assertEqual(vm.history(self.folder), [])
        vm.usage(self.folder)
        self.assertEqual(before, self.tree(()))

    def test_identical_content_is_stored_once(self):
        first = vm.create(self.folder, "Một", "full")
        self.assertTrue(first["created"])
        self.assertFalse(vm.create(self.folder, "Hai")["created"])
        count = len(vm.objects(self.folder))
        shutil.copyfile(self.folder / "assets/images/s01.png", self.folder / "assets/images/copy.png")
        self.assertEqual(vm.create(self.folder)["added_bytes"], 0)
        self.assertEqual(len(vm.objects(self.folder)), count)

    def test_light_records_media_by_checksum(self):
        vm.create(self.folder)
        item = vm.load(self.folder, 1)
        self.assertTrue(vm.stored(self.folder, item["files"]["brief.md"]))
        self.assertFalse(vm.stored(self.folder, item["files"]["output/final-9x16.mp4"]))
        self.assertTrue(vm.create(self.folder, kind="full")["created"])
        self.assertTrue(vm.stored(self.folder, item["files"]["output/final-9x16.mp4"]))
        self.assertFalse(vm.stored(self.folder, item["files"]["assets/refs/movie.mp4"]))

    def test_working_file_is_not_shared_with_the_store(self):
        vm.create(self.folder, kind="full")
        with (self.folder / "output/final-9x16.mp4").open("r+b") as stream:
            stream.write(b"ruined")
        self.assertTrue(vm.verify(self.folder)["ok"])

    def test_secrets_hidden_files_and_links_stay_out(self):
        self.write(".env", "TOKEN=1")
        self.write("hf/9x16/assets/.DS_Store", "x")
        self.write("node_modules/a/index.js", "x")
        try:
            (self.folder / "linked.md").symlink_to(self.folder / "brief.md")
        except OSError:
            self.skipTest("Không tạo được liên kết")
        result = vm.create(self.folder)
        files = vm.load(self.folder, 1)["files"]
        self.assertFalse([f for f in files if ".env" in f or "DS_Store" in f or "node_modules" in f or "linked" in f])
        self.assertEqual(result["skipped"], ["linked.md"])

    def test_concurrent_writer(self):
        with vm.locked(self.folder):
            with self.assertRaises(ValueError):
                vm.create(self.folder)

    def test_full_disk_changes_nothing(self):
        vm.create(self.folder)
        self.write("script.md", "mới")
        before = self.tree(())
        with patch.object(vm.shutil, "disk_usage", return_value=shutil._ntuple_diskusage(10, 10, 0)):
            with self.assertRaisesRegex(ValueError, "dung lượng"):
                vm.create(self.folder, kind="full")
        self.assertEqual(before, self.tree(()))

    def test_crash_before_the_index_is_recovered(self):
        vm.create(self.folder)
        self.write("script.md", "mới")
        real = vm.write_json

        def crash(path, value):
            if path.name == "index.json":
                raise OSError
            real(path, value)

        with patch.object(vm, "write_json", crash), self.assertRaises(OSError):
            vm.create(self.folder)
        self.assertEqual([v["id"] for v in vm.history(self.folder)], [1, 2])
        self.write("script.md", "mới hơn")
        self.assertEqual(vm.create(self.folder)["id"], 3)

    def test_damage_is_reported_and_never_restored(self):
        vm.create(self.folder)
        self.write("script.md", "mới")
        stamp = vm.load(self.folder, 1)["files"]["script.md"]
        path = vm.object_path(self.folder, stamp[0])
        path.write_bytes(b"x" * stamp[1])
        self.assertFalse(vm.verify(self.folder)["ok"])
        with self.assertRaisesRegex(ValueError, "hỏng"):
            self.restore(1, "document", "script")
        record = self.folder / "versions/v0001.json"
        record.write_text(record.read_text(encoding="utf-8").replace('"light"', '"full"'), encoding="utf-8")
        self.assertIn("damaged", vm.history(self.folder)[0])

    def test_unsafe_path_in_a_version(self):
        vm.create(self.folder)
        path = self.folder / "versions/v0001.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        data["files"]["../../outside.md"] = data["files"]["brief.md"]
        vm.write_json(path, data)
        listing = vm.index(self.folder)
        listing["versions"]["1"] = fp.sha(path)
        vm.write_json(self.folder / "versions/index.json", listing)
        with self.assertRaises(ValueError):
            vm.load(self.folder, 1)

    def test_prune_respects_locks_and_shared_content(self):
        self.doc("brief", "draft")
        for key in ("research", "script", "storyboard", "review"):
            (self.folder / (key + ".md")).unlink()
        vm.create(self.folder)
        self.write("source.md", "mới")
        vm.create(self.folder)
        with self.assertRaises(ValueError):
            vm.prune(self.folder, [1], "0" * 64)
        self.write("source.md", "mới nữa")
        plan = vm.prune(self.folder, [2])
        self.assertEqual(plan["objects"], 1)
        vm.prune(self.folder, [2], plan["token"])
        self.assertTrue(vm.verify(self.folder)["ok"])
        self.assertEqual(vm.View(self.folder, 1).text("brief.md"), self.text("brief.md"))
        self.assertEqual(vm.create(self.folder)["id"], 3, "không dùng lại số cũ")
        self.doc("brief")
        vm.create(self.folder)
        with self.assertRaisesRegex(ValueError, "đã duyệt"):
            vm.prune(self.folder, [4])
        vm.unlock(self.folder, 4)
        vm.prune(self.folder, [4])

    def test_usage(self):
        vm.create(self.folder, kind="full")
        self.board(extra="style: vibrant\n")
        vm.create(self.folder)
        report = vm.usage(self.folder)
        self.assertGreater(report["saved_by_sharing_bytes"], 0)
        self.assertEqual(report["next_full_version_bytes"], 0)


class Compare(VersionCase):
    def test_scene_text_order_settings_and_media(self):
        self.write("tmp/scenes.json", '[{"dur": 2}, {"dur": 3}]')
        vm.create(self.folder)
        self.lines = {1: "Xin chào", 2: "Lời mới", 3: "Thêm"}
        self.board((2, 1, 3), extra="bgm: assets/audio/a.mp3\n")
        self.write("assets/images/s01.png", "other")
        self.write("tmp/scenes.json", '[{"dur": 2}, {"dur": 3}, {"dur": 1.5}]')
        report = vm.compare(self.folder, 1)
        self.assertEqual(report["scenes"]["added"], ["03"])
        self.assertTrue(report["scenes"]["moved"])
        self.assertEqual(report["scenes"]["edited"], {"02": {"Lời đọc": ['"Câu hai"', '"Lời mới"']}})
        self.assertEqual(report["duration_sec"], [5, 6.5])
        self.assertEqual(report["settings"]["storyboard"]["bgm"], [None, "assets/audio/a.mp3"])
        self.assertIn("assets/images/s01.png", report["files"]["changed"])
        vm.create(self.folder)
        self.assertEqual(vm.compare(self.folder, 2)["scenes"]["edited"], {})
        self.assertEqual(vm.compare(self.folder, 1, 2)["scenes"], report["scenes"])


class Restore(VersionCase):
    def test_document_returns_as_draft(self):
        self.doc("script", body="Bản một")
        self.approve()
        vm.create(self.folder)
        self.doc("script", body="Bản hai")
        result = self.restore(1 if len(vm.history(self.folder)) == 1 else vm.history(self.folder)[-1]["id"], "document", "script.md")
        self.assertIn("Bản một", self.text("script.md"))
        self.assertIn("status: draft", self.text("script.md"))
        self.assertEqual(self.status()["step"], "script")
        self.assertIn("Bản hai", vm.View(self.folder, result["before"]).text("script.md"))
        self.assertGreater(result["version_now"], result["before"])

    def test_restoring_the_same_content_does_nothing(self):
        vm.create(self.folder)
        before = self.tree()
        self.assertFalse(self.restore(1, "document", "script")["restored"])
        self.assertFalse(self.restore(1, "all")["restored"])
        self.assertEqual(before, self.tree())

    def test_scene_only(self):
        vm.create(self.folder, kind="full")
        self.lines = {1: "Đổi một", 2: "Đổi hai"}
        self.board()
        for n in (1, 2):
            self.write(f"assets/images/s{n:02}.png", f"new {n}")
        self.restore(1, "scene", "02")
        blocks = vm.scenes(self.text("storyboard.md"))
        self.assertIn("Đổi một", blocks["01"])
        self.assertIn("Câu hai", blocks["02"])
        self.assertTrue(self.text("storyboard.md").endswith("---\n\n## Nguồn\n"))
        self.assertEqual(self.text("assets/images/s01.png"), "new 1")
        self.assertEqual(self.text("assets/images/s02.png"), "image 2")
        self.board((1,))
        with self.assertRaisesRegex(ValueError, "một phía"):
            vm.plan_restore(self.folder, 1, "scene", "02")

    def test_middle_scene_keeps_separator(self):
        vm.create(self.folder)
        self.lines[1] = "Khác"
        self.board()
        self.restore(1, "scene", "01")
        self.assertEqual(self.text("storyboard.md").count("---\n\n## Nguồn"), 1)
        self.assertEqual(list(vm.scenes(self.text("storyboard.md"))), ["01", "02"])

    def test_replaced_image_reopens_assets_without_a_manifest(self):
        self.approve()
        vm.create(self.folder, kind="full")
        number = vm.history(self.folder)[-1]["id"]
        self.write("assets/images/s01.png", "new")
        self.assertEqual(self.status()["progress"]["done"][-1], "layout")
        self.restore(number, "asset", "assets/images/s01.png")
        self.assertEqual(self.text("assets/images/s01.png"), "image 1")
        self.assertEqual(self.status()["progress"]["done"], [])

    def test_restore_with_a_manifest(self):
        with patch.object(reuse, "valid", lambda p: True):
            report = reuse.analysis(self.folder)
            reuse.record(self.folder, report["token"], [k for k, v in report["results"].items()
                         if k.startswith(("doc.", "asset.", "music"))])
            self.approve()
            vm.create(self.folder, kind="full")
            number = vm.history(self.folder)[-1]["id"]
            self.write("assets/images/s01.png", "new")
            self.save()
            self.approve()
            self.restore(number, "asset", "assets/images/s01.png")
            self.assertEqual(self.status()["progress"]["done"], [])

    def test_previous_film(self):
        self.approve()
        vm.create(self.folder, kind="full")
        number = vm.history(self.folder)[-1]["id"]
        self.write("output/final-9x16.mp4", "film two")
        result = self.restore(number, "asset", "output/final-9x16.mp4")
        self.assertEqual(self.text("output/final-9x16.mp4"), "film one")
        self.assertEqual(self.status()["step"], "render")
        self.assertEqual(vm.View(self.folder, result["before"]).text("output/final-9x16.mp4"), "film two")

    def test_missing_media_needs_consent(self):
        vm.create(self.folder)
        self.write("assets/images/s01.png", "new")
        before = self.tree()
        with self.assertRaisesRegex(ValueError, "partial"):
            self.restore(1, "all")
        self.assertEqual(before, self.tree())

    def test_whole_episode_round_trip(self):
        self.doc("script", body="Một")
        vm.create(self.folder, kind="full")
        first = self.tree()
        self.doc("script", body="Hai")
        self.lines[2] = "Khác"
        self.board()
        self.write("assets/images/s02.png", "new")
        self.write("output/final-9x16.mp4", "film two")
        self.write("output/cover-9x16.jpg", "cover")
        self.write("assets/images/extra.png", "keep")
        second = self.tree()
        result = self.restore(1, "all")
        now = self.tree()
        for path in ("assets/images/s02.png", "output/final-9x16.mp4"):
            self.assertEqual(now[path], first[path])
        self.assertNotIn("output/cover-9x16.jpg", now)
        self.assertEqual(now["assets/images/extra.png"], b"keep")
        self.assertIn("status: draft", self.text("script.md"))
        self.assertIn("status: approved", self.text("brief.md"), "tài liệu không đổi giữ quyết định")
        self.restore(result["before"], "all")
        now = self.tree()
        for path, content in second.items():
            if not path.endswith(".md") and path not in (ps.STATE, ps.LOG):
                self.assertEqual(now[path], content, path)
        self.assertIn("Hai", self.text("script.md"))

    def test_history_only_moves_forward(self):
        self.approve()
        vm.create(self.folder, kind="full")
        events = self.text(ps.LOG)
        self.lines[1] = "Khác"
        self.board()
        self.restore(vm.history(self.folder)[-1]["id"], "all")
        self.assertTrue(self.text(ps.LOG).startswith(events))
        self.assertRegex(ps.journal(self.folder)[-1]["note"], r"^Khôi phục toàn tập từ v\d+, bản trước đó là v\d+$")

    def test_failure_rolls_back_every_file(self):
        vm.create(self.folder, kind="full")
        self.lines[1] = "Khác"
        self.board()
        self.write("assets/images/s01.png", "new")
        self.write("output/cover-9x16.jpg", "cover")
        before = {k: v for k, v in self.tree().items() if k not in (ps.STATE, ps.LOG)}
        real = vm.install

        def broken(folder, pairs, keep=True):
            real(folder, [*pairs, (folder / "missing", folder / "assets/images/none.png")], keep)

        with patch.object(vm, "install", broken), self.assertRaises(ValueError):
            self.restore(1, "all")
        self.assertEqual(before, {k: v for k, v in self.tree().items() if k not in (ps.STATE, ps.LOG)})
        self.assertFalse((self.folder / ".state.lock").exists())
        self.assertFalse((self.folder / "tmp/reuse/write.lock").exists())

    def test_stale_preview(self):
        vm.create(self.folder)
        self.doc("script", body="Hai")
        token = vm.plan_restore(self.folder, 1, "document", "script").token()
        self.doc("script", body="Ba")
        with self.assertRaisesRegex(ValueError, "xem trước"):
            vm.restore(self.folder, 1, "document", "script", token)

    def test_exported_episode_is_untouched(self):
        vm.create(self.folder)
        self.board(status="exported")
        with self.assertRaisesRegex(ValueError, "fork"):
            vm.restore(self.folder, 1, "all", None, "x")

    def test_managed_files_are_refused(self):
        self.save("init")
        vm.create(self.folder)
        for name in (ps.STATE, ps.LOG, "brief.md"):
            with self.assertRaises(ValueError):
                vm.plan_restore(self.folder, 1, "asset", name)

    def test_segment_becomes_a_new_version_to_review(self):
        rows = "| 01 | 01 | a | b | c | d |\n| 02 | 02 | a | b | c | d |\n"
        self.doc("brief", extra="segment_review: true", body="# Brief: Hội An")
        path = self.folder / "storyboard.md"
        path.write_text(self.text("storyboard.md") + "## Duyệt phân đoạn\n| Phần | Cảnh |\n" + rows, encoding="utf-8")
        head = "| Phần | Cảnh | Clip | Khổ | Ghi chú | Trạng thái |\n|---|---|---|---|---|---|\n"
        first = "| 01 | x | v1 tmp/segments/01-v1.mp4 | 9:16 bgm:mixed | k | Đã duyệt |\n"
        other = "| 02 | x | v1 tmp/segments/02-v1.mp4 | 9:16 | k | Đã duyệt |\n"
        for name in ("01-v1", "02-v1"):
            self.write(f"tmp/segments/{name}.mp4", name)
        self.write("segments.md", head + first + other + "\n## Điểm cắt\n")
        vm.create(self.folder, kind="full")
        self.write("tmp/segments/01-v2.mp4", "worse")
        self.write("segments.md", head + first + other + first.replace("v1", "v2") + "\n## Điểm cắt\n")
        self.restore(1, "segment", "01")
        ledger = self.text("segments.md")
        self.assertIn("v3 tmp/segments/01-v3.mp4 | 9:16 bgm:mixed", ledger)
        self.assertIn(first, ledger)
        self.assertTrue(ledger.endswith("\n## Điểm cắt\n"))
        self.assertEqual(self.text("tmp/segments/01-v3.mp4"), "01-v1")
        self.assertEqual(self.text("tmp/segments/01-v2.mp4"), "worse")
        self.approve("assets", "voice")
        state = self.status()
        self.assertEqual((state["step"], state["segments"]["version"]), ("segment_review", 3))
        self.assertEqual(state["segments"]["approved"], 1)


class Fork(VersionCase):
    def test_independent_copy_without_approvals(self):
        self.board(extra="slug: hoi-an\nbgm: 06_Projects/hoi-an/assets/audio/a.mp3\n")
        self.approve()
        vm.create(self.folder, kind="full")
        self.board(status="exported", extra="slug: hoi-an\n")
        number = vm.history(self.folder)[-1]["id"]
        before = self.tree(())
        with self.assertRaisesRegex(ValueError, "movie"):
            (self.folder / "assets/refs/movie.mp4").rename(self.folder / "moved")
            vm.fork(self.folder, number, "hoi-an-2")
        (self.folder / "moved").rename(self.folder / "assets/refs/movie.mp4")
        result = vm.fork(self.folder, number, "hoi-an-2")
        self.assertNotIn("warning", result)
        self.assertEqual(before, self.tree(()))
        target = self.folder.parent / "hoi-an-2"
        board = (target / "storyboard.md").read_text(encoding="utf-8")
        self.assertIn("slug: hoi-an-2", board)
        self.assertIn("06_Projects/hoi-an-2/assets", board)
        state = ps.report(target)
        self.assertEqual((state["step"], state["status"], state["progress"]["done"]),
                         ("research", "awaiting_approval", []))
        self.assertFalse((target / "versions").exists())
        self.assertFalse([p for p in self.folder.parent.iterdir() if p.name.startswith(".fork")])
        with self.assertRaises(ValueError):
            vm.fork(self.folder, number, "hoi-an-2")


class Automatic(VersionCase):
    def test_decisions_create_versions(self):
        self.approve("assets")
        self.assertEqual(self.status()["revision"], 1)
        rows = vm.history(self.folder)
        self.assertEqual([r["trigger"] for r in rows], ["approval"])
        self.save("pause")
        self.save("resume")
        self.assertEqual(len(vm.history(self.folder)), 1)
        self.approve("voice")
        self.assertEqual(vm.history(self.folder)[-1]["done"], ["assets", "voice"])

    def test_unapproved_episode_gets_none(self):
        for key in ("research", "brief", "script", "storyboard", "review"):
            (self.folder / (key + ".md")).unlink()
        self.save("init")
        self.doc("research", "draft")
        self.save()
        self.assertEqual(vm.history(self.folder), [])

    def test_failed_checkpoint_keeps_the_decision(self):
        with patch.object(vm, "create", side_effect=OSError("đầy")):
            result = self.save("assets")
        self.assertIn("version_warning", result)
        self.assertEqual(self.status()["progress"]["done"], ["assets"])


if __name__ == "__main__":
    import unittest
    unittest.main()
