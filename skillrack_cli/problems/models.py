"""Read-only problem browsing: routes, regexes, and result dataclasses."""

from __future__ import annotations

import re
from dataclasses import dataclass

TRACKS_HOME_PATH = "/faces/candidate/trackshome.xhtml"
GROUP_PATH = "/faces/candidate/codeprogramgroup.xhtml"
CODE_PROGRAM_PATH = "/faces/candidate/codeprogram.xhtml"
VALID_LEVELS = (1, 2, 3, 4, 5, 6)  # Prime (100) removed: plan not needed (docs/10-manual-tests.md)

CATEGORY_BUTTON_RE = re.compile(r"^pkglistform:cttbl:(\d+):j_id_41$")
TRACK_BUTTON_RE = re.compile(r"^pkglistform:j_id_49:(\d+):j_id_4h$")
SET_BUTTON_RE = re.compile(r"^cttbl:(\d+):j_id_4u$")
PROBLEM_BUTTON_RE = re.compile(r"^pctbl:(\d+):j_id_5w$")
PROGRAM_ID_RE = re.compile(r"ProgramID-\s*(\d+)")
TIME_LIMIT_RE = re.compile(r"Max Execution Time Limit:\s*(\d+)")
PROBLEM_TITLE_RE = re.compile(r"^(.*?)\s*\(Id-(\d+)\)\s*$")


class ProblemsError(RuntimeError):
    """Navigation failed (stale view, bad index, unexpected page shape)."""


@dataclass
class Level:
    label: str
    lev: int | None
    href: str


@dataclass
class Category:
    index: int
    title: str
    description: str
    label: str | None
    button_id: str


@dataclass
class Track:
    index: int
    title: str
    description: str
    button_id: str


@dataclass
class ProgramSet:
    index: int
    title: str
    language: str | None
    challenges_count: int | None
    button_id: str
    status: str | None = None  # tutorials: "learning" | "completed"


@dataclass
class Problem:
    index: int
    title: str
    program_id: int | None
    solved_by: int | None
    button_id: str


@dataclass
class Chapter:
    index: int  # global position across both course tabs, DOM order
    title: str
    language: str | None
    units: int | None
    status: str  # "learning" | "completed"
    button_id: str


@dataclass
class ProblemDetail:
    program_id: int | None
    title: str
    set_title: str | None
    time_limit_ms: int | None
    statement: str
    captcha_present: bool
    captcha_png: bytes | None
