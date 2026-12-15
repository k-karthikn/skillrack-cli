"""One real solve: mirror live -> open (captcha) -> match payload -> Run.

Split out of solve_easy_*.py to keep every file small. This mutates site state
by design (a passing Run marks the problem solved); call it only from a script
the user asked to run.
"""

from __future__ import annotations

import sys
from pathlib import Path

import httpx

from skillrack_cli import Skillrack, problems, session, solver
from skillrack_cli.cli.captcha_prompt import prompt_for_captcha

try:  # run as a script (user_scripts/ on sys.path)
    from easy_catalogue import (
        LANG_TOKENS,
        payload_of,
        payload_path,
        resolve_language,
    )
    from easy_formats import FormatRefused, compose
except ImportError:  # imported as a module
    from user_scripts.easy_catalogue import (
        LANG_TOKENS,
        payload_of,
        payload_path,
        resolve_language,
    )
    from user_scripts.easy_formats import FormatRefused, compose

ERRORS = (solver.SolverError, problems.ProblemsError, session.AuthError,
          httpx.HTTPError)


def _mirror_live(site: Skillrack, watcher, row: dict, args, pid: int) -> None:
    """Navigate the browser to this editor BEFORE the httpx run (live watch).

    The button must be resolved now: a passing run removes the problem from
    the list, so the old post-run lookup always failed (silently). The
    browser uses its own login session, so this cannot disturb the httpx
    editor's ViewState. Failures warn on stderr; the solve proceeds anyway.
    """
    if watcher is None:
        return
    try:
        final = site.problem_button(
            args.level, row["category"], row["track"], row["set_index"],
            program_id=pid)
    except ERRORS as exc:
        print(f"watch: cannot resolve problem {pid} button: {exc}",
              file=sys.stderr)
        return
    site.mirror(watcher, args.level, row["category"], row["track"],
                row["set_index"], program_id=pid, final_button_id=final)


def solve_one(site: Skillrack, watcher, row: dict, args) -> str:
    """Run one problem; returns "solved" | "failed" | "skipped"."""
    pid = row["program_id"]
    path = payload_path(pid, args.solutions_dir)
    if path is None:
        detail = site.problem(args.level, row["category"], row["track"],
                              row["set_index"], program_id=pid)
        print(f"\n--- {pid}  {row['title']}\n{detail.statement.strip()[:1500]}\n")
        raw = input(f"path to {pid}.{{blanks,py,c,cpp,java}} (blank = skip): ")
        if not raw.strip():
            return "skipped"
        path = Path(raw.strip()).expanduser()
    code, blanks = payload_of(path)
    _mirror_live(site, watcher, row, args, pid)
    try:
        editor = solver.open_editor(
            site.client, args.level, row["category"], row["track"],
            row["set_index"], program_id=pid, captcha_prompt=prompt_for_captcha)
    except solver.CaptchaRequired as exc:
        print(f"captcha needed (saved {exc.image_path}) -- skipping {pid}")
        return "skipped"
    except ERRORS as exc:
        print(f"failed {pid}: {exc}")
        return "failed"
    if editor.kind == "multifib" and blanks is None:
        print(f"{pid}: editor is fill-in-the-blanks -- needs {pid}.blanks")
        return "skipped"
    if editor.kind == "free" and code is None:
        print(f"{pid}: editor is free-form -- needs {pid}.py/.c/.cpp/.java")
        return "skipped"
    if code is not None:
        try:
            code, action = compose(editor.initial_code, code,
                                   allow_replace=getattr(args, "allow_replace", False))
        except FormatRefused as exc:
            print(f"{pid}: {exc} -- skipping")
            return "skipped"
        print(f"  {action}")
    language = resolve_language(editor, path)
    if code is not None and language is None and path.suffix in LANG_TOKENS:
        print(f"warning: no {path.suffix} entry in the editor languages; "
              f"using {editor.selected_language}")
        language = editor.selected_language
    try:
        result = solver.run_solution(site.client, editor, code=code,
                                     blanks=blanks, language=language)
    except ERRORS as exc:
        print(f"failed {pid}: {exc}")
        return "failed"
    site.show_submitted(watcher, code=code, blanks=blanks)
    site.save()
    print((result.text or "(no result text)").strip()[:600])
    return "solved" if result.success else "failed"
