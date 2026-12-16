"""MCQ scored-exam reports: list + detail (read-only; docs/05)."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

import httpx

from ..htmlutil import cells_of, rows_where
from ..problems.nav import check_response
from ..session import find_form_with_field, html_to_text

MCQ_PATH = "/faces/candidate/reportcenter.xhtml"
# JSF component ids (live-verified; docs/05).
EXAM_FORM_MARKER = "exam_SUBMIT"
EXAM_VIEW_BUTTON = "exam:tbl:{row}:j_id_40"
LIST_TABLE_SUFFIX = "tbl_data"
Q_TABLE_SUFFIX = "qlist_tbl_data"

REFID_RE = re.compile(r"REFID:\s*(\d+)")
Q_CELL_RE = re.compile(r"\(REF=(\d+)\)\s*:\s*(.*)")
Q_LABEL_RE = re.compile(r"^(Q\d+\))\s*(.*)$")


class StatsError(RuntimeError):
    pass


@dataclass
class McqReportRow:
    index: int
    name: str
    refid: str | None
    score: str
    date: str


@dataclass
class McqQuestion:
    label: str
    secs: str
    score: str
    refid: str | None
    text: str


@dataclass
class McqDetail:
    name: str
    summary_lines: list[str] = field(default_factory=list)
    questions: list[McqQuestion] = field(default_factory=list)


def _table(html: str, suffix: str):
    return rows_where(html, lambda n: n.attrs.get("id", "").endswith(suffix))


def parse_mcq_list(html: str) -> list[McqReportRow]:
    rows: list[McqReportRow] = []
    for index, tr in enumerate(_table(html, LIST_TABLE_SUFFIX)):
        cells = cells_of(tr)
        if len(cells) < 3:
            continue
        ref = REFID_RE.search(cells[0])
        parts = [
            p.strip()
            for p in REFID_RE.sub("", cells[0]).split("|")
            if p.strip() and p.strip() != "View"
        ]
        name = re.sub(r"\s+", " ", parts[0]).strip() if parts else ""
        score = re.sub(r"\s+View$", "", cells[1]).strip()
        rows.append(
            McqReportRow(
                index=index, name=name,
                refid=ref.group(1) if ref else None,
                score=score, date=cells[2],
            )
        )
    return rows


def parse_mcq_detail(html: str) -> McqDetail:
    lines = [
        line.strip() for line in html_to_text(html).splitlines() if line.strip()
    ]
    summary: list[str] = []
    name = ""
    for line in lines:
        if line.startswith((
            "Total TIme", "Total Time", "Scored Date/Time",
            "Time Consumed", "Percentage Score", "EXCELLENT",
        )) or "Keep it Up" in line:
            summary.append(line)
    for line in lines:
        if " - " in line and len(line) < 80 and "Score Report" not in line:
            name = line
            break
    questions: list[McqQuestion] = []
    for tr in _table(html, Q_TABLE_SUFFIX):
        cells = cells_of(tr)
        if len(cells) < 3:
            continue
        label_match = Q_LABEL_RE.match(cells[0])
        if not label_match:
            continue  # options sub-rows have no Q<n> label
        ref_match = Q_CELL_RE.search(cells[2])
        questions.append(
            McqQuestion(
                label=label_match.group(1),
                secs=label_match.group(2).strip(),
                score=cells[1],
                refid=ref_match.group(1) if ref_match else None,
                text=ref_match.group(2) if ref_match else cells[2],
            )
        )
    if name.startswith("Exam Name:"):
        name = name.split(":", 1)[1].strip()
    return McqDetail(name=name, summary_lines=summary, questions=questions)


def fetch_mcq_list(client: httpx.Client) -> list[McqReportRow]:
    html = check_response(client.get(MCQ_PATH), "mcq reports")
    return parse_mcq_list(html)


def fetch_mcq_detail(client: httpx.Client, row_index: int) -> McqDetail:
    html = check_response(client.get(MCQ_PATH), "mcq reports")
    form = find_form_with_field(html, EXAM_FORM_MARKER)
    if form is None:
        raise StatsError("mcq report form not found")
    button = EXAM_VIEW_BUTTON.format(row=row_index)
    data = {
        button: button,
        EXAM_FORM_MARKER: "1",
        "jakarta.faces.ViewState": dict(form.fields)["jakarta.faces.ViewState"],
    }
    detail_html = check_response(client.post(MCQ_PATH, data=data), "mcq detail")
    return parse_mcq_detail(detail_html)
