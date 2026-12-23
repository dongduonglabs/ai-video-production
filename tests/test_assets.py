"""Search, usage, promotion and the local trash on a temporary library."""
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import unittest
from unittest.mock import patch
import zlib

from test_project_state import Episode, ROOT
import asset_manager as am
import production_dependencies as dep
import production_fingerprints as fp
import profile_manager as pm
import version_manager as vm

CREDITS = ("# Nguồn\n\nGhi chú của người dùng.\n\n| File | Nguồn (link) | Tác giả | Giấy phép | Cần ghi công? | Ngày thêm |\n"
           "|---|---|---|---|---|---|\n| 02_Assets/Props/lantern.png | Tự vẽ | An | CC0 | Không | 2026-01-01 |\n"
           "| 02_Assets/Props/gone.png | Web | B | CC BY | Có | 2026-01-01 |\n\nCuối tệp.\n")
RIGHTS = dict(source="Tự chụp", author="An", license="Của tôi", credit_required=False)


def png(color=1, size=8):
    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    rows = b"".join(b"\0" + bytes([color, 90, 40]) * size for _ in range(size))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b""))


class Library(Episode):
    def setUp(self):
        super().setUp()
        for module in (am, dep, pm):
            change = patch.object(module, "ROOT", self.root)
            change.start()
            self.addCleanup(change.stop)
        self.put("config/asset.schema.json", (ROOT / "config/asset.schema.json").read_bytes())
        self.put(am.CREDITS, CREDITS)
        self.lantern = self.put("02_Assets/Props/lantern.png", png(1))
        self.put("02_Assets/Characters/dog/character.md", "# Chó\n\n`dog-happy`\n")
        self.put("02_Assets/Characters/dog/sheet.png", png(2))
        self.put("02_Assets/Characters/dog/dog-happy.png", png(3))
        self.photo = self.put("06_Projects/hoi-an/assets/images/s01.png", png(4))
        self.put("06_Projects/hoi-an/assets/images/spare.png", png(5))
        self.board()

    def put(self, name, data):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data.encode() if isinstance(data, str) else data)
        return path

    def board(self, first="", second="", extra=""):
        self.doc("storyboard", extra="formats: [9x16]\nmethod: C\n" + extra, body=(
            '## Duyệt phân đoạn\n| Phần | Cảnh |\n|---|---|\n| 01 | 01–02 |\n\n'
            f'### Cảnh 01 — Mở\n- **Lời đọc:** "Xin chào"\n{first}\n\n### Cảnh 02 — Hết\n- **Lời đọc:** "Hết"\n{second}\n'))

    def usage(self, path):
        return am.Usage(am.files()[0]).report(path)

    def tree(self):
        return {p.relative_to(self.root).as_posix(): p.read_bytes() for p in self.root.rglob("*")
                if p.is_file() and p.name != "cache.json"}


