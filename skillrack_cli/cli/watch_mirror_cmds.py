"""Watch mirrors for CLI commands (best-effort, in the browser's own session).

The watch browser logs in separately, so navigating it does not disturb the
httpx client's editor ViewState. A problem's button must be resolved BEFORE
a solving run: a passing run removes the problem from the list, after which
``find_problem`` can no longer locate it (the old post-run mirror silently
no-opped for exactly that reason). Resolve up front, pass
``final_button_id``, and mirror before the real work when live watching.
"""

from __future__ import annotations

import sys

from .. import problems
from ..problems.learn import course_html, parse_chapters
from .context import require_client


def _final_button(client, *, level, category, track, set_index,
                  problem_index, program_id) -> str:
    if level == 1:
        chapters = parse_chapters(course_html(client, category, track))
        return problems.pick(chapters, set_index, "chapter").button_id
    problem, _vs = problems.find_problem(
        client, level, category, track, set_index,
        problem_index=problem_index, program_id=program_id,
    )
    return problem.button_id


def mirror_after(watcher, *, level, category, track, set_index,
                 problem_index=None, program_id=None, editor: bool,
                 final_button_id: str | None = None) -> None:
    """Replay browse-to-problem in the watch browser (best-effort)."""
    if watcher is None:
        return
    try:
        final = final_button_id
        if final is None:
            client = require_client()
            if client is None:
                return
            final = _final_button(
                client, level=level, category=category, track=track,
                set_index=set_index, problem_index=problem_index,
                program_id=program_id,
            )
        if editor:
            watcher.mirror_to_editor(
                level=level, category=category, track=track,
                set_index=set_index, final_button_id=final,
            )
        else:
            watcher.mirror_to_gate(
                level=level, category=category, track=track,
                set_index=set_index, final_button_id=final,
            )
        watcher.screenshot("after")
    except Exception as exc:  # best-effort: warn, never break the real work
        print(f"watch mirror failed (continuing without it): {exc}",
              file=sys.stderr)
