# Kiểm tra chất lượng và xem trước

Đo tệp hình, tiếng, phụ đề và bố cục, rồi mở một trang xem hai khổ cạnh nhau. Khi mới cập nhật, chạy lại bước chuẩn bị theo [hướng dẫn cài đặt](installation.md).

| Mục đích | Codex | Claude Code |
|---|---|---|
| Kiểm tra bản hiện có | `$video-qa hoi-an` | `/video-qa hoi-an` |
| Kiểm tra một phân đoạn | `$video-qa hoi-an phân đoạn 02` | `/video-qa hoi-an phân đoạn 02` |
| Mở trang xem trước | `$video-qa xem trước hoi-an` | `/video-qa xem trước hoi-an` |
| Đặt cạnh bản cũ | `$video-qa so sánh hoi-an với v3` | `/video-qa so sánh hoi-an với v3` |

Hoặc chạy trực tiếp. Trên Windows thay `python3` bằng `py -3`.

```bash
python3 scripts/video_qa.py check hoi-an
```

```bash
python3 scripts/video_preview.py hoi-an --compare v3
```

## Đọc kết quả

| Kết quả | Ý nghĩa |
|---|---|
| Fail | Sai chuẩn hoặc hỏng. Dừng bàn giao để sửa hoặc để bạn quyết định |
| Warning | Đáng xem lại. Có thể đúng ý đồ |
| Chưa kiểm tra | Thiếu dữ liệu hoặc kết quả đã cũ. Không tính là đạt |
| Pass | Các mục đo được đều đạt và không còn mục nào chưa kiểm tra |

Tệp đã giải mã sạch một lần thì lần sau không giải mã lại, nên lượt kiểm tra sau nhanh hơn. Mỗi lỗi có vị trí, ảnh hưởng, cách xử lý và một mã. Báo cáo gắn với nội dung tệp, tệp đổi thì báo cáo ghi là đã cũ.

## Máy đo được gì

| Nhóm | Fail | Warning |
|---|---|---|
| Kỹ thuật | Thiếu luồng, lỗi giải mã, sai kích thước, 30 khung/giây, H.264, yuv420p, AAC 48 kHz, sai cỡ ảnh bìa | Bitrate lạ, lệch storyboard trên 1 giây, dài quá 180 giây, chưa có ảnh bìa |
| Âm thanh | Không có tiếng, vỡ tiếng, lời lệch từ 0,5 giây hoặc khác hẳn tệp giọng | Lệch −14 LUFS trên 1 LU, đỉnh trên −1 dBTP, im lặng từ 2,5 giây, lời lệch từ 0,15 giây, nhạc sát lời, nhạc ngắn hơn video, hai cảnh chênh trên 6 LU |
| Phụ đề | Mốc chồng, ngược hoặc quá cuối video, thiếu hay khác lời, lỗi mã chữ, font bị thay, chữ chạm mép | Trên 42 ký tự, trên 2 dòng, hiện quá nhanh, nghi thiếu dấu, ra ngoài vùng phụ đề |
| Bố cục | Lỗi từ `layout_qa.py` | Cảnh báo từ `layout_qa.py` |
| Liên tục | Thiếu tài nguyên, bản dựng dùng ảnh cũ | Khung đen, đứng hình từ 3 giây, màu đổi gắt ở điểm nối, đầu vào đã đổi, phân đoạn chưa duyệt, thiếu nguồn |

Cảnh có [câu phụ đề riêng](production-reuse.md#chỉ-đổi-chữ-phụ-đề) được so với câu đó, không so với lời đọc. Báo lời khác tệp giọng ở cảnh có tiếng động mạnh thường do tiếng động chồng lên lời, hãy nghe lại cảnh đó.

Lời đọc được so với tệp giọng và mốc từ. Công cụ không nghe hiểu nội dung nên không biết phát âm sai. Bố cục chỉ đo được ở cách C, thêm `--layout` để chạy. Cách A xem bằng contact sheet.

## Phần cần bạn xem và nghe

Luôn nằm trong mục riêng, kèm mốc thời gian:

- Phát âm, cảm xúc và nhịp nghỉ của giọng
- Nhân vật giống ảnh chuẩn, không biến dạng
- Chuyển động và điểm nối ở tốc độ thật
- Chữ ngắt đúng nghĩa, kịp đọc
- Nhạc hợp cảm xúc, chỗ lặp êm
- Ảnh bìa đọc được ở cỡ nhỏ

Sau khi bạn báo đã xem, `seen hoi-an` ghi lại. Lần sau danh sách chỉ còn cảnh có đầu vào thay đổi và các điểm nối liền kề. Vẫn nên xem trọn video một lần trước khi xuất.

## Giữ lại một lỗi có chủ ý

```bash
python3 scripts/video_qa.py accept hoi-an MÃ-LỖI --reason "Màn đen có chủ ý"
```

Lỗi vẫn hiện trong báo cáo kèm lý do. Khi tệp liên quan đổi, lựa chọn này hết hiệu lực. Chấp nhận lỗi không phải là duyệt video.

## Trang xem trước

Mở `06_Projects/hoi-an/tmp/qa/preview.html` bằng trình duyệt. Trang chạy ngay trên máy, không cần mạng.

- Hai khổ phát cùng lúc, một khổ có tiếng. Chọn khổ muốn nghe ở ô **Tiếng**.
- Bấm vào cảnh, phân đoạn hoặc lỗi để tới đúng chỗ. **Lặp cảnh** phát lại cảnh hiện tại.
- Phím cách để phát hoặc dừng, mũi tên để lùi và tới 1 giây.
- **Vùng an toàn** tô vàng vùng phụ đề, tô đỏ vùng giao diện ứng dụng che ở khổ dọc.
- Ô chọn video có từng clip và phiên bản cũ đặt cạnh bản hiện tại.

Trang chỉ để xem, việc duyệt vẫn trả lời trong chat. Tạo lại trang sau mỗi lần dựng. Không gửi riêng tệp HTML vì video nằm ở thư mục khác.

So sánh cần [phiên bản đầy đủ](versions.md). Phiên bản nhẹ chỉ có video khi tệp đó vẫn còn trên máy. Bản sao để so sánh nằm trong `tmp/qa/preview/` và được thay ở lần so sánh sau.

## Cập nhật từ bản trước

Nhạc ngắn hơn video ở cách C trước đây dừng giữa chừng, nay được lặp lại như cách A. Tập đang làm có nhạc ngắn cần chạy lại `hf_post.py --force`, không phải render lại hình. Tập đã xuất giữ nguyên.

## Giới hạn

- Các ngưỡng mới thử trên mẫu do FFmpeg tạo. Hãy báo lại nếu video thật bị cảnh báo nhầm.
- Nhạc trong phân đoạn đã trộn sẵn không tách ra để đo riêng.
- Màu và độ sáng chỉ so mức trung bình của cảnh. Lỗi nhỏ ở một vùng cần xem bằng mắt.
- Trình duyệt cần phát được H.264. Dùng Chrome, Edge hoặc Safari.