class Search(Library):
    def names(self, *args, **filters):
        return [Path(i["path"]).name for i in am.search(am.catalog(), *args, **filters)]

    def test_vietnamese_with_and_without_marks(self):
        am.set_meta("02_Assets/Props/lantern.png", {"name": "Đèn lồng đỏ", "tags": ["phố cổ"]})
        for query in ("đèn lồng", "den long", "ĐÈN", "pho co", "lantern", unic("đèn lồng")):
            with self.subTest(query=query):
                self.assertEqual(self.names(query), ["lantern.png"])
        self.assertEqual(self.names("đèn xanh"), [])

    def test_exact_marks_come_first(self):
        am.set_meta("02_Assets/Props/lantern.png", {"name": "Biến thể"})
        am.set_meta("06_Projects/hoi-an/assets/images/spare.png", {"name": "Biển xanh"})
        self.assertEqual(self.names("biển"), ["spare.png", "lantern.png"])

    def test_filters(self):
        self.assertEqual(self.names(type="character"), ["dog-happy.png", "sheet.png"])
        self.assertEqual(self.names(episode="hoi-an"), ["s01.png", "spare.png"])
        self.assertEqual(self.names(license="cc0"), ["lantern.png"])
        self.assertNotIn("lantern.png", self.names(license="chưa rõ"))
        self.assertEqual(self.names("anh", scope="shared", character="dog"), [])

    def test_unknown_values_are_reported_not_guessed(self):
        item = am.catalog()["06_Projects/hoi-an/assets/images/s01.png"]
        self.assertEqual(item["unknown"], ["description", "source", "author", "license", "credit_required"])
        self.assertEqual((item["type"], len(item["sha256"])), ("image", 64))

    def test_cache_follows_a_changed_file(self):
        first = am.catalog()["02_Assets/Props/lantern.png"]["sha256"]
        with patch.object(am, "sha", side_effect=AssertionError("Không đọc lại tệp cũ")):
            am.catalog()
        self.lantern.write_bytes(png(9, 9))
        self.assertNotEqual(am.catalog()["02_Assets/Props/lantern.png"]["sha256"], first)
        am.catalog(["02_Assets/Props/lantern.png"])
        self.assertGreater(len(pm.read_json(self.root / am.CACHE)["files"]), 1)

    def test_damaged_metadata_is_kept(self):
        am.set_meta("02_Assets/Props/lantern.png", {"name": "Đèn"})
        for text in ("{", '{"version": 1, "assets": {"a": {"extra": 1}}}', '{"version": 2, "assets": {}}'):
            self.put(am.LIBRARY, text)
            with self.subTest(text=text), self.assertRaises(ValueError):
                am.set_meta("02_Assets/Props/lantern.png", {"name": "Mới"})
            self.assertEqual((self.root / am.LIBRARY).read_text(), text)
        self.put(am.CACHE, "{")
        (self.root / am.LIBRARY).unlink()
        self.assertIn("02_Assets/Props/lantern.png", am.catalog())

    def test_metadata_rules(self):
        path = "02_Assets/Props/lantern.png"
        with self.assertRaisesRegex(ValueError, "CREDITS"):
            am.set_meta(path, {"license": "CC BY"})
        with self.assertRaises(ValueError):
            am.set_meta(path, {"description": "api_key=abc"})
        with self.assertRaises(ValueError):
            am.set_meta("../x.png", {"name": "x"})
        am.set_meta(path, {"name": "Đèn", "description": "Treo"})
        self.assertNotIn("description", am.set_meta(path, {}, clear=["description"]))
        self.lantern.write_bytes(png(8))
        self.assertEqual(am.check(am.catalog())["changed_outside"], [path])

    def test_links_and_hidden_files_are_not_followed(self):
        self.put("02_Assets/Props/.secret.png", png())
        try:
            (self.root / "02_Assets/Props/link.png").symlink_to(self.lantern)
        except OSError:
            self.skipTest("Không tạo được liên kết")
        found, skipped = am.files()
        self.assertEqual(skipped, ["02_Assets/Props/link.png"])
        self.assertFalse([p for p in found if "secret" in p or "link" in p])


def unic(text):
    import unicodedata
    return unicodedata.normalize("NFD", text)


