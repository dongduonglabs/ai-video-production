"""Giọng đọc tiếng Việt bằng edge-tts hoặc VieNeu-TTS + mốc thời gian từng từ — cho cách C (scripts/hf_kit.py).

Cách dùng (từ thư mục gốc bộ công cụ):
    python3 scripts/make_vo.py 06_Projects/<slug> [--voice vi-VN-NamMinhNeural] [--rate -5%] [--force] [--only 3]

Lời đọc lấy từ storyboard.md: mỗi "### Cảnh NN" có dòng **Lời đọc:** "…". Dấu "|" trong lời đọc = chỗ xuống dòng
phụ đề (không đọc ra). Giọng mặc định đọc từ frontmatter storyboard: voice:, voice_rate: (thiếu thì HoaiMy, +0%).
Ghi (trong dự án):
    tmp/vo/lines.txt         mỗi cảnh một dòng, giữ dấu "|"
    tmp/vo/order.json        mã cảnh theo thứ tự trong storyboard, khớp từng dòng của lines.txt
    tmp/vo/wb/sNN.mp3        giọng cảnh NN
    tmp/vo/wb/sNN.json       [[giây_bắt_đầu, thời_lượng, "từ"], …] — mốc từng từ
    tmp/vo/wb/sNN.txt        lời đã đọc (để biết cảnh nào cần đọc lại khi sửa lời)
    tmp/vo/goc/sNN.*         bản đọc gốc của giọng VieNeu khi tốc độ khác +0%
Chỉ đọc lại cảnh có lời thay đổi, trừ khi --force. Mỗi cảnh đọc xong được lưu ngay. lines.txt và order.json
chỉ cập nhật khi mọi cảnh đã đủ giọng.
Giọng Edge cần mạng, gửi lời đọc sang Microsoft, không tốn phí: vi-VN-HoaiMyNeural (nữ), vi-VN-NamMinhNeural (nam).
Giọng VieNeu chạy ngay trên máy, cần cài trước: "vieneu:Tên giọng" hoặc "vieneu-nano:Tên giọng". Xem docs/voices.md.
"""
import argparse, asyncio, json, re, shutil, time


VOICE, RATE = "vi-VN-HoaiMyNeural", "+0%"


def frontmatter(text):
    m = re.match(r"---\n(.*?)\n---", text, re.S)
    out = {}
    for line in (m.group(1).splitlines() if m else []):
        if ":" in line:
            k, v = line.split(":", 1)
            out[k.strip()] = v.split("#", 1)[0].strip().strip('"\'')
    return out


def voice_lines(sb):
    """[(số cảnh, lời đọc có |)] theo thứ tự trong storyboard."""
    out = []
    for m in re.finditer(r"^###\s+Cảnh\s+(\d+).*?(?=^###\s|\Z)", sb, re.M | re.S):
        v = re.search(r"\*\*Lời đọc:\*\*\s*(.+)", m.group(0))
        line = v.group(1).strip() if v else ""
        line = re.sub(r'^[“"]|[”"]$', "", line).strip()
        if line in ("—", "-", "(không)", "không"):
            line = ""
        out.append((int(m.group(1)), line))
    return out


def caption_lines(sb):
    """{số cảnh: phụ đề riêng có |}. Chỉ nhận dòng Phụ đề đặt trong ngoặc kép, còn lại phụ đề theo lời đọc."""
    out = {}
    for m in re.finditer(r"^###\s+Cảnh\s+(\d+).*?(?=^###\s|\Z)", sb, re.M | re.S):
        v = re.search(r'\*\*Phụ đề:\*\*[ \t]*[“"]([^”"\n]+)[”"]', m.group(0))
        if v and v.group(1).replace("|", " ").strip(" .…"):
            out[int(m.group(1))] = v.group(1).strip()
    return out


