# Architect Mode Rules

This file provides architect-mode-specific guidance for agents working in this repository.

## System Architecture

AIOW is a workspace for developing and analyzing Overwatch Workshop (地图工坊) mods. It is in early stages: most tooling is planned but not yet implemented.

## Key Architectural Decisions

- **Single-file output**: Overwatch Workshop requires a single `.ow` file for import. Each project in `projects/<name>/` has an `app.ow` that is the final executable.
- **Planned compilation pipeline**: `src/` + `include/` → `app.ow` (not yet implemented).
- **No build system yet**: The project is pre-build-system. Any new tooling should be created in `scripts/`.

## Planned Tooling (from [`tasks/000-init-guide.md`](../../tasks/000-init-guide.md))

1. **Compiler**: Merge `src/` + `include/` → single `app.ow`.
2. **Linter**: Validate Workshop syntax and catch common errors.
3. **Hero data scraper**: Maintain `reference/heroes/` from fandom wiki.

## Directory Structure

```
aiow/
├── projects/           # Workshop projects
│   └── hello_world/    # Example project
│       ├── app.ow      # Single-file executable output
│       ├── src/        # Planned source files
│       ├── include/    # Planned shared modules
│       ├── docs/       # Project docs
│       ├── data/       # Project data
│       └── tasks/      # Project-level AI prompts
├── reference/heroes/              # Raw hero data from overwatch.fandom.com/wiki
│   ├── index.txt       # Hero list and wiki URLs
│   └── Tracer/         # Example hero directory
│       ├── info.md
│       ├── changelog.md
│       ├── strategy.md
│       ├── map_strategies.md
│       ├── synergy.md
│       └── reference.md
├── lang/               # Workshop language docs
│   ├── docs/           # Reference docs
│   └── repo            # VS Code plugin source (submodule)
├── tasks/              # Global AI task prompts
├── scripts/            # Build tools / compilers / linters (empty)
└── temp/               # Temporary files
```

## Technology Stack

- **Language**: Overwatch Workshop script (`.ow`) with Chinese keywords.
- **No package manager**: No `npm`, `pip`, `cargo`, etc.
- **No test framework**: Not yet configured.
- **Reference**: `lang/repo` points to `https://github.com/xhanl/overwatch-workshop.git` (VS Code plugin for Workshop grammar).
