---
name: update-hero-list
description: >
  Update the Overwatch hero list by fetching the latest heroes from
  overwatch.fandom.com/wiki/Heroes and synchronizing the local heros/index.txt
  and directory structure. Use this skill whenever the user asks to update,
  refresh, sync, or fetch the hero list from Fandom; when a new hero is
  released and the local list needs updating; or whenever the heros/ directory
  needs to be brought in sync with the official Overwatch wiki. Also trigger
  when the user mentions hero scraping, hero initialization, or Fandom wiki
  synchronization for this project.
---

# Update Hero List

Fetch the current list of playable Overwatch heroes from the Fandom wiki and
update the project's `heros/index.txt` and directory structure accordingly.

## Prerequisites

- The `web-access` skill must be available for browser-based page fetching.
- This project uses the `heros/` directory layout documented in `CLAUDE.md`.

## Non-playable heroes to filter out

The Fandom navbox includes some non-playable or unreleased heroes that must be
excluded from the final list:

- Anran
- Domina
- Emre
- Jetpack Cat
- Sierra
- Vendetta

## Workflow

### 1. Fetch the Heroes page

Use the `web-access` skill (or directly invoke its CDP browser) to open
`https://overwatch.fandom.com/wiki/Heroes`.

### 2. Extract heroes by role

The hero list lives in a `table.navbox` on that page. Extract rows grouped by
role header (`Tank`, `Damage`, `Support`). Within each role section, collect
all `<a>` tags inside `<td>` cells that link to `/wiki/<HeroName>`.

Use a JavaScript eval like:

```javascript
(() => {
  const result = { Tank: [], Damage: [], Support: [] };
  const table = document.querySelector("table.navbox");
  if (!table) return "no table";
  let currentRole = null;
  for (const row of table.querySelectorAll(":scope > tbody > tr")) {
    const headers = Array.from(row.querySelectorAll("th.navbox-header"));
    for (const h of headers) {
      const t = h.textContent.trim();
      if (t === "Tank") currentRole = "Tank";
      else if (t === "Damage") currentRole = "Damage";
      else if (t === "Support") currentRole = "Support";
    }
    if (currentRole && row.querySelector("td")) {
      for (const a of row.querySelectorAll("td a[href^=\"/wiki/\"]")) {
        const name = a.textContent.trim();
        if (name && name.length > 1 &&
            !name.includes("Edit") &&
            !name.includes("Sub-Role") &&
            !name.includes("Category"))
          result[currentRole].push({ name, href: a.href });
      }
    }
  }
  return result;
})()
```

### 3. Filter and deduplicate

- Remove the non-playable heroes listed above.
- Deduplicate by hero name.
- Preserve the exact display name (including `Soldier: 76`).

### 4. Update `heros/index.txt`

Write the file at `heros/index.txt` with this format:

```
Index: https://overwatch.fandom.com/wiki/Heroes
<HeroName>: <HeroURL>
<HeroName>: <HeroURL>
...
```

Order: Tank heroes first, then Damage, then Support. Within each role, use the
order returned by the wiki (which is the official release / display order).

### 5. Create missing directories

For every hero in the filtered list:

- Determine the directory name:
  - Usually the same as the hero name.
  - `Soldier: 76` → directory `Soldier 76` (colon removed for filesystem safety).
- If the directory does not already exist under `heros/`, create it.
- If the directory does not contain a `.gitkeep` file, create one so git tracks
the empty directory.

Do **not** create any other files inside hero directories (e.g. `info.md`,
`changelog.md`, etc.) unless the user explicitly asks for them.

### 6. Report results

Tell the user:
- How many heroes were found on the wiki.
- How many new directories were created.
- The role breakdown (Tank / Damage / Support counts).
- Any non-playable heroes that were filtered out.
