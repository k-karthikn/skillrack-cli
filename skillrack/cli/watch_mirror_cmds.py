"""Watch mirrors for CLI commands (best-effort, in the browser's own session).

The watch browser logs in separately, so navigating it does not disturb the
httpx client's editor ViewState. A problem's button must be resolved BEFORE
a solving run: a passing run removes the problem from the list, after which
``find_problem`` can no longer locate it. Resolve up front, pass
``final_button_id``, and mirror before the real work when live watching.
The resolve/replay/warn pipeline lives once in ``site_mirror``.
"""

from __future__ import annotations

from ..site_mirror import mirror_after as _mirror_after
from ..site_mirror import warn_failure
from .context import require_client


def mirror_after(watcher, *, level, category, track, set_index,
                 problem_index=None, program_id=None, editor: bool,
                 final_button_id: str | None = None) -> None:
    """Replay browse-to-problem in the watch browser (best-effort)."""
    if watcher is None:
        return
    client = None
    if final_button_id is None:
        try:
            client = require_client()
        except Exception as exc:  # noqa: BLE001 - watch is best-effort
            warn_failure(exc)
            return
        if client is None:
            return
    _mirror_after(
        client, watcher, level=level, category=category, track=track,
        set_index=set_index, problem_index=problem_index,
        program_id=program_id, editor=editor,
        final_button_id=final_button_id,
    )
