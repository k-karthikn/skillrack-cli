"""Completed-chapter harvest: every unit's solution code via the
summary unit selector (read-only; docs/06-programs-courses.md)."""

from __future__ import annotations

from dataclasses import dataclass

import httpx

from ..htmltext import html_to_text, text_of
from ..htmlutil import first, iter_nodes, parse_html
from ..partial import PartialResponseError, partial_updates, viewstate_of_partial
from ..session import find_form_with_field, form_view_state
from ..solver.editor_parts import find_txtcode
from .learn import (
    TUTORPROGRAMSUMMARY_PATH,
    UNIT_SELECT_ID,
    UNIT_SELECT_SOURCE,
    open_chapter,
)
from .models import Chapter, ProblemsError
from .nav import check_response


@dataclass
class UnitOption:
    value: str
    label: str
    selected: bool = False


@dataclass
class UnitLesson:
    label: str
    code: str
    statement: str


def parse_units(html: str) -> list[UnitOption]:
    root = parse_html(html)
    select = first(
        root,
        lambda n: n.tag == "select" and n.attrs.get("id") == UNIT_SELECT_ID,
    )
    if select is None:
        return []
    return [
        UnitOption(
            value=node.attrs.get("value", ""),
            label=text_of(node),
            selected="selected" in node.attrs,
        )
        for node in iter_nodes(select)
        if node.tag == "option"
    ]


def _statement_after_label(full_text: str, label: str) -> str:
    idx = full_text.rfind(label)
    if idx < 0:
        return full_text.strip()
    return full_text[idx + len(label):].strip()


def _lesson(label: str, source_html: str) -> UnitLesson:
    return UnitLesson(
        label=label,
        code=find_txtcode(source_html) or "",
        statement=_statement_after_label(html_to_text(source_html), label),
    )


def _switch_unit(
    client: httpx.Client,
    action: str,
    unit_value: str,
    initial_code: str,
    view_state: str,
) -> tuple[str, str]:
    data = {
        "jakarta.faces.partial.ajax": "true",
        "jakarta.faces.source": UNIT_SELECT_SOURCE,
        "jakarta.faces.behavior.event": "change",
        "jakarta.faces.partial.execute": UNIT_SELECT_SOURCE,
        "jakarta.faces.partial.render": "code",
        UNIT_SELECT_ID: unit_value,
        "txtCode": initial_code,
        "code_SUBMIT": "1",
        "jakarta.faces.ViewState": view_state,
    }
    xml_text = check_response(client.post(action, data=data), "unit switch")
    try:
        updates = partial_updates(xml_text)
        next_view_state = viewstate_of_partial(xml_text, view_state)
    except PartialResponseError as exc:
        raise ProblemsError(str(exc)) from exc
    return next_view_state, updates.get("code", "")


def harvest_completed(
    client: httpx.Client, category_index: int, track_index: int, chapter_index: int
) -> tuple[Chapter, list[UnitLesson]]:
    """All units of a completed chapter: (label, solution code, statement)."""
    chapter, html = open_chapter(client, category_index, track_index, chapter_index)
    if "capval" in html:
        raise ProblemsError("chapter is not a completed summary (in-progress gate)")
    units = parse_units(html)
    if not units:
        raise ProblemsError("no unit selector on summary page")
    form = find_form_with_field(html, UNIT_SELECT_ID)
    if form is None:
        raise ProblemsError("summary form not found")
    view_state = form_view_state(form, ProblemsError)
    selected = next((u for u in units if u.selected), units[0])
    lessons: dict[str, UnitLesson] = {
        selected.value: _lesson(selected.label, html)
    }
    current_code = lessons[selected.value].code
    action = form.action or TUTORPROGRAMSUMMARY_PATH
    for unit in units:
        if unit.value in lessons:
            continue
        view_state, fragment = _switch_unit(
            client, action, unit.value, current_code, view_state
        )
        lesson = _lesson(unit.label, fragment)
        lessons[unit.value] = lesson
        current_code = lesson.code
    return chapter, [lessons[u.value] for u in units]
