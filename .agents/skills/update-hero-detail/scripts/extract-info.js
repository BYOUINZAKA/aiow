(() => {
  try {
    const heroName = (document.querySelector("h1")?.textContent?.trim() || "Hero").replace(/\s*\|\s*Overwatch Wiki.*$/i, "").trim();

    function getInfoboxStats() {
      const infobox = document.querySelector(".portable-infobox, .pi-theme-overwatch");
      if (!infobox) return {};
      const items = Array.from(infobox.querySelectorAll(".pi-data"));
      const stats = {};
      for (const item of items) {
        const labelEl = item.querySelector(".pi-data-label");
        const valueEl = item.querySelector(".pi-data-value");
        const label = labelEl ? labelEl.textContent.trim() : null;
        const value = valueEl ? valueEl.textContent.trim() : null;
        if (label && value && label.indexOf("Voice") === -1 && label.indexOf("Cosmetics") === -1 && label.indexOf("Quotes") === -1) {
          stats[label] = value.replace(/\n+/g, " ").replace(/\s+/g, " ").trim();
        }
      }
      return stats;
    }

    function parseAbilityBox(box) {
      const result = {};
      const header = box.querySelector(".header");
      if (header) {
        result.name = header.childNodes[0] ? header.childNodes[0].textContent.trim() : header.textContent.trim();
        result.name = result.name.replace(/\s+/g, " ").trim();
      }
      const keyEl = box.querySelector(".ability-key-main");
      if (keyEl) {
        const keyText = keyEl.textContent.trim();
        if (keyText) result.key = keyText;
      }
      const typeBlocks = box.querySelectorAll(".type-block");
      for (let i = 0; i < typeBlocks.length; i++) {
        const block = typeBlocks[i];
        const thEl = block.querySelector(".type-header");
        const headerText = thEl ? thEl.textContent.trim() : null;
        const valueText = Array.from(block.childNodes).filter(function(n) { return n.nodeType === 3 || (n.nodeType === 1 && !n.classList.contains("type-header")); }).map(function(n) { return n.textContent ? n.textContent.trim() : ""; }).filter(Boolean).join(" ");
        if (headerText && valueText) {
          result[headerText] = valueText;
        }
      }
      const interactionEls = box.querySelectorAll(".interaction-panel .image-wrapper");
      const interactions = [];
      for (let i = 0; i < interactionEls.length; i++) {
        const iw = interactionEls[i];
        const caption = iw.querySelector("figcaption") ? iw.querySelector("figcaption").textContent.trim() : null;
        if (caption) interactions.push(caption);
      }
      if (interactions.length > 0) result.interactions = interactions;
      const summaryDescEl = box.querySelector(".summary-description i");
      if (summaryDescEl) result.description = summaryDescEl.textContent.trim();
      const dataRows = box.querySelectorAll(".stats .data-row");
      for (let i = 0; i < dataRows.length; i++) {
        const row = dataRows[i];
        const hEl = row.querySelector(".data-row-header");
        const vEl = row.querySelector(".data-row-value");
        const headerText = hEl ? hEl.textContent.trim() : null;
        const valueText = vEl ? vEl.textContent.trim() : null;
        if (headerText && valueText) {
          result[headerText] = valueText.replace(/\n+/g, " ").replace(/\s+/g, " ").trim();
        }
      }
      const keywordEls = box.querySelectorAll(".keyword-section .keyword-title");
      const keywords = Array.from(keywordEls).map(function(k) { return k.textContent.trim(); }).filter(Boolean);
      if (keywords.length > 0) result.keywords = keywords;
      const bottomDescEl = box.querySelector(".bottom-section .bottom-description i");
      if (bottomDescEl) result.flavor = bottomDescEl.textContent.trim();
      return result;
    }

    function parseNotes(box) {
      const details = box.closest(".ability-details");
      if (!details) return {};
      const notesWrapper = details.querySelector(".notes-wrapper");
      if (!notesWrapper) return {};

      const notes = {};

      // Try tabber structure first
      const tabber = notesWrapper.querySelector(".tabber");
      if (tabber) {
        const tabs = Array.from(tabber.querySelectorAll(".wds-tabs__tab"));
        const panels = Array.from(tabber.querySelectorAll(".wds-tab__content"));
        for (let i = 0; i < tabs.length && i < panels.length; i++) {
          const title = tabs[i].textContent.trim();
          if (title === "Example video" || title === "Keywords") continue;
          const panel = panels[i];
          const lis = Array.from(panel.querySelectorAll("li")).map(function(li) { return li.textContent.trim(); }).filter(function(t) { return t.length > 0 && !t.match(/^(Additional details|Co-op|6v6 details|Keywords|Example video)$/); });
          const ps = Array.from(panel.querySelectorAll("p")).map(function(p) { return p.textContent.trim(); }).filter(function(t) { return t.length > 10 && !t.match(/^(Additional details|Co-op|6v6 details|Keywords|Example video):?$/); });
          const content = lis.length > 0 ? lis : ps;
          if (content.length > 0) {
            notes[title] = content;
          }
        }
      }

      // Also try old mw-collapsible structure
      const sections = Array.from(notesWrapper.querySelectorAll(".mw-collapsible"));
      for (let i = 0; i < sections.length; i++) {
        const section = sections[i];
        if (section.closest(".tabber")) continue; // Skip if inside tabber (already handled)
        const lis = Array.from(section.querySelectorAll("li"));
        if (lis.length === 0) continue;
        const title = lis[0].textContent.trim();
        if (!title || title === "Additional details" || title === "Co-op" || title === "6v6 details" || title === "Keywords" || title === "Example video") continue;
        const content = lis.slice(1).map(function(li) { return li.textContent.trim(); }).filter(function(t) { return t.length > 0 && !t.match(/^(Additional details|Co-op|6v6 details|Keywords|Example video)$/); });
        if (content.length > 0) {
          notes[title] = content;
        }
      }

      return notes;
    }

    function formatAbility(a, notes) {
      let md = "#### " + a.name + "\n";
      if (a.key) md += "- **Key**: " + a.key + "\n";
      const skipKeys = ["name", "key", "interactions", "keywords", "flavor", "description"];
      for (const k in a) {
        if (a.hasOwnProperty(k) && skipKeys.indexOf(k) === -1) {
          md += "- **" + k.replace(/:$/, "") + "**: " + a[k] + "\n";
        }
      }
      if (a.description) md += "- **Effect**: " + a.description + "\n";
      if (a.interactions && a.interactions.length > 0) {
        md += "- **Interactions**: " + a.interactions.join(", ") + "\n";
      }
      if (a.keywords && a.keywords.length > 0) {
        md += "- **Keywords**: " + a.keywords.join(", ") + "\n";
      }
      if (a.flavor) md += "- **Description**: " + a.flavor + "\n";
      for (const noteTitle in notes) {
        if (notes.hasOwnProperty(noteTitle) && notes[noteTitle].length > 0) {
          md += "- **" + noteTitle + ":** \n";
          for (let j = 0; j < notes[noteTitle].length; j++) {
            md += "  - " + notes[noteTitle][j].replace(/\n+/g, " ").replace(/\s+/g, " ").trim() + "\n";
          }
        }
      }
      return md;
    }

    const stats = getInfoboxStats();
    const boxes = Array.from(document.querySelectorAll(".ability-box"));
    const abilities = [];
    const perks = [];

    for (let i = 0; i < boxes.length; i++) {
      const box = boxes[i];
      const parsed = parseAbilityBox(box);
      const notes = parseNotes(box);
      const type = parsed.Type || "";
      if (type.indexOf("Perk") !== -1) {
        perks.push({ ability: parsed, notes: notes });
      } else {
        abilities.push({ ability: parsed, notes: notes });
      }
    }

    const d = new Date();
    const updateDate = d.getFullYear() + "-" + ("0" + (d.getMonth() + 1)).slice(-2) + "-" + ("0" + d.getDate()).slice(-2);

    let md = "# " + heroName + " - Info\n\n";
    md += "> 资料更新时间：" + updateDate + "\n\n";
    md += "## Base Stats\n\n";
    for (const k in stats) {
      if (stats.hasOwnProperty(k)) {
        md += "- **" + k + "**: " + stats[k] + "\n";
      }
    }

    md += "\n## Abilities\n\n";
    const passive = abilities.filter(function(a) { return (a.ability.Type || "").indexOf("Passive") !== -1; });
    const weapons = abilities.filter(function(a) { return (a.ability.Type || "").indexOf("Weapon") !== -1; });
    const specials = abilities.filter(function(a) { return a.ability.Type === "Ability"; });
    const ultimates = abilities.filter(function(a) { return (a.ability.Type || "").indexOf("Ultimate") !== -1; });

    if (passive.length > 0) {
      md += "### Passive Abilities\n\n";
      for (let i = 0; i < passive.length; i++) md += formatAbility(passive[i].ability, passive[i].notes) + "\n";
    }
    if (weapons.length > 0) {
      md += "### Weapons\n\n";
      for (let i = 0; i < weapons.length; i++) md += formatAbility(weapons[i].ability, weapons[i].notes) + "\n";
    }
    if (specials.length > 0) {
      md += "### Special Abilities\n\n";
      for (let i = 0; i < specials.length; i++) md += formatAbility(specials[i].ability, specials[i].notes) + "\n";
    }
    if (ultimates.length > 0) {
      md += "### Ultimate Ability\n\n";
      for (let i = 0; i < ultimates.length; i++) md += formatAbility(ultimates[i].ability, ultimates[i].notes) + "\n";
    }

    md += "\n## Perks\n\n";
    const minorPerks = perks.filter(function(p) { return (p.ability.Type || "").indexOf("Minor") !== -1; });
    const majorPerks = perks.filter(function(p) { return (p.ability.Type || "").indexOf("Major") !== -1; });

    if (minorPerks.length > 0) {
      md += "### Minor Perks\n\nA Minor Perk can be chosen at level 2.\n\n";
      for (let i = 0; i < minorPerks.length; i++) md += formatAbility(minorPerks[i].ability, minorPerks[i].notes) + "\n";
    }
    if (majorPerks.length > 0) {
      md += "### Major Perks\n\nA Major Perk can be chosen at level 3.\n\n";
      for (let i = 0; i < majorPerks.length; i++) md += formatAbility(majorPerks[i].ability, majorPerks[i].notes) + "\n";
    }

    return md;
  } catch (e) {
    return "Error: " + e.message + " at " + (e.stack || "");
  }
})()
