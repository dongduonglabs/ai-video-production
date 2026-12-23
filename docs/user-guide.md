[Trang chủ](../README.md) / [Cài đặt](installation.md)

# Làm video đầu tiên

## 1. Gửi ý tưởng

Mở thư mục gốc của bộ công cụ. Trong chat, gõ `$video-brainstorm` với Codex hoặc `/video-brainstorm` với Claude Code. Thêm chủ đề, đối tượng xem và thời lượng nếu đã biết.

> Mình muốn làm video 60 giây cho học sinh tiểu học. Vì sao có mưa? Mình muốn trẻ nhìn hình là hiểu, chưa có ảnh hay kịch bản.

Nếu chỉ có tên địa điểm hoặc một câu hỏi, cứ gửi trước. Bạn cũng có thể đưa kịch bản có sẵn, ghi rõ điều cần giữ hoặc chỉ yêu cầu kiểm chứng thông tin. Chỉ hỏi tư vấn sẽ chưa tạo tập.

## Nên chọn mẫu nào?

Cùng một chủ đề có thể kể theo nhiều cách. Chọn theo điều bạn muốn người xem nhớ sau khi xem. Nếu còn phân vân, nhắn “Đề xuất giúp mình” kèm chủ đề để nhận một gợi ý có lý do.

| Mẫu | Khi nào nên chọn? | Ví dụ với Tràng An |
|---|---|---|
| **[Data · So sánh số liệu](templates/data.md)** (`data`) | Muốn người xem so sánh các lựa chọn qua biểu đồ, chi phí hoặc thời gian. | Đi Tràng An tự túc và theo tour chênh nhau bao nhiêu tiền? |
| **[Documentary · Phim tài liệu](templates/documentary.md)** (`documentary`) | Muốn kể chuyện có thật qua cảnh quay, tư liệu và lời thuyết minh về lịch sử hoặc thiên nhiên. | Cảnh quan núi đá và sông nước Tràng An hình thành ra sao? |
| **[Explainer · Giải thích từng bước](templates/explainer.md)** (`explainer`) | Muốn trả lời một câu hỏi cụ thể bằng sơ đồ, hình minh hoạ và ví dụ dễ hiểu. | Dùng hình cắt lớp để giải thích cách nước tạo lối đi xuyên núi đá vôi. |
| **[3D khối đồ chơi](templates/toy-3d.md)** (`3d`) | Muốn người xem hiểu một công trình hoặc hiện tượng nhờ nhìn mô hình 3D được cắt lớp, xoay và thử hỏng. | Dựng khối núi đá, cho nước chảy qua để thấy hang được khoét dần. |
| **[Địa danh](templates/place.md)** (`place`) | Muốn giới thiệu một nơi. Bản đồ chỉ đường đến, rồi vài lý do nên ghé kèm mẹo đi lại. | Tràng An có gì để đi trọn một ngày? |
| **[Story · Kể chuyện](templates/story.md)** (`story`) | Muốn người xem theo chân nhân vật gặp thử thách, tìm cách giải quyết và trải qua một bất ngờ. | Một bạn nhỏ đánh rơi bản đồ trước giờ xuống thuyền. Liệu bạn ấy có tìm lại được? |

Muốn giới thiệu một nơi để người xem ghé thăm, chọn **Địa danh**. Nếu trọng tâm là cảnh quay thật và lịch sử địa phương, **Documentary** phù hợp hơn.

Trả lời bằng số, tên hoặc mã mẫu. Ví dụ “Chọn Địa danh, Tràng An, 60 giây, mình thêm nhạc trên TikTok”. Nếu đã gửi chủ đề, chỉ cần nói tên mẫu hoặc số đang hiển thị.

Với câu hỏi về mưa ở trên, chọn **Explainer** để xem từng bước bằng sơ đồ. Nếu muốn bám theo một trận mưa có thật qua cảnh quay và phỏng vấn, chọn **Documentary**.

## 2. Duyệt từng phần trong chat

**Dùng đúng tên thư mục tập** mà Brainstorm báo. Thay `ninh-binh-01` trong [bảng lệnh](skills.md) bằng tên đó. Trong cùng cuộc trò chuyện, bạn có thể trả lời bằng tiếng Việt sau khi đọc kết quả.

