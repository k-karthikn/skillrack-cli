"""Solver result types and run-result markers."""

from __future__ import annotations

from dataclasses import dataclass, field


class SolverError(RuntimeError):
    """Solver navigation/execution failed."""


# Re-exported for back-compat; canonical definition in skillrack_cli.partial.
from ..partial import TERMINAL_MARKERS  # noqa: E402,F401


@dataclass
class Language:
    value: str
    label: str


@dataclass
class Editor:
    kind: str  # "free" (txtCode/Ace) | "multifib" (fill-in-the-blanks)
    view_state: str
    action: str
    languages: list[Language] = field(default_factory=list)
    selected_language: str | None = None
    code_field: str | None = None  # free editors: txtCode textarea name
    initial_code: str = ""  # free: template; multifib: template with {0}..{n}
    blank_fields: list[str] = field(default_factory=list)
    save_button: str | None = None
    run_button: str | None = None
    custom_toggle: str | None = None  # component id, e.g. "customtc"
    # PrimeFaces Ajax wiring lifted from the buttons' own onclick handlers
    # (execute/render search expressions differ per track).
    run_execute: str | None = None
    run_render: str | None = None
    save_execute: str | None = None
    form_fields: dict[str, str] = field(default_factory=dict)
    # Snapshot poll (free editors): Run/Save evaluate the server-side
    # snapshot, so it must be posted before them (verified live).
    snapshot_poll: str | None = None
    snapshot_execute: str | None = None
    snapshot_render: str | None = None
    # View Solution content rendered in the editor page (#solndiv),
    # keyed by language label (C/Java/Python3/CPP23) when permitted.
    solutions: dict[str, str] = field(default_factory=dict)


@dataclass
class RunResult:
    text: str
    success: bool | None  # None = terminal but unclassified
    custom: bool = False
    polls: int = 0
