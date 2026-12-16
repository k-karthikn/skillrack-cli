"""Facade View Solution fetch: mirror live, then open the editor read-only."""

from __future__ import annotations

from . import solver
from .site_mirror import resolve_button


def fetch_solution(site, watcher, level, category, track, set_index, *,
                   problem_index, program_id, lang, captcha_answer,
                   captcha_prompt, captcha_out, captcha_dir) -> dict[str, str]:
    """Mirror to the editor first (own session), then read its solutions.

    The button is resolved pre-open while the problem still exists in the
    list; mirroring failures warn (inside ``site.mirror``) and never block
    the read. Nothing is saved or run.
    """
    if watcher is not None:
        final = resolve_button(
            site, level=level, category=category, track=track,
            set_index=set_index, problem_index=problem_index,
            program_id=program_id)
        site.mirror(watcher, level, category, track, set_index,
                    problem_index=problem_index, program_id=program_id,
                    final_button_id=final)
    result = solver.view_solution(
        site.client, level, category, track, set_index,
        problem_index=problem_index, program_id=program_id, lang=lang,
        captcha_answer=captcha_answer, captcha_prompt=captcha_prompt,
        captcha_out=captcha_out, captcha_dir=captcha_dir)
    site.save()
    return result
