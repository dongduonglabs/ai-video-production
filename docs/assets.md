# Thư viện tài nguyên

Tìm ảnh, nhân vật, nhạc và prompt đã có, xem tệp đang dùng ở đâu, kiểm tra giấy phép và đưa tài nguyên tốt của một tập vào kho chung. Khi mới cập nhật, chạy lại bước chuẩn bị theo [hướng dẫn cài đặt](installation.md).

| Mục đích | Codex | Claude Code |
|---|---|---|
| Tìm | `$video-assets tìm bản đồ` | `/video-assets tìm bản đồ` |
| Xem nơi dùng | `$video-assets ảnh palette-vibrant dùng ở đâu` | `/video-assets ảnh palette-vibrant dùng ở đâu` |
| Kiểm tra giấy phép | `$video-assets kiểm tra bản quyền` | `/video-assets kiểm tra bản quyền` |
| Đưa vào kho chung | `$video-assets đưa s03.png của hoi-an vào thư viện` | `/video-assets đưa s03.png của hoi-an vào thư viện` |
| Xem dung lượng | `$video-assets dung lượng` | `/video-assets dung lượng` |

## Tìm kiếm

Gõ có dấu hoặc không dấu. Kết quả khớp đúng dấu đứng trước. Lọc thêm theo loại, tag, giấy phép, nhân vật hoặc tập.

```bash
python3 scripts/asset_manager.py search nhạc nhẹ --type music
```

Loại tài nguyên: `image`, `character`, `background`, `prop`, `overlay`, `video`, `music`, `sfx`, `voice`, `logo`, `watermark`, `font`, `template`, `prompt`, `reference`, `data`. Công cụ đoán theo thư mục, có thể sửa bằng `set`. Trường chưa có thông tin nằm trong `unknown`, công cụ không tự điền.

## Cá nhân và công khai

| | Cá nhân (mặc định) | Công khai (`--public`) |
|---|---|---|
| Tệp | Thư mục con `_personal/`, ví dụ `02_Assets/Props/_personal/` | Thẳng trong thư mục chung |
| Mô tả, tag, prompt | `.local/assets/library.json` | `config/asset-library.json` |
| Nguồn và giấy phép | `.local/assets/CREDITS.md` | `08_Licenses/CREDITS.md` |
| Git và bản cộng đồng | Không vào | Vào Git khi bạn commit. Danh sách phát hành vẫn cần duyệt riêng |

Phần cá nhân không theo sang máy khác qua Git. Tự sao lưu `.local/assets/` và các thư mục `_personal/` nếu cần.

## Đưa tài nguyên vào kho chung

Cần đủ nguồn, tác giả, giấy phép và việc có phải ghi công không. Nếu `assets/CREDITS.md` của tập đã có thì được dùng lại. Lệnh đầu chỉ xem trước, kèm dòng nguồn sẽ ghi và mã xác nhận. Tệp gốc trong tập được giữ nguyên.

```bash
python3 scripts/asset_manager.py add 06_Projects/hoi-an/assets/images/s03.png --type prop --name "Đèn lồng Hội An"
```

Tệp giống hệt hoặc trùng tên với ảnh có sẵn bị từ chối. Font, template và nhân vật mới vẫn thêm bằng tay: font theo `01_Brand/brand.md`, template theo [danh sách kiểm tra](adding-templates.md), nhân vật theo [cách tạo nhân vật riêng](characters.md).

## Thay, đổi tên và xóa

- **Thay:** `add TỆP-MỚI --replaces ĐƯỜNG-DẪN` giữ bản cũ và tạo tên `-v2`, `-v3`. Tập cũ không đổi cho tới khi bạn sửa storyboard.
- **Đổi tên, xóa:** bị chặn khi tệp đang được dùng trong cảnh, phân đoạn, hồ sơ kênh hoặc bộ công cụ. Nơi dùng chưa chắc chắn cần bạn xem và đồng ý.
- **Xóa** là chuyển vào `.local/assets/trash/`. Dùng `trash` để xem và `restore` để lấy lại. Công cụ không xóa vĩnh viễn.

Việc bảo vệ chỉ áp dụng khi dùng công cụ này. Sửa hoặc xóa trực tiếp trong Finder hay Explorer không bị chặn. Lệnh `check` báo tệp đã đổi nội dung nếu trước đó có lưu mã kiểm tra.

## Các báo cáo

| Lệnh | Nội dung |
|---|---|
| `show ĐƯỜNG-DẪN` | Metadata, nơi dùng theo tập, cảnh, phân đoạn, phiên bản và dòng nguồn để chép vào tập |
| `duplicates` | Trùng nội dung, có thể giống nhau và trùng tên trong `02_Assets` |
| `licenses` | Tệp thiếu dòng nguồn, dòng không còn tệp, mục cần kiểm tra và cảnh báo Content ID |
| `check` | Hồ sơ kênh thiếu tệp, nhân vật thiếu ảnh, metadata lạc và tệp đã đổi |
| `storage` | Dung lượng theo loại, theo tập và đề xuất dọn |

Đề xuất dọn có ba mức: `safe` là tệp dở của lần dựng bị ngắt, `review` cần xem trước, `careful` phải làm lại hoặc mất đường khôi phục. Không mục nào được tự thực hiện.

`$video-status` hiện thêm tệp thiếu và nguồn chưa ghi trong `asset_warnings`.

## Giới hạn

- Tên ảnh được ghép lúc chạy trong mã dựng không dò được. Khi gặp, công cụ báo cần kiểm tra và không kết luận là không dùng.
- Nhận biết trùng dựa trên nội dung tệp. Ảnh cắt hoặc nén lại chỉ được gợi ý khi cùng tên và kích thước.
- Kiểm tra giấy phép dựa trên ghi chép của bạn, không thay cho việc đọc điều khoản tại nguồn.
