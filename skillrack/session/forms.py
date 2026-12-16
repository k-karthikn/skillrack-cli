"""HTML form scraping for JSF pages (stdlib parser only)."""

from __future__ import annotations

from dataclasses import dataclass, field
from html.parser import HTMLParser


class FormError(RuntimeError):
    """A scraped form cannot be used for the expected post."""


@dataclass
class Form:
    id: str
    action: str | None
    method: str
    fields: list[tuple[str, str]] = field(default_factory=list)

    def field_names(self) -> list[str]:
        return [name for name, _ in self.fields]

    def as_data(self) -> dict[str, str]:
        data: dict[str, str] = {}
        for name, value in self.fields:
            data[name] = value
        return data

    def view_state(self) -> str:
        value = dict(self.fields).get("jakarta.faces.ViewState")
        if not value:
            raise FormError(
                f"form {self.id or '(unnamed)'!r} has no jakarta.faces.ViewState"
            )
        return value


class _FormParser(HTMLParser):
    """Collect <form> elements and their input/button name=value pairs."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.forms: list[Form] = []
        self._current: Form | None = None

    def handle_starttag(self, tag: str, attrs) -> None:
        attr = {k.lower(): (v if v is not None else "") for k, v in attrs}
        if tag == "form":
            self._current = Form(
                id=attr.get("id", ""),
                action=attr.get("action"),
                method=(attr.get("method") or "get").lower(),
            )
            self.forms.append(self._current)
            return
        if self._current is None:
            return
        if tag in {"input", "button", "select", "textarea"}:
            name = attr.get("name")
            if name:
                self._current.fields.append((name, attr.get("value", "")))

    def handle_endtag(self, tag: str) -> None:
        if tag == "form":
            self._current = None


def parse_forms(html: str) -> list[Form]:
    parser = _FormParser()
    parser.feed(html)
    return parser.forms


def find_form_with_field(html: str, field_name: str) -> Form | None:
    for form in parse_forms(html):
        if field_name in form.field_names():
            return form
    return None


def form_view_state(
    form: Form, error_type: type[Exception] = FormError
) -> str:
    """Return the form's ViewState, translating ``FormError`` to a domain error."""
    try:
        return form.view_state()
    except FormError as exc:
        raise error_type(str(exc)) from exc
