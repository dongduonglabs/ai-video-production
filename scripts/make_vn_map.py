"""Dựng dữ liệu bản đồ Việt Nam dùng chung từ Natural Earth 1:10m (TopoJSON của gói npm world-atlas).

    python3 scripts/make_vn_map.py <countries-10m.json>     → 02_Assets/Maps/vietnam/vn-map.json

Chỉ cần chạy lại khi muốn đổi độ chi tiết / vùng cắt. File nguồn (3,7 MB) không đưa lên git; tải từ
https://cdn.jsdelivr.net/npm/world-atlas@2.0.2/countries-10m.json (Natural Earth: public domain; gói: ISC).

Quy ước bắt buộc với bản đồ Việt Nam (xem 02_Assets/Maps/vietnam/README.md):
  - quần đảo Hoàng Sa và Trường Sa thuộc Việt Nam: tô cùng màu Việt Nam, có nhãn;
  - Natural Earth gán Hoàng Sa vào "China" và tách Trường Sa thành "Spratly Is." → tách ra, đưa về Việt Nam;
  - bỏ "Scarborough Reef"; vùng biển ghi "Biển Đông".
"""
import json, math, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "02_Assets/Maps/vietnam/vn-map.json")
CLIP = (84.0, -9.0, 133.0, 31.0)                 # lon0, lat0, lon1, lat1 — đủ rộng cho khung 16:9 và lúc camera trượt
HOANG_SA_BOX = (110.8, 15.4, 113.2, 17.4)
TRUONG_SA_BOX = (111.0, 6.5, 116.5, 12.0)
# Natural Earth chỉ có ~12 đảo ở Trường Sa — bổ sung các đảo chính theo toạ độ gần đúng (±0,05°, đủ cho bản đồ minh hoạ)
TRUONG_SA_EXTRA = [(111.917, 8.645),   # đảo Trường Sa
                   (114.331, 11.430),  # Song Tử Tây
                   (114.329, 9.884),   # Sinh Tồn
                   (114.478, 10.377),  # Sơn Ca
                   (112.915, 7.893),   # An Bang
                   (113.695, 8.958),   # Phan Vinh
                   (112.250, 8.850)]   # Đá Tây
TOL = {"VN": 0.006, "_": 0.02}                   # độ đơn giản hoá (độ) — VN chi tiết hơn
NAMES = {"Vietnam": "VN", "China": "CN", "Laos": "LA", "Cambodia": "KH", "Thailand": "TH", "Myanmar": "MM",
         "Malaysia": "MY", "Philippines": "PH", "Taiwan": "TW", "Indonesia": "ID", "Brunei": "BN"}
DROP = {"Spratly Is.", "Scarborough Reef"}


def decode(topo):
    tf = topo["transform"]; sx, sy = tf["scale"]; tx, ty = tf["translate"]
    arcs = []
    for arc in topo["arcs"]:
        x = y = 0; pts = []
        for dx, dy in arc:
            x += dx; y += dy; pts.append((x * sx + tx, y * sy + ty))
        arcs.append(pts)

    def ring(idx):
        out = []
        for i in idx:
            a = arcs[i] if i >= 0 else arcs[~i][::-1]
            out.extend(a if not out else a[1:])
        return out

    res = {}
    for g in topo["objects"]["countries"]["geometries"]:
        name = g["properties"]["name"]
        polys = [g["arcs"]] if g["type"] == "Polygon" else (g["arcs"] if g["type"] == "MultiPolygon" else [])
        res[name] = [[ring(r) for r in poly] for poly in polys]
    return res


def clip_ring(pts, box):
    x0, y0, x1, y1 = box
    edges = [(lambda p: p[0] >= x0, lambda a, b: _ix(a, b, x=x0)), (lambda p: p[0] <= x1, lambda a, b: _ix(a, b, x=x1)),
             (lambda p: p[1] >= y0, lambda a, b: _ix(a, b, y=y0)), (lambda p: p[1] <= y1, lambda a, b: _ix(a, b, y=y1))]
    out = pts
    for inside, inter in edges:
        if not out:
            break
        src, out = out, []
        prev = src[-1]
        for cur in src:
            if inside(cur):
                if not inside(prev):
                    out.append(inter(prev, cur))
                out.append(cur)
            elif inside(prev):
                out.append(inter(prev, cur))
            prev = cur
    return out


