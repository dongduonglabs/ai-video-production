"""Bản đồ Việt Nam + hành trình + dòng thời gian cho HyperFrames (cách C) — dùng cùng scripts/hf_kit.py.

    from hf_map import *        # map_journey, timeline, place, pick_origin, pick_vehicle, configure_map

map_journey(o, id, to, frm=None, vehicle=None, t0=.3, travel=2.6, zoom=2.4) -> (html, js, C)
    Bản đồ cả nước → ghim điểm đi → đường đi vẽ dần, xe / máy bay chạy theo → ghim điểm đến → camera zoom vào
    điểm đến → nhãn tên. frm=None: tự chọn Hà Nội hoặc TP. Hồ Chí Minh (gần hơn). vehicle=None: dưới 300 km đi xe,
    xa hơn hoặc ra đảo thì bay. Điểm đến là chính nơi khởi hành: chỉ ghim và zoom, không vẽ đường hay xe ("local").
    vehicle="img:<file>" dùng ảnh riêng (vd. nhân vật lái xe), không xoay.
    C = {"start", "arrive", "zoomed"}: giây trong cảnh, để khớp lời đọc (truyền t0 / travel từ cue()).
timeline(o, id, items, times) -> (html, js)
    items = [("1306", "…"), …] (3–5 mốc), times = giây hiện từng mốc. 16:9 ngang, 9:16 dọc.

Dữ liệu: 02_Assets/Maps/vietnam/vn-map.json (sinh bởi scripts/make_vn_map.py) và places.json (điểm cắm ghim).
Luật bản đồ (02_Assets/Maps/vietnam/README.md): luôn có Hoàng Sa, Trường Sa (cùng màu Việt Nam, có nhãn) và
"Biển Đông" — map_journey vẽ sẵn; không tắt.
"""
import json, math, os

from hf_kit import KIT_ROOT, THEME, px, stage

MAP_DIR = os.path.join(KIT_ROOT, "02_Assets/Maps/vietnam")
MAP = {"sea": "#BFE3F2", "land": "#ECE5D8", "border": "#FFFFFF", "vn": "#FFD978", "coast": "#C9A23A",
       "route": None, "pin": None, "label": None, "sea_label": "#2B5F7A"}   # None → theo THEME (accent / ink)
VN_VIEW = (102.1, 8.0, 116.2, 23.5)          # khung cả nước (gồm Trường Sa) — 16:9
VN_VIEW_V = (102.1, 8.0, 115.5, 23.5)        # 9:16
QL1A = ["ha-noi", "ninh-binh", "thanh-hoa", "vinh", "ha-tinh", "dong-hoi", "dong-ha", "hue", "da-nang", "tam-ky",
        "quang-ngai", "quy-nhon", "tuy-hoa", "nha-trang", "phan-rang", "phan-thiet", "bien-hoa", "tp-ho-chi-minh",
        "my-tho", "vinh-long", "can-tho", "soc-trang", "bac-lieu", "ca-mau"]
HUBS = ("ha-noi", "tp-ho-chi-minh")
CAR_MAX_KM = 300
OFFSHORE = {"phu-quoc", "con-dao", "ly-son", "co-to"}   # không vẽ xe chạy qua mặt biển
SHORT = {"TP. Hồ Chí Minh": "TP.HCM"}        # nhãn điểm đi: tên đủ che mất các đảo Trường Sa ở 9:16
_DATA = {}


def configure_map(**colors):
    """configure_map(sea=, land=, border=, vn=, coast=, route=, pin=, label=, sea_label=) — màu theo style."""
    MAP.update(colors)


def _c(k):
    return MAP[k] or {"route": THEME["accent"], "pin": THEME["accent"], "label": THEME["ink"]}[k]


def _data():
    if not _DATA:
        with open(os.path.join(MAP_DIR, "vn-map.json"), encoding="utf-8") as source:
            geometry = json.load(source)
        with open(os.path.join(MAP_DIR, "places.json"), encoding="utf-8") as source:
            places = {k: v for k, v in json.load(source).items() if not k.startswith("_")}
        _DATA.update(map=geometry, places=places)
    return _DATA


