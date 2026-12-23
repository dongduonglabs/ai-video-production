# Format: Story

- **Code:** `story`
- **Fits:** narrative videos with characters — pet stories (Dog and Cat), fables, slice-of-life, comedy sketches
- **Characters:** **required** — every main character needs a `character.md` + reference images in
  `02_Assets/Characters/<name>/` or `02_Assets/Characters/_personal/<name>/`. None yet → propose the look and follow
  [the character guide](../../docs/characters.md) before planning scenes. Never invent an existing character

## Structure
1. **Hook (0–3 s):** a conflict, a funny moment or a question ("Chó và mèo có thật sự là kẻ thù?")
2. **Setup:** who, where, what they want
3. **Rising action:** 2–3 beats that build the problem
4. **Turn:** the surprise / climax
5. **Resolution:** how it ends, the feeling or lesson
6. **CTA:** follow for the next episode

Scenes 3–6 s. One clear action or emotion per scene.

## Visual language
- Characters in environments; close-ups for emotions, wide shots for context.
- Same character look in every scene (fur colors, marks, accessories from `character.md`).
- Little on-screen text — let pictures and voice tell the story.

## Production methods
- **D** (AI images + motion) — default.
- **B** (AI video clips) — when real motion matters (running, jumping).
- **A** — only with the user's own photos/videos of real pets.

## Recommended color styles
`vibrant` (comedy, playful) · `pastel-dreamy` (gentle, heartwarming) · `teal-orange` (drama, adventure)

## Resources checklist
- [ ] `character.md` + front/side refs + expressions for each main character
- [ ] Environments / backgrounds matching the chosen color style (`02_Assets/Environments/`)
- [ ] Background music matching the mood (`03_Audio/BackgroundMusic/`)
- [ ] Character SFX (bark, meow, purr…) and comedic SFX (`03_Audio/SoundEffects/`)
- [ ] AI image/video tool chosen + settings in `05_AI/ModelSettings/` (methods B/D)

## Research and brief (video-brainstorm)
- Offer the character’s goal, obstacle, choice and intended ending emotion. Propose directions with distinct story beats. Identify which character references are approved and which need review.

## Planning rules (video-plan)
- For each segment record where the characters and key props are at entry and exit, who is looking or speaking, and the action that sets up or pays off the turn. Mark shots that need a motion preview.
- Every scene lists **which characters appear and their expression/action**.
- Copy each character's fixed prompt block into every AI prompt (see the style file's prompt order).
- Keep a clear emotional arc; note the intended emotion per scene.

## Review checks (video-review)
- Walk through setup, choice, consequence and payoff. Verify prop ownership, gaze, screen direction and physical contact across cuts. In rendered previews, check that the action and emotional change remain readable on a phone with the sound off.
- Characters consistent across scenes (looks, fur colors, accessories, personality).
- Emotional arc works; the turn lands; ending is satisfying.
- No copyrighted characters or recognizable real people.

## Production notes (video-cook)
- Generate **one image per character first** and check it against `character.md` before generating the rest.
- Save prompts/seeds that worked to `05_AI/Prompts/` / `05_AI/ModelSettings/`.
- For recurring characters, compare the composite with the approved model and show stills at key poses or prop handoffs. Preview any revised movement with its lead-in and exit. Check continuity across the actual cut in the assembled draft.
