"""Watch mirrors for CLI commands (best-effort, in the browser's own session).

The watch browser logs in separately, so navigating it does not disturb the
httpx client's editor ViewState. A problem's button must be resolved BEFORE
a solving run: a passing run removes the problem from the list, after which
``find_problem`` can no longer locate it (the old post-run mirror silently
no-opped for exactly that reason). Resolve up front, pass
``final_button_id``, and mirror before the real work when live watching.
"""

from __future__ import annotations

from ..site_mirror import final_button as _final_button
from ..site_mirror import replay, warn_failure
from .context import require_client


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
                program_id=program_id)
        replay(watcher, final, level=level, category=category, track=track,
               set_index=set_index, editor=editor)
    except Exception as exc:  # noqa: BLE001 - best-effort: warn, never break
        warn_failure(exc)
