"""Read-only report surfaces: MCQ/code lists plus score and time analysis."""

from . import score  # noqa: F401  (stats.score == old stats_score module)
from .aggregate import (
    CODE_PATH,
    MCQ_PATH,
    CodeReportRow,
    McqDetail,
    McqQuestion,
    McqReportRow,
    StatsError,
    fetch_code_reports,
    fetch_code_summary,
    fetch_mcq_detail,
    fetch_mcq_list,
    parse_code_rows,
    parse_mcq_detail,
    parse_mcq_list,
)

__all__ = [
    "CODE_PATH",
    "MCQ_PATH",
    "CodeReportRow",
    "McqDetail",
    "McqQuestion",
    "McqReportRow",
    "StatsError",
    "fetch_code_reports",
    "fetch_code_summary",
    "fetch_mcq_detail",
    "fetch_mcq_list",
    "parse_code_rows",
    "parse_mcq_detail",
    "parse_mcq_list",
    "score",
]
