---
name: video-review
description: Step 3/4 of the video workflow. Reviews the approved script and storyboard of a project in 06_Projects/ BEFORE rendering (content, duration, visuals, feasibility, licensing) and writes review.md. Can also be used AFTER rendering to check the video files in output/. Use when the user wants to review/approve a script, storyboard or finished video — "review kịch bản", "duyệt storyboard", "kiểm tra video" — or calls /video-review.
---

# video-review — Step 3/4: review before rendering

Follow [production reuse](../../../docs/production-reuse.md) when revising or resuming work. Check affected scenes, adjoining cuts, timing, both applicable layouts and source changes. Keep valid prior decisions. A missing dependency needs verification.

Use [versions](../../../docs/versions.md) through video-version: save one before editing an approved document and preview any rollback.

Run `asset_manager.py licenses --episode SLUG` and `check` from [the asset guide](../../../docs/assets.md). Report missing files, missing rows, needs_review items and incomplete characters.

In output mode start from [the quality report](../../../docs/quality-check.md) through video-qa. The report covers measurements. Judge content, characters, motion and sound yourself and say which parts only the user can confirm.

Read `CLAUDE.md` at the project root if it is not already in context. Talk to the user in Vietnamese;
write `review.md` in Vietnamese using the template.

Role: **a strict, independent reviewer**. Do not defend the plan, even if you wrote it in the previous
step. Every issue must point to a concrete place (scene number, which sentence) and say how to fix it.

## Workflow checks

Read the frozen workflow when present. Compare the document flags and approval history
with the intended review stops and check supplied materials against the plan. Report
conflicts, missing verification, unsupported timing and omitted required stops before Cook.
A successful check cannot approve any clip or skip a pending decision.

## Episode progress

Follow CLAUDE.md checkpoints for the verdict and the user's separate decision. Record the return
step and specific correction for fail. Keep output review in review-output.md and save the
outcome separately. Never replace the plan review or count an output review as final approval.

## Episode preferences

For episodes with profile files run `python3 scripts/profile_manager.py episode SLUG` from
the toolkit root (Windows: `py -3`). Resolve pending drafts or asset errors first. Prefer
explicitly approved episode revisions over snapshot defaults. Check the approved profile choices against the storyboard, including formats, music, voice, brand assets, approval of images and timing. Report unapproved deviations and missing media.

## Two modes
| Mode | When | Checks |
|---|---|---|
| `plan` (default) | Step 3 of the workflow, before `video-cook` | `brief.md`, `script.md`, `storyboard.md` |
| `output` | On request after `video-cook` finishes | The videos in `output/` against the storyboard |

## Preconditions (`plan` mode)
- `brief.md`, `script.md`, `storyboard.md` (and `research.md` if it exists) are all `status: approved`. If not → stop
  and say which one isn't.

## `plan` mode checklist

Read the chosen format file `04_Templates/Formats/format-<format>.md` (storyboard `format:`) and apply its
**Review checks** in addition to the list below. Format must be chosen by the user and the same in brief and storyboard.
Compare the selected template with the approved brief per “Template selection” in `CLAUDE.md`.
Copy it into the review. Flag a dropped or conflicting selection as `fail`.

**Địa danh** (`format: place` without a template)
- Apply its Review bullet in `format-place.md`. A host, stamp or frontmatter field that belongs to a series here → fail.

**Series** (only when `template:` names a `04_Templates/Formats/series-<code>.md`)
- Apply the “Review” section of that file and add its rows to the checklist. Compare its format, method, visual mode and
  frontmatter fields with the approved brief. A missing or different value → fail.

**3D khối đồ chơi** (only when `template: toy-3d`)
- Verify `format: explainer`, `method: C` and `visual_mode: toy-3d`. Apply the Review part of the variant section in
  `format-explainer.md`. Fail on a scene without a visible change, a missing camera or 9:16 frame, or a copied design.
- `python3 scripts/toy3d.py status` must report ready, or the download is listed under what to prepare.

**Content**
- Does the hook really grab attention in the first 3 seconds (no greetings, no rambling intro)?
- Does it match the brief's goal, audience and message? Is there a clear ending + CTA?
- Any redundant sections, repeated points, unnecessary length?
- Spelling, Vietnamese diacritics, natural spoken style, sentences not too long to read aloud?
- Facts/figures that need verifying? Sensitive content, real people or real brands?
- Factual formats (`explainer`, `data`, `documentary`, `place`): every claim and number is in the storyboard "Nguồn"
  table with a reputable source and date; spot-check the most important ones against the source. Any ❓ left → `fail`.
- With a `research.md`: it is `approved`; every fact in the script is a "Giữ" (or accepted "Tuỳ chọn") item there;
  user claims marked ❌ / ⚠️ are not used uncorrected; time-sensitive facts ("Hay thay đổi: Có") are worded with
  their date or as approximate.
- Finance: disclaimer in voice-over and on screen; no buy/sell calls, price predictions stated as fact, or
  personalized advice; opinion clearly marked. Missing disclaimer → `fail`.
- Structure follows the format's "Structure"; characters present when the format requires them (`story`).

**Segment review**
- Copy the approved `segment_review` choice. For enabled projects check each segment against its scene
  boundaries, total duration, action, props, camera, voice, subtitle groups and transition to the next segment.
  Fail on omitted or duplicated scenes, gaps or unresolved technical blockers. Distinguish plan checks from
  the creator's approval of moving previews. Record remaining image approvals, the specific composite stills
  and the transitions Cook should show. Use scene IDs and include the intended action, spoken line or SFX cue.
