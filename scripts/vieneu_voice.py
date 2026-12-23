"""Giọng đọc VieNeu-TTS chạy ngay trên máy, thêm bên cạnh Edge TTS. Tuỳ chọn, không bắt buộc cài.

    python3 scripts/vieneu_voice.py status                      đã cài gì, chiếm bao nhiêu
    python3 scripts/vieneu_voice.py setup --model turbo         xem tên, nguồn, giấy phép, dung lượng rồi mới tải
    python3 scripts/vieneu_voice.py voices                      danh sách giọng có sẵn
    python3 scripts/vieneu_voice.py sample "Câu đọc thử" --voices "Mai Anh,Trúc Ly" --out THU_MUC

Trong storyboard ghi `voice: vieneu:Mai Anh` (bản Turbo) hoặc `voice: vieneu-nano:Mai Anh`, tốc độ ở `voice_rate:`.
Mọi thứ nằm trong .local/vieneu, có Python riêng nên không đụng tới Python của máy. Xoá thư mục đó là gỡ sạch.
Sau khi cài, giọng được tạo ngoại tuyến và lời đọc không rời khỏi máy.
"""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import threading

ROOT = Path(__file__).resolve().parents[1]
HOME = ROOT / ".local/vieneu"
PACKAGE, UV, PYTHON = "vieneu==3.9.0", "uv==0.14.0", "3.12"
NEEDS = ("sea-g2p==0.13.0", "onnxruntime==1.32.0", "numpy==2.5.5", "soundfile==0.14.0", "soxr==1.2.0",
         "kaldi-native-fbank==1.24.0", "tokenizers==0.23.3", "huggingface_hub==2.8.0", "PyYAML==6.0.5")
MODELS = {"turbo": ("vieneu", "v3turbo", "VieNeu-TTS-v3-Turbo", 550), "nano": ("vieneu-nano", "v3nano", "VieNeu-TTS-v3-Nano", 280)}
SUGGESTED = ("turbo", "Quốc Tuấn", "+10%")         # giọng và tốc độ đề xuất khi tập chưa chọn
PREFIX = {prefix: name for name, (prefix, *_rest) in MODELS.items()}


def parse(voice):
    """("turbo" or "nano", voice name) for a VieNeu voice, None for any other voice."""
    head, mark, name = str(voice or "").partition(":")
    return (PREFIX[head], name.strip()) if mark and head in PREFIX and name.strip() else None


def interpreter():
    return HOME / ("env/Scripts/python.exe" if os.name == "nt" else "env/bin/python")


def package(name):
    return next(iter(sorted(HOME.glob(f"env/lib/python*/site-packages/{name}")) or
                     sorted(HOME.glob(f"env/Lib/site-packages/{name}"))), None)


def environment(online=False):
    env = {**os.environ, "HF_HOME": str(HOME / "models"), "HF_HUB_DISABLE_TELEMETRY": "1", "DO_NOT_TRACK": "1",
           "UV_CACHE_DIR": str(HOME / "cache"), "UV_PYTHON_INSTALL_DIR": str(HOME / "python"), "PYTHONUTF8": "1"}
    env.pop("HF_TOKEN", None)
    env.pop("HF_HUB_OFFLINE", None)
    return env if online else {**env, "HF_HUB_OFFLINE": "1"}


def installed(model):
    return interpreter().exists() and (HOME / f"{model}.ready").exists()


def presets(model):
    found = package("vieneu")
    path = found and found / f"assets/voices_{MODELS[model][1].replace('v3', 'v3_')}.json"
    if not path or not path.exists():
        raise ValueError("Chưa cài VieNeu-TTS. Xem docs/voices.md.")
    return {name: item.get("description", "") for name, item in
            json.loads(path.read_text(encoding="utf-8"))["presets"].items()}


def check(voice):
    """Stop with a clear message when a VieNeu voice cannot be used yet."""
    model, name = parse(voice)
    if not installed(model):
        raise ValueError(f"Giọng {voice} cần VieNeu-TTS bản {model}, máy này chưa cài. Xem docs/voices.md.")
    if name not in presets(model):
        raise ValueError(f"Bản {model} không có giọng “{name}”. Xem danh sách: python3 scripts/vieneu_voice.py voices")
    return model, name


