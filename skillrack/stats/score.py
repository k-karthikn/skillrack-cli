"""Score (strength/weakness) snapshot + time-analysis questions.

Read-only: scoreanalysis renders the last computed analysis; the
``Analyse Now`` recompute control is never invoked (docs/05).
"""

from __future__ import annotations

from dataclasses import dataclass

import httpx

from ..htmltext import cells_of
from ..htmlutil import first, parse_html, rows_of, rows_where
from ..httputil import check_response
from ..session import find_form_with_field, form_view_state
from .mcq import StatsError
from .score_parse import ScoreAnalysis, parse_score_analysis

SCORE_PATH = "/faces/candidate/scoreanalysis.xhtml"
TIME_PATH = "/faces/candidate/timeanalysis.xhtml"
# JSF component ids (live-verified; docs/05).
TIME_FORM_MARKER = "report_SUBMIT"
TIME_MINUTES_INPUT = "report:j_id_3p_input"
TIME_SECONDS_INPUT = "report:j_id_3w_input"
TIME_RECENT_INPUT = "report:j_id_4a_input"
TIME_SHOW_BUTTON = "report:j_id_4l"
TIME_TABLE_ID = "timeconsumingqnstbl"
FALLBACK_TABLE_SUFFIX = "tbl_data"


@dataclass
class TimeRow:
    question: str
    time_spent: str
    topic: str
    subtopic: str


def parse_time_rows(html: str) -> list[TimeRow]:
    target = first(
        parse_html(html),
        lambda n: n.tag == "tbody" and TIME_TABLE_ID in n.attrs.get("id", ""),
    )
    if target is not None:
        rows = rows_of(target)
    else:
        rows = rows_where(
            html, lambda n: n.attrs.get("id", "").endswith(FALLBACK_TABLE_SUFFIX)
        )
    result: list[TimeRow] = []
    for node in rows:
        cells = cells_of(node)
        if len(cells) >= 4:
            result.append(TimeRow(cells[0], cells[1], cells[2], cells[3]))
    return result


def fetch_score_analysis(client: httpx.Client) -> ScoreAnalysis:
    html = check_response(client.get(SCORE_PATH), "score analysis", StatsError)
    return parse_score_analysis(html)


def fetch_time_questions(
    client: httpx.Client, mins: str = "1", secs: str = "30", recent: str = "25"
) -> list[TimeRow]:
    html = check_response(client.get(TIME_PATH), "time analysis", StatsError)
    form = find_form_with_field(html, TIME_FORM_MARKER)
    if form is None:
        raise StatsError("time analysis form not found")
    data = {
        TIME_MINUTES_INPUT: mins,
        TIME_SECONDS_INPUT: secs,
        TIME_RECENT_INPUT: recent,
        TIME_SHOW_BUTTON: "",
        TIME_FORM_MARKER: "1",
        "jakarta.faces.ViewState": form_view_state(form, StatsError),
    }
    result_html = check_response(
        client.post(TIME_PATH, data=data), "time analysis result", StatsError
    )
    return parse_time_rows(result_html)
