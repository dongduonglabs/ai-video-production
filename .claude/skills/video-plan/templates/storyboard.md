---
status: draft                  # draft | approved | exported
slug: <slug>
# template: <mã series>       # Chỉ khi chọn một series. Thêm các trường ghi trong 04_Templates/Formats/series-<mã>.md
# template: toy-3d             # Chỉ bỏ dấu # đầu dòng khi chọn 3D khối đồ chơi (định dạng explainer, cách C)
format: story                  # mã trong 04_Templates/Formats/ (người dùng chọn)
# visual_mode: toy-3d          # chỉ 3D khối đồ chơi
method: A                      # A | B | C | D (xem CLAUDE.md)
style: vibrant                 # mã trong bảng "Phong cách màu" của 01_Brand/brand.md (người dùng chọn)
bgm: none                      # đường dẫn file nhạc người dùng chọn (03_Audio/BackgroundMusic/… hoặc assets/audio/…) hoặc none
bgm_volume: 0.12               # 0.12 mặc định; 0.08 cho nhạc dày/có trống
voice: vi-VN-HoaiMyNeural      # Edge: vi-VN-HoaiMyNeural (nữ) | vi-VN-NamMinhNeural (nam) · VieNeu: vieneu:Quốc Tuấn (đề xuất, +10%), xem docs/voices.md
voice_rate: +0%                # tốc độ đọc, vd. -5% chậm hơn một chút
formats: [16x9, 9x16]
total_duration_sec: 0
segment_review: true           # theo brief
scene_count: 0
approved:
---

# Storyboard: <Tên video>

## Phong cách chung
- Định dạng nội dung: `<mã>` — quy tắc: `04_Templates/Formats/format-<format>.md`
- Phong cách màu: `<mã>` — prompt: `05_AI/Prompts/style-<style>.md`, mã màu: mục "Phong cách màu" trong `01_Brand/brand.md`
- Font chữ trên màn hình:
- Nhân vật / chủ thể (mô tả cố định, dùng lại cho mọi cảnh; không có nhân vật thì ghi "không"):
- Nhạc nền: <file / nguồn / giấy phép> hoặc “Thêm trên TikTok” / “Không nhạc” (hai lựa chọn sau đặt `bgm: none`).

---

### Cảnh 01 — <tên ngắn>
- **Thời gian:** 00:00–00:03 (3s)
- **Đoạn kịch bản:** 1
- **Lời đọc:** "…"   ← dấu " | " = chỗ xuống dòng phụ đề (không đọc ra); bắt buộc khi câu > 42 ký tự
- **Phụ đề:** (mặc định = lời đọc; cần chữ khác lời thì ghi trong ngoặc kép, dùng " | " để xuống dòng)
- **Hình ảnh:** mô tả cụ thể khung hình
- **Nguồn hình:** ảnh người dùng / stock (link + giấy phép) / footage (link, giây vào–ra, giấy phép) / biểu đồ (dữ liệu nào) / AI (ghi rõ nếu là tái dựng hiện tượng thật) / đồ hoạ ffmpeg → `assets/images/s01.jpg` hoặc `assets/video/s01.mp4`
- **Prompt AI:** (B/D hoặc ảnh AI dùng làm lớp ở cách C)
- **Chuyển động:** tĩnh / zoom in chậm / zoom out / pan trái→phải …
- **Lớp & chuyển động (cách C):** nền: … · lớp 1: `<file>` vị trí/cỡ, vào 0,2s trượt từ trái, … · chữ: từng từ, từ nhấn …
- **Chữ trên màn hình:**
- **Âm thanh:** nhạc nền / SFX:
- **Chuyển cảnh sang cảnh sau:** cắt / fade 0,5s
- **Bản 9:16:** crop giữa / nền mờ + ảnh ở giữa / đặt lại vị trí chữ …

### Cảnh 02 — <tên ngắn>
- **Thời gian:**
- **Đoạn kịch bản:**
- **Lời đọc:**
- **Phụ đề:**
- **Hình ảnh:**
- **Nguồn hình:**
- **Prompt AI:**
- **Chuyển động:**
- **Lớp & chuyển động (cách C):**
- **Chữ trên màn hình:**
- **Âm thanh:**
- **Chuyển cảnh sang cảnh sau:**
- **Bản 9:16:**

---

## Duyệt phân đoạn

<!-- Khi bật segment_review, ghi khổ xem trước, điều kiện duyệt hình và mỗi phân đoạn một dòng. Giây xem thêm hai đầu không tính vào thời lượng. -->
| Phần | Cảnh liên tiếp | Vào–ra | Thời lượng | Chuyển động và điểm nối hình, tiếng, phụ đề | Tiêu chí duyệt hai khổ |
|---|---|---|---|---|---|
| 01 | … | … | … | … | … |

## Thumbnail
- **Ảnh chính:** cảnh số … / file `assets/images/…`
- **Tiêu đề trên ảnh (2–5 từ, gợi lại hook):** "…"
- **Bản 16:9 (1280×720):** bố cục, vị trí chữ
- **Bản bìa 9:16 (1080×1920):** chữ ở khoảng giữa–trên, tránh 20% dưới cùng
- **Mẫu dùng lại:** `04_Templates/Thumbnails/…` (nếu có)

## Nguồn
(bắt buộc với `explainer`, `data`, `documentary`, `place` — mọi sự kiện / con số)
| # | Thông tin / con số | Cảnh | Nguồn (tên + link) | Ngày lấy |
|---|---|---|---|---|
| 1 | | | | |

## Danh sách tư liệu
<!-- Với các lớp cần tạo hoặc tải, ghi người chuẩn bị, nguồn, chi phí và phạm vi đã được duyệt.
Tách ảnh đối chiếu trong assets/refs/ khỏi file dựng trong assets/images/. -->
| File | Dùng ở cảnh | Nguồn | Giấy phép | Trạng thái |
|---|---|---|---|---|
| assets/images/s01.jpg | 01 | | | có sẵn / người dùng gửi / cần tạo / cần tải |
| (file nhạc trong `bgm:`) | tất cả | | | |

## Cần chuẩn bị trước khi dựng
- (cài đặt, API key, chi phí ước tính, file người dùng phải gửi)
