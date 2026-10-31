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

## Git Commit Style (Mandatory)

All agents must follow this commit style. The reference example is commit `3b70a084cd67a72f4f2f4a0a74088e9d06a40e45`; inspect it with `git show --no-patch 3b70a084cd67a72f4f2f4a0a74088e9d06a40e45` when unsure.

### Split Commits by Logical Change

- Create one commit per logical change set. Do not bundle unrelated changes merely because the user asked to "commit all changes".
- Separate unrelated projects and change types. For example, language documentation, NGOW implementation, NGOW documentation, and a new `target_test` project should normally be separate commits.
- Keep tightly coupled changes together when they form one coherent feature; otherwise split implementation, documentation, tests, and refactors into separate commits.
- Before committing, inspect `git status`, the relevant diffs, and recent history with `git log`. Ensure every file belongs in the commit being created.

### Write Specific Chinese Commit Messages

Use Conventional Commits with a Chinese summary:

```text
type(scope): 具体说明主要对象、机制与关键数值改动
```

- Common types: `feat`, `fix`, `refactor`, `docs`, `test`, `chore`.
- Common scopes: `NGOW`, `DAS2.0`, `lang`, `target_test`, `repo`; use another existing project name when appropriate.
- The title must enumerate the main changes using concrete system, hero, rule, or mechanism names. Include important numeric changes in the title when practical.
- Do not use vague summaries such as `优化AI`、`调整英雄机制`、`同步文档`、`更新代码` or `提交当前改动` without identifying what actually changed.

For every non-trivial commit, add a body grouped by module or system. Use Chinese section labels and bullet points:

```text
feat(NGOW): 新增血律生命易伤被动与Q生命转化机制，战线拉锯比分改用目标点描述

血律:
- 新增被动「生命易伤」: 写明触发方式、5.0s持续时间、伤害公式与1.0s结算间隔
- 血量 700 → 250；补充 doctrine_vars 与 a_sys_timers 的具体用途

战线拉锯:
- 写明HUD替换对象、各队视角以及逐帧/定时重估方式

调试规则:
- 单独列出测试阵容、自动充能、测试生命值和调试HUD改动
```

Body requirements:

- **Behavior**: state the actual trigger, target, duration, cooldown, stack limit, cleanup condition, formula, and control flow when relevant; do not only say a mechanism was "added" or "adjusted".
- **Before/after values**: use `旧值 → 新值` for numeric or implementation changes, such as `125 → 200` or `相移 → 无敌`.
- **Implementation details**: name important variables, array slots, subroutines, resource-pool entries, and rules when they are part of the contract or useful for future maintenance.
- **Removals and migrations**: explicitly identify deleted variables, disabled rules, replaced APIs, and migrated call sites.
- **Documentation commits**: identify the affected sections and the semantic corrections, architecture updates, variable contracts, designs, or plans added; do not merely say `同步文档`.
- **Test commits**: describe scenarios, round counts, input variations, ground truth, logged fields, compared algorithms, output summaries, and failure/timeout handling when applicable.
- **Verification boundary**: never claim in-game behavior was verified unless it was actually run in Overwatch. Static checks are not in-game verification.

### Commit Self-Check

Before creating each commit, confirm:

1. The commit contains only one logical change set; unrelated projects and change types have been split.
2. The title names the concrete changes rather than relying on generic verbs.
3. The body is organized by module and records the actual behavior, important values, implementation contracts, removals, and debug/test changes.
4. After committing, inspect `git show --stat --oneline HEAD` and `git status`; when rewriting or splitting commits, verify that the final tree matches the pre-rewrite tree.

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
