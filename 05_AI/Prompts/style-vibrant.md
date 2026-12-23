# Style: Vibrant Animation

- **Code:** `vibrant`
- **Palette:** "Phong cách màu" in `01_Brand/brand.md` · swatches `01_Brand/ColorPalette/palette-vibrant.png`
- **Fits:** cheerful, family, kids, playful pets, light tips/knowledge
- **Does not fit:** sad, dramatic or serious content → `teal-orange`; gentle, healing → `pastel-dreamy`

## Master style prompt (original, from the user)
```text
Vibrant stylized 3D animation,
rich and harmonious color palette,
bright golden yellow, vivid sky blue,
emerald green and playful coral accents,
soft global illumination, colorful environments,
expressive characters, soft shadows,
polished animated feature film aesthetic,
balanced saturation, cheerful atmosphere,
consistent character colors.
```

## Negative prompt (original, from the user)
```text
Dull colors, washed-out lighting, muddy textures,
excessive neon saturation, harsh shadows,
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

## Building the full prompt
Order: **character → scene → composition → style**. The style goes last so it doesn't override the character description.
```text
[CHARACTER]   fixed description from 02_Assets/Characters/<name>/character.md
[SCENE]       action + setting + emotion of this scene (from the storyboard)
[COMPOSITION] 16:9 wide shot, eye level  |  9:16 vertical, subject centered, headroom for text
[STYLE]       master style prompt above
NEGATIVE:     original negative + added negative
```

## Tool notes
- Tools with a separate negative field (Kling, Stable Diffusion/ComfyUI…): paste NEGATIVE there.
- Midjourney: append `--no` + the negative keywords (comma-separated).
- Tools without negative prompts: append one sentence `Avoid: …` to the main prompt.
- Record the model, seed and parameters that worked in `05_AI/ModelSettings/` so characters come out the same next time.
