"""Mẫu Địa danh: bản đồ hành trình không series và lựa chọn mẫu. Chạy bằng python3 -m unittest discover -s tests."""
from pathlib import Path
import re
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import hf_kit as kit
import hf_map as maps
import profile_manager


def label(html):
    """Vị trí tâm, cỡ chữ và tên của nhãn điểm đến."""
    box = re.search(r'left:([\d.]+)px;top:[\d.]+px;justify-content:([\w-]+);z-index:30"><div class="kt"[^>]*font-size:(\d+)px[^>]*>([^<]+)', html)
    return float(box[1]), box[2], int(box[3]), box[4]


class Journey(unittest.TestCase):
    def test_vehicle_never_drives_over_the_sea(self):
        for island in maps.OFFSHORE:
            self.assertEqual(maps.pick_vehicle(maps.pick_origin(island), island), "plane", island)
            self.assertIn(island, maps._data()["places"])
        self.assertEqual(maps.pick_vehicle("ha-noi", "ninh-binh"), "car")
        self.assertEqual(maps.pick_vehicle("ha-noi", "da-nang"), "plane")

    def test_destination_at_the_start_only_pins_and_zooms(self):
        for aspect in "hv":
            for hub in maps.HUBS:
                html, js, cues = maps.map_journey(kit.O(aspect), "s02", hub)
                self.assertEqual((cues["vehicle"], cues["km"]), ("local", 0))
                for part in ("veh", "route", "pa", "la"):
                    self.assertFalse(f'id="s02-{part}"' in html or f'"#s02-{part}"' in js, part)
                self.assertTrue('id="s02-pb"' in html)
                self.assertGreater(cues["zoomed"] - cues["arrive"], 2)     # đủ lâu để đọc nhãn biển đảo

    def test_every_map_names_the_islands_and_the_sea(self):
        for aspect in "hv":
            html, js, _ = maps.map_journey(kit.O(aspect), "s02", "da-nang")
            for name in ("QĐ. Hoàng Sa", "QĐ. Trường Sa", "Biển Đông", "Đà Nẵng", "Hà Nội"):
                self.assertTrue(name in html, name)
            self.assertFalse("JOURNEY" in html + js)

    def test_labels_stay_inside_the_frame(self):
        for aspect, lo, hi in (("h", 1920 * .04, 1920 * .96), ("v", 120, 888)):
            for name in maps._data()["places"]:
                html = maps.map_journey(kit.O(aspect), "s02", name)[0]
                x, side, size, text = label(html)
                width = len(text) * size * .62 + 1.7 * size
                left = x - width if side == "flex-end" else x - width / 2
                self.assertIn(side, ("flex-end", "center"))
                self.assertGreaterEqual(left, lo - 1, (aspect, name))
                self.assertLessEqual(left + width, hi + 1, (aspect, name))
        self.assertTrue(">TP.HCM<" in maps.map_journey(kit.O("v"), "s02", "con-dao")[0])

    def test_label_never_hides_the_start(self):
        """Điểm đến gần nơi đi: nhãn đặt trên ghim sẽ che mất Hà Nội, phải đặt dưới."""
        for aspect in "hv":
            o = kit.O(aspect)
            for name in maps._data()["places"]:
                html, js, cues = maps.map_journey(o, "s02", name)
                if cues["vehicle"] == "local":
                    continue
                x, side, size, text = label(html)
                y = float(re.search(r'top:([\d.]+)px;justify-content:[\w-]+;z-index:30"><div class="kt"', html)[1])
                fx, fy = map(float, re.search(r'id="s02-pa" transform="translate\(([\d.]+) ([\d.]+)\)', html).groups())
                cx, cy, zoom = map(float, re.search(r'"#s02-cam",\{x:([-\d.]+),y:([-\d.]+),scale:([\d.]+)', js).groups())
                width = len(text) * size * .62 + 1.7 * size
                left = x - width if side == "flex-end" else x - width / 2
                px, py = cx + zoom * fx, cy + zoom * fy
                self.assertFalse(left < px < left + width and abs(py - y) < size, (aspect, name))
                if aspect == "v" and y + size > 840:
                    self.assertLessEqual(left + width, 781, name)        # tránh cột nút của TikTok

    def test_short_narration_warns_before_the_name_is_cut(self):
        import contextlib, io, os
        scene = {"i": 2, "start": 0, "se": 3.5, "words": [], "text": "", "breaks": "", "caption": ""}
        here = os.getcwd()
        with tempfile.TemporaryDirectory() as folder:
            os.chdir(folder)
            try:
                for dur, warned in ((4.3, True), (5.6, False)):
                    said = io.StringIO()
                    with patch.object(kit, "SC", [dict(scene, dur=dur)]), patch.object(kit, "_stage_voice"), \
                            contextlib.redirect_stdout(said):
                        kit.build("v", [lambda o, s: maps.map_journey(o, "s02", "ninh-binh")])
                    self.assertEqual("tails" in said.getvalue(), warned, said.getvalue())
            finally:
                os.chdir(here)