async def speak(text, voice, rate, mp3):
    import edge_tts
    words = []
    with open(mp3, "wb") as f:
        async for ch in edge_tts.Communicate(text, voice, rate=rate, boundary="WordBoundary").stream():
            if ch["type"] == "audio":
                f.write(ch["data"])
            elif ch["type"] == "WordBoundary":
                words.append([round(ch["offset"] / 1e7, 6), round(ch["duration"] / 1e7, 6), ch["text"]])
    return words


def patience(text):
    """Seconds to wait for one scene before trying again."""
    return 20 + len(text) / 10


def from_edge(name, text, voice, rate, audio):
    try:
        import edge_tts  # noqa: F401
    except ImportError:
        raise SystemExit("Python hiện tại thiếu edge-tts. Xem docs/installation.md.")
    for attempt in range(6):
        try:
            # The service sometimes keeps the connection open without sending audio.
            words = asyncio.run(asyncio.wait_for(speak(text, voice, rate, str(audio)), patience(text)))
            if words and audio.stat().st_size:
                return words
        except Exception as e:
            print(f"{name}: chưa nhận được giọng ({type(e).__name__}), lần {attempt + 1}/6", flush=True)
        time.sleep(4 * (attempt + 1))
    raise SystemExit(f"Không tạo được giọng {name}.")


def from_vieneu(name, text, voice, audio, speaker):
    from vieneu_voice import record
    for attempt in range(4):
        try:
            return record(speaker, voice, text, audio)
        except ValueError as e:
            if speaker.stopped():
                raise
            # The model reads a little differently each time, so a slip is worth another reading.
            print(f"{name}: đọc lại ({e}), lần {attempt + 1}/4", flush=True)
    raise SystemExit(f"Không tạo được giọng {name}. Kiểm tra số, ký hiệu và tên riêng trong lời đọc.")


def pack(stem, words, label):
    """Write the word times, label and proof beside a finished MP3. Returns the four files."""
    from production_fingerprints import sha
    files = [stem.with_suffix(ext) for ext in (".mp3", ".json", ".txt")]
    files[1].write_text(json.dumps(words, ensure_ascii=False), encoding="utf-8")
    files[2].write_text(label, encoding="utf-8")
    proof = stem.with_suffix(".sha256")
    proof.write_text(" ".join(sha(p) for p in files))
    return files + [proof]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("project"); ap.add_argument("--voice"); ap.add_argument("--rate")
    ap.add_argument("--force", action="store_true"); ap.add_argument("--only", type=int, help="chỉ đọc lại cảnh số này")
    a = ap.parse_args()
    from pathlib import Path
    from profile_manager import local_path
    folder = Path(a.project).resolve()
    if any(local_path(folder, f"workflow.{kind}.json").exists() for kind in ("draft", "snapshot")):
        import workflow_manager as wm
        record = wm.episode(folder)
        if not record:
            raise SystemExit("Quy trình của tập chưa chốt nên chưa tạo giọng. Duyệt brief rồi chốt bằng "
                             "workflow_manager.py snapshot. Giọng đã có vẫn giữ nguyên.")
        if wm.inventory(folder, record["inputs"])["voice"] != "missing":
            raise SystemExit("Quy trình đã chốt giọng có sẵn. Dùng tệp đó, hoặc sửa mục giọng trong quy trình trước khi tạo giọng mới.")
    from production_fingerprints import workspace
    with workspace(folder) as staging:
        produce(a, folder, staging)


def produce(a, folder, staging):
    speakers = []
    try:
        make(a, folder, staging, speakers)
    finally:
        for speaker in speakers:
            speaker.close()


