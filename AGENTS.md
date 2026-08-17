# AGENTS.md

This file provides guidance to agents when working with code in this repository.

> **Multi-Agent Collaboration**: This file is the **single source of truth** for all AI assistants (Kimi Code, Claude Code, Roo, etc.).
> Tool-specific files only contain thin pointers or mode-specific rules:
> - [`CLAUDE.md`](CLAUDE.md) → points here (read by Claude Code)
> - [`.roo/rules-*/AGENTS.md`](.roo/) → Roo mode-specific rules (code/debug/ask/architect)

## Project Overview

AIOW (AI Based Overwatch) is a workspace for developing and analyzing Overwatch Workshop (地图工坊) mods. Early stage — most tooling is planned but not yet implemented.

## Language & Stack

- **Primary language**: Overwatch Workshop script (`.ow`) using **Chinese keywords**
- **No build system / package manager** configured yet
- **Target platform**: Overwatch 2 in-game Workshop importer (single-file `.ow` scripts)
- **Authoritative syntax reference**: [`lang/overwatch-workshop`](lang/overwatch-workshop) → `https://github.com/xhanl/overwatch-workshop.git` (VS Code plugin for Workshop grammar)

## Critical Conventions

### `.ow` File Syntax
Always use **Chinese keywords** when editing or generating `.ow` files, unless user explicitly requests otherwise.

Minimal valid rule structure:
```
规则("Hello World")
{
    事件 { 持续 - 全局; }
    动作 { 小字体信息(所有玩家(所有队伍), 自定义字符串("Hello World!")); }
}
```

### Workshop Core Principle (Critical)

Workshop modifications are **overlays on top of official mechanics**, not replacements.

- Unless a rule explicitly disables a default ability, clears default projectiles, or overwrites an official property, the live-server hero mechanics remain fully intact.
- Actions like `创建弹道` (Create Projectile), `伤害` (Damage), and `设置玩家属性` (Set Player Property) typically mean **something extra happens in addition to** the official behavior.
- When analyzing or designing hero changes, always verify whether the official mechanism is preserved before evaluating the Workshop 附加 layer.

Example: In NGOW Ashe, the rule `艾什-被动:霰弹狙` creates Roadhog scrap-gun projectiles while Ashe is using her primary weapon. Her official Viper shots still fire normally; the scrap-gun pellets are an extra damage layer on top.

### Project Structure

| Directory | Purpose |
|-----------|---------|
| `projects/` | Workshop projects. Each contains `app.ow` (single-file executable output), `src/` (planned source), `include/` (planned shared modules), `docs/`, `data/`, `tasks/` |
| `reference/` | Official reference data from `overwatch.fandom.com/wiki` (heroes, maps, patch notes, etc.) |
| `reference/heroes/` | Raw hero data. Each hero is a directory with 6 standard files (see below) |
| `lang/` | Workshop language docs. `docs/` for reference, `overwatch-workshop/` for the VS Code plugin source |
| `tasks/` | Global AI task prompts |
| `scripts/` | Build tools / compilers / linters (intended, currently mostly empty) |
| `temp/` | Temporary files |

### Hero Data Standard Files
Every hero directory (e.g., `reference/heroes/Tracer/`) must contain exactly these 6 files:
- `info.md` — Base stats, abilities, perks
- `changelog.md` — Hero change history
- `strategy.md` — Usage strategy and value
- `map_strategies.md` — Map suitability
- `synergy.md` — Team / enemy matchups
- `reference.md` — Reference links

Hero list and wiki URLs are maintained in [`reference/heroes/index.txt`](reference/heroes/index.txt).

## Build / Test / Lint

**None exist yet.** The project is pre-build-system. If asked for commands, they need to be created first (typically in `scripts/`).

Planned tooling (from [`tasks/000-init-guide.md`](tasks/000-init-guide.md)):
1. Compiler: merge `src/` + `include/` → single `app.ow`
2. Linter: validate Workshop syntax and catch common errors
3. Hero data scraper: maintain `reference/heroes/` from fandom wiki

## Multi-Agent Layout

| Path | Purpose | Read by |
|------|---------|---------|
| `AGENTS.md` | **Single source of truth** for project guidance | All agents (Kimi Code, Claude Code, Roo, …) |
| `CLAUDE.md` | Thin pointer to `AGENTS.md` | Claude Code |
| `.agents/skills/` | **Canonical project skills** (cross-agent standard) | Kimi Code, and any agent supporting `.agents/skills` |
| `.claude/skills` | Symlink → `../.agents/skills` | Claude Code |
| `.roo/skills` | Symlink → `../.agents/skills` | Roo |
| `.agents/memory/` | **Canonical memory notes** (plain Markdown lessons learned) | All agents may read; Claude Code auto-loads via symlink |
| `.claude/memory` | Symlink → `../.agents/memory` | Claude Code |
| `.roo/rules-*/AGENTS.md` | Roo mode-specific rules | Roo |

Notes for agents:
- **Skills**: edit skills only under `.agents/skills/` (the real directory). The `.claude/skills` and `.roo/skills` symlinks exist for tool compatibility — do not create real files there.
- **Memory**: `.agents/memory/` contains human-readable Markdown notes (e.g. the Workshop overlay principle). Any agent can read them; `.claude/memory` is a symlink to it, so Claude Code maintains them automatically.
- When adding new conventions, update **this file**; keep tool-specific quirks in their respective files.
