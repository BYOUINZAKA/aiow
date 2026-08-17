---
name: update-hero-detail
description: >
  Fetch detailed hero information from overwatch.fandom.com and populate the
  local reference/heroes/<Hero>/ files (info.md, strategy.md, synergy.md,
  changelog.md). Use this skill when the user asks to update,
  refresh, sync, or fetch a specific hero's details, abilities, perks, strategy,
  matchups, or changelog. Also trigger when hero data files contain TODO
  placeholders and need to be filled from the wiki.
---

# Update Hero Detail

Fetch detailed information for a specific Overwatch hero from the Fandom wiki
and write it into the project's `reference/heroes/<Hero>/` directory files.

## Prerequisites

- The `web-access` skill must be available for browser-based page fetching.
- The hero must already exist in `reference/heroes/index.txt` and have a directory under
  `reference/heroes/`.

## Input

The user provides a hero name (e.g., `D.Va`, `Tracer`, `Soldier: 76`). The skill
resolves the directory name:

- Usually identical to the hero name.
- `Soldier: 76` → directory `Soldier 76`.

## Workflow

### 1. Resolve hero URL

Look up the hero in `reference/heroes/index.txt`. The URL is the Fandom wiki page for that
hero (e.g., `https://overwatch.fandom.com/wiki/D.Va`).

### 2. Open the hero page via CDP

Use the `web-access` skill's CDP browser to open the hero URL in a new tab.

### 3. Extract and write sections one at a time

**One section at a time.** Do NOT attempt to extract all sections in a single
`/eval` call. Fandom pages are large; a single eval returning multiple sections
will hit output limits and silently truncate data.

**Write immediately after extraction.** Do NOT cache all extracted sections in
memory and write them at the end. As soon as a section's data is successfully
extracted, format and write it to its target file before moving to the next
section. This minimizes data loss if a later extraction fails or the session
is interrupted.

**Save temporary files to `temp/`.** Any extraction scripts, intermediate text
files, or debug outputs created during the process must be placed in the
project's `temp/` directory. Do not pollute the repository root or the skill
folder with one-off files.

#### Page architecture notes

The Fandom page has **two separate content areas**; do not confuse them:

1. **Portable Infobox** — the right-hand sidebar (`<aside class="portable-infobox">`).
   Its H2 headings ("Game info", "Background") are *not* part of the article body.
   Base stats (Role, Health, Shields) live here in `.pi-data` elements.
2. **Article body** — `<div class="mw-parser-output">`. This contains the real
   sections: "Overview", "Abilities", "Perks", "Strategy",
   "Match-Ups and Team Synergy", "Balance Change Logs", etc.
   Always scope section searches to `.mw-parser-output > h2` (or
   `.mw-parser-output > section > h2`).

#### Script injection best practice

CDP `/eval` executes inside the browser page; there is **no Node.js `require`**
available. Do not attempt `require('fs').writeFileSync(...)`.

Large eval payloads should be written to a local file first and then piped into
the curl `-d` body. Do **not** paste multi-line JavaScript directly on the
command line; shell quoting breaks on single quotes, parentheses, and `$(...)`.

Preferred pattern:

```bash
# 1. Write the extraction script to a file
cat > temp/<hero>_extract_info.js <<'JSEOF'
(() => { /* extraction logic */ return markdownString; })()
JSEOF

# 2. Send it to CDP eval
curl -s -X POST "http://localhost:3456/eval?target=<ID>" \
  -d "$(cat temp/<hero>_extract_info.js)"
```

If the returned payload exceeds ~30–50 KB, the agent runtime may persist it to a
tool-results file (e.g. `.claude/projects/.../tool-results/...txt` in Claude Code)
and return a preview with a path.
Read that persisted-output file to obtain the full markdown string.

#### Reusable script templates

The skill provides pre-built, hero-agnostic extraction scripts in
`.agents/skills/update-hero-detail/scripts/`:

