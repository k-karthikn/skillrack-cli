"""Watch mirroring for the Skillrack facade (best-effort, but never silent).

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
        fn = watcher.mirror_to_editor if editor else watcher.mirror_to_gate
        fn(level=level, category=category, track=track,
           set_index=set_index, final_button_id=final)
        watcher.screenshot("after")
    except Exception as exc:  # best-effort: warn, never break the real work
        print(f"watch mirror failed (continuing without it): {exc}",
              file=sys.stderr)


def show_submitted(site, watcher, *, code: str | None = None,
                   blanks: list[str] | None = None) -> None:
    """Show what was submitted in the already-open mirror editor."""
    if watcher is None:
        return
    try:
        if blanks is not None:
            watcher.show_blanks(blanks)
        elif code is not None:
            watcher.show_code(code)
    except Exception as exc:  # best-effort display only
        print(f"watch: could not display submission: {exc}", file=sys.stderr)
