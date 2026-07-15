# Ask Mode Rules

This file provides ask-mode-specific guidance for agents working in this repository.

## Documentation Structure

- [`AGENTS.md`](../../AGENTS.md) — Shared guidance for all AI assistants (Claude, Roo, Kimi, etc.).
- [`CLAUDE.md`](../../CLAUDE.md) — Claude Code-specific settings.
- [`tasks/000-init-guide.md`](../../tasks/000-init-guide.md) — Project initialization guide (in Chinese).
- [`README.md`](../../README.md) / [`README.en.md`](../../README.en.md) — Basic project description (mostly placeholder content).
- `reference/heroes/<name>/` — Hero-specific data:
  - `info.md` — Base stats, abilities, perks.
  - `changelog.md` — Hero change history.
  - `strategy.md` — Usage strategy and value.
  - `map_strategies.md` — Map suitability.
  - `synergy.md` — Team / enemy matchups.
  - `reference.md` — Reference links.
- `lang/repo` — Points to `https://github.com/xhanl/overwatch-workshop.git` (VS Code plugin for Workshop grammar).

## Key Facts

- **Primary language**: Overwatch Workshop script (`.ow`) using **Chinese keywords**.
- **No build system / package manager** configured yet.
- **Target platform**: Overwatch 2 in-game Workshop importer (single-file `.ow` scripts).
- Hero list and wiki URLs are maintained in [`reference/heroes/index.txt`](../../reference/heroes/index.txt).
