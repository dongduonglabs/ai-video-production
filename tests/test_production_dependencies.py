"""Scene-level invalidation without network or user data."""
from pathlib import Path
import tempfile
import unittest

import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import production_reuse as reuse
import production_dependencies as dep


def board(order=(1, 2, 3), ratios="16x9, 9x16"):
    text = f"---\nstatus: approved\nmethod: A\nformats: [{ratios}]\nbgm: none\nvoice: Linh\n---\n"
    for n in order:
        text += (f'### Cảnh {n:02} — Phần {n}\n- **Lời đọc:** "Xin chào {n}"\n'
                 f'- **Nguồn hình:** \x60assets/images/item{n}.png\x60\n'
                 f'- **Bản 9:16:** dọc {n}\n- **Chuyển động:** pan\n')
    return text + "## Thumbnail\n- **Tiêu đề:** Chào bạn\n"


class Dependencies(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name).resolve()
        self.board = board()
        (self.folder / "storyboard.md").write_text(self.board, encoding="utf-8")
        self.base = self.keys(self.board)

    def keys(self, text):
        nodes = dep.graph(self.folder, text)
        keys = {}
        for key, node in nodes.items():
            keys[key] = reuse.digest([node["input"], [keys[d] for d in node["deps"]]])
        return keys

    def changes(self, text):
        now = self.keys(text)
        return {k for k in set(now) | set(self.base) if now.get(k) != self.base.get(k)}

    def test_line(self):
        changes = self.changes(self.board.replace("Xin chào 2", "Lời mới"))
        self.assertIn("voice.02", changes)
        self.assertIn("timeline", changes)
        self.assertIn("segment.01", self.changes(self.board.replace(
            "## Thumbnail", "## Duyệt phân đoạn\n| 01 | 01–03 |\n## Thumbnail")))
        self.assertNotIn("voice.01", changes)
        self.assertNotIn("image.02", changes)

    def test_subtitle_break_only(self):
        changes = self.changes(self.board.replace("Xin chào 1", "Xin | chào 1"))
        self.assertIn("ass.9x16", changes)
        self.assertNotIn("voice.01", changes)
        self.assertNotIn("joined.16x9", changes)

    def test_portrait_only(self):
        changes = self.changes(self.board.replace("dọc 3", "dọc mới"))
        self.assertIn("final.9x16", changes)
        self.assertNotIn("final.16x9", changes)
        self.assertNotIn("voice.03", changes)

    def test_music(self):
        changes = self.changes(self.board.replace("bgm: none", "bgm: assets/audio/test.wav"))
        self.assertIn("final.16x9", changes)
        self.assertNotIn("joined.16x9", changes)
        self.assertNotIn("srt", changes)

    def test_thumbnail(self):
        self.assertEqual(self.changes(self.board.replace("Chào bạn", "Khác")),
                         {"doc.storyboard", "thumbnail", "cover"})

    def test_move_add_remove(self):
        for order in [(3, 2, 1), (1, 2), (1, 2, 3, 4)]:
            changes = self.changes(board(order))
            self.assertIn("timeline", changes)
            self.assertNotIn("voice.01", changes)

    def test_approval_metadata(self):
        self.assertFalse(self.changes(self.board.replace("status: approved", "status: draft\napproved: today")))

    def test_change_voice(self):
        changes = self.changes(self.board.replace("Linh", "NamMinh"))
        self.assertTrue({"voice.01", "voice.02", "voice.03"} <= changes)
        self.assertNotIn("image.01", changes)

    def test_bad_ranges(self):
        with self.assertRaises(ValueError):
            self.keys(self.board + "## Duyệt phân đoạn\n| 01 | 01–02 |\n")

    def test_shared_image(self):
        text = self.board.replace("item2", "item1")
        nodes = dep.graph(self.folder, text)
        self.assertEqual(nodes["image.01"]["deps"], nodes["image.02"]["deps"])
        self.assertNotEqual(nodes["image.03"]["deps"], nodes["image.02"]["deps"])

    def test_new_aspect_does_not_invalidate_existing(self):
        changes = self.changes(board(ratios="16x9"))
        self.assertNotIn("joined.16x9", changes)
        self.assertIn("joined.9x16", changes)