class Dependents(Library):
    def test_scene_segment_and_music(self):
        self.put("03_Audio/BackgroundMusic/calm.mp3", "x")
        self.board(first="- Nền: `02_Assets/Props/lantern.png`", extra="bgm: 03_Audio/BackgroundMusic/calm.mp3")
        report = self.usage("02_Assets/Props/lantern.png")
        self.assertEqual(report["status"], "used")
        self.assertEqual(report["episodes"]["hoi-an"], {"scenes": ["01"], "segments": ["01"]})
        self.assertIn("nhạc nền", self.usage("03_Audio/BackgroundMusic/calm.mp3")["used"][0])
        self.assertEqual(self.usage("06_Projects/hoi-an/assets/images/s01.png")["episodes"]["hoi-an"]["scenes"], ["01"])
        self.assertEqual(self.usage("06_Projects/hoi-an/assets/images/spare.png")["status"], "unused")

    def test_name_only_and_dynamic_references(self):
        self.board(first="Dùng `lantern` ở góc.")
        self.assertEqual(self.usage("02_Assets/Props/lantern.png")["status"], "check")
        self.write("hf/build_hf.py", 'lay(o, "x", "lantern")')
        self.assertEqual(self.usage("02_Assets/Props/lantern.png")["status"], "used")
        self.write("hf/build_hf.py", 'lay(o, "x", f"spare{n}")')
        self.assertEqual(self.usage("06_Projects/hoi-an/assets/images/spare.png")["status"], "check")

    def test_an_episode_image_hides_the_shared_name(self):
        self.put("06_Projects/hoi-an/assets/images/lantern.png", png(6))
        self.write("hf/build_hf.py", 'lay(o, "x", "lantern")')
        self.assertEqual(self.usage("02_Assets/Props/lantern.png")["status"], "unused")
        self.assertEqual(self.usage("06_Projects/hoi-an/assets/images/lantern.png")["status"], "used")

    def test_character_and_archived_episode(self):
        self.doc("brief", extra="host: dog")
        self.assertIn("nhân vật của tập", self.usage("02_Assets/Characters/dog/sheet.png")["episodes"]["hoi-an"]["roles"])
        self.doc("brief")
        self.board(first="`02_Assets/Props/lantern.png`")
        (self.root / "06_Projects/_archive").mkdir()
        self.folder.rename(self.root / "06_Projects/_archive/hoi-an")
        self.assertEqual(list(self.usage("02_Assets/Props/lantern.png")["episodes"]), ["_archive/hoi-an"])

    def test_unreadable_storyboard_blocks_a_conclusion(self):
        self.board()
        text = (self.folder / "storyboard.md").read_text(encoding="utf-8")
        self.write("storyboard.md", text.replace("Cảnh 02 —", "Cảnh 01 —"))
        self.assertEqual(self.usage("06_Projects/hoi-an/assets/images/spare.png")["status"], "check")

    def test_older_versions_keep_their_claim(self):
        self.board(first="`02_Assets/Props/lantern.png`")
        vm.create(self.folder)
        self.board()
        report = self.usage("02_Assets/Props/lantern.png")
        self.assertEqual((report["status"], report["episodes"]["hoi-an"]["versions"]), ("check", [1]))
        spare = "06_Projects/hoi-an/assets/images/spare.png"
        self.assertEqual(self.usage(spare)["status"], "check")
        vm.create(self.folder, kind="full")
        self.assertEqual(self.usage(spare)["status"], "unused")

    def test_profile_and_toolkit(self):
        self.put(".local/profiles/kenh/profile.json", '{"version": 1, "logo": "assets/logo.png"}')
        self.put(".local/profiles/kenh/assets/logo.png", png(7))
        self.assertEqual(self.usage(".local/profiles/kenh/assets/logo.png")["used"], ["hồ sơ kênh: kenh"])
        self.put("scripts/tool.py", 'X = "02_Assets/Props/lantern.png"')
        self.assertEqual(self.usage("02_Assets/Props/lantern.png")["used"], ["bộ công cụ: scripts/tool.py"])
        (self.root / ".local/profiles/kenh/assets/logo.png").unlink()
        self.assertEqual(am.check(am.catalog())["profiles"], {"kenh": ["Thiếu logo: assets/logo.png"]})


