# Chọn quy trình sản xuất

Trong Codex, nhập `$video-workflow`. Trong Claude Code, dùng `/video-workflow`. Sau khi cập nhật bộ công cụ, chạy lại bước chuẩn bị theo [hướng dẫn cài đặt](installation.md) và mở lại ứng dụng nếu thiếu lệnh.

> Tạo quy trình travel-premium từ Detailed, hỏi gộp các lựa chọn liên quan. Áp dụng cho kênh travel.

> Riêng tập hoi-an, tôi đã có giọng đọc trong assets/audio/hoi-an.wav. Kiểm tra file và cho tôi nghe trước khi dựng.

| Mẫu | Cách trao đổi | Duyệt kế hoạch | Khi dựng |
|---|---|---|---|
| Guided | Giải thích từng bước | Riêng | Duyệt ảnh và từng đoạn |
| Standard | Nhóm lựa chọn liên quan | Chung | Duyệt từng đoạn |
| Streamlined | Tóm tắt ngắn | Chung | Xem bản ghép |
| Detailed | Hỏi từng lựa chọn | Riêng | Duyệt ảnh, giọng, khung ghép và từng đoạn |

Standard là mặc định khi tạo tập mới. Các mẫu đều giữ lần duyệt nghiên cứu khi áp dụng, brief, kế hoạch, review, bản ghép, bố cục và video cuối. Chỉ xuất khi có yêu cầu. Quyền tải lên, chi phí và quyền dùng tài nguyên cần được xác nhận riêng theo [quy trình sản xuất](workflow.md).

## Quản lý trong chat

| Nhu cầu | Ví dụ trong Codex |
|---|---|
| Danh sách và chi tiết | `$video-workflow list`, `$video-workflow show guided` |
| So sánh | `$video-workflow compare standard detailed` |
| Tạo hoặc sao chép | `$video-workflow create daily`, `$video-workflow duplicate detailed travel-premium` |
| Sửa | `$video-workflow edit daily` |
| Gán kênh đang dùng | `$video-workflow use daily` |
| Xem trước và đề xuất thay đổi | `$video-workflow preview hoi-an`, `$video-workflow apply hoi-an detailed` |
| Đặt lại hoặc chuyển vào thùng rác | `$video-workflow reset daily`, `$video-workflow delete daily` |
| Chuyển máy | `$video-workflow export daily daily.json`, `$video-workflow import daily daily.json` |

Các mẫu gốc chỉ đọc. Bản cá nhân nằm ở `.local/workflows/`, ngoài Git. Có thể dùng một quy trình cho nhiều [hồ sơ kênh](profile.md). Để xóa, chuyển những hồ sơ đang liên kết sang quy trình khác trước. Khi chuyển máy, nhập mẫu cá nhân trước hồ sơ kênh. Dùng tên tệp JSON mới tại thư mục gốc, chỉ gồm chữ Latin không dấu, số, dấu gạch ngang hoặc gạch dưới. Tệp xuất chứa tên và thiết lập quy trình, không kèm tài nguyên của tập.

## Ưu tiên và bàn giao

Áp dụng từ ưu tiên cao xuống thấp theo yêu cầu trực tiếp, source.md, quy trình chỉ định cho tập, tùy chọn riêng của profile, quy trình mặc định của profile và cuối cùng Standard. Chọn một mẫu mới sẽ thay bộ tùy chọn cấp thấp hơn. Ghi đè từng trường chỉ thay lựa chọn tương ứng. Hai trường cũ `review_images` và `segment_review` của profile vẫn ưu tiên hơn mẫu của kênh.

Xem trước `workflow.draft.json` cùng brief. Sau khi duyệt, `workflow.snapshot.json` giữ toàn bộ cấu hình và danh sách đầu vào trong tập. [Tiếp tục công việc](project-state.md) dùng bản chốt đó, kể cả khi đổi profile hoặc xóa mẫu cá nhân. Tập chưa có workflow vẫn theo tài liệu đã duyệt. Khi đổi giữa chừng, xem thay đổi, chốt lại các trường bị ảnh hưởng và giữ bản trước ở `workflow.snapshot.v1.json`, v2… Tập đã xuất dùng mã mới nếu cần phiên bản độc lập.

