#!/bin/bash
# Cài đặt / kiểm tra máy cho bộ công cụ ai-video-production (macOS hoặc Ubuntu trong WSL 2).
#
#   ./setup.sh                    kiểm tra, hỏi trước khi cài thứ còn thiếu, tạo thư mục làm việc
#   bash setup.sh --prepare       khôi phục liên kết và thư mục sau giải nén
#   ./setup.sh --check            chỉ kiểm tra, không thay đổi gì
#   ./setup.sh --projects <url>   cài đặt + clone repo dự án của bạn vào 06_Projects/
#
# Không cài gì nếu bạn chưa gõ "y". Không cần quyền admin, trừ khi bạn tự cài Homebrew.
set -u
cd "$(dirname "$0")" || exit 1

PREPARE=0; CHECK_ONLY=0; PROJECTS_URL=""
while [ $# -gt 0 ]; do
  case "$1" in
    --prepare) PREPARE=1 ;;
    --check) CHECK_ONLY=1 ;;
    --projects)
      [ -n "${2:-}" ] && [[ "$2" != -* ]] || { echo "Thiếu URL sau --projects"; exit 2; }
      PROJECTS_URL="$2"; shift ;;
    -h|--help) sed -n '2,8p' "$0"; exit 0 ;;
    *) echo "Không hiểu tuỳ chọn: $1"; exit 2 ;;
  esac
  shift
done

OK="✅"; NO="❌"; WARN="⚠️ "; MISSING=0
say_ok()   { printf '%s %s\n' "$OK" "$1"; }
say_no()   { printf '%s %s\n' "$NO" "$1"; MISSING=$((MISSING + 1)); }
say_warn() { printf '%s %s\n' "$WARN" "$1"; }
ask() {  # ask "câu hỏi" → 0 nếu trả lời y
  [ "$CHECK_ONLY" = 1 ] && return 1
  printf '%s [y/N] ' "$1"; read -r a || return 1; [ "$a" = y ] || [ "$a" = Y ]
}
ver_ge() {  # ver_ge 22.24.0 22.19 → đúng nếu bản 1 ≥ bản 2
  [ "$(printf '%s\n%s\n' "$2" "$1" | sort -t. -k1,1n -k2,2n -k3,3n | head -1)" = "$2" ]
}

echo "== ai-video-production: kiểm tra máy =="

if { [ "$CHECK_ONLY" = 1 ] && [ "$PREPARE" = 1 ]; } || { [ -n "$PROJECTS_URL" ] && [ "$CHECK_ONLY$PREPARE" != 00 ]; }; then
  echo "Chỉ chọn một trong --prepare, --check hoặc --projects."; exit 2
fi
if [ "$CHECK_ONLY" = 0 ]; then
  mkdir -p .agents/skills || exit 1
  chmod +x setup.sh scripts/new_project.sh || exit 1
  for d in 06_Projects 07_Exports/Vertical_9x16 07_Exports/Horizontal_16x9 \
           02_Assets/Characters 02_Assets/Backgrounds 03_Audio/BackgroundMusic 03_Audio/SoundEffects; do
    mkdir -p "$d" || exit 1
  done
fi
# Setup must be discoverable before the other links exist in a fresh copy.
for entry in .claude/skills/setup/SKILL.md .agents/skills/setup/SKILL.md; do
  [ -s "$entry" ] || say_no "Thiếu $entry. Hãy kiểm tra lại bản clone."
done
# Codex và Claude Code phải đọc đúng cùng một bộ skill.
for skill in profile video-assets video-qa video-version video-reuse video-workflow video-status video-resume video-brainstorm video-plan video-review video-cook hyperframes hyperframes-cli hyperframes-registry media-use; do
  source_skill=".claude/skills/$skill/SKILL.md"
  codex_skill=".agents/skills/$skill/SKILL.md"
  if [ "$CHECK_ONLY" = 0 ] && [ -f "$source_skill" ] && [ ! -e ".agents/skills/$skill" ] && [ ! -L ".agents/skills/$skill" ]; then
    ln -s "../../.claude/skills/$skill" ".agents/skills/$skill" || exit 1
  fi
  if [ ! -f "$source_skill" ]; then
    say_no "Thiếu $source_skill"
  elif [ ! "$codex_skill" -ef "$source_skill" ]; then
    if [ -e ".agents/skills/$skill" ] || [ -L ".agents/skills/$skill" ]; then
      say_no "Codex có mục $skill khác bản gốc. Xem docs/troubleshooting.md."
    else say_no "Codex chưa có liên kết $skill. Chạy bash setup.sh --prepare."; fi
  else
    say_ok "Codex + Claude Code dùng chung $skill"
  fi
done

if [ "$PREPARE" = 1 ]; then
  [ "$MISSING" = 0 ] || exit 1
  say_ok "Đã chuẩn bị thư mục và skill. Kiểm tra công cụ bằng bash setup.sh --check."
  exit 0
fi