def place(p):
    """'da-nang' hoặc ("Tên", vĩ độ, kinh độ) → (tên, vĩ độ, kinh độ)."""
    if isinstance(p, (tuple, list)):
        return tuple(p)
    pl = _data()["places"]
    if p not in pl:
        raise SystemExit(f"không có điểm '{p}' trong 02_Assets/Maps/vietnam/places.json — thêm vào, hoặc truyền (tên, vĩ độ, kinh độ)")
    return tuple(pl[p])


def km(a, b):
    (_, la1, lo1), (_, la2, lo2) = place(a), place(b)
    f1, f2 = math.radians(la1), math.radians(la2)
    h = math.sin((f2 - f1) / 2) ** 2 + math.cos(f1) * math.cos(f2) * math.sin(math.radians(lo2 - lo1) / 2) ** 2
    return 6371 * 2 * math.asin(math.sqrt(h))


def pick_origin(to):
    return min(HUBS, key=lambda h: km(h, to))


def pick_vehicle(frm, to):
    distance = km(frm, to)
    if distance == 0:
        return "local"
    offshore = any(isinstance(p, str) and p in OFFSHORE for p in (frm, to))
    return "car" if distance < CAR_MAX_KM and not offshore else "plane"


class Proj:
    """Chiếu kinh/vĩ độ → px: equirectangular, co theo cos(vĩ độ chuẩn), khớp vùng ext vào khung area."""
    def __init__(self, o, area=None, ext=None):
        ext = ext or (VN_VIEW_V if o.V else VN_VIEW)
        lat0 = _data()["map"]["lat0"]; self.cf = math.cos(math.radians(lat0))
        ax0, ay0, ax1, ay1 = area or default_area(o)
        lo0, la0, lo1, la1 = ext
        self.k = min((ax1 - ax0) / ((lo1 - lo0) * self.cf), (ay1 - ay0) / (la1 - la0))
        self.cx, self.cy = (lo0 + lo1) / 2, (la0 + la1) / 2
        self.sx, self.sy = (ax0 + ax1) / 2, (ay0 + ay1) / 2

    def __call__(self, lon, lat):
        return self.sx + (lon - self.cx) * self.cf * self.k, self.sy - (lat - self.cy) * self.k


def default_area(o):
    """Vùng đặt cả nước (nền bản đồ được phép nằm dưới dải phụ đề; nhãn và ghim thì không). 9:16 lệch trái để
    Trường Sa và nhãn của nó tránh cột nút TikTok bên phải."""
    return (o.W * 0.30, o.H * 0.16, o.W * 0.70, o.H * 0.86) if not o.V else (0, o.H * 0.16, o.W * 0.80, o.H * 0.63)


def _ring_d(ring, P):
    pts = [P(x, y) for x, y in ring]
    return "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in pts) + "Z"


