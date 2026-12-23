[Trang chủ](../README.md) / [Hướng dẫn người dùng](user-guide.md)

# Tạo nhân vật riêng

Bộ công cụ không kèm nhân vật kể chuyện, để mỗi kênh có nhân vật của mình. Cần nhân vật khi làm mẫu [Story](templates/story.md), hoặc khi muốn có người dẫn cho mẫu khác.

## Bắt đầu trong chat

```text
Giúp mình tạo nhân vật Bông, một bé thỏ trắng tò mò, hay đeo khăn đỏ. Mình chưa có hình. Hãy viết hồ sơ và prompt tạo hình để mình duyệt trước.
```

Trợ lý viết hồ sơ và prompt. Bạn tự vẽ, thuê vẽ hoặc tạo hình bằng công cụ mình có. Nếu muốn trợ lý tạo hình, trợ lý sẽ báo công cụ và chi phí rồi chờ bạn đồng ý.

## Lưu ở đâu?

```text
02_Assets/Characters/_personal/bong/
├── character.md      ← hồ sơ
├── sheet.png         ← ảnh chuẩn, nhìn từ vài góc
├── bong-vui.png      ← mỗi dáng một ảnh, tên là <nhân vật>-<dáng>
├── bong-ngac-nhien.png
└── rig.json          ← tuỳ chọn, để đầu và đuôi cử động
```

- Ảnh dáng là PNG nền trong, khung vuông, thấy trọn người. Các dáng cùng cỡ và cùng hướng ánh sáng.
- Thư mục `_personal/` không vào Git, nên cập nhật bộ công cụ không ảnh hưởng tới nhân vật. Nhớ tự sao lưu.
- Nhân vật chỉ xuất hiện trong một tập thì đặt ảnh vào `assets/images/` của tập đó là đủ.

## Mẫu hồ sơ

Chép vào `character.md` rồi thay phần trong ngoặc vuông.

````markdown
# [Tên] (`[ma-khong-dau]`)

Nguồn hình: [ai vẽ hoặc công cụ nào, ngày nào]. Quyền sử dụng: [của tôi / theo hợp đồng / điều khoản công cụ].
Tính cách: [hai, ba nét], cách nói: [ngắn gọn, hay hỏi…].

## Mô tả cố định, dán nguyên vào mọi prompt
```text
[Loài hoặc người, tuổi], [vóc dáng], [màu lông hoặc tóc kèm mã màu], [mắt],
[trang phục và phụ kiện luôn có], [dấu hiệu nhận ra ngay].
```

## Phong cách, ghép vào cuối prompt
```text
[2D phẳng / 3D hoạt hình / giấy cắt], soft even lighting, full body in frame, centered,
plain background, square 1:1. No text, no logo, no extra limbs, no cropped body.
```

## Dáng có sẵn
| Tệp | Dáng | Bộ phận cử động |
|---|---|---|
| `[ma]-vui` | đứng cười | — |
````

## Giữ nhân vật giống nhau

1. Duyệt `sheet.png` trước, rồi mới tạo dáng.
2. Tạo dáng nào cũng đính kèm `sheet.png` và dán nguyên mô tả cố định.
3. So màu, phụ kiện và tỷ lệ đầu với ảnh chuẩn. Lệch thì tạo lại, đừng sửa hồ sơ theo ảnh lệch.
4. Không nhờ công cụ vẽ giống nhân vật phim, thương hiệu hay người thật.

## Thêm cử động

Ảnh tĩnh vẫn trượt, nảy và phóng to được. Muốn vẫy đuôi hoặc gật đầu, nhờ trợ lý đo và viết `rig.json`. Toạ độ tính theo phần trăm của ảnh vuông.

```json
{
  "rigs": {
    "bong-vui": [
      {"name": "head", "poly": [[25, 5], [75, 5], [75, 45], [25, 45]], "pivot": [50, 45]}
    ]
  },
  "faces": {
    "bong-vui": {"blink": [[42, 27, 6, 5], [58, 27, 6, 5]]}
  }
}
```

`poly` là vùng bao quanh bộ phận, `pivot` là khớp xoay. `faces` là vùng mắt, gồm tâm và hai bán kính. Muốn chớp mắt cần thêm ảnh `bong-vui-blink.png`, làm theo [hướng dẫn ảnh chớp mắt và khẩu hình](../05_AI/Prompts/character-variants.md).

Xem nhân vật nào còn thiếu tệp bằng “Kiểm tra thư viện tài nguyên” hoặc lệnh dưới đây.

```bash
python3 scripts/asset_manager.py check
```