@unittest.skipUnless(shutil.which("ffprobe") and shutil.which("ffmpeg"), "Cần FFmpeg")
class Promote(Library):
    SOURCE = "06_Projects/hoi-an/assets/images/s01.png"

    def add(self, file=SOURCE, **options):
        options = {**RIGHTS, "kind": "prop", "name": "Cổng làng", **options}
        return am.add(file, am.plan_add(file, **options)["token"], **options)

    def test_personal_by_default(self):
        before = (self.root / am.CREDITS).read_bytes()
        result = self.add()
        self.assertEqual(result["added"], "02_Assets/Props/_personal/cong-lang.png")
        self.assertEqual((self.root / result["added"]).read_bytes(), self.photo.read_bytes())
        self.assertEqual((self.root / am.CREDITS).read_bytes(), before)
        self.assertFalse((self.root / am.PUBLIC).exists())
        item = am.catalog()[result["added"]]
        self.assertEqual((item["scope"], item["license"], item["origin"]), ("personal", "Của tôi", "episode:hoi-an"))
        self.assertEqual(am.licenses(am.catalog())["missing_rows"],
                         ["02_Assets/Characters/dog/dog-happy.png", "02_Assets/Characters/dog/sheet.png"])

    def test_preview_writes_nothing(self):
        before = self.tree()
        plan = am.plan_add(self.SOURCE, kind="prop", **RIGHTS)
        self.assertIn(plan["target"], plan["credits_row"])
        self.assertEqual(self.tree(), before)

    def test_public_row_goes_after_the_table_only(self):
        self.add(public=True, author="A | B")
        text = (self.root / am.CREDITS).read_text(encoding="utf-8")
        row = next(l for l in text.splitlines() if "cong-lang" in l)
        self.assertEqual(text.replace(row + "\n", ""), CREDITS)
        self.assertEqual(am.catalog()["02_Assets/Props/cong-lang.png"]["author"], "A | B")
        self.assertNotIn("hoi-an", (self.root / am.PUBLIC).read_text(encoding="utf-8"))
        self.assertNotIn("hoi-an", row)

    def test_windows_line_endings_are_kept(self):
        self.put(am.CREDITS, CREDITS.replace("\n", "\r\n"))
        self.add(public=True)
        raw = (self.root / am.CREDITS).read_bytes()
        self.assertEqual(raw.count(b"\n"), raw.count(b"\r\n"))

    def test_rights_are_required_and_reused_from_the_episode(self):
        for value in ("", "chưa rõ", "Unknown", "—"):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, "giấy phép"):
                self.add(license=value)
        self.write("assets/CREDITS.md", "| File | Dùng ở cảnh | Nguồn | Tác giả | Giấy phép | Cần ghi công? |\n"
                   "|---|---|---|---|---|---|\n| `images/s01.png` | 01 | Pexels | Lan | Pexels License | Không |\n")
        plan = am.plan_add(self.SOURCE, kind="prop", name="Cổng")
        self.assertEqual((plan["metadata"]["author"], plan["metadata"]["credit_required"]), ("Lan", False))

    def test_refusals(self):
        broken = self.put("06_Projects/hoi-an/assets/images/bad.png", b"\x89PNG broken")
        same = self.put("06_Projects/hoi-an/assets/images/same.png", self.lantern.read_bytes())
        cases = ((dict(file=str(broken)), "media"), (dict(file=str(same)), "giống hệt"),
                 (dict(name="lantern"), "đã dùng"), (dict(kind="music"), "cần tệp"), (dict(kind="font"), "bằng tay"),
                 (dict(kind="character", character="bird"), "nhân vật"), (dict(file="../x.png"), "tệp thật"))
        before = self.tree()
        for options, message in cases:
            with self.subTest(options=options), self.assertRaisesRegex(ValueError, message):
                self.add(**options)
        self.assertEqual(self.tree(), before)

    def test_stale_preview(self):
        options = dict(RIGHTS, kind="prop", name="Cổng")
        token = am.plan_add(self.SOURCE, **options)["token"]
        self.photo.write_bytes(png(77))
        with self.assertRaisesRegex(ValueError, "Xem trước lại"):
            am.add(self.SOURCE, token, **options)
        token = am.plan_add(self.SOURCE, **options)["token"]
        with self.assertRaisesRegex(ValueError, "Xem trước lại"):
            am.add(self.SOURCE, token, **{**options, "license": "Khác"})

    def test_replacement_keeps_the_original(self):
        first = self.lantern.read_bytes()
        result = self.add(replaces="02_Assets/Props/lantern.png", kind=None, name=None)
        self.assertEqual(result["added"], "02_Assets/Props/_personal/lantern-v2.png")
        self.photo.write_bytes(png(50))
        self.assertTrue(self.add(replaces=result["added"], kind=None, name=None)["added"].endswith("lantern-v3.png"))
        self.assertEqual(self.lantern.read_bytes(), first)

    def test_character_pose_and_lookup(self):
        import hf_kit
        target = self.add(kind="character", character="dog", name="Vẫy tay")["added"]
        self.assertEqual(target, "02_Assets/Characters/dog/_personal/dog-vay-tay.png")
        old = os.getcwd()
        os.chdir(self.folder)
        try:
            with patch.object(hf_kit, "KIT_ROOT", str(self.root)):
                self.assertEqual(Path(hf_kit._find_image("dog-vay-tay")), self.root / target)
                self.assertEqual(Path(hf_kit._find_image("dog-happy")).parent.name, "dog")
        finally:
            os.chdir(old)

    def test_failure_rolls_back(self):
        before = self.tree()
        options = dict(RIGHTS, kind="prop", name="Cổng")
        token = am.plan_add(self.SOURCE, **options)["token"]
        with patch.object(am, "save_library", side_effect=OSError("đầy")), self.assertRaises(OSError):
            am.add(self.SOURCE, token, **options)
        self.assertEqual(self.tree(), before)
        self.assertFalse((self.root / "02_Assets/Props/_personal").exists())
        with am.locked(), self.assertRaisesRegex(ValueError, "đang được ghi"):
            am.add(self.SOURCE, token, **options)

    def test_interrupted_run_can_be_repeated(self):
        plan = am.plan_add(self.SOURCE, kind="prop", name="Cổng", **RIGHTS)
        am.put(am.OWN_CREDITS, am.with_row(am.OWN_CREDITS, plan["credits_row"]))
        self.add(name="Cổng")
        self.assertEqual((self.root / am.OWN_CREDITS).read_text(encoding="utf-8").count("cong.png"), 1)

    @unittest.skipIf(sys.platform == "win32", "Cần SIGKILL")
    def test_killed_run_leaves_nothing_in_the_library(self):
        options = dict(RIGHTS, kind="prop", name="Cổng")
        code = ("import sys, os, signal; sys.path[:0] = sys.argv[2:4]; from pathlib import Path\n"
                "import asset_manager as am, profile_manager as pm, production_dependencies as dep\n"
                "am.ROOT = pm.ROOT = dep.ROOT = Path(sys.argv[1])\n"
                "am.move = lambda *a: os.kill(os.getpid(), signal.SIGKILL)\n"
                f"o = {options!r}; am.add({self.SOURCE!r}, am.plan_add({self.SOURCE!r}, **o)['token'], **o)")
        done = subprocess.run([sys.executable, "-B", "-c", code, str(self.root), str(ROOT / "scripts"), str(ROOT / "tests")])
        self.assertEqual(done.returncode, -9)
        self.assertFalse([p for p in am.files()[0] if "cong" in p])
        self.assertIn(am.STAGING, [p["target"] for p in self.unlocked()["proposals"]])
        self.assertTrue((self.root / self.add(name="Cổng")["added"]).is_file())

    def unlocked(self):
        (self.root / am.LOCAL / ".lock").rmdir()
        return am.storage(am.catalog())


