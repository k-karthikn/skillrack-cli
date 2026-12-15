"""Score (strength/weakness) snapshot + time-analysis questions.

Read-only: scoreanalysis renders the last computed analysis; the
``Analyse Now`` recompute control is never invoked (docs/05).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

import httpx

from ..htmlutil import first, iter_nodes, parse_html, text_of
from ..problems.nav import check_response
from ..session import find_form_with_field, html_to_text
from .mcq import StatsError

SCORE_PATH = "/faces/candidate/scoreanalysis.xhtml"
TIME_PATH = "/faces/candidate/timeanalysis.xhtml"

CORRECT_RE = re.compile(r"Correct = (\d+)")
WRONG_RE = re.compile(r"Wrong = (\d+)")


@dataclass
class TopicCard:
    name: str
    correct: int
    wrong: int
    verdict: str | None = None  # STRONG/WEAK (sub-topic cards only)


@dataclass
class ScoreAnalysis:
    previous_at: str | None
    topics: list[TopicCard] = field(default_factory=list)
    subtopics: list[TopicCard] = field(default_factory=list)


@dataclass
class TimeRow:
    question: str
    time_spent: str
    topic: str
    subtopic: str


def parse_score_analysis(html: str) -> ScoreAnalysis:
    lines = [l.strip() for l in html_to_text(html).splitlines() if l.strip()]
    previous_at = None
    topics: list[TopicCard] = []
    subtopics: list[TopicCard] = []
    section = None  # None | "topics" | "subtopics"
    current_name: str | None = None
    pending: dict = {}

    def flush(verdict: str | None = None) -> None:
        nonlocal current_name, pending
        if current_name and "correct" in pending and "wrong" in pending:
            card = TopicCard(
                name=current_name,
                correct=pending["correct"],
                wrong=pending["wrong"],
                verdict=verdict,
            )
            (subtopics if section == "subtopics" else topics).append(card)
        current_name, pending = None, {}

    for line in lines:
        if line.startswith("Previous Analysis at:"):
            previous_at = line.split(":", 1)[1].strip()
        elif line == "Topic Analysis":
            flush()
            section = "topics"
        elif line.startswith("Sub-Topic Analysis"):
            flush()
            section = "subtopics"
        else:
            correct = CORRECT_RE.fullmatch(line)
            wrong = WRONG_RE.fullmatch(line)
            if correct and current_name:
                pending["correct"] = int(correct.group(1))
            elif wrong and current_name:
                pending["wrong"] = int(wrong.group(1))
                # verdict line (if any) arrives next for subtopics
                if section != "subtopics":
                    flush()
            elif line in ("STRONG", "WEAK") and current_name:
                flush(verdict=line)
            elif section in ("topics", "subtopics") and not line.startswith(
                ("Correct", "Wrong")
            ):
                flush()
                current_name = line
    flush()
    return ScoreAnalysis(previous_at=previous_at, topics=topics, subtopics=subtopics)


def parse_time_rows(html: str) -> list[TimeRow]:
    root = parse_html(html)
    tbody = first(root, lambda n: "timeconsumingqnstbl" in n.attrs.get("id", "") and n.tag == "tbody")
    if tbody is None:
        tbody = first(root, lambda n: n.attrs.get("id", "").endswith("tbl_data"))
    rows: list[TimeRow] = []
    if tbody is None:
        return rows
    for node in iter_nodes(tbody):
        if node.tag != "tr":
            continue
        cells = [
            text_of(c)
            for c in node.children
            if not isinstance(c, str) and c.tag == "td"
        ]
        if len(cells) >= 4:
            rows.append(TimeRow(cells[0], cells[1], cells[2], cells[3]))
    return rows


def fetch_score_analysis(client: httpx.Client) -> ScoreAnalysis:
    html = check_response(client.get(SCORE_PATH), "score analysis")
    return parse_score_analysis(html)


def fetch_time_questions(
    client: httpx.Client, mins: str = "1", secs: str = "30", recent: str = "25"
) -> list[TimeRow]:
    html = check_response(client.get(TIME_PATH), "time analysis")
    form = find_form_with_field(html, "report_SUBMIT")
    if form is None:
        raise StatsError("time analysis form not found")
    data = {
        "report:j_id_3p_input": mins,
        "report:j_id_3w_input": secs,
        "report:j_id_4a_input": recent,
        "report:j_id_4l": "",
        "report_SUBMIT": "1",
        "jakarta.faces.ViewState": dict(form.fields)["jakarta.faces.ViewState"],
    }
    result_html = check_response(
        client.post(TIME_PATH, data=data), "time analysis result"
    )
    return parse_time_rows(result_html)
