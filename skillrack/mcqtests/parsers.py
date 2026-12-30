"""Parsers for MCQ instructions/exam pages (labels + structure only)."""

from __future__ import annotations

import re

from ..htmltext import html_to_text, text_of
from ..htmlutil import (
    classes_of,
    control_text,
    find_button,
    first,
    iter_nodes,
    node_id,
    parse_html,
)
from ..session import find_form_with_field
from .models import (
    EXAM_CENTER_PATH,
    McqInstructions,
    McqOption,
    McqQuestion,
    McqTestError,
)

START_LABEL = "Start Test"
RESUME_LABEL = "RESUME TEST"


def _field(text: str, name: str) -> str:
    match = re.search(rf"{re.escape(name)}\s*(Yes|No|[^\n]+)", text, re.IGNORECASE)
    return match.group(1).strip() if match else ""


def parse_mcq_instructions(html: str) -> McqInstructions:
    root = parse_html(html)
    text = html_to_text(html)
    if find_button(root, RESUME_LABEL) is not None:
        raise McqTestError(
            "test is already in progress (RESUME TEST shown); "
            "finish or resume it before using the CLI"
        )
    start_node = find_button(root, START_LABEL)
    start_id = node_id(start_node) if start_node is not None else None
    terms_node = first(
        root, lambda n: n.tag == "input" and n.attrs.get("type") == "checkbox"
    )
    terms_id = node_id(terms_node) if terms_node is not None else None
    if terms_id and terms_id.endswith("_input"):
        # SelectBooleanButton: the PF widget is the wrapper element whose
        # id is the checkbox id without the "_input" suffix.
        wrapper_id = terms_id[: -len("_input")]
        if first(root, lambda n: node_id(n) == wrapper_id) is not None:
            terms_id = wrapper_id
    duration = None
    match = re.search(r"Duration\s*(\d+)\s*minutes?", text, re.IGNORECASE)
    if match:
        duration = int(match.group(1))
    form = find_form_with_field(html, start_id) if start_id else None
    action = (form.action if form else None) or EXAM_CENTER_PATH
    title = ""
    for line in text.splitlines():
        if "Test Instructions" in line:
            title = line.split(":", 1)[-1].strip()
            break
    return McqInstructions(
        title=title,
        duration_mins=duration,
        negative_marking=_field(text, "Negative Marking"),
        section_cutoff=_field(text, "Section Wise Cut-Off"),
        start_button=start_id,
        terms_button=terms_id,
        form_action=action,
    )


def parse_exam_question(html: str) -> McqQuestion | None:
    root = parse_html(html)
    row = first(root, lambda n: n.tag == "tr" and n.attrs.get("data-ri") is not None)
    if row is None:
        return None
    idx = int(row.attrs.get("data-ri", "0"))
    label = marks = qtext = ""
    for node in iter_nodes(row):
        nid = node.attrs.get("id", "")
        if nid.endswith(":name"):
            label_node = next(
                (n for n in iter_nodes(node) if n is not node and n.tag == "span"),
                None,
            )
            label = text_of(label_node) if label_node else ""
            qtext = text_of(node).replace(label, "", 1).strip()
        if "weightage" in nid:
            marks = text_of(node)
    if not label:
        match = re.match(r"^(Q\d+\))\s*([\d.]+\s*marks)?\s*(.*)", text_of(row))
        if match:
            label, marks, qtext = (
                match.group(1),
                match.group(2) or marks,
                match.group(3).strip(),
            )
    options: list[McqOption] = []
    radio_name = ""
    for node in iter_nodes(row):
        if node.tag != "input" or node.attrs.get("type") != "radio":
            continue
        radio_name = node.attrs.get("name", radio_name)
        input_id = node.attrs.get("id", "")
        lab = ""
        for candidate in iter_nodes(row):
            if candidate.tag == "label" and candidate.attrs.get("for") == input_id:
                lab = text_of(candidate)
                break
        options.append(McqOption(value=node.attrs.get("value", ""), label=lab))
    clear_node = first(
        row, lambda n: n.tag == "button" and "clear" in control_text(n).lower()
    )
    return McqQuestion(
        index=idx,
        label=label,
        marks=marks,
        text=qtext,
        options=options,
        radio_name=radio_name,
        clear_button=node_id(clear_node) if clear_node is not None else None,
    )


def parse_exam_state(html: str) -> dict[str, object]:
    question = parse_exam_question(html)
    pages: list[int] = []
    for node in iter_nodes(parse_html(html)):
        if node.tag == "a" and "ui-paginator-page" in classes_of(node):
            text = text_of(node)
            if text.isdigit():
                pages.append(int(text))
    total = max(pages) if pages else (question.index + 1 if question else 0)
    match = re.search(r"Time Left:\s*(\d+:\d+:\d+)", html_to_text(html))
    return {
        "question": question,
        "total": total,
        "time_left": match.group(1) if match else None,
    }
