"""The preview page: one offline file, safe text, working links and an older version beside the current one."""
import json
import re
from pathlib import Path
import shutil
import unittest
from unittest.mock import patch
from urllib.parse import unquote, urlsplit

import test_video_qa as base
import version_manager as vm
import video_preview
import video_qa as qa


class Preview(base.Episode):
    def data(self):
        page = (self.p / "tmp/qa/preview.html").read_text(encoding="utf-8")
        return page, json.loads(re.search(r"const D = (\{.*\});\n", page)[1])

    def build(self, **options):
        with patch.object(video_preview.ps, "ROOT", self.p.parent):
            return video_preview.build(self.p, **options)

    def test_preview_is_one_offline_file_with_safe_text_and_links(self):
        board = self.p / "storyboard.md"
        board.write_text(board.read_text(encoding="utf-8").replace("Phần 1", "Kết </script><img src=x onerror=alert(1)>"), encoding="utf-8")
        clip = self.p / "assets/đoạn 1 #a?.mp4"
        shutil.copyfile(self.p / "output/final-16x9.mp4", clip)
        (self.p / "segments.md").write_text(f"| 01 | 01 | v1 assets/{clip.name} | nay | | Chờ duyệt |\n", encoding="utf-8")
        qa.check(self.p)
        self.build()
        page, data = self.data()
        self.assertEqual(page.count("</script>"), 1)
        self.assertNotIn("<img src=x", page)
        self.assertNotRegex(page, r"https?://|<link|@import")
        self.assertIn("</script><img", data["scenes"][0]["name"])
        for item in data["films"] + data["clips"]:
            parts = urlsplit(item["src"])
            self.assertTrue((self.p / "tmp/qa" / unquote(parts.path)).resolve().is_file(), item["src"])
        self.assertEqual([f["ratio"] for f in data["films"]], ["16x9", "9x16"])

    def test_running_time_cannot_move_the_controls(self):
        page = Path(video_preview.__file__).with_suffix(".html").read_text(encoding="utf-8")
        controls = re.search(r'<div class="bar">(.*?)</div>', page, re.S)[1]
        self.assertNotIn('id="clock"', controls)
        self.assertNotIn('id="scene"', controls)
        self.assertRegex(page, r"#now\{[^}]*white-space:nowrap[^}]*tabular-nums")
        self.assertRegex(page, r"#play\{min-width:")       # "Phát" and "Dừng" have different widths

    def test_preview_says_when_the_report_is_old_or_missing(self):
        (self.p / "tmp/qa/report.json").unlink()
        self.build()
        self.assertEqual(self.data()[1]["report"]["verdict"], "none")
        qa.check(self.p)
        self.srt(lambda t: t + "\n")
        self.build()
        self.assertEqual(self.data()[1]["report"]["verdict"], "outdated")

    def test_preview_beside_full_and_light_versions(self):
        def replace():
            self.film(self.p, ["16x9"], picture="testsrc=s={s}:r=30:d={d}")

        with patch.object(vm.ps, "ROOT", self.p.parent):
            vm.create(self.p, "nhẹ")
            replace()
            # The unchanged ratio is still on disk with the same content, so it can be shown.
            self.assertEqual(self.build(compare=1)["unavailable"], ["16x9"])
            shutil.copyfile(self.clean / "output/final-16x9.mp4", self.p / "output/final-16x9.mp4")
            vm.create(self.p, "đủ", "full")
            replace()
        self.build(compare=2)
        old = self.data()[1]["old"]
        self.assertEqual([f["ratio"] for f in old["films"]], ["16x9", "9x16"])
        self.assertFalse((self.p / "tmp/qa/preview/v1").exists())
        copied = self.p / "tmp/qa/preview/v2/final-16x9.mp4"
        self.assertEqual(copied.read_bytes(), (self.clean / "output/final-16x9.mp4").read_bytes())


if __name__ == "__main__":
    unittest.main()
