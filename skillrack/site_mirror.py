"""Watch mirroring helpers (best-effort, but never silent).

The browser runs its own login session, so navigating it does not disturb
the httpx client's editor ViewState. A problem's button id must be resolved
*before* a solving run: a passing run removes the problem from the list, so
looking it up afterwards fails (and previously failed silently, leaving the
browser on the home page). Callers resolve via ``final_button`` up front and
pass ``final_button_id`` in.
"""

from __future__ import annotations

import sys

from . import problems
from .problems.learn import course_html, parse_chapters


def final_button(client, *, level, category, track, set_index,
                 problem_index, program_id) -> str:
    if level == 1:
        chapters = parse_chapters(course_html(client, category, track))
        return problems.pick(chapters, set_index, "chapter").button_id
    problem, _vs = problems.find_problem(
        client, level, category, track, set_index,
        problem_index=problem_index, program_id=program_id)
    return problem.button_id


def resolve_button(site, *, level, category, track, set_index,
                   problem_index, program_id) -> str | None:
    """Pre-resolve a problem button; None if the lookup fails.

    The following mirror re-resolves and warns, so the failure is reported
    once, by the code that can actually continue without the button.
    """
    try:
        return site.problem_button(
            level, category, track, set_index,
            problem_index=problem_index, program_id=program_id)
    except Exception:  # noqa: BLE001 - duck-typed site; any lookup failure
        return None


def replay(watcher, final_button_id: str, *, level, category, track,
           set_index, editor: bool) -> None:
    """Drill the watch browser to the problem (or its editor) and screenshot."""
    fn = watcher.mirror_to_editor if editor else watcher.mirror_to_gate
    fn(level=level, category=category, track=track,
       set_index=set_index, final_button_id=final_button_id)
    watcher.screenshot("after")


def warn_failure(exc: Exception) -> None:
    print(f"watch mirror failed (continuing without it): {exc}", file=sys.stderr)


def mirror_after(site, watcher, *, level, category, track, set_index,
                 problem_index, program_id, editor: bool,
                 final_button_id: str | None = None) -> None:
    if watcher is None:
        return
    try:
        final = final_button_id or final_button(
            site.client, level=level, category=category, track=track,
            set_index=set_index, problem_index=problem_index,
            program_id=program_id)
        replay(watcher, final, level=level, category=category, track=track,
               set_index=set_index, editor=editor)
    except Exception as exc:  # noqa: BLE001 - best-effort: warn, never break
        warn_failure(exc)


def show_submitted(watcher, *, code: str | None = None,
                   blanks: list[str] | None = None) -> None:
    """Show what was submitted in the already-open mirror editor."""
    if watcher is None:
        return
    try:
        if blanks is not None:
            watcher.show_blanks(blanks)
        elif code is not None:
            watcher.show_code(code)
    except Exception as exc:  # noqa: BLE001 - best-effort display only
        print(f"watch: could not display submission: {exc}", file=sys.stderr)
