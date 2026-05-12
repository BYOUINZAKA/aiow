(() => {
  try {
    const heroName = (document.querySelector("h1")?.textContent?.trim() || "Hero").replace(/\s*\|\s*Overwatch Wiki.*$/i, "").trim();

    const h2s = Array.from(document.querySelectorAll(".mw-parser-output > h2, .mw-parser-output > section > h2"));
    const startIdx = h2s.findIndex(h => h.textContent.trim().includes("Balance Change Logs"));
    if (startIdx === -1) return "NOT FOUND";

    let tabber = null;
    let el = h2s[startIdx].nextElementSibling;
    while (el && !el.matches("h2")) {
      if (el.querySelector(".tabber")) {
        tabber = el.querySelector(".tabber");
        break;
      }
      if (el.classList && el.classList.contains("tabber")) {
        tabber = el;
        break;
      }
      el = el.nextElementSibling;
    }
    if (!tabber) return "NO TABBER";

    const tabs = Array.from(tabber.querySelectorAll(".wds-tabs__tab"));
    const panels = Array.from(tabber.querySelectorAll(".wds-tab__content"));

    const keepTabs = ["Overwatch PvP", "Overwatch Stadium"];
    const tabIndices = [];
    for (let i = 0; i < tabs.length; i++) {
      const title = tabs[i].textContent.trim();
      if (keepTabs.indexOf(title) !== -1) {
        tabIndices.push({ title, index: i });
      }
    }

    let md = "# " + heroName + " - Changelog\n\n";

    for (const tabInfo of tabIndices) {
      const panel = panels[tabInfo.index];
      if (!panel) continue;

      md += "## " + tabInfo.title + "\n\n";

      const entries = Array.from(panel.querySelectorAll(".updatetablebody > div, .updatetablebody > [id='entry']"));
      for (const entry of entries) {
        const patchEl = entry.querySelector("[id='patch']");
        const descEl = entry.querySelector("[id='description']");
        if (!patchEl || !descEl) continue;

        const date = patchEl.textContent.trim();
        // Clean up description text
        let desc = descEl.textContent.trim()
          .replace(/\n+/g, "\n")
          .replace(/\t+/g, " ")
          .replace(/\s+/g, " ")
          .trim();

        if (date && desc) {
          md += "### " + date + "\n\n";
          md += desc + "\n\n";
        }
      }
    }

    return md;
  } catch (e) {
    return "Error: " + e.message + " at " + (e.stack || "");
  }
})()
