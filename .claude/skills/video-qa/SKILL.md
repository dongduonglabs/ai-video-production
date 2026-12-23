---
name: video-qa
description: Check the technical quality of a segment, assembled preview or finished video, and open a local preview page with both ratios or an older version side by side. Use for “kiểm tra chất lượng”, “xem trước video”, “so sánh trước và sau”, “video có lỗi gì”, “kiểm tra âm thanh”, “kiểm tra phụ đề”, or “video-qa”.
---

# Check quality and preview

Answer in Vietnamese. Read CLAUDE.md and [the quality guide](../../../docs/quality-check.md).
Run both scripts from the toolkit root (Windows: py -3 -B). They read the episode and write only under
its tmp/ folder. They never render, repair, approve or export.

- python3 -B scripts/video_qa.py check SLUG measures the final films, or the assembled preview when no
  final exists. Use --stage joined or --stage final to choose, --segment NN for one clip.
- Method C needs --layout once per HTML build. It takes one to two minutes for each ratio.
- python3 -B scripts/video_preview.py SLUG writes tmp/qa/preview.html. Give the user that path to open
  in a browser. Rebuild it after every check or render. Add --compare vN for an older version.
- Report every Fail and Warning with its place, effect and fix. List what was not checked. Then list the
  items for eyes and ears with their timecodes. PASS covers measured items only. Never say that voice,
  characters, motion or meaning passed because the script passed.
- Fix technical faults inside the approved scope yourself and check again. Unchanged media is not
  decoded again. A change to content, timing or an approved file follows the normal approval steps.
- A remaining Fail stops the handoff. Explain it and let the user decide: fix it, or keep it for a stated
  reason. Only after that answer run accept SLUG KEY --reason "their reason". It ends when the file changes.
- After the user says they watched the current version, run seen SLUG. The next list then names only
  scenes whose inputs changed, together with their joins. Still watch the assembled film once.
- An old report says so. Run check again before relying on it. A result is not an approval, an export
  permission or a licence clearance.
- --compare copies older films into tmp/qa/preview. A light version may hold no film. Say so and offer
  the comparison of documents from video-version.
- Thresholds are starting points. When a warning is intended, explain it briefly instead of hiding it.
