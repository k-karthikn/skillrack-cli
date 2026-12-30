"""Read-only MCQ practice-test catalogue + scheduling over httpx.

Form/grid/button ids are discovered from the live page: the category
radio name and Show Tests button from the topic form, the datagrid id
from its widget config. See docs/04-contests-tests.md.
"""

from __future__ import annotations

import re

import httpx

from .. import nav
from ..datatable import page_payload, post_page
from ..htmltext import text_of
from ..htmlutil import (
    classes_of,
    control_text,
    find_button,
    first,
    iter_nodes,
    node_id,
    parse_html,
    widget_id,
)
from ..session import Form, find_form_with_field, form_view_state, parse_forms
from .models import (
    CATEGORIES,
    SCHEDULE_LABEL,
    SELF_SCHEDULE_PATH,
    SHOW_TESTS_LABEL,
    CatalogueTest,
    McqTestError,
)

PAGINATOR_RE = re.compile(r"rows:(\d+),rowCount:(\d+)")
LEVEL_RE = re.compile(r"Level:\s*(\S+)")
DURATION_RE = re.compile(r"Duration:\s*(\d+)\s*mins?")
ROW_ID_RE = re.compile(r":(\d+):")


def category_code(name: str) -> str:
    """Accept a radio value ('f') or a category label ('Flash Test')."""
    key = name.strip().lower()
    if key in CATEGORIES:
        return key
    for code, label in CATEGORIES.items():
        if label.lower() == key:
            return code
    raise McqTestError(
        f"unknown category {name!r} (expected one of "
        f"{', '.join(CATEGORIES)} or a category label)"
    )


def _marker(form: Form) -> str:
    marker = next((n for n, _v in form.fields if n.endswith("_SUBMIT")), "")
    return marker or (f"{form.id}_SUBMIT" if form.id else "")


def _show_tests_target(html: str) -> tuple[Form, str, str, str]:
    """(form, radio name, Show Tests button id, marker) discovered live."""
    root = parse_html(html)
    button = find_button(root, SHOW_TESTS_LABEL)
    if button is None:
        raise McqTestError("Show Tests button not found")
    button_id = node_id(button) or ""
    form = find_form_with_field(html, button_id) if button_id else None
    if form is None:
        raise McqTestError("Show Tests form not found")
    radio_name = next(
        (
            name
            for name, _v in form.fields
            if name.endswith(":options") or name == "options"
        ),
        "",
    )
    if not radio_name:
        raise McqTestError("category radio group not found on schedule page")
    return form, radio_name, button_id, _marker(form)


def _grid(html: str) -> tuple[Form, str, str]:
    """(form, datagrid id, marker) discovered from the widget config."""
    grid_id = widget_id(html, "DataGrid")
    if grid_id is None:
        node = first(
            parse_html(html),
            lambda n: "ui-datagrid" in classes_of(n) and node_id(n),
        )
        grid_id = node_id(node) if node is not None else None
    if grid_id is None:
        raise McqTestError("catalogue datagrid not found")
    root = parse_html(html)
    grid_node = first(root, lambda n: node_id(n) == grid_id)
    form_id = None
    current = grid_node
    while current is not None:
        if current.tag == "form":
            form_id = node_id(current)
            break
        current = current.parent
    form = next((f for f in parse_forms(html) if form_id and f.id == form_id), None)
    if form is None:
        raise McqTestError("catalogue datagrid form not found")
    return form, grid_id, _marker(form)


def parse_row_count(html: str) -> tuple[int, int]:
    """Return (rows per page, total cards) from the DataGrid widget config."""
    match = PAGINATOR_RE.search(html)
    if match is None:
        raise McqTestError("catalogue datagrid paginator config not found")
    return int(match.group(1)), int(match.group(2))


def _child(node, cls: str):
    return next(
        (c for c in node.children if not isinstance(c, str) and cls in classes_of(c)),
        None,
    )


def _parse_card(body, *, category: str, page: int) -> CatalogueTest | None:
    button = first(
        body,
        lambda n: (
            n.tag == "button" and control_text(n).lower() == SCHEDULE_LABEL.lower()
        ),
    )
    if button is None:
        return None
    button_id = node_id(button) or ""
    match = ROW_ID_RE.search(button_id)
    title_node = _child(body, "ui-card-title")
    if title_node is None:
        return None  # outer ui-card-body wrapper (no direct title child)
    content = _child(body, "ui-card-content")
    text = " ".join(text_of(content).split()) if content is not None else ""
    level = LEVEL_RE.search(text)
    duration = DURATION_RE.search(text)
    description = text[duration.end() :].strip() if duration else text
    description = re.sub(rf"\s*{SCHEDULE_LABEL}$", "", description).strip()
    return CatalogueTest(
        row=int(match.group(1)) if match else -1,
        title=text_of(title_node).strip(),
        category=CATEGORIES[category],
        level=level.group(1) if level else None,
        duration_mins=int(duration.group(1)) if duration else None,
        description=description,
        schedule_button=button_id,
        page=page,
    )


def parse_catalogue_page(
    html: str, category: str, *, page: int = 0
) -> list[CatalogueTest]:
    cards: list[CatalogueTest] = []
    for node in iter_nodes(parse_html(html)):
        if node.tag != "div" or "ui-card-body" not in classes_of(node):
            continue
        card = _parse_card(node, category=category, page=page)
        if card is not None:
            cards.append(card)
    return sorted(cards, key=lambda c: c.row)


def _show_tests(client: httpx.Client, category: str) -> str:
    html = nav.get_html(
        client, SELF_SCHEDULE_PATH, "MCQ self-schedule page", McqTestError
    )
    form, radio_name, button_id, marker = _show_tests_target(html)
    data = {
        radio_name: category,
        button_id: button_id,
        marker: "1",
        "jakarta.faces.ViewState": form_view_state(form, McqTestError),
    }
    return nav.check_response(
        client.post(SELF_SCHEDULE_PATH, data=data), "Show Tests", McqTestError
    )


def fetch_catalogue(
    client: httpx.Client,
    category: str = "f",
    *,
    page: int | None = None,
) -> list[CatalogueTest]:
    """Read-only catalogue for one category (all pages, or one 0-based page)."""
    code = category_code(category)
    html = _show_tests(client, code)
    rows, total = parse_row_count(html)
    if page is not None and (page < 0 or page * rows >= total):
        raise McqTestError(f"page {page} out of range (have {total} tests)")
    grid_form, grid_id, marker = _grid(html)
    view_state = grid_form.view_state()
    results: list[CatalogueTest] = []
    current = 0
    while current < total:
        page_no = current // rows
        if page_no > 0:
            fragment, view_state = post_page(
                client,
                SELF_SCHEDULE_PATH,
                page_payload(
                    grid_id,
                    view_state=view_state,
                    form_marker=marker,
                    first=current,
                    rows=rows,
                ),
                table_id=grid_id,
                error=McqTestError,
                what="catalogue paging",
            )
        else:
            fragment = html
        if page is None or page_no == page:
            results.extend(parse_catalogue_page(fragment, code, page=page_no))
        current += rows
    return results
