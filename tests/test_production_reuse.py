import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import unittest
from unittest.mock import patch

from test_project_state import Episode
import production_reuse as reuse
import production_fingerprints as fp


class Reuse(Episode):
    def setUp(self):
        super().setUp()
        self.plan()
        self.file = self.write("assets/images/source.txt", "one")
        self.doc("storyboard", extra="formats: [9x16]", body="Nguồn \x60assets/images/source.txt\x60")
        self.asset = next(k for k, v in reuse.dep.graph(self.folder).items()
                          if "assets/images/source.txt" in v["files"])

    def register(self, *keys):
        return reuse.record(self.folder, reuse.analysis(self.folder)["token"], list(keys))

    def test_read_only_legacy(self):
        before = set(self.folder.rglob("*"))
        report = reuse.analysis(self.folder)
        self.assertEqual(before, set(self.folder.rglob("*")))
        self.assertEqual(report["results"][self.asset]["status"], "untracked")

    def test_replace_and_delete(self):
        self.register(self.asset)
        self.file.write_text("two")
        self.assertEqual(reuse.analysis(self.folder)["results"][self.asset]["status"], "needs_review")
        self.file.unlink()
        self.assertEqual(reuse.analysis(self.folder)["results"][self.asset]["status"], "missing")
        with self.assertRaises(ValueError):
            self.register(self.asset)

    def test_stale_preview(self):
        first = reuse.analysis(self.folder)
        self.file.write_text("other")
        with self.assertRaises(ValueError):
            reuse.record(self.folder, first["token"], [self.asset])

    def test_conflict(self):
        with fp.workspace(self.folder):
            with self.assertRaises(ValueError):
                self.register(self.asset)

    @unittest.skipIf(os.name == "nt", "Windows ends a stopped process at once")
    def test_stopped_run_releases_episode(self):
        code = ("import sys, time; from pathlib import Path; sys.path.insert(0, sys.argv[1]); import production_fingerprints as fp\n"
                "with fp.workspace(Path(sys.argv[2])) as temp:\n (temp / 'part.mp4').write_text('x'); print('ready', flush=True)\n"
                " for _ in range(600): time.sleep(.05)")  # short naps: one long sleep can miss a signal that lands just before it
        for number in (signal.SIGTERM, signal.SIGHUP):
            with subprocess.Popen([sys.executable, "-B", "-c", code, str(Path(fp.__file__).parent), str(self.folder)],
                                  stdout=subprocess.PIPE, text=True) as run:
                self.assertEqual(run.stdout.readline().strip(), "ready")
                self.assertTrue((self.folder / "tmp/reuse/write.lock").is_dir())
                run.send_signal(number)
                self.assertEqual(run.wait(10), 128 + number)
            self.assertFalse((self.folder / "tmp/reuse/write.lock").exists())
            self.assertEqual(list((self.folder / "tmp/reuse/staging").iterdir()), [])
        with fp.workspace(self.folder):         # the next run starts as usual
            pass
        self.assertEqual(signal.getsignal(signal.SIGTERM), signal.SIG_DFL)

    def test_checked_media_is_remembered_by_content(self):
        clips = [self.write(f"tmp/{name}.mp4", text) for name, text in
                 (("a", "one"), ("b", "two"), ("copy", "one"), ("bad", "broken"))]
        seen = []

        def decode(path, kind):
            seen.append(path.name)
            if path.read_text() == "broken":
                raise ValueError("Không đọc được media.")
            return 2.0

        with patch.object(fp, "ROOT", self.root), patch.object(fp, "decode", decode), \
                patch.object(fp, "_checked", {"items": None, "new": False}):
            fp.check_all([clips[0], clips[1], clips[3], clips[0]])
            self.assertEqual(sorted(seen), ["a.mp4", "b.mp4", "bad.mp4"])
            self.assertTrue(fp.valid(clips[2]))             # same content under another name
            fp._keep()
            fp._checked.update(items=None, new=False)       # a later run
            self.assertTrue(fp.valid(clips[0]))
            self.assertEqual(len(seen), 3)
            self.assertFalse(fp.valid(clips[3]))            # a failure is never remembered
            clips[0].write_text("changed")
            self.assertTrue(fp.valid(clips[0]))
            self.assertEqual(seen[3:], ["bad.mp4", "a.mp4"])
            (self.root / fp.CHECKED).write_text("{")        # a damaged list only costs time
            fp._checked.update(items=None, new=False)
            self.assertTrue(fp.valid(clips[1]))

    def test_rebuild_keeps_old_manifest(self):
        self.write(reuse.MANIFEST, "{")
        with self.assertRaises(ValueError):
            reuse.analysis(self.folder)
        token = reuse.analysis(self.folder, rebuild=True)["token"]
        reuse.record(self.folder, token, [self.asset], rebuild=True)
        self.assertEqual(next((self.folder / "tmp/reuse").glob("*.bak")).read_bytes(), b"{")

    def test_paths(self):
        for name in ("../secret", "C:/test", ".env", "/tmp/test", "tmp/../other"):
            with self.assertRaises(ValueError):
                fp.inside(self.folder, name)
        try:
            (self.folder / "linked").symlink_to(self.root)
        except OSError:
            self.skipTest("Không tạo được liên kết")
        with self.assertRaises(ValueError):
            fp.inside(self.folder, "linked/data")

    def test_corrupt_file(self):
        self.write("tmp/joined-9x16.mp4", "truncated")
        self.assertEqual(reuse.analysis(self.folder)["results"]["joined.9x16"]["status"], "corrupt")

    def test_move(self):
        self.register(self.asset)
        target = self.root / "Bản sao" / "hoi-an"
        shutil.copytree(self.folder, target)
        self.assertEqual(reuse.analysis(target)["results"][self.asset]["status"], "valid")

    def test_rollback(self):
        original = self.file.read_bytes()
        with fp.workspace(self.folder) as temp:
            new = temp / "file"
            new.write_bytes(b"new")
            with self.assertRaises(ValueError):
                fp.install(self.folder, [(new, self.file), (temp / "missing", self.folder / "dest")])
        self.assertEqual(self.file.read_bytes(), original)

    def test_timing(self):
        for points in ([], [[0, -1, "a"]], [[0, 3, "x"]], [[1, .2, "a"], [.1, .2, "b"]]):
            self.assertFalse(fp.timing(points, 2))
        self.assertTrue(fp.timing([[0, .2, "a"]], 2))

    def test_metadata_keeps_gates(self):
        self.register("doc.storyboard", "music")
        for step in ("assets", "voice", "assembly"):
            self.save(step)
        path = self.folder / "storyboard.md"
        path.write_text(path.read_text(encoding="utf-8").replace("status:", "approved: today\nstatus:"), encoding="utf-8")
        self.assertEqual(self.status()["step"], "layout")

    def test_music_reopens_assembly(self):
        self.register("doc.storyboard", "music")
        for step in ("assets", "voice", "assembly", "layout"):
            self.save(step)
        path = self.folder / "storyboard.md"
        path.write_text(path.read_text(encoding="utf-8").replace("formats:", "bgm_volume: 0.3\nformats:"), encoding="utf-8")
        self.assertEqual(self.status()["step"], "assembly")
        self.assertIn("voice", self.status()["progress"]["done"])

    def test_missing_manifest(self):
        self.register(self.asset)
        self.save()
        (self.folder / reuse.MANIFEST).unlink()
        self.assertEqual(self.status()["status"], "blocked")

    def test_partial_manifest_cannot_preserve_untracked_approvals(self):
        self.register(self.asset)
        for step in ("assets", "voice", "assembly", "layout"):
            self.save(step)
        self.doc("script", body="Lời đọc đã thay đổi")
        self.assertEqual(self.status()["step"], "assets")

    def test_proposed_storyboard_does_not_change_episode(self):
        self.register("doc.storyboard", "music")
        before = {f: f.read_bytes() for f in self.folder.rglob("*") if f.is_file()}
        proposed = (self.folder / "storyboard.md").read_text(encoding="utf-8").replace(
            "formats:", "bgm_volume: 0.5\nformats:")
        plan = reuse.analysis(self.folder, board=proposed)
        self.assertIn("music", plan["actions"])
        self.assertEqual(before, {f: f.read_bytes() for f in self.folder.rglob("*") if f.is_file()})
