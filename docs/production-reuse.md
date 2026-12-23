# Khi sửa video cần làm lại những gì?

Hỏi “Nếu đổi nhạc nền tập Hội An thì cần làm lại phần nào?” hoặc dùng `$video-reuse hoi-an plan` trong Codex và `/video-reuse hoi-an plan` trong Claude Code. Khi mới cập nhật, chạy lại bước chuẩn bị theo [hướng dẫn cài đặt](installation.md).

| Mục đích | Ví dụ Codex |
|---|---|
| Xem tình trạng | `$video-reuse hoi-an` |
| Kiểm tra tệp | `$video-reuse hoi-an check` |
| Tìm đầu vào thay đổi | `$video-reuse hoi-an changes` |
| Xem phạm vi ảnh hưởng | `$video-reuse hoi-an scene 05`, `$video-reuse hoi-an segment 04` |
| Tổng hợp số lượng | `$video-reuse hoi-an report` |
| Xem trước khi lập lại danh mục | `$video-reuse hoi-an rebuild-index` |

## Đọc kết quả

| Mã | Ý nghĩa |
|---|---|
| valid | Khớp đầu vào và kết quả đã kiểm tra |
| stale | Cần cập nhật hoặc kiểm tra lại sau thay đổi |
| missing | Thiếu tệp |
| corrupt | Tệp không đọc được hoặc mốc từ không hợp lệ |
| untracked | Chưa có căn cứ so sánh |
| needs_review | Cần đối chiếu nội dung, nguồn hoặc quyết định |
| blocked | Có đầu vào lỗi hoặc còn thiếu |

Một mục trong báo cáo có thể là công thức, mốc thời gian, tài nguyên hoặc tệp kết quả. Chỉ dùng số lượng trong cùng nhóm để so sánh. Thời gian báo cáo là thời gian phân tích. Dung lượng trung gian tính theo đường dẫn trong tmp. Công cụ không suy ra chi phí từ số mục.

## Thiết lập cho tập

Dùng mã cảnh ổn định, tiêu đề `### Cảnh 05`, các dòng Lời đọc, Phụ đề, Hình ảnh, Nguồn hình, Prompt AI và Bản 9:16 theo mẫu storyboard. Ghi rõ thông tin về nhà cung cấp, model, seed nếu có và đường dẫn ảnh tham chiếu ngay trong cảnh. Đặt đường dẫn trong dấu nháy ngược, ví dụ `assets/images/thuyen xanh.png`. Khi nhiều cảnh dùng chung ảnh, ghi đường dẫn ở từng cảnh. Có thể ghi cả thư mục, ví dụ `02_Assets/Characters/_personal/bong/`, để theo dõi mọi tệp hình và tiếng trong đó. Ghi các phần trong bảng Duyệt phân đoạn theo thứ tự, ví dụ `01–03` hoặc `01, 03`. Trong cột khổ xem của segments.md, ghi thêm `bgm:mixed` nếu nhạc nền đã trộn vào clip. Với sổ cũ thiếu thông tin, nghe và kiểm tra trước khi quyết định giữ clip.

Các tài nguyên dùng chung có thể tham chiếu từ 01_Brand, 02_Assets hoặc 03_Audio theo đường dẫn tương đối từ repo. Đầu vào khác nằm trong tập. Công cụ đọc các tham chiếu đã khai báo, tệp trong thư mục dựng theo khổ và cấu hình đã chốt. Rà thủ công các tệp được chọn bởi mã động, tên tệp không chuẩn, giấy phép, chất lượng, ngữ nghĩa và độ khớp nội dung. Nếu không đủ thông tin thì xác minh trước khi dùng. Thay đổi cấu hình tương tác hoặc profile hiện tại không sửa lựa chọn đã chốt.

## Mốc duyệt nào mở lại?

Khi tập đã có danh mục, project_state.py so nội dung hiện tại với lần lưu tiến độ gần nhất, gồm cả cảnh chưa được ghi vào danh mục. Mốc sớm nhất bị ảnh hưởng và các mốc sau nó cần duyệt lại.