def make(a, folder, staging, speakers):
    from production_fingerprints import install, voice_ok, inside
    import vieneu_voice
    sb = inside(folder, "storyboard.md").read_text(encoding="utf-8")
    state = inside(folder, "project.state.json")
    if frontmatter(sb).get("status") == "exported" or (state.exists() and
            "final" in json.loads(state.read_bytes()).get("progress", {}).get("done", [])):
        raise SystemExit("Giữ nguyên tập đã xuất.")
    from profile_manager import storyboard_defaults
    fm = {**storyboard_defaults(a.project), **frontmatter(sb)}
    voice = a.voice or fm.get("voice") or VOICE
    rate = a.rate or fm.get("voice_rate") or RATE
    local = vieneu_voice.parse(voice)
    speed = vieneu_voice.factor(rate) if local else 1
    lines = voice_lines(sb)
    if len({n for n, _ in lines}) != len(lines):
        raise SystemExit("Trùng mã cảnh.")
    if not lines:
        raise SystemExit("storyboard.md không có mục '### Cảnh NN' kèm '**Lời đọc:**'")
    wb = inside(folder, "tmp/vo/wb")
    if a.only and a.only not in dict(lines):
        raise SystemExit(f"Storyboard không có cảnh {a.only}.")
    for n, line in lines:
        if not line.replace("|", " ").strip():
            raise SystemExit(f"Cảnh {n} thiếu lời đọc. Kiểm tra trước khi tạo giọng.")
    waiting = []
    for n, line in lines:
        text = " ".join(line.replace("|", " ").split())
        label = f"{voice}|{rate}|{text}"
        base = wb / f"s{n:02d}"
        kinds = (".mp3", ".json", ".txt", ".sha256")
        paths = [inside(folder, f"tmp/vo/wb/{base.name}{ext}") for ext in kinds]
        intact = voice_ok(base, label)
        if a.only and a.only != n:
            if not intact:
                waiting.append(n)
            continue
        if intact and not a.force:
            continue
        temp = staging / base.name
        audio, natural = temp.with_suffix(".mp3"), []
        if local:
            # A new pace reuses the reading the creator already heard, since the model never reads the same way twice.
            plain, kept = f"{voice}|+0%|{text}", [inside(folder, f"tmp/vo/goc/{base.name}{ext}") for ext in kinds]
            found = next((k for k in (paths, kept) if not a.force and voice_ok(k[0].with_suffix(""), plain)), None)
            source = staging / f"{base.name}-goc"
            if found:
                shutil.copyfile(found[0], source.with_suffix(".mp3"))
                words = json.loads(found[1].read_text(encoding="utf-8"))
            else:
                if not speakers:
                    vieneu_voice.check(voice)
                    print(f"Đang mở giọng {voice}…", flush=True)
                    speakers.append(vieneu_voice.Speaker(local[0]))
                words = from_vieneu(base.name, text, local[1], source.with_suffix(".mp3"), speakers[0])
            if speed == 1:
                source.with_suffix(".mp3").replace(audio)
            else:
                natural = list(zip(pack(source, words, plain), kept))
                words = vieneu_voice.repace(source.with_suffix(".mp3"), words, speed, audio)
        else:
            words = from_edge(base.name, text, voice, rate, audio)
        generated = pack(temp, words, label)
        if not voice_ok(temp, label):
            raise SystemExit(f"{base.name}: MP3 lỗi hoặc có {len(words)} mốc cho {len(text.split())} từ. Giữ bản cũ. "
                             "Kiểm tra số, ký hiệu và dấu gạch đứng riêng trong lời đọc.")
        # Keep every finished scene even when a later one fails.
        install(folder, natural + list(zip(generated, paths)))
        print(f"{base.name}: {words[-1][0] + words[-1][1]:.2f}s, {len(words)} từ", flush=True)
    if waiting:
        print("Còn cảnh cần tạo hoặc kiểm tra giọng: " + ", ".join(map(str, waiting)) +
              ". Chưa cập nhật lines.txt.")
        return
    output, order = staging / "lines.txt", staging / "order.json"
    output.write_text("\n".join(l for _, l in lines) + "\n", encoding="utf-8")
    order.write_text(json.dumps([n for n, _ in lines]))
    install(folder, [(output, inside(folder, "tmp/vo/lines.txt")), (order, inside(folder, "tmp/vo/order.json"))])


if __name__ == "__main__":
    try:
        main()
    except ValueError as error:
        raise SystemExit(f"Lỗi giọng đọc: {error}")