- `extract-info.js` — Portable infobox + ability boxes + perks → `info.md`
- `extract-synergy.js` — Match-Ups wikitable → `synergy.md`
- `extract-changelog.js` — Balance Change Log tabber → `changelog.md`

These scripts read the hero name automatically from the page H1, so they work
for any hero without modification. Before use, copy the needed template(s) into
`temp/` and execute via the standard CDP eval pattern shown above.

For `strategy.md` the DOM structure is simple (siblings after the H2); an inline
`/eval` query is usually sufficient and does not need a template.

#### Content cleaning rules

All extracted text must be cleaned before formatting:

- Strip citation markers: `replace(/
+/g, ' ')` on the whole text, then remove
  `\[\d+\]` references.
- Remove Fandom UI artifacts: "Collapse", "Expand", "Example video".
- Remove URLs that start with `https://` (these are usually image or video links).
- Remove `data:image` base64 blobs.
- Normalize whitespace: collapse multiple newlines/tabs into single spaces, then
  re-add intentional line breaks for markdown lists.

#### Section-specific extraction guide

For the three complex sections (info/abilities/perks, synergy, changelog), use
the reusable script templates listed above rather than writing ad-hoc eval
scripts from scratch.

| Section | Target File | Extraction Notes |
|---|---|---|
| `Game info` | `info.md` (Base Stats) | Read from the **portable infobox** (`<aside class="portable-infobox">`). Query all `.pi-data` items. Map `.pi-data-label` → `.pi-data-value`. Keep: Role, Sub-Role, Health, Armor, Shields, Perk level up. Skip: Voice, Cosmetics, Quotes. |
| `Abilities` | `info.md` (Abilities) | Abilities are rendered in `.ability-box` divs inside `.mw-parser-output`. Each box contains: `.header` (name, may include `.ability-key-main` for keybind), `.type-block` (Type, Effect Type), `.interaction-panel` (ignore-barrier icons — captions in `figcaption`), `.summary-description i` (short effect), `.stats .data-row` (Damage, Cooldown, etc.), `.keyword-section .keyword-title` (keywords), `.bottom-section .bottom-description i` (flavor text). Notes for each ability live in the same `.ability-details` container, inside `.notes-wrapper`. **Critical**: notes use a tabber component (`.tabber` → `.wds-tabs__tab` + `.wds-tab__content`). Some older passive notes still use `.mw-collapsible`. The parser must handle **both**. Skip tabs named "Example video" and "Keywords". |
| `Perks` | `info.md` (Perks) | Perks are also `.ability-box` divs. Filter by `Type` containing "Minor Perk" or "Major Perk". Ignore perks marked as "Removed" (e.g., removed in a past season). |
| `Strategy` | `strategy.md` | Extract all siblings after the `.mw-parser-output > h2` with text "Strategy" up to the next H2. Preserve H3 sub-headings ("Weapons & Abilities", "General Strategies"). |
| `Match-Ups and Team Synergy` | `synergy.md` | This section is a **table** (`<table class="wikitable">`). It is grouped by H3 role headings: "Tank", "Damage", "Support". For each table, iterate `<tr>` rows (skip header). Each row has 3 `<td>` cells: hero name, Match-Up paragraph, Team Synergy paragraph. Format as `#### HeroName` under `### Role`, with `**Match-Up**:` and `**Team Synergy**:` labels. This section is ~30 KB; expect proxy-persisted output. |
| `Balance Change Log` | `changelog.md` | This section contains a **tabber** with tabs: `Overwatch PvP`, `Overwatch 6v6`, `Overwatch Stadium`, `Overwatch Co-op`, `Overwatch 1`. **Default behavior**: keep `Overwatch PvP` and `Overwatch Stadium`; skip the rest unless the user asks. In each tab panel, find `<div class="updatetablebody">`. Its children are `<div id="entry">` rows. Each row has `<div id="patch">` (date, e.g. "10 Feb 2026") and `<div id="description">` (patch notes, may contain `<blockquote>` for developer comments and `<ul>` for bullet changes). |