| Thay đổi | Làm lại từ mốc |
|---|---|
| Hình, prompt, nguồn hình, phong cách, logo, thêm cảnh | assets |
| Lời đọc, giọng, tốc độ | voice |
| Thứ tự cảnh, chuyển động, chữ trên hình, nhạc | assembly |
| Câu chữ, ngắt dòng và kiểu phụ đề | layout |
| Thumbnail, ảnh bìa | render |

Ghi chú thêm trong CREDITS.md và source.md không mở lại mốc nào nhưng vẫn cần đối chiếu và ghi nhận trước khi chốt render. Ghi danh mục trước hay sau khi lưu tiến độ đều cho cùng kết quả. Cập nhật bộ công cụ không làm mất mốc duyệt, trừ khi cách tạo kết quả thay đổi.

## Chỉ đổi chữ phụ đề

Mặc định phụ đề theo đúng lời đọc. Muốn chữ hiện khác lời, ghi câu mới trong ngoặc kép ở dòng Phụ đề của cảnh, dùng ` | ` để xuống dòng.

```markdown
- **Lời đọc:** Riêng nhịp cầu nặng khoảng một nghìn bốn trăm tấn.
- **Phụ đề:** "Riêng nhịp cầu | ≈ 1.400 tấn"
```

Chạy lại `hf/build_hf.py`, rồi `hf_post.py` kèm `--render`. Giọng, mốc thời gian và hình đã dựng được dùng lại, chỉ gắn chữ và xuất lại. Một phim 60 giây mất khoảng hai phút cho cả hai khổ trên máy Apple M1. Câu mới có số từ khác lời đọc vẫn chạy theo giọng. Kiểm tra chất lượng nhắc bạn xem lại các cảnh có phụ đề riêng.

Tập đã xuất được giữ nguyên. [Tách thành tập mới](versions.md) từ phiên bản mới nhất rồi đổi phụ đề ở tập mới. Tập mới vẫn dùng được hình và giọng đã có. Các tài liệu cần duyệt lại, phần không đổi có thể duyệt cùng một lượt.

## Thao tác từ dòng lệnh

Tại thư mục gốc, thay python3 bằng py -3 trên Windows. Kết quả trả JSON. Ví dụ trong Bash.

```bash
python3 -B scripts/production_reuse.py inspect hoi-an
python3 -B scripts/production_reuse.py plan hoi-an --scene 05
python3 -B scripts/production_reuse.py plan hoi-an --segment 04
python3 -B scripts/production_reuse.py plan hoi-an --storyboard storyboard.v2.md
python3 -B scripts/production_reuse.py changes hoi-an
python3 -B scripts/production_reuse.py check hoi-an
python3 -B scripts/production_reuse.py report hoi-an
```

Các lệnh trên chỉ đọc. Check trả mã 1 khi còn mục phải xử lý. Thêm `--save-report` để lưu báo cáo tại tmp/reuse/analysis.json. Bản storyboard đề xuất phải nằm trong tập. Kết quả giả định chỉ phục vụ thảo luận.

