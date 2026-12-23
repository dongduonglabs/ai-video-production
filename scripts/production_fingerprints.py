"""Local content checks and failure-safe installation of production files."""
import atexit
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
import hashlib
import json
import math
import os
import re
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import tempfile
import uuid

from profile_manager import ROOT, local_path, read_json, write_json, SECRET

CHECKED = ".local/cache/media.json"     # content that already decoded without errors
_checked = {"items": None, "new": False}


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
                                     allow_nan=False).encode()).hexdigest()


def sha(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def inside(folder, name):
    if (not isinstance(name, str) or not name or any(c in name for c in ("\\", ":", "\0"))
            or Path(name).is_absolute() or any(x.startswith(".") for x in name.split("/"))
            or SECRET.search(name) or any(ord(c) < 32 for c in name)):
        raise ValueError("Đường dẫn không an toàn.")
    return local_path(folder, name)


def is_shared(name):
    """Toolkit folders are numbered (01_Brand, 02_Assets…). Everything else belongs to the episode."""
    return bool(re.match(r"\d\d_\w+/", name))


def music_path(folder, name):
    """Normalise a storyboard music path, including the older root-relative and absolute forms."""
    if not name or name == "none":
        return name
    path = Path(name)
    if path.is_absolute():
        for root in (folder, ROOT):
            if path.is_relative_to(root):
                return path.relative_to(root).as_posix()
        raise ValueError("Nhạc nền nằm ngoài bộ công cụ. Chép vào assets/audio/ của tập.")
    own = "06_Projects/" + folder.name + "/"
    return name[len(own):] if name.startswith(own) else name


def visible(directory):
    """Files under a directory, without hidden entries such as .DS_Store."""
    return [p for p in sorted(directory.rglob("*")) if p.is_file()
            and not any(x.startswith(".") for x in p.relative_to(directory).parts)]


def _known():
    if _checked["items"] is None:
        try:
            data = read_json(local_path(ROOT, CHECKED))
            items = data["items"] if data.get("version") == 1 else {}
            _checked["items"] = {k: float(v) for k, v in items.items()}
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            _checked["items"] = {}
    return _checked["items"]


def _keep():
    if _checked["new"]:
        try:
            write_json(local_path(ROOT, CHECKED), {"version": 1, "items": dict(list(_known().items())[-5000:])})
        except (OSError, ValueError):
            pass            # the next run only decodes again


atexit.register(_keep)


def probe(path, kind):
    """Duration of a media file that decodes cleanly. Content that passed once is not decoded again."""
    key = f"{sha(path)}{path.suffix.lower()}:{kind}"
    known = _known()
    if key not in known:
        known[key] = decode(path, kind)
        _checked["new"] |= path.is_relative_to(ROOT / "06_Projects")
    return known[key]


def check_all(paths):
    """Decode new files side by side."""
    _known()
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(valid, dict.fromkeys(paths)))


def decode(path, kind):
    """Inspect local media headers and reject reported stream errors."""
    cmd = ["ffprobe", "-v", "error", "-protocol_whitelist", "file", "-of", "json",
           "-show_entries", "format=duration:stream=codec_type,width,height", str(path)]
    result = subprocess.run(cmd, capture_output=True, timeout=30)
    if result.returncode or result.stderr:
        raise ValueError("Không đọc được media.")
    data = json.loads(result.stdout)
    stream = next((s for s in data["streams"] if s["codec_type"] == kind), None)
    if not stream or (kind == "video" and not (stream.get("width") and stream.get("height"))):
        raise ValueError("Thiếu luồng media.")
    duration = float(data.get("format", {}).get("duration", 0))
    if not math.isfinite(duration) or duration < 0:
        raise ValueError("Thời lượng không hợp lệ.")
    if path.suffix.lower() in (".mp3", ".wav", ".mp4", ".mov", ".webm", ".mkv", ".m4a", ".png", ".jpg", ".jpeg", ".webp", ".flac", ".aac"):
        check = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-xerror",
                                "-protocol_whitelist", "file", "-i", str(path), "-f", "null", "-"],
                               capture_output=True, timeout=max(30, duration * 2))
        if check.returncode or check.stderr:
            raise ValueError("Lỗi giải mã media.")
    return duration


