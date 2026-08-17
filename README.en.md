# AIOW — AI Based Overwatch

AIOW is an AI-assisted development workspace for Overwatch Workshop mods. It aims to lower the barrier to analyzing, understanding, and developing Workshop projects through structured data, syntax references, and AI capabilities.

> **Core Premise: Workshop modifications are overlays on top of official mechanics, not replacements.**
>
> When analyzing any code, first verify whether official behavior is preserved, then evaluate the Workshop additive layer.

## Project Status

This project is in early stages. The foundational data directories and language references are ready; the compiler toolchain and code linting tools are not yet implemented.

## Directory Structure

```
aiow/
├── projects/          # Overwatch Workshop projects
│   ├── hello_world/   # Hello World example
│   └── NGOW/          # An actual Workshop project
│       ├── app.ow     # Single-file executable script (import directly into the game)
│       ├── src/       # Project source (planned: multi-file compilation to app.ow)
│       ├── include/   # Shared logic modules
│       ├── docs/      # Project documentation
│       ├── data/      # Project data
│       └── tasks/     # Project-level AI prompts
│
├── reference/heroes/             # Raw hero data (from Overwatch Wiki)
│   ├── index.txt      # Hero list and Wiki URL index
│   └── Tracer/        # Example: Tracer
│       ├── info.md           # Base stats, abilities, perks
│       ├── changelog.md      # Hero change history
│       ├── strategy.md       # Usage strategy and value
│       ├── map_strategies.md # Map suitability
│       ├── synergy.md        # Team / enemy matchups
│       └── reference.md      # Reference links
│
├── lang/              # Workshop language documentation
│   ├── docs/          # Syntax, actions, conditions, constants, etc.
│   └── overwatch-workshop/  # VS Code Workshop plugin source (subproject, authoritative grammar)
│
├── tasks/             # Global AI task prompts
├── scripts/           # Build tools and utilities (to be created)
└── temp/              # Temporary files
```

## Quick Start

### Browse Projects

```bash
# List all Workshop projects
ls projects/

# View example code
cat projects/hello_world/app.ow
```

### Browse Hero Data

```bash
# View hero index
cat reference/heroes/index.txt

# View specific hero info
cat reference/heroes/Tracer/info.md
```

### Browse Language Reference

```bash
# Workshop language specification
cat lang/docs/language-specification.md

# Actions & conditions quick reference
cat lang/docs/actions-reference.md
cat lang/docs/conditions-reference.md
```

## Agent Skills

This project provides the following cross-agent Skills (usable directly in Kimi Code, Claude Code, Roo, etc.):

| Skill | Purpose | Example Invocation |
|---|---|---|
| `load-project` | Read, analyze, or modify Workshop projects in `projects/` | `/load-project NGOW analyze Ashe's passive` |
| `workshop-coding` | Analyze, write, optimize, or review `.ow` code | `/workshop-coding write a damage-over-time rule` |
| `update-hero-list` | Sync the latest hero list and directory structure from Fandom Wiki | `/update-hero-list` |
| `update-hero-detail` | Fetch detailed data for a specific hero (abilities, perks, strategy, changelog) | `/update-hero-detail Tracer` |
| `web-access` | Web search, page fetching, and browser automation (usually depended on by other skills) | `/web-access search for latest Overwatch patch notes` |

Skill definitions are located under `.agents/skills/` (`.claude/skills` and `.roo/skills` are symlinks to it) and contain complete workflows and conventions. You can inspect or modify them at any time.

## Core Design Principles

1. **Overlay, Not Override**: Workshop rules add effects on top of official mechanics. Unless a rule explicitly disables a default ability or clears official projectiles, the live-server behavior remains intact.
2. **Single-File Executable**: Every project's `app.ow` is a complete script that can be pasted directly into the game.
3. **Source Is Splittable**: The `src/` and `include/` directories hold maintainable multi-file source code, which will be compiled into `app.ow` by future tooling.

## Planned Features

- [ ] **Compiler Toolchain**: Compile multi-file source from `src/` and `include/` into a single `app.ow`
- [ ] **Code Linting**: Static analysis for common Workshop scripting errors
- [ ] **Version Analysis Assistant**: Analyze patch value from competitive and casual perspectives

## Contributing

Issues and Pull Requests are welcome. When adding hero data, please follow the file naming and formatting conventions in the `reference/heroes/` directory.

## License

[LICENSE](LICENSE)
