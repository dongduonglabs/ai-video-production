import json
from test_workflow import Workspace, ps, wm


class WorkflowIntegration(Workspace):
    def test_joint_and_separate(self):
        self.plan()
        self.doc("script", "draft")
        self.doc("storyboard", "draft")
        self.freeze("standard")
        self.assertEqual(ps.report(self.folder)["step"], "plan_review")
        self.freeze("guided")
        self.assertEqual(ps.report(self.folder)["step"], "script")
        self.doc("script")
        self.assertEqual(ps.report(self.folder)["step"], "storyboard")
        with self.assertRaises(ValueError):
            ps.change(self.folder, "assets")

    def test_preview_is_read_only(self):
        self.doc("script", "draft")
        before = list(self.folder.iterdir())
        preview = self.cli("preview", "demo")
        self.assertEqual(preview["candidates"]["script"], ["script.md"])
        self.assertEqual(list(self.folder.iterdir()), before)

    def test_approval_and_concurrent_proposal(self):
        self.doc("brief", "draft")
        first = self.cli("prepare", "demo", "--workflow", "guided")
        self.cli("snapshot", "demo", "--confirm", "--token", first["token"], fail=True)
        self.cli("prepare", "demo", "--workflow", "standard", fail=True)
        second = self.cli("prepare", "demo", "--workflow", "standard", "--token", first["token"])
        self.doc("brief")
        self.cli("snapshot", "demo", "--token", second["token"], fail=True)
        self.cli("snapshot", "demo", "--token", first["token"], "--confirm", fail=True)
        self.assertTrue(ps.report(self.folder)["blockers"])
        self.cli("snapshot", "demo", "--token", second["token"], "--confirm")
        self.assertEqual(ps.report(self.folder)["workflow"], "standard")

    def test_voice_review_and_resume(self):
        self.plan()
        self.freeze("detailed")
        result = self.advance("assets", "images", "voice")
        self.assertEqual(result["step"], "voice_review")
        with self.assertRaises(ValueError):
            ps.change(self.folder, "assembly")
        ps.change(self.folder, "pause")
        resumed = self.cli("resume", "demo", tool="project_state")
        self.assertEqual(resumed["step"], "voice_review")
        self.assertEqual(self.advance("voice_review")["step"], "composite")
        self.assertEqual(self.advance("composite")["step"], "segment")

    def test_assembly_preview_without_segments(self):
        self.plan()
        self.freeze("streamlined")
        state = self.advance("assets", "voice", "assembly")
        self.assertEqual(state["step"], "preview")
        with self.assertRaises(ValueError):
            ps.change(self.folder, "layout")
        self.assertEqual(self.advance("preview")["step"], "layout")

    def test_provided_not_verified(self):
        self.plan()
        (self.folder / "recording.mp3").write_bytes(b"audio")
        self.freeze("standard", {"voice": {"path": "recording.mp3"}})
        result = self.advance("assets")
        self.assertEqual(result["status"], "awaiting_input")
        with self.assertRaises(ValueError):
            ps.change(self.folder, "voice")
        self.assertIn("giọng", self.cli(str(self.folder), tool="make_vo", fail=True))

    def test_verified_voice_and_missing_file(self):
        self.plan()
        audio = self.folder / "recording.wav"
        audio.write_bytes(b"voice")
        self.freeze("detailed", {"voice": {"path": "recording.wav", "status": "verified"}})
        self.assertEqual(self.advance("assets", "images")["step"], "voice_review")
        self.assertIn("giọng", self.cli(str(self.folder), tool="make_vo", fail=True))
        audio.unlink()
        self.assertEqual(ps.report(self.folder)["status"], "blocked")

    def test_no_voice(self):
        self.plan()
        self.freeze("detailed", {"voice": {"status": "not_required"}})
        self.assertEqual(self.advance("assets", "images")["step"], "composite")

    def test_change_preserves_approved_clips_and_previous_workflow(self):
        self.plan()
        first = self.freeze("standard")
        (self.folder / "a.mp4").write_bytes(b"clip")
        book = self.doc("segments", body="| Phần | Cảnh |\n| 01 | 1 | v1 a.mp4 | 9:16 | x | Đã duyệt |")
        original = book.read_bytes()
        state = self.advance("assets", "voice")
        self.assertEqual(state["segments"]["approved"], 1)
        proposal = self.cli("apply", "demo", "streamlined")
        self.assertIn("approvals.segments", proposal["changes"])
        self.assertEqual(ps.report(self.folder)["workflow"], "standard")
        self.cli("snapshot", "demo", "--confirm", "--token", proposal["token"])
        self.assertEqual(json.loads((self.folder / "workflow.snapshot.v1.json").read_bytes()), first)
        self.assertEqual(book.read_bytes(), original)
        with self.assertRaises(ValueError):
            ps.change(self.folder, "assembly", expected=state["token"])
        saved = ps.change(self.folder, "save")
        self.assertEqual(saved["step"], "assembly")
        self.assertEqual(ps.journal(self.folder)[-1]["workflow_revision"], 2)

    def test_deleting_source_preset_has_no_effect(self):
        self.plan()
        preset = self.cli("duplicate", "streamlined", "temporary")
        self.freeze("temporary")
        self.cli("delete", "temporary", "--confirm", "--token", preset["token"])
        state = self.cli("resume", "demo", tool="project_state")
        self.assertEqual(state["workflow"], "temporary")
        self.assertEqual(state["step"], "assets")
        update = self.cli("apply", "demo", "current", "--values", '{"approvals":{"voice":true}}')
        self.assertIn("voice_review", update["steps"])

    def test_profile_and_episode_override(self):
        self.plan()
        self.profile("create", "one", "--values", '{"workflow":"detailed"}')
        self.profile("use", "one")
        self.profile("prepare", "demo", "--values", '{"workflow":"streamlined"}')
        self.profile("snapshot", "demo")
        self.freeze("streamlined")
        self.assertFalse(self.profile("episode", "demo")["storyboard"]["segment_review"])
        self.assertEqual(self.profile("show")["settings"]["workflow"], "detailed")

    def test_legacy_and_conflict(self):
        self.plan()
        self.doc("brief", extra="segment_review: false")
        self.assertEqual(ps.report(self.folder)["step"], "assets")
        self.assertNotIn("workflow", ps.report(self.folder))
        with self.assertRaises(ValueError):
            self.freeze("detailed")
        self.assertFalse((self.folder / wm.SNAPSHOT).exists())

    def test_exported_and_untrusted(self):
        self.plan()
        self.doc("storyboard", "exported")
        with self.assertRaises(ValueError):
            self.freeze("standard")
        self.doc("storyboard")
        data = self.freeze("streamlined")
        data["workflow"]["approvals"]["skip_layout"] = True
        (self.folder / wm.SNAPSHOT).write_text(json.dumps(data))
        self.assertEqual(ps.report(self.folder)["status"], "blocked")
