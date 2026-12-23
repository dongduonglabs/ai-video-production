"""Chữ và nhãn của phim 3D khối đồ chơi. Mô hình, máy quay và chuyển động nằm ở assets/3d/canh.js.

Cả phim:     python3 hf/build_hf.py
Từng phần:   python3 hf/build_hf.py --only 1,2 --out tmp/segments/01     (chạy từ thư mục tập)
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "scripts"))
import hf_kit as kit
from hf_kit import cue
from toy3d import CREAM, GOLD, INK, LEAD, POP, STYLE, lead, stage, title

kit.configure(theme={"ink": INK, "accent": GOLD, "card": CREAM, "bg": "#79BDEB"}, tails={1: .5}, stage=stage(samples=24))
kit.load_scenes()


def s01(o, s):
    html = STYLE + title(o, "s01-a", "SẮT CHÌM, <b>TÀU SẮT NỔI?</b>", "SẮT CHÌM,<br><b>TÀU SẮT NỔI?</b>")
    C = {"hoi": cue(s, "tàu sắt")}
    return html, POP + 'pop("#s01-a",C.hoi); off("#s01-a",D-.2);', C


def s02(o, s):
    html = (STYLE + title(o, "s02-a", "NƯỚC <b>ĐẨY LÊN</b>", "NƯỚC <b>ĐẨY LÊN</b>", 18.6, 90)
            + lead(o, "s02-n", "Lực đẩy của nước", "left:70%;top:70%", "left:124px;top:61%"))
    C = {"day": cue(s, "đẩy")}
    js = POP + LEAD + """lead("s02-n","day"); pop("#s02-a",C.day); on("#s02-n",C.day+.3); on("#s02-n-l",C.day+.3);
for(const q of ["#s02-a","#s02-n","#s02-n-l"]) off(q,D-.2);"""
    return html, js, C


if __name__ == "__main__":
    kit.main([s01, s02])
