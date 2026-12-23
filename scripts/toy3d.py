"""Mẫu 3D khối đồ chơi (template toy-3d): cài three.js, tạo tệp khởi đầu cho tập, và các nhãn chữ dùng trong build_hf.py.

    python3 scripts/toy3d.py status                 three.js đã có chưa
    python3 scripts/toy3d.py install                xem tên, nguồn, giấy phép, dung lượng rồi mới tải
    python3 scripts/toy3d.py install --yes          tải và đối chiếu mã SHA-256
    python3 scripts/toy3d.py start TEN_TAP          chép bộ khung và cảnh mẫu vào tập, không đè tệp đã có

three.js nằm trong .local/three. Mỗi tập giữ bản sao riêng trong assets/3d/, nên cập nhật bộ công cụ không làm đổi phim cũ.
Trong hf/build_hf.py:  from toy3d import STYLE, POP, LEAD, stage, title, note, lead
"""
import argparse
import hashlib
from pathlib import Path
import shutil
import sys
import tempfile
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
VERSION, MEGABYTES = "0.170.0", "0,7"
HOME = ROOT / ".local/three" / VERSION
SOURCE = f"https://cdn.jsdelivr.net/npm/three@{VERSION}/"
FILES = {"three.module.min.js": ("build/three.module.min.js", "08fd7545d13d2c7fb65ab691530a802dafefd638596501854f267d0fb13c39e7"),
         "LICENSE-three.txt": ("LICENSE", "4c40a1ef62450b857c3b2aaf294936304cd552d965fbcd9d32d4c5bcf4ba4454")}
KIT = ROOT / "04_Templates/3D"
INK, CREAM, GOLD = "#1E2A38", "#FFF8EC", "#FFC83D"
CREDITS = (f"| `assets/3d/three.module.min.js` | tất cả | [three {VERSION}]({SOURCE}build/three.module.min.js) | three.js authors | "
           "MIT, bản giấy phép ở `assets/3d/LICENSE-three.txt` | Không bắt buộc trong video, giữ tệp giấy phép kèm mã |\n"
           "| `assets/3d/toy-stage.js`, `assets/3d/canh.js` | tất cả | Khung dựng 3D của bộ công cụ và mô hình riêng của tập | Tự tạo | Tự tạo | Không |\n")


# ---------- cài đặt ----------
def intact(folder):
    return all((folder / name).is_file() and hashlib.sha256((folder / name).read_bytes()).hexdigest() == stamp
               for name, (_, stamp) in FILES.items())


def status(_=None):
    ready = intact(HOME)
    print(f"three.js {VERSION}: " + ("sẵn sàng" if ready else "chưa cài, cần cho mẫu 3D khối đồ chơi"))
    return 0 if ready else 1


def install(args):
    if intact(HOME):
        return status()
    print(f"Sẽ tải three.js {VERSION} vào .local/three: khoảng {MEGABYTES} MB, giấy phép MIT, từ cdn.jsdelivr.net")
    if not args.yes:
        print("Chưa tải gì. Đồng ý thì chạy lại lệnh này kèm --yes.")
        return 0
    HOME.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=HOME.parent) as temp:
        for name, (path, _) in FILES.items():
            with urllib.request.urlopen(SOURCE + path, timeout=60) as answer:
                (Path(temp) / name).write_bytes(answer.read())
        if not intact(Path(temp)):
            raise ValueError("Tệp tải về không đúng mã kiểm tra nên không dùng. Thử lại sau.")
        HOME.mkdir(exist_ok=True)
        for name in FILES:
            shutil.move(str(Path(temp) / name), str(HOME / name))
    return status()


# ---------- tệp khởi đầu của tập ----------
def start(args):
    from profile_manager import local_path, slug
    folder = ROOT / "06_Projects" / slug(args.slug)
    if not folder.is_dir():
        raise ValueError(f"Chưa có tập {args.slug}.")
    if not intact(HOME):
        raise ValueError("Chưa có three.js. Chạy python3 scripts/toy3d.py install để xem và đồng ý tải.")
    sources = {**{f"assets/3d/{name}": HOME / name for name in FILES}, "assets/3d/toy-stage.js": KIT / "toy-stage.js",
               "assets/3d/canh.js": KIT / "vi-du/canh.js", "hf/build_hf.py": KIT / "vi-du/build_hf.py"}
    for name, source in sources.items():
        target = local_path(folder, name)
        if target.exists():
            print(f"Giữ nguyên {name}")
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
        print(f"Đã tạo {name}")
    credits = local_path(folder, "assets/CREDITS.md")
    text = credits.read_text(encoding="utf-8") if credits.exists() else ""
    if "three.module.min.js" not in text:
        head = "" if "|---|" in text else "\n| File | Dùng ở cảnh | Nguồn | Tác giả | Giấy phép | Cần ghi công? |\n|---|---|---|---|---|---|\n"
        credits.write_text((text.rstrip("\n") + "\n" if text else "# Nguồn và giấy phép\n") + head + CREDITS, encoding="utf-8")
        print("Đã ghi nguồn vào assets/CREDITS.md")
    return 0


