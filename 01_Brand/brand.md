# Bộ nhận diện (brand)

> Điền dần khi có. Mục nào để trống thì các skill dùng mặc định và ghi rõ là đang dùng mặc định.
> File thật: font trong `01_Brand/Fonts/`, logo trong `01_Brand/Logos/`, intro/outro trong `04_Templates/`, nhạc trong `03_Audio/`.

## Tên kênh / thương hiệu
- Tên:
- Slogan:

## Giọng văn
- Xưng hô (mình/bạn, tôi/các bạn…):
- Phong cách (vui, gần gũi / chuyên nghiệp / kể chuyện…):
- Từ nên dùng / tránh:

## Phong cách màu
Đây là **danh sách phong cách duy nhất** — các skill đọc bảng dưới đây. Mỗi video chọn **một**
phong cách ở bước brainstorm/plan và dùng nhất quán trong cả video (prompt AI, thẻ chữ, thumbnail, outro).

| Mã | Phong cách | Hợp với | Prompt | Ảnh mẫu màu |
|---|---|---|---|---|
| `vibrant` | Vibrant Animation | vui, gia đình, thú cưng tinh nghịch, mẹo nhẹ nhàng | `05_AI/Prompts/style-vibrant.md` | `ColorPalette/palette-vibrant.png` |
| `teal-orange` | Cinematic Teal & Orange | cảm động, kịch tính, phiêu lưu, tập đặc biệt | `05_AI/Prompts/style-teal-orange.md` | `ColorPalette/palette-teal-orange.png` |
| `pastel-dreamy` | Pastel Dreamy | nhẹ nhàng, ấm áp, dễ thương, chữa lành, kể chuyện cổ tích, thư giãn | `05_AI/Prompts/style-pastel-dreamy.md` | `ColorPalette/palette-pastel-dreamy.png` |

**Thêm phong cách mới:** tạo `05_AI/Prompts/style-<mã>.md` (theo mẫu các file có sẵn), thêm một dòng vào
bảng trên và một cột vào 2 bảng dưới, tạo ảnh mẫu màu. Không cần sửa skill.

### Mã màu
| Vai trò | `vibrant` | `teal-orange` | `pastel-dreamy` |
|---|---|---|---|
| Chính | `#FFC83D` vàng nắng | `#0F4C5C` teal đậm | `#F7C6D9` hồng phấn |
| Phụ 1 | `#3BA7F0` xanh trời | `#1F7A8C` teal | `#C9B6E4` oải hương |
| Phụ 2 | `#2BB673` xanh ngọc | — | `#BDE7D6` bạc hà |
| Phụ 3 | — | — | `#AFCBEA` xanh baby |
| Nhấn | `#FF6F61` san hô | `#F28C28` cam | `#D9668F` hồng đậm |
| Nhấn 2 | — | `#FFB347` vàng ánh kim | `#FBE7A1` vàng bơ |
| Nền tối / chữ tối | `#1E2A38` | `#0B1A20` | `#4A4063` tím mận |
| Nền sáng / chữ sáng | `#FFF8EC` | `#FFF4E6` | `#FFF9F4` kem |

### Quy tắc dùng màu
| Chỗ dùng | `vibrant` | `teal-orange` | `pastel-dreamy` |
|---|---|---|---|
| Nền thẻ chữ | Nền tối `#1E2A38` | Nền tối `#0B1A20` | **Nền sáng** `#FFF9F4` |
| Chữ thẻ chữ | `#FFF8EC`, từ khoá nhấn `#FFC83D` | `#FFF4E6`, từ khoá nhấn `#F28C28` | **Chữ tối** `#4A4063`, từ khoá nhấn `#D9668F` |
| Dải nền chữ trên thumbnail | `#1E2A38`, độ mờ 55% | `#0F4C5C`, độ mờ 60% | `#FFF9F4`, độ mờ 80% |
| Chữ thumbnail | `#FFF8EC` viền `#1E2A38`, từ nhấn `#FFC83D` | `#FFF4E6` viền `#0B1A20`, từ nhấn `#FFB347` | `#4A4063` viền `#FFF9F4`, từ nhấn `#D9668F` |
| CTA / outro | Nút/khung `#FF6F61`, chữ `#FFF8EC` | Nút/khung `#F28C28`, chữ `#0B1A20` | Nút/khung `#C9B6E4`, chữ `#4A4063` |
| **Phụ đề** | **Trắng, viền đen — mọi phong cách** (luôn dễ đọc, không đổi theo bảng màu) | | |

Trong ffmpeg viết màu dạng `0xRRGGBB` (vd. `0x1E2A38`), độ mờ thêm `@0.55` (vd. `0x1E2A38@0.55`).

## Font
File đặt trong `01_Brand/Fonts/`. **Tên font** là tên ghi bên trong file — dùng cho phụ đề (`make_subs.py`);
**file** dùng cho thẻ chữ (`drawtext=fontfile=…`).

| Dùng cho | Tên font | File | Giấy phép |
|---|---|---|---|
| Phụ đề | `Montserrat ExtraBold` | `01_Brand/Fonts/Montserrat-ExtraBold.ttf` | SIL OFL 1.1 (dùng thương mại được) |
| Tiêu đề / thẻ chữ | `Montserrat ExtraBold` | `01_Brand/Fonts/Montserrat-ExtraBold.ttf` | SIL OFL 1.1 |
| Chữ thường (chú thích, lower-third) | — chưa có (gợi ý: `Montserrat-Medium.ttf`) | | |

Đã kiểm tra 18/12/2026: đủ dấu tiếng Việt, file tĩnh (không phải variable font), ffmpeg/libass đọc được.
Thêm font mới: chọn file tĩnh, có đủ dấu tiếng Việt, đặt file giấy phép (vd. `OFL.txt`) vào `08_Licenses/` và ghi vào `08_Licenses/CREDITS.md`, rồi dựng
một khung hình thử trước khi dùng.

## Logo
- File: `01_Brand/Logos/logo.png` (+ bản watermark trong `01_Brand/Watermarks/`) (nền trong suốt)
- Vị trí trên video: (vd. góc trên phải, 60% độ mờ)

## Intro / outro
- Intro: `04_Templates/Intro/intro.mp4` (≤ 3 giây) — chưa có
- Outro / CTA: `04_Templates/Outro/outro.mp4` — chưa có
- Câu CTA mặc định:

## Giọng đọc
- Mặc định: `say -v Linh` (macOS). Nếu cài edge-tts: `vi-VN-HoaiMyNeural` (nữ) / `vi-VN-NamMinhNeural` (nam).

## Nhạc nền
- Nguồn được phép dùng:
- Âm lượng nhạc so với giọng: nhạc thấp hơn giọng rõ rệt (giọng luôn nghe rõ)
