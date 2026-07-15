# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

AIOW (AI Based Overwatch) is a workspace for developing and analyzing Overwatch Workshop (地图工坊) mods. It is in early stages: most tooling is planned but not yet implemented.

## Directory Structure & Conventions

- `projects/` — Overwatch Workshop projects. Each project contains:
  - `app.ow` — The single-file script that can be imported directly into Overwatch. This is the "executable" output.
  - `src/` — Source files (planned). Eventually compiled into `app.ow`.
  - `include/` — Shared logic modules (planned). Also compiled into `app.ow`.
  - `docs/`, `data/`, `tasks/` — Project docs, data, and AI prompts.

- `reference/` — Official reference data scraped from `overwatch.fandom.com/wiki`. Subdirectories organize different data types (heroes, maps, patch notes, etc.).
  - `reference/heroes/` — Raw hero data. `index.txt` maps hero names to wiki URLs. Each hero is a directory (e.g., `Tracer/`) containing standard files:
    - `info.md` — Base stats, abilities, perks.
    - `changelog.md` — Hero change history.
    - `strategy.md` — Usage strategy and value.
    - `map_strategies.md` — Map suitability.
    - `synergy.md` — Team / enemy matchups.
    - `reference.md` — Reference links.

- `lang/` — Workshop language documentation.
  - `docs/` — Reference docs.
  - `repo` — Points to `https://github.com/xhanl/overwatch-workshop.git`, the VS Code plugin for Workshop syntax. Use it as the authoritative source for Workshop grammar and keywords.

- `tasks/` — Global AI task prompts.
- `scripts/` — Build tools and utilities (currently empty; intended for compilers, linters, etc.).
- `temp/` — Temporary files.

## Language & Syntax

Workshop scripts (`.ow`) are written in Chinese keywords. Example:

```
规则("Hello World")
{
    事件 { 持续 - 全局; }
    动作 { 小字体信息(所有玩家(所有队伍), 自定义字符串("Hello World!")); }
}
```

When editing or generating `.ow` files, use the Chinese keyword syntax unless the user specifies otherwise.

## Workshop Core Principle (Critical)

Workshop modifications are **overlays on top of official mechanics**, not replacements.

- Unless a rule explicitly disables a default ability, clears default projectiles, or overwrites an official property, the live-server hero mechanics remain fully intact.
- Actions like `创建弹道` (Create Projectile), `伤害` (Damage), and `设置玩家属性` (Set Player Property) typically mean **something extra happens in addition to** the official behavior.
- When analyzing or designing hero changes, always verify whether the official mechanism is preserved before evaluating the Workshop附加 layer.

Example: In NGOW Ashe, the rule `艾什-被动:霰弹狙` creates Roadhog scrap-gun projectiles while Ashe is using her primary weapon. Her official Viper shots still fire normally; the scrap-gun pellets are an extra damage layer on top.

## Build / Test / Development

No build system, test runner, or package manager is configured yet. The project is not yet at the stage where commands like `npm install`, `make`, or `pytest` apply. If the user asks for build/test commands, note that they need to be created first (typically in `scripts/`).
