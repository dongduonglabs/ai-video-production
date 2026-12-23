# Ảnh biến thể cho nhân vật — chớp mắt, khẩu hình (ChatGPT, sửa trên ảnh có sẵn)

Dùng cho cử động mức 2 của `scripts/hf_kit.py`: ảnh `<file>-blink.png`, `<file>-mouth.png`, `<file>-open.png` cùng khung với ảnh gốc; bộ dựng chỉ ghép VÙNG mắt / miệng (mép làm mờ) nên lông bị vẽ lại nhẹ cũng không sao.
Rút ra từ một tập kể chuyện đã dựng (12/2026), dùng được cho nhân vật tự tạo.

## Cách làm (quan trọng — khác với lúc tạo ảnh mới)
1. **Mỗi ảnh một cuộc trò chuyện mới.** Tải lên **đúng ảnh gốc** (trong `assets/images/` của dự án hoặc thư mục nhân vật).
2. **Dùng công cụ chọn vùng để sửa** (biểu tượng cọ/"Select" khi bấm vào ảnh trong ChatGPT): tô **chỉ vùng mắt** (ảnh chớp mắt)
   hoặc **chỉ vùng miệng** (ảnh khẩu hình), rồi dán prompt. Cách này giữ nguyên phần còn lại tốt hơn nhiều so với sửa cả ảnh.
   Nếu không có công cụ chọn vùng: dán prompt bình thường kèm ảnh.
3. Ảnh trả về phải **trùng khít ảnh gốc**: cùng khung vuông 1:1, cùng tư thế, cùng kích thước và vị trí nhân vật, cùng màu
   lông, nền trong suốt. Mở hai ảnh chồng lên nhau (hoặc lật qua lại) — nếu đầu/thân bị dời hoặc đổi dáng, **tạo lại**.
4. Lưu thành `<file>-blink.png` / `<file>-mouth.png` / `<file>-open.png` cạnh ảnh gốc. Báo Claude kiểm tra; ảnh lệch
   nhẹ (vài px) Claude tự căn lại, lệch nhiều thì làm lại.

## Prompt chớp mắt  — tô vùng hai mắt rồi dán
```text
Edit the uploaded image. Keep everything exactly the same: the same character, same pose, same head angle, same size
and position in the frame, same fur colors and markings, same collar, same lighting, same transparent background,
same square 1:1 canvas and resolution. Change ONLY the eyes: both eyes gently closed in a natural mid-blink, soft
curved closed eyelids in the same fur color, a few small eyelashes, relaxed happy face. Do not move, redraw, resize
or recolor anything else. Transparent background PNG. Avoid: any change to pose, head position, ears, paws, tail,
mouth, collar or fur color, extra limbs, text, watermark.
```

## Prompt khép miệng  — tô vùng miệng rồi dán
```text
Edit the uploaded image. Keep everything exactly the same: the same character, same pose, same head angle, same size
and position in the frame, same fur colors and markings, same collar, same eyes, same lighting, same transparent
background, same square 1:1 canvas and resolution. Change ONLY the mouth: mouth closed in a soft gentle smile, no
tongue showing, same muzzle shape. Do not move, redraw, resize or recolor anything else. Transparent background PNG.
Avoid: any change to pose, head position, eyes, ears, paws, tail, collar or fur color, extra limbs, text, watermark.
```

## Prompt há miệng to hơn  — tô vùng miệng rồi dán
```text
Edit the uploaded image. Keep everything exactly the same: the same character, same pose, same head angle, same size
and position in the frame, same fur colors and markings, same collar, same eyes, same lighting, same transparent
background, same square 1:1 canvas and resolution. Change ONLY the mouth: mouth open wider in a surprised "oh!"
shape, small pink tongue visible, same muzzle shape. Do not move, redraw, resize or recolor anything else.
Transparent background PNG. Avoid: any change to pose, head position, eyes, ears, paws, tail, collar or fur color,
extra limbs, text, watermark.
```

## Prompt miệng chữ "o" nhỏ  — tô vùng miệng rồi dán
```text
Edit the uploaded image. Keep everything exactly the same: the same character, same pose, same head angle, same size
and position in the frame, same fur colors and markings, same collar, same eyes, same lighting, same transparent
background, same square 1:1 canvas and resolution. Change ONLY the mouth: a small round curious "o" shaped open mouth,
same muzzle shape. Do not move, redraw, resize or recolor anything else. Transparent background PNG. Avoid: any
change to pose, head position, eyes, ears, paws, tail, collar or fur color, extra limbs, text, watermark.
```

## Kiểm tra mỗi ảnh trước khi gửi
- Lật qua lại với ảnh gốc: chỉ mắt (hoặc chỉ miệng) thay đổi; tai, chân, đuôi, vòng cổ/nơ đứng yên.
- Màu lông không đậm/nhạt hơn ảnh gốc; nền vẫn trong suốt (không phải ô ca-rô vẽ giả).
- Mắt nhắm trông tự nhiên (mí cong, cùng màu lông), không bị méo mặt.

---

## Sau khi có ảnh
- Lưu vào `assets/images/` của dự án (hoặc thư mục nhân vật trong `02_Assets/Characters/`).
- Đo vùng elip mắt / miệng (cx, cy, rx, ry theo % ảnh) và thêm vào `faces` trong `rig.json`.
- Ảnh đổi dáng hoặc trùng ảnh gốc → không dùng.