class Protect(Library):
    SPARE = "06_Projects/hoi-an/assets/images/spare.png"

    def test_used_files_cannot_leave(self):
        self.board(first="`02_Assets/Props/lantern.png`")
        path = "02_Assets/Props/lantern.png"
        for accept in (False, True):
            plan = am.plan_remove(path, accept)
            self.assertIn("cảnh 01", plan["blocked"])
            with self.assertRaisesRegex(ValueError, "Đang được dùng"):
                am.remove(path, plan["token"], accept)
        with self.assertRaisesRegex(ValueError, "Đang được dùng"):
            am.rename(path, "den", am.plan_rename(path, "den")["token"])
        self.assertTrue(self.lantern.is_file())

    def test_uncertain_use_needs_an_explicit_yes(self):
        self.board(first="Có thể dùng `lantern`.")
        path = "02_Assets/Props/lantern.png"
        with self.assertRaisesRegex(ValueError, "Chưa chắc"):
            am.remove(path, am.plan_remove(path)["token"])
        am.remove(path, am.plan_remove(path, True)["token"], True)
        self.assertFalse(self.lantern.exists())

    def test_trash_round_trip(self):
        am.set_meta(self.SPARE, {"name": "Dự phòng"})
        before = self.tree()
        code = am.remove(self.SPARE, am.plan_remove(self.SPARE)["token"])["trash_id"]
        self.assertEqual([r["path"] for r in am.trash()], [self.SPARE])
        self.assertNotIn(self.SPARE, am.library(am.LIBRARY))
        self.put(self.SPARE, "other")
        with self.assertRaisesRegex(ValueError, "Đã có tệp khác"):
            am.restore(code)
        (self.root / self.SPARE).unlink()
        am.restore(code)
        self.assertEqual(self.tree(), before)
        with self.assertRaises(ValueError):
            am.restore(code)

    def test_new_use_after_the_preview(self):
        token = am.plan_remove(self.SPARE)["token"]
        self.board(first="`assets/images/spare.png`")
        with self.assertRaises(ValueError):
            am.remove(self.SPARE, token)
        self.assertTrue((self.root / self.SPARE).is_file())

    def test_busy_episode(self):
        (self.folder / "tmp/reuse/write.lock").mkdir(parents=True)
        self.assertIn("đang được dựng", am.plan_remove(self.SPARE)["blocked"])

    def test_failed_move_keeps_the_file(self):
        before = self.tree()
        token = am.plan_remove(self.SPARE)["token"]
        with patch.object(am, "move", side_effect=OSError("lỗi đĩa")), self.assertRaises(OSError):
            am.remove(self.SPARE, token)
        self.assertEqual(self.tree(), before)

    def test_edited_trash_record_cannot_write_elsewhere(self):
        code = am.remove(self.SPARE, am.plan_remove(self.SPARE)["token"])["trash_id"]
        record = self.root / am.TRASH / code / "record.json"
        data = json.loads(record.read_text(encoding="utf-8"))
        for path in ("../spare.png", "scripts/spare.png", "02_Assets/../../spare.png"):
            record.write_text(json.dumps({**data, "path": path}), encoding="utf-8")
            with self.subTest(path=path), self.assertRaises(ValueError):
                am.restore(code)

    def test_rename_moves_metadata_and_adds_a_row(self):
        path = "02_Assets/Props/lantern.png"
        am.set_meta(path, {"tags": ["đèn"]})
        am.rename(path, "Đèn đỏ", am.plan_rename(path, "Đèn đỏ")["token"])
        item = am.catalog()["02_Assets/Props/den-do.png"]
        self.assertEqual((item["tags"], item["author"]), (["đèn"], "An"))
        text = (self.root / am.CREDITS).read_text(encoding="utf-8")
        self.assertIn("| 02_Assets/Props/lantern.png |", text)
        self.assertIn("| 02_Assets/Props/den-do.png |", text)

    def test_rename_never_overwrites(self):
        other = "06_Projects/hoi-an/assets/images/s01.png"
        with self.assertRaisesRegex(ValueError, "Đã có"):
            am.rename(self.SPARE, "s01", am.plan_rename(self.SPARE, "s01")["token"])
        self.assertEqual((self.root / other).read_bytes(), png(4))


