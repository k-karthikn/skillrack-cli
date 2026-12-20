"""Team Medals (read-only scans of /faces/ui/reputation.xhtml)."""

from .fetch import fetch_medals
from .models import (
    BranchMedal,
    MedalCounts,
    MedalsError,
    MedalsResult,
    StudentMedal,
    TeamMedal,
    format_medals,
    format_student,
)
from .parse import find_filter_field, parse_student_rows, parse_summary
from .students import row_count_of, rows_per_page_of

__all__ = [
    "BranchMedal",
    "MedalCounts",
    "MedalsError",
    "MedalsResult",
    "StudentMedal",
    "TeamMedal",
    "fetch_medals",
    "find_filter_field",
    "format_medals",
    "format_student",
    "parse_student_rows",
    "parse_summary",
    "row_count_of",
    "rows_per_page_of",
]
