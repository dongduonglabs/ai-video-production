# AI Video Production

Làm video tiếng Việt từ một ý tưởng với **Codex hoặc Claude Code**. Bạn chọn cách kể và duyệt từng bước. Trợ lý nghiên cứu, viết kịch bản, lên từng cảnh rồi dựng video có giọng đọc, phụ đề và ảnh bìa. Có thể xuất cả bản dọc 9:16 và bản ngang 16:9.

## Lần đầu sử dụng

1. [Clone repo phát hành bằng Git](docs/sharing.md).
2. **Mở thư mục chứa README.md** trong tab **Code** của Claude Desktop hoặc trong Codex. Trên Windows 11, mở phiên trên máy của bạn (**Local**) để chạy trực tiếp, không cần Ubuntu hay WSL. Xem [hướng dẫn Windows 11](docs/installation.md#windows-11) hoặc [macOS](docs/installation.md#macos).
3. **Gõ một lệnh trong ô chat** theo ứng dụng bạn đang dùng.

| Claude Code | Codex |
|---|---|
| `/setup` | `$setup` |

Trợ lý sẽ chuẩn bị thư mục, kiểm tra máy và hỏi trước khi cài phần mềm. Bạn chưa cần tạo `.env`, nhập khoá API hay tự chạy lệnh Bash. Khi thấy danh sách mẫu, hãy chọn một mẫu hoặc gửi ý tưởng để được gợi ý. Có thể xem mẫu và viết kịch bản trước khi cài công cụ dựng.

Xem [phần cần làm lại khi sửa video](docs/production-reuse.md) bằng `$video-reuse hoi-an plan`.

[Tìm và quản lý tài nguyên dùng chung](docs/assets.md) bằng `$video-assets`.

[Chọn giọng đọc](docs/voices.md), nghe thử Edge TTS hoặc cài thêm giọng VieNeu-TTS chạy ngay trên máy.

[Kiểm tra chất lượng và xem hai khổ cạnh nhau](docs/quality-check.md) bằng `$video-qa hoi-an`.

[Lưu, so sánh và quay lại phiên bản cũ](docs/versions.md) bằng `$video-version hoi-an`.

Dùng `$video-workflow` để [chọn quy trình và cách duyệt](docs/workflow-customization.md) cho kênh hoặc một tập.

Gõ `$video-status` để xem tiến độ hoặc `$video-resume hoi-an` để tiếp tục một tập. [Xem hướng dẫn bàn giao giữa các phiên](docs/project-state.md).

Muốn lưu cấu hình cho từng kênh? Dùng `$profile` trong Codex hoặc `/profile` trong Claude Code. [Xem hướng dẫn hồ sơ cá nhân](docs/profile.md).

**Chưa thấy lệnh?** Mở lại đúng thư mục rồi gửi câu này trong chat.

> Hãy đọc .claude/skills/setup/SKILL.md và thực hiện các bước chuẩn bị máy. Hỏi mình trước khi cài phần mềm.

Muốn thử từ đầu đến cuối? Làm theo [bài thực hành video dọc 20 giây](docs/first-run.md). Bài thử giọng đọc và render trong Claude Desktop trên Windows cần được xác nhận trên máy người dùng.

## Những lần làm video tiếp theo

1. Gõ `$video-brainstorm` trong **Codex** hoặc `/video-brainstorm` trong **Claude Code** để xem các mẫu.
2. Gửi ý tưởng và chọn mẫu theo tên hoặc số. Nếu chưa biết chọn gì, hãy nhờ trợ lý đề xuất.

> Mình muốn làm video 60 giây cho trẻ em về câu hỏi “Nước mưa từ đâu đến?”. Mình chưa có ảnh. Hãy đề xuất mẫu và giải thích vì sao.

Bạn đã biết mẫu cần dùng? Thêm mã mẫu và ý tưởng ngay sau lệnh, ví dụ `$video-brainstorm explainer Nước mưa từ đâu đến?`.

## Thư viện mẫu

Chọn tên mẫu để xem cách làm và câu lệnh mẫu. Các hình dưới đây minh hoạ bố cục.

| Xem trước | Chọn theo câu chuyện muốn kể |
|---|---|
| <img src="docs/previews/data.jpg" width="216" alt="Biểu đồ so sánh lượng lời đọc"> | **[Data · So sánh số liệu](docs/templates/data.md)** · `data`<br>So sánh chi phí, thứ hạng hoặc xu hướng bằng biểu đồ có nguồn. |
| <img src="docs/previews/documentary.jpg" width="216" alt="Thuyền giữa những dãy núi ở Tràng An"> | **[Documentary · Phim tài liệu](docs/templates/documentary.md)** · `documentary`<br>Kể chuyện lịch sử hoặc thiên nhiên qua cảnh quay, tư liệu và lời thuyết minh. |
| <img src="docs/previews/explainer.jpg" width="216" alt="Sơ đồ ba bước hình thành mưa"> | **[Explainer · Giải thích](docs/templates/explainer.md)** · `explainer`<br>Trả lời một câu hỏi bằng sơ đồ, ví dụ và từng bước ngắn. |
| <img src="docs/previews/toy-3d.jpg" width="216" alt="Tàu hàng 3D nổi trên nước cắt lớp"> | **[3D khối đồ chơi](docs/templates/toy-3d.md)** · `3d`<br>Dựng một mô hình 3D rồi cắt lớp, thử hỏng và xoay quanh để trả lời “vì sao nó đứng được, nổi được”. |
| <img src="docs/previews/place.jpg" width="216" alt="Bản đồ Việt Nam có đường bay từ Hà Nội"> | **[Địa danh](docs/templates/place.md)** · `place`<br>Giới thiệu một nơi ở Việt Nam. Bản đồ chỉ đường đến, rồi vài lý do nên ghé kèm mẹo đi lại. |
| <img src="docs/previews/story.jpg" width="216" alt="Chó và mèo đi tìm quả bóng"> | **[Story · Kể chuyện](docs/templates/story.md)** · `story`<br>Theo chân nhân vật vượt qua thử thách trong truyện ngắn hoặc hoạt hình. |

## Có sẵn gì, cần chuẩn bị gì?

| Có sẵn trong bộ công cụ | Bạn chuẩn bị nếu cần |
|---|---|
| Bản đồ Việt Nam có Hoàng Sa, Trường Sa và Biển Đông | Ảnh và cảnh quay thật, [nhân vật riêng](docs/characters.md) |
| Font Montserrat, 3 bảng màu | Tên kênh, logo, ảnh bìa mẫu, đoạn kết |
| Hướng dẫn chọn [giọng đọc](docs/voices.md) và [nhạc](docs/music.md) | Tệp nhạc, hoặc thêm nhạc khi đăng |

Thiếu gì trợ lý sẽ hỏi, không tự tải hay tự tạo.

## Từ ý tưởng đến video

Trợ lý dừng để bạn duyệt ở từng chặng. Xem trước [khi nào trợ lý sẽ hỏi](docs/workflow.md#khi-nào-trợ-lý-sẽ-hỏi-bạn).

| Bước | Bạn duyệt gì? |
|---|---|
| **1. Brainstorm** | Chọn thông tin muốn giữ, sau đó chọn cách kể, hình ảnh và âm thanh. |
| **2. Plan** | Đọc lời dẫn, xem mô tả từng cảnh, cách chia phân đoạn và danh sách tư liệu. |
| **3. Review** | Xem kết quả kiểm tra nội dung, bố cục và quyền sử dụng tư liệu. |
| **4. Cook** | [Duyệt từng phân đoạn có chuyển động](docs/workflow.md#duyệt-từng-phân-đoạn), xem bản ghép thử và bảng khung hình trước khi dựng bản cuối. |

Xem bản dựng trong `06_Projects/<tên-tập>/output/`. Bản đã duyệt được chép sang `07_Exports/`. Hãy [sao lưu tập và tư liệu](docs/installation.md) riêng khi chuyển máy.

**Làm video** · [Tập đầu tiên](docs/user-guide.md) · [Các bước duyệt](docs/workflow.md) · [Tra lệnh](docs/skills.md) · [Chọn nhạc](docs/music.md) · [Tạo nhân vật](docs/characters.md) · [Xử lý sự cố](docs/troubleshooting.md)

**Quản lý project** · [Cài đặt và cập nhật bằng Git](docs/sharing.md) · [Thêm mẫu mới](docs/adding-templates.md) · [Nguồn tư liệu và giấy phép Montserrat](08_Licenses/CREDITS.md) · [Giấy phép HyperFrames](08_Licenses/hyperframes-LICENSE-Apache-2.0.txt)

## Giấy phép

Mã nguồn và tài liệu dùng [giấy phép MIT](LICENSE). Bạn được dùng, sửa và chia sẻ, kể cả cho việc thương mại, miễn là giữ lại dòng bản quyền. Ảnh, font, âm thanh và HyperFrames có điều khoản riêng, xem [sổ nguồn](08_Licenses/CREDITS.md).
