[Trang chủ](../README.md) / [Cài đặt](installation.md)

# Chọn giọng đọc

Có ba nguồn giọng. Chọn một giọng cho mỗi tập, ghi trong bảng phân cảnh ở `voice:` và tốc độ ở `voice_rate:`.

| | Edge TTS | VieNeu-TTS | Linh của macOS |
|---|---|---|---|
| Ghi trong bảng phân cảnh | `vi-VN-HoaiMyNeural`, `vi-VN-NamMinhNeural` | `vieneu:Mai Anh`, `vieneu-nano:Trúc Ly` | `Linh` |
| Chạy ở đâu | Dịch vụ của Microsoft, cần mạng, lời đọc được gửi ra ngoài | Ngay trên máy, không cần mạng sau khi cài | Ngay trên máy Mac |
| Số giọng tiếng Việt | 2 | 25 bản Turbo, 11 bản Nano | 1 |
| Cần cài | `edge-tts`, vài MB | 0,5–1,2 GB | Không |
| Dùng với cách C | Có | Có | Không, vì thiếu mốc từng từ |
| Video kiếm tiền | Chưa thấy Microsoft cho phép hay cấm bằng văn bản | Tác giả cho phép, giấy phép Apache 2.0 | **Không.** Apple chỉ cho dùng cá nhân, phi thương mại |

Điều khoản có thể thay đổi. Đọc lại trang của nhà cung cấp trước khi đăng video kiếm tiền.

## Giọng đề xuất

**Quốc Tuấn** của VieNeu-TTS, giọng nam miền Bắc, đọc nhanh hơn 10%. Khi tập chưa chọn giọng mà máy đã cài, trợ lý đề xuất giọng này. Bạn vẫn là người chọn. Ghi trong bảng phân cảnh:

```yaml
voice: vieneu:Quốc Tuấn
voice_rate: +10%
```

`./setup.sh` hỏi có tải giọng không, kèm dung lượng và nguồn. Từ chối thì mọi thứ khác vẫn chạy, dùng giọng Edge.

## Cài VieNeu-TTS

Nhắn trợ lý:

> Cài giọng VieNeu-TTS bản Turbo cho bộ công cụ này. Cho tôi biết dung lượng và nguồn trước khi tải.

Hoặc tự chạy. Lệnh đầu chỉ liệt kê thứ sẽ tải, lệnh sau mới tải.

```bash
python3 scripts/vieneu_voice.py setup --model turbo
```

```bash
python3 scripts/vieneu_voice.py setup --model turbo --yes
```

| Bản | Tải về | Hợp với |
|---|---|---|
| `turbo` | khoảng 550 MB | Âm thanh 48 kHz, nhiều giọng nhất |
| `nano` | khoảng 280 MB | Máy yếu, âm thanh 24 kHz, đọc nhanh hơn |
| `both` | khoảng 830 MB | Muốn nghe so sánh |

Lần đầu cộng thêm khoảng 100 MB cho Python 3.12 riêng và thư viện. Tất cả nằm trong `.local/vieneu`, không đụng tới Python của máy, không lên Git và không vào bản cộng đồng. Muốn gỡ, xoá thư mục đó.

Trên Windows dùng `py -3` thay cho `python3`. Phần này mới chạy thật trên macOS chip Apple.

## Nghe thử rồi chọn

```bash
python3 scripts/vieneu_voice.py voices
```

```bash
python3 scripts/vieneu_voice.py sample "Câu bạn muốn nghe thử." --voices "Quốc Tuấn,Mai Anh,Trúc Ly" --rate +10% --out giong-thu
```

Ưng giọng nào thì nhắn “Tập này dùng giọng Trúc Ly của VieNeu” hoặc sửa trong bảng phân cảnh:

```yaml
voice: vieneu:Trúc Ly
voice_rate: +0%
```

Muốn dùng cho cả kênh, đổi `voice` trong [hồ sơ kênh](profile.md).

## Điều cần biết

- **Nhanh chậm.** Giọng VieNeu vốn đọc nhanh hơn Edge. Chỉnh bằng `voice_rate`, ví dụ `+10%` hoặc `-10%`. Chỉ phần lời trong câu nhanh hay chậm đi, khoảng nghỉ ở dấu chấm, dấu phẩy, dấu hỏi giữ nguyên độ dài. Bản đọc đã chọn cũng giữ nguyên, máy không đọc lại, nên đổi tốc độ rồi quay về `+0%` vẫn ra đúng bản cũ. Đổi giọng thì thời lượng phim đổi theo, xem lại mốc giây trong bảng phân cảnh.
- **Mỗi lần đọc hơi khác nhau.** Bản Turbo đọc lại cùng một câu sẽ không giống hệt. Cảnh đã đọc xong được giữ nguyên, chỉ cảnh đổi lời mới đọc lại.
- **Mốc từng từ là suy ra từ âm thanh**, vì VieNeu không xuất mốc. So với mốc thật của Edge trên 188 từ, một nửa số từ lệch dưới 0,02 giây, 95% lệch dưới 0,2 giây. Tiếng nói không khớp lời đọc thì hệ thống đọc lại tối đa 4 lần rồi dừng và báo.
- **Tên riêng và số.** Viết số thành chữ. Nghe lại tên nước ngoài trước khi dựng hình.
- **Không nhân bản giọng người khác** khi chưa được họ đồng ý. Bộ công cụ chỉ dùng các giọng có sẵn mà tác giả cho biết đã được chủ giọng cho phép.

Nguồn: [mã nguồn VieNeu-TTS](https://github.com/pnnbao97/VieNeu-TTS), [bản Turbo](https://huggingface.co/pnnbao-ump/VieNeu-TTS-v3-Turbo), [bản Nano](https://huggingface.co/pnnbao-ump/VieNeu-TTS-v3-Nano), xem ngày 22/12/2026. Bản v4 của họ chỉ dùng qua dịch vụ trực tuyến, bộ công cụ không hỗ trợ.