class Reports(Library):
    def test_licences(self):
        self.put(am.CREDITS, CREDITS.replace("CC0 | Không", "CC0, Content ID Registered | Kiểm tra khi phát hành"))
        report = am.licenses(am.catalog())
        self.assertEqual([r["file"] for r in report["listed_but_missing"]], ["02_Assets/Props/gone.png"])
        self.assertEqual(len(report["needs_review"][0]["notes"]), 2)
        self.assertIn("credit_required", am.catalog()["02_Assets/Props/lantern.png"]["unknown"])

    def test_episode_warnings(self):
        self.board(first="`02_Assets/Props/lantern.png`", second="`assets/images/missing.png`")
        found = " ".join(am.episode_warnings(self.folder))
        for text in ("Thiếu tệp: assets/images/missing.png", "Chưa ghi nguồn", "lantern.png"):
            self.assertIn(text, found)
        self.put("01_Brand/brand.md", "# Kênh")
        self.board(first="`02_Assets/Props/lantern.png`, màu theo `01_Brand/brand.md`", second="chữ")
        self.assertNotIn("brand.md", " ".join(am.episode_warnings(self.folder)))
        before = self.tree()
        warnings = self.cli("status", "hoi-an")["asset_warnings"]
        self.assertTrue(warnings)
        self.assertFalse((self.root / ".local").exists())
        self.assertTrue(set(before) <= set(self.tree()))

    def test_duplicates_and_conflicts(self):
        self.put("06_Projects/hoi-an/assets/images/lantern (1).png", self.lantern.read_bytes())
        self.put("02_Assets/Maps/x/lantern.png", png(60))
        result = am.duplicates(am.catalog())
        self.assertEqual(result["identical"][0]["wasted_bytes"], self.lantern.stat().st_size)
        self.assertEqual(result["name_conflicts"]["lantern"], ["02_Assets/Maps/x/lantern.png", "02_Assets/Props/lantern.png"])

    def test_characters(self):
        self.put("02_Assets/Characters/dog/rig.json", '{"rigs": {"dog-happy": []}, "faces": {"dog-happy": {"blink": []}}}')
        self.put("02_Assets/Characters/owl/owl-fly.png", png(70))
        found = am.character_problems()
        self.assertEqual(found["dog"], ["Thiếu ảnh: dog-happy-blink.png"])
        self.assertEqual(len(found["owl"]), 2)

    def test_personal_character_is_found_rigged_and_checked(self):
        import hf_kit
        home = "02_Assets/Characters/_personal/bong/"
        self.put(home + "character.md", "# Bông\n")
        self.put(home + "bong-vui.png", png(8))
        self.put(home + "rig.json", '{"rigs": {"bong-vui": [{"name": "head", "poly": [[25, 5], [75, 5], [50, 45]], "pivot": [50, 45]}]}}')
        with patch.object(hf_kit, "KIT_ROOT", str(self.root)):
            self.assertEqual(Path(hf_kit._find_image("bong-vui")), self.root / home / "bong-vui.png")
            self.assertEqual(hf_kit._load_rigs()[0]["bong-vui"][0][0], "head")
        item = am.catalog()[home + "bong-vui.png"]
        self.assertEqual((item["character"], item["scope"]), ("bong", "personal"))
        self.assertEqual(am.character_problems()["bong"], ["Thiếu ảnh: sheet.png"])

    def test_moved_file_is_recognised(self):
        am.set_meta("02_Assets/Props/lantern.png", {"name": "Đèn"})
        self.lantern.rename(self.root / "02_Assets/Props/den.png")
        self.assertEqual(am.check(am.catalog())["metadata_without_file"],
                         [{"path": "02_Assets/Props/lantern.png", "moved_to": "02_Assets/Props/den.png"}])

    def test_storage_only_proposes(self):
        self.write("tmp/reuse/staging/a/x.mp4", "left over")
        self.write("tmp/vo/s01.mp3", "voice")
        self.doc("brief", "exported")
        before = self.tree()
        report = am.storage(am.catalog())
        levels = {json.dumps(p["target"]): p["level"] for p in report["proposals"]}
        self.assertEqual(levels['"06_Projects/hoi-an/tmp/reuse/staging"'], "safe")
        self.assertEqual(levels['"06_Projects/hoi-an/tmp"'], "careful")
        self.assertIn('"06_Projects/hoi-an/assets/images/spare.png"', levels)
        self.assertNotIn('"02_Assets/Props/lantern.png"', levels)
        self.assertEqual(self.tree(), before)


if __name__ == "__main__":
    unittest.main()
