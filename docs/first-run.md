[Trang chủ](../README.md) / [Cài đặt](installation.md)

# Bài thử 20 giây trên macOS hoặc Windows 11

Dùng **Explainer**, **HyperFrames** và **9:16** để thử hai phân đoạn, duyệt khung ghép và kiểm tra một điểm nối. Dựng bằng các lớp hình đơn giản có sẵn trong bố cục, không cần tài khoản tạo ảnh hoặc video. Bài thử này chưa được chạy đầu cuối trên máy Windows.

## 1. Mở phiên thử

Mở thư mục chứa README trong trợ lý và chạy setup theo [hướng dẫn cài đặt](installation.md). Trên Windows 11, mở phiên **Local** trong tab Code của Claude Desktop.

- **Claude Code** trên Mac hoặc Windows 11 dùng nguyên các lệnh bên dưới.
- **Codex** thay dấu `/` ở đầu bốn lệnh bằng `$`, ví dụ `$video-plan thu-bong-do`.

Gửi yêu cầu sau trong chat. Đợi trợ lý hỏi trước khi gửi lời đọc ra ngoài hoặc tải công cụ dựng.

```text
/video-brainstorm explainer Vì sao bóng của một chiếc hộp dài ra khi nguồn sáng hạ thấp? Làm bản thử 20 giây cho học sinh tiểu học, 2 phân đoạn, chỉ 9:16, dùng phương pháp C – HyperFrames. Dùng hình khối và mũi tên đơn giản để so hai góc chiếu, giữ hộp và sàn cùng bố cục. Không lấy ảnh hay video bên ngoài. Dùng giọng Việt đã duyệt, không nhạc. Trình khung đã ghép lớp trước khi làm chuyển động và dừng ở từng lần duyệt. Dùng slug thu-bong-do nếu tên này còn trống.
```

Dùng tên tập trợ lý báo trong các lệnh tiếp theo nếu khác `thu-bong-do`.

## 2. Duyệt lần lượt

| Bước | Lệnh hoặc việc cần làm | Kết quả cần thấy |
|---|---|---|
| **Brainstorm** | Đọc đề xuất nghiên cứu, chọn ý muốn giữ và duyệt brief ở hai lần dừng. | trợ lý nhận skill, tạo tập mới và ghi hai phần. Phần đầu đặt câu hỏi và cho thấy bóng ban đầu. Phần sau hạ góc chiếu, cho thấy bóng dài ra. |
| **Plan** | Sau khi duyệt brief, chạy `/video-plan thu-bong-do`. Xem và duyệt kịch bản cùng storyboard. | Có lời đọc ngắn, phụ đề, hai phân đoạn tổng khoảng 20 giây và một điểm nối có ghi mốc. |
| **Review** | Chạy `/video-review thu-bong-do`. Sửa các lỗi bắt buộc rồi duyệt Review. | Có `review.md` ghi khung trước và sau cần xem, chỗ chữ dễ che hình và cách kiểm tra điểm nối. |
| **Cook** | Chạy `/video-cook thu-bong-do`. Duyệt khung ghép, rồi xem từng đoạn ở tốc độ thật. | Hai phiên bản clip và các lần duyệt được ghi trong `segments.md`. Bản ghép chỉ có một lần chuyển giữa hai trạng thái, kèm lời đọc và phụ đề đã duyệt. Duyệt bản ghép trước lượt render cuối. |

Để thử quy trình chỉnh sửa, có thể yêu cầu dời một nhãn ở phân đoạn đầu. Xem hai khung cùng góc trước và sau, rồi duyệt lại clip của phân đoạn đó. Nếu thử chỉnh nhịp mũi tên, xem bản chuyển động 2–4 giây quanh vùng đổi trước khi xuất lại đoạn. Khi xem bản ghép, xem khoảng một giây mỗi bên điểm cắt ở tốc độ thật.

## 3. Xác nhận bài thử

Bài thử đạt khi trợ lý nhận bốn skill, clip phân đoạn phát được, bản ghép đi qua đúng một điểm nối và video cuối mở được với chữ tiếng Việt cùng giọng đã duyệt. Trong thư mục gốc, dùng `ffprobe` để đối chiếu thông số của bản dọc. Thay tên thư mục tập nếu cần.

```text
ffprobe -v error -select_streams v:0 -show_entries stream=width,height,r_frame_rate:format=duration -of default=noprint_wrappers=1 "06_Projects/thu-bong-do/output/final-9x16.mp4"
```

Kết quả dự kiến là 1080 × 1920, 30 fps và thời lượng khớp Plan đã duyệt. Mở thư mục đầu ra bằng Finder trên macOS hoặc File Explorer trên Windows. Tìm `06_Projects/thu-bong-do/output/final-9x16.mp4` rồi mở để xem hình, tiếng và phụ đề.

Nếu bị kẹt, ghi bước cuối đã qua, dòng lỗi đầu tiên và phiên bản hệ điều hành, Claude Code, Python, Node.js, FFmpeg. Tách rõ lỗi nhận skill, tạo giọng, khởi động trình duyệt nền, render hoặc mở file để người bảo trì tái hiện. Giữ khoá dịch vụ và thông tin tài khoản ngoài bản báo lỗi.
