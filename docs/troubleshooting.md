[Trang chủ](../README.md) / [Cài đặt](installation.md)

# Xử lý sự cố

Dùng `/setup` hoặc `$setup` để kiểm tra. Nếu cần chạy thủ công, xem [lệnh PowerShell cho Windows](installation.md#windows-11) hoặc chạy `bash setup.sh --check` trên macOS trong Terminal tại thư mục gốc để kiểm tra môi trường. Khi cần trợ giúp, gửi tên tập, bước đang làm và dòng báo lỗi. Che khoá API và thông tin tài khoản.

| Hiện tượng | Cách kiểm tra |
|---|---|
| Chat không hiện skill | Mở thư mục có `AGENTS.md` và `CLAUDE.md`. Kiểm tra dấu `$` cho Codex, `/` cho Claude Code. Mở lại ứng dụng nếu vừa cập nhật. |
| Codex báo thiếu liên kết | Kiểm tra `.agents/skills/` có trỏ tới `.claude/skills/` trong bản sao Git. Chạy `bash setup.sh --prepare`. Lệnh chỉ tạo liên kết còn thiếu. Nếu đã có file thường thay cho liên kết, [clone lại bằng Git](sharing.md) vào thư mục mới rồi chép tập cũ sang. |
| Không nhận ra tập khi đổi ứng dụng | Dùng đúng tên thư mục trong `06_Projects/`. Kiểm tra các file đã lưu trên cùng máy hoặc đồng bộ trước khi chuyển máy. |
| Plan hoặc Cook chưa chạy | Nhờ trợ lý đọc trạng thái các file của tập và báo phần còn chờ duyệt. Nếu Review trả `fail`, sửa đúng cảnh rồi kiểm tra lại. |
| Thiếu filter FFmpeg | Chạy `ffmpeg -hide_banner -filters` và tìm `ass`, `drawtext`, `loudnorm`, `zoompan`, `lut3d`. Chọn bản FFmpeg có đủ các filter, kiểm tra `command -v ffmpeg` để chắc chắn đang dùng đúng bản. |
| Thiếu giọng, phụ đề hoặc Node.js | Xem kết quả kiểm tra cho Edge TTS, FFmpeg có libass và Node.js. Làm theo [hướng dẫn cài đặt](installation.md). Khi Edge TTS ngắt kết nối, kiểm tra mạng rồi thử lại phần lời đọc. |
| Giọng VieNeu báo chưa cài hoặc không khớp lời đọc | Chạy `python3 scripts/vieneu_voice.py status`. Chưa cài thì xem [chọn giọng đọc](voices.md). Báo không khớp thì viết số thành chữ, bỏ ký hiệu lạ rồi tạo lại cảnh đó. |
| Báo “Quy trình của tập chưa chốt nên chưa tạo giọng” | Duyệt brief của tập rồi nhờ trợ lý chốt quy trình. Thường gặp ở tập mới tách. Giọng đã có vẫn giữ nguyên. |
| Báo “Bản cuối đã duyệt. Giữ nguyên và tạo bản sửa riêng” | Tập đã xuất. [Tách thành tập mới](versions.md) rồi sửa ở đó. |
| Lần dựng HyperFrames đầu tiên chậm | Kiểm tra kết nối và dung lượng trống để tải trình duyệt dựng hình. |
| Thiếu ảnh hay nhạc | Đối chiếu tên file trong bảng phân cảnh với `assets/` của tập. Ảnh chỉ dùng đối chiếu nằm ở `assets/refs/`. Nếu ghép nhạc khi đăng, xem [cách xuất không nhạc nền](music.md). |
| Không thấy thành phẩm | Xem `06_Projects/<tên-tập>/output/` trước. Chỉ bản đã duyệt xuất mới được chép sang `07_Exports/`. |

Nếu cần xem danh sách khi skill chưa hiện trong Codex, có thể nhắn “Đọc .claude/skills/video-brainstorm/SKILL.md trong project này và cho mình chọn template”.