def _map_svg(o, P, id):
    d = _data()["map"]
    land = "".join(_ring_d(r, P) for rs in d["neighbors"].values() for r in rs)
    vn = "".join(_ring_d(r, P) for r in d["vn"])
    isl = "".join(f'<circle cx="{P(x, y)[0]:.1f}" cy="{P(x, y)[1]:.1f}" r="{max(1.6, P.k * 0.045):.1f}"/>'
                  for x, y in d["hoang_sa"] + d["truong_sa"])
    fs = max(36, P.k * 0.6)

    def lab(text, lon, lat, color, size, anchor="middle", italic=False):
        x, y = P(lon, lat)
        st = "font-style:italic;" if italic else ""
        return (f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{anchor}" style="font-size:{size:.0f}px;fill:{color};{st}'
                f'paint-order:stroke;stroke:{MAP["sea"]};stroke-width:{size * 0.18:.1f}px">{text}</text>')
    dl = fs * 0.8 * 1.05 / P.k                       # một dòng chữ, đổi ra độ vĩ
    # 9:16: vùng chữ an toàn TikTok 120–888 px ngang, 288–1248 px dọc, hẹp còn ≤ 780 px phía dưới 840 px —
    # default_area() đặt bản đồ đủ cao để nhãn nằm sát nhóm đảo mà vẫn trong vùng đó.
    if o.V:      # Trường Sa: nhãn canh phải theo mép phải nhóm đảo, ngay phía trên
        hs, ts, bd, ta = (111.95, 17.25), (115.0, 11.75), (111.8, 14.2), "end"
    else:
        hs, ts, bd, ta = (112.0, 17.4), (114.3, 11.75), (111.6, 14.0), "middle"
    labels = (lab("QĐ. Hoàng Sa", hs[0], hs[1] + dl, _c("label"), fs * 0.8) + lab("(Việt Nam)", hs[0], hs[1], _c("label"), fs * 0.62)
              + lab("QĐ. Trường Sa", ts[0], ts[1] + dl, _c("label"), fs * 0.8, ta) + lab("(Việt Nam)", ts[0], ts[1], _c("label"), fs * 0.62, ta)
              + lab("Biển Đông", bd[0], bd[1], MAP["sea_label"], fs * 1.05, italic=True))
    return (f'<svg class="ov" id="{id}-map" viewBox="0 0 {o.W} {o.H}" style="overflow:visible">'
            f'<rect x="{-o.W}" y="{-o.H}" width="{3 * o.W}" height="{3 * o.H}" fill="{MAP["sea"]}"/>'
            f'<path d="{land}" fill="{MAP["land"]}" stroke="{MAP["border"]}" stroke-width="{max(1, P.k * 0.03):.1f}" stroke-linejoin="round"/>'
            f'<path d="{vn}" fill="{MAP["vn"]}" stroke="{MAP["coast"]}" stroke-width="{max(1.2, P.k * 0.04):.1f}" stroke-linejoin="round"/>'
            f'<g fill="{MAP["vn"]}" stroke="{MAP["coast"]}" stroke-width="{max(0.8, P.k * 0.02):.1f}">{isl}</g>'
            f'<g id="{id}-labs" style="font-family:MontEB,sans-serif">{labels}</g>')


def _route(frm, to, vehicle):
    """Danh sách (lon, lat) dày đặc của đường đi."""
    a, b = place(frm), place(to)
    if vehicle == "car" and isinstance(frm, str) and isinstance(to, str) and frm in QL1A and to in QL1A:
        i, j = QL1A.index(frm), QL1A.index(to)
        ids = QL1A[i:j + 1] if i <= j else QL1A[j:i + 1][::-1]
        ctrl = [(place(k)[2], place(k)[1]) for k in ids]
        return _catmull(ctrl, 10)
    (lo1, la1), (lo2, la2) = (a[2], a[1]), (b[2], b[1])
    dx, dy = lo2 - lo1, la2 - la1
    bow = 0.22 if vehicle == "plane" else 0.08
    nx, ny = dy, -dx                                    # pháp tuyến; chọn phía đông (ra biển)
    if nx < 0:
        nx, ny = -nx, -ny
    cxp, cyp = (lo1 + lo2) / 2 + nx * bow, (la1 + la2) / 2 + ny * bow
    return [((1 - t) ** 2 * lo1 + 2 * (1 - t) * t * cxp + t * t * lo2, (1 - t) ** 2 * la1 + 2 * (1 - t) * t * cyp + t * t * la2)
            for t in (k / 60 for k in range(61))]


def _catmull(pts, n):
    if len(pts) < 3:
        return pts
    P = [pts[0]] + pts + [pts[-1]]; out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for k in range(n):
            t = k / n; t2, t3 = t * t, t * t * t
            out.append(tuple(0.5 * (2 * p1[c] + (-p0[c] + p2[c]) * t + (2 * p0[c] - 5 * p1[c] + 4 * p2[c] - p3[c]) * t2
                                    + (-p0[c] + 3 * p1[c] - 3 * p2[c] + p3[c]) * t3) for c in (0, 1)))
    out.append(pts[-1])
    return out