Ứng dụng đọc tài liệu và liệt kê ứng viên trong assets/images, assets/audio và assets/video. Trợ lý phân loại nhạc và lời đọc, xác minh nội dung và quyền sử dụng cùng bạn. Khai báo các loại `idea`, `research`, `script`, `storyboard`, `images`, `video`, `voice`, `music`, `subtitles`. Với nhiều tệp cùng loại, dùng một danh mục tương đối trong tập và rà từng mục riêng. Giọng đọc dùng trực tiếp đường dẫn tệp âm thanh.

| Trạng thái | Ý nghĩa |
|---|---|
| provided | Có tệp, chờ kiểm tra |
| verified | Người thực hiện đã xác minh và chọn sử dụng |
| missing | Chưa có |
| invalid | Không hợp lệ hoặc đã mất |
| not_required | Không cần theo nội dung đã duyệt |

Công cụ kiểm tra đường dẫn và sự hiện diện của tệp, người thực hiện xác minh chất lượng và quyền sử dụng. Khi đã chọn giọng có sẵn, không tạo lại bằng TTS. Với phương pháp C cần âm thanh theo cảnh và mốc từ tương thích. Nếu thiếu, dừng để xử lý dữ liệu thời gian với người dùng. Các tệp gốc được giữ nguyên.

## Dòng lệnh

Chạy từ thư mục gốc, dùng `py -3` thay `python3` trên Windows. Lệnh trả JSON. Xem [schema cấu hình](../config/workflow.schema.json) để biết các giá trị hợp lệ. Các ví dụ dùng cú pháp Bash.

```bash
python3 -B scripts/workflow_manager.py validate
python3 -B scripts/workflow_manager.py create daily --base streamlined
python3 -B scripts/workflow_manager.py show daily
python3 -B scripts/workflow_manager.py edit daily --token TOKEN --values '{"approvals":{"voice":true}}'
python3 -B scripts/workflow_manager.py use daily --profile travel
python3 -B scripts/workflow_manager.py resolve --profile travel
python3 -B scripts/workflow_manager.py prepare hoi-an --profile travel --inputs '{"voice":{"status":"provided","path":"assets/audio/hoi-an.wav"}}'
python3 -B scripts/workflow_manager.py preview hoi-an
```

Thay TOKEN bằng mã mới nhất từ show khi sửa, reset hoặc delete. Hai lệnh sau cần thêm `--confirm` sau khi đồng ý. Khi chỉnh đề xuất, dùng mã từ preview. Các lệnh quản lý khác dùng đối số giống bảng lệnh chat. Dùng `--no-profile` nếu bỏ qua hồ sơ, `--workflow ID` để chọn riêng cho tập. Trợ lý chuyển lựa chọn từ source.md sang `--source` và yêu cầu trực tiếp sang `--values`, ví dụ `'{"approvals":{"segments":"assembly"}}'`.

Sau khi duyệt brief và đề xuất, ghi các cờ từ preview vào tài liệu của tập, chốt profile nếu có rồi dùng `snapshot hoi-an --token TOKEN --confirm` với mã đề xuất. Để điều chỉnh khi đã chốt, dùng `apply hoi-an current --values '{"approvals":{"voice":true}}'` hoặc `apply hoi-an detailed`. Có thể thêm `--inputs` để cập nhật từng loại đầu vào. Sau khi duyệt thay đổi, cập nhật các tài liệu liên quan, chốt lại và ghi quyết định bằng project_state.py save với mã trạng thái mới. Nếu có xung đột, đọc lại trước khi ghi.

Khi dựng, chỉ ghi mốc thực tế theo status. Dùng `finish SLUG voice_review` sau khi duyệt giọng, `finish SLUG composite` sau khi duyệt khung ghép, kèm `--token TOKEN` và ghi chú quyết định. Kiểm tra trạng thái sau mỗi mốc.
