# Format: Explainer

- **Code:** `explainer`
- **Fits:** explaining a concept or how something works — "Lãi kép là gì?", "Vì sao bầu trời màu xanh?", tips and how-tos
- **Characters:** **optional** — a mascot can host (intro, asking the question, outro) but the concept is the star

## Structure
1. **Hook (0–3 s):** the question or a surprising fact
2. **Why it matters:** one sentence on why the viewer should care
3. **Explanation:** 3–5 steps, one idea per step
4. **Example / analogy:** something from everyday life
5. **Recap:** the idea in one sentence
6. **CTA**

Scenes 4–7 s (viewers need time to read diagrams).

## Visual language
- Diagrams, labeled illustrations, icons, simple animations of the process.
- On every explanation scene: **one key term or phrase on screen** (≤ 6 words), in the brand font and style colors.
- Analogies get their own illustrated scene.

## Production methods
- **A** — images + text cards + diagrams (ready now).
- **D** — AI illustrations for things hard to find as stock.
- **C** (HyperFrames, ready) — animated diagrams, kinetic text, layered scenes.

## Recommended color styles
`vibrant` (light topics, kids) · `pastel-dreamy` (gentle, lifestyle) · `teal-orange` (serious or dramatic topics)

## Resources checklist
- [ ] Icons / props for key concepts (`02_Assets/Props/`, transparent PNG)
- [ ] Diagram or illustration per explanation step
- [ ] Sources for every factual claim (recorded in the storyboard "Nguồn" section)
- [ ] Mascot `character.md` (only if a host is used)
- [ ] Calm or upbeat background music

## Research and brief (video-brainstorm)
- Offer one question the viewer can answer after watching, the audience’s starting knowledge, a familiar example and the condition or exception that cannot be omitted. Recommend which sourced ideas to keep, cut or leave as backups.

## Planning rules (video-plan)
- Show what the viewer sees before and after each step. Identify the changing layer, arrow or label and the cause it represents. Mark the key composite stills and the reveal cue in the storyboard.
- One idea per scene; each step builds on the previous one.
- Explain every technical term the first time it appears, in plain Vietnamese.
- List each factual claim with its source in the storyboard "Nguồn" section.

## Review checks (video-review)
- Trace the cause and effect against the source and test whether the visual order makes sense without narration. When reviewing a rendered cut, check that each arrow leads to the correct state and that labels stay visible long enough to read.
- Accurate: every claim has a reputable source; nothing oversimplified to the point of being wrong.
- Can a viewer with no background follow it? Jargon explained?
- Key-term text readable within the scene time, inside the 9:16 safe zone.

## Production notes (video-cook)
- Key-term text: `drawtext` with `textfile=` on the scene image or a text card, style colors from `01_Brand/brand.md`.
- AI illustrations of real things must not be presented as real photos.
- Show composite stills just before and after the key change with the labels and subtitle band in place. Test the reveal in a short playable preview; review the same transition muted before segment approval.

## Variant: 3D toy blocks (`template: toy-3d`, short code `3d`)
Vietnamese name in menus: **3D khối đồ chơi**. One 3D model made of colored blocks runs through the whole film while the
camera moves around it, cuts it open and tests it. Fits "why does it stand / float / turn" questions about structures,
machines, water and the ground. Do not propose it for abstract ideas, people's stories or anything that needs real footage.

Write `template: toy-3d`, `format: explainer`, `method: C` and `visual_mode: toy-3d` in brief, storyboard and review. Color
style, music, voice and segment review remain separate choices. All rules above still apply, plus these.

**Needs:** Node.js as for every method C film, and three.js (MIT, about 0.7 MB). `python3 scripts/toy3d.py status` tells
whether it is there. `install` shows the source and size, `install --yes` downloads it. Ask once before the download.

**Planning**
- One question, one model. Design the model once with named parts, then reuse it in every scene so each step changes the same object.
- Every scene line states what moves or changes, the camera move and the frame for 16:9 and 9:16 separately. Start each
  scene from the last camera position of the previous one, unless the cut is deliberate.
- Show a wrong idea failing before the right one works (remove a part, break a pier, tilt a hull). Effects carry the reason.
- Coral `#FF6F61` is reserved for forces, directions and the part being explained. No other object uses it.
- On screen: one title of up to 5 words, plus at most two labels, each tied to a point of the model with a leader line.
- Real sizes, dates and names come from "Nguồn". List what the model simplifies in the storyboard, not on screen.
- Draw your own model. A reference video or photo guides the topic and the proportions, never the design or the shots.
- Plan one sound per impact and record its source. Give a big impact its own beat without narration on top.

**Review**
- Muted, the picture alone must still answer the question. Arrows point the way the real force acts.
- Each scene names its change, camera and both frames. The model has the same parts, colors and proportions throughout.
- Nothing in the plan needs a photo of a real person, a logo or a copied design.

**Cook**
1. `python3 scripts/toy3d.py start SLUG` copies the 3D stage, a working example and `hf/build_hf.py` into the episode. Existing files stay.
2. Replace the model and scenes in `assets/3d/canh.js`, and the titles and labels in `hf/build_hf.py`. Leave
   `assets/3d/toy-stage.js` unchanged. [The example](../3D/vi-du/) has a two-scene storyboard with matching code.
3. Everything is computed from the scene time `t`. No `Math.random`, `Date` or values carried from one frame to the next,
   because frames are drawn out of order. Use `rnd()` while building the model and `jit(k)` inside scenes.
4. Time actions with `cue("01", "từ")` so they follow the voice. Build the voice first.
5. Use `stage(samples=4)` for drafts and `stage(samples=24)` for the clips sent for approval and the final. In 9:16 keep text
   between 120–888 px across and 288–1248 px down.
6. Show stills of both ratios for approval, then one moving segment at a time, as for any other film.
7. `layout_qa.py` cannot see inside the 3D picture. Look at the stills yourself: cropped model, title over the model, label
   over an arrow, washed-out colors under water, parts passing through each other.