def timing(data, duration=None, count=None):
    if not isinstance(data, list) or not data or (count is not None and len(data) != count):
        return False
    last = -1
    for point in data:
        if not isinstance(point, list) or len(point) != 3:
            return False
        start, length, word = point
        if (not all(type(x) in (int, float) and math.isfinite(x) for x in (start, length))
                or start < 0 or start < last or length <= 0 or not isinstance(word, str)
                or not word.strip() or (duration is not None and start + length > duration + .25)):
            return False
        last = start
    return True


def valid(path):
    if not path.is_file() or not path.stat().st_size:
        return False
    ext = path.suffix.lower()
    try:
        if ext == ".json":
            data = json.loads(path.read_bytes())
            return timing(data) if path.parent.name == "wb" else bool(data)
        if ext in (".srt", ".ass"):
            text = path.read_text(encoding="utf-8-sig")
            return (" --> " if ext == ".srt" else "Dialogue:") in text
        if ext in (".wav", ".mp3", ".aac", ".flac", ".m4a"):
            return probe(path, "audio") > 0
        if ext in (".mp4", ".mov", ".webm", ".mkv"):
            return probe(path, "video") > 0
        if ext in (".jpg", ".jpeg", ".png", ".webp"):
            probe(path, "video")
        return True
    except (OSError, ValueError, KeyError, TypeError, OverflowError, subprocess.TimeoutExpired):
        return False


def voice_ok(base, line):
    audio, times, label = [base.with_suffix(s) for s in (".mp3", ".json", ".txt")]
    try:
        proof = base.with_suffix(".sha256")
        if proof.exists() and proof.read_text() != " ".join(sha(p) for p in (audio, times, label)):
            return False
        duration = probe(audio, "audio")
        return (duration > 0 and label.read_text(encoding="utf-8") == line and
                timing(json.loads(times.read_bytes()), duration,
                       len(line.split("|", 2)[-1].split())))
    except (OSError, ValueError, TypeError, KeyError, OverflowError, subprocess.TimeoutExpired):
        return False


@contextmanager
def stoppable():
    """Stopping the task or closing the terminal unwinds normally, so locks and temporary files go too."""
    old = {}
    for name in ("SIGTERM", "SIGHUP"):
        number = getattr(signal, name, None)
        try:
            if number and signal.getsignal(number) == signal.SIG_DFL:
                old[number] = signal.signal(number, lambda n, frame: sys.exit(128 + n))
        except ValueError:
            break           # signals can only be handled in the main thread
    try:
        yield
    finally:
        for number, handler in old.items():
            signal.signal(number, handler)


@contextmanager
def workspace(folder):
    with stoppable(), _workspace(folder) as staging:
        yield staging


@contextmanager
def _workspace(folder):
    root = inside(folder, "tmp/reuse/staging")
    root.mkdir(parents=True, exist_ok=True)
    lock = inside(folder, "tmp/reuse/write.lock")
    try:
        lock.mkdir()
    except FileExistsError:
        raise ValueError("Tập đang được xử lý. Kiểm tra tmp/reuse/write.lock.") from None
    try:
        with tempfile.TemporaryDirectory(dir=root) as temp:
            yield Path(temp)
    finally:
        lock.rmdir()


def install(folder, pairs, keep=True):
    """Roll back an interrupted group of replacements. Prior bytes stay under tmp/reuse unless keep is False."""
    pairs = [(src, inside(folder, str(dest.relative_to(folder).as_posix()))) for src, dest in pairs]
    saved = []
    try:
        for src, dest in pairs:
            if not src.is_file() or not src.stat().st_size:
                raise ValueError("Thiếu kết quả trong vùng tạm.")
            if dest.exists() and sha(src) == sha(dest):
                continue
            dest.parent.mkdir(parents=True, exist_ok=True)
            backup = None
            if dest.exists():
                backup = inside(folder, "tmp/reuse/previous/" + uuid.uuid4().hex + "/" + dest.name)
                backup.parent.mkdir(parents=True)
                try:
                    os.link(dest, backup)
                except OSError:
                    shutil.copy2(dest, backup)
            src.replace(dest)
            saved.append((dest, backup))
    except BaseException:
        for dest, backup in reversed(saved):
            if backup:
                backup.replace(dest)
            else:
                dest.unlink(missing_ok=True)
        raise
    if not keep:
        for _, backup in saved:
            if backup:
                shutil.rmtree(backup.parent)
