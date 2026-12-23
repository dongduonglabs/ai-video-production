---
name: video-plan
description: Step 2/4 of the video workflow. Reads the approved brief.md of a project in 06_Projects/ and writes the script (script.md) and a scene-by-scene storyboard (storyboard.md). Use when the brief is approved and the user wants a script or storyboard — "viết kịch bản", "lên storyboard", "plan video" — or calls /video-plan.
---

# video-plan — Step 2/4: script + storyboard

Follow [production reuse](../../../docs/production-reuse.md) when revising or resuming work. Use stable scene IDs. Write each asset path in backticks, note prompt/model/seed and references, use explicit Bản 9:16 and Bản 16:9 lines and numeric ranges like 01–03. Compare actual timing after changing speech.

Use [versions](../../../docs/versions.md) through video-version: save one before editing an approved document and preview any rollback.

Search [the asset library](../../../docs/assets.md) through video-assets before planning a new image or sound. Copy its reference and episode_credits_row for each chosen shared file.

Read `CLAUDE.md` at the project root if it is not already in context. Talk to the user in Vietnamese;
write `script.md` and `storyboard.md` in Vietnamese using the templates.

## Episode progress

Follow CLAUDE.md checkpoints for each draft and approval of script and storyboard separately.
Keep the six-column segment plan headed “## Duyệt phân đoạn” with unique numeric part IDs when enabled.
Record formats in storyboard frontmatter. Preserve approvals for unchanged work.

## Preconditions
- `06_Projects/<slug>/brief.md` exists and has `status: approved` (and `research.md`, if it exists, is `approved` too).
- Not approved → stop, tell the user, and suggest going back to `video-brainstorm`.
- Unclear which project → list the folders in `06_Projects/` and ask.

## Episode preferences

For episodes with profile files run `python3 scripts/profile_manager.py episode SLUG` from
the toolkit root (Windows: `py -3`). Resolve pending drafts or asset errors first. Prefer
explicitly approved episode revisions over snapshot defaults. Use the returned storyboard fields to populate frontmatter. Include CTA, tone, logo and watermark placement, subtitle preferences and review choices in scene planning. Use copied episode assets. Confirm any unsupported options before planning.

## Steps

1. **Read** `brief.md`, `research.md` (if it exists), `01_Brand/brand.md`, and any source material the brief mentions.
   Follow “Template selection” in `CLAUDE.md`. Carry the approved template into the storyboard.
   Do not ask for a template again or infer one from a topic or a production method.
   Facts in the script come **only** from the "Giữ" items of `research.md` (and accepted "Tuỳ chọn" ones).
   - **Content format:** take the one the user chose in the brief ("Định dạng nội dung") and read
     `04_Templates/Formats/format-<format>.md` — its Structure, Visual language and **Planning rules** apply to
     the script and storyboard. The brief has none → propose one with a reason in the step 6 question.
   - **Background music:** take the track the user chose in the brief ("Nhạc nền"); write it into the storyboard
     frontmatter `bgm:` (path, or `none`) and `bgm_volume:` (default `0.12`; `0.08` for dense tracks with drums —
     the music must sit ≥ 12 LU under the voice). No choice in the brief → propose one in the step 6 question.
     For “Thêm trên TikTok”, set `bgm: none`, copy the note to the storyboard audio section and skip
     download and local file checks. Time the scenes to the narration and SFX.
     For a locally mixed track chosen via a listen link, verify its terms and credits. Obtain a copy within the
     creator's permission or request the file before storyboard approval. Record the local path in the
     brief and `bgm:`, and the source and terms in `assets/CREDITS.md`. Never pass a URL to the renderer.
   - **Color style:** take the one the user chose in the brief and read its `05_AI/Prompts/style-<style>.md`.
     The brief has none, or the script's mood now fits the other style better → propose one with a reason and
     include it in the step 6 question. Never switch style without the user's choice.

2. **Write `script.md`** from `templates/script.md`:
   - Split into sections following the brief's structure and the format's "Structure" (hook → body → ending/CTA). Each section has
     voice-over ("Lời đọc") + on-screen text ("Chữ trên màn hình").
   - Natural spoken Vietnamese, short sentences (≤ ~20 syllables), easy to read aloud, correct spelling
     and diacritics.
   - With a source script: stay close to it, only edit for listenability; record what was changed/cut.
   - The hook must be spoken/shown within the **first 3 seconds**.
   - Factual formats: write facts as "Theo <nguồn>, …" where it helps trust; keep opinion clearly marked.
     Finance (`data`): the last section includes the disclaimer "Nội dung chỉ mang tính thông tin, không phải
     lời khuyên đầu tư." in voice-over and on screen.

