# Vendored HyperFrames skills

Copied from https://github.com/heygen-com/hyperframes (Apache 2.0, license: `08_Licenses/hyperframes-LICENSE-Apache-2.0.txt`).

- Release: **0.10.46** (tag `v0.10.46`, commit `3eaf9df9fe76660a16ca1715b683817d8ee8c83e`), copied 2026-12-18.
  Chosen because it is the newest CLI published on npm (GitHub main was 0.10.49, not yet on npm), so skills and CLI match.
- Skills: `hyperframes`, `hyperframes-cli`, `media-use`, `hyperframes-registry` (not copied: style-sampling,
  reverse-any-video — Pro/paid; figma, slideshow, remotion-to-hyperframes, community — not needed)
- Local change: only the `description:` line of each SKILL.md was scoped to this project's method C
  (see "Production methods" in `CLAUDE.md`). Everything else is upstream, unchanged.
- CLI version is pinned by `HYPERFRAMES_STANDALONE_CLI_VERSION` in `.claude/settings.json`; telemetry is off
  (`HYPERFRAMES_NO_TELEMETRY=1`, `DO_NOT_TRACK=1`).
- Updating: copy a newer release's folders over these, re-apply the description scoping, bump the pinned
  version in `.claude/settings.json` and this file. Ask the user first.
