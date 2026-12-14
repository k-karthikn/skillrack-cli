"""Post-hoc watch mirroring for the Skillrack facade (best-effort)."""

from __future__ import annotations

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
                 problem_index, program_id, editor: bool) -> None:
    if watcher is None:
        return
    try:
        final = final_button(
            site.client, level=level, category=category, track=track,
            set_index=set_index, problem_index=problem_index,
            program_id=program_id)
        fn = watcher.mirror_to_editor if editor else watcher.mirror_to_gate
        fn(level=level, category=category, track=track,
           set_index=set_index, final_button_id=final)
        watcher.screenshot("after")
    except Exception:
        pass
