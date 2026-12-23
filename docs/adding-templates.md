[Trang chủ](../README.md) / [Hướng dẫn skill](skills.md)

# Bổ sung một mẫu video

Dành cho người bảo trì bộ công cụ. Một mẫu hoàn chỉnh cần có quy tắc dựng, hướng dẫn dễ hiểu, hình xem trước và mục tương ứng trong danh sách cho người dùng.

## Danh sách kiểm tra

1. Chọn một mã ngắn, ổn định. Với định dạng mới, tạo `04_Templates/Formats/format-<mã>.md` theo [mẫu giải thích](../04_Templates/Formats/format-explainer.md). Ghi đối tượng, cấu trúc, hình ảnh, cách dựng, tài nguyên và tiêu chí cho Plan, Review, Cook. Nếu chỉ thêm biến thể cho định dạng hiện có, ghi rõ tên và mã chọn trong quy tắc của định dạng đó.
2. Viết `docs/templates/<tên-mẫu>.md`. Giải thích khi nào nên dùng, minh hoạ kết quả, cho một câu lệnh có thể sao chép, các đầu vào tuỳ chọn, cách duyệt và liên kết về quy tắc gốc. Tránh chép cả quy tắc kỹ thuật sang tài liệu người dùng.
3. Thêm ảnh có quyền sử dụng vào `docs/previews/`. Ưu tiên khổ ngang 16:9, chữ đọc được khi thu nhỏ. Ghi rõ nếu là minh hoạ và thêm mô tả ảnh. Không đưa hình riêng của một tập vào Git khi chưa có phép.
4. Thêm hình, tên, mã và liên kết vào **Thư viện mẫu** ở [README](../README.md). Cập nhật bảng **Nên chọn mẫu nào?** trong [hướng dẫn người dùng](user-guide.md). Sắp theo mã định dạng, biến thể nằm ngay sau định dạng gốc. Không ưu tiên sẵn mẫu nào. Biến thể có mã `template:` riêng như `toy-3d` thì thêm vào `SERIES` trong `scripts/profile_manager.py`. Đối chiếu danh mục ở [quy ước chung](../CLAUDE.md).
5. Kiểm tra menu bằng [lệnh Brainstorm](skills.md) trong cả hai ứng dụng. Thử chọn bằng tên, mã và số đang hiển thị. Chỉ xem menu phải giữ nguyên kho tập. Khi thử một tập, kiểm tra lựa chọn chuyển đúng từ tóm tắt ý tưởng sang bảng phân cảnh và báo cáo.
6. Mở các đường dẫn từ trang chủ, xem ảnh ở cả kích thước nhỏ và lớn rồi chạy `git diff --check`. Nếu có thay đổi mã dựng, chạy thêm `python3 -B -m unittest discover -s tests -q`.

## Làm series riêng

Series là nhiều tập có cùng người dẫn, cách mở đầu và cách kể. Series dựa trên một định dạng có sẵn nên chỉ cần ghi phần khác biệt. Có thể nhờ trợ lý viết cùng bạn.

```text
Giúp mình tạo series Bông Đi Chợ dựa trên mẫu Địa danh. Người dẫn là thỏ Bông mình đã có hình. Mỗi tập mở đầu bằng cảnh Bông xách giỏ và kết thúc bằng một món đặc sản.
```

1. Tạo `04_Templates/Formats/series-<mã>.md`. Ba dòng đầu tệp dưới đây là bắt buộc, `template` phải trùng tên tệp. Series luôn dựng bằng cách C.

   ```yaml
   ---
   template: bong-di-cho
   name: Bông Đi Chợ
   format: place
   ---
   ```

2. Viết tiếp các phần **Menu** (tên, mã ngắn, khi nào nên chọn), **Host**, **Structure**, **Brainstorm**, **Plan**, **Review**, **Finished video**, **Cook**. Mỗi bước trợ lý đọc đúng phần của bước đó. Chỗ nào khác định dạng gốc thì theo series.
3. Đặt nhân vật theo [cách tạo nhân vật riêng](characters.md).
4. Thử “chọn template” để thấy series trong menu, rồi làm một tập ngắn. [Hồ sơ kênh](profile.md) nhận mã series ngay, không phải sửa mã nguồn.

Tệp series nằm trong Git của bạn. Khi cập nhật bộ công cụ, tệp mới thêm không bị ghi đè. Vẫn nên sao lưu.

## Nơi chỉnh sửa

| Thư mục | Nội dung |
|---|---|
| `CLAUDE.md` | Luật chung: ngôn ngữ, quy trình, khổ hình, thời lượng, bố cục, an toàn |
| `AGENTS.md`, `.agents/skills/` | Hướng dẫn cho Codex và liên kết tới bộ skill gốc |
| `.claude/skills/` | 4 skill quy trình + HyperFrames |
| `scripts/` | Script dùng chung: tạo thư mục video (`new_project.sh`), giọng đọc (`make_vo.py`), phụ đề (`make_subs.py`), bộ dựng HyperFrames (`hf_kit.py` + mẫu `hf_scenes_template.py`), bản đồ và thời gian (`hf_map.py`), 3D khối đồ chơi (`toy3d.py`), hậu kỳ (`hf_post.py`), kiểm tra bố cục + bảng khung hình (`layout_qa.py`) |
| `01_Brand/` | Brand, font (Montserrat ExtraBold), bảng màu 3 phong cách |
| `02_Assets/`, `03_Audio/` | Bản đồ Việt Nam. Thư mục nhân vật, nhạc, nền và đạo cụ để trống cho tài nguyên của bạn |
| `04_Templates/` | Định dạng nội dung (story, explainer, data, documentary, place — địa danh), khung dựng 3D khối đồ chơi (`3D/`). Thư mục thumbnail, outro, phụ đề và chuyển cảnh còn trống |
| `05_AI/` | Prompt ảnh AI theo phong cách màu |
| `06_Projects/` | Mỗi video một thư mục, nằm ngoài repo chính |
| `07_Exports/` | Bản cuối đã duyệt (không lên git) |
| `08_Licenses/` | Nguồn + giấy phép mọi tư liệu dùng chung |

Hình minh hoạ trong bộ tài liệu được vẽ hoặc dựng bằng mã của dự án. Xem [sổ nguồn](../08_Licenses/CREDITS.md).