# --- hệ điều hành + giọng đọc macOS ---
if [ "$(uname)" = Darwin ]; then
  INSTALL_HINT="xcode-select --install"
  say_ok "macOS $(sw_vers -productVersion 2>/dev/null)"
  if say -v '?' 2>/dev/null | grep -q '^Linh '; then say_ok "giọng say -v Linh (tiếng Việt, chỉ cho video cá nhân, xem docs/voices.md)";
  else say_warn "chưa có giọng Linh, không bắt buộc: System Settings → Accessibility → Spoken Content → System voice → Manage Voices → Tiếng Việt"; fi
else
  INSTALL_HINT="xem docs/installation.md phần Ubuntu"
  say_warn "Bỏ qua giọng Linh trên Linux. Xem docs/installation.md phần Windows + WSL 2."
fi

HAVE_BREW=0
if command -v brew >/dev/null 2>&1; then HAVE_BREW=1; say_ok "Homebrew"; elif [ "$(uname)" = Darwin ]; then say_warn "chưa có Homebrew (cần để cài ffmpeg / node tự động): https://brew.sh"; fi

# --- git, python3 ---
if git_version=$(git --version 2>/dev/null); then
  say_ok "$git_version"
else
  say_warn "Thiếu Git, cần để nhận bản cập nhật: $INSTALL_HINT."
fi
if command -v python3 >/dev/null 2>&1; then
  PV=$(python3 -c 'import sys;print("%d.%d"%sys.version_info[:2])')
  if ver_ge "$PV" 3.9; then say_ok "python3 $PV"; else say_no "python3 $PV (cần ≥ 3.9)"; fi
else say_no "python3 (cài: $INSTALL_HINT)"; fi

# --- ffmpeg + các filter cần dùng ---
check_ffmpeg() {
  command -v ffmpeg >/dev/null 2>&1 && command -v ffprobe >/dev/null 2>&1 || return 1
  local major
  major=$(ffmpeg -version | awk 'NR==1 {split($3,v,"."); print v[1]}')
  [[ "$major" =~ ^[0-9]+$ ]] && [ "$major" -ge 6 ] || return 3
  local f; f=$(ffmpeg -hide_banner -filters 2>/dev/null)
  for x in ass drawtext loudnorm zoompan lut3d; do
    echo "$f" | grep -q " $x " || { FF_MISSING="$x"; return 2; }
  done
}
# Bản ffmpeg thường của Homebrew không còn libass. ffmpeg-full có đủ nhưng nằm ngoài PATH.
FF_DIRS=("${HOMEBREW_PREFIX:-/opt/homebrew}/opt/ffmpeg-full/bin" /usr/local/opt/ffmpeg-full/bin)
full_ffmpeg() {
  local d
  for d in "${FF_DIRS[@]}"; do [ -x "$d/ffmpeg" ] && (PATH="$d:$PATH"; check_ffmpeg) && { echo "$d"; return; }; done
  return 1
}
FF_MISSING=""; check_ffmpeg; r=$?
if [ $r = 0 ]; then say_ok "ffmpeg $(ffmpeg -version | head -1 | awk '{print $3}') (ass, drawtext, loudnorm, zoompan, lut3d)"
else
  case "$r" in
    [12]) if d=$(full_ffmpeg); then
         say_no "ffmpeg đủ bộ lọc đã cài nhưng chưa được dùng. Thêm vào ~/.zshrc rồi mở lại ứng dụng:  export PATH=\"$d:\$PATH\""; r=0
       elif [ $r = 1 ]; then say_no "ffmpeg / ffprobe"
       else say_no "ffmpeg thiếu filter '$FF_MISSING' (cần bản có libass + freetype)"; fi ;;
    3) say_no "Cần FFmpeg ≥ 6. Kiểm tra ffmpeg -version." ;;
  esac
  if [ $r != 0 ] && [ $HAVE_BREW = 1 ] && ask "   Cài ffmpeg bằng 'brew install ffmpeg-full'?"; then
    brew install ffmpeg-full && d=$(full_ffmpeg) &&
      say_warn "Thêm vào ~/.zshrc rồi mở lại ứng dụng và kiểm tra lại:  export PATH=\"$d:\$PATH\""
  fi
fi

# --- Node.js ≥ 22.19 (cách dựng C — HyperFrames) ---
NODE_DIRS="$HOME/.local/opt/nodejs/bin /opt/homebrew/opt/node@22/bin /usr/local/opt/node@22/bin /opt/homebrew/bin /usr/local/bin"
find_node() {
  if command -v node >/dev/null 2>&1; then command -v node; return; fi
  for d in $NODE_DIRS; do [ -x "$d/node" ] && { echo "$d/node"; return; }; done
}
NODE=$(find_node)
node_ok() { [ -n "$NODE" ] && ver_ge "$("$NODE" --version | tr -d v)" 22.19; }
if node_ok; then
  say_ok "node $("$NODE" --version) ($NODE)"
  command -v node >/dev/null 2>&1 || say_warn "node không nằm trong PATH — thêm vào ~/.zshrc:  export PATH=\"$(dirname "$NODE"):\$PATH\""
