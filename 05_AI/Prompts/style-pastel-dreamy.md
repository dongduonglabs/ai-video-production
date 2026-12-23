# Style: Pastel Dreamy

- **Code:** `pastel-dreamy`
- **Palette:** "Phong cách màu" in `01_Brand/brand.md` · swatches `01_Brand/ColorPalette/palette-pastel-dreamy.png`
- **Fits:** gentle, warm, cute, healing, storybook/fairy-tale storytelling, friendship, relaxing/bedtime videos
- **Does not fit:** energetic content, fast comedy → `vibrant`; dramatic, strong emotions → `teal-orange`

## Master style prompt (drafted by Claude — the user may refine it)
```text
Soft pastel dreamy stylized 3D animation,
gentle pastel color palette,
blush pink, lavender, mint green, baby blue and butter yellow,
soft diffused lighting, airy and light atmosphere,
subtle glow, gentle bloom, light haze,
rounded soft shapes, cozy whimsical environments,
low contrast, smooth gradients,
cute expressive characters, consistent character colors,
storybook-like, calm and heartwarming mood.
```

## Negative prompt (drafted by Claude — the user may refine it)
```text
Dark or gloomy lighting, harsh shadows, high contrast,
oversaturated or neon colors, muddy gray tones,
overexposed white areas, excessive bloom, washed-out details,
photorealistic appearance, inconsistent character colors,
color flickering.
```

## Added negative (always append)
Common failures when AI draws animals and frames:
```text
deformed paws, extra limbs, extra tails, distorted face, asymmetric eyes,
blurry, low resolution, jpeg artifacts,
text, watermark, logo, signature, cropped subject.
```

## Caveats for this style
- Pastel tones easily **wash out fur colors** (a black cat turns gray, a golden dog turns cream), and light-colored
  characters **blend into the background**. Keep the fur description from `character.md` unchanged; add
  `soft rim light around the character` if needed to separate it from the background. Check the first image
  before generating in bulk.
- Light backgrounds: on-screen text uses **dark text** `#4A4063` on cream — the opposite of the other styles.

## Building the full prompt
Order: **character → scene → composition → style**. The style goes last so it doesn't override the character description.
```text
[CHARACTER]   fixed description from 02_Assets/Characters/<name>/character.md
[SCENE]       action + setting + emotion of this scene (from the storyboard)
[COMPOSITION] 16:9 soft wide shot, eye level  |  9:16 vertical, subject centered, headroom for text
[STYLE]       master style prompt above
NEGATIVE:     negative prompt + added negative
```

## Tool notes
- Tools with a separate negative field (Kling, Stable Diffusion/ComfyUI…): paste NEGATIVE there.
- Midjourney: append `--no` + the negative keywords (comma-separated).
- Tools without negative prompts: append one sentence `Avoid: …` to the main prompt.
- Real photos (method A, no AI): prompts have no effect — a pastel look needs a LUT in
  `04_Templates/ColorPresets/` (none yet).
- Record the model, seed and parameters that worked in `05_AI/ModelSettings/`.
