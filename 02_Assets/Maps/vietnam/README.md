# Bản đồ Việt Nam dùng chung

| File | Nội dung |
|---|---|
| `vn-map.json` | Đường bờ biển + biên giới Việt Nam và các nước xung quanh, đảo Hoàng Sa, Trường Sa. Sinh bởi `scripts/make_vn_map.py` từ Natural Earth 1:10m — **không sửa tay** |
| `places.json` | Điểm cắm ghim: `id → [tên hiển thị, vĩ độ, kinh độ]` (thành phố, địa danh du lịch) |

Dùng trong HyperFrames (cách C) qua `scripts/hf_map.py`: `map_journey()` (bản đồ → đường đi → zoom vào điểm đến) và
`timeline()` (dòng thời gian). Ví dụ trong `scripts/hf_scenes_template.py`.

## Quy tắc bắt buộc khi đăng bản đồ Việt Nam
- **Luôn có quần đảo Hoàng Sa và Trường Sa**, tô cùng màu với Việt Nam, có nhãn "QĐ. Hoàng Sa (Việt Nam)",
  "QĐ. Trường Sa (Việt Nam)". `hf_map` vẽ sẵn ở khung cả nước — không xoá, không tắt.
- Vùng biển ghi **"Biển Đông"** (không dùng tên khác).
- Không dùng ảnh bản đồ / ảnh vệ tinh tải trên mạng: đường biên, nhãn có thể sai và cần ghi bản quyền.
  Cần bản đồ khác (tỉnh, quận) → tạo dữ liệu mới theo cách của `make_vn_map.py` và ghi nguồn vào `08_Licenses/CREDITS.md`.
- Khi zoom sát vào một thành phố, nhãn đảo được ẩn đi (ngoài khung); khung cả nước luôn hiện đủ.

## Thêm điểm cắm ghim
Thêm một dòng vào `places.json` (`"id-khong-dau": ["Tên có dấu", vĩ độ, kinh độ]`), lấy toạ độ từ nguồn chính thức
hoặc bản đồ, rồi xem khung hình (`layout_qa.py sheet`) để chắc ghim nằm đúng chỗ. Dùng tên thành phố / địa danh,
không dùng tên tỉnh (tỉnh đã sáp nhập từ 07/2025). Hoặc truyền thẳng `("Tên", vĩ độ, kinh độ)` vào `map_journey()`.

## Nguồn
Natural Earth (public domain) qua gói npm `world-atlas` 2.0.2 (ISC, `08_Licenses/world-atlas-LICENSE-ISC.txt`).
Natural Earth gán Hoàng Sa vào "China" và để Trường Sa thành vùng riêng — `make_vn_map.py` tách ra và đưa về Việt Nam,
bổ sung các đảo chính của Trường Sa theo toạ độ gần đúng.
