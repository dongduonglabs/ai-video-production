# Tiếp tục một tập ở phiên mới

Mở thư mục gốc của bộ công cụ. Hỏi “Các video đang làm đến đâu?” hoặc “Tiếp tục tập hoi-an”. Nếu có nhiều tập phù hợp, chọn mã tập trong danh sách. Để bàn giao, có thể nhắn “Tạm dừng hoi-an, lần sau bổ sung ảnh Chùa Cầu”.

| Mục đích | Codex | Claude Code |
|---|---|---|
| Danh sách | `$video-status` | `/video-status` |
| Xem một tập | `$video-status hoi-an` | `/video-status hoi-an` |
| Lịch sử | `$video-status hoi-an history` | `/video-status hoi-an history` |
| Đối chiếu | `$video-status hoi-an check` | `/video-status hoi-an check` |
| Tiếp tục | `$video-resume hoi-an` | `/video-resume hoi-an` |
| Tạm dừng | `$video-resume hoi-an pause` | `/video-resume hoi-an pause` |

Sau khi cập nhật bộ công cụ, chạy lại bước chuẩn bị trong [hướng dẫn cài đặt](installation.md) và mở lại ứng dụng nếu chưa thấy lệnh mới.

## Những gì đi theo tập

Trong `06_Projects/<slug>/`, `project.state.json` tổng hợp tiến độ theo [schema](../config/project-state.schema.json). Mỗi dòng `project.events.jsonl` lưu một mốc, quyết định ngắn và các bước đã kiểm tra. Sao lưu cả thư mục tập, kể cả clip trong tmp, và các tệp đã xuất ở 07_Exports. Đọc lại ghi chú trước khi chia sẻ. Xem thêm [hồ sơ đã chốt](profile.md).

Các skill lưu mốc khi làm việc. Nếu đóng ứng dụng đột ngột, có thể khôi phục tới lần lưu gần nhất và đối chiếu tệp thật. Nội dung chỉ có trong chat chưa lưu có thể mất. Khi hai người mở cùng tập, hãy để một người sửa tài liệu mỗi lần. Khóa ghi và mã phiên chỉ bảo vệ hai tệp tiến độ.

Tài liệu đã duyệt và sổ phân đoạn quyết định nội dung. Khi bỏ nghiên cứu theo quy trình, ghi dòng “Không nghiên cứu: lý do cụ thể” trong brief. Tập cũ đã duyệt đủ brief, kịch bản, storyboard và review thì không cần bổ sung dòng này. Nếu tập cũ thiếu bằng chứng, đối chiếu trước khi tiếp tục. Xem danh sách không tạo tệp. Tập trong _archive được ẩn. Khi tiếp tục tập cũ, có thể xác nhận lại các mốc đã làm dựa vào bằng chứng mà không cần dựng lại.

Trong [sổ phân đoạn](../.claude/skills/video-cook/templates/segments.md), dùng đúng mã phần của storyboard. Mỗi phiên bản có một dòng. Giữ các dòng cũ và ghi phản hồi vào phiên bản tương ứng. Đường dẫn clip tính từ thư mục tập. Cột cuối bắt đầu bằng một trong các từ: chờ hình, chưa dựng, chờ duyệt, cần sửa, đã duyệt, cần duyệt lại. Sau đó là dấu chấm phẩy, ngày và phản hồi, ví dụ `Đã duyệt; 2026-12-22`. Duyệt vùng sửa và duyệt clip đầy đủ là hai quyết định riêng. Với bảng cũ khác mẫu, cần đối chiếu và chuẩn hóa có sự đồng ý của người dùng.

## Dòng lệnh

Chạy từ thư mục gốc, thay `python3` bằng `py -3` trên Windows. Thêm `--json` cuối lệnh để đọc dữ liệu có cấu trúc.

```bash
python3 -B scripts/project_state.py list
python3 -B scripts/project_state.py list --status awaiting_approval --since 2026-01-01
python3 -B scripts/project_state.py list --template toy-3d --profile travel
python3 -B scripts/project_state.py status hoi-an
python3 -B scripts/project_state.py history hoi-an
python3 -B scripts/project_state.py check hoi-an
python3 -B scripts/project_state.py pause hoi-an --note "Chờ ảnh Chùa Cầu"
python3 -B scripts/project_state.py resume hoi-an
```

