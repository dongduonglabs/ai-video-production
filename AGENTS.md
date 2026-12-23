# Codex · Project Video

For video production in this repository, use the shared workflow in `CLAUDE.md`.
For first use, `$setup` is a regular entry in `.agents/skills/setup/` that reads `.claude/skills/setup/SKILL.md` before links exist.
The other project skills under `.agents/skills/` link to the original folders in `.claude/skills/`.
Edit the original files once. Resolve episode paths from the repository root, including when
the working directory is a folder with spaces.

- Use video-assets to search the library, check use and licences, or add a shared asset.
- Use video-qa to check quality, preview both ratios or compare an older version on screen.
- Use video-version to save, compare, restore or fork episode versions.
- Use video-reuse for production change analysis, technical checks and reuse reports.
- Use video-workflow for production workflow preferences, comparisons or changes.
- For progress, history or checks use video-status. For pauses and resuming use video-resume.
  Follow the episode checkpoints in CLAUDE.md during production.
- For template selection or a new episode, follow `video-brainstorm` step 0. A request for
  instructions or an example does not start an episode. Resume existing work from the approved
  files in `06_Projects/<slug>/`. The next stages are `video-plan`, `video-review` and `video-cook`.
- When adding a template, follow [the shared documentation checklist](docs/adding-templates.md).
- In Codex, use the available web search and page reader for the shared research instructions.
  Use the current app's questions or chat for decisions. Use the available image tool for
  approved image work. Do not require Claude Code or run its slash commands.
- Use the four HyperFrames helper skills only for method C within a requested production step.
  For direct launcher calls, pass the three project variables `HYPERFRAMES_STANDALONE_CLI_VERSION`,
  `HYPERFRAMES_NO_TELEMETRY` and `DO_NOT_TRACK` from `.claude/settings.json` to that process.
  Keep the project's approval rules for telemetry, remote uploads, paid actions and publishing.
