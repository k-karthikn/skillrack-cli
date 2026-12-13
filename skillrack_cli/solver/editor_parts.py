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
