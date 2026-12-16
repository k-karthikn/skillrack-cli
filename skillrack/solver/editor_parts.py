"""Editor body extraction: free-code textarea + multifib template."""

from __future__ import annotations

import re
from html.parser import HTMLParser

from ..htmltext import text_of
from ..htmlutil import iter_nodes

SOLUTION_PANEL_ID = "solndiv"
MULTIFIB_PANEL_ID = "multifibpanel"

_SNAP_RE = re.compile(
    r'cw\("Poll","[^"]+",\{id:"([^"]+)"[^}]{0,200}?'
    r'PrimeFaces\.ab\(\{s:"([^"]+)",f:"[^"]+",p:"([^"]*)",u:"([^"]*)"',
    re.DOTALL,
)


class _TextareaFinder(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.code: str | None = None
        self._inside = False
        self._buf: list[str] = []

    def handle_starttag(self, tag, attrs) -> None:
        if tag == "textarea" and dict(attrs).get("name") == "txtCode":
            self._inside = True
            self._buf = []

    def handle_data(self, data) -> None:
        if self._inside:
            self._buf.append(data)

    def handle_endtag(self, tag) -> None:
        if tag == "textarea" and self._inside:
            self._inside = False
            self.code = "".join(self._buf)


def snapshot_config(html: str) -> tuple[str, str, str] | None:
    """(poll_id, execute, render) of the editor snapshot poll, if any."""
    for match in _SNAP_RE.finditer(html):
        poll_id, source, execute, render = match.groups()
        if "snap" in poll_id.lower() or "snap" in source.lower():
            return poll_id, execute, render
    return None


def _text_parts(node) -> list[str]:
    parts: list[str] = []
    for child in node.children:
        if isinstance(child, str):
            parts.append(child)
        else:
            parts.extend(_text_parts(child))
    return parts


def solutions_of(root) -> dict[str, str]:
    """Per-language solution code from #solndiv (View Solution panel)."""
    panel = next(
        (n for n in iter_nodes(root) if n.attrs.get("id") == SOLUTION_PANEL_ID),
        None,
    )
    if panel is None:
        return {}
    found: dict[str, str] = {}
    for node in iter_nodes(panel):
        node_id = node.attrs.get("id", "")
        if (node.tag == "div" and node_id.startswith("soln")
                and node_id != SOLUTION_PANEL_ID):
            code_node = next(
                (n for n in iter_nodes(node) if n.tag in {"pre", "code"}), None
            )
            code = "".join(_text_parts(code_node or node)).strip()
            if code:
                found[node_id[4:]] = code
    return found


def find_txtcode(html: str) -> str | None:
    finder = _TextareaFinder()
    finder.feed(html)
    return finder.code


def multifib_template(root) -> tuple[str, list[str]]:
    """Reconstruct the fill-in template ({0}..{n}) and blank field names."""
    panel = next(
        (n for n in iter_nodes(root) if n.attrs.get("id") == MULTIFIB_PANEL_ID),
        None,
    )
    if panel is None:
        return "", []
    parts: list[str] = []
    blanks: list[str] = []

    def walk(node) -> None:
        for child in node.children:
            if isinstance(child, str):
                continue
            if child.tag == "input" and child.attrs.get("type", "text") == "text":
                name = child.attrs.get("name", "")
                if name:
                    parts.append(f"{{{len(blanks)}}}")
                    blanks.append(name)
                continue
            if child.tag == "pre":
                parts.append(text_of(child))
                continue
            if child.tag == "script":
                continue
            walk(child)

    walk(panel)
    return "".join(parts), blanks
