#!/usr/bin/env python3
"""Lightweight Overwatch Wiki (overwatch.wiki) query CLI with lazy local caching.

Zero third-party dependencies (Python 3 stdlib only).
Uses MediaWiki API on overwatch.weirdgloop.org to fetch compact, accurate hero
stats, abilities, perks, changelogs, or general mechanics pages without launching
a full browser.

Examples:
    python scripts/ow_wiki.py Reaper
    python scripts/ow_wiki.py 死神
    python scripts/ow_wiki.py D.Va --fresh
    python scripts/ow_wiki.py 秩序之光 --section changelog --limit 8
    python scripts/ow_wiki.py Movement_speed --section all
    python scripts/ow_wiki.py --search "armor damage reduction"
    python scripts/ow_wiki.py --sync-index
"""

from __future__ import annotations

import argparse
import datetime as dt
import html
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

API_URL = "https://overwatch.weirdgloop.org/api.php"
WIKI_BASE = "https://overwatch.wiki/"
USER_AGENT = "aiow-wiki-tool/1.0 (Overwatch Workshop local helper)"

REPO_ROOT = Path(__file__).resolve().parent.parent
INDEX_PATH = REPO_ROOT / "reference" / "heroes" / "index.txt"
CACHE_DIR = REPO_ROOT / ".cache" / "ow_wiki"

KEY_IMAGE_MAP = {
    "key_mouse_1": "LMB",
    "key_mouse_2": "RMB",
    "key_shift": "Shift",
    "key_e": "E",
    "key_q": "Q",
    "key_r": "R",
    "key_space": "Space",
    "key_c": "C",
    "key_v": "Melee",
    "key_ctrl": "Ctrl",
    "key_f": "F",
}

KEY_META_MAP = {
    "primary fire": "LMB",
    "secondary fire": "RMB",
    "ability 1": "Shift",
    "ability 2": "E",
    "ability 3": "Ability 3",
    "ultimate": "Q",
    "reload": "R",
    "jump": "Space",
    "crouch": "Ctrl",
    "quick melee": "Melee",
    "interact": "F",
}


def normalize_key(text: str) -> str:
    """Normalize hero names for fuzzy lookup (accents, case, punctuation)."""
    nfkd = unicodedata.normalize("NFKD", text)
    stripped = "".join(ch for ch in nfkd if not unicodedata.combining(ch))
    return re.sub(r"[\s_\-:：.'’\"()（）]+", "", stripped).lower()


def load_hero_index(index_path: Path = INDEX_PATH) -> tuple[list[dict], dict[str, dict]]:
    """Parse reference/heroes/index.txt.

    Supports both:
      <English> | <中文名[, 别名...]> | <WikiPage>
    and legacy:
      <English>: <URL>
    """
    entries: list[dict] = []
    lookup: dict[str, dict] = {}
    if not index_path.exists():
        return entries, lookup

    for raw_line in index_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or line.startswith("Index:"):
            continue
        if "|" in line:
            parts = [p.strip() for p in line.split("|")]
            if len(parts) < 3:
                continue
            eng, zh_raw, page = parts[0], parts[1], parts[2]
            aliases = [a.strip() for a in re.split(r"[,，/]", zh_raw) if a.strip()]
            entry = {
                "english": eng,
                "chinese": aliases[0] if aliases else "",
                "aliases": aliases,
                "page": urllib.parse.unquote(page),
            }
        elif ":" in line:
            eng, url = line.split(":", 1)
            eng = eng.strip()
            url = url.strip()
            page = urllib.parse.unquote(url.rstrip("/").split("/")[-1])
            entry = {"english": eng, "chinese": "", "aliases": [], "page": page}
        else:
            continue

        entries.append(entry)
        for token in [entry["english"], entry["page"], *entry["aliases"]]:
            k = normalize_key(token)
            if k:
                lookup[k] = entry
    return entries, lookup


def api_get(params: dict[str, str], proxy: str | None = None, timeout: int = 20) -> dict:
    query = urllib.parse.urlencode(params)
    url = f"{API_URL}?{query}"
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    if proxy:
        opener = urllib.request.build_opener(
            urllib.request.ProxyHandler({"http": proxy, "https": proxy})
        )
        resp = opener.open(req, timeout=timeout)
    else:
        resp = urllib.request.urlopen(req, timeout=timeout)
    with resp:
        data = json.loads(resp.read().decode("utf-8"))
    if "error" in data:
        raise RuntimeError(f"Wiki API error: {data['error'].get('info', data['error'])}")
    return data