#### Ability-box parser checklist

When building the info.md ability section, iterate `document.querySelectorAll('.ability-box')` and collect for each:

1. **Name** — `.header` first text node (strip trailing whitespace).
2. **Key** — `.ability-key-main` textContent if present.
3. **Type blocks** — `.type-block` children; map `.type-header` → combined remaining text.
4. **Interactions** — `.interaction-panel .image-wrapper figcaption` texts.
5. **Effect** — `.summary-description i` textContent.
6. **Stats** — `.stats .data-row`; map `.data-row-header` → `.data-row-value`.
7. **Keywords** — `.keyword-section .keyword-title` texts.
8. **Flavor** — `.bottom-section .bottom-description i` textContent.
9. **Notes** — from the same `.ability-details` `.notes-wrapper`:
   - If a `.tabber` exists: iterate `.wds-tabs__tab` / `.wds-tab__content` pairs.
     Skip tabs named "Example video" or "Keywords". Collect bullet items from
     `<li>` or `<p>` inside each active panel.
   - Else: iterate `.mw-collapsible` sections. The first `<li>` is often the
     section title; skip titles that match "Additional details" / "Co-op" /
     "6v6 details" / "Keywords" / "Example video". Collect remaining `<li>` items.

Group abilities by Type into markdown sub-sections:
- `### Passive Abilities` — Type contains "Passive"
- `### Weapons` — Type contains "Weapon"
- `### Special Abilities` — Type equals "Ability"
- `### Ultimate Ability` — Type contains "Ultimate"

Perks group into:
- `### Minor Perks` — Type contains "Minor"
- `### Major Perks` — Type contains "Major"

### 4. Formatting rules

When writing each extracted section into its target file under `reference/heroes/<Hero>/`,
follow these formatting rules:

- Use the existing file headers (e.g., `# D.Va - Info`).
- Replace `(TODO: ...)` placeholders with the extracted content.
- For `info.md`, structure as:
  - File header with hero name and a **source update timestamp** (`> 资料更新时间：YYYY-MM-DD`) immediately below the H1.
  - `## Base Stats` — from Game info (Role, Health, Armor, etc.).
  - `## Abilities` — from Abilities section (group by Passive / Weapons / Special / Ultimate).
  - `## Perks` — from Perks section (Minor at level 2, Major at level 3).
- Update the timestamp every time the hero detail is refreshed, even if the wiki content appears unchanged.
- For `synergy.md`, group by role (`### Tank`, `### Damage`, `### Support`) and
  each hero as `#### HeroName` with `**Match-Up**:` and `**Team Synergy**:`.
- For `changelog.md`, group by sub-section (`## Overwatch PvP`, `## Overwatch
  Stadium`). Each patch is a dated entry (`### 10 Mar 2026`) with developer
  comments and ability changes.
- Preserve line breaks and bullet lists from the wiki text.
- Do not include image URLs or base64 blobs.

### 5. Close the CDP tab

Always close the browser tab created in step 2.

### 6. Report results

Tell the user:
- Which hero was updated.
- Which files were written / modified.
- A brief summary of what data was found (e.g., "5 abilities, 4 perks, 15
  changelog entries, 43 match-ups").

## Error handling

- If the hero is not found in `reference/heroes/index.txt`, report the error and suggest
  running `update-hero-list` first.
- If a section is missing from the wiki page, leave the corresponding file
  unchanged (or keep the TODO placeholder) and note the omission in the report.
- If the CDP browser is unavailable, report the dependency error.
- If a section is known to be large (synergy, changelog) and the eval output
  appears truncated (much smaller than expected, ends mid-sentence), retry with
  a more targeted extraction script or accept the proxy-persisted output file
  path and read it to obtain the full data.
