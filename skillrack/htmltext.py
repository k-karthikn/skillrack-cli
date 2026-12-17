"""Text extraction helpers built on the htmlutil DOM."""

from __future__ import annotations

import re
from html import unescape

from .htmlutil import Node, classes_of, first, iter_nodes


def cells_of(row: Node) -> list[str]:
    """Text of the direct ``td`` children of a table row."""
    return [
        text_of(child)
        for child in row.children
        if not isinstance(child, str) and child.tag == "td"
    ]


def text_of(node: Node, *, skip_labels: bool = False) -> str:
    parts: list[str] = []

    def walk(current: Node, in_label: bool) -> None:
        if current.tag in {"script", "style", "button", "select", "textarea"}:
            return
        now_label = in_label or (
            skip_labels and current.tag == "span" and "label" in classes_of(current)
        )
        if now_label:
            return
        for child in current.children:
            if isinstance(child, str):
                parts.append(child)
            else:
                walk(child, now_label)

    walk(node, False)
    # HTMLParser already decodes character references in text data.
    return re.sub(r"\s+", " ", " ".join(parts)).strip()


def raw_text(node: Node) -> str:
    """Descendant text, whitespace preserved; skips UI-chrome subtrees."""
    parts: list[str] = []

    def walk(current: Node) -> None:
        if current.tag in {"script", "style", "select", "button", "textarea"}:
            return
        for child in current.children:
            if isinstance(child, str):
                parts.append(child)
            else:
                walk(child)

    walk(node)
    lines = [line.rstrip() for line in "".join(parts).splitlines()]
    return "\n".join(lines).strip()


def header_text(card: Node) -> tuple[str, str | None]:
    """Title from the ``ui header`` div, keeping any label pill separate."""
    header = first(card, lambda n: n.tag == "div" and "header" in classes_of(n))
    if header is None:
        return "", None
    labels = [
        text_of(n)
        for n in iter_nodes(header)
        if n.tag == "span" and "label" in classes_of(n)
    ]
    label = " ".join(x for x in labels if x) or None
    return text_of(header, skip_labels=True), label


def description_of(card: Node) -> str:
    paragraph = first(card, lambda n: n.tag == "p")
    return text_of(paragraph) if paragraph is not None else ""


def html_to_text(html: str) -> str:
    """Crude tag strip, good enough for printing a JSF page."""
    text = re.sub(r"(?is)<(script|style)\b.*?</\1>", " ", html)
    text = re.sub(r"(?i)<br\s*/?>|</(p|div|tr|li|h[1-6])>", "\n", text)
    text = re.sub(r"(?s)<[^>]+>", " ", text)
    text = unescape(text)
    lines = [re.sub(r"[ \t]+", " ", line).strip() for line in text.splitlines()]
    return "\n".join(line for line in lines if line)