Danh sách sắp theo lần ghi gần nhất, dùng ngày UTC và lấy thời gian thư mục nếu chưa có nhật ký. Kiểm tra trả mã 1 khi có cảnh báo hoặc vướng mắc. Các tập đã xuất được đối chiếu nội dung tệp nên việc đọc danh sách lớn có thể mất thời gian.

| Lệnh sau tên script | Khi dùng |
|---|---|
| `init SLUG` | Tạo mốc đầu cho tập mới, new_project.sh đã gọi sẵn |
| `save SLUG --token TOKEN --note "…"` | Sau khi cập nhật tài liệu, lựa chọn, phiên bản clip hoặc quyết định |
| `save SLUG --token TOKEN --hold awaiting_input --note "…"` | Ghi lý do chờ. Có thể dùng changes_requested, failed hoặc blocked |
| `resume SLUG --token TOKEN --note "…"` | Sau khi kiểm tra, ghi cách đã giải quyết vướng mắc |
| `finish SLUG GATE --token TOKEN --note "…"` | Ghi một mốc Cook đã thực hiện hoặc đã được duyệt |
| `reopen SLUG --token TOKEN` | Mở lại bước render và duyệt cuối khi đầu ra đổi |
| `save SLUG --token TOKEN --suffix _v2` | Sau khi xuất bộ tệp có tên dạng hoi-an_v2_9x16.mp4 và đánh dấu storyboard exported |

Thay TOKEN bằng trường `token` khi đọc status trước khi sửa và dùng giá trị mới sau mỗi lần ghi. Nếu mã thay đổi, đọc lại và so sánh trước khi tiếp tục. Ghi chú tối đa 500 ký tự trên một dòng. Chỉ ghi quyết định và đường dẫn tương đối, tránh dữ liệu xác thực.

GATE theo thứ tự là `assets` (tư liệu), `images` (nếu cần duyệt ảnh), `voice` (lời đọc hoặc lý do bỏ qua), sau đó cập nhật từng dòng phân đoạn bằng save nếu có. Tiếp theo là `assembly` (ghép và rà điểm cắt), `preview` (khi duyệt phân đoạn), `layout` (duyệt bảng khung hình), `render` (đã kiểm tra bản cuối) và `final` (người dùng duyệt). Chỉ ghi quyết định thực tế. Lệnh finish ghi nhận kết quả do người vận hành xác minh. Công cụ kiểm tra tệp có dữ liệu và so sánh nội dung bản cuối, chất lượng hình và tiếng vẫn theo [quy trình Cook](workflow.md). Chỉ xuất khi người dùng yêu cầu.

## Khi tiến độ bị lệch

1. Xem `check SLUG`, lịch sử và tài liệu liên quan. Nếu vừa sửa tài liệu, dùng save để lưu mốc sau khi đối chiếu.
2. Nếu state bị hỏng, dùng `rebuild SLUG` để xem bản đề xuất. Sau khi đồng ý, chạy `rebuild SLUG --apply --token TOKEN`. Bản cũ được giữ bên cạnh với đuôi .bak. Nếu nhật ký hỏng, dừng ghi và khôi phục nhật ký từ bản sao lưu trước.
3. Nếu báo khóa, kiểm tra phiên khác. Chỉ gỡ thư mục rỗng .state.lock khi chắc chắn tiến trình ghi đã dừng.
4. Nếu thiếu tệp hoặc bằng chứng duyệt, khôi phục đúng phiên bản hoặc hỏi lại. Không dùng ghi chú cũ để suy ra quyền thanh toán, tải lên hoặc xuất video.

Với [quy trình đã chốt](workflow-customization.md), theo đúng bước trả về từ status. Có thể có thêm mốc duyệt giọng `voice_review` và khung ghép `composite`. Khi dùng giọng đã xác minh, bỏ qua bước tạo giọng. Duyệt bản ghép `preview` trước khi duyệt bảng khung hình cho cả hai cách xem clip.