class Speaker:
    """One loaded model that speaks many lines. The model runs in its own Python."""

    def __init__(self, model):
        self.log = []
        self.process = subprocess.Popen([str(interpreter()), "-B", str(Path(__file__).resolve()), "worker", model],
                                        stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                        encoding="utf-8", env=environment())
        self.reader = threading.Thread(target=lambda: self.log.extend(self.process.stderr), daemon=True)
        self.reader.start()
        try:
            self.answer()
        except BaseException:
            self.close()
            raise

    def answer(self):
        line = self.process.stdout.readline()
        if not line:
            self.process.wait()
            raise ValueError("VieNeu-TTS dừng đột ngột. " + (self.log[-1].strip() if self.log else ""))
        result = json.loads(line)
        if "error" in result:
            raise ValueError(f"VieNeu-TTS báo lỗi: {result['error']}")
        return result

    def say(self, text, name, path):
        self.process.stdin.write(json.dumps({"text": text, "voice": name, "path": str(path)},
                                            ensure_ascii=False) + "\n")
        self.process.stdin.flush()
        return self.answer()["seconds"]

    def stopped(self):
        return self.process.poll() is not None

    def close(self):
        try:
            self.process.stdin.close()
        except OSError:
            pass                                    # the model already stopped
        try:
            self.process.wait(10)
        except subprocess.TimeoutExpired:
            self.process.kill()
            self.process.wait()
        self.reader.join(5)
        self.process.stdout.close()
        self.process.stderr.close()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()


def worker(model):
    """Runs inside .local/vieneu/env. One JSON request per line in, one JSON answer per line out."""
    out = os.fdopen(os.dup(1), "w", encoding="utf-8")
    os.dup2(2, 1)                                   # the library prints notices, keep them off the answers

    def reply(value):
        out.write(json.dumps(value, ensure_ascii=False) + "\n")
        out.flush()

    try:
        from vieneu import Vieneu
        engine = Vieneu(mode=MODELS[model][1])
    except Exception as error:
        return reply({"error": f"{type(error).__name__}: {error}"[:300]})
    reply({"ready": True})
    for line in sys.stdin:
        job = json.loads(line)
        try:
            audio = engine.infer(job["text"], voice=job["voice"])
            engine.save(audio, job["path"])
            reply({"seconds": round(len(audio) / engine.sample_rate, 3)})
        except Exception as error:
            reply({"error": f"{type(error).__name__}: {error}"[:300]})


def factor(rate):
    """1.2 for "+20%"."""
    try:
        value = 1 + int(str(rate).strip().rstrip("%")) / 100
    except ValueError:
        raise ValueError(f"Tốc độ giọng cần dạng +20% hoặc -10%, không phải {rate}.") from None
    if not .5 <= value <= 2:
        raise ValueError("Tốc độ giọng nằm trong khoảng -50% đến +100%.")
    return value


def encode(source, graph, mp3):
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(source), "-filter_complex", graph,
                    "-ac", "1", "-ar", "48000", "-c:a", "libmp3lame", "-b:a", "160k", "-f", "mp3", str(mp3)], check=True)


def record(speaker, name, text, mp3):
    """Speak one line at its natural pace into an MP3 and return its word times."""
    from word_times import times
    wav = Path(mp3).with_suffix(".wav")
    try:
        speaker.say(text, name, wav)
        encode(wav, "aresample=48000", mp3)
        return times(mp3, text)
    finally:
        wav.unlink(missing_ok=True)


def repace(source, words, speed, mp3):
    """Change the pace of the spoken parts only. Pauses after punctuation keep their length. Returns the new word times."""
    from production_fingerprints import probe
    from word_times import LEAD, pauses_after
    parts, at, edge = [], 0, .02                    # a little of each pause stays with the speech, so cuts are silent
    for word, following in zip(words, words[1:]):
        begin, end = word[0] + word[1] + LEAD + edge, following[0] + LEAD - edge
        if pauses_after(word[2]) and end - begin > .04:
            parts += [(at, begin, speed), (begin, end, 1)]
            at = end
    parts.append((at, probe(source, "audio"), speed))
    graph = f"[0:a]aresample=48000,asplit={len(parts)}" + "".join(f"[i{k}]" for k in range(len(parts)))
    for k, (begin, end, pace) in enumerate(parts):
        tempo = "" if pace == 1 else f"atempo={pace},"
        graph += (f";[i{k}]atrim={begin:.4f}:{end:.4f},asetpts=PTS-STARTPTS,{tempo}"
                  f"apad,atrim=end={(end - begin) / pace:.4f}[o{k}]")
    encode(source, graph + ";" + "".join(f"[o{k}]" for k in range(len(parts))) + f"concat=n={len(parts)}:v=0:a=1", mp3)

    def moved(t):
        return sum((min(t, end) - begin) / pace for begin, end, pace in parts if t > begin)
    return [[round(moved(start), 3), round(moved(start + length) - moved(start), 3), text] for start, length, text in words]


def size(path):
    return sum(p.stat().st_size for p in path.rglob("*") if p.is_file() and not p.is_symlink()) // 1_000_000


