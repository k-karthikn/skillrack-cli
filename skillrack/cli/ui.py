"""Rich styling for interactive output (TTY only; plain elsewhere).

Non-interactive CLI output stays plain text for piping/scripts. Rich
auto-disables color when stdout is not a terminal.
"""

from __future__ import annotations

import sys
from contextlib import contextmanager

from rich.console import Console
from rich.panel import Panel
from rich.status import Status
from rich.text import Text

def _console() -> Console:
    """Fresh console per call: respects current stdout/TTY at print time."""
    return Console()


TITLE = "bold cyan"
LABEL = "bold cyan"
MUTED = "dim"
GOOD = "bold green"
BAD = "bold red"
WARN = "bold yellow"


def is_terminal() -> bool:
    return sys.stdout.isatty()


@contextmanager
def spinner(message: str):
    """Animated status while a (slow) fetch/run is in flight."""
    if is_terminal():
        with Status(message, console=_console(), spinner="dots"):
            yield
    else:
        yield


def print_statement(detail) -> None:
    """Problem statement panel (title header + statement body)."""
    header = Text()
    header.append(f"ProgramID: {detail.program_id}", style=TITLE)
    if detail.set_title:
        header.append(f"  ·  Set: {detail.set_title}", style=MUTED)
    header.append(f"\n{detail.title}", style="bold white")
    if detail.time_limit_ms:
        header.append(f"  ·  {detail.time_limit_ms} millisecs", style=MUTED)
    out = _console()
    out.print(header)
    out.print(Panel(detail.statement or "(no statement)", border_style="dim"))


def print_profile_text(text: str) -> None:
    """Styled 'Label: value' lines on a TTY; exact plain text when piped.

    Single renderer shared by interactive Profile and `profile show`:
    same words everywhere, Rich styling only on a terminal, and no
    wrapping/reflowing when stdout is redirected to a file or pipe.
    """
    if not is_terminal():
        print(text)
        return
    out = _console()
    for line in text.splitlines():
        if ": " in line:
            label, value = line.split(": ", 1)
            out.print(Text.assemble((label + ": ", LABEL), (value, "")))
        else:
            out.print(line)


def print_result(text: str, success: bool | None) -> None:
    style = GOOD if success else BAD if success is False else WARN
    _console().print(Panel(text or "(no result text)", border_style=style, style=style))


def print_error(message: str) -> None:
    _console().print(message, style=BAD)


def print_muted(message: str) -> None:
    _console().print(message, style=MUTED)
