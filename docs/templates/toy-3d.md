[Thư viện mẫu](../../README.md) / [Chọn mẫu](../user-guide.md)

# 3D khối đồ chơi · Giải thích bằng mô hình

![Tàu hàng 3D nổi trên nước cắt lớp, bốn mũi tên san hô đẩy từ dưới lên](../previews/toy-3d.jpg)

**Chọn mẫu này khi** câu hỏi cần nhìn thấy vật thể mới hiểu: vì sao cầu đứng vững, tàu sắt nổi được, đập chặn được nước. Cả phim dùng một mô hình 3D ghép từ các khối màu, máy quay vòng quanh, cắt lớp và thử cho nó hỏng rồi mới cho thấy cách đúng. Nếu chủ đề là ý tưởng trừu tượng hoặc cần cảnh thật, chọn [Explainer](explainer.md) hoặc [Documentary](documentary.md).

## Thử trong chat

```text
$video-brainstorm 3d Vì sao tàu sắt nặng nghìn tấn vẫn nổi? Làm video dọc 60 giây, mở bằng cảnh viên bi sắt chìm nghỉm cạnh con tàu.
```

Trong Claude Code, đổi `$video-brainstorm` thành `/video-brainstorm`.

## Cần cài gì?

Ngoài Node.js như các phim dựng bằng HyperFrames, mẫu này cần three.js, thư viện vẽ 3D miễn phí, giấy phép MIT, khoảng 0,7 MB. Bước cài đặt sẽ hỏi bạn. Lần đầu chọn mẫu mà máy chưa có, trợ lý cũng hỏi lại trước khi tải. Muốn tự làm:

```bash
python3 scripts/toy3d.py install --yes
```

Tệp tải về được đối chiếu mã kiểm tra rồi cất trong `.local/three`. Trên Windows dùng `py -3` thay cho `python3`.

## Bạn có thể chuẩn bị gì?

Chỉ cần câu hỏi. Có số đo, bản vẽ hoặc ảnh chụp thì gửi kèm để mô hình đúng tỉ lệ và đúng nét nhận ra. Không cần ảnh minh hoạ cho từng cảnh vì mọi hình đều dựng từ mô hình.

## Ví dụ cách kể

[Ví dụ hai cảnh](../../04_Templates/3D/vi-du/storyboard.md) có đủ bảng phân cảnh và mã dựng. Viên bi sắt rơi xuống và chìm, con tàu bên cạnh vẫn nổi. Máy quay vòng sang bên kia, bốn mũi tên mọc lên dưới đáy tàu đúng lúc lời đọc tới chữ “đẩy”.

## Nội dung cần xem ở từng bước

| Bước | Trợ lý trình để bạn xem |
|---|---|
| Brainstorm | Trình câu hỏi, mô hình duy nhất của phim, cách nghĩ sai sẽ được thử trước và cảnh mở đầu. |
| Plan | Trình lời đọc, chi tiết nào đổi ở mỗi cảnh, đường máy quay cho khổ ngang và khổ dọc, tiếng động và nguồn số liệu. |
| Review | Rà chiều mũi tên với lực thật, phần mô hình được giản lược và cảnh nào chưa có thay đổi nhìn thấy được. |
| Cook | Duyệt hình tĩnh hai khổ trước, rồi từng phân đoạn có chuyển động và tiếng. |

Màu san hô chỉ dành cho lực, hướng đi và phần đang được giải thích. Mỗi màn hình một tiêu đề ngắn và tối đa hai nhãn.

## Điều cần biết

- **Thời gian dựng.** Hình 3D nặng hơn hình phẳng. Trên Mac M1, ví dụ 9 giây mất khoảng một phút rưỡi cho cả hai khổ, nên phim 60 giây cần chừng 10 phút. Bản nháp để duyệt nhanh hơn nhiều vì dùng ít mẫu hơn.
- **Mô hình là bản giản lược.** Trợ lý ghi rõ phần nào đã đơn giản hoá trong bảng phân cảnh, không gắn chữ lên hình.
- **Tập đã làm không đổi theo bộ công cụ.** Mỗi tập giữ bản sao three.js và khung dựng riêng trong `assets/3d/`.

[Quy trình duyệt](../workflow.md) · [Quy tắc dựng](../../04_Templates/Formats/format-explainer.md#variant-3d-toy-blocks-template-toy-3d-short-code-3d)