1. Chọn thông tin từ bảng nghiên cứu. Ví dụ “Giữ B1, B3, bỏ B2. Duyệt nghiên cứu.”
2. Chọn cách kể và các chi tiết còn mở. Ví dụ “Chọn hướng 2, mở bằng cảnh bạn nhỏ quên ô. Giọng nam, chỉ giữ tiếng mưa dưới lời kể. Duyệt ý tưởng và sang Plan.”
3. Xem lời đọc, từng cảnh và tư liệu cần chuẩn bị. Yêu cầu sửa hoặc duyệt kế hoạch, ghi rõ ảnh được tạo hay tải. Chuyển sang Review.
4. Nếu Review báo lỗi, sửa và kiểm tra lại. Khi đạt, duyệt báo cáo và chuyển sang Cook. [Duyệt lần lượt từng phân đoạn](workflow.md#duyệt-từng-phân-đoạn), bản ghép thử và bảng khung hình trước khi render, rồi xem bản hoàn chỉnh trong `06_Projects/<tên-tập>/output/` trước khi xuất.

Mỗi lần cần bạn quyết định, trợ lý mở đầu bằng dấu ⏸. Xem [danh sách các lần hỏi](workflow.md#khi-nào-trợ-lý-sẽ-hỏi-bạn). Trợ lý lưu những quyết định này trong thư mục tập. Xem [các lần duyệt và file tương ứng](workflow.md) nếu cần tạm dừng hoặc quay lại sửa.

## Khi bạn tự làm và tự duyệt

Để giảm số lần dựng lại, hãy chốt **một điều người xem cần nhớ**. Thử điền câu “Sau khi xem, người xem có thể giải thích …”. Khi xem kịch bản, đánh dấu những cảnh không giúp trả lời câu đó.

| Lúc xem | Thử làm gì? | Ví dụ phản hồi trong chat |
|---|---|---|
| Kịch bản | Đọc thành tiếng và bấm giờ. Nghe xem chỗ nào phải nói quá nhanh. | “Rút câu 2 còn một ý, giữ nguyên số liệu và nguồn. Cho mình duyệt lại lời.” |
| Phân đoạn | Tắt tiếng, xem trên điện thoại. Kiểm tra chủ thể, dấu tiếng Việt và chữ bị che. | “Đoạn 1 bản v2, 00:06–00:08, nhãn che mũi tên. Dời nhãn lên, giữ nhịp. Cho xem lại đoạn này.” |
| Bản ghép | Nghe mà không nhìn màn hình, rồi xem lại cả hình lẫn tiếng ở tốc độ thật. | “Ở 00:12 nhạc lấn câu trả lời. Hạ nhạc riêng câu này và phát lại cả điểm nối.” |

**Khi quay lại hôm sau**, dùng tên thư mục tập trong câu “Đọc trạng thái tập thu-bong-do, cho mình biết bản nào đã duyệt, còn vướng gì và một việc cần quyết định tiếp. Chưa dựng thêm.”

Sau khi xuất, ghi một điều nên giữ và một điều muốn thử ở tập sau. Ví dụ “Giữ câu hỏi mở đầu. Tập sau thử đưa hình so sánh lên trước lời giải”. Có thể ghi trong ghi chú riêng của tập, không cần thêm bước duyệt.

## 3. Tìm video đã dựng

Mở `06_Projects/<tên-tập>/output/` để xem video, phụ đề, ảnh thu nhỏ và bìa dọc. Sau khi duyệt xuất, lấy bản dọc ở `07_Exports/Vertical_9x16/` và bản ngang ở `07_Exports/Horizontal_16x9/`.

Muốn đổi vài chữ phụ đề sau khi đã xuất? Nhắn “Tách tập này thành bản mới rồi đổi phụ đề cảnh 09 thành …”. Video đã xuất giữ nguyên, giọng và hình được dùng lại. Xem [chỉ đổi chữ phụ đề](production-reuse.md#chỉ-đổi-chữ-phụ-đề).

## Tuỳ chọn · Chuẩn bị tư liệu trước khi bắt đầu

Bạn có thể nhờ trợ lý tạo thư mục. Nếu muốn tự đặt tên trước, chạy lệnh dưới đây từ thư mục gốc trong Terminal. Dùng chữ thường không dấu, chữ số và dấu gạch nối.

```bash
scripts/new_project.sh travel-da-nang-guide
```

Thư mục sau khi tạo

```
06_Projects/travel-da-nang-guide/
├── source.md        ← ý tưởng, kịch bản và mong muốn nếu có
└── assets/
    ├── images/      ← ảnh dùng trong video
    ├── audio/       ← nhạc / âm thanh riêng cho video này
    ├── video/       ← cảnh quay
    ├── refs/        ← tham khảo, không đưa vào video
    └── CREDITS.md   ← nguồn + giấy phép từng file
```

Trong chat, gọi `$video-brainstorm travel-da-nang-guide` hoặc `/video-brainstorm travel-da-nang-guide` kèm ý tưởng. Ảnh riêng là tuỳ chọn. Nếu cần ảnh mới, trợ lý sẽ liệt kê cảnh, nguồn, cách chuẩn bị và chi phí để bạn duyệt. Chỉ dùng ảnh trên web làm tư liệu xuất bản khi có quyền sử dụng phù hợp.

Để dùng cùng tên kênh, giọng văn và lời mời tương tác qua nhiều tập, điền [quy ước thương hiệu](../01_Brand/brand.md). Các mục để trống dùng mặc định.