else
  [ -n "$NODE" ] && say_no "node $("$NODE" --version) quá cũ (cần ≥ 22.19 cho HyperFrames)" || say_no "node ≥ 22.19 (cho cách dựng C — HyperFrames)"
  if [ $HAVE_BREW = 1 ] && ask "   Cài Node 22 bằng 'brew install node@22'?"; then
    brew install node@22 && NODE=$(find_node) && node_ok && MISSING=$((MISSING - 1)) &&
      say_warn "thêm vào ~/.zshrc:  export PATH=\"$(dirname "$NODE"):\$PATH\""
  else
    echo "   Xem docs/installation.md để cài Node.js cho hệ điều hành đang dùng."
  fi
fi

if node_ok; then
  for tool in npm npx; do
    PATH="$(dirname "$NODE"):$PATH" command -v "$tool" >/dev/null || say_no "Thiếu $tool cho HyperFrames"
  done
fi

# --- edge-tts (giọng đọc miễn phí, tốt hơn 'say') ---
edge_ok() { python3 -B -c 'import edge_tts' 2>/dev/null; }
if edge_ok; then say_ok "edge-tts trong $(command -v python3)"
else
  say_no "Python hiện tại thiếu edge-tts. Nếu đã cài, chạy source .venv/bin/activate rồi kiểm tra lại."
  if [ -n "${VIRTUAL_ENV:-}" ] && ask "   Cài edge-tts trong môi trường đang kích hoạt bằng python3 -m pip install edge-tts?"; then
    python3 -m pip install edge-tts && edge_ok && MISSING=$((MISSING - 1))
  else
    echo "   Xem docs/installation.md để tạo môi trường Python riêng."
  fi
fi

# --- phần thêm, không tính là thiếu: phim 3D khối đồ chơi và giọng đọc đề xuất ---
extra() {  # extra TỆP "tên" "câu hỏi" lệnh tải… : đã có thì báo, chưa có thì hỏi rồi mới tải
  local file="scripts/$1" name="$2" question="$3"; shift 3
  [ -f "$file" ] && command -v python3 >/dev/null 2>&1 || return 0
  if python3 -B "$file" status >/dev/null 2>&1; then say_ok "$name"; return; fi
  say_warn "chưa có $name, không bắt buộc. Tải sau bằng:  python3 $file $* --yes"
  ask "   $question" || return 0
  if python3 -B "$file" "$@" --yes; then say_ok "$name"; else say_warn "chưa tải được $name, các phần khác không bị ảnh hưởng"; fi
}
extra toy3d.py "three.js cho phim 3D khối đồ chơi" \
  "Tải three.js? Khoảng 0,7 MB, giấy phép MIT, từ cdn.jsdelivr.net" install
extra vieneu_voice.py "giọng đọc Quốc Tuấn chạy trên máy (VieNeu-TTS)" \
  "Tải giọng Quốc Tuấn và 24 giọng khác? Khoảng 650 MB, giấy phép Apache 2.0, từ huggingface.co, pypi.org và github.com" setup --model turbo

# --- HyperFrames (đã đóng gói sẵn trong .claude/skills) ---
if [ -f .claude/skills/hyperframes/scripts/plugin-cli.mjs ]; then
  say_ok "Có trình khởi chạy HyperFrames. Lần đầu có thể cần tải CLI và Chrome."
else say_no "thiếu .claude/skills/hyperframes — tải lại repo"; fi

# --- thư mục làm việc ---
if [ "$CHECK_ONLY" = 0 ]; then
  echo; echo "== Thư mục làm việc =="
  if [ -n "$PROJECTS_URL" ]; then
    if [ -d 06_Projects/.git ]; then say_ok "06_Projects đã là repo dự án ($(git -C 06_Projects remote get-url origin 2>/dev/null))"
    elif [ -z "$(ls -A 06_Projects | grep -v '^.DS_Store$')" ]; then
      rm -f 06_Projects/.DS_Store; rmdir 06_Projects
      git clone "$PROJECTS_URL" 06_Projects && say_ok "đã clone repo dự án vào 06_Projects/" || exit 1
    else say_warn "06_Projects/ không trống — không clone đè. Tự xử lý rồi chạy lại."; fi
  elif [ ! -d 06_Projects/.git ]; then
    say_ok "06_Projects/: dự án lưu trên máy (không đưa lên git). Muốn sao lưu lên git: xem README"
  fi
  [ -f .env ] || { cp .env.example .env && say_ok "tạo .env từ .env.example (điền key nếu dùng dịch vụ trả phí)"; }
  say_ok "thư mục 06_Projects, 07_Exports, 02_Assets, 03_Audio sẵn sàng"
fi

echo
if [ $MISSING -le 0 ]; then
  echo "$OK Các công cụ cơ bản đã qua kiểm tra. Chưa thử tạo giọng hoặc render."
  echo 'Chọn template trong chat bằng $video-brainstorm (Codex) hoặc /video-brainstorm (Claude Code).'
else
  echo "$NO Còn $MISSING mục thiếu (xem ❌ ở trên). Cài xong chạy lại ./setup.sh --check"
  exit 1
fi
