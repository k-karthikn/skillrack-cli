"""Reports shim: MCQ (stats_mcq) + code (stats_code) re-exports.

Score/time analysis lives in stats_score.py. Read-only throughout --
scheduling/joining tests is out of scope (AGENTS.md rule 7).
"""

from .stats_code import (
    CODE_PATH,
    CodeReportRow,
    fetch_code_reports,
    fetch_code_summary,
    parse_code_rows,
)
from .stats_mcq import (
    MCQ_PATH,
    McqDetail,
    McqQuestion,
    McqReportRow,
    StatsError,
    fetch_mcq_detail,
    fetch_mcq_list,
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
]