# ---------- dùng trong build_hf.py ----------
STYLE = f"""<style>
#root .ti {{ position: absolute; left: 0; right: 0; margin: 0 auto; width: max-content; text-align: center; line-height: 1.1; white-space: nowrap; color: {CREAM}; -webkit-text-stroke: .17em {INK}; paint-order: stroke fill; opacity: 0; }}
#root .ti b {{ color: {GOLD}; font-weight: inherit; }}
#root .no {{ position: absolute; padding: .28em .56em; border-radius: 12px; background: {INK}d9; color: {CREAM}; line-height: 1.3; white-space: nowrap; opacity: 0; }}
</style>"""
# pop: nảy ra · on: hiện dần · off: tắt. Đặt một lần ở đầu js của mỗi cảnh.
POP = ('const pop=(q,t)=>tl.fromTo(q,{opacity:0,scale:.72},{opacity:1,scale:1,duration:.32,ease:"back.out(2)"},t), '
       'off=(q,t)=>tl.to(q,{opacity:0,duration:.16,ease:"none"},t), '
       'on=(q,t)=>tl.fromTo(q,{opacity:0},{opacity:1,duration:.18,ease:"none"},t);\n')
# lead("id nhãn", "tên điểm"): nối nhãn với điểm mà canh.js báo bằng tag("tên điểm", …).
LEAD = """const lead=(id,tag)=>{const n=document.querySelector("#"+id),v=document.querySelector("#"+id+"-l"),L=v.querySelectorAll("line"),c=v.querySelector("circle"),mid=(a,x,b)=>Math.min(b,Math.max(a,x));
window.addEventListener("canh-tags",e=>{const p=e.detail[tag];if(!p)return;const x=mid(n.offsetLeft+14,p[0],n.offsetLeft+n.offsetWidth-14),y=mid(n.offsetTop+8,p[1],n.offsetTop+n.offsetHeight-8);for(const l of L){l.setAttribute("x1",x);l.setAttribute("y1",y);l.setAttribute("x2",p[0]);l.setAttribute("y2",p[1]);}c.setAttribute("cx",p[0]);c.setAttribute("cy",p[1]);});};
"""


def stage(samples=24, **data):
    """Phần stage= của kit.configure. samples: 24 cho bản giao, 4 cho bản nháp nhanh."""
    return {"script": "assets/3d/canh.js", "files": ["assets/3d/three.module.min.js", "assets/3d/toy-stage.js"],
            "data": {"samples": samples, **data}}


def title(o, uid, wide, tall, y=None, size=None, size_wide=92):
    """Chữ lớn. wide: một dòng cho khổ ngang, tall: đã ngắt dòng bằng <br> cho khổ dọc. <b> là từ khoá màu vàng.
    Khổ dọc 1080×1920 chỉ có vùng ngang 120–888, dọc 288–1248 không bị nút của ứng dụng che, nên chữ được căn giữa vùng đó."""
    top, px = (y or 17) if o.V else 5.5, (size or 96) if o.V else size_wide
    return f'<div class="ti" id="{uid}" style="top:{top}%;{"right:72px;" if o.V else ""}font-size:{px}px">{tall if o.V else wide}</div>'


def note(o, uid, html, wide, tall):
    """Nhãn nhỏ. wide, tall: vị trí CSS của từng khổ, ví dụ "left:5%;top:24%". Khổ dọc: left từ 120px, mép phải trong 780px, đáy trên 65%."""
    return f'<div class="no" id="{uid}" style="font-size:{38 if o.V else 30}px;{tall if o.V else wide}">{html}</div>'


def lead(o, uid, html, wide, tall):
    """Nhãn có đường chỉ tới một điểm của mô hình. Đường chỉ có id riêng là uid + "-l"."""
    return (f'<svg id="{uid}-l" width="{o.W}" height="{o.H}" style="position:absolute;left:0;top:0;opacity:0">'
            f'<line stroke="{INK}" stroke-width="{9 if o.V else 8}" stroke-linecap="round"/>'
            f'<line stroke="{CREAM}" stroke-width="{4 if o.V else 3.5}" stroke-linecap="round"/>'
            f'<circle r="{11 if o.V else 9}" fill="{GOLD}" stroke="{INK}" stroke-width="4"/></svg>' + note(o, uid, html, wide, tall))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("status").set_defaults(run=status)
    item = sub.add_parser("install")
    item.add_argument("--yes", action="store_true", help="đồng ý tải")
    item.set_defaults(run=install)
    item = sub.add_parser("start")
    item.add_argument("slug")
    item.set_defaults(run=start)
    args = parser.parse_args()
    return args.run(args)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, OSError) as error:
        raise SystemExit(f"Lỗi mẫu 3D: {error}")
