#!/bin/bash
# Tạo thư mục cho một video mới trong 06_Projects/.
#
#   scripts/new_project.sh <slug>      ví dụ: scripts/new_project.sh travel-da-nang-guide
#
# <slug>: chữ thường, không dấu, nối bằng "-". Tạo sẵn source.md (điền ý tưởng / kịch bản) và assets/
# (thả ảnh, nhạc, video của bạn vào). Không đè lên thư mục đã có.
set -eu
cd "$(dirname "$0")/.."

SLUG="${1:-}"
if [ -z "$SLUG" ] || [ "$SLUG" = -h ] || [ "$SLUG" = --help ]; then sed -n '2,7p' "$0"; exit 2; fi
if ! printf '%s' "$SLUG" | grep -Eq '^[a-z0-9]+(-[a-z0-9]+)*$'; then
  echo "❌ Tên '$SLUG' không hợp lệ: chỉ dùng chữ thường không dấu, số và dấu '-' (vd: travel-da-nang-guide)."
  exit 2
fi

P="06_Projects/$SLUG"
T=".claude/skills/video-brainstorm/templates"
if [ -d "$P" ] && [ -n "$(ls -A "$P" | grep -v '^.DS_Store$')" ]; then
  echo "⚠️  $P đã có và không trống. Dùng \$video-brainstorm $SLUG trong Codex hoặc /video-brainstorm $SLUG trong Claude Code."
  exit 1
fi

if [ -L 06_Projects ] || [ -L "$P" ]; then
  echo "Thư mục tập không được là liên kết."
  exit 1
fi
mkdir -p "$P"/assets/{images,audio,video,refs}
cp "$T/assets-CREDITS.md" "$P/assets/CREDITS.md"
cp "$T/source.md" "$P/source.md"

python3 -B scripts/project_state.py init "$SLUG" > /dev/null

cat <<EOF
✅ Đã tạo $P/
   ├── source.md        ← (tuỳ chọn) điền ý tưởng / kịch bản / mong muốn
   └── assets/
       ├── images/      ← ảnh bạn có sẵn (ảnh tự chụp, ảnh có giấy phép)
       ├── audio/       ← nhạc / âm thanh riêng cho video này
       ├── video/       ← footage
       ├── refs/        ← ảnh / video tham khảo (không đưa vào video)
       └── CREDITS.md   ← nguồn + giấy phép từng file

Mở thư mục gốc và chọn một trong hai cách gọi trong chat
   Codex         \$video-brainstorm $SLUG <ý tưởng, nếu chưa ghi trong source.md>
   Claude Code   /video-brainstorm $SLUG <ý tưởng, nếu chưa ghi trong source.md>
EOF
