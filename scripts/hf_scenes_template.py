"""MẪU — chép thành 06_Projects/<slug>/hf/build_hf.py rồi viết các hàm cảnh theo storyboard đã duyệt.

Thứ tự trong video-cook (cách C), chạy từ thư mục gốc bộ công cụ trừ khi ghi khác:
  1. python3 scripts/make_vo.py 06_Projects/<slug>              giọng đọc + mốc từ (storyboard "Lời đọc")
  2. HyperFrames init hf/16x9 và hf/9x16 (xem skill video-cook), chép file này thành hf/build_hf.py
  3. (cd 06_Projects/<slug> && python3 hf/build_hf.py)          dựng HTML 2 khổ + tmp/scenes.json
  4. python3 scripts/layout_qa.py check / sheet …                kiểm tra bố cục, gửi bảng khung hình chờ duyệt
  5. python3 scripts/hf_post.py 06_Projects/<slug> --render      render + phụ đề + nhạc + −14 LUFS

Mỗi hàm cảnh nhận (o, s), trả (html, js, C). Xem docstring scripts/hf_kit.py để biết các hàm có sẵn.
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "scripts"))
import hf_kit as kit
from hf_kit import *  # noqa: F401,F403  lay, puppet, bg, kt, anc, veil, glow, sparkles, bokeh, center_of, cue, px…
# Mẫu Địa danh (place): cảnh bản đồ không series, dài từ 5,5 giây. Lời ngắn thì thêm nghỉ, vd. kit.configure(tails={2: 1.3}).
# from hf_map import map_journey
# def s02(o, s): return map_journey(o, "s02", "da-nang")

# Màu lấy từ bảng "Phong cách màu" trong 01_Brand/brand.md theo style: của storyboard (đây là pastel-dreamy).
INK, ACC, CREAM, PINK, BUTTER = "#4A4063", "#D9668F", "#FFF9F4", "#F7C6D9", "#FBE7A1"
# ink = chữ trên thẻ, card = nền thẻ. Hai phong cách kia dùng thẻ tối, chữ sáng:
#   vibrant      ink "#FFF8EC", accent "#FFC83D", card "#1E2A38"
#   teal-orange  ink "#FFF4E6", accent "#F28C28", card "#0B1A20"
kit.configure(theme={"ink": INK, "accent": ACC, "card": CREAM, "bg": CREAM})
kit.load_scenes()


def s01(o, s):
    p = o.pick                                   # p(giá_trị_16x9, giá_trị_9x16): bản dọc bố cục riêng
    A, B = "ten-vui", "ten-ngac-nhien"           # đổi thành tên ảnh nhân vật, không đuôi. Cách tạo: docs/characters.md
    L = {"a": p((35, 6, 58), (30, 34, 20)), "b": p((65, 6, 58), (70, 34, 20))}   # [tâm x %, đáy %, cỡ %]
    html = ('<div class="full" id="s01-cam">' + bg(o, "s01-bg", "bg-living-room")
            + puppet(o, "s01-a", A, *L["a"], z=12) + puppet(o, "s01-b", B, *L["b"], z=12)
            + '</div>' + kt(o, "s01-kt", 'Bạn có <b>BIẾT</b>?') + veil("s01-veil", BUTTER))
    C = {"biet": cue(s, "biết")}               # mốc: giây bắt đầu đọc chữ "biết" trong cảnh
    js = """
tl.fromTo("#s01-a",{x:-W*0.4,opacity:0},{x:0,opacity:1,duration:.45,ease:"back.out(1.3)"},0);
tl.fromTo("#s01-b",{x:W*0.4,opacity:0},{x:0,opacity:1,duration:.45,ease:"back.out(1.3)"},0.2);
tl.fromTo("#s01-kt",{opacity:0,y:18},{opacity:1,y:0,duration:.35,ease:"power2.out"},C.biet);
// Nhân vật có rig.json thì thêm: wig(tl,"#s01-a-tail",9,.45,0.6,D-.6); blink(tl,"#s01-b-blink",[1.2,2.8]);
tl.fromTo("#s01-veil",{opacity:0},{opacity:1,duration:.25,ease:"none"},D-.3);
"""
    return html, js, C


def s02(o, s):
    html = (f'<div class="full" style="background:{PINK}"></div>'
            + kt(o, "s02-kt", 'Theo dõi<br>để biết thêm!', top=o.pick(420, 760)))   # tự ghi chỗ xuống dòng
    js = """
tl.fromTo("#s02-kt",{scale:.6,opacity:0},{scale:1,opacity:1,duration:.5,ease:"back.out(2)"},0.1);
"""
    return html, js, {}


SCENES = [s01, s02]            # đúng số cảnh trong storyboard (mỗi cảnh một file giọng tmp/vo/wb/sNN)

if __name__ == "__main__":
    kit.main(SCENES)
