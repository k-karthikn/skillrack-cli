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
    """Collect textareas; track whether each sits inside #codediv."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.found: list[tuple[str, str, bool]] = []
        self._divs: list[str] = []
        self._current: tuple[str, list[str], bool] | None = None

    def handle_starttag(self, tag, attrs) -> None:
        attr_map = dict(attrs)
        if tag == "div":
            self._divs.append(attr_map.get("id", ""))
        elif tag == "textarea" and self._current is None:
            name = attr_map.get("name") or attr_map.get("id") or ""
            if name:
                self._current = (name, [], "codediv" in self._divs)

    def handle_data(self, data) -> None:
        if self._current is not None:
            self._current[1].append(data)

    def handle_endtag(self, tag) -> None:
        if tag == "textarea" and self._current is not None:
            name, buf, in_codediv = self._current
            self.found.append((name, "".join(buf), in_codediv))
            self._current = None
        elif tag == "div" and self._divs:
            self._divs.pop()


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
    for name, code, _in_codediv in finder.found:
        if name == "txtCode":
            return code
    return None


def find_code_field(html: str) -> tuple[str, str] | None:
    """(field name, initial code) of the free-editor textarea.

    Most tracks name it ``txtCode``; the daily challenge/test pages use a
    generated name (e.g. ``nzqydny1797758772869``) inside ``#codediv``.
    """
    finder = _TextareaFinder()
    finder.feed(html)
    if not finder.found:
        return None
    for name, code, _in_codediv in finder.found:
        if name == "txtCode":
            return name, code
    for name, code, in_codediv in finder.found:
        if in_codediv:
            return name, code
    return None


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