def clean_ws(text: str) -> str:
    text = html.unescape(text)
    text = text.replace("\xa0", " ")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r" *\n *", "\n", text)
    return text.strip()


def strip_citations(text: str) -> str:
    return re.sub(r"\[\d+\]", "", text)


class _Node:
    __slots__ = ("tag", "attrs", "children", "text")

    def __init__(self, tag: str | None, attrs: dict[str, str] | None = None, text: str = ""):
        self.tag = tag
        self.attrs = attrs or {}
        self.children: list[_Node] = []
        self.text = text

    def classes(self) -> set[str]:
        return set(self.attrs.get("class", "").split())


VOID_TAGS = {"br", "hr", "img", "input", "meta", "link", "col", "area", "base", "source", "wbr"}


class _DOMBuilder(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.root = _Node("root")
        self.stack = [self.root]

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr_map = {k: (v or "") for k, v in attrs}
        node = _Node(tag.lower(), attr_map)
        self.stack[-1].children.append(node)
        if node.tag not in VOID_TAGS:
            self.stack.append(node)

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr_map = {k: (v or "") for k, v in attrs}
        self.stack[-1].children.append(_Node(tag.lower(), attr_map))

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        for i in range(len(self.stack) - 1, 0, -1):
            if self.stack[i].tag == t:
                del self.stack[i:]
                break

    def handle_data(self, data: str) -> None:
        if data:
            self.stack[-1].children.append(_Node(None, text=data))


def parse_dom(html_str: str) -> _Node:
    builder = _DOMBuilder()
    builder.feed(html_str)
    builder.close()
    return builder.root


def iter_nodes(node: _Node):
    yield node
    for child in node.children:
        yield from iter_nodes(child)


def find_first(node: _Node, *, tag: str | None = None, cls: str | None = None) -> _Node | None:
    for n in iter_nodes(node):
        if n is node:
            continue
        if tag and n.tag != tag:
            continue
        if cls and cls not in n.classes():
            continue
        return n
    return None


def find_all(node: _Node, *, tag: str | None = None, cls: str | None = None) -> list[_Node]:
    out = []
    for n in iter_nodes(node):
        if n is node:
            continue
        if tag and n.tag != tag:
            continue
        if cls and cls not in n.classes():
            continue
        out.append(n)
    return out


def node_text(
    node: _Node,
    *,
    br_sep: str = "\n",
    include_tooltips: bool = False,
    skip_classes: set[str] | None = None,
) -> str:
    skip = skip_classes or set()
    parts: list[str] = []

    def walk(n: _Node) -> None:
        if n.tag is None:
            parts.append(n.text)
            return
        if n.tag in {"script", "style", "noscript"}:
            return
        n_cls = n.classes()
        if skip & n_cls:
            return
        if n.tag == "sup" and "reference" in n_cls:
            return
        if n.tag == "br":
            parts.append(br_sep)
            return
        if include_tooltips and "tooltip" in n_cls and n.attrs.get("title"):
            before = len(parts)
            for c in n.children:
                walk(c)
            inner = clean_ws("".join(parts[before:]))
            tip = clean_ws(n.attrs["title"].replace("\n", " "))
            if tip and tip.lower() != inner.lower() and len(tip) <= 120:
                parts.append(f" ({tip})")
            return
        for c in n.children:
            walk(c)

    walk(node)
    return clean_ws(strip_citations("".join(parts)))


def join_br_text(
    node: _Node,
    *,
    include_tooltips: bool = False,
    skip_classes: set[str] | None = None,
) -> str:
    raw = node_text(node, br_sep="\x00", include_tooltips=include_tooltips, skip_classes=skip_classes)
    parts = [p.strip() for p in raw.split("\x00") if p.strip()]
    return " / ".join(parts)


def parse_infobox_game_info(html_str: str) -> list[tuple[str, str]]:
    """Extract Base Stats (Game info) rows from section 0 infobox."""
    root = parse_dom(html_str)
    rows: list[tuple[str, str]] = []
    in_game_info = False

    for n in iter_nodes(root):
        cls = n.classes()
        if "infobox-header" in cls:
            header_text = node_text(n).lower()
            if "game info" in header_text:
                in_game_info = True
            elif in_game_info:
                break
        elif in_game_info and "infobox-row-container" in cls:
            lbl_n = find_first(n, cls="infobox-row-label")
            val_n = find_first(n, cls="infobox-row-value")
            if not lbl_n or not val_n:
                continue
            label = node_text(lbl_n)
            if label.lower() in {"voice", "release date", "codename"}:
                continue
            val = join_br_text(val_n, include_tooltips=True)
            if label and val:
                rows.append((label, val))
    return rows


def detect_key_from_box(box: _Node, meta: dict | None) -> str:
    if meta and meta.get("ability_key"):
        raw = str(meta["ability_key"]).strip()
        mapped = KEY_META_MAP.get(raw.lower())
        return mapped or raw
    key_div = find_first(box, cls="ability-key-main")
    if key_div:
        for img in find_all(key_div, tag="img"):
            src = img.attrs.get("src", "").lower()
            for token, label in KEY_IMAGE_MAP.items():
                if token in src:
                    return label
        txt = node_text(key_div)
        if txt:
            return txt
    return ""


def parse_ability_section(html_str: str, default_group: str = "Abilities") -> list[str]:
    """Parse Abilities or Perks HTML into compact structured Markdown lines."""
    root = parse_dom(html_str)
    # Collect sequential elements: h3 headings, ability-details blocks, metadata pre blocks
    container = find_first(root, cls="mw-parser-output") or root

    lines: list[str] = []
    # Pair each ability-details with an immediately following <pre class="metadata"> if present
    children = container.children
    i = 0
    while i < len(children):
        child = children[i]
        cls = child.classes()

        # Section heading (h2/h3/h4 inside mw-heading or bare)
        heading_node = None
        if child.tag in {"h3", "h4"}:
            heading_node = child
        elif "mw-heading3" in cls or "mw-heading4" in cls:
            heading_node = find_first(child, tag="h3") or find_first(child, tag="h4")

        if heading_node is not None:
            htext = node_text(heading_node, skip_classes={"mw-editsection"})
            if htext:
                prefix = "###" if heading_node.tag == "h3" else "####"
                lines.append(f"\n{prefix} {htext}")
            i += 1
            continue

        if "ability-details" in cls:
            meta = None
            j = i + 1
            while j < len(children) and children[j].tag is None and not children[j].text.strip():
                j += 1
            if j < len(children):
                nxt = children[j]
                if nxt.tag == "pre" and "metadata" in nxt.classes():
                    try:
                        meta = json.loads(html.unescape(node_text(nxt)))
                    except Exception:
                        meta = None
            lines.extend(_format_ability_block(child, meta))
            i += 1
            continue

        i += 1

    return lines


def _emit_notes_list(ul: _Node, out: list[str], depth: int = 1) -> None:
    for child in ul.children:
        if child.tag != "li":
            continue
        text_parts: list[str] = []
        nested: list[_Node] = []
        for sub in child.children:
            if sub.tag in {"ul", "ol"}:
                nested.append(sub)
            else:
                text_parts.append(node_text(sub, br_sep=" ", include_tooltips=True))
        line = clean_ws(" ".join(p for p in text_parts if p))
        if line:
            out.append(f"{'  ' * depth}- {line}")
        for n_ul in nested:
            _emit_notes_list(n_ul, out, depth + 1)


def _format_ability_block(block: _Node, meta: dict | None) -> list[str]:
    out: list[str] = []
    box = find_first(block, cls="ability-box") or block

    # Title
    header = find_first(box, cls="header")
    title = ""
    if meta and meta.get("ability_name"):
        title = clean_ws(str(meta["ability_name"]))
    elif header:
        # Exclude nested float:right key div
        title_parts = []
        for c in header.children:
            if c.tag is None:
                title_parts.append(c.text)
            elif "ability-key-main" not in c.classes() and "float:right" not in c.attrs.get("style", ""):
                title_parts.append(node_text(c))
        title = clean_ws("".join(title_parts))

    if not title:
        return out

    key = detect_key_from_box(box, meta)
    # Detect form/tag like "Weapon;;Mech" -> "Mech"
    form_tag = ""
    if meta and meta.get("ability_type") and ";;" in str(meta["ability_type"]):
        form_tag = str(meta["ability_type"]).split(";;", 1)[1].strip()

    tags = [t for t in [key, form_tag] if t]
    tag_str = f" [{', '.join(tags)}]" if tags else ""
    out.append(f"\n#### {title}{tag_str}")

    # Short official description
    desc_n = find_first(box, cls="summary-description")
    if desc_n:
        desc = node_text(desc_n, br_sep=" ")
        if desc:
            out.append(f"> {desc}")

    # Cooldown / Ultimate cost shown under icon in <div class="cooldown">
    cd_n = find_first(box, cls="cooldown")
    if cd_n:
        cd_val = join_br_text(cd_n)
        if cd_val:
            a_link = find_first(cd_n, tag="a")
            cd_label = a_link.attrs.get("title", "Cooldown") if a_link else "Cooldown"
            if "ultimate" in cd_label.lower():
                cd_label = "Ultimate cost"
            else:
                cd_label = "Cooldown"
            out.append(f"- **{cd_label}**: {cd_val}")

    # Stats rows
    stats_n = find_first(box, cls="stats")
    if stats_n:
        for row in find_all(stats_n, cls="data-row"):
            h_n = find_first(row, cls="data-row-header")
            v_n = find_first(row, cls="data-row-value")
            if not h_n or not v_n:
                continue
            k = node_text(h_n).rstrip(":").strip()
            v = join_br_text(v_n, include_tooltips=True)
            if k and v:
                out.append(f"- **{k}**: {v}")

    # Keywords (compact one-liner)
    kw_sec = find_first(box, cls="keyword-section")
    if kw_sec:
        kws = [node_text(kt) for kt in find_all(kw_sec, cls="keyword-title") if node_text(kt)]
        if kws:
            out.append(f"- **Keywords**: {', '.join(kws)}")

    # Additional details bullets
    for tab in find_all(block, cls="tabbertab"):
        if tab.attrs.get("data-title", "").lower() == "additional details":
            notes_div = find_first(tab, cls="ability-notes") or tab
            top_lists = [c for c in notes_div.children if c.tag in {"ul", "ol"}]
            if top_lists:
                out.append("- **Notes**:")
                for ul in top_lists:
                    _emit_notes_list(ul, out, depth=1)
            else:
                txt = node_text(notes_div, skip_classes={"mobileonly"}, include_tooltips=True)
                if txt:
                    out.append(f"- **Notes**: {txt}")
            break

    return out


def html_to_markdown(html_str: str, *, limit_blocks: int | None = None) -> str:
    """Generic clean HTML-to-Markdown converter for changelog or mechanics pages."""
    root = parse_dom(html_str)
    container = find_first(root, cls="mw-parser-output") or root
    out: list[str] = []
    block_count = 0

    def emit_table(tbl: _Node) -> None:
        rows_data: list[list[str]] = []
        for tr in find_all(tbl, tag="tr"):
            cells = [c for c in tr.children if c.tag in {"th", "td"}]
            if not cells:
                continue
            rows_data.append([node_text(c, br_sep=" / ").replace("|", "\\|") for c in cells])
        if not rows_data:
            return
        col_n = max(len(r) for r in rows_data)
        padded = [r + [""] * (col_n - len(r)) for r in rows_data]
        out.append("")
        out.append("| " + " | ".join(padded[0]) + " |")
        out.append("|" + "|".join(["---"] * col_n) + "|")
        for r in padded[1:]:
            out.append("| " + " | ".join(r) + " |")
        out.append("")

    def emit_list(ul: _Node, depth: int = 0) -> None:
        for child in ul.children:
            if child.tag != "li":
                continue
            # Separate direct text from nested ul/ol
            text_parts: list[str] = []
            nested: list[_Node] = []
            for sub in child.children:
                if sub.tag in {"ul", "ol"}:
                    nested.append(sub)
                else:
                    text_parts.append(node_text(sub, br_sep=" ", include_tooltips=True))
            line = clean_ws(" ".join(p for p in text_parts if p))
            if line:
                out.append(f"{'  ' * depth}- {line}")
            for n_ul in nested:
                emit_list(n_ul, depth + 1)

    def walk_block(node: _Node) -> None:
        nonlocal block_count
        for c in node.children:
            if limit_blocks is not None and block_count >= limit_blocks:
                return
            if c.tag is None:
                continue
            cls = c.classes()
            if c.tag in {"script", "style", "pre"} or "toc" in cls or "navbox" in cls:
                continue
            if "mw-heading" in cls:
                h = (
                    find_first(c, tag="h2")
                    or find_first(c, tag="h3")
                    or find_first(c, tag="h4")
                    or find_first(c, tag="h5")
                )
                if h:
                    level = int(h.tag[1])
                    ht = node_text(h, skip_classes={"mw-editsection"})
                    if ht:
                        out.append(f"\n{'#' * level} {ht}")
                        block_count += 1
                continue
            if c.tag in {"h2", "h3", "h4", "h5"}:
                level = int(c.tag[1])
                ht = node_text(c, skip_classes={"mw-editsection"})
                if ht:
                    out.append(f"\n{'#' * level} {ht}")
                    block_count += 1
                continue
            if "ability-details" in cls:
                out.extend(_format_ability_block(c, None))
                block_count += 1
                continue
            if c.tag == "table":
                if "infobox" not in cls:
                    emit_table(c)
                    block_count += 1
                continue
            if c.tag in {"ul", "ol"}:
                emit_list(c)
                block_count += 1
                continue
            if c.tag == "p":
                txt = node_text(c, br_sep=" ", include_tooltips=True)
                if txt:
                    out.append(f"\n{txt}")
                    block_count += 1
                continue
            if c.tag in {"div", "section", "blockquote", "dl"}:
                if "mw-collapsible-content" in cls or "tabber" in cls or "tabbertab" in cls:
                    walk_block(c)
                elif c.tag == "dl":
                    txt = node_text(c, br_sep="\n", include_tooltips=True)
                    if txt:
                        out.append(f"\n{txt}")
                        block_count += 1
                else:
                    walk_block(c)

    walk_block(container)
    text = "\n".join(out)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def resolve_page(query: str, lookup: dict[str, dict], proxy: str | None) -> tuple[str, dict | None]:
    k = normalize_key(query)
    if k in lookup:
        entry = lookup[k]
        return entry["page"], entry

    # Direct title check / opensearch fallback
    candidate = query.strip().replace(" ", "_")
    try:
        res = api_get(
            {"action": "query", "titles": candidate, "redirects": "1", "format": "json"},
            proxy=proxy,
        )
        pages = res.get("query", {}).get("pages", {})
        for pid, pinfo in pages.items():
            if pid != "-1" and "missing" not in pinfo:
                return pinfo["title"].replace(" ", "_"), None
    except Exception:
        pass

    # Fallback: opensearch
    res = api_get(
        {"action": "opensearch", "search": query.strip(), "limit": "5", "format": "json"},
        proxy=proxy,
    )
    titles = res[1] if isinstance(res, list) and len(res) > 1 else []
    if titles:
        return titles[0].replace(" ", "_"), None
    raise SystemExit(f"Page not found on overwatch.wiki: {query!r}")


def cache_file_for(page: str, mode: str) -> Path:
    slug = re.sub(r"[^A-Za-z0-9._-]+", "_", page)
    mslug = re.sub(r"[^A-Za-z0-9._-]+", "_", mode.lower())
    return CACHE_DIR / f"{slug}__{mslug}.md"


def read_cache(path: Path, ttl_days: float) -> str | None:
    if not path.exists():
        return None
    age_sec = time.time() - path.stat().st_mtime
    if age_sec > ttl_days * 86400:
        return None
    return path.read_text(encoding="utf-8")


def write_cache(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def fetch_page_markdown(
    page: str,
    entry: dict | None,
    section: str,
    *,
    limit: int | None,
    proxy: str | None,
) -> str:
    meta_resp = api_get(
        {
            "action": "parse",
            "page": page,
            "redirects": "1",
            "prop": "sections|revid",
            "format": "json",
        },
        proxy=proxy,
    )["parse"]
    title = meta_resp["title"]
    revid = meta_resp["revid"]
    sections = meta_resp["sections"]
    page_url = WIKI_BASE + urllib.parse.quote(title.replace(" ", "_"), safe="/:._-")
    fetched = dt.date.today().isoformat()

    cn_part = f" ({entry['chinese']})" if entry and entry.get("chinese") else ""
    header = [
        f"# {title}{cn_part}",
        f"> Source: {page_url} | revid: {revid} | fetched: {fetched} | section: {section}",
        "",
    ]

    sec_lower = section.lower()

    if sec_lower == "sections":
        lines = header + ["## Sections"]
        for s in sections:
            indent = "  " * max(0, int(s.get("toclevel", 1)) - 1)
            lines.append(f"{indent}- [{s['index']}] {clean_ws(s['line'])}")
        return "\n".join(lines)

    if sec_lower == "core":
        # Fetch section 0 (infobox) + Abilities + Perks
        s0_html = api_get(
            {"action": "parse", "page": title, "section": "0", "prop": "text", "format": "json"},
            proxy=proxy,
        )["parse"]["text"]["*"]
        stats = parse_infobox_game_info(s0_html)
        out = list(header)
        if stats:
            out.append("## Base Stats")
            for k, v in stats:
                out.append(f"- **{k}**: {v}")
            out.append("")

        found_any = bool(stats)
        for target_name in ("Abilities", "Perks"):
            match = next((s for s in sections if clean_ws(s["line"]).lower() == target_name.lower()), None)
            if not match:
                continue
            found_any = True
            sec_html = api_get(
                {
                    "action": "parse",
                    "page": title,
                    "section": str(match["index"]),
                    "prop": "text",
                    "format": "json",
                },
                proxy=proxy,
            )["parse"]["text"]["*"]
            out.append(f"## {target_name}")
            out.extend(parse_ability_section(sec_html, target_name))
            out.append("")

        if not found_any:
            # Non-hero page: fall back to full page markdown
            full_html = api_get(
                {"action": "parse", "page": title, "prop": "text", "format": "json"},
                proxy=proxy,
            )["parse"]["text"]["*"]
            out.append(html_to_markdown(full_html, limit_blocks=limit))

        return re.sub(r"\n{3,}", "\n\n", "\n".join(out)).strip()

    if sec_lower == "all":
        full_html = api_get(
            {"action": "parse", "page": title, "prop": "text", "format": "json"},
            proxy=proxy,
        )["parse"]["text"]["*"]
        return "\n".join(header) + html_to_markdown(full_html, limit_blocks=limit)

    # Specific section lookup (supports aliases like changelog / options / stats)
    if sec_lower in {"stats", "base", "infobox", "0"}:
        s0_html = api_get(
            {"action": "parse", "page": title, "section": "0", "prop": "text", "format": "json"},
            proxy=proxy,
        )["parse"]["text"]["*"]
        stats = parse_infobox_game_info(s0_html)
        out = list(header) + ["## Base Stats"]
        for k, v in stats:
            out.append(f"- **{k}**: {v}")
        return "\n".join(out)

    aliases = {
        "changelog": "balance change logs",
        "changes": "balance change logs",
        "patch": "balance change logs",
        "options": "hero-specific options",
        "synergy": "match-ups and team synergy",
    }
    wanted = aliases.get(sec_lower, sec_lower)
    match = next((s for s in sections if str(s["index"]) == section), None)
    if match is None:
        match = next((s for s in sections if clean_ws(s["line"]).lower() == wanted), None)
    if match is None:
        match = next((s for s in sections if wanted in clean_ws(s["line"]).lower()), None)
    if match is None:
        avail = ", ".join(f"[{s['index']}] {clean_ws(s['line'])}" for s in sections)
        raise SystemExit(f"Section {section!r} not found on {title}. Available: {avail}")

    sec_html = api_get(
        {
            "action": "parse",
            "page": title,
            "section": str(match["index"]),
            "prop": "text",
            "format": "json",
        },
        proxy=proxy,
    )["parse"]["text"]["*"]
    sec_title = clean_ws(match["line"])
    if sec_title.lower() in {"abilities", "perks"}:
        body = "\n".join([f"## {sec_title}"] + parse_ability_section(sec_html, sec_title))
    else:
        body = html_to_markdown(sec_html, limit_blocks=limit)
    return re.sub(r"\n{3,}", "\n\n", "\n".join(header) + body).strip()


def cmd_search(query: str, limit: int, proxy: str | None) -> None:
    res = api_get(
        {
            "action": "query",
            "list": "search",
            "srsearch": query,
            "srlimit": str(limit),
            "format": "json",
        },
        proxy=proxy,
    )
    hits = res.get("query", {}).get("search", [])
    print(f"# Search: {query} ({len(hits)} results)\n")
    for h in hits:
        title = h["title"]
        url = WIKI_BASE + urllib.parse.quote(title.replace(" ", "_"), safe="/:._-")
        snippet = clean_ws(re.sub(r"<[^>]+>", "", h.get("snippet", "")))
        print(f"- **{title}** ({url})\n  {snippet}")


def cmd_sync_index(proxy: str | None) -> None:
    entries, _ = load_hero_index()
    existing = {e["english"] for e in entries}

    sec_html = api_get(
        {"action": "parse", "page": "Heroes", "section": "2", "prop": "text", "format": "json"},
        proxy=proxy,
    )["parse"]["text"]["*"]
    skip_ns = ("File:", "Category:", "Template:", "Special:", "Help:", "Overwatch_Wiki:", "Roles", "Sub-Roles", "Edit section")
    links = re.findall(r'href="/w/([^"]+)"[^>]*title="([^"]+)"', sec_html)
    live: list[tuple[str, str]] = []
    seen: set[str] = set()
    for href, raw_title in links:
        title = html.unescape(raw_title)
        if any(title.startswith(p) for p in skip_ns) or "?" in href or title in seen:
            continue
        seen.add(title)
        live.append((title, urllib.parse.unquote(href)))

    live_names = {t for t, _ in live}
    added = [t for t, _ in live if t not in existing]
    removed = sorted(existing - live_names)

    print(f"Live overwatch.wiki roster: {len(live)} heroes")
    print(f"Local reference/heroes/index.txt: {len(existing)} heroes")
    print(f"Missing locally ({len(added)}): {', '.join(added) if added else 'none'}")
    print(f"Only in local index ({len(removed)}): {', '.join(removed) if removed else 'none'}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Query overwatch.wiki with lazy local caching.")
    parser.add_argument("target", nargs="?", help="Hero name (EN/CN) or Wiki page title")
    parser.add_argument(
        "-s",
        "--section",
        default="core",
        help="Section: core (default: stats+abilities+perks), stats, abilities, perks, changelog, options, all, sections, or section name/index",
    )
    parser.add_argument("--fresh", action="store_true", help="Bypass cache and fetch fresh data")
    parser.add_argument("--no-cache", action="store_true", help="Do not read or write cache")
    parser.add_argument("--ttl", type=float, default=7.0, help="Cache TTL in days (default: 7)")
    parser.add_argument("--limit", type=int, default=None, help="Max output blocks for long sections (e.g. changelog)")
    parser.add_argument("--search", metavar="QUERY", help="Full-text search on overwatch.wiki")
    parser.add_argument("--sync-index", action="store_true", help="Compare live Heroes roster with reference/heroes/index.txt")
    parser.add_argument("--proxy", default=None, help="Optional HTTP proxy URL (e.g. http://127.0.0.1:1080)")
    args = parser.parse_args()

    if args.search:
        cmd_search(args.search, args.limit or 8, args.proxy)
        return
    if args.sync_index:
        cmd_sync_index(args.proxy)
        return
    if not args.target:
        parser.error("Provide a hero/page name, --search, or --sync-index")

    _, lookup = load_hero_index()
    page, entry = resolve_page(args.target, lookup, args.proxy)
    cache_key = f"{args.section}" + (f"_lim{args.limit}" if args.limit else "")
    cache_path = cache_file_for(page, cache_key)

    if not args.fresh and not args.no_cache:
        cached = read_cache(cache_path, args.ttl)
        if cached is not None:
            print(cached)
            return

    md = fetch_page_markdown(page, entry, args.section, limit=args.limit, proxy=args.proxy)
    if not args.no_cache:
        write_cache(cache_path, md)
    print(md)


if __name__ == "__main__":
    main()
