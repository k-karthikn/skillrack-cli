"""Tiny stdlib DOM for card/button scraping of JSF pages."""

from __future__ import annotations

import base64
import binascii
import re
from dataclasses import dataclass, field
from html.parser import HTMLParser

_VOID_TAGS = {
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


def rows_of(tbody: Node) -> list[Node]:
    """All ``tr`` descendants of a table body, in document order."""
    return [node for node in iter_nodes(tbody) if node.tag == "tr"]


def rows_where(html: str, pred) -> list[Node]:
    """``tr`` rows under the first node matching ``pred`` (empty if none)."""
    tbody = first(parse_html(html), pred)
    return [] if tbody is None else rows_of(tbody)


def classes_of(node: Node) -> set[str]:
    return set(node.attrs.get("class", "").split())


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


def control_text(node: Node) -> str:
    """All text under a node, button subtrees included (unlike ``text_of``)."""
    parts: list[str] = []

    def walk(current: Node) -> None:
        for child in current.children:
            if isinstance(child, str):
                parts.append(child)
            elif child.tag not in {"script", "style"}:
                walk(child)

    walk(node)
    return " ".join(" ".join(parts).split())


def find_button(root: Node, label: str) -> Node | None:
    """First button/input whose visible label matches (case-insensitive)."""
    wanted = label.strip().lower()
    for node in iter_nodes(root):
        if node.tag == "button":
            text = control_text(node)
        elif node.tag == "input":
            text = node.attrs.get("value", "")
        else:
            continue
        if text.strip().lower() == wanted:
            return node
    return None


def node_id(node: Node) -> str | None:
    """Component id of a control: its ``id`` attr, else its ``name``."""
    return node.attrs.get("id") or node.attrs.get("name") or None


def decode_png_data_uri(src: str) -> bytes | None:
    """Decode a ``data:image/png;base64,...`` URI (padding may be omitted)."""
    if "," not in src:
        return None
    payload = "".join(src.split(",", 1)[1].split())
    payload += "=" * (-len(payload) % 4)
    try:
        return base64.b64decode(payload, validate=True)
    except (binascii.Error, ValueError):
        return None


def widget_id(html: str, widget: str) -> str | None:
    """Component id from a ``PrimeFaces.cw("<widget>", ..., {id:"..."})`` config."""
    match = re.search(
        rf'PrimeFaces\.cw\("{re.escape(widget)}"[^)]*?\{{id:"([^"]+)"', html
    )
    return match.group(1) if match else None
