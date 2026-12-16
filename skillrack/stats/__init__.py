"""Read-only report surfaces: MCQ/code lists plus score and time analysis."""

from . import score
from .code import CODE_PATH, fetch_code_reports, fetch_code_summary
from .code_parse import CodeReportRow, CodeSummary, parse_code_rows
from .mcq import (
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
    "CodeSummary",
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
