"""Tiny stdlib DOM for card/button scraping of JSF pages."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from html import unescape
from html.parser import HTMLParser

_VOID_TAGS = {
    "area", "base", "br", "col", "embed", "hr", "img", "input",
    "link", "meta", "param", "source", "track", "wbr",
}


@dataclass
class Node:
    tag: str
    attrs: dict[str, str]
    children: list = field(default_factory=list)  # Node | str
    parent: Node | None = None


class _TreeParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.root = Node("#root", {})
        self._stack = [self.root]

    def _add(self, tag: str, attrs) -> Node:
        node = Node(
            tag.lower(),
            {k.lower(): (v if v is not None else "") for k, v in attrs},
            parent=self._stack[-1],
        )
        self._stack[-1].children.append(node)
        return node

    def handle_starttag(self, tag, attrs) -> None:
        node = self._add(tag, attrs)
        if tag.lower() not in _VOID_TAGS:
            self._stack.append(node)

    def handle_startendtag(self, tag, attrs) -> None:
        self._add(tag, attrs)

    def handle_endtag(self, tag) -> None:
        tag = tag.lower()
        for i in range(len(self._stack) - 1, 0, -1):
            if self._stack[i].tag == tag:
                del self._stack[i:]
                return

    def handle_data(self, data) -> None:
        if data:
            self._stack[-1].children.append(data)


def parse_html(html: str) -> Node:
    parser = _TreeParser()
    parser.feed(html)
    return parser.root


def iter_nodes(node: Node):
    yield node
    for child in node.children:
        if isinstance(child, Node):
            yield from iter_nodes(child)


def cells_of(row: Node) -> list[str]:
    """Text of the direct ``td`` children of a table row."""
    return [
        text_of(child)
        for child in row.children
        if not isinstance(child, str) and child.tag == "td"
    ]


def rows_of(tbody: Node) -> list[Node]:
    """All ``tr`` descendants of a table body, in document order."""
    return [node for node in iter_nodes(tbody) if node.tag == "tr"]


def rows_where(html: str, pred) -> list[Node]:
    """``tr`` rows under the first node matching ``pred`` (empty if none)."""
    tbody = first(parse_html(html), pred)
    return [] if tbody is None else rows_of(tbody)


def classes_of(node: Node) -> set[str]:
    return set(node.attrs.get("class", "").split())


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
    return re.sub(r"\s+", " ", unescape(" ".join(parts))).strip()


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


def first(node: Node, pred) -> Node | None:
    for candidate in iter_nodes(node):
        if pred(candidate):
            return candidate
    return None


def card_of(node: Node) -> Node | None:
    current: Node | None = node
    while current is not None:
        classes = classes_of(current)
        if "ui-card" in classes or "card" in classes:
            return current
        current = current.parent
    return None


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
