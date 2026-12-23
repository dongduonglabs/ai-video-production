# Lưu và quay lại phiên bản cũ

Mỗi tập có kho phiên bản riêng. Hỏi “Cho tôi xem các phiên bản của tập Hội An” hoặc dùng lệnh bên dưới. Khi mới cập nhật, chạy lại bước chuẩn bị theo [hướng dẫn cài đặt](installation.md).

| Mục đích | Codex | Claude Code |
|---|---|---|
| Xem danh sách | `$video-version hoi-an` | `/video-version hoi-an` |
| Lưu một mốc | `$video-version hoi-an lưu trước khi đổi nhạc` | `/video-version hoi-an lưu trước khi đổi nhạc` |
| So sánh | `$video-version hoi-an so sánh v2 v4` | `/video-version hoi-an so sánh v2 v4` |
| Khôi phục | `$video-version hoi-an khôi phục phân đoạn 03 từ v2` | `/video-version hoi-an khôi phục phân đoạn 03 từ v2` |
| Tách thành tập mới | `$video-version hoi-an tách v2 thành hoi-an-2` | `/video-version hoi-an tách v2 thành hoi-an-2` |
| Xem dung lượng | `$video-version hoi-an dung lượng` | `/video-version hoi-an dung lượng` |

## Hai loại phiên bản

| Loại | Giữ nội dung | Chỉ ghi mã kiểm tra |
|---|---|---|
| Nhẹ | Tài liệu, cấu hình, tiến độ, phụ đề, mốc từ, HTML | Ảnh, giọng, nhạc, clip, video |
| Đầy đủ | Thêm ảnh, giọng, nhạc, clip, video, thumbnail, ảnh bìa | assets/refs |

Nếu ảnh hoặc clip cũ đã bị thay mà chỉ có bản nhẹ, công cụ báo rõ tệp không khôi phục được. Tệp giống nhau chỉ lưu một lần. Tài nguyên dùng chung ngoài thư mục tập không nằm trong kho.

Phiên bản nhẹ được lưu khi ghi nhận tài liệu đã duyệt, khi chốt một mốc và trước khi đổi quy trình. Trước khi thay video cuối, hậu kỳ giữ thêm video cũ. Bản đầy đủ chỉ lưu khi bạn đồng ý, thường là trước khi xuất hoặc trước một lần sửa lớn. Nội dung không đổi thì không tạo thêm phiên bản.

## Khôi phục

Luôn xem trước rồi mới áp dụng. Bản hiện tại được lưu trước khi thay, nên có thể quay lại. Số phiên bản chỉ tăng, lịch sử không bị xóa.

| Phạm vi | Kết quả |
|---|---|
| Tài liệu | Trở lại dạng bản nháp, chờ duyệt lại |
| Cảnh | Thay phần cảnh trong storyboard, ảnh, giọng và clip của cảnh. Đối chiếu script.md và mã dựng |
| Phân đoạn | Thêm một dòng phiên bản mới trong segments.md, trạng thái Cần duyệt lại. Giữ các clip hiện có |
| Tệp | Thay đúng một ảnh, giọng, clip hoặc video |
| Toàn tập | Thay các phần khác nhau. Tài liệu không đổi giữ quyết định duyệt. Tệp dựng mới hơn được cất vào kho, tệp trong assets/ được giữ |

Quyết định duyệt cũ không tự quay lại. Quyền trả phí, tải lên và xuất bản cũng vậy. Quy trình cũ được đưa vào bản nháp để bạn [xem và chốt](workflow-customization.md). Sau khi khôi phục, xem [phần cần làm lại](production-reuse.md).

Tập đã xuất không sửa tại chỗ. Hãy tách thành tập mới. Tập mới bắt đầu chưa có quyết định duyệt nào và không ảnh hưởng tập gốc hay 07_Exports. Giọng và hình đã dựng đi theo sang tập mới, nên [chỉ đổi phụ đề](production-reuse.md#chỉ-đổi-chữ-phụ-đề) thì không phải dựng lại hình.

## Dòng lệnh

Chạy tại thư mục gốc, thay python3 bằng py -3 trên Windows. Kết quả trả JSON.

```bash
python3 -B scripts/version_manager.py list hoi-an
python3 -B scripts/version_manager.py save hoi-an --reason "Trước khi đổi nhạc"
python3 -B scripts/version_manager.py save hoi-an --full --reason "Trước khi xuất"
python3 -B scripts/version_manager.py compare hoi-an v2 v4
python3 -B scripts/version_manager.py compare hoi-an v2
python3 -B scripts/version_manager.py restore hoi-an v2 --segment 03
python3 -B scripts/version_manager.py fork hoi-an v2 hoi-an-2
python3 -B scripts/version_manager.py size hoi-an
python3 -B scripts/version_manager.py verify hoi-an
```

Compare với một số phiên bản sẽ so với bản hiện tại. Restore nhận một trong `--document script.md`, `--scene 05`, `--segment 03`, `--asset output/final-16x9.mp4` hoặc `--all`. Lệnh chỉ xem trước. Để áp dụng, chạy lại kèm `--apply --token TOKEN` với mã vừa nhận. Thêm `--partial` khi chấp nhận giữ tệp hiện tại ở những chỗ không còn nội dung cũ.

## Dung lượng và dọn dẹp

Size cho biết kho đang dùng bao nhiêu, phần tiết kiệm nhờ dùng chung, dung lượng cần cho bản đầy đủ tiếp theo và phần trống trên ổ. Công cụ dừng nếu ổ không đủ chỗ.

Không có phiên bản nào bị xóa tự động. `prune hoi-an v3` xem trước phần có thể xóa, thêm `--apply --token TOKEN` để xóa hẳn. Phiên bản có nội dung đã duyệt hoặc đã xuất bị khóa. Muốn xóa cần `unlock hoi-an v3 --confirm` sau khi bạn đồng ý riêng.

## Khi có sự cố

1. Nếu báo khóa, kiểm tra phiên khác. Chỉ bỏ thư mục rỗng versions/.lock khi chắc chắn tiến trình ghi đã dừng.
2. Nếu bị ngắt khi khôi phục, xem status. Ghi chú gần nhất nêu số của bản trước đó, dùng compare để đối chiếu. Mốc duyệt đã được mở lại từ trước nên không giữ nhầm quyết định cũ. Sau khi bỏ khóa còn sót, khôi phục lại từ bản đó nếu cần.
3. Nếu verify báo hỏng, lấy lại thư mục versions từ bản sao lưu. Không sửa tay các tệp trong kho.

Kho nằm tại `06_Projects/<slug>/versions/` và đi cùng tập khi sao lưu. Nếu bạn quản lý 06_Projects bằng Git riêng, thêm `versions/objects/` vào .gitignore của repo đó và sao lưu kho bằng cách khác.