def _resample(pts, n):
    seg = [math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1)]
    L = sum(seg) or 1e-9; out = []; acc = 0; i = 0
    for k in range(n + 1):
        target = L * k / n
        while i < len(seg) - 1 and acc + seg[i] < target:
            acc += seg[i]; i += 1
        f = 0 if seg[i] == 0 else (target - acc) / seg[i]
        out.append((pts[i][0] + (pts[i + 1][0] - pts[i][0]) * f, pts[i][1] + (pts[i + 1][1] - pts[i][1]) * f))
    return out


PLANE = ('<svg viewBox="-50 -50 100 100"><path d="M46 0 L30 -5 L8 -6 L-12 -40 L-22 -40 L-10 -6 L-30 -5 L-40 -18 L-48 -18 '
         'L-42 0 L-48 18 L-40 18 L-30 5 L-10 6 L-22 40 L-12 40 L8 6 L30 5 Z" fill="{c}" stroke="#fff" stroke-width="4" '
         'stroke-linejoin="round"/></svg>')
CAR = ('<svg viewBox="-50 -50 100 100"><rect x="-44" y="-24" width="88" height="48" rx="16" fill="{c}" stroke="#fff" '
       'stroke-width="4"/><rect x="6" y="-18" width="18" height="36" rx="6" fill="#fff" opacity=".85"/>'
       '<rect x="-30" y="-18" width="14" height="36" rx="6" fill="#fff" opacity=".6"/></svg>')