3. **Compute the duration**:
   Use Python with UTF-8 and count the words in the narration lines. In PowerShell, pass the code using a here-string or a temporary .py file.
   ```bash
   python3 - 06_Projects/<slug>/script.md <<'PY'
   import re, sys
   t = open(sys.argv[1], encoding="utf-8").read()
   vo = " ".join(re.findall(r'\*\*Lời đọc:\*\*\s*(.+)', t))
   n = len(re.findall(r'\w+', vo))
   print(f"{n} syllables ≈ {n/200*60:.0f} seconds of voice-over")
   PY
   ```
   Add time for non-spoken parts (intro, music, transitions). Write the result into the frontmatter.
   **> 180 seconds → ⚠️ warn** and suggest which sections to cut.

   When workflow approvals.plan is separate, stop here and present script.md and its
   duration. Only after explicit script approval mark that file approved, save the decision,
   then continue to storyboard. Use supplied verified text and timings when available.
   Preserve the original source file. If the storyboard was supplied, check and adapt it
   with the creator rather than starting over.

4. **Write `storyboard.md`** from `templates/storyboard.md`:
   - Scenes are usually 3–8 seconds. Scene duration ≥ (voice-over syllables ÷ 3.3) + 0.5 seconds.
   - Every scene states: the image, a **concrete image source** (which file, who provides it, is it
     licensed), motion, text, audio, transition, and **how the 9:16 version is handled**.
   - Characters only when the format requires them (`story`) or the brief uses a mascot host.
     Recurring characters: copy the description from `02_Assets/Characters/<name>/character.md` and
     point to its reference images. A new character that may recur → propose creating its
     `character.md` (appearance, colors, personality, reference images) in `02_Assets/Characters/_personal/<name>/`,
     following `docs/characters.md`.
   - Methods D/B: write an image/video generation prompt per scene and keep characters/style consistent
     (repeat the character description, palette and style in every prompt). Build every prompt as described
     in the chosen `05_AI/Prompts/style-<style>.md`: character → scene → composition → master style prompt,
     plus its negative prompt (original + added). Use settings in `05_AI/ModelSettings/` when they exist.
   - Format-specific visuals (from the format file): charts (`data`) — chart type, data, source label, axis
     rules; footage (`documentary`) — clip source, in/out time, license, which scenes are AI or reconstructed; key-term text
     (`explainer`). Write them in the scene's "Hình ảnh" / "Nguồn hình".
   - **Sources ("Nguồn" section)** — required for `explainer`, `data`, `documentary`, `place` (and any video with a
     `research.md`): every fact and number → source + link + date retrieved, copied from `research.md`, mapped to its
     scene. A fact not in `research.md` → research it and add it there first (tell the user in step 6). Never invent or estimate a number; unknown → ❓ and
     ask the user in step 6.
   - Text cards, thumbnail and outro use the chosen style's colors from "Phong cách màu" in `01_Brand/brand.md`.
   - Fill in the **Thumbnail** section: one key image (which scene / which file), a 2–5 word title that
     echoes the hook, and the layout for 16:9 (1280×720) and the 9:16 cover.
   - Fill in the **asset list** ("Danh sách tư liệu") at the end: every file needed, its source, and
     status (available / user will send / to generate / to download).
   - Total scene duration must match the estimate from step 3.

   - **Method C (HyperFrames):** for every scene fill "Lớp & chuyển động": background, each layer (file, position,
     size), its entrance / motion / exit with times inside the scene, and kinetic text (which words appear when,
     which word gets the accent color). Describe a separate 9:16 layout (stacked, larger text), not a squeeze.
     Read (do not run) the matching guides in `.claude/skills/hyperframes/references/` for ideas and limits:
     `types/explainer.md`, `types/character.md`, `types/data.md`, `types/vertical.md`, `motion.md`. Note which
     images need a cutout (non-plain background) in "Cần chuẩn bị trước khi dựng".
   - **Địa danh** (`format: place` without a template) follows `format-place.md`. Give the map scene 5.5–6 s and write the
     destination ID and start in it.
   - **Series** (`template:` with a file `04_Templates/Formats/series-<code>.md`): copy its frontmatter fields from the brief, apply
     its “Plan” section and add its notes to the storyboard. Keep the chosen `style:` separately. Group any image generation
     or downloads by source, cost and rights at plan approval and record the creator's choice.
   - **3D khối đồ chơi** (`template: toy-3d`): set `format: explainer`, `method: C` and `visual_mode: toy-3d`, and apply the variant
     section of `04_Templates/Formats/format-explainer.md`. In “Hình ảnh” name the parts of the model and what changes. In
     “Lớp & chuyển động” write the camera move and the word that triggers each action instead of image layers. See the
     two-scene example in `04_Templates/3D/vi-du/storyboard.md`. The asset list holds sounds and three.js, no scene images.
   - **Captions:** they follow the narration. Only when the creator wants other wording on screen, write it in
     quotes on the scene's "Phụ đề" line with ` | ` for line breaks. An unquoted line is a note and changes nothing.
   - **Voice + subtitle breaks:** put the chosen voice in the frontmatter (`voice:`, `voice_rate:`; edge-tts
     `vi-VN-HoaiMyNeural` female / `vi-VN-NamMinhNeural` male, or local VieNeu-TTS `vieneu:<name>` when installed,
     with `vieneu:Quốc Tuấn` at `+10%` as the suggested one,
     see [voices](../../../docs/voices.md)). VieNeu reads faster than 200 syllables/minute, so recompute scene times
     from the real voice files before rendering. In every "Lời đọc" longer than 42 characters mark
     subtitle line breaks with ` | ` at meaning boundaries (never inside a compound word: "chuyển hóa", "chúng ta",
     "đột biến"); each piece ≤ 42 characters. `scripts/make_vo.py` reads these lines and does not speak the `|`.
   - **Method C layers** are written as `[file, center x %, bottom %, size % of frame height]` for 16:9 and 9:16
     (this is what `scripts/hf_kit.py` `lay()` / `puppet()` take). Reuse characters from `02_Assets/Characters/`
     (their `character.md` + poses with ready rigs) before asking for new images; list new poses to generate.
   - **Layout (both versions)** — follow "Layout rules" in `CLAUDE.md` while placing layers:
     - Give every character a position where its whole body fits *after* its entrance (size + x/y, leaving ≥ 4%
       margin); a deliberate peek-in from an edge is written as such ("ló từ mép phải, thấy ~70%, đầu trong khung").
     - 9:16: stack title → content → free space, and position content from the title's real line count (write
       the line breaks of every 9:16 title, e.g. "~60 TRIỆU NĂM / TRƯỚC"); keep text out of the top 15%, the bottom
       20%, the right-side app buttons and the subtitle band (≈ y 66–80%).
     - No one-word orphan line, no split key phrase ("VITAMIN C", "THỰC PHẨM"), no lone "?"; labels and callouts
       never over a face or another text.

   - **Segment review:** carry the brief's `segment_review` choice into the storyboard. When enabled,
     group consecutive scenes by action into numbered segments. Complete the segment table in the template.
     Cover each scene once, from zero to the total duration, with no gaps. Record continuity of movement,
     sound, words and captions at each cut. List pending image permissions separately. Include the segment
     count, first preview ratio and approval stops in the handoff. See [workflow](../../../docs/workflow.md#duyệt-từng-phân-đoạn).

5. **Quick feasibility check** against the chosen method (the "Production methods" table in `CLAUDE.md`):
   anything ⛔ goes under "Cần chuẩn bị trước khi dựng" in the storyboard.

6. **STOP AND ASK.** Summarize in chat (in Vietnamese):
   - Number of approval stops left until export, counted from the segment table and the workflow
   - Number of sections and scenes, **estimated duration** (+ warning if > 180 seconds)
   - The opening hook (quote it verbatim) and the thumbnail title
   - The content format and color style in use (or your proposal, if the user has not chosen yet)
   - Factual formats: number of sourced claims and any ❓ items that need the user
   - The selected format’s key visual or story decisions, with the scene IDs for composite stills and
     transitions to preview. Name the related source, prop, diagram or chart where it helps the creator decide.
   - Assets the user must send / expected costs (if any)
   - Paths to `script.md` and `storyboard.md`

   End with one question: approve and move on to **video-review**, or what to change.
   **Do not run video-review yourself.**

## When the user replies
- Feedback → edit the relevant file (keep `draft`), update the duration, summarize the changes, ask again.
- Mark only explicitly approved documents with status approved and date. Joint review
  presents both in one turn. Separate review requires a separate decision for each.
  Save each decision. Move to video-review only when both are approved and the creator agrees.
- A major change of direction → suggest going back to `video-brainstorm` to update the brief first.
