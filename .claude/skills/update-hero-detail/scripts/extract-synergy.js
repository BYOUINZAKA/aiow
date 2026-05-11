(() => {
  try {
    const heroName = (document.querySelector("h1")?.textContent?.trim() || "Hero").replace(/\s*\|\s*Overwatch Wiki.*$/i, "").trim();

    const h2s = Array.from(document.querySelectorAll(".mw-parser-output > h2, .mw-parser-output > section > h2"));
    const startIdx = h2s.findIndex(h => h.textContent.trim().includes("Match-Ups and Team Synergy"));
    if (startIdx === -1) return "NOT FOUND";

    let result = [];
    let current = h2s[startIdx].nextElementSibling;
    let currentRole = "";
    while (current && !current.matches("h2")) {
      if (current.matches("h3")) {
        currentRole = current.textContent.trim();
      } else if (current.matches("table")) {
        const rows = Array.from(current.querySelectorAll("tr")).slice(1);
        for (const row of rows) {
          const cells = Array.from(row.querySelectorAll("th, td"));
          if (cells.length >= 3) {
            const heroName = cells[0].textContent.trim();
            if (heroName.toLowerCase() === "hero" || heroName.toLowerCase() === "match-up") continue;
            const matchUp = cells[1].textContent.trim().replace(/\n+/g, "\n").replace(/\t+/g, " ").replace(/\s+/g, " ").trim();
            const synergy = cells[2].textContent.trim().replace(/\n+/g, "\n").replace(/\t+/g, " ").replace(/\s+/g, " ").trim();
            result.push({ role: currentRole, hero: heroName, matchUp, synergy });
          }
        }
      }
      current = current.nextElementSibling;
    }

    let md = "# " + heroName + " - Synergy\n\n";
    const roles = ["Tank", "Damage", "Support"];
    for (const role of roles) {
      const roleEntries = result.filter(r => r.role === role);
      if (roleEntries.length === 0) continue;
      md += "### " + role + "\n\n";
      for (const entry of roleEntries) {
        md += "#### " + entry.hero + "\n\n";
        md += "**Match-Up**: " + entry.matchUp + "\n\n";
        md += "**Team Synergy**: " + entry.synergy + "\n\n";
      }
    }

    return md;
  } catch (e) {
    return "Error: " + e.message + " at " + (e.stack || "");
  }
})()
