"""Scheduled MCQ test routes, catalogue constants and result types.

Component ids are discovered from the live page (radio name, widget
config, button labels) -- never hard-coded here.
"""

from __future__ import annotations

from dataclasses import dataclass, field

SELF_SCHEDULE_PATH = "/faces/candidate/selfschedule.xhtml"
EXAM_PATH = "/faces/candidate/takeexamskillrack.xhtml"
EXAM_CENTER_PATH = "/faces/candidate/examcenter.xhtml"

SHOW_TESTS_LABEL = "Show Tests"
SCHEDULE_LABEL = "Schedule"

CATEGORIES = {
    "u": "Topic Test",
    "f": "Flash Test",
    "m": "Mini Test",
    "s": "Section Test",
    "w": "Practice Test",
    "t": "Technical",
    "c": "Company Specific",
}


class McqTestError(RuntimeError):
    """MCQ catalogue, scheduling or exam evaluation failed."""


@dataclass
class CatalogueTest:
    row: int
    title: str
    category: str
    level: str | None
    duration_mins: int | None
    description: str
    schedule_button: str
    page: int


@dataclass
class McqOption:
    value: str
    label: str


@dataclass
class McqQuestion:
    index: int
    label: str
    marks: str
    text: str
    options: list[McqOption] = field(default_factory=list)
    radio_name: str = ""
    clear_button: str | None = None


@dataclass
class McqInstructions:
    title: str
    duration_mins: int | None
    negative_marking: str
    section_cutoff: str
    start_button: str | None
    terms_button: str | None
    form_action: str
