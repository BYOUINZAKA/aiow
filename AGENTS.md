# AGENTS.md

This file provides guidance to agents when working with code in this repository.

> **Multi-Agent Collaboration**: This file is shared across AI assistants (Claude, Roo, Kimi, etc.).
> For Claude-specific settings, see [`CLAUDE.md`](CLAUDE.md).
> For mode-specific rules (code/debug/ask/architect), see [`.roo/rules-*/AGENTS.md`](.roo/).

## Project Overview

AIOW (AI Based Overwatch) is a workspace for developing and analyzing Overwatch Workshop (地图工坊) mods. Early stage — most tooling is planned but not yet implemented.

## Language & Stack

- **Primary language**: Overwatch Workshop script (`.ow`) using **Chinese keywords**
- **No build system / package manager** configured yet
- **Target platform**: Overwatch 2 in-game Workshop importer (single-file `.ow` scripts)
- **Authoritative syntax reference**: [`lang/repo`](lang/repo) → `https://github.com/xhanl/overwatch-workshop.git` (VS Code plugin for Workshop grammar)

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

### Project Structure

| Directory | Purpose |
|-----------|---------|
| `projects/` | Workshop projects. Each contains `app.ow` (single-file executable output), `src/` (planned source), `include/` (planned shared modules), `docs/`, `data/`, `tasks/` |
| `reference/` | Official reference data from `overwatch.fandom.com/wiki` (heroes, maps, patch notes, etc.) |
| `reference/heroes/` | Raw hero data. Each hero is a directory with 6 standard files (see below) |
| `lang/` | Workshop language docs. `docs/` for reference, `repo` for the VS Code plugin source |
| `tasks/` | Global AI task prompts |
| `scripts/` | Build tools / compilers / linters (intended, currently empty) |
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

## Multi-Agent Collaboration Notes

- **Claude Code** reads `CLAUDE.md` (already exists)
- **Roo / other agents** read this `AGENTS.md` + `.roo/rules-*/AGENTS.md` for mode-specific guidance
- When adding new conventions, update this file; keep tool-specific quirks in their respective files
- Shared skills (e.g., web scraping for hero data) should be documented here with usage patterns
