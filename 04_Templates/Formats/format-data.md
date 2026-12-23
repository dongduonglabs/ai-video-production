# Format: Data

- **Code:** `data`
- **Fits:** numbers-driven videos — financial analysis, markets, economy, statistics, rankings, comparisons
- **Characters:** **optional** — a mascot may host the intro/outro only; charts are the star

## Structure
1. **Hook (0–3 s):** one striking number ("Giá vàng tăng 30% trong 1 năm")
2. **Context:** what the data is, period, source
3. **Key data points:** 2–4, each with its own chart
4. **Interpretation:** what it means, causes, caveats — facts and clearly marked opinion kept apart
5. **Takeaway:** one sentence
6. **Disclaimer** (finance) → **CTA**

Charts stay on screen ≥ 5 s.

## Visual language
- Line charts (trends), bar charts (comparisons), big-number cards, simple comparison tables.
- Every chart shows **"Nguồn: <source>, cập nhật <dd/mm/yyyy>"** in small text at the bottom.
- Brand font (Montserrat), colors from the chosen style's palette; highlight the key value with the accent color.
- Vietnamese number format: thousands `.` and decimals `,` (1.234,5); units always shown (đồng, tỷ đồng, USD, %).
- Bar charts start at 0; no truncated axes that exaggerate changes.
- 9:16: one chart per screen, simplified (fewer labels, larger text).

## Production methods
- **A** + charts rendered by code (default): Python `matplotlib` — **not installed yet; ask the user before
  `pip3 install matplotlib`**. Render each chart as PNG at 1920×1080 and 1080×1920, then use it as a scene image.
- **C** (HyperFrames, ready) — animated charts (registry chart blocks, no matplotlib needed).
- Without matplotlib: big-number cards and simple text tables made with `drawtext` only.

## Recommended color styles
None of the current styles is made for charts (all are 3D-animation looks). Use the chosen style's **palette
only** for charts: `teal-orange` (serious finance), `vibrant` (light statistics). A future `clean-infographic`
style would fit best.

## Resources checklist
- [ ] **Data source** for every number (official statistics, central bank, exchange, company reports…), with date
- [ ] Raw data saved in the project (`assets/data/*.csv`) so charts can be re-rendered
- [ ] Chart tool available (HyperFrames for method C, or matplotlib for method A)
- [ ] Icons for categories (currency, gold, stocks…) in `02_Assets/Props/`
- [ ] Neutral, unobtrusive background music

## Research and brief (video-brainstorm)
- Offer the comparison question, metric, period and groups with comparable definitions. Show the source and any gap that may change the conclusion. Recommend the comparisons to keep and explain why.

## Planning rules (video-plan)
- Show a sample chart using the actual values. Record any formula, denominator, rounding, baseline and period, plus the order and cue for labels or highlights.
- Storyboard "Nguồn" section: every number → source link + date retrieved. **Never invent or estimate numbers**;
  if a number cannot be sourced, mark it ❓ and ask the user.
- Separate facts ("Theo X, …") from interpretation ("Điều này có thể cho thấy …").
- **Finance:** educational information only — no buy/sell calls on specific assets, no price predictions
  stated as fact, no personalized advice. Include the disclaimer as on-screen text and in the voice-over at
  the end: **"Nội dung chỉ mang tính thông tin, không phải lời khuyên đầu tư."**
- Data has a date: mention the period in the voice-over so the video does not mislead when watched later.

## Review checks (video-review)
- Trace displayed and spoken values back to the source and recalculate derived values. Check that the denominator, units and period are comparable, and that animation preserves the meaning of the scale. In output review, inspect labels and values before, during and after the reveal.
- Recompute/recheck every number against its source; dates and units correct.
- Charts honest: bar axes from 0, consistent scales, no cherry-picked periods without saying so.
- Finance: disclaimer present (screen + voice), no investment recommendations, opinions marked as opinions.
- Source label visible on every chart, inside the 9:16 safe zone.

## Production notes (video-cook)
- Save raw data to `$P/assets/data/` and the chart script to `$P/tmp/charts.py`; render PNGs to `$P/assets/images/`.
- matplotlib: load the brand font with `matplotlib.font_manager.FontProperties(fname="01_Brand/Fonts/Montserrat-ExtraBold.ttf")`,
  colors from the style palette, transparent or palette background, Vietnamese labels.
- Chart scenes: use a gentle zoom (`z` up to 1.05) or none, so numbers stay readable.
- Show the complete chart at phone size with the axis, legend, source and subtitle band. Preview the number or highlight change around the narration cue. Check the transition between charts and keep the applicable scales and category colors consistent.
