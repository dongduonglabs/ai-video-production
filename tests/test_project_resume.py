from test_project_state import Episode


class ResumeTests(Episode):
    def test_individual_approvals(self):
        self.plan()
        for key in ("research", "brief", "script", "storyboard", "review"):
            self.doc(key, "draft", "verdict: pass")
            result = self.save("resume")
            self.assertEqual((result["step"], result["status"]), (key, "awaiting_approval"))
            with self.assertRaises(ValueError):
                self.save("assets")
            self.doc(key, extra="verdict: pass")
        self.assertEqual(self.status()["step"], "assets")

    def test_fail_and_revision(self):
        self.plan()
        self.doc("review", extra="verdict: fail")
        self.assertEqual(self.save("resume")["status"], "changes_requested")
        self.doc("script", "draft")
        self.assertEqual(self.status()["step"], "script")

    def test_skip_only_with_evidence(self):
        self.doc("brief", body="Không nghiên cứu: truyện hư cấu")
        self.assertEqual(self.status()["step"], "script")
        self.doc("brief")
        self.assertEqual(self.status()["step"], "research")

    def test_older_approved_episode_needs_no_research_note(self):
        self.plan()
        (self.folder / "research.md").unlink()
        self.assertEqual(self.status()["step"], "assets")
        self.doc("script", "draft")
        self.assertEqual(self.status()["step"], "research")

    def ledger(self, count, extra=""):
        rows = "| Phần | Cảnh | Clip | Khổ | Vùng | Kết quả |\n"
        for i in range(1, count + 1):
            self.write(f"tmp/{i}.mp4", "clip")
            rows += f"| {i:02} | a | v1 tmp/{i}.mp4 | 9:16 | x | Đã duyệt; hôm nay |\n"
        self.write("segments.md", rows + extra)

    def test_current_version_and_missing_file(self):
        self.plan(True, True)
        self.save("assets")
        with self.assertRaises(ValueError):
            self.save("voice")
        self.save("images")
        self.save("voice")
        self.ledger(3)
        self.assertEqual(self.save("resume")["segments"]["current"], "04")
        self.ledger(4, "| 04 | a | v2 | 9:16 | Đã duyệt vùng sửa | Cần sửa |\n")
        self.assertEqual(self.status()["status"], "changes_requested")
        self.write("tmp/fix.mp4", "clip")
        self.ledger(4, "| 04 | a | v2 tmp/fix.mp4 | 9:16 | Đã duyệt vùng sửa | Chờ duyệt |\n")
        state = self.save("resume")
        self.assertEqual(state["step"], "segment_review")
        self.assertEqual(state["segments"]["version"], 2)
        self.assertEqual(state["segments"]["approved"], 3)
        (self.folder / "tmp/2.mp4").unlink()
        self.assertEqual(self.status()["status"], "blocked")

    def test_bad_clip_path(self):
        self.plan(True)
        self.ledger(0, "| 01 | a | v1 ../private.mp4 | 9:16 | x | Đã duyệt |\n")
        self.assertEqual(self.status()["status"], "blocked")

    def test_preview_invalidated_on_revision(self):
        self.plan(True)
        self.ledger(7)
        for gate in ("assets", "voice", "assembly", "preview", "layout"):
            self.save(gate)
        self.ledger(7, "| 03 | a | v2 | x | x | Cần sửa |\n")
        self.assertEqual(self.save()["step"], "segment")
        self.ledger(7)
        self.assertEqual(self.status()["step"], "assembly")

    def render(self):
        self.plan()
        for gate in ("assets", "voice", "assembly", "layout"):
            self.save(gate)
        with self.assertRaises(ValueError):
            self.save("render")
        for name in ("final-9x16.mp4", "subtitles.srt", "cover-9x16.jpg"):
            self.write("output/" + name, "video")
        self.assertEqual(self.status()["step"], "render")
        result = self.save("render")
        self.assertEqual((result["step"], result["status"]), ("final", "awaiting_approval"))

    def test_final_and_export(self):
        self.render()
        self.assertEqual(self.save("final")["status"], "completed")
        path = self.folder / "storyboard.md"
        path.write_text(path.read_text(encoding="utf-8").replace("approved", "exported"), encoding="utf-8")
        self.assertEqual(self.status()["status"], "blocked")
        for dest in ("Vertical_9x16/hoi-an_9x16.mp4", "Vertical_9x16/hoi-an_cover.jpg",
                     "Horizontal_16x9/hoi-an.srt"):
            self.write("../../07_Exports/" + dest, "video")
        self.assertEqual(self.save()["status"], "exported")

    def test_render_changed_after_approval(self):
        self.render()
        self.save("final")
        self.write("output/final-9x16.mp4", "changed")
        self.assertEqual(self.status()["status"], "blocked")
        self.assertNotEqual(self.save("reopen")["status"], "completed")

    def test_approval_never_inferred_from_files(self):
        self.plan()
        self.write("output/final-9x16.mp4", "partial")
        self.assertEqual(self.save("resume")["step"], "assets")
        with self.assertRaises(ValueError):
            self.save("final")

    def test_conflict_and_old_host(self):
        self.plan()
        self.doc("brief", extra="host: nguoi-dan-cu")
        self.assertEqual(self.status()["step"], "assets")
        self.doc("review", extra="verdict: pass\nhost: nguoi-dan-moi")
        self.assertTrue(self.status()["blockers"])


    def test_output_review_is_separate(self):
        self.render()
        self.doc("review-output", "draft", "verdict: pass")
        self.assertEqual(self.status()["step"], "review_output")
        with self.assertRaises(ValueError):
            self.save("final")
        self.doc("review-output", extra="verdict: fail")
        self.assertEqual(self.status()["status"], "changes_requested")
        self.doc("review-output", extra="verdict: pass")
        self.assertEqual(self.status()["step"], "final")

    def test_no_export_from_initial_state(self):
        self.save("init")
        self.plan()
        self.doc("storyboard", "exported")
        self.assertIn("duyệt bản cuối", self.status()["blockers"][0])

    def test_rejected_ambiguous_layouts(self):
        self.plan()
        self.doc("storyboard", extra="formats: [9x16, unknown]")
        self.assertEqual(self.status()["status"], "blocked")

    def test_changed_layout_and_partial_files(self):
        self.render()
        self.doc("storyboard", extra="formats: [16x9, 9x16]")
        self.assertEqual(self.save()["step"], "assets")
        for gate in ("assets", "voice", "assembly", "layout"):
            self.save(gate)
        with self.assertRaises(ValueError):
            self.save("render")
        self.write("output/final-16x9.mp4", "horizontal")
        self.write("output/thumbnail-16x9.jpg", "image")
        self.assertEqual(self.save("render")["step"], "final")
