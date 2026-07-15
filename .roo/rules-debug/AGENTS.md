# Debug Mode Rules

This file provides debug-mode-specific guidance for agents working in this repository.

## Debugging Context

- This is a pre-build-system project. There are **no automated tests, no CI pipelines, and no runtime logs**.
- The primary "runtime" is the Overwatch 2 in-game Workshop importer.
- Debugging is mostly manual: write `.ow` → import to Overwatch → observe behavior.

## Common Issues

- `.ow` files use **Chinese keywords**; using English keywords will cause import failures in Overwatch Workshop.
- `app.ow` must be a single file for Overwatch import. If compilation from `src/` + `include/` is implemented, verify the merged output is valid.
- Hero data in `reference/heroes/` is scraped from `overwatch.fandom.com/wiki`; discrepancies should be checked against the live wiki.

## Debug Workflow

1. Verify `.ow` syntax against [`lang/repo`](../../lang/repo) (VS Code plugin source).
2. Check `app.ow` is self-contained (no external dependencies).
3. If building from `src/` + `include/`, inspect the merged `app.ow` for syntax errors.