def status(_):
    """Exit code 0 when the suggested voice is ready."""
    best, name, rate = SUGGESTED
    if not interpreter().exists():
        print(f"Chưa cài VieNeu-TTS, giọng đề xuất {name} cần bản {best}. Giọng Edge vẫn dùng bình thường.")
        return 1
    for model in MODELS:
        print(f"{model}: {'sẵn sàng' if installed(model) else 'chưa tải'}")
    print(f"Dung lượng: {size(HOME)} MB trong .local/vieneu")
    if not installed(best):
        return 1
    print(f"Giọng đề xuất: voice: {MODELS[best][0]}:{name}, voice_rate: {rate}")
    return 0


def setup(args):
    models = list(MODELS) if args.model == "both" else [args.model]
    print("Sẽ tải vào .local/vieneu:")
    if not interpreter().exists():
        print("- uv, Python 3.12 riêng, vieneu và thư viện đi kèm: khoảng 100 MB, từ pypi.org và github.com")
    for model in models:
        if not installed(model):
            print(f"- {MODELS[model][2]}: khoảng {MODELS[model][3]} MB, giấy phép Apache 2.0, từ huggingface.co/pnnbao-ump"
                  + (f", có giọng đề xuất {SUGGESTED[1]}" if model == SUGGESTED[0] else ""))
    if not args.yes:
        print("Chưa tải gì. Đồng ý thì chạy lại lệnh này kèm --yes.")
        return
    HOME.mkdir(parents=True, exist_ok=True)
    env = environment(online=True)
    if not interpreter().exists() or not package("vieneu"):
        uv = HOME / "uv" / "bin" / ("uv.exe" if os.name == "nt" else "uv")
        if not uv.exists():
            subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--no-deps", "--no-cache-dir",
                            "--disable-pip-version-check", "--target", str(HOME / "uv"), UV], check=True, env=env)
        subprocess.run([str(uv), "venv", "--no-config", "--managed-python", "--allow-existing", "--python", PYTHON,
                        str(HOME / "env")], check=True, env=env)
        for extra in (["--no-deps", PACKAGE], NEEDS):
            subprocess.run([str(uv), "pip", "install", "--no-config", "--python", str(interpreter()), *extra],
                           check=True, env=env)
        shutil.rmtree(HOME / "cache", ignore_errors=True)
    for model in models:
        if not installed(model):
            print(f"Đang tải bản {model}…", flush=True)
            subprocess.run([str(interpreter()), "-c", f"from vieneu import Vieneu; Vieneu(mode={MODELS[model][1]!r})"],
                           check=True, env=env)
            (HOME / f"{model}.ready").write_text(PACKAGE + "\n", encoding="utf-8")
    status(args)


def voices(_):
    for model, (prefix, *_rest) in MODELS.items():
        if not installed(model):
            continue
        print(f"\nBản {model}:")
        for name, about in presets(model).items():
            print(f"  voice: {prefix}:{name}   {about}" + (" · đề xuất" if (model, name) == SUGGESTED[:2] else ""))


def sample(args):
    speed = factor(args.rate)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    prefix = MODELS[args.model][0]
    names = [n.strip() for n in args.voices.split(",") if n.strip()]
    for name in names:
        check(f"{prefix}:{name}")
    with Speaker(args.model) as speaker:
        for name in names:
            path = out / f"{args.model}-{name.replace(' ', '-')}.mp3"
            words = record(speaker, name, args.text, path)
            if speed != 1:
                natural = path.replace(path.with_suffix(".goc.mp3"))
                words = repace(natural, words, speed, path)
                natural.unlink()
            print(f"{path}: {words[-1][0] + words[-1][1]:.1f}s", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("status").set_defaults(run=status)
    sub.add_parser("voices").set_defaults(run=voices)
    item = sub.add_parser("setup")
    item.add_argument("--model", choices=[*MODELS, "both"], default="turbo")
    item.add_argument("--yes", action="store_true", help="đồng ý tải và cài")
    item.set_defaults(run=setup)
    item = sub.add_parser("sample")
    item.add_argument("text")
    item.add_argument("--voices", required=True, help="tên giọng, cách nhau bằng dấu phẩy")
    item.add_argument("--model", choices=MODELS, default="turbo")
    item.add_argument("--rate", default="+0%")
    item.add_argument("--out", required=True)
    item.set_defaults(run=sample)
    item = sub.add_parser("worker")
    item.add_argument("model", choices=MODELS)
    item.set_defaults(run=lambda args: worker(args.model))
    args = parser.parse_args()
    return args.run(args)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        raise SystemExit(f"Lỗi giọng VieNeu: {error}")