def _ix(a, b, x=None, y=None):
    if x is not None:
        t = (x - a[0]) / (b[0] - a[0]); return (x, a[1] + t * (b[1] - a[1]))
    t = (y - a[1]) / (b[1] - a[1]); return (a[0] + t * (b[0] - a[0]), y)


def simplify_ring(pts, tol):
    """Vòng kín (điểm đầu = cuối): tách tại điểm xa nhất rồi đơn giản hoá hai nửa."""
    if pts[0] != pts[-1]:
        pts = pts + [pts[0]]
    k = max(range(len(pts)), key=lambda i: (pts[i][0] - pts[0][0]) ** 2 + (pts[i][1] - pts[0][1]) ** 2)
    return simplify(pts[:k + 1], tol) + simplify(pts[k:], tol)[1:]


def simplify(pts, tol):
    if len(pts) < 3:
        return pts
    keep = [False] * len(pts); keep[0] = keep[-1] = True
    stack = [(0, len(pts) - 1)]
    while stack:
        i, j = stack.pop()
        ax, ay = pts[i]; bx, by = pts[j]; dx, dy = bx - ax, by - ay; L = math.hypot(dx, dy) or 1e-12
        best, bi = -1, -1
        for k in range(i + 1, j):
            d = abs(dy * (pts[k][0] - ax) - dx * (pts[k][1] - ay)) / L
            if d > best:
                best, bi = d, k
        if best > tol:
            keep[bi] = True; stack += [(i, bi), (bi, j)]
    return [p for p, k in zip(pts, keep) if k]


def bbox(pts):
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    return min(xs), min(ys), max(xs), max(ys)


def inside(box, pt):
    return box[0] <= pt[0] <= box[2] and box[1] <= pt[1] <= box[3]


def centroid(pts):
    return (sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts))


def main(src):
    geo = decode(json.load(open(src, encoding="utf-8")))
    out = {"VN": [], "_neighbors": {}}
    hoang_sa, truong_sa = [], []
    for name, polys in geo.items():
        code = NAMES.get(name)
        for poly in polys:
            outer = poly[0]
            c = centroid(outer)
            if name == "Spratly Is." or (code in ("CN", "VN", "TW") and inside(TRUONG_SA_BOX, c)):
                truong_sa.append(c); continue
            if code in ("CN", "VN", "TW") and inside(HOANG_SA_BOX, c):
                hoang_sa.append(c); continue
            if name in DROP:
                continue
            code = code or name
            for k, r in enumerate(poly):
                rc = clip_ring(r, CLIP)
                if len(rc) < 3:
                    continue
                rs = simplify_ring(rc, TOL.get(code, TOL["_"]))
                b = bbox(rs)
                if len(rs) < 4 or (b[2] - b[0]) * (b[3] - b[1]) < (0.00002 if code == "VN" else 0.002):
                    continue
                ring = [[round(x, 3), round(y, 3)] for x, y in rs]
                (out["VN"] if code == "VN" else out["_neighbors"].setdefault(code, [])).append(ring)
    data = {
        "_note": "Natural Earth 1:10m (public domain) qua world-atlas 2.0.2 (ISC). Toạ độ [kinh độ, vĩ độ]. "
                 "Hoàng Sa, Trường Sa thuộc Việt Nam (tách khỏi 'China' / 'Spratly Is.' của Natural Earth). "
                 "Sinh bởi scripts/make_vn_map.py — không sửa tay.",
        "lat0": 16.0,
        "vn": out["VN"],
        "neighbors": out["_neighbors"],
        "hoang_sa": [[round(x, 3), round(y, 3)] for x, y in sorted(hoang_sa)],
        "truong_sa": [[round(x, 3), round(y, 3)] for x, y in sorted(truong_sa + TRUONG_SA_EXTRA)],
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump(data, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    n = lambda rings: sum(len(r) for r in rings)
    print(f"VN {len(data['vn'])} vòng / {n(data['vn'])} điểm; láng giềng: "
          + ", ".join(f"{k} {n(v)}" for k, v in data["neighbors"].items()))
    print(f"Hoàng Sa {len(data['hoang_sa'])} đảo, Trường Sa {len(data['truong_sa'])} đảo → {os.path.relpath(OUT, ROOT)} "
          f"({os.path.getsize(OUT) // 1024} KB)")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    main(sys.argv[1])
