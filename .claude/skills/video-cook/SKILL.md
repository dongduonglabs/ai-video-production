---
name: video-cook
description: Step 4/4 of the video workflow. Renders the actual video from the approved brief/script/storyboard/review of a project in 06_Projects/ — prepares assets, voice-over, Vietnamese subtitles and music, renders output/final-16x9.mp4 and final-9x16.mp4 plus thumbnail and vertical cover, self-checks them, and after approval copies them to 07_Exports/. Use when the review is approved and the user wants to build/render/export the video — "dựng video", "render video" — or calls /video-cook.
---

# video-cook — Step 4/4: render the video

Follow [production reuse](../../../docs/production-reuse.md) when revising or resuming work. Before generating any material run plan and check exact files. Reuse valid media, stage changed results and verify them before recording. Rebuild affected HTML before rerendering. Use --only for one layout, omit --render only with a verified joined video. A single timeline may still require full rendering of that ratio. Keep the complete contact-sheet gate. Record verified dependency groups as work completes, before the render checkpoint for the final set.

Use [versions](../../../docs/versions.md) through video-version. Save one before editing approved work. Before replacing or exporting a finished video report the size and offer a full version. After a rollback follow the reopened gates and rebuild only what the preview listed.

Use [the asset library](../../../docs/assets.md) through video-assets for shared files, licences and promotion. Never overwrite a shared file. Save a reusable result with an add preview and the user's agreement. Recheck licenses before export.

Use [quality checks and the preview page](../../../docs/quality-check.md) through video-qa for each segment, the assembled preview and the finals. Resolve or explain every Fail before a handoff.

On native Windows, use [docs/windows-production.md](../../../docs/windows-production.md) for PowerShell equivalents and Python selection before running the shell examples below.

Read `CLAUDE.md` at the project root if it is not already in context. Talk to the user in Vietnamese;
all voice-over, subtitles and on-screen text are Vietnamese.
Paths below are relative to the project root; `P=06_Projects/<slug>`.

## Episode progress

Use the episode checkpoints in CLAUDE.md. Read [the command guide](../../../docs/project-state.md).
Record each verified milestone with `finish SLUG GATE --token TOKEN --note "decision"`.
Follow the returned step. Record assets after checking acquisition rights and inputs, images only
after required approval, voice after approved audio work (or document why skipped).
For each clip save the current segments.md row, version, path and explicit decision before proceeding.
Use assembly after assembling and checking cuts, preview after required assembled preview approval,
layout after contact sheet approval, render after verifying all selected outputs, final only after
explicit final approval. For an intervening output review honor pending corrections first.
After authorized export, update storyboard and save (use --suffix _v2 for a versioned set).
Never finish a gate just to advance state. If interrupted record the partial paths and next check.

## Workflow-specific stops

For a frozen workflow follow the current project_state.py step. Use verified supplied inputs.
Never call TTS for an existing verified narration or an explicitly silent episode. Check local
duration, coverage and sync. For method C verify compatible per-scene audio and word timings
before rendering. If missing, pause for suitable timing data or an approved alternative.
If a candidate is only provided, verify it with the user and update the approved input
record via video-workflow. For a new recording finish voice after preparation.
When voice_review is pending present the actual audio and stop for approval before marking
that gate. For composite show the assembled layers and wait for approval (for a flat scene
show its representative frame). Retain any required per-shot checks. Assembly mode does
not require individual clip decisions. Both modes require preview approval of the assembled
video before layout and render. Reuse a verified subtitle file after checking timing,
diacritics and coverage. Never overwrite an original input.

## Episode preferences

For episodes with profile files run `python3 scripts/profile_manager.py episode SLUG` from
the toolkit root (Windows: `py -3`). Resolve pending drafts or asset errors first. Prefer
explicitly approved episode revisions over snapshot defaults. Use the approved storyboard with snapshot defaults. Respect review_images before animation and segment_review. Use the copied brand assets and approved music, and check the selected output layouts and cover choices.

