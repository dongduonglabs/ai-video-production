[Thư viện mẫu](../../README.md) / [Chọn mẫu](../user-guide.md)

# Data · So sánh số liệu

![Biểu đồ ước tính số âm tiết cho ba thời lượng](../previews/data.jpg)

**Chọn mẫu này khi** người xem cần so sánh các con số hoặc nhìn thấy xu hướng. Nếu mục tiêu là hiểu cách một quá trình diễn ra, xem [Explainer](explainer.md).

## Thử trong chat

```text
$video-brainstorm data So sánh lượng lời đọc cho 30, 60 và 90 giây theo quy ước 200 âm tiết mỗi phút của project. Dùng biểu đồ thanh và nói rõ đây là ước tính.
```

Trong Claude Code, đổi `$video-brainstorm` thành `/video-brainstorm`.

## Bạn có thể chuẩn bị gì?

Gửi bảng số liệu, đơn vị, mốc thời gian và nguồn nếu có. Nếu chưa có dữ liệu, nêu câu hỏi cần so sánh để trợ lý tìm nguồn. Số liệu chưa kiểm chứng cần được làm rõ trước khi đưa lên hình.

## Ví dụ cách kể

Hình trên dùng [quy ước của Plan](../../.claude/skills/video-plan/SKILL.md). Với 200 âm tiết mỗi phút, 30 giây lời liên tục tương ứng khoảng 100 âm tiết. Dành thời gian cho nhạc và khoảng nghỉ sẽ làm số âm tiết có thể đọc giảm đi.

## Nội dung cần xem ở từng bước

| Bước | Trợ lý trình để bạn xem |
|---|---|
| Brainstorm | Trình câu hỏi so sánh, chỉ số, đơn vị, kỳ dữ liệu và nguồn. Chỉ rõ dữ liệu thiếu hoặc khác định nghĩa có thể làm đổi kết luận. |
| Plan | Trình lời đọc, phụ đề và biểu đồ mẫu dùng số thực tế. Cho xem trục, mốc gốc, cách tính, mẫu số và quy tắc làm tròn nếu có. |
| Review | Tính lại số chính và đối chiếu số đọc với số trên hình. Rà các nhóm có cùng kỳ và định nghĩa không, trục có làm sai cảm nhận chênh lệch không. |
| Cook | Duyệt biểu đồ đã ghép cùng nhãn, nguồn và phụ đề ở cỡ điện thoại. Xem thử nhịp hiện số, rồi rà việc giữ thang đo và màu nhóm qua điểm cắt. |

Biểu đồ thanh bắt đầu từ 0. Trên điện thoại, ưu tiên mỗi màn hình một biểu đồ và giữ ít nhất 5 giây.

[Quy trình duyệt](../workflow.md) · [Quy tắc dựng](../../04_Templates/Formats/format-data.md)
