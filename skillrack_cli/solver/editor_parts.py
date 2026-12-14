"""Editor body extraction: free-code textarea + multifib template."""

from __future__ import annotations

from html.parser import HTMLParser

from ..htmlutil import iter_nodes, text_of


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


import re as _re

_SNAP_RE = _re.compile(
    r'cw\("Poll","[^"]+",\{id:"([^"]+)"[^}]{0,200}?'
    r'PrimeFaces\.ab\(\{s:"([^"]+)",f:"[^"]+",p:"([^"]*)",u:"([^"]*)"',
    _re.S,
)


def snapshot_config(html: str) -> tuple[str, str, str] | None:
    """(poll_id, execute, render) of the editor snapshot poll, if any."""
    for match in _SNAP_RE.finditer(html):
        poll_id, source, execute, render = match.groups()
        if "snap" in poll_id.lower() or "snap" in source.lower():
            return poll_id, execute, render
    return None


def solutions_of(root) -> dict[str, str]:
    """Per-language solution code from #solndiv (View Solution panel)."""
    panel = next(
        (n for n in iter_nodes(root) if n.attrs.get("id") == "solndiv"), None
    )
    if panel is None:
        return {}
    found: dict[str, str] = {}
    for node in iter_nodes(panel):
        node_id = node.attrs.get("id", "")
        if node.tag == "div" and node_id.startswith("soln") and node_id != "solndiv":
            code_node = next(
                (n for n in iter_nodes(node) if n.tag in {"pre", "code"}), None
            )
            target = code_node or node
            parts: list[str] = []

            def walk(current) -> None:
                for child in current.children:
                    if isinstance(child, str):
                        parts.append(child)
                    else:
                        walk(child)

            walk(target)
            code = "".join(parts).strip()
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
        (n for n in iter_nodes(root) if n.attrs.get("id") == "multifibpanel"), None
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
                    parts.append("{%d}" % len(blanks))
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