## Preconditions
- `brief.md`, `script.md`, `storyboard.md`, `review.md` are all `status: approved`.
- `review.md` has `verdict` `pass` or `pass-with-notes`. If `fail` → stop and suggest fixing per the review.
- Check the approved brief, storyboard and review agree on the template per “Template selection”
  in `CLAUDE.md`. Report conflicts before producing assets or rendering. Reuse the approved selection.

## Segment approvals within Cook

When `segment_review: true`, follow [the workflow](../../../docs/workflow.md#duyệt-từng-phân-đoạn).
Before preparing assets, check image permissions separately. Respect any requirement to show the actual
images and wait for approval before animation. Start or resume the episode's `segments.md` using
[the register](templates/segments.md). Keep prior decisions and versions. Work from the first unapproved part.

- After preparing approved inputs and word timings, run the scene-building steps **one segment at a time**.
  For method C scope scene functions and the preview timeline to the current segment. Retain original scene IDs,
  word timings, local motion and SFX cues. Rebase preview offsets only. Use an isolated preview directory so
  partial builds never replace master inputs. Verify available local rendering options before promising a range.
  Method C: from the episode folder run `python3 hf/build_hf.py --only 3,4,5 --out tmp/segments/02` (adjacent scenes
  only), then from the root `python3 scripts/hf_post.py $P --segment 02 [--only 9x16]`. It writes
  `tmp/segments/02-vN-<ratio>.mp4` with captions and sound, without background music, and never overwrites an older clip.
  Builds, renders and `video_qa.py` share one lock per episode, so run them one after another.
- Before animating layered shots, show key composite stills in each affected output ratio. Use the actual
  background, masks, character, props and planned text together. Inspect the full frame at phone size and crop
  the risks for review, such as contact shadows, reflection edges, transparency and text or prop overlaps.
  Record the stills and approval for that version before animating the affected shots.
- Present a playable local draft at normal speed with the planned voice, SFX and captions. Smaller dimensions
  are fine. Start with the selected ratio (vertical first if available by default), check both requested layouts
  and show both when motion differs. Include 0.5–1 s of available adjacent action for context. If the next
  scene is unavailable, check the join with the next preview. Keep context outside the segment's core duration.
- Run `python3 -B scripts/video_qa.py check <slug> --segment NN` on the clip and `video_preview.py <slug>`, then
  send the preview page path with the clip. For a revised clip add `--compare vN` when an older film is stored.
- **STOP after each preview.** Record explicit approval of that version or revise and show it again before
  building the next segment. For a static fix, show matching before and after stills and get approval of the
  fix before rendering the segment again. For motion or timing fixes, show a short 2–4 s preview at normal
  speed around the change, including its lead-in and exit when available, before rendering the whole segment.
  Record the fix preview separately from approval of the revised segment. Reopen affected approvals, recompute
  downstream offsets for timing edits and keep unrelated approved clips. Store drafts under `tmp/segments/`.
- For a new or changed cut, record the timecode and the intended action, dialogue or SFX cue in `segments.md`.
  For inserts and replacements, check entry, exit and affected internal cuts. In the current assembled draft,
  watch roughly one second on each side at normal speed in the affected ratios, then step through adjacent
  frames if you see a jump. Compare with the previous version when one exists. Check position and scale,
  camera and motion continuity, captions and sound, and record the result.
- Only once all current versions are approved, check a continuous draft in each requested ratio without
  duplicate handles or repeated sounds. Run `video_qa.py check <slug> --stage joined` on it. **STOP for approval of the assembly and the required contact sheets**
  before final rendering. Build finals from master sources. Preserve the existing QA and final export approval.

## Step 0 — Pre-flight check (mandatory; may require stopping to ask)
1. State the **estimated duration** (from the storyboard). **> 180 seconds → ⚠️ warn and ask** whether to continue.
2. Read `method` in the storyboard and compare it with the "Production methods" table in `CLAUDE.md`:
   - **A** → continue.
   - **C** → check `node --version` ≥ 22.19 (run the OS-specific check in the setup skill). Missing → **stop and ask** before installing.
     Ready → continue, using "Method C — HyperFrames" below instead of Step 3. The first render downloads
     chrome-headless-shell once (one-time download) — say so before it runs.
   - **B / D** while ⛔ → **stop and ask**: what needs installing / which API key / estimated cost.
     Never install anything or call a paid API on your own.
3. For a series (`template:` with a `04_Templates/Formats/series-<code>.md`), follow the “Cook” section of that file first: its storyboard
   check, opening, host and fixed sounds. Report a mismatch for correction before rendering.
   Prepare the episode layers covered by the creator's plan approval using available tools. Check references,
   usage rights and credits. Only request missing decisions for items beyond that scope.
   Compare the storyboard's asset list with the files actually in `$P/assets/`. Anything else missing → list it
   precisely (file name, scene, suggested source) and **stop and ask**: will the user send it, may you
   download it (state source, license, size), or use a text card/graphic as a placeholder?
   For `template: toy-3d` run `python3 scripts/toy3d.py status`, ask before `install --yes` if it is missing, then `start <slug>`.
   Follow the Cook part of the variant section in `format-explainer.md`. It replaces copying `hf_scenes_template.py` below.
4. **Content format:** read `format:` in the storyboard and `04_Templates/Formats/format-<format>.md` —
   apply its "Production notes". Tools it needs that are missing (e.g. `matplotlib` for `data` charts) →
   **stop and ask** before installing. Factual formats: the storyboard "Nguồn" table must have no ❓ left.
5. **Music:** `BGM` = storyboard `bgm:` and `BGMVOL` = `bgm_volume:`. The file must exist and be in a CREDITS
   file. Missing, or no `bgm:` field → **stop and ask** (never pick a track yourself). `none` → no music.
   With “Thêm trên TikTok”, check both exports retain narration and intended SFX with no embedded BGM.
   Remind the creator to verify track availability, permitted use, duration and voice balance in the app.
6. Voice: follow the approved brief. Use `say -v Linh` only on macOS when compatible with the method. Method C uses edge-tts or the local VieNeu-TTS (`voice: vieneu:<name>`) for word timings. Read [voices](../../../docs/voices.md) for the choices and licences. Linh is limited to personal, non-commercial use, so warn before using it in a published video. If unavailable or incompatible, stop and ask before changing voice, installing packages or sending narration externally. See docs/installation.md for the Python environment.

## Step 1 — Prepare
```bash
mkdir -p $P/assets/{images,audio,video,refs} $P/tmp/{vo,c16,c916,qa} $P/output
```
- Record the source + license of every asset in `$P/assets/CREDITS.md`.
- **Fonts:** always from `01_Brand/Fonts/` (see the font section of `01_Brand/brand.md`), never system fonts.
  Default: file `01_Brand/Fonts/Montserrat-ExtraBold.ttf`, font name `Montserrat ExtraBold`.
- **Colors:** read `style:` from the storyboard and take every color for text cards, thumbnail and outro
  from "Phong cách màu" in `01_Brand/brand.md` (ffmpeg format `0xRRGGBB`, opacity `@0.55`). The commands
  below show `vibrant` values — swap in the chosen style's values. `pastel-dreamy` uses a light background with
  dark text (text cards, thumbnail band) — follow the table, not the examples. Subtitles stay white/black in every style.
- Shared assets — reference them in place, record path + license in the project's `CREDITS.md`:
  - Visuals: `02_Assets/` (Characters, Environments, Backgrounds, Props, Overlays)
  - Audio: `03_Audio/BackgroundMusic/`, `SoundEffects/`, `Ambience/`
  - Intro/outro: `04_Templates/Intro/`, `04_Templates/Outro/` (only if `01_Brand/brand.md` or the brief asks for them)
  - Color grade: a LUT from `04_Templates/ColorPresets/` → add `lut3d=<file>.cube` to the scene filter chain
  - Methods B/D: prompts and settings from `05_AI/`
- Per-video voice-over goes in `$P/tmp/vo/`, never in `03_Audio/VoiceOver/` (that folder holds voice samples/settings only).
- **On-screen text with `drawtext`:** write the text to a UTF-8 file and use `textfile=` — `:` `'` `,` in
  `text='…'` break the filter. In zsh write `${F}` (not `$F:…`, which zsh reads as a modifier).
- Text-card scenes (no image): make the background with ffmpeg, text in the brand font:
  ```bash
  F=01_Brand/Fonts/Montserrat-ExtraBold.ttf
  printf '%s' "Tiêu đề" > $P/tmp/s01-title.txt
  ffmpeg -y -f lavfi -i "color=c=0x1E2A38:s=1920x1080:d=1" \
    -vf "drawtext=fontfile=${F}:textfile=$P/tmp/s01-title.txt:fontcolor=white:fontsize=96:x=(w-text_w)/2:y=(h-text_h)/2" \
    -frames:v 1 $P/assets/images/s01.png
  ```
  - At 96px a 16:9 line fits about 30 characters; for longer titles reduce the size or split the line.
  - A separate 9:16 text card: `s=1080x1920`, smaller text (~72), max ~18 characters per line.

## Step 2 — Voice-over per scene
**Method C:** skip this step — `scripts/make_vo.py` does it (Method C step 1).
```bash
say -v Linh -o $P/tmp/vo/s01.aiff "Lời đọc cảnh 1"
ffmpeg -y -i $P/tmp/vo/s01.aiff -ar 48000 -ac 2 $P/tmp/vo/s01.wav
# or (if edge-tts is installed): edge-tts --voice vi-VN-HoaiMyNeural --text "…" --write-media $P/tmp/vo/s01.mp3
ffprobe -v error -show_entries format=duration -of csv=p=0 $P/tmp/vo/s01.wav   # measure duration
```
- Scene duration `D = max(storyboard duration, voice-over + 0.4s)`.
- Write `$P/tmp/scenes.json` (scene order, `text`, `vo_dur`, `dur`) — used for subtitles in step 4.
- Actual total differs from the storyboard by > 10% → mention it in the final summary.

## Step 3 — Render each scene (2 versions)
Scenes with voice use `-i <voice>.wav`; silent scenes use `-f lavfi -i anullsrc=r=48000:cl=stereo` instead.
`FO` = `D − 0.3` (fade-out start time).

**16:9 — slow zoom to center (Ken Burns):**
```bash
ffmpeg -y -loop 1 -framerate 30 -t $D -i $IMG -i $VO -filter_complex \
 "[0:v]scale=3840:2160:force_original_aspect_ratio=increase,crop=3840:2160,\
zoompan=z='min(1+0.0008*on,1.12)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s=1920x1080:fps=30,\
fade=t=in:st=0:d=0.3,fade=t=out:st=$FO:d=0.3,format=yuv420p[v];\
[1:a]apad,atrim=0:$D,aresample=48000[a]" \
 -map "[v]" -map "[a]" -t $D -c:v libx264 -preset medium -crf 20 -r 30 \
 -c:a aac -b:a 192k -ar 48000 -ac 2 $P/tmp/c16/s01.mp4
```

**9:16 — blurred background + centered image** (for landscape images; for portrait images crop like 16:9 with `2160:3840` and `s=1080x1920`):
```bash
ffmpeg -y -loop 1 -framerate 30 -t $D -i $IMG -i $VO -filter_complex \
 "[0:v]split[a][b];[a]scale=2160:3840:force_original_aspect_ratio=increase,crop=2160:3840,boxblur=40:2[bg];\
[b]scale=2160:-2[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2,\
zoompan=z='min(1+0.0008*on,1.12)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s=1080x1920:fps=30,\
fade=t=in:st=0:d=0.3,fade=t=out:st=$FO:d=0.3,format=yuv420p[v];\
[1:a]apad,atrim=0:$D,aresample=48000[a]" \
 -map "[v]" -map "[a]" -t $D -c:v libx264 -preset medium -crf 20 -r 30 \
 -c:a aac -b:a 192k -ar 48000 -ac 2 $P/tmp/c916/s01.mp4
```
- Other motions: zoom out `z='max(1.12-0.0008*on,1)'`; pan left→right: keep `z=1.1`, `x='(iw-iw/zoom)*on/($D*30)'`.
- **Charts and big-number cards** (`data`): render PNGs at 1920×1080 and 1080×1920 (a separate 9:16 layout,
  not a crop) and use them as `$IMG`; use a gentle zoom (`1.05` max) or `z=1` so numbers stay readable.

**Video clip scenes** (footage, `documentary`; method B clips too). `SS` = in-point (seconds) from the
storyboard. Original audio is dropped; to keep it as ambience, mix it in at low volume instead.
`tpad` holds the last frame if the clip is shorter than the scene. No "Minh hoạ" label on screen: name AI or
reconstructed scenes in the final report so the user can switch on the platform's AI disclosure.
```bash
# 16:9
ffmpeg -y -ss $SS -t $D -i $CLIP -i $VO -filter_complex \
 "[0:v]scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,fps=30,setsar=1,\
tpad=stop_mode=clone:stop_duration=$D,\
fade=t=in:st=0:d=0.3,fade=t=out:st=$FO:d=0.3,format=yuv420p[v];\
[1:a]apad,atrim=0:$D,aresample=48000[a]" \
 -map "[v]" -map "[a]" -t $D -c:v libx264 -preset medium -crf 20 -r 30 \
 -c:a aac -b:a 192k -ar 48000 -ac 2 $P/tmp/c16/s01.mp4
# 9:16: blurred background + centered clip
ffmpeg -y -ss $SS -t $D -i $CLIP -i $VO -filter_complex \
 "[0:v]split[a][b];[a]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,boxblur=30:2[bg];\
[b]scale=1080:-2[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2,fps=30,setsar=1,\
tpad=stop_mode=clone:stop_duration=$D,\
fade=t=in:st=0:d=0.3,fade=t=out:st=$FO:d=0.3,format=yuv420p[v];\
[1:a]apad,atrim=0:$D,aresample=48000[a]" \
 -map "[v]" -map "[a]" -t $D -c:v libx264 -preset medium -crf 20 -r 30 \
 -c:a aac -b:a 192k -ar 48000 -ac 2 $P/tmp/c916/s01.mp4
```
Vertical (portrait) clips: for 9:16 use the 16:9 command with `1080:1920` sizes instead.
- After the first scene, grab one frame and look at it before rendering the rest.
- **Contact sheet — MANDATORY STOP before Step 4:** once all scene clips exist, build
  `python3 scripts/layout_qa.py sheet $P/tmp/c16 -o $P/tmp/qa/sheet-16x9.jpg` (and `$P/tmp/c916` →
  `sheet-9x16.jpg`), check every frame against "Layout rules" in `CLAUDE.md` and fix what breaks them, then send
  both sheets to the user and **STOP until they approve the layout** (same as Method C step 5c).

## Method C — HyperFrames (replaces Step 3 and the concat in Step 4)
Follow the `hyperframes` skill (its contract, `check`, `snapshot`) and the "Method C — HyperFrames rules" in
`CLAUDE.md`. Run every CLI command through its launcher; `$HF` below means
`node "<project root>/.claude/skills/hyperframes/scripts/plugin-cli.mjs"` (absolute path), run inside the
HyperFrames project folder. If `node` is not found, follow the OS-specific setup instructions. Our storyboard is the spec: skip HyperFrames' storyline/SPEC stops.
Use the shared kit — never hand-write the HTML plumbing: `scripts/make_vo.py` (voice + word timings),
`scripts/hf_kit.py` (layers, kinetic text, rigged characters, compositions, `tmp/scenes.json`),
`scripts/hf_post.py` (render + word-timed subtitles + music + −14 LUFS). Read the docstring of `hf_kit.py` first.
1. **Voice:** `python3 scripts/make_vo.py $P` — reads every "Lời đọc" of the storyboard (the `|` marks are
   subtitle breaks, not spoken) and the frontmatter `voice:` / `voice_rate:`; writes `$P/tmp/vo/wb/sNN.{mp3,json}`.
   It re-reads only changed scenes, keeps each finished scene, and `--only N` makes one scene. After deleting or
   moving scenes keep their IDs, run it again to refresh the order, then reorder `SCENES` in `build_hf.py`. This replaces Step 2 for method C. (Edge's service sometimes drops the
   connection; the script retries. A VieNeu voice runs offline and is read again when the sound does not match the text.
   For VieNeu, `voice_rate:` changes the pace inside sentences only. Pauses at punctuation and the chosen reading stay the same.)
2. Create the two projects: `$HF init $P/hf/16x9 --skip-skills --resolution landscape` and
   `$HF init $P/hf/9x16 --skip-skills --resolution portrait` (1920×1080 / 1080×1920, 30 fps).
3. Copy `scripts/hf_scenes_template.py` to `$P/hf/build_hf.py`. Set the colors from the storyboard `style:`
   (brand.md table) in `kit.configure(theme=…)`, then write one function per scene from "Lớp & chuyển động":
   `lay` / `puppet` / `bg` for layers (`[x %, bottom %, size %]`, as in the storyboard), `kt` / `anc` for text,
   `cue(s, "từ")` for timings, GSAP in `js`; the 9:16 values via `o.pick(h, v)` (its own layout). Recurring
   characters come from `02_Assets/Characters/<name>/` with their `rig.json` (head/tail/paw + blink/mouth) — no
   re-measuring. Images are copied into the HF projects automatically from `$P/assets/images/` or `02_Assets/`;
   the build prints any that are missing → ask the user for them (never silently replace).
   Build: `(cd $P && python3 hf/build_hf.py)`. **No music and no captions in HyperFrames** — `hf_post.py` adds them.
   Extra options of the kit: `configure(tails={6: .4})` adds the storyboard's planned pause to one scene;
   `configure(stage={"script": "assets/3d/canh.js", "files": […], "data": {…}})` draws one 3D or canvas layer under
   every scene (it reads `window.__stage` and redraws on `hf-seek`); `C["sfx"] = {"file", "at", "volume"}` looks in the
   episode's `assets/audio/` first, then the shared library.
4. Images that need a cutout: `$HF remove-background <in> -o <out>.png` (local; the first run downloads a
   model — ask first). A new character worth reusing → propose adding it to `02_Assets/Characters/<name>/`
   (images + `character.md` + `rig.json`, license in `08_Licenses/CREDITS.md`).
5. `$HF check --json` until no errors; `$HF snapshot` at the middle of every scene and **look at the PNGs**
   (Vietnamese diacritics, font, safe zones).
5b. **Layout QA (mandatory, fix it yourself):** run, from the project root, for both versions
   ```bash
   python3 scripts/layout_qa.py check $P/hf/16x9 --out $P/tmp/qa/layout-16x9.json
   python3 scripts/layout_qa.py check $P/hf/9x16 --out $P/tmp/qa/layout-9x16.json
   ```
   (~1–2 min each, can run in parallel). It checks "Layout rules" in `CLAUDE.md`: characters cut by the frame
   (measured on the visible pixels, not the transparent padding), text covered by another layer, text in the
   subtitle band, 9:16 text outside the TikTok safe zone. **Errors → fix the layout and run again until exit 0.**
   Warnings → fix, or write in one line why it stays (e.g. a deliberate peek-in marked `data-layout-allow-overflow`).
   Only what you cannot fix yourself (a missing asset, a storyboard choice) goes to the user.
   When a scene explains something through movement, inspect the action before, during and after the change in both
   layouts and include these frames in the existing layout review. Check the motion at normal speed with sound
   muted, then check voice, music and effects in the output. Carry any required credits into the report.

5c. **Contact sheet — MANDATORY STOP before final rendering:**
   ```bash
   python3 scripts/layout_qa.py sheet $P/hf/16x9 -o $P/tmp/qa/sheet-16x9.jpg
   python3 scripts/layout_qa.py sheet $P/hf/9x16 -o $P/tmp/qa/sheet-9x16.jpg
   ```
   Open both sheets yourself first and check every frame against "Layout rules" (orphan words, line breaks,
   text over faces, crowded stacks — things the script cannot judge); fix and rebuild. Then send both sheets to
   the user (yellow band = subtitles, red = 9:16 app UI), list what `layout_qa` fixed and any remaining
   warnings, and **STOP: ask the user to approve the layout before the final render.** Re-renders after a
   change also go through 5b–5c (only the changed version's sheet needs re-sending).
6. **Render + post:** `python3 scripts/hf_post.py $P --render` — renders both projects to `$P/tmp/joined-*.mp4`,
   writes word-timed subtitles (`make_subs.py --words`), mixes the storyboard `bgm:` at `bgm_volume:` and
   normalizes to −14 LUFS → `$P/output/final-{16x9,9x16}.mp4` + `subtitles.srt`. This replaces Step 4 for
   method C; continue with Step 5 (self-check). After a layout-only change: rebuild, re-run 5b–5c, then
   `hf_post.py $P --render --only 9x16` (or 16x9) for the changed version.
   Caption wording only: put the new text in quotes on the scene's "Phụ đề" line, rebuild, then run the same
   command. The voice and the rendered picture are reused. Look at each changed caption in both ratios.
   For an exported episode fork it with video-version first, never edit it in place.
7. Optional: `$HF preview --background` gives a local link where the user can tweak timing visually — offer it.

## Step 4 — Concat, subtitles, music, loudness
```bash
# concat (repeat for c916)
for f in $P/tmp/c16/s*.mp4; do echo "file '$PWD/$f'"; done > $P/tmp/list-16x9.txt
ffmpeg -y -f concat -safe 0 -i $P/tmp/list-16x9.txt -c copy $P/tmp/joined-16x9.mp4

# subtitles: writes subtitles.srt + subs-16x9.ass + subs-9x16.ass
python3 scripts/make_subs.py $P/tmp/scenes.json $P/tmp "Montserrat ExtraBold"
cp $P/tmp/subtitles.srt $P/output/

# burn subtitles + mix background music (below the voice) + normalize to −14 LUFS  (repeat for 9x16)
ffmpeg -y -i $P/tmp/joined-16x9.mp4 -stream_loop -1 -i "$BGM" -filter_complex \
 "[0:v]ass=$P/tmp/subs-16x9.ass:fontsdir=01_Brand/Fonts[v];\
[1:a]volume=$BGMVOL,afade=t=out:st=$AF:d=2[m];\
[0:a][m]amix=inputs=2:duration=first:dropout_transition=0:normalize=0,\
loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[a]" \
 -map "[v]" -map "[a]" -c:v libx264 -preset medium -crf 20 -pix_fmt yuv420p -r 30 \
 -c:a aac -b:a 192k -ar 48000 -movflags +faststart $P/output/final-16x9.mp4
```
- `AF` = total duration − 2 (seconds, may be fractional) — music fades out over the last 2 seconds.
- No background music: drop the second input and the `[m]` branch, leaving `[0:a]loudnorm=…`.
- A loud effect near the start can leave the whole film quieter than −14 LUFS with this single pass. If the quality
  check reports it, measure first with `print_format=json`, then pass the `measured_*` values (`hf_post.py` already does).
- Subtitle font: the 3rd argument of `make_subs.py` is the **font name stored inside the file** (from
  `01_Brand/brand.md`), and the burn-in command must include `fontsdir=01_Brand/Fonts`. If either is missing,
  libass silently substitutes another font — always open the QA frames and check the typeface.

## Step 5 — Self-check (mandatory before reporting done)
```bash
python3 -B scripts/video_qa.py check <slug> --stage final     # method C: add --layout
python3 -B scripts/video_preview.py <slug>
ffmpeg -y -ss 1.5 -i $P/output/final-16x9.mp4 -frames:v 1 $P/tmp/qa/16x9-001.png
```
- The check covers **both versions**: size, fps, codec, loudness, voice timing, subtitles, layout and assets.
  Fix every Fail, fix or explain each Warning, and run Step 6 before the last check so the covers are included.
- Grab frames at 1.5 seconds, mid-way through 3–5 scenes and in the last
  scene; **open and look at them**: correct Vietnamese diacritics, subtitles not clipped/overlapping, no
  text in the bottom ~20% of the 9:16 version, images not stretched.
- Burned-in subtitles must not overlap on-screen text (the layout gate kept the subtitle band clear — check it held).
- Fix anything wrong and re-render that part before reporting to the user.

## Step 6 — Thumbnail + vertical cover
Use the "Thumbnail" section of the storyboard (key image + 2–5 word title). Write the title to a file
(one line per row of text; `drawtext` keeps the line breaks):
```bash
F=01_Brand/Fonts/Montserrat-ExtraBold.ttf
printf '%s' "Tiêu đề thumbnail" > $P/tmp/thumb-title.txt

# YouTube 1280×720: dark band in the lower part, title on it
ffmpeg -y -i $KEY_IMG -vf "scale=1280:720:force_original_aspect_ratio=increase,crop=1280:720,\
drawbox=x=0:y=ih*0.58:w=iw:h=ih*0.42:color=black@0.45:t=fill,\
drawtext=fontfile=${F}:textfile=$P/tmp/thumb-title.txt:fontcolor=white:fontsize=88:borderw=6:bordercolor=black:x=(w-text_w)/2:y=h*0.66" \
 -frames:v 1 -q:v 2 $P/output/thumbnail-16x9.jpg

# 9:16 cover 1080×1920: blurred background + centered image, title in the upper area (outside covered zones)
ffmpeg -y -i $KEY_IMG -vf "split[a][b];[a]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,boxblur=30:2[bg];\
[b]scale=1080:-2[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2,\
drawtext=fontfile=${F}:textfile=$P/tmp/thumb-title.txt:fontcolor=white:fontsize=72:borderw=6:bordercolor=black:x=(w-text_w)/2:y=h*0.20" \
 -frames:v 1 -q:v 2 $P/output/cover-9x16.jpg
```
- Sizes that fit: 16:9 at 88px ≈ 22 characters per line; cover at 72px ≈ 18 characters per line — longer titles go on 2 lines.
- Colors above are neutral placeholders: replace `black@0.45` with the style's band color, `white` with its
  thumbnail text color and `bordercolor=black` with its outline color (e.g. `vibrant`: `0x1E2A38@0.55`, `0xFFF8EC`, `0x1E2A38`; `pastel-dreamy`: `0xFFF9F4@0.8`, `0x4A4063`, `0xFFF9F4`).
- A layout in `04_Templates/Thumbnails/` (e.g. a frame PNG with transparency) can be overlaid instead of the dark band.
- Open both images and check: title readable, diacritics correct, nothing touching the edges.

## Step 7 — STOP AND REPORT
Summarize in chat (in Vietnamese):
- Paths to `output/final-16x9.mp4`, `output/final-9x16.mp4`, `output/subtitles.srt`,
  `output/thumbnail-16x9.jpg`, `output/cover-9x16.jpg` (send the files to the user if your tools allow)
- `tmp/qa/preview.html`, to watch both versions side by side
- Actual vs estimated duration; the quality verdict, remaining warnings, accepted findings and unchecked items
- What the user still has to watch and listen to, with timecodes from the report
- Anything that differs from the storyboard (placeholder assets, lengthened scenes…)

Final question: approve the video, change which scenes, or run `video-review` in `output` mode for a deeper check.

## Step 8 — After the user approves: export
Copy (do not move) the approved files into `07_Exports/`:
```bash
cp $P/output/final-9x16.mp4     07_Exports/Vertical_9x16/<slug>_9x16.mp4
cp $P/output/cover-9x16.jpg     07_Exports/Vertical_9x16/<slug>_cover.jpg
cp $P/output/final-16x9.mp4     07_Exports/Horizontal_16x9/<slug>_16x9.mp4
cp $P/output/thumbnail-16x9.jpg 07_Exports/Horizontal_16x9/<slug>_thumbnail.jpg
cp $P/output/subtitles.srt      07_Exports/Horizontal_16x9/<slug>.srt
```
An export with the same name already exists → ask before overwriting (or add `_v2`).
Then set `status: exported` + date in the frontmatter of `storyboard.md`.

## After each project
- Commands rewritten several times (scene render, concat, music mix…) → propose moving them into a
  script in `scripts/` so future projects can reuse them.
- Reusable results → propose saving them to the shared library: a new character sheet to
  `02_Assets/Characters/<name>/`, good prompts to `05_AI/Prompts/`, a thumbnail layout to
  `04_Templates/Thumbnails/` (record licenses in `08_Licenses/CREDITS.md`).
- Ask the user before creating any of these.