def map_journey(o, id, to, frm=None, vehicle=None, t0=0.3, travel=2.6, zoom=2.4, area=None, size=None, focus=None):
    frm = frm or pick_origin(to)
    vehicle = "local" if km(frm, to) == 0 else vehicle or pick_vehicle(frm, to)
    local = vehicle == "local"
    travel, hold = (0, 1.2) if local else (travel, 0)          # giữ khung cả nước đủ lâu để đọc nhãn biển đảo
    P = Proj(o, area)
    route = [P(x, y) for x, y in _route(frm, to, vehicle)]
    pts = _resample(route, 48)
    (fx, fy), (tx, ty) = pts[0], pts[-1]
    t_draw = t0 + 0.45; t_arr = round(t_draw + travel, 3); t_zoom = round(t_arr + 0.15 + hold, 3); t_done = round(t_zoom + 0.9, 3)
    S = size or o.H * (0.055 if not o.V else 0.04)
    # camera: điểm đến về giữa vùng bản đồ (hoặc focus=(x,y) px)
    A = area or default_area(o)
    fcx, fcy = focus or (o.pick(o.W / 2, o.W * 0.62), (A[1] + A[3]) / 2)
    cam_x, cam_y = fcx - zoom * tx, fcy - zoom * ty
    route_d = "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in route)
    pin_r = max(7, P.k * 0.22)
    # góc quay theo tiếp tuyến (không nhảy 360°)
    ang, prev = [], None
    for k in range(len(pts)):
        a_, b_ = pts[max(0, k - 1)], pts[min(len(pts) - 1, k + 1)]
        a = math.degrees(math.atan2(b_[1] - a_[1], b_[0] - a_[0]))
        if prev is not None:
            while a - prev > 180: a -= 360
            while a - prev < -180: a += 360
        ang.append(a); prev = a
    img = vehicle.startswith("img:")
    flip = -1 if tx < fx else 1
    frames = ",".join(f'{{x:{x - S / 2:.1f},y:{y - S / 2:.1f}{"" if img else f",rotation:{r:.1f}"},duration:{travel / (len(pts) - 1):.4f}}}'
                      for (x, y), r in zip(pts[1:], ang[1:]))
    if local:
        veh = ""
    elif img:
        f = vehicle[4:]; stage(f)
        veh = f'<img src="assets/img/{f}.png" alt="" style="width:100%;height:100%;object-fit:contain;transform:scaleX({flip})">'
    else:
        veh = (PLANE if vehicle == "plane" else CAR).format(c=_c("route"))
    name_from, name_to = place(frm)[0], place(to)[0]
    pin = lambda pid, x, y: (f'<g id="{pid}" transform="translate({x:.1f} {y:.1f})"><circle r="{pin_r * 1.9:.1f}" fill="{_c("pin")}" opacity=".25" id="{pid}-ring"/>'
                             f'<circle r="{pin_r:.1f}" fill="{_c("pin")}" stroke="#fff" stroke-width="{pin_r * 0.35:.1f}"/></g>')
    chip_fs = o.pick(40, 44)
    lo, hi = o.pick((o.W * 0.04, o.W * 0.96), (120, 888))       # bề ngang cho nhãn, 9:16 theo vùng an toàn TikTok
    lb_fs = min(o.pick(72, 76), int((hi - lo) / (len(name_to) * 0.62 + 1.7)))
    lb_w = len(name_to) * lb_fs * 0.62 + 1.7 * lb_fs; off = zoom * pin_r * 2.4
    mid = lambda right: min(max(fcx, lo + lb_w / 2), right - lb_w / 2)
    spots = [(mid(hi), fcy - off - lb_fs, "center")]                                          # trên ghim
    low = o.pick(hi, 780)                        # 9:16: từ 840 px trở xuống chữ tránh cột nút bên phải của TikTok
    if lb_w <= low - lo:
        spots.append((mid(low), fcy + off + lb_fs, "center"))                                 # dưới ghim
    if fcx - off - lb_w >= lo:                   # đủ chỗ → ưu tiên bên trái ghim (phía đất liền)
        spots.insert(0, (fcx - off, fcy, "flex-end"))
    ox, oy = cam_x + zoom * fx, cam_y + zoom * fy                                             # ghim điểm đi sau khi zoom

    def hides(spot):
        x = spot[0] - (lb_w / 2 if spot[2] == "flex-end" else 0)
        return not local and abs(ox - x) < lb_w / 2 + off / 2 and abs(oy - spot[1]) < lb_fs + off / 2

    lx, ly, side = next((spot for spot in spots if not hides(spot)), spots[0])
    lb_pos = f"left:{px(lx)};top:{px(ly)};justify-content:{side}"
    html = (f'<div class="full" id="{id}-cam" style="transform-origin:0 0">'
            + _map_svg(o, P, id)
            + ("" if local else
               f'<path id="{id}-route" d="{route_d}" fill="none" stroke="{_c("route")}" stroke-width="{max(4, P.k * 0.12):.1f}" '
               f'stroke-linecap="round" opacity=".95"/>' + pin(f"{id}-pa", fx, fy))
            + pin(f"{id}-pb", tx, ty) + '</svg>'
            + ("" if local else f'<div id="{id}-veh" style="position:absolute;left:0;top:0;width:{px(S)};height:{px(S)};z-index:20">{veh}</div>')
            + '</div>'
            + ("" if local else f'<div class="anc" style="left:{px(fx + (S if fx < o.W * .8 else -S))};top:{px(fy)};justify-content:{"flex-start" if fx < o.W * .8 else "flex-end"};z-index:30">'
              f'<div class="chip" id="{id}-la" style="font-size:{chip_fs}px">{SHORT.get(name_from, name_from)}</div></div>')
            + f'<div class="anc" style="{lb_pos};z-index:30">'
              f'<div class="kt" id="{id}-lb" style="font-size:{lb_fs}px;white-space:nowrap">{name_to}</div></div>')
    js = "" if local else f"""
tl.set("#{id}-veh",{{x:{fx - S / 2:.1f},y:{fy - S / 2:.1f}{"" if img else f",rotation:{ang[0]:.1f}"},opacity:0}},0);
tl.fromTo("#{id}-pa",{{scale:0,transformOrigin:"50% 50%"}},{{scale:1,duration:.4,ease:"back.out(3)"}},{t0});
tl.fromTo("#{id}-la",{{opacity:0,y:10}},{{opacity:1,y:0,duration:.3}},{t0 + 0.1});
tl.fromTo("#{id}-pa-ring",{{scale:.6,opacity:.5,transformOrigin:"50% 50%"}},{{scale:1.8,opacity:0,duration:.9,repeat:1,ease:"power1.out"}},{t0 + 0.2});
(()=>{{const el=document.querySelector("#{id}-route");const L=el.getTotalLength();
tl.fromTo(el,{{attr:{{"stroke-dasharray":"0 "+L}}}},{{attr:{{"stroke-dasharray":L+" 0"}},duration:{travel},ease:"none"}},{t_draw});}})();
tl.to("#{id}-veh",{{opacity:1,duration:.2}},{t_draw - 0.1});
tl.to("#{id}-veh",{{keyframes:[{frames}],ease:"none"}},{t_draw});
tl.to("#{id}-la",{{opacity:0,duration:.2}},{t_arr});
tl.to("#{id}-veh",{{opacity:0,scale:.6,duration:.35}},{t_zoom + 0.3});
"""
    js += f"""
tl.fromTo("#{id}-pb",{{scale:0,transformOrigin:"50% 50%"}},{{scale:1,duration:.45,ease:"back.out(3)"}},{t_arr - 0.1});
tl.fromTo("#{id}-pb-ring",{{scale:.6,opacity:.5,transformOrigin:"50% 50%"}},{{scale:1.9,opacity:0,duration:1,repeat:-1,ease:"power1.out"}},{t_arr});
tl.to("#{id}-labs",{{opacity:0,duration:.4}},{t_zoom});
tl.to("#{id}-cam",{{x:{cam_x:.1f},y:{cam_y:.1f},scale:{zoom},duration:.9,ease:"power2.inOut"}},{t_zoom});
tl.fromTo("#{id}-lb",{{opacity:0,scale:.7}},{{opacity:1,scale:1,duration:.45,ease:"back.out(2)"}},{t_done - 0.2});
"""
    return html, js, {"start": t_draw, "arrive": t_arr, "zoomed": t_done, "from": name_from, "to": name_to,
                      "vehicle": vehicle, "km": round(km(frm, to))}


