# Sổ duyệt phân đoạn

[Storyboard](storyboard.md) · [Review](review.md)

Mỗi phiên bản có một dòng. Giữ các dòng cũ khi thay bản. Ghi quyết định, ngày và khổ đã xem khi người làm video phản hồi. Trạng thái có thể là chờ hình, chưa dựng, chờ duyệt, cần sửa, đã duyệt hoặc cần duyệt lại.

Ghi đúng mã phần từ storyboard, theo thứ tự phiên bản tăng dần. Cột clip dùng dạng `v2 tmp/segments/04-v2.mp4` (không thêm dấu nháy). Khi chưa có clip ghi `v2`. Ghi khổ đã xem như 9:16. Cột cuối bắt đầu bằng trạng thái, sau đó dùng dấu chấm phẩy để tách ngày và phản hồi, ví dụ `Chờ duyệt; 2026-12-22; đã sửa tốc độ`. Chỉ ghi “Đã duyệt” cho toàn bộ clip. Giữ sáu cột, không dùng dấu gạch đứng trong ô.

| Phần | Cảnh và mốc chính | Phiên bản, đường dẫn clip | Khổ đã xem | Khung ghép lớp, clip thử vùng sửa và kết quả duyệt | Trạng thái, ngày và phản hồi |
|---|---|---|---|---|---|
| 01 | … | v1 | … | … | Chưa dựng |

Với cảnh nhiều lớp, lưu khung đã ghép ở khổ cần xuất và ảnh cận vùng dễ lỗi. Khi sửa bố cục, ghi hai khung trước và sau cùng góc. Khi sửa chuyển động hoặc nhịp, ghi clip thử 2–4 giây có đoạn dẫn vào và ra nếu có. Ghi riêng lần duyệt vùng sửa và lần duyệt clip đầy đủ của phiên bản mới.

## Điểm cắt cần rà trong bản ghép

Ghi mỗi điểm cắt mới hoặc thay đổi, gồm điểm vào, điểm ra và điểm cắt bên trong đoạn chèn bị ảnh hưởng. Xem khoảng một giây mỗi phía ở tốc độ thật. Nếu thấy giật, so từng khung sát điểm cắt và đối chiếu bản trước nếu có.

| Bản ghép và khổ | Mốc cắt | Hành động, lời đọc hoặc tiếng làm mốc | Đoạn đối chiếu và kết quả |
|---|---|---|---|
| … | … | … | … |

## Trước khi dựng bản cuối

- [ ] Đã duyệt các khung ghép lớp cần xem và đúng phiên bản của mọi phân đoạn.
- [ ] Đã rà các điểm cắt mới hoặc thay đổi, gồm các điểm cắt bên trong đoạn chèn.
- [ ] Đã duyệt bản ghép thử ở các khổ đã chọn.
- [ ] Đã duyệt bảng khung hình trước khi render cuối.
- [ ] Đã duyệt bản cuối trước khi xuất.
