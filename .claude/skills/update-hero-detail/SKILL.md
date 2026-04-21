---
name: update-hero-detail
description: >
  Fetch detailed hero information from overwatch.fandom.com and populate the
  local heros/<Hero>/ files (info.md, strategy.md, synergy.md,
  map_strategies.md, changelog.md). Use this skill when the user asks to update,
  refresh, sync, or fetch a specific hero's details, abilities, perks, strategy,
  matchups, or changelog. Also trigger when hero data files contain TODO
  placeholders and need to be filled from the wiki.
---

# Update Hero Detail

Fetch detailed information for a specific Overwatch hero from the Fandom wiki
and write it into the project's `heros/<Hero>/` directory files.

## Prerequisites

- The `web-access` skill must be available for browser-based page fetching.
- The hero must already exist in `heros/index.txt` and have a directory under
  `heros/`.

## Input

The user provides a hero name (e.g., `D.Va`, `Tracer`, `Soldier: 76`). The skill
resolves the directory name:

- Usually identical to the hero name.
- `Soldier: 76` → directory `Soldier 76`.

## Workflow

### 1. Resolve hero URL

Look up the hero in `heros/index.txt`. The URL is the Fandom wiki page for that
hero (e.g., `https://overwatch.fandom.com/wiki/D.Va`).

### 2. Open the hero page via CDP

Use the `web-access` skill's CDP browser to open the hero URL in a new tab.

### 3. Extract sections

**One section at a time.** Do NOT attempt to extract all sections in a single
`/eval` call. Fandom pages are large; a single eval returning multiple sections
will hit output limits and silently truncate data.

For each target section, run a dedicated `/eval` that locates the H2 heading by
`textContent.trim().includes(sectionName)`, then collects all sibling elements
until the next H2. Skip pure-whitespace nodes and Fandom ad wrappers.

#### Handling oversized sections

Some sections exceed the CDP eval return limit (~30–50 KB). When this happens,
the proxy may persist the output to a temporary file. Preferred workaround:
instead of `return`-ing the text from eval, write it directly to a local file in
`temp/` using `fs.writeFileSync` (via Node.js injected in the eval), then read
that file afterward. Example eval snippet:

```javascript
const text = extractSectionText(); // your extraction logic
require('fs').writeFileSync('temp/<hero>_<section>.txt', text);
"written"
```

#### Section-specific rules

| Section | Target File | Extraction Notes |
|---|---|---|
| `Game info` + `Abilities` + `Perks` | `info.md` | Combine base stats, abilities, and perks. Parse ability boxes for type, damage, cooldown, etc. |
| `Strategy` | `strategy.md` | Includes Weapons & Abilities and General Strategies subsections. |
| `Match-Ups and Team Synergy` | `synergy.md` | **Must be fully extracted.** Contains match-ups for all heroes. Split each hero into Match-Up and Team Synergy paragraphs. Do not truncate. |
| `Map Strategies` | `map_strategies.md` | **Expand the full skeleton.** Wiki often lists every map/sub-area even if strategy text is "TBA" or "missing". Preserve the complete map list with all sub-areas; do not collapse to a single "TODO". |
| `Balance Change Log` | `changelog.md` | Wiki splits this into sub-sections: `Overwatch PvP`, `Overwatch 6v6`, `Overwatch Stadium`, `Overwatch 1`. **Default behavior**: keep `Overwatch PvP` and `Overwatch Stadium`; skip `Overwatch 6v6` and `Overwatch 1` unless the user explicitly asks for them. Parse each patch as a dated entry. |

### 4. Format and write files

Write each extracted section into the corresponding file under
`heros/<Hero>/`. Follow these formatting rules:

- Use the existing file headers (e.g., `# D.Va - Info`).
- Replace `(TODO: ...)` placeholders with the extracted content.
- For `info.md`, structure as:
  - `## Base Stats` — from Game info (Role, Health, Armor, etc.).
  - `## Abilities` — from Abilities section (group by Passive / Weapons / Special / Ultimate).
  - `## Perks` — from Perks section (Minor at level 2, Major at level 3).
- For `synergy.md`, group by role (`### Tank`, `### Damage`, `### Support`) and
  each hero as `#### HeroName` with `**Match-Up**:` and `**Team Synergy**:`.
- For `map_strategies.md`, group by game mode (`### Control`, `### Escort`, etc.)
  and list every map. Use tables or bullet lists. If wiki text is "TBA" or
  "missing", keep the map entry and note "暂无策略详情" (or equivalent).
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
  changelog entries, 43 match-ups, 32 map entries").

## Error handling

- If the hero is not found in `heros/index.txt`, report the error and suggest
  running `update-hero-list` first.
- If a section is missing from the wiki page, leave the corresponding file
  unchanged (or keep the TODO placeholder) and note the omission in the report.
- If the CDP browser is unavailable, report the dependency error.
- If a section is known to be large (synergy, changelog) and the eval output
  appears truncated (much smaller than expected, ends mid-sentence), retry by
  writing to `temp/` instead of returning the text.