1. Khi có kết quả đã kiểm tra, xem inspect và đối chiếu nguồn thực tế. Dùng `record hoi-an --verified --token TOKEN --node voice.05` để ghi riêng một mục. Dùng nhiều --node để ghi kèm các đầu vào chưa được ghi nhận. Thay TOKEN bằng mã vừa nhận từ inspect. Nếu đầu vào đã đổi mà tệp kết quả còn nguyên, lệnh dừng và nêu tên từng mục. Dựng lại mục đó. Khi đã xem lại và tệp cũ vẫn đúng, chẳng hạn chỉ sửa cách diễn đạt phần mô tả, ghi từng --node kèm `--accept-unchanged`. Phân đoạn có đầu vào đổi cần thêm một dòng phiên bản mới trong segments.md và duyệt lại, kể cả khi giữ nguyên clip. Chỉ bỏ --node khi tất cả kết quả đã được xác minh. Nếu cũ hoặc thiếu tệp, đối chiếu từng nhóm trước. Không lấy việc tệp tồn tại làm bằng chứng phê duyệt.
2. Trước khi sửa, giữ danh mục cũ. So sánh sau khi sửa, lưu tiến độ bằng [project_state.py](project-state.md) trước khi cập nhật danh mục. Đối chiếu thay đổi kịch bản với storyboard và kiểm tra nguồn mới. Tạo phiên bản riêng cho nội dung đã duyệt. Giữ quyết định hợp lệ, duyệt lại clip thay đổi và kiểm tra điểm nối hai phía. Lưu từng nhóm kết quả sau khi đã kiểm tra. Chỉ ghi nhận bộ đầu ra mới sau khi so khớp thực tế, sau đó cập nhật mốc render và chờ duyệt bản cuối.
3. Nếu danh mục hỏng, dùng `rebuild-index hoi-an` để xem trước. Sau khi người dùng đồng ý và đã kiểm tra, thêm `--verified --token TOKEN` và chọn các --node nếu cần. Danh mục cũ được giữ dưới tmp/reuse. Lập lại một phần chỉ giữ những mục đã lựa chọn. Ghi nhận kỹ thuật không thay thế phê duyệt nội dung.
4. Nếu có xung đột, đọc lại trạng thái. Chỉ bỏ thư mục khóa rỗng tmp/reuse/write.lock hoặc .state.lock sau khi xác nhận tiến trình ghi đã dừng.

## Khi dựng

- Với make_vo.py, mỗi cảnh đọc xong được lưu ngay, lỗi ở cảnh sau không làm mất cảnh trước. Dùng `--only 3` để tạo riêng một cảnh. Khi xóa hoặc đổi chỗ cảnh, giữ nguyên mã cảnh, chạy lại make_vo.py để cập nhật thứ tự (không đọc lại lời cũ) rồi sắp lại SCENES trong hf/build_hf.py. Kiểm tra cả MP3, thông tin giọng, tốc độ và mốc từ trước khi tạo lại. Giữ quyền gửi nội dung ra ngoài theo quy trình. Không chạy dịch vụ giọng cho tập có lời đọc cung cấp sẵn.
- Với cách C, cập nhật mã dựng và chạy lại hf/build_hf.py trước khi render. Ảnh nguồn đã thay được chép lại vào hai khổ. Hậu kỳ dừng khi ảnh, thứ tự cảnh hoặc HTML còn là bản cũ. Bản render xong của một khổ được giữ khi khổ kia lỗi. Dùng hf_post.py không có --render cho hậu kỳ khi bản joined đã kiểm tra còn phù hợp. Dùng --only 9x16 cho bản dọc. --force yêu cầu xử lý lại kết quả tương ứng. Khi thay đổi bên trong timeline chung có thể cần render lại cả khổ hình.
- Với cách A, dùng clip tmp/c16/s05.mp4 hoặc tmp/c916/s05.mp4 còn phù hợp và ghép lại theo thứ tự hiện tại. Với B và D kiểm tra nguồn trước khi yêu cầu tạo mới. Khi thay đổi thời lượng, đo lại và kiểm tra toàn bộ mốc bị dịch.
- Dùng layout_qa.py sheet với --scenes 4,5,6 để xem vùng sửa. Vẫn cần bảng khung hình đầy đủ và các lần duyệt theo [quy trình của tập](workflow-customization.md).
- Các script giọng và hậu kỳ tạo kết quả trong tmp/reuse/staging, giữ dữ liệu thay thế trong tmp/reuse/previous. Khi bị tắt đột ngột, kiểm tra lại tệp và bản lưu trước khi tiếp tục. Không tự dọn các bản này. Sao lưu cả thư mục tập, gồm production.manifest.json và kết quả trung gian.
