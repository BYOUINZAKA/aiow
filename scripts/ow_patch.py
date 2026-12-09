#!/usr/bin/env python3
"""Lightweight Blizzard Official Overwatch Patch Notes CLI with lazy local caching.

Zero third-party dependencies (Python 3 stdlib only).
Fetches official SSR HTML directly from overwatch.blizzard.com, parses structured
patch blocks (sections, general updates, hero updates, abilities, dev comments,
map updates, bug fixes) into clean Markdown, and caches raw monthly HTML locally
under .cache/ow_patch/ so repeated lookups and filters are instant.

Examples:
    python scripts/ow_patch.py --list
    python scripts/ow_patch.py --list --limit 20
    python scripts/ow_patch.py --list --month 2026-10
    python scripts/ow_patch.py --months
    python scripts/ow_patch.py latest
    python scripts/ow_patch.py latest --toc
    python scripts/ow_patch.py 2026-12-08
    python scripts/ow_patch.py 2026-12-08 --section 5v5
    python scripts/ow_patch.py 2026-12-08 --hero D.Va
    python scripts/ow_patch.py 2026-12-08 --hero 死神 --section 5v5
    python scripts/ow_patch.py 2026-12-08 --locale zh-tw
    python scripts/ow_patch.py latest --fresh
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass, field
import datetime as dt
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

BASE_URL = "https://overwatch.blizzard.com"
USER_AGENT = "aiow-patch-tool/1.0 (Overwatch Workshop local helper)"

REPO_ROOT = Path(__file__).resolve().parent.parent
INDEX_PATH = REPO_ROOT / "reference" / "heroes" / "index.txt"
CACHE_DIR = REPO_ROOT / ".cache" / "ow_patch"

VOID_TAGS = {
    "area",
    "base",
    "br",
    "col",
    "embed",
    "hr",
    "img",
    "input",
    "link",
    "meta",
    "param",
    "source",
    "track",
    "wbr",
}

ROLE_SECTION_TITLES = {
    "tank",
    "damage",
    "support",
    "肉盾",
    "輸出",
    "輔助",
    "重装",
    "输出",
    "支援",
    "坦克",
}

MAP_SUBSECTION_RE = re.compile(
    r"^(point\s+[a-z0-9]+|stage\s+[a-z0-9]+|phase\s+[a-z0-9]+|capture\s+point|checkpoint\s+[a-z0-9]+|第[一二三四0-9]+(?:點|点|階段|阶段))$",
    re.I,
)


def normalize_key(text: str) -> str:
    """Normalize names for fuzzy lookup (accents, case, punctuation)."""
    nfkd = unicodedata.normalize("NFKD", text)
    stripped = "".join(ch for ch in nfkd if not unicodedata.combining(ch))
    return re.sub(r"[\s_\-:：.'’\"()（）]+", "", stripped).lower()


def clean_ws(text: str) -> str:
    text = text.replace("\xa0", " ").replace("\u200b", "")
    return re.sub(r"[ \t\r\n]+", " ", text).strip()


def load_hero_index(index_path: Path = INDEX_PATH) -> tuple[list[dict], dict[str, dict]]:
    """Parse reference/heroes/index.txt for EN/CN hero alias lookup."""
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
            page = urllib.parse.unquote(url.strip().rstrip("/").split("/")[-1])
            entry = {"english": eng, "chinese": "", "aliases": [], "page": page}
        else:
            continue

        entries.append(entry)
        for key in [entry["english"], entry["page"], *entry["aliases"]]:
            nk = normalize_key(key)
            if nk:
                lookup[nk] = entry

    return entries, lookup


# ---------------------------------------------------------------------------
# Lightweight HTML DOM Tree
# ---------------------------------------------------------------------------


class Node:
    __slots__ = ("tag", "attrs", "children")

    def __init__(self, tag: str, attrs: list[tuple[str, str | None]] | None = None):
        self.tag = tag
        self.attrs: dict[str, str] = {k: (v or "") for k, v in (attrs or [])}
        self.children: list[Node | str] = []

    @property
    def classes(self) -> list[str]:
        return self.attrs.get("class", "").split()

    def has_class(self, cls: str) -> bool:
        return cls in self.classes

    def text(self) -> str:
        parts: list[str] = []
        for child in self.children:
            if isinstance(child, str):
                parts.append(child)
            elif child.tag == "br":
                parts.append("\n")
            else:
                parts.append(child.text())
        return "".join(parts)

    def find_all(self, cls: str | None = None, tag: str | None = None) -> list[Node]:
        res: list[Node] = []
        for child in self.children:
            if isinstance(child, Node):
                if (cls is None or child.has_class(cls)) and (tag is None or child.tag == tag):
                    res.append(child)
                res.extend(child.find_all(cls=cls, tag=tag))
        return res

    def find_first(self, cls: str | None = None, tag: str | None = None) -> Node | None:
        for child in self.children:
            if isinstance(child, Node):
                if (cls is None or child.has_class(cls)) and (tag is None or child.tag == tag):
                    return child
                hit = child.find_first(cls=cls, tag=tag)
                if hit is not None:
                    return hit
        return None


class TreeBuilder(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.root = Node("root")
        self.stack: list[Node] = [self.root]
        self._skip_depth = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag = tag.lower()
        if tag in ("script", "style", "noscript", "svg"):
            self._skip_depth += 1
            return
        if self._skip_depth > 0:
            return
        node = Node(tag, attrs)
        self.stack[-1].children.append(node)
        if tag not in VOID_TAGS:
            self.stack.append(node)

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag = tag.lower()
        if self._skip_depth > 0 or tag in ("script", "style", "noscript", "svg"):
            return
        node = Node(tag, attrs)
        self.stack[-1].children.append(node)

    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()
        if tag in ("script", "style", "noscript", "svg"):
            if self._skip_depth > 0:
                self._skip_depth -= 1
            return
        if self._skip_depth > 0:
            return
        for i in range(len(self.stack) - 1, 0, -1):
            if self.stack[i].tag == tag:
                del self.stack[i:]
                break

    def handle_data(self, data: str) -> None:
        if self._skip_depth == 0 and data:
            self.stack[-1].children.append(data)


def parse_dom(html_text: str) -> Node:
    tb = TreeBuilder()
    tb.feed(html_text)
    return tb.root


# ---------------------------------------------------------------------------
# Rich HTML Fragment -> Markdown Renderer
# ---------------------------------------------------------------------------


def render_inline(node: Node | str) -> str:
    if isinstance(node, str):
        text = node.replace("\xa0", " ").replace("\u200b", "")
        return re.sub(r"[ \t\r\n]+", " ", text)

    tag = node.tag
    if tag == "br":
        return "\n"
    if tag in ("img", "blz-icon"):
        return ""

    inner = "".join(render_inline(c) for c in node.children)
    if tag in ("strong", "b"):
        stripped = inner.strip()
        if not stripped:
            return ""
        lead = " " if inner.startswith(" ") else ""
        trail = " " if inner.endswith(" ") else ""
        return f"{lead}**{stripped}**{trail}"
    if tag in ("em", "i"):
        stripped = inner.strip()
        if not stripped:
            return ""
        lead = " " if inner.startswith(" ") else ""
        trail = " " if inner.endswith(" ") else ""
        return f"{lead}*{stripped}*{trail}"
    if tag == "code":
        stripped = inner.strip()
        return f"`{stripped}`" if stripped else ""
    if tag == "a":
        href = node.attrs.get("href", "").strip()
        label = clean_ws(inner)
        if not label:
            return ""
        if href and not href.startswith("#") and not href.lower().startswith("javascript:"):
            if href.startswith("/"):
                href = BASE_URL + href
            return f"[{label}]({href})"
        return label
    return inner


def render_list(list_node: Node, indent: int = 0) -> list[str]:
    lines: list[str] = []
    num = 1
    for li in list_node.children:
        if not isinstance(li, Node) or li.tag != "li":
            continue
        marker = f"{num}. " if list_node.tag == "ol" else "- "
        num += 1
        li_inline: list[str] = []
        nested_lines: list[str] = []
        for li_child in li.children:
            if isinstance(li_child, Node) and li_child.tag in ("ul", "ol"):
                nested_lines.extend(render_list(li_child, indent=indent + 1))
            elif isinstance(li_child, Node) and li_child.tag in ("p", "div"):
                sub = clean_ws("".join(render_inline(c) for c in li_child.children))
                if sub:
                    li_inline.append(sub)
            else:
                li_inline.append(render_inline(li_child))
        head = clean_ws("".join(li_inline))
        if head:
            lines.append(("  " * indent) + marker + head)
        lines.extend(line for line in nested_lines if line.strip())
    lines.append("")
    return lines


def render_blocks(node: Node, indent: int = 0) -> list[str]:
    """Render arbitrary rich HTML content (p, ul, ol, h*, blockquote, table, div) to Markdown lines."""
    if node.tag in ("ul", "ol"):
        return render_list(node, indent=indent)

    lines: list[str] = []
    inline_buf: list[str] = []

    def flush_inline() -> None:
        if not inline_buf:
            return
        text = "".join(inline_buf)
        inline_buf.clear()
        for part in text.split("\n"):
            cleaned = re.sub(r"[ \t]+", " ", part).strip()
            if cleaned:
                lines.append(("  " * indent) + cleaned)

    for child in node.children:
        if isinstance(child, str):
            inline_buf.append(render_inline(child))
            continue

        tag = child.tag
        if tag in ("p", "h1", "h2", "h3", "h4", "h5", "h6"):
            flush_inline()
            rendered = "".join(render_inline(c) for c in child.children)
            for part in rendered.split("\n"):
                cleaned = re.sub(r"[ \t]+", " ", part).strip()
                if cleaned:
                    lines.append(("  " * indent) + cleaned)
            lines.append("")
        elif tag in ("ul", "ol"):
            flush_inline()
            lines.extend(render_list(child, indent=indent))
        elif tag == "blockquote":
            flush_inline()
            for sub in render_blocks(child, indent=0):
                if sub.strip():
                    lines.append(("  " * indent) + "> " + sub.strip())
            lines.append("")
        elif tag == "table":
            flush_inline()
            rows: list[list[str]] = []
            for tr in child.find_all(tag="tr"):
                cells = [
                    clean_ws("".join(render_inline(c) for c in td.children)).replace("|", "\\|")
                    for td in tr.children
                    if isinstance(td, Node) and td.tag in ("th", "td")
                ]
                if cells:
                    rows.append(cells)
            if rows:
                cols = max(len(r) for r in rows)
                norm_rows = [r + [""] * (cols - len(r)) for r in rows]
                lines.append("| " + " | ".join(norm_rows[0]) + " |")
                lines.append("| " + " | ".join(["---"] * cols) + " |")
                for r in norm_rows[1:]:
                    lines.append("| " + " | ".join(r) + " |")
                lines.append("")
        elif tag in ("div", "section", "article"):
            flush_inline()
            sub_lines = render_blocks(child, indent=indent)
            lines.extend(sub_lines)
        elif tag == "hr":
            flush_inline()
            lines.append("---")
            lines.append("")
        else:
            inline_buf.append(render_inline(child))

    flush_inline()
    return lines


def render_dev_comment(node: Node) -> list[str]:
    """Render PatchNotes-dev / Developer Comments node as a clean blockquote."""
    raw_lines = [ln.strip() for ln in render_blocks(node) if ln.strip()]
    if not raw_lines:
        return []
    out = [f"> {ln}" for ln in raw_lines]
    out.append("")
    return out


# ---------------------------------------------------------------------------
# Structured Patch Data Model
# ---------------------------------------------------------------------------


@dataclass
class AbilityUpdate:
    name: str
    details_md: str


@dataclass
class HeroUpdate:
    name: str
    dev_md: str = ""
    general_md: str = ""
    abilities: list[AbilityUpdate] = field(default_factory=list)


@dataclass
class GeneralUpdateItem:
    title: str
    description_md: str = ""
    dev_md: str = ""
    raw_description_node: Node | None = None


@dataclass
class MapUpdateItem:
    name: str
    body_md: str = ""
    images: list[tuple[str, str]] = field(default_factory=list)  # (before_url, after_url)


@dataclass
class PatchSection:
    kind: str  # generic_update | hero_update | map_update | other
    title: str
    parent_title: str = ""
    description_md: str = ""
    dev_md: str = ""
    general_items: list[GeneralUpdateItem] = field(default_factory=list)
    hero_items: list[HeroUpdate] = field(default_factory=list)
    map_items: list[MapUpdateItem] = field(default_factory=list)

    @property
    def full_title(self) -> str:
        if self.parent_title:
            return f"{self.parent_title} > {self.title}"
        return self.title


@dataclass
class PatchNote:
    anchor_id: str  # e.g. patch-2026-12-08
    date_iso: str  # e.g. 2026-12-08
    date_display: str  # e.g. December 8, 2026
    title: str
    month_ym: str  # e.g. 2026-12
    url: str
    sections: list[PatchSection] = field(default_factory=list)


def collapse_blank_lines(lines: list[str]) -> str:
    text = "\n".join(lines)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def extract_date_iso(anchor_id: str, date_display: str, month_ym: str) -> str:
    m = re.search(r"(\d{4}-\d{2}-\d{2})", anchor_id)
    if m:
        return m.group(1)
    # Fallback: parse English month day, year
    for fmt in ("%B %d, %Y", "%b %d, %Y"):
        try:
            d = dt.datetime.strptime(date_display.strip(), fmt)
            return d.strftime("%Y-%m-%d")
        except ValueError:
            pass
    # Fallback: Chinese YYYY 年 M 月 D 日
    m2 = re.search(r"(\d{4})\s*年\s*(\d{1,2})\s*月\s*(\d{1,2})\s*日", date_display)
    if m2:
        return f"{int(m2.group(1)):04d}-{int(m2.group(2)):02d}-{int(m2.group(3)):02d}"
    return month_ym


def parse_hero_update(node: Node) -> HeroUpdate:
    name_node = node.find_first(cls="PatchNotesHeroUpdate-name")
    name = clean_ws(name_node.text()) if name_node else "Unknown Hero"
    dev_node = node.find_first(cls="PatchNotesHeroUpdate-dev")
    gen_node = node.find_first(cls="PatchNotesHeroUpdate-generalUpdates")

    dev_md = collapse_blank_lines(render_dev_comment(dev_node)) if dev_node else ""
    general_md = collapse_blank_lines(render_blocks(gen_node)) if gen_node else ""

    abilities: list[AbilityUpdate] = []
    for ab_node in node.find_all(cls="PatchNotesAbilityUpdate"):
        ab_name_node = ab_node.find_first(cls="PatchNotesAbilityUpdate-name")
        ab_detail_node = ab_node.find_first(cls="PatchNotesAbilityUpdate-detailList")
        ab_name = clean_ws(ab_name_node.text()) if ab_name_node else ""
        ab_details = collapse_blank_lines(render_blocks(ab_detail_node)) if ab_detail_node else ""
        if ab_name or ab_details:
            abilities.append(AbilityUpdate(name=ab_name, details_md=ab_details))

    return HeroUpdate(name=name, dev_md=dev_md, general_md=general_md, abilities=abilities)


def parse_patches_from_html(
    html_text: str,
    month_ym: str,
    page_url: str,
) -> list[PatchNote]:
    root = parse_dom(html_text)
    patches: list[PatchNote] = []

    for patch_node in root.find_all(cls="PatchNotes-patch"):
        anchor_node = patch_node.find_first(cls="anchor")
        anchor_id = anchor_node.attrs.get("id", "").strip() if anchor_node else ""
        date_node = patch_node.find_first(cls="PatchNotes-date")
        date_display = clean_ws(date_node.text()) if date_node else ""
        title_node = patch_node.find_first(cls="PatchNotes-patchTitle")
        title = clean_ws(title_node.text()) if title_node else anchor_id or date_display

        date_iso = extract_date_iso(anchor_id, date_display, month_ym)
        patch_url = f"{page_url}#{anchor_id}" if anchor_id else page_url

        sections: list[PatchSection] = []
        current_hero_parent = ""
        current_map_parent = ""

        for sec_node in patch_node.find_all(cls="PatchNotes-section"):
            # Skip empty divider <div class="PatchNotes-update PatchNotes-section-...">
            if sec_node.has_class("PatchNotes-update"):
                continue

            if sec_node.has_class("PatchNotes-section-hero_update"):
                kind = "hero_update"
            elif sec_node.has_class("PatchNotes-section-map_update"):
                kind = "map_update"
            elif sec_node.has_class("PatchNotes-section-generic_update"):
                kind = "generic_update"
            else:
                kind = "other"

            title_el = sec_node.find_first(cls="PatchNotes-sectionTitle")
            sec_title = clean_ws(title_el.text()) if title_el else ""
            desc_el = sec_node.find_first(cls="PatchNotes-sectionDescription")
            desc_md = collapse_blank_lines(render_blocks(desc_el)) if desc_el else ""

            # Direct dev comments at section level (not inside hero/general item)
            sec_dev_parts: list[str] = []
            for child in sec_node.children:
                if isinstance(child, Node) and child.has_class("PatchNotes-dev"):
                    sec_dev_parts.extend(render_dev_comment(child))
            sec_dev_md = collapse_blank_lines(sec_dev_parts)

            # Determine logical parent section for role subsections (Tank/Damage/Support)
            # and map point subsections (Point A/B/C)
            parent_title = ""
            sec_title_lower = sec_title.lower()
            if kind == "generic_update":
                if any(
                    kw in sec_title_lower
                    for kw in ("hero", "stadium", "英雄", "角鬥", "角斗")
                ):
                    current_hero_parent = sec_title
                else:
                    current_hero_parent = ""
                if any(kw in sec_title_lower for kw in ("map", "地圖", "地图")):
                    current_map_parent = sec_title
                else:
                    current_map_parent = ""
            elif kind == "hero_update":
                if sec_title_lower in ROLE_SECTION_TITLES and current_hero_parent:
                    parent_title = current_hero_parent
                elif any(
                    kw in sec_title_lower
                    for kw in ("hero", "stadium", "英雄", "角鬥", "角斗")
                ):
                    current_hero_parent = sec_title
            elif kind == "map_update":
                if MAP_SUBSECTION_RE.match(sec_title) and current_map_parent:
                    parent_title = current_map_parent

            sec = PatchSection(
                kind=kind,
                title=sec_title,
                parent_title=parent_title,
                description_md=desc_md,
                dev_md=sec_dev_md,
            )

            # General updates inside section
            for gen_node in sec_node.find_all(cls="PatchNotesGeneralUpdate"):
                gt_node = gen_node.find_first(cls="PatchNotesGeneralUpdate-title")
                gd_node = gen_node.find_first(cls="PatchNotesGeneralUpdate-description")
                gdev_node = gen_node.find_first(cls="PatchNotesGeneralUpdate-dev")
                sec.general_items.append(
                    GeneralUpdateItem(
                        title=clean_ws(gt_node.text()) if gt_node else "",
                        description_md=collapse_blank_lines(render_blocks(gd_node)) if gd_node else "",
                        dev_md=collapse_blank_lines(render_dev_comment(gdev_node)) if gdev_node else "",
                        raw_description_node=gd_node,
                    )
                )

            # Hero updates inside section
            for hero_node in sec_node.find_all(cls="PatchNotesHeroUpdate"):
                sec.hero_items.append(parse_hero_update(hero_node))

            # Map updates inside section
            for map_node in sec_node.find_all(cls="PatchNotesMapUpdate"):
                mn_node = map_node.find_first(cls="PatchNotesMapUpdate-name")
                mb_node = map_node.find_first(cls="PatchNotesMapUpdate-body")
                map_name = clean_ws(mn_node.text()) if mn_node else ""
                images: list[tuple[str, str]] = []
                body_lines: list[str] = []
                if mb_node:
                    for slider in mb_node.find_all(tag="blz-comparison-slider"):
                        before_url = ""
                        after_url = ""
                        for img in slider.find_all(tag="blz-image"):
                            slot = img.attrs.get("slot", "").lower()
                            src = img.attrs.get("src", "").strip()
                            if slot == "before":
                                before_url = src
                            elif slot == "after":
                                after_url = src
                        if before_url or after_url:
                            images.append((before_url, after_url))
                    # Collect any non-slider text inside map body
                    for child in mb_node.children:
                        if isinstance(child, Node) and (
                            child.has_class("PatchNotesMapUpdate-beforeAfterText")
                            or child.tag == "blz-comparison-slider"
                        ):
                            continue
                        if isinstance(child, Node):
                            body_lines.extend(render_blocks(child))
                        elif child.strip():
                            body_lines.append(clean_ws(child))
                body_md = collapse_blank_lines(body_lines)
                if map_name or body_md or images:
                    sec.map_items.append(MapUpdateItem(name=map_name, body_md=body_md, images=images))

            sections.append(sec)

        patches.append(
            PatchNote(
                anchor_id=anchor_id,
                date_iso=date_iso,
                date_display=date_display,
                title=title,
                month_ym=month_ym,
                url=patch_url,
                sections=sections,
            )
        )

    return patches


def extract_patch_dates_index(html_text: str) -> dict[str, list[str]]:
    """Extract embedded patchNotesDates JSON ({'live': ['2026-12', ...], ...})."""
    m = re.search(r"patchNotesDates\s*=\s*(\{.*?\});", html_text, re.S)
    if not m:
        return {}
    try:
        data = json.loads(m.group(1))
        if isinstance(data, dict):
            return {k: list(v) for k, v in data.items() if isinstance(v, list)}
    except json.JSONDecodeError:
        pass
    return {}


# ---------------------------------------------------------------------------
# Network + Local Cache
# ---------------------------------------------------------------------------


def build_opener(proxy: str | None, no_proxy: bool) -> urllib.request.OpenerDirector:
    if no_proxy:
        return urllib.request.build_opener(urllib.request.ProxyHandler({}))
    if proxy:
        return urllib.request.build_opener(urllib.request.ProxyHandler({"http": proxy, "https": proxy}))
    return urllib.request.build_opener()


def http_get_text(url: str, proxy: str | None = None, no_proxy: bool = False, timeout: int = 20) -> tuple[str, str]:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        },
    )
    opener = build_opener(proxy=proxy, no_proxy=no_proxy)
    with opener.open(req, timeout=timeout) as resp:
        final_url = resp.geturl()
        raw = resp.read().decode("utf-8", errors="replace")
        return final_url, raw


def cache_path_for(locale: str, branch: str, key: str) -> Path:
    safe_loc = re.sub(r"[^A-Za-z0-9_-]", "_", locale.lower())
    safe_br = re.sub(r"[^A-Za-z0-9_-]", "_", branch.lower())
    safe_key = re.sub(r"[^A-Za-z0-9._-]", "_", key)
    return CACHE_DIR / f"{safe_loc}__{safe_br}__{safe_key}.html"


def read_cache(path: Path, ttl_hours: float) -> str | None:
    if not path.exists():
        return None
    age_hours = (time.time() - path.stat().st_mtime) / 3600.0
    if age_hours > ttl_hours:
        return None
    return path.read_text(encoding="utf-8")


def write_cache(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


class PatchClient:
    def __init__(
        self,
        locale: str = "en-us",
        branch: str = "live",
        fresh: bool = False,
        no_cache: bool = False,
        ttl_hours: float | None = None,
        proxy: str | None = None,
        no_proxy: bool = False,
    ) -> None:
        self.locale = locale.lower()
        self.branch = branch.lower()
        self.fresh = fresh
        self.no_cache = no_cache
        self.ttl_hours = ttl_hours
        self.proxy = proxy
        self.no_proxy = no_proxy
        self._index_cache: dict[str, list[str]] | None = None

    def _effective_ttl(self, month_ym: str | None) -> float:
        if self.ttl_hours is not None:
            return self.ttl_hours
        if month_ym is None:
            return 1.0  # Latest page / index: 1 hour
        now_ym = dt.datetime.now().strftime("%Y-%m")
        if month_ym >= now_ym:
            return 1.0  # Current month: 1 hour
        return 24.0 * 30.0  # Historical months: 30 days

    def page_url_for(self, month_ym: str | None = None) -> str:
        if month_ym is None:
            if self.branch == "live":
                return f"{BASE_URL}/{self.locale}/news/patch-notes/"
            return f"{BASE_URL}/{self.locale}/news/patch-notes/{self.branch}/"
        year, month = month_ym.split("-")
        return f"{BASE_URL}/{self.locale}/news/patch-notes/{self.branch}/{year}/{month}"

    def fetch_html(self, month_ym: str | None = None) -> tuple[str, str]:
        url = self.page_url_for(month_ym)
        cpath = cache_path_for(self.locale, self.branch, month_ym or "latest")
        ttl = self._effective_ttl(month_ym)

        if not self.fresh and not self.no_cache:
            cached = read_cache(cpath, ttl)
            if cached is not None:
                return url, cached

        final_url, html_text = http_get_text(url, proxy=self.proxy, no_proxy=self.no_proxy)
        if not self.no_cache:
            write_cache(cpath, html_text)
            if month_ym is None:
                idx = extract_patch_dates_index(html_text)
                if idx:
                    self._index_cache = idx
                    branch_months = idx.get(self.branch, [])
                    if branch_months:
                        write_cache(cache_path_for(self.locale, self.branch, branch_months[0]), html_text)
        return final_url, html_text

    def get_months(self) -> list[str]:
        if self._index_cache is None:
            _, html_text = self.fetch_html(None)
            self._index_cache = extract_patch_dates_index(html_text)
        return self._index_cache.get(self.branch, [])

    def get_month_patches(self, month_ym: str | None = None) -> list[PatchNote]:
        url, html_text = self.fetch_html(month_ym)
        if self._index_cache is None:
            idx = extract_patch_dates_index(html_text)
            if idx:
                self._index_cache = idx
        resolved_ym = month_ym
        if resolved_ym is None:
            months = (self._index_cache or {}).get(self.branch, [])
            resolved_ym = months[0] if months else dt.datetime.now().strftime("%Y-%m")
        return parse_patches_from_html(html_text, resolved_ym, url.split("#")[0])


# ---------------------------------------------------------------------------
# Filtering & Markdown Rendering
# ---------------------------------------------------------------------------


def resolve_hero_matchers(hero_query: str, lookup: dict[str, dict]) -> tuple[str, set[str]]:
    """Return display label and normalized candidate names for hero matching."""
    nk = normalize_key(hero_query)
    entry = lookup.get(nk)
    candidates: set[str] = {nk}
    display = hero_query
    if entry:
        display = f"{entry['english']} ({entry['chinese']})" if entry["chinese"] else entry["english"]
        for k in [entry["english"], entry["page"], *entry["aliases"]]:
            k_norm = normalize_key(k)
            if k_norm:
                candidates.add(k_norm)
    return display, candidates


def hero_matches(hero_name: str, candidates: set[str]) -> bool:
    hn = normalize_key(hero_name)
    if not hn:
        return False
    if hn in candidates:
        return True
    return any(c and (c == hn or (len(c) >= 3 and c in hn)) for c in candidates)


def extract_hero_bugfixes(gen_item: GeneralUpdateItem, candidates: set[str]) -> str:
    """Extract hero-specific subsections from 'Bug Fixes > Heroes' (<p><strong>Hero</strong></p><ul>...</ul>)."""
    node = gen_item.raw_description_node
    if node is None:
        return ""

    matched_blocks: list[str] = []
    children = [c for c in node.children if not (isinstance(c, str) and not c.strip())]
    i = 0
    while i < len(children):
        c = children[i]
        if isinstance(c, Node) and c.tag == "p":
            strong = c.find_first(tag="strong")
            p_text = clean_ws(c.text())
            if strong and clean_ws(strong.text()) == p_text and hero_matches(p_text, candidates):
                block_lines = [f"**{p_text}**"]
                j = i + 1
                while j < len(children):
                    nxt = children[j]
                    if isinstance(nxt, Node) and nxt.tag == "p":
                        nxt_strong = nxt.find_first(tag="strong")
                        if nxt_strong and clean_ws(nxt_strong.text()) == clean_ws(nxt.text()):
                            break
                    if isinstance(nxt, Node):
                        block_lines.extend(render_blocks(nxt))
                    j += 1
                matched_blocks.append(collapse_blank_lines(block_lines))
                i = j
                continue
        i += 1
    return "\n\n".join(b for b in matched_blocks if b)


def section_matches(sec: PatchSection, section_filter: str) -> bool:
    q = section_filter.strip().lower()
    if not q:
        return True
    if q in sec.title.lower() or q in sec.parent_title.lower() or q in sec.full_title.lower():
        return True
    for g in sec.general_items:
        if q in g.title.lower():
            return True
    return False


def render_hero_card(hero: HeroUpdate, heading_level: int = 3) -> list[str]:
    hashes = "#" * heading_level
    lines = [f"{hashes} {hero.name}", ""]
    if hero.dev_md:
        lines.append(hero.dev_md)
        lines.append("")
    if hero.general_md:
        lines.append(hero.general_md)
        lines.append("")
    for ab in hero.abilities:
        if ab.name:
            lines.append(f"**{ab.name}**")
        if ab.details_md:
            lines.append(ab.details_md)
        lines.append("")
    return lines


def render_patch_toc(patch: PatchNote) -> str:
    lines = [
        f"# {patch.title} (TOC)",
        f"- Date: {patch.date_iso} ({patch.date_display})",
        f"- Source: {patch.url}",
        "",
    ]
    for sec in patch.sections:
        label = sec.full_title or "(Untitled Section)"
        extras: list[str] = []
        if sec.general_items:
            gen_titles = [g.title for g in sec.general_items if g.title]
            if gen_titles:
                extras.append("Items: " + ", ".join(gen_titles))
        if sec.hero_items:
            hero_names = [h.name for h in sec.hero_items]
            extras.append(f"Heroes ({len(hero_names)}): " + ", ".join(hero_names))
        if sec.map_items:
            extras.append(f"Map visuals/entries: {len(sec.map_items)}")
        suffix = f" — {' | '.join(extras)}" if extras else ""
        lines.append(f"- **{label}**{suffix}")
    return "\n".join(lines).strip()


def render_patch_markdown(
    patch: PatchNote,
    section_filter: str | None = None,
    hero_query: str | None = None,
    hero_lookup: dict[str, dict] | None = None,
    include_images: bool = False,
) -> str:
    lines = [
        f"# {patch.title}",
        f"- Date: {patch.date_iso} ({patch.date_display})",
        f"- Source: {patch.url}",
    ]

    hero_candidates: set[str] | None = None
    if hero_query:
        display, hero_candidates = resolve_hero_matchers(hero_query, hero_lookup or {})
        lines.append(f"- Hero Filter: {display}")
    if section_filter:
        lines.append(f"- Section Filter: {section_filter}")
    lines.append("")

    matched_any = False

    for sec in patch.sections:
        if section_filter and not section_matches(sec, section_filter):
            continue

        if hero_candidates is not None:
            matched_heroes = [h for h in sec.hero_items if hero_matches(h.name, hero_candidates)]
            matched_bugfixes: list[tuple[str, str]] = []
            for g in sec.general_items:
                if g.title.lower() in ("heroes", "英雄"):
                    bf = extract_hero_bugfixes(g, hero_candidates)
                    if bf:
                        matched_bugfixes.append((g.title, bf))

            if not matched_heroes and not matched_bugfixes:
                continue

            matched_any = True
            lines.append(f"## {sec.full_title}")
            lines.append("")
            for hero in matched_heroes:
                lines.extend(render_hero_card(hero, heading_level=3))
            for gtitle, bf_md in matched_bugfixes:
                lines.append(f"### {gtitle}")
                lines.append("")
                lines.append(bf_md)
                lines.append("")
            continue

        matched_any = True
        heading = f"## {sec.full_title}" if sec.parent_title else f"## {sec.title or 'Updates'}"
        lines.append(heading)
        lines.append("")

        if sec.description_md:
            lines.append(sec.description_md)
            lines.append("")
        if sec.dev_md:
            lines.append(sec.dev_md)
            lines.append("")

        for g in sec.general_items:
            if g.title:
                lines.append(f"### {g.title}")
                lines.append("")
            if g.dev_md:
                lines.append(g.dev_md)
                lines.append("")
            if g.description_md:
                lines.append(g.description_md)
                lines.append("")

        for hero in sec.hero_items:
            lines.extend(render_hero_card(hero, heading_level=3))

        for mitem in sec.map_items:
            if mitem.name:
                lines.append(f"### {mitem.name}")
                lines.append("")
            if mitem.body_md:
                lines.append(mitem.body_md)
                lines.append("")
            if include_images and mitem.images:
                for idx, (before_url, after_url) in enumerate(mitem.images, 1):
                    lines.append(f"- Comparison {idx}: [Before]({before_url}) / [After]({after_url})")
                lines.append("")

    if not matched_any:
        lines.append("_No matching entries found in this patch._")

    return collapse_blank_lines(lines)


# ---------------------------------------------------------------------------
# CLI Commands
# ---------------------------------------------------------------------------


def summarize_patch_sections(patch: PatchNote) -> str:
    top_names: list[str] = []
    hero_count = 0
    for sec in patch.sections:
        hero_count += len(sec.hero_items)
        if not sec.parent_title and sec.title:
            if sec.title not in top_names:
                top_names.append(sec.title)
    summary = ", ".join(top_names[:5])
    if len(top_names) > 5:
        summary += f", +{len(top_names) - 5} more"
    if hero_count:
        unit = "hero entry" if hero_count == 1 else "hero entries"
        summary += f" ({hero_count} {unit})"
    return summary


def cmd_months(client: PatchClient) -> str:
    months = client.get_months()
    lines = [
        f"# Official Blizzard Overwatch Patch Archive Months ({client.branch}, {client.locale})",
        f"- Total months: {len(months)}",
        f"- Source: {client.page_url_for(None)}",
        "",
    ]
    by_year: dict[str, list[str]] = {}
    for ym in months:
        y = ym.split("-")[0]
        by_year.setdefault(y, []).append(ym)
    for y in sorted(by_year.keys(), reverse=True):
        lines.append(f"- **{y}** ({len(by_year[y])}): {', '.join(by_year[y])}")
    return "\n".join(lines)


def cmd_list(
    client: PatchClient,
    limit: int,
    month: str | None = None,
    year: str | None = None,
) -> str:
    all_months = client.get_months()
    if month:
        target_months = [month]
    elif year:
        target_months = [m for m in all_months if m.startswith(f"{year}-")]
        if not target_months:
            raise SystemExit(f"No archived months found for year {year} in branch '{client.branch}'.")
    else:
        target_months = all_months

    collected: list[PatchNote] = []
    scanned_months: list[str] = []
    for ym in target_months:
        scanned_months.append(ym)
        patches = client.get_month_patches(ym)
        collected.extend(patches)
        if not month and not year and len(collected) >= limit:
            break

    if not month and not year:
        collected = collected[:limit]

    scope = f"month={month}" if month else (f"year={year}" if year else f"latest {len(collected)}")
    lines = [
        f"# Official Blizzard Overwatch Patch Notes List ({client.branch}, {client.locale}, {scope})",
        f"- Scanned months: {', '.join(scanned_months)}",
        f"- Source: {client.page_url_for(month if month else None)}",
        "",
    ]
    for p in collected:
        summary = summarize_patch_sections(p)
        lines.append(f"- **`{p.date_iso}`** — {p.title}")
        if summary:
            lines.append(f"  - Sections: {summary}")
        lines.append(f"  - URL: {p.url}")
    return "\n".join(lines)


def resolve_target_patches(client: PatchClient, target: str) -> list[PatchNote]:
    raw = target.strip()
    if raw.lower() == "latest":
        months = client.get_months()
        if not months:
            return client.get_month_patches(None)[:1]
        for ym in months[:3]:
            patches = client.get_month_patches(ym)
            if patches:
                return [patches[0]]
        raise SystemExit("No patches found on latest archive pages.")

    # Full month dump: YYYY-MM
    if re.fullmatch(r"\d{4}-\d{2}", raw):
        patches = client.get_month_patches(raw)
        if not patches:
            raise SystemExit(f"No patches found for month {raw}.")
        return patches

    # Specific patch: YYYY-MM-DD (optionally prefixed with patch- or suffixed with #N)
    cleaned = re.sub(r"^patch-", "", raw, flags=re.I)
    idx_choice: int | None = None
    if "#" in cleaned:
        cleaned, idx_str = cleaned.split("#", 1)
        try:
            idx_choice = int(idx_str)
        except ValueError as exc:
            raise SystemExit(f"Invalid patch index suffix in '{target}'") from exc

    m = re.fullmatch(r"(\d{4})-(\d{1,2})-(\d{1,2})", cleaned)
    if not m:
        raise SystemExit(
            f"Unsupported target '{target}'. Use 'latest', 'YYYY-MM-DD' (e.g. 2026-12-08), or 'YYYY-MM'."
        )

    year, month, day = int(m.group(1)), int(m.group(2)), int(m.group(3))
    target_iso = f"{year:04d}-{month:02d}-{day:02d}"
    target_ym = f"{year:04d}-{month:02d}"

    patches = client.get_month_patches(target_ym)
    hits = [p for p in patches if p.date_iso == target_iso or p.anchor_id == f"patch-{target_iso}"]
    if not hits:
        avail = ", ".join(p.date_iso for p in patches) or "none"
        raise SystemExit(f"Patch {target_iso} not found in {target_ym}. Available in {target_ym}: {avail}")
    if idx_choice is not None:
        if idx_choice < 1 or idx_choice > len(hits):
            raise SystemExit(f"Patch index #{idx_choice} out of range (1..{len(hits)}) for {target_iso}.")
        return [hits[idx_choice - 1]]
    return hits


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Fetch official Blizzard Overwatch Patch Notes (list or full content) with local caching."
    )
    parser.add_argument(
        "target",
        nargs="?",
        help="Target patch: 'latest', 'YYYY-MM-DD' (e.g. 2026-12-08), or 'YYYY-MM' (all patches in month)",
    )
    parser.add_argument("--list", action="store_true", help="List recent official patches")
    parser.add_argument("--months", action="store_true", help="List all available archive months")
    parser.add_argument("--limit", type=int, default=15, help="Max patches to show with --list (default: 15)")
    parser.add_argument("--month", metavar="YYYY-MM", help="Filter --list to a specific month")
    parser.add_argument("--year", metavar="YYYY", help="Filter --list to a specific year")
    parser.add_argument("--toc", action="store_true", help="Show compact table of contents instead of full text")
    parser.add_argument("--section", metavar="TEXT", help="Filter sections by substring (e.g. '5v5', '6v6', 'stadium', 'bug')")
    parser.add_argument("--hero", metavar="NAME", help="Filter hero updates & hero bug fixes (supports EN/CN names)")
    parser.add_argument("--include-images", action="store_true", help="Include map before/after comparison image URLs")
    parser.add_argument("--locale", default="en-us", help="Blizzard locale: en-us (default) or zh-tw")
    parser.add_argument("--branch", default="live", choices=["live", "ptr", "experimental", "beta"], help="Patch branch (default: live)")
    parser.add_argument("--fresh", action="store_true", help="Bypass local cache and fetch fresh HTML")
    parser.add_argument("--no-cache", action="store_true", help="Do not read or write local cache")
    parser.add_argument("--ttl", type=float, default=None, help="Override cache TTL in hours (default: 1h current month / 30d archive)")
    parser.add_argument("--proxy", default=None, help="Optional HTTP proxy URL (e.g. http://127.0.0.1:1080)")
    parser.add_argument("--no-proxy", action="store_true", help="Bypass system HTTP proxy and connect directly")
    parser.add_argument("-o", "--output", metavar="PATH", help="Optional file path to write Markdown output")

    args = parser.parse_args()

    client = PatchClient(
        locale=args.locale,
        branch=args.branch,
        fresh=args.fresh,
        no_cache=args.no_cache,
        ttl_hours=args.ttl,
        proxy=args.proxy,
        no_proxy=args.no_proxy,
    )

    try:
        if args.months:
            out = cmd_months(client)
        elif args.list:
            out = cmd_list(client, limit=args.limit, month=args.month, year=args.year)
        elif args.target:
            patches = resolve_target_patches(client, args.target)
            _, lookup = load_hero_index()
            parts: list[str] = []
            for p in patches:
                if args.toc:
                    parts.append(render_patch_toc(p))
                else:
                    parts.append(
                        render_patch_markdown(
                            p,
                            section_filter=args.section,
                            hero_query=args.hero,
                            hero_lookup=lookup,
                            include_images=args.include_images,
                        )
                    )
            out = "\n\n---\n\n".join(parts)
        else:
            parser.error("Provide a target ('latest', 'YYYY-MM-DD', 'YYYY-MM'), --list, or --months.")
    except urllib.error.HTTPError as exc:
        raise SystemExit(f"HTTP error {exc.code} fetching Blizzard patch notes: {exc.reason}") from exc
    except urllib.error.URLError as exc:
        raise SystemExit(
            f"Network error fetching Blizzard patch notes: {exc.reason} (try --no-proxy or --proxy)"
        ) from exc

    if args.output:
        out_path = Path(args.output)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(out + "\n", encoding="utf-8")
        print(f"Wrote {len(out)} chars to {out_path}")
    else:
        print(out)


if __name__ == "__main__":
    main()