class Choice(unittest.TestCase):
    def test_place_is_offered_apart_from_the_series(self):
        for path in ("README.md", "docs/user-guide.md"):
            text = (ROOT / path).read_text(encoding="utf-8")
            place = re.search(r"\*\*\[Địa danh\]\(\S*templates/place\.md\)\*\*", text)
            self.assertTrue(place, path)
            for name, form in profile_manager.HOSTED.values():
                if form == "place" and f"**[{name}" in text:
                    self.assertLess(place.start(), text.index(f"**[{name}"), path)
        self.assertTrue((ROOT / "docs/templates/place.md").is_file())

    def test_a_series_channel_can_still_make_a_plain_place_film(self):
        with patch.multiple(profile_manager, HOSTED={"bong-di-cho": ("Bông Đi Chợ", "place")},
                            SERIES={**profile_manager.SERIES, "bong-di-cho": ("Bông Đi Chợ", "place")}):
            channel = {"version": 1, "template": "bong-di-cho", "character": "bong"}
            film = profile_manager.merged(channel, {"template": "none", "format": "place"})
            self.assertEqual((film["template"], film["format"], film.get("character")), ("none", "place", None))
            kept = profile_manager.merged(channel, {})
            self.assertEqual((kept["template"], kept["format"], kept["method"]), ("bong-di-cho", "place", "C"))
        with self.assertRaisesRegex(ValueError, "series-<mã>.md"):
            profile_manager.merged(channel, {})

    def test_a_series_is_read_from_its_own_file(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(profile_manager, "ROOT", Path(folder)):
            formats = Path(folder, "04_Templates/Formats")
            formats.mkdir(parents=True)
            head = "---\ntemplate: bong-di-cho\nname: Bông Đi Chợ\nformat: place\n---\n\n# Series\n"
            (formats / "series-bong-di-cho.md").write_text(head, encoding="utf-8")
            (formats / "series-ten-khac.md").write_text(head, encoding="utf-8")
            (formats / "series-thieu.md").write_text("# Chưa có phần đầu\n", encoding="utf-8")
            self.assertEqual(profile_manager.series(), {"bong-di-cho": ("Bông Đi Chợ", "place")})

    def test_shared_rules_name_no_series(self):
        """Quy tắc của một series chỉ nằm trong tệp của series đó."""
        shared = [ROOT / "CLAUDE.md", *(ROOT / ".claude/skills").glob("video-*/**/*.md"), *(ROOT / "04_Templates/Formats").glob("format-*.md")]
        self.assertGreater(len(shared), 15)
        for path in shared:
            text = path.read_text(encoding="utf-8")
            for code, (name, _) in profile_manager.HOSTED.items():
                self.assertFalse(code in text or name in text, (path.name, name))


if __name__ == "__main__":
    unittest.main()
