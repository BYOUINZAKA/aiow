# Code Mode Rules

This file provides code-mode-specific guidance for agents working in this repository.

## `.ow` File Editing Rules

- Always use **Chinese keywords** when editing or generating `.ow` files, unless the user explicitly requests otherwise.
- The authoritative syntax reference is at [`lang/repo`](../../lang/repo) → `https://github.com/xhanl/overwatch-workshop.git` (VS Code plugin for Workshop grammar).
- Workshop scripts are single-file imports for Overwatch 2; `app.ow` in each `projects/<name>/` directory is the final executable output.

## Project Structure for Code Changes

- `projects/<name>/app.ow` — Single-file executable output (imported into Overwatch).
- `projects/<name>/src/` — Planned source files (to be compiled into `app.ow`).
- `projects/<name>/include/` — Planned shared modules (to be compiled into `app.ow`).
- `scripts/` — Build tools / compilers / linters (currently empty; create new tools here).

## Build / Test / Lint

- **No build system exists yet.** If asked for build/test commands, they need to be created first (typically in `scripts/`).
- Planned tooling (from [`tasks/000-init-guide.md`](../../tasks/000-init-guide.md)):
  1. Compiler: merge `src/` + `include/` → single `app.ow`
  2. Linter: validate Workshop syntax and catch common errors
  3. Hero data scraper: maintain `reference/heroes/` from fandom wiki
