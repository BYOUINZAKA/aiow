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
├── reference/         # Online lookup guide and hero index
│   ├── wiki_guide.md  # Overwatch Wiki & Blizzard patch notes lookup guide
│   ├── heroes/index.txt # EN/CN hero name to overwatch.wiki page mapping
│   ├── mechanics/     # General mechanics references
│   └── patchs/        # Patch index
│
├── lang/              # Workshop language documentation
│   ├── docs/          # Syntax, actions, conditions, constants, etc.
│   └── overwatch-workshop/  # VS Code Workshop plugin source (subproject, authoritative grammar)
│
├── tasks/             # Global AI task prompts
├── scripts/           # Zero-dependency utility scripts (ow_wiki.py, element_counter.py, etc.)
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

### Query Hero Data (Overwatch Wiki API + Lazy Cache)

```bash
# Fetch base stats, abilities, and perks (EN/CN supported, cached 7d in .cache/ow_wiki/)
python scripts/ow_wiki.py Reaper
python scripts/ow_wiki.py D.Va --fresh

# Fetch balance changelogs or general mechanics pages
python scripts/ow_wiki.py Symmetra --section changelog --limit 8
python scripts/ow_wiki.py Movement_speed --section all

# Check live roster against index.txt
python scripts/ow_wiki.py --sync-index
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

This project provides three streamlined, orthogonal Skills:

| Skill | Purpose | Example Invocation |
|---|---|---|
| `workshop-coding` | Read, analyze, debug, write, optimize, or review Workshop projects & `.ow` code under `projects/` | `/workshop-coding analyze Ashe's passive in NGOW` |
| `workshop-pseudocode` | Translate `.ow` rules into event-driven pseudocode or plain-language explanations | `/workshop-pseudocode explain Reaper's E rules` |
| `ngow-hero-design-summary` | Summarize one NGOW hero's design from `app.ow` into `heroes_overview.md` | `/ngow-hero-design-summary Reaper` |

For routine hero stats, abilities, perks, and mechanics lookups, run `python scripts/ow_wiki.py`; use a browser when verifying Blizzard patch notes directly. See [`reference/wiki_guide.md`](reference/wiki_guide.md) for details.

Skill definitions are located under `.agents/skills/`; `.claude/skills` is a Claude-compatible symlink to it.

## Core Design Principles

1. **Overlay, Not Override**: Workshop rules add effects on top of official mechanics. Unless a rule explicitly disables a default ability or clears official projectiles, the live-server behavior remains intact.
2. **Single-File Executable**: Every project's `app.ow` is a complete script that can be pasted directly into the game.
3. **Source Is Splittable**: The `src/` and `include/` directories hold maintainable multi-file source code, which will be compiled into `app.ow` by future tooling.

## Planned Features

- [ ] **Compiler Toolchain**: Compile multi-file source from `src/` and `include/` into a single `app.ow`
- [ ] **Code Linting**: Static analysis for common Workshop scripting errors
- [ ] **Version Analysis Assistant**: Analyze patch value from competitive and casual perspectives

## Contributing

Issues and Pull Requests are welcome. After a new hero release, run `python scripts/ow_wiki.py --sync-index` and update `reference/heroes/index.txt`.

## License

[LICENSE](LICENSE)
