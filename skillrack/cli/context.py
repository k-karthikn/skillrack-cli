"""Shared CLI context: program name, failure printing, session clients.

``guarded`` wraps the read-only command boilerplate (require a client, map
network/auth errors to exit codes, save cookies); ``open_editor_guarded``
does the same for editor-opening commands.
"""

from __future__ import annotations

import getpass
import sys

import httpx

from .. import credentials, daily, problems, session, solver
from .captcha_prompt import prompt_for_captcha

PROG = "skillrack-cli"


def fail(message: str, code: int = 1) -> int:
    print(f"{PROG}: {message}", file=sys.stderr)
    return code


def client() -> httpx.Client:
    return session.new_client(session.saved_base_url())


def stored_secret(ask: bool) -> str | None:
    password = credentials.get_password()
    if password:
        return password
    if not ask:
        return None
    return getpass.getpass("SkillRack password: ")


def session_client() -> tuple[httpx.Client, session.Account | None]:
    """A client that is actually authenticated, even if login moved hosts."""
    http_client = client()
    username = credentials.saved_username()
    password = credentials.get_password(username)
    account = session.ensure_session(http_client, username, password)
    return http_client, account


def require_client() -> httpx.Client | None:
    """An authenticated httpx client, or None when there is no session."""
    http_client, account = session_client()
    return http_client if account is not None else None


def save_session(http_client: httpx.Client) -> None:
    """Persist the refreshed cookie jar; a write failure only warns.

    The command itself already succeeded, so an unwritable config dir must
    not turn into a traceback (or a false failure exit code).
    """
    try:
        session.save_cookies(http_client)
    except OSError as exc:
        print(f"{PROG}: warning: could not save session cookies: {exc}",
              file=sys.stderr)


def own_roll() -> str | None:
    """The account roll id (before @) used to mark 'you' on leaderboards."""
    saved = credentials.saved_username() or ""
    return saved.split("@")[0] if saved else None


def guarded(action, errors: tuple[type[Exception], ...] = ()):
    """Run a read-only authenticated call; return (result, exit_code)."""
    try:
        http_client = require_client()
    except httpx.HTTPError as exc:
        return None, fail(f"network error: {exc}")
    except (session.AuthError, *errors) as exc:
        return None, fail(str(exc))
    if http_client is None:
        return None, fail("not logged in -- run 'login' first")
    try:
        result = action(http_client)
    except httpx.HTTPError as exc:
        return None, fail(f"network error: {exc}")
    except (session.AuthError, *errors) as exc:
        return None, fail(str(exc))
    save_session(http_client)
    return result, 0


def open_editor_guarded(
    require, args, opener=None
) -> tuple[httpx.Client | None, solver.Editor | None, int]:
    """Resolve a client, open the solver editor, save cookies.

    ``require`` is the command module's ``require_client`` (passed in so
    tests keep patching it there). ``opener(client)`` overrides the
    problems drill-down (daily commands pass their own opener).
    Returns (client, editor, exit_code); client/editor are None when
    exit_code is non-zero.
    """
    try:
        http_client = require()
    except httpx.HTTPError as exc:
        return None, None, fail(f"network error: {exc}")
    except session.AuthError as exc:
        return None, None, fail(str(exc))
    if http_client is None:
        return None, None, fail("not logged in -- run 'login' first")
    try:
        if opener is not None:
            editor = opener(http_client)
        else:
            editor = solver.open_editor(
                http_client, args.level, args.category, args.track, args.set_index,
                problem_index=args.problem, program_id=args.program_id,
                captcha_answer=args.captcha, captcha_prompt=prompt_for_captcha,
                captcha_out=args.captcha_out,
                captcha_dir=getattr(args, "captcha_dir", None),
            )
    except httpx.HTTPError as exc:
        return None, None, fail(f"network error: {exc}")
    except (solver.SolverError, problems.ProblemsError, daily.DailyError,
            session.AuthError) as exc:
        return None, None, fail(str(exc))
    save_session(http_client)
    return http_client, editor, 0
