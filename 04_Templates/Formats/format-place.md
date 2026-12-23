# Format: Place (Địa danh)

- **Code:** `place`
- **Fits** one Vietnamese destination or two stops that answer the same question. If they need separate
  stories, recommend two episodes. A location name is enough to start.
- **Host:** none by default. A mascot from `02_Assets/Characters/` is optional, placed with `hf_kit.puppet()`.
- **Series:** a file `series-<code>.md` in this folder may build on this format with its own host and opening. It applies only when
  the brief has that `template:`. Never turn a place film into a series episode, or the other way round, unasked.

## Research and brief (video-brainstorm)

- Start with the destination, even if there are no photos. Collect what makes the place worth the trip, how to get there, the best
  time, food and a caution. Prices, opening hours and schedules are time-sensitive. Pitch 2–3 questions that the film answers.
- Give each claim an ID, source, retrieval date, keep / optional / drop recommendation and reason. Separate documented facts,
  oral traditions and interpretations. Flag uncertainty before scripting.
- If there are two stops, research each one separately and label them separately after arrival. Do not present a regional
  coordinate as the exact site or imply a physical connection between distinct locations.
- Propose a plan for missing pictures and a music shortlist. Keep references and usable assets separate.

## Structure (45–90 s)
1. **Hook (~3–5 s)** A question or a surprising fact over the strongest picture of the place. Without a picture, start with scene 2.
2. **Where it is (5.5–6 s)** `map_journey()`: whole country, route, zoom, name. The voice names the destination.
3. **Two to four stops or reasons (~30–60 s)** One picture and one checked detail each. Use `timeline()` for history.
4. **Answer and close (~5–8 s)** Answer the hook, give one practical tip and the CTA.

Aim for 4–8 s per shot. Keep one meaningful change per shot. Avoid padding a short story.

## Visual language
- One strong picture per stop, with a slow camera move or a few layers. Add a short keyword, an arrow or a clear label when needed.
  Do not cover the subject or duplicate the full subtitles.
- To explain how something works or changed, show the change itself with a cutaway, route trace or side-by-side view. Only
  describe connections supported by research.
- The assistant can find references, design diagrams and prepare prompts. Check architecture, geography and
  period against credible images. Use approved AI layers, creator-supplied photos or licensed assets.
- No on-screen "Minh hoạ" label. Never present an illustration as a real photo. Never draw real historical figures'
  faces; use objects, buildings, silhouettes.
- Timeline: year + ≤ 2 short lines per milestone (`timeline()` warns when a text is too long).

## Production methods
- **C** (HyperFrames, default) — `scripts/hf_map.py` for the map scene and `timeline()`.
- **A** — when full-frame photos are enough. The map is then a frame captured from the map scene below, never a map from the web.

## Recommended color styles
`vibrant` (cheerful travel, kids) · `teal-orange` (history, cinematic, special episodes) · `pastel-dreamy` (gentle, healing travel)

Map colors per style — pass to `configure_map(...)` in `build_hf.py`:

| Key | `vibrant` | `teal-orange` | `pastel-dreamy` |
|---|---|---|---|
| `sea` | `#BFE3F2` | `#0F4C5C` | `#AFCBEA` |
| `land` | `#EFE7DA` | `#1F3A40` | `#FFF9F4` |
| `border` | `#FFFFFF` | `#0B1A20` | `#C9B6E4` |
| `vn` | `#FFC83D` | `#F28C28` | `#F7C6D9` |
| `coast` | `#C9971F` | `#FFB347` | `#D9668F` |
| `route`, `pin` | `#FF6F61` | `#FFB347` | `#D9668F` |
| `label` | `#1E2A38` | `#FFF4E6` | `#4A4063` |
| `sea_label` | `#2B5F7A` | `#FFF4E6` | `#4A4063` |

## Resources checklist
- [ ] `research.md` (approved): the hook and the answer, a source for each stop — official sources first
      (provincial portals, museums, heritage agencies, reputable press); dates checked by ≥ 2 sources
- [ ] Destination in `02_Assets/Maps/vietnam/places.json` (add it, with coordinates checked, if missing)
- [ ] One picture per stop with its rights, producer, filename and status
- [ ] Chosen instrumental track, credits and local path, or `bgm: none` for no music or music added
      on TikTok at posting time. Record the choice in the brief and storyboard.

## Planning rules (video-plan)
- Map scene: write the start, the destination ID, the vehicle and the voice-over line it plays under. The destination name is
  said or shown just after the zoom. No title (`kt`) over the map before the zoom — the map labels are the text.
- Timeline scene: each milestone = year + ≤ 2 lines (16:9 ≈ 28 characters, 9:16 ≈ 23 characters per line; write
  `<br>` yourself), and the voice-over says them in the same order (cue each from `cue()`).
- List exact filenames for missing pictures. Offer a single batch for creator approval with source, usage terms and cost.
  Only references go to `assets/refs/`. Finished artwork goes to `assets/images/`.
- Every fact comes from `research.md`; disputed dates → neutral wording ("theo …").
- Storyboard lists which scenes are illustrations.

## Review checks (video-review)
- Hook is a fact / question, not a greeting, and it is answered using approved facts. Map journey ≤ 6 s.
- Each picture shows the named place. Check its source, rights and legibility in both ratios. Flag an invented geographic
  connection, a misleading scale or switched labels.
- Map shows Hoàng Sa and Trường Sa as Vietnamese and "Biển Đông" (whole-country frame) — **missing → `fail`**.
- History milestones sourced and in order; no real people's faces drawn.
- Without a series in the brief, a numbered stamp, a series host or its frontmatter fields → `fail`.

## Production notes (video-cook)
- Map scene (C): `return map_journey(o, "s02", "<id>")`. It starts from Hà Nội or TP.HCM, whichever is nearer. Pass `frm=` for
  another start. It drives under 300 km, flies further or to an island, and only pins and zooms when the destination is the
  start. `C["km"]` is a straight line, never show it as a road distance. The name lands at about 4.2 s, so keep the scene ≥ 5.5 s.
  A scene lasts as long as its narration. When that is shorter, the build warns and gives the pause to add with
  `kit.configure(tails={2: 1.3})`. For a short route `travel=1.6` makes the name land about one second earlier.
  Colors come from `hf_map.configure_map(**preset)`.
- Import `timeline` from `hf_map` for the history scene. `timeline(o, "s05", items, times)` → `(html, js)`; put the scene title
  with `kt()` above it.
- Compose pictures with `bg()`, `lay()`, SVG and GSAP. Use `cue()` or local seconds for each change. Adapt the camera and label
  positions for each aspect ratio.