- In output mode apply the selected format's review checks to the actual render in the requested ratios.
  When a segment review is enabled, verify version decisions in `segments.md` and inspect the current
  assembly at changed entry, exit and affected internal cuts per [the Cook workflow](../../../docs/workflow.md#duyệt-từng-phân-đoạn).
  Report the timecode, symptom and proposed fix for anything that needs revision.

**Duration**
- Recount voice-over syllables and total scene duration yourself; do they match the frontmatter?
- Total ≤ 180 seconds? If not → ⚠️ warn and propose specific cuts.
- Per scene: (syllables ÷ scene duration) ≤ 3.5 syllables/second? List any scene that is too dense.

**Visuals and layout**
- Does every scene have a concrete, feasible image source? Are characters/style consistent across scenes?
- Does every scene have a 9:16 treatment? Are text and subjects inside the safe zone?
- Does on-screen text collide with subtitles? Can it be read within the scene duration?
- **Layout rules** (`CLAUDE.md`), scene by scene, for both versions — a violation is a must-fix:
  - every character fully in frame after its entrance (or a written, deliberate peek-in ≥ 60% with the head inside);
  - 9:16 titles have their line breaks written, and what sits under a title is placed from its real height
    (a 2–3-line title must not land on the next element);
  - no text over a face, no layer over readable text, text ≥ 4% from edges, outside the 9:16 covered zones
    (top 15%, bottom 20%, right-side buttons) and outside the subtitle band;
  - no one-word orphan line / split key phrase / lone "?".
- Does it follow `01_Brand/brand.md` (colors, fonts, tone, logo, CTA)?
- Recurring characters match their `02_Assets/Characters/<name>/character.md`?
- Color style: chosen by the user, same in brief and storyboard `style:`, AI prompts use that style's master + negative prompt, text cards/thumbnail use its colors? Check the caveats in that style's prompt file (e.g. `teal-orange` and `pastel-dreamy` can shift fur colors; `pastel-dreamy` needs dark text).
- Thumbnail: a clear key image, title of 2–5 words that echoes the hook, readable at small size, cover text outside the 9:16 covered zones?

**Licensing and cost**
- Do images, music and SFX have clear licenses? Any copyrighted characters/music/images from others?
- For a local music choice, verify the brief matches `bgm:`, file exists, license (note Content ID),
  mood and `bgm_volume`. For no music or “Thêm trên TikTok”, check `bgm: none` and matching notes
  instead. Flag any rights or context concerns about a proposed in-app track for the creator before posting.
- Is the chosen production method ready on this machine (the "Production methods" table in `CLAUDE.md`)?
- Method C: every scene has "Lớp & chuyển động" with timings that fit the voice-over; layers exist as files on
  plain/transparent backgrounds (or are marked for cutout); the 9:16 layout is recomposed; nothing in the plan
  needs a paid HyperFrames feature (sign-in, credits, cloud render, templates) — if it does, list it with cost.
  What needs installing, which API keys, estimated cost?
- Asset list: how many files must the user send / be generated / be downloaded?
- Format resources: the format's "Resources checklist" is covered (data sources, footage licenses, chart tool…).

## `output` mode checklist

For a series also apply the “Finished video” checks in its file, in both ratios.
- Run `python3 -B scripts/video_qa.py check <slug> --stage final` (method C: add `--layout`): size, 30 fps, H.264, AAC 48 kHz,
  duration (±1 second), −14 LUFS (±1), voice timing, subtitles and assets. Copy its verdict, open findings and unchecked items
  into `review-output.md`. An open Fail means the verdict is `fail` unless the user kept it for a stated reason.
- Grab frames at 1 second, mid-way through 3–5 scenes and in the last scene of each version:
  `ffmpeg -ss <seconds> -i <file> -frames:v 1 06_Projects/<slug>/tmp/qa/<name>.png`, then **open and look at them**:
  correct Vietnamese diacritics, correct brand font, subtitles not clipped/overlapping, no text in the
  covered zones of the 9:16 version, images not stretched/pixelated.
- Layout: method C → the `--layout` result above (errors = must-fix, warnings = fix or justify); every method → build `layout_qa.py sheet` for both versions (method A: the scene-clip
  folders `$P/tmp/c16`, `$P/tmp/c916`), open them and check every frame against "Layout rules" in `CLAUDE.md`.
- Subtitles match the voice-over (compare `output/subtitles.srt` with `script.md`), no spelling errors.
- Open `output/thumbnail-16x9.jpg` and `output/cover-9x16.jpg` — title readable, diacritics correct.
- `assets/CREDITS.md` lists every source and license.

## Writing the result
- Write `06_Projects/<slug>/review.md` from `templates/review.md` (`output` mode writes `review-output.md`).
- Verdict is one of:
  - `pass` — ready to render.
  - `pass-with-notes` — ready to render, with optional suggestions.
  - `fail` — must be fixed first. Say which step to go back to (`video-plan` or `video-brainstorm`) and what to fix.

## STOP AND ASK
Summarize in chat (in Vietnamese): the verdict, the must-fix issues (if any), the most important
suggestions, the duration, and what must be prepared before rendering (assets, installs, costs).
Distinguish a must-fix issue from a display or motion check that can be verified in Cook. For each planned
preview, name the scene and what the creator should look for.

Final question, depending on the verdict:
- `fail` → fix per the review (going back to which step), or keep as is?
- `pass` / `pass-with-notes` → approve and move on to **video-cook**?

**Do not run the next step yourself.**

## When the user replies
- Agrees to fix → switch to the skill of the step that needs fixing (its file goes back to `draft`); re-run the review afterwards.
- Approves → set `review.md` to `status: approved`, then move on to `video-cook`.
- The user waives an issue → write "Người dùng chấp nhận" next to that issue in `review.md`.
