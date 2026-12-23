[Trang chủ](../README.md) / [Hướng dẫn người dùng](user-guide.md)

# Tra lệnh cho Codex và Claude Code

Nhập trong **chat** ở thư mục gốc của project. Chọn cột tương ứng với ứng dụng đang dùng. Thay `ninh-binh-01` bằng tên tập Brainstorm đã báo.

| Bạn muốn | Codex | Claude Code |
|---|---|---|
| Chuẩn bị máy lần đầu hoặc kiểm tra lại | `$setup` | `/setup` |
| [Thư viện tài nguyên](assets.md) | `$video-assets tìm bản đồ` | `/video-assets tìm bản đồ` |
| [Kiểm tra chất lượng và xem trước](quality-check.md) | `$video-qa hoi-an` | `/video-qa hoi-an` |
| [Phiên bản và khôi phục](versions.md) | `$video-version hoi-an` | `/video-version hoi-an` |
| [Phân tích thay đổi](production-reuse.md) | `$video-reuse hoi-an plan` | `/video-reuse hoi-an plan` |
| [Chọn quy trình](workflow-customization.md) | `$video-workflow` | `/video-workflow` |
| Xem [tiến độ](project-state.md) | `$video-status` | `/video-status` |
| Tiếp tục tập | `$video-resume ninh-binh-01` | `/video-resume ninh-binh-01` |
| Tạm dừng | `$video-resume ninh-binh-01 pause` | `/video-resume ninh-binh-01 pause` |
| Xem danh sách mẫu | `$video-brainstorm chọn template` | `/video-brainstorm chọn template` |
| Bắt đầu với [Địa danh](templates/place.md) | `$video-brainstorm place Tràng An, 60 giây` | `/video-brainstorm place Tràng An, 60 giây` |
| Bắt đầu với [3D khối đồ chơi](templates/toy-3d.md) | `$video-brainstorm 3d Vì sao tàu sắt nổi được?` | `/video-brainstorm 3d Vì sao tàu sắt nổi được?` |
| Viết kịch bản sau khi duyệt brief | `$video-plan ninh-binh-01` | `/video-plan ninh-binh-01` |
| Kiểm tra sau khi duyệt kịch bản và storyboard | `$video-review ninh-binh-01` | `/video-review ninh-binh-01` |
| Dựng sau khi duyệt review | `$video-cook ninh-binh-01` | `/video-cook ninh-binh-01` |

Mỗi tập có một thư mục riêng. Khi mở cuộc trò chuyện khác, có thể bắt đầu bằng “Đọc hồ sơ tập ninh-binh-01 và cho mình biết đang chờ duyệt gì”. Xem [thứ tự duyệt](workflow.md) để xác định bước tiếp theo.

**Đổi ứng dụng giữa chừng** được khi cả hai mở cùng thư mục đã lưu. Ví dụ sau khi duyệt brief trong Claude Code, mở project gốc trong Codex rồi gõ `$video-plan ninh-binh-01`. Nếu có quyết định chỉ nằm trong chat, yêu cầu lưu vào hồ sơ tập trước khi đổi. Muốn đổi mẫu sau khi duyệt, nói rõ tên tập và mẫu mới để trợ lý chỉ ra phần cần duyệt lại.

## Dùng chung skill giữa hai ứng dụng

Các thư mục trong `.agents/skills/` là liên kết tương đối tới bản gốc ở `.claude/skills/`. Chỉ sửa skill và mẫu tài liệu ở bản gốc. [AGENTS.md](../AGENTS.md) hướng dẫn Codex áp dụng [quy ước chung](../CLAUDE.md). Các skill sản xuất, tùy chỉnh quy trình và quản lý tiến độ dùng chung hồ sơ tập. Bốn skill hỗ trợ HyperFrames được dùng khi dựng bằng phương pháp C.

Nếu chưa thấy skill, kiểm tra đang mở **repo gốc** thay vì repo riêng `06_Projects/`, chạy `./setup.sh --check`, rồi mở lại Codex. Nếu kiểm tra báo thiếu liên kết, kiểm tra bản sao Git có giữ liên kết thư mục hay không. Trong lúc đó có thể nhắn “Đọc .claude/skills/video-brainstorm/SKILL.md và cho mình chọn template”. Xem [hướng dẫn skill của Codex](https://developers.openai.com/codex/skills/).

## Chọn model và tiết kiệm lượt xử lý

Project giữ model của phiên làm việc. Khi xem danh sách, sửa một câu hay kiểm tra tên file, chỉ đọc phần cần thiết. Dành mức suy luận cao hơn cho nguồn mâu thuẫn, thiết kế cảnh khó và lỗi dựng phức tạp. Dùng script để kiểm tra tuyến, bố cục và render. Tận dụng tư liệu đã duyệt và chỉ dựng lại phần bị ảnh hưởng khi có thể.

[Claude Code](https://code.claude.com/docs/en/skills) có thể chỉ định model cho lượt gọi trực tiếp bằng lệnh skill. Trong [Codex CLI](https://developers.openai.com/codex/cli/slash-commands/), dùng `/model` để chọn model và mức suy luận được hỗ trợ. Bộ skill dùng chung hiện không ép đổi model, gọi thêm dịch vụ hay chuyển nội dung giữa hai tài khoản.

## Các file hướng dẫn gốc

[Brainstorm](../.claude/skills/video-brainstorm/SKILL.md) · [Plan](../.claude/skills/video-plan/SKILL.md) · [Review](../.claude/skills/video-review/SKILL.md) · [Cook](../.claude/skills/video-cook/SKILL.md)
