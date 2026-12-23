[Trang chủ](../README.md) / [Xử lý sự cố](troubleshooting.md)

# Cài đặt và sao lưu

[macOS](#macos) · [Windows 11](#windows-11) · [Sao lưu và chuyển máy](#sao-lưu-và-chuyển-máy)

Nếu đã mở được thư mục dự án trong ứng dụng, dùng `/setup` trong Claude Code hoặc `$setup` trong Codex để được hướng dẫn. Các bước bên dưới dành cho việc chuẩn bị ứng dụng, cài thủ công hoặc xử lý lỗi.

## macOS

Mở Terminal để chạy các lệnh bên dưới. Cần có Git và một ứng dụng làm việc với project, [Codex](https://developers.openai.com/codex/) hoặc [Claude Code](https://code.claude.com/docs/en/setup). Nếu thiếu Git, chạy `xcode-select --install` trước khi clone. Nếu đã có bản sao project, mở Terminal tại thư mục chứa `setup.sh` rồi chuyển thẳng đến bước 2.

### 1. Tải bộ công cụ bằng Git

```bash
git clone https://github.com/dongduonglabs/ai-video-production.git "Video by AI"
cd "Video by AI"
```

Nếu đã đứng trong một thư mục trống, có thể dùng `git clone https://github.com/dongduonglabs/ai-video-production.git .` rồi bỏ qua lệnh `cd`.

### 2. Kiểm tra và cài phần còn thiếu

```bash
bash setup.sh --prepare
bash setup.sh --check
```

Lệnh đầu tạo thư mục, liên kết và khôi phục quyền chạy. Lệnh thứ hai chỉ kiểm tra, có thể báo thiếu công cụ trên máy mới. Nếu muốn cài có hướng dẫn, chạy `./setup.sh` để tạo thư mục làm việc, tạo `.env` nếu thiếu và xem đề nghị cài công cụ. Các lệnh `brew` cần [Homebrew](https://brew.sh/). Đọc từng đề nghị trước khi đồng ý.

| Công cụ | Dùng cho | Nếu máy thiếu |
|---|---|---|
| Git và Python 3.9 trở lên | Quản lý phiên bản, đọc kịch bản, phụ đề, kiểm tra hình | `xcode-select --install` |
| FFmpeg ≥ 6 và ffprobe, có libass | Dựng hình, phụ đề và âm thanh | `brew install ffmpeg-full`, rồi thêm đường dẫn mà setup báo. Gói `ffmpeg` thường không còn phần gắn phụ đề |
| Node.js 22.19 trở lên | Dựng bằng HyperFrames | `brew install node@22` hoặc làm theo hướng dẫn đường dẫn của setup |
| Edge TTS | Giọng đọc tiếng Việt theo từ | Làm theo khối lệnh bên dưới |
| VieNeu-TTS (tuỳ chọn) | Giọng Quốc Tuấn và 24 giọng khác, chạy ngay trên máy, khoảng 650 MB | `./setup.sh` hỏi trước khi tải, hoặc xem [chọn giọng đọc](voices.md) |
| three.js (tuỳ chọn) | Phim [3D khối đồ chơi](templates/toy-3d.md), khoảng 0,7 MB | `./setup.sh` hỏi trước khi tải, hoặc `python3 scripts/toy3d.py install --yes` |

Nếu thiếu Edge TTS, tạo môi trường riêng ở thư mục gốc và kiểm tra lại. Chỉ gửi lời đọc tới dịch vụ khi bạn đồng ý.

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install edge-tts
bash setup.sh --check
```

Ở phiên mới, kích hoạt lại bằng `source .venv/bin/activate`. Nếu mở ứng dụng từ Dock, nhắn “Dùng .venv/bin/python cho các script của tập này”. Nếu còn thiếu filter FFmpeg, xem [xử lý sự cố](troubleshooting.md).

Các skill HyperFrames được đóng gói cùng project. Lần dựng đầu có thể tải thêm Chrome chạy nền. Nếu dùng nhạc có sẵn, chép file vào `03_Audio/BackgroundMusic/`. Xem [cách dùng nhạc](music.md).

### 3. Mở project

Mở thư mục chứa `README.md`, `AGENTS.md` và `CLAUDE.md`. Kiểm tra [bốn lệnh sản xuất](skills.md) rồi [tạo tập đầu tiên](user-guide.md). Khi cập nhật bộ công cụ, kiểm tra và lưu các thay đổi của bạn trước khi chạy `git pull --ff-only` ở thư mục gốc.

## Windows 11

1. Cài Git for Windows nếu máy chưa có Git. Mở PowerShell, chạy `git clone https://github.com/dongduonglabs/ai-video-production.git` rồi mở thư mục vừa clone có `README.md` và `setup.ps1`.
2. Trong **Claude Desktop → Code**, tạo phiên **Local** và chọn thư mục đó. Gõ `/setup` trong chat. Với Codex, mở cùng thư mục và gõ `$setup`. Cả hai dùng môi trường Windows, không cần tạo tài khoản Ubuntu.
3. Trợ lý sẽ báo các công cụ còn thiếu. Sau khi đồng ý cài, đóng hẳn và mở lại ứng dụng để nhận PATH mới nếu cần. Sau đó chạy lại setup.

### Cài thủ công khi cần

Mở **Windows PowerShell** tại thư mục project bằng cách gõ `powershell` vào thanh địa chỉ của File Explorer rồi nhấn Enter. Chạy lệnh theo thứ tự.

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\setup.ps1 -Prepare
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\setup.ps1 -Check
```

Tuỳ chọn `-ExecutionPolicy Bypass` chỉ áp dụng cho tiến trình chạy script này. Nếu máy do công ty quản lý và chặn script, làm theo hướng dẫn của quản trị viên.

Nếu thiếu công cụ, cài riêng những mục cần dùng bằng [WinGet](https://learn.microsoft.com/en-us/windows/package-manager/winget/). Node.js và npm/npx dùng cho HyperFrames (phương pháp C). Git chỉ cần khi dùng kho Git.

```powershell
winget install --id Python.Python.3.12 --exact
winget install --id Gyan.FFmpeg --exact
winget install --id OpenJS.NodeJS.LTS --exact
```

Mở PowerShell mới ở thư mục gốc. Cài Edge TTS vào môi trường của project để hỗ trợ mốc từ cho phụ đề. Nếu máy đã có `python.exe` nhưng thiếu lệnh `py`, dùng `python -m venv .venv` ở dòng đầu.

```powershell
py -3 -m venv .venv
& .\.venv\Scripts\python.exe -m pip install edge-tts
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\setup.ps1 -Check
```

Edge TTS cần mạng khi tạo giọng. HyperFrames có thể tải CLI và Chromium khi chạy lần đầu. Hãy [thử xuất clip 20 giây](first-run.md) sau khi các công cụ đã qua kiểm tra. Nếu máy đã có WSL từ bản trước, luồng Bash vẫn dùng được trong Ubuntu.

## Sao lưu và chuyển máy

Git của bộ công cụ không theo dõi `06_Projects/` và các video đã xuất. Dùng Time Machine, ổ ngoài hoặc dịch vụ lưu trữ bạn chọn. Nếu dùng kho Git riêng cho tập, xem lại những file kho đó thực sự theo dõi.

| Cần giữ riêng | Nội dung |
|---|---|
| `06_Projects/` | Kịch bản, quyết định đã duyệt, ảnh, âm thanh, cảnh quay, mã dựng và bản dựng. |
| `07_Exports/` | Thành phẩm đã duyệt. |
| `03_Audio/` | Nhạc và hiệu ứng tự thêm. |
| `.env` | Giữ bí mật thông tin đăng nhập. Có thể tạo lại từ `.env.example` và nhập khoá trên máy mới. |

Trên macOS, nếu đã có một kho riêng tư cho các tập và `06_Projects/` còn trống, thay tên tài khoản trong lệnh sau để kết nối khi cài đặt.

```bash
./setup.sh --projects https://github.com/ten-tai-khoan/ai-video-projects.git
```

Nếu `06_Projects/` đã có tập, hãy sao lưu trước và giữ nguyên dữ liệu. Lệnh cài đặt không ghi đè thư mục có nội dung.
