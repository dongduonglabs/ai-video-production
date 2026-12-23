# Dựng trên Windows 11 bằng PowerShell

Luồng này dùng Claude Desktop **Code → Local** hoặc Codex với thư mục project trên Windows. [Chuẩn bị công cụ](installation.md#windows-11) trước Cook. Các ví dụ Bash trong skill mô tả trình tự và tham số. Dùng PowerShell cho các thao tác tương ứng bên dưới.

- **Python** · Từ thư mục gốc, ưu tiên `.venv\Scripts\python.exe` để dùng cùng môi trường với Edge TTS. Khi chưa có môi trường riêng, dùng `py -3 -X utf8` hoặc `python -X utf8`. Khi chuyển thư mục, giữ đường dẫn tuyệt đối tới Python.
- **File và thư mục** · Dùng `New-Item -ItemType Directory -Force`, `Copy-Item -LiteralPath` và `Push-Location -LiteralPath` / `Pop-Location`. Ghi Markdown, phụ đề, nhãn ảnh và danh sách concat bằng UTF-8. Windows PowerShell 5.1 tạo BOM khi dùng `Set-Content -Encoding UTF8`. Với danh sách concat của FFmpeg, dùng `[IO.File]::WriteAllLines($absolutePath, [string[]]$lines, [Text.UTF8Encoding]::new($false))`.
- **FFmpeg** · Dùng `ffmpeg.exe` và `ffprobe.exe`. Truyền mỗi đường dẫn file như một đối số. Khi tự dựng filter `drawtext` hoặc `ass`, chạy từ thư mục gốc và ưu tiên đường dẫn tương đối có dấu `/`. Truyền filter đã lắp ghép như một đối số riêng. Các script QA và hậu kỳ tự xử lý đường dẫn tuyệt đối. Dùng `Select-String` để tìm trong đầu ra.
- **Giọng đọc** · Chọn giọng đã duyệt phù hợp với Windows, ví dụ Edge TTS. Giữ yêu cầu xin phép trước khi gửi lời đọc ra ngoài. Nếu một bước FFmpeg cần WAV, chuyển file MP3 đã tạo sang WAV bằng FFmpeg.
- **HyperFrames** · Dùng trình khởi chạy đóng gói. Các script Python tự nạp ba biến từ `.claude/settings.json`. Khi gọi Node trực tiếp, đọc trường `env` của `.claude/settings.json` bằng `ConvertFrom-Json` rồi đặt riêng `HYPERFRAMES_STANDALONE_CLI_VERSION`, `HYPERFRAMES_NO_TELEMETRY`, `DO_NOT_TRACK` cho tiến trình. Giữ nguyên các lần duyệt và quyền tải của dự án.

Ví dụ cho phương pháp C. Thay `thu-bong-do` bằng tên tập và chỉ chạy khi tới đúng bước đã duyệt.

```powershell
$python = (Resolve-Path -LiteralPath '.venv/Scripts/python.exe').Path
$episode = '06_Projects/thu-bong-do'
& $python -X utf8 scripts/make_vo.py $episode
Push-Location -LiteralPath $episode
try {
    & $python -X utf8 hf/build_hf.py
} finally {
    Pop-Location
}
& $python -X utf8 scripts/layout_qa.py check "$episode/hf/9x16" --out "$episode/tmp/qa/layout-9x16.json"
& $python -X utf8 scripts/layout_qa.py sheet "$episode/hf/9x16" -o "$episode/tmp/qa/sheet-9x16.jpg"
# Sau khi đã duyệt phân đoạn và bản ghép.
& $python -X utf8 scripts/hf_post.py $episode --render --only 9x16
```
