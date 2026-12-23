[Trang chủ](../README.md) / [Hướng dẫn người dùng](user-guide.md)

# Duyệt từng bước sản xuất

Mọi file bên dưới nằm trong `06_Projects/<tên-tập>/`. Trong cùng cuộc trò chuyện, bạn có thể duyệt, yêu cầu sửa hoặc tạm dừng bằng tiếng Việt. Chỉ đọc kết quả và chọn điều mình muốn, trợ lý sẽ cập nhật hồ sơ.

Xem [tùy chỉnh quy trình](workflow-customization.md) để chọn duyệt chung hoặc riêng kịch bản và storyboard, thêm lần nghe giọng hoặc chọn xem bản ghép.

## Khi nào trợ lý sẽ hỏi bạn

Mỗi lần dừng chờ bạn, tin nhắn mở đầu bằng dấu ⏸, ví dụ “⏸ Chờ bạn duyệt · Bước 1/4 Brainstorm · Tiếp theo: brief”. Không thấy dấu này nghĩa là trợ lý chỉ báo tiến độ.

**Duyệt nội dung.** Bảng này theo quy trình Standard. Một tập ba phân đoạn dừng khoảng 10 lần. Con số chính xác có sau bước Plan.

| Chặng | Bạn quyết định | Số lần |
|---|---|---|
| 1. Brainstorm | Giữ hay bỏ thông tin nào. Bỏ qua khi không cần nghiên cứu | 1 |
| 1. Brainstorm | Hướng kể, màu, nhạc, giọng đọc | 1 |
| 2. Plan | Lời đọc và từng cảnh | 1 |
| 3. Review | Chấp nhận kết quả kiểm tra hay sửa thêm | 1 |
| 4. Cook | Từng phân đoạn có chuyển động. Cảnh nhiều lớp có thể xem thêm khung ghép | 1 mỗi phân đoạn |
| 4. Cook | Bản ghép thử và bảng khung hình | 1–2 |
| 4. Cook | Bản cuối và cho phép xuất | 1 |

Guided và Detailed hỏi nhiều hơn, Streamlined bỏ phần duyệt từng phân đoạn. Xem [chọn quy trình](workflow-customization.md).

**Xin phép.** Chỉ hỏi khi tập cần tới, luôn kèm nguồn, dung lượng hoặc chi phí.

- Tải công cụ, giọng đọc, thư viện 3D hoặc trình duyệt dựng hình.
- Gửi lời đọc ra dịch vụ ngoài như Edge TTS.
- Tải ảnh, nhạc hoặc tạo ảnh bằng AI.
- Bất cứ việc gì tốn tiền.
- Video dự kiến dài hơn 180 giây.

**Hộp thoại của ứng dụng.** Claude Code và Codex có thể tự hỏi quyền chạy lệnh hoặc sửa tệp. Đây là lớp bảo vệ của ứng dụng, không phải bước duyệt video. Đồng ý ở đó không có nghĩa là bạn đã duyệt nội dung.

## 1. Brainstorm · Chọn nội dung và cách kể

**Lần duyệt đầu** dành cho thông tin thực tế. Trợ lý nghiên cứu, kiểm tra các ý bạn gửi, ghi đường dẫn, ngày xem và đề xuất giữ, bỏ hoặc dự phòng vào `research.md`. Nếu một số liệu chưa chắc chắn, bạn có thể yêu cầu tìm thêm nguồn hoặc bỏ ý đó. Truyện hư cấu thuần tuý có thể bỏ qua nghiên cứu.

> Giữ B1 và B3. Bỏ B2 vì giá vé dễ thay đổi. Duyệt nghiên cứu.

**Lần duyệt tiếp theo** dành cho bản tóm tắt ý tưởng (`brief.md`). Trợ lý đề xuất 2–3 hướng kể. Chọn câu hỏi mở đầu, người xem, hình ảnh, giọng đọc và [nhạc](music.md).

> Chọn hướng 2, giọng nam, màu xanh ngọc và cam, thêm nhạc khi đăng TikTok. Duyệt brief và sang Plan.

## 2. Plan · Đọc thử trước khi dựng

`script.md` là lời kể và chữ trên màn hình. `storyboard.md` là bảng phân cảnh ghi thời gian, hình, chuyển động, âm thanh, nguồn và cách sắp xếp cho từng khổ hình. Đọc thử câu đầu, kiểm tra chỗ nào cần nhìn lâu và ảnh nào còn thiếu.

> Rút câu mở đầu xuống ba giây. Cảnh 3 cần thấy rõ mũi tên trước khi hiện lời giải. Mình sẽ gửi ảnh cảnh 4.

