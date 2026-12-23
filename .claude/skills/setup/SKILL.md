---
name: setup
description: Prepare this video kit after extraction or cloning, diagnose missing tools and guide approved installation on macOS or Windows 11. Use for /setup, $setup or first-time environment setup.
---

# Prepare the video workspace

Speak Vietnamese. Work from the directory containing `README.md` and the setup scripts. Quote paths containing spaces. Follow `CLAUDE.md`. A question about setup only needs an explanation.

1. Identify the OS and shell. On native Windows, use Windows PowerShell and the commands below. Run commands from the toolkit root. On macOS or an existing Linux/WSL environment, use Bash and `setup.sh`.

   | Action | Windows 11 | macOS or Linux |
   |---|---|---|
   | Prepare folders and skill links | `powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\setup.ps1 -Prepare` | `bash setup.sh --prepare` |
   | Check local tools | `powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\setup.ps1 -Check` | `bash setup.sh --check` |

   The Windows policy flag applies to that process. Respect organization policies. If Claude's command tool uses Bash on Windows, call the same `powershell.exe` with `-File ./setup.ps1`. Windows setup does not require Ubuntu, WSL, or Git.

2. Run prepare unless the user requested checks only. Diagnose missing originals or conflicting files using `docs/troubleshooting.md`. Preserve existing files. Run the check even when tools may be missing. On macOS/Linux, prefer `PATH="$PWD/.venv/bin:$PATH" bash setup.sh --check` when the virtual environment exists. The Windows script automatically checks `.venv\Scripts\python.exe` when present.
3. Explain the missing dependencies, using only the relevant commands for the current OS in `docs/installation.md`. Git brings updates, Node.js with npm/npx is for method C, and Edge TTS provides word timings. Browsing and planning can proceed before installing render tools. State downloads, estimated cost and any administrator step. Ask for explicit approval before installing, downloading or changing shell settings. Let the user enter any system password privately. Recheck after approved changes. After Windows tool installations, a full restart of the desktop app may be needed to inherit the updated PATH. Setup does not create .env, use a key, upload data, synthesize narration or render.
   Two optional extras are never counted as missing. Offer both in one question, with source, licence and size, and install only
   what the user accepts. The setup script asks the same thing when run without `--check`.

   | Extra | For | Command after a yes (Windows: `py -3`) |
   |---|---|---|
   | three.js, 0.7 MB, MIT, cdn.jsdelivr.net | 3D khối đồ chơi films | `python3 scripts/toy3d.py install --yes` |
   | VieNeu-TTS Turbo with the suggested voice Quốc Tuấn, about 650 MB, Apache 2.0, huggingface.co, pypi.org and github.com | Narration made on this machine | `python3 scripts/vieneu_voice.py setup --model turbo --yes` |

   If declined, do not ask again until an episode needs one.
4. Summarize local checks and outstanding issues. If Codex just acquired links, mention reopening the project if skills are missing. For checks only, stop here.
5. If Python is available, run `python3 scripts/profile_manager.py list` (Windows: `py -3`). Mention the active channel if set. If none, offer optional setup via `$profile` or `/profile` alongside the menu. Allow skipping it. If preferences are invalid, offer repair without blocking the menu.
6. When project files are ready and installation decisions are resolved, read `.claude/skills/video-brainstorm/SKILL.md` step 0 directly. Present its current menu in Vietnamese and ask what video the user wants to make. Stop before creating an episode or doing research. Use `$video-brainstorm` in Codex and `/video-brainstorm` in Claude Code.
