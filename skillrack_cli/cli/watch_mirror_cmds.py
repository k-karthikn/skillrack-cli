"""Post-hoc watch mirrors for CLI commands (best-effort, after httpx work).

Mirroring *during* an httpx operation corrupts its server-side view
(browser clicks on the same account invalidate the editor ViewState),
so mirrors always run after the real command has finished.
"""

from __future__ import annotations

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
                 problem_index=None, program_id=None, editor: bool) -> None:
    """Replay browse-to-problem in the watch browser (best-effort)."""
    if watcher is None:
        return
    try:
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
    except Exception:
        pass
