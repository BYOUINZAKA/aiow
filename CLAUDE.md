# CLAUDE.md

All project guidance has moved to **[AGENTS.md](AGENTS.md)** — it is the single source of truth, shared by all AI assistants (Kimi Code, Claude Code, Roo, etc.).

Claude Code specifics:

- Project skills live in [`.agents/skills/`](.agents/skills/) (canonical, cross-agent). `.claude/skills` is a symlink to it.
- Memory notes live in [`.agents/memory/`](.agents/memory/) (canonical, plain Markdown). `.claude/memory` is a symlink to it and remains Claude-maintained.
