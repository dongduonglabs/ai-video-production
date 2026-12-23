# Style: Cinematic Teal & Orange

- **Code:** `teal-orange`
- **Palette:** "Phong cách màu" in `01_Brand/brand.md` · swatches `01_Brand/ColorPalette/palette-teal-orange.png`
- **Fits:** moving or dramatic stories, adventure, sunset/night scenes, "special" episodes that need a cinematic feel
- **Does not fit:** upbeat content, kids, quick tips → `vibrant`; gentle, cute → `pastel-dreamy`

## Master style prompt (original, from the user)
```text
Cinematic teal and orange color grading,
deep teal shadows, warm orange highlights,
rich golden lighting, complementary color contrast,
cinematic depth, soft volumetric lighting,
natural saturation, atmospheric perspective,
high-end stylized 3D animation,
consistent cinematic color palette.
```

## Negative prompt (original, from the user)
```text
Oversaturated colors, crushed blacks, excessive orange tint,
harsh contrast, muddy shadows, unnatural character colors,
inconsistent lighting, color flickering.
```

## Added negative (always append)
Common failures when AI draws animals and frames:
```text
deformed paws, extra limbs, extra tails, distorted face, asymmetric eyes,
blurry, low resolution, jpeg artifacts,
text, watermark, logo, signature, cropped subject.
```

## Caveats for this style
- The orange grade easily **shifts fur colors** (a white cat turns orange, a black dog loses detail). Always keep
  the fur description from `character.md` unchanged and check the first image before generating in bulk.
- Deep teal shadows: on-screen text uses the light color `#FFF4E6` with a dark outline.

## Building the full prompt
Order: **character → scene → composition → style**. The style goes last so it doesn't override the character description.
```text
[CHARACTER]   fixed description from 02_Assets/Characters/<name>/character.md
[SCENE]       action + setting + emotion of this scene (from the storyboard)
[COMPOSITION] 16:9 cinematic wide shot, low angle  |  9:16 vertical, subject centered, headroom for text
[STYLE]       master style prompt above
NEGATIVE:     original negative + added negative
```

## Tool notes
- Tools with a separate negative field (Kling, Stable Diffusion/ComfyUI…): paste NEGATIVE there.
- Midjourney: append `--no` + the negative keywords (comma-separated).
- Tools without negative prompts: append one sentence `Avoid: …` to the main prompt.
- Real photos (method A, no AI): prompts have no effect — a teal & orange look needs a LUT in
  `04_Templates/ColorPresets/` (none yet).
- Record the model, seed and parameters that worked in `05_AI/ModelSettings/`.
