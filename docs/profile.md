# Hồ sơ kênh cá nhân

Mở thư mục dự án trong Codex, gõ `$profile`. Trong Claude Code dùng `/profile`. Bạn có thể bỏ qua hồ sơ và chọn từng mục khi làm video.

> Tạo hồ sơ travel cho kênh du lịch gia đình. Dùng mẫu Địa danh, 75 giây, giọng Nam Minh chậm 5%, xuất dọc và thêm nhạc trên TikTok. Dùng hồ sơ này cho các tập mới.

> Riêng tập Hội An, dùng giọng Hoài My và xuất thêm bản ngang.

Sau khi bạn duyệt brief, tập giữ cấu hình và bản sao logo, watermark, nhạc đã chọn. Khi chuyển máy hãy sao lưu cả `.local/` và `06_Projects/`. Git bỏ qua hai thư mục này. Tệp `profile.snapshot.json` đi theo tập, kể cả khi bạn đổi kênh. Nếu chia sẻ riêng thư mục tập, hãy rà lại thông tin cá nhân và quyền sử dụng tư liệu.

## Quản lý qua chat

| Codex | Tác dụng |
|---|---|
| `$profile`, `$profile list` | Xem hồ sơ hiện tại hoặc danh sách |
| `$profile create travel` | Tạo hồ sơ với mã ngắn |
| `$profile use travel` | Chọn hồ sơ cho các tập mới |
| `$profile edit travel` | Đổi từng lựa chọn |
| `$profile duplicate travel family` | Sao chép cấu hình và các tệp đang chọn |
| `$profile reset family` | Đặt lại cấu hình sau xác nhận, giữ tệp cá nhân |
| `$profile delete family` | Sau xác nhận, chuyển cả hồ sơ vào `.local/trash/` |
| `$profile export travel travel.json` | Tạo tệp JSON mới, loại tên người tạo và đường dẫn tài nguyên |
| `$profile import family travel.json` | Nhập thành hồ sơ mới, chọn lại tài nguyên trên máy |

## Những gì được áp dụng

- **Kênh và thương hiệu.** Tên kênh, khán giả, cách xưng hô, giọng văn, CTA, màu và hướng dẫn intro/outro đi vào brief. Đặt logo hoặc watermark trong `.local/profiles/<id>/assets/`. Trợ lý lên kế hoạch đặt hình theo bố cục đã duyệt.
- **Nội dung và hình ảnh.** Template, format, thời lượng mục tiêu, nghiên cứu, nhân vật, phong cách và cách dựng là lựa chọn ban đầu. Thời lượng thực theo kịch bản. Kênh đặt sẵn một mẫu vẫn làm được tập theo mẫu khác, chỉ cần nói rõ mẫu cho tập đó. Nguồn ảnh, nhà cung cấp và chuyển cảnh là gợi ý khi lập kế hoạch.
- **Âm thanh.** [Giọng Edge TTS hoặc VieNeu-TTS](voices.md), tốc độ, tệp nhạc và âm lượng được chuyển sang storyboard. Linh chỉ có trên macOS và chỉ dùng cho video cá nhân, phi thương mại. Với nhạc riêng, đặt tệp trong `audio/` của hồ sơ và chọn `music: file`, `track: audio/ten-bai.mp3`. Chọn `external` nếu thêm nhạc khi đăng. Khi đó video vẫn có lời đọc và hiệu ứng đã chọn.
- **Xuất bản và phụ đề.** Chọn `formats` bằng 16x9, 9x16 hoặc cả hai. Nền tảng là gợi ý, khổ hình quyết định đầu ra. Chuẩn hiện tại là 1080p, MP4, 30 fps, khoảng −14 LUFS. Cách C hiện dựng phụ đề Montserrat ExtraBold trắng viền đen và SRT. Font thương hiệu, kiểu phụ đề khác, chỉ tiêu đề, số dòng, hiệu ứng, hình bìa và logo cần đối chiếu trong kế hoạch với cách dựng. Trợ lý báo các lựa chọn chưa hỗ trợ trước khi duyệt.
- **Duyệt.** Có thể yêu cầu duyệt ảnh và chọn cách duyệt phân đoạn. Các lần duyệt bắt buộc và quyền dùng dịch vụ được xác nhận riêng cho từng tập.

## Kiểm tra bằng dòng lệnh

Từ thư mục gốc, dùng Python 3.9 trở lên. Trên Windows thay `python3` bằng `py -3`. Ví dụ Bash cho hồ sơ mới:

```bash
python3 scripts/profile_manager.py import travel config/examples/travel.json
python3 scripts/profile_manager.py use travel
python3 scripts/profile_manager.py resolve --values '{"duration_sec":45}'
python3 scripts/profile_manager.py list
```

Có thêm mẫu [giáo dục](../config/examples/education.json) và [kể chuyện](../config/examples/storytelling.json). Xem [các trường hợp lệ](../config/profile.schema.json) và [mặc định](../config/defaults.json). Lệnh `edit ID --values JSON` nhận các trường cần thay. Dùng giá trị JSON `null` để bỏ một lựa chọn cá nhân. Khi kết hợp các lựa chọn, ưu tiên yêu cầu của tập, sau đó đến thông tin đã điền trong source.md, hồ sơ, mẫu và mặc định chung.

Trợ lý chuyển lựa chọn từ source.md sang JSON cho `--source`, dùng `--values` cho yêu cầu trực tiếp. Sau khi đã xác định tập, `prepare SLUG` nhận cùng tham số với `resolve` và ghi nháp trong tập. Dùng `--name ID` cho một hồ sơ cụ thể hoặc `--no-profile` để bỏ qua. Lệnh `snapshot SLUG` chốt bản nháp sau khi brief được duyệt. Lệnh `episode SLUG` đọc lại cấu hình và trường storyboard. Tập cũ tiếp tục dùng hồ sơ sản xuất đã duyệt.

Giữ khóa dịch vụ trong `.env`. Tệp xuất có thể chứa thông tin kênh do bạn viết, hãy đọc lại trước khi gửi. Nếu hồ sơ bị lỗi, sửa trường được báo trong `.local/profiles/<id>/profile.json` hoặc chọn hồ sơ khác. Khi lệnh báo đang ghi, chỉ xóa thư mục rỗng `.local/profile.lock` nếu chắc chắn tiến trình đã dừng.
