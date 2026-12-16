"""Lesson text extraction: raw <pre> blocks + junk-filtered panel text."""

from __future__ import annotations

from ..htmltext import raw_text, text_of
from ..htmlutil import first, iter_nodes, parse_html

_THEME_TOKENS = {
    "ambiance", "chaos", "cobalt", "idle_fingers", "krtheme", "kr_theme",
    "merbivore", "monokai", "pastel", "solarized", "terminal", "tomorrow",
    "twilight", "vibrant", "chrome", "crimson_editor", "dawn", "dreamweaver",
    "eclipse", "github", "iplastic", "textmate", "xcode", "katzenmilch",
    "sqlserver",
}


def pre_blocks(html: str) -> list[str]:
    """Raw text of every <pre> block (example programs, indentation kept)."""
    root = parse_html(html)
    return [
        raw_text(node)
        for node in iter_nodes(root)
        if node.tag == "pre" and raw_text(node)
    ]


def clean_lines(text: str) -> str:
    """Drop UI junk lines (editor theme lists, view-mode notices)."""
    kept = []
    for line in text.splitlines():
        tokens = {t.strip(",").lower() for t in line.split()}
        if len(tokens & _THEME_TOKENS) >= 4:
            continue
        if line.strip() == "ONLY VIEW MODE":
            continue
        kept.append(line.rstrip())
    return "\n".join(kept).strip()


def panel_segments(html: str) -> str:
    """Ordered <p>/<pre> segments from the lesson panel (#code), cleaned."""
    root = parse_html(html)
    panel = first(root, lambda n: n.attrs.get("id") == "code") or root
    segments: list[str] = []

    def walk(node) -> None:
        if node.tag in {"script", "style", "select", "button", "textarea", "input"}:
            return
        if node.tag == "pre":
            text = raw_text(node)
            if text:
                segments.append(text)
            return
        if node.tag == "p":
            text = text_of(node)
            if text:
                segments.append(text)
            return
        for child in node.children:
            if not isinstance(child, str):
                walk(child)

    walk(panel)
    deduped = [s for i, s in enumerate(segments) if i == 0 or s != segments[i - 1]]
    return clean_lines("\n\n".join(deduped))