Ở tập mới, trợ lý đề xuất nhóm các cảnh liền nhau thành từng phân đoạn theo hành động. Bạn có thể chọn cách duyệt khác. Tập cũ giữ lựa chọn đã chốt cho đến khi bạn yêu cầu đổi.

Duyệt hai tệp và cách chia đoạn. Quyền tạo hoặc tải ảnh, giới hạn chi phí và yêu cầu xem từng hình trước khi ghép được ghi riêng. Chỉ làm trong phạm vi bạn đã cho phép.

## 3. Review · Kiểm tra trước khi dựng

Đọc `review.md`. Báo cáo cho biết cảnh nào cần sửa, vì sao và cách sửa. Trợ lý kiểm tra cả các điểm nối, độ dài từng phần và tổng thời gian. Duyệt kế hoạch chưa phải là duyệt clip chuyển động.

| Kết quả | Làm tiếp |
|---|---|
| `pass` | Duyệt báo cáo để sang Cook. |
| `pass-with-notes` | Đọc lưu ý và xác nhận có chấp nhận hay muốn chỉnh. |
| `fail` | Sửa nội dung hoặc kế hoạch bị ảnh hưởng, duyệt lại rồi kiểm tra lần nữa. |

Nếu cần thêm dữ kiện, đưa ý mới vào nghiên cứu trước. Những cảnh và tư liệu đã duyệt vẫn có thể dùng lại nếu còn phù hợp.

## 4. Cook · Xem hình rồi xem phim

### Duyệt từng phân đoạn

1. Trợ lý chuẩn bị tư liệu trong phạm vi đã cho phép. Nếu bạn yêu cầu duyệt ảnh trước khi ghép, trợ lý trình cả hình mới và hình dùng lại rồi đợi bạn duyệt. Với cảnh nhiều lớp, xem thêm khung ghép ở khổ cần xuất trước khi làm chuyển động. Trong khung có nền, nhân vật, đạo cụ và chữ dự kiến. Trợ lý gửi ảnh cận các vùng dễ lỗi như điểm tiếp đất, mép phản chiếu, viền ảnh trong suốt và chữ bị che.
2. Xem **một clip chuyển động mỗi lần** ở tốc độ thật. Mặc định xem bản dọc trước nếu có, đồng thời kiểm tra bố cục bản ngang. Khi hai khổ có khác biệt về chuyển động, xem cả hai. Có thể giảm độ phân giải bản thử. Nếu có cảnh liền kề đã sẵn sàng, chừa thêm 0,5–1 giây để nghe và nhìn điểm nối. Nếu chưa có phần sau, kiểm tra lại mối nối khi xem phần kế tiếp.
3. Chọn duyệt, chỉnh hoặc tạm dừng. Nếu sửa bố cục, mép ghép hoặc chữ, xem khung trước và sau cùng góc để duyệt vùng sửa trước khi xuất lại clip. Nếu sửa chuyển động hoặc nhịp, xem clip thử 2–4 giây ở tốc độ thật có đoạn dẫn vào và ra nếu có. Trợ lý lưu riêng lần duyệt vùng sửa và lần duyệt clip đầy đủ vào [sổ duyệt của tập](../.claude/skills/video-cook/templates/segments.md). Chỉ dựng đoạn tiếp khi phiên bản hiện tại được duyệt. Nếu thay thời lượng, tính lại các mốc sau đó.
4. Khi đã duyệt đủ các đoạn, xem bản ghép thử ở các khổ đã chọn. Với các điểm cắt mới hoặc thay đổi, trợ lý ghi mốc và hành động, lời đọc hoặc tiếng làm mốc. Xem khoảng một giây mỗi phía ở tốc độ thật, gồm điểm vào, điểm ra và các điểm cắt bên trong đoạn chèn bị ảnh hưởng. Nếu thấy giật, soi từng khung và so với bản trước khi có. Kiểm tra cả hướng nhìn, âm lượng và phụ đề. Phần giây thêm để xem điểm nối chỉ xuất hiện một lần trong bản ghép. Duyệt bản ghép và bảng khung hình trước khi render bản cuối từ nguồn gốc.
5. Xem `output/final-9x16.mp4` và `output/final-16x9.mp4` theo khổ đã chọn. Khi bạn nói “Duyệt bản cuối và xuất”, trợ lý chép bản đã duyệt sang `07_Exports/`. Bạn quyết định thời điểm đăng.

> Duyệt phần 01 bản 2. Sang phần 02, giữ tiếng nước qua điểm cắt.

> Chỉnh phần 02 để nhân vật nhìn về phía chiếc lá trước khi bước tới. Cho mình xem lại phần này.

[Xem tiến độ và tiếp tục tập](project-state.md) · [Tra lệnh để tiếp tục một tập](skills.md) · [Khi có lỗi](troubleshooting.md)