def timeline(o, id, items, times, top=None, bottom=None):
    """Dòng thời gian 3–5 mốc. 16:9: ngang; 9:16: dọc, bắt đầu ở top (mặc định 26% — dưới tiêu đề một dòng;
    tiêu đề 2 dòng thì truyền top lớn hơn). Nằm trên dải phụ đề."""
    n = len(items); acc = THEME["accent"]
    if o.V:      # 9:16: một dòng ~ (bề rộng ô) / (0,6 × cỡ chữ); ô kết thúc ở x 780 px (vùng an toàn TikTok)
        lim = int((o.W * 0.722 - 0.161 * o.W - 48) / (40 * 0.6))
    else:        # 16:9: tối đa 2 dòng trong ô rộng (0,84 W / n)
        lim = int(2 * 0.9 * ((o.W * 0.84 / n - 24 - 40) / (36 * 0.6)))
    for yr, txt in items:
        if "<br>" not in txt and len(txt) > lim:
            print(f"⚠️  timeline {id}: '{txt}' dài {len(txt)} ký tự (> {lim}) — dễ rớt một chữ xuống dòng; rút gọn hoặc tự ghi <br>")
    css = (f'<style>#root .tl-y{{font-size:{o.pick(56, 60)}px;color:{THEME["ink"]};line-height:1}}'
           f'#root .tl-t{{font-size:{o.pick(36, 40)}px;line-height:1.2;color:{THEME["ink"]};background:{THEME["card"]};border-radius:18px;padding:.35em .55em}}'
           f'#root .tl-d{{position:absolute;width:26px;height:26px;margin:-13px 0 0 -13px;border-radius:50%;background:{acc};border:5px solid #fff}}</style>')
    out = [css]; js = []
    if not o.V:
        y = top or o.H * 0.36; x0, x1 = o.W * 0.08, o.W * 0.92; cw = (x1 - x0) / n
        out.append(f'<div id="{id}-ln" style="position:absolute;left:{px(x0)};top:{px(y - 4)};width:{px(x1 - x0)};height:8px;border-radius:4px;background:{THEME["ink"]};opacity:.75;transform-origin:0 50%"></div>')
        for i, (yr, txt) in enumerate(items):
            cx = x0 + cw * (i + 0.5)
            out.append(f'<div class="tl-d" id="{id}-d{i}" style="left:{px(cx)};top:{px(y)}"></div>')
            out.append(f'<div class="tl-y" id="{id}-y{i}" style="position:absolute;left:{px(cx - cw / 2)};width:{px(cw)};top:{px(y - 92)};text-align:center">{yr}</div>')
            out.append(f'<div id="{id}-x{i}" style="position:absolute;left:{px(cx - cw / 2 + 12)};width:{px(cw - 24)};top:{px(y + 40)};text-align:center">'
                       f'<span class="tl-t" style="display:inline-block">{txt}</span></div>')
            js.append(f'tl.to("#{id}-ln",{{scaleX:{(i + 1) / n:.3f},duration:.45,ease:"power2.out"}},{times[i] - 0.25:.3f});')
        js.insert(0, f'tl.set("#{id}-ln",{{scaleX:0}},0);')
    else:
        y0 = top or o.H * 0.24; y1 = bottom or o.H * 0.65; x = o.W * 0.13
        nl = [txt.count("<br>") + 1 if "<br>" in txt else math.ceil(len(txt) / lim) for _, txt in items]
        hts = [30 + 40 + k * 48 + 27 for k in nl]                  # nửa trên năm + tới ô chữ + dòng chữ + đệm
        gap = (y1 - y0 - sum(hts)) / max(1, n - 1) if n > 1 else 0
        if gap < 16:
            print(f"⚠️  timeline {id}: {n} mốc ({sum(nl)} dòng chữ) không vừa từ {y0:.0f} tới {y1:.0f} px — bớt mốc hoặc rút gọn chữ")
            gap = 16
        gap = min(gap, 80); cys = []; yy = y0 + 30
        for h in hts:
            cys.append(yy); yy += h + gap
        out.append(f'<div id="{id}-ln" style="position:absolute;left:{px(x - 4)};top:{px(y0)};width:8px;height:{px(cys[-1] - y0 + 10)};border-radius:4px;background:{THEME["ink"]};opacity:.75;transform-origin:50% 0"></div>')
        for i, (yr, txt) in enumerate(items):
            cy = cys[i]
            out.append(f'<div class="tl-d" id="{id}-d{i}" style="left:{px(x)};top:{px(cy)}"></div>')
            out.append(f'<div class="tl-y" id="{id}-y{i}" style="position:absolute;left:{px(x + 40)};top:{px(cy - 30)}">{yr}</div>')
            out.append(f'<div id="{id}-x{i}" style="position:absolute;left:{px(x + 34)};width:{px(o.W * 0.722 - x - 34)};top:{px(cy + 40)}">'
                       f'<span class="tl-t" style="display:inline-block">{txt}</span></div>')
            js.append(f'tl.to("#{id}-ln",{{scaleY:{(i + 1) / n:.3f},duration:.45,ease:"power2.out"}},{times[i] - 0.25:.3f});')
        js.insert(0, f'tl.set("#{id}-ln",{{scaleY:0}},0);')
    for i in range(n):
        t = times[i]
        js.append(f'tl.fromTo("#{id}-d{i}",{{scale:0}},{{scale:1,duration:.35,ease:"back.out(3)"}},{t:.3f});')
        js.append(f'tl.fromTo("#{id}-y{i}",{{opacity:0,y:{o.pick(16, 0)},x:{o.pick(0, -16)}}},{{opacity:1,y:0,x:0,duration:.35,ease:"power2.out"}},{t + 0.05:.3f});')
        js.append(f'tl.fromTo("#{id}-x{i}",{{opacity:0,y:14}},{{opacity:1,y:0,duration:.35,ease:"power2.out"}},{t + 0.15:.3f});')
    return "".join(out), "\n".join(js)
