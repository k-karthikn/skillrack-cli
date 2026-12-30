"""Solver entry + Save/Run over httpx (captcha-gated; see docs/02).

Layout: ``captcha`` (bitmap decode facade), ``captcha_store`` (image fallback save),
``captcha_entry`` (captcha gate/prompt), ``editor`` (DOM discovery of the
two editor shapes), ``partial`` (partial-response parsing), ``models``,
``api`` (open_editor / toggle_custom / save_solution / run_solution).

A successful real Run marks the problem solved -- callers must have
explicit approval before invoking a non-custom run.
"""

from .api import (
    open_editor,
    resolve_language,
    run_solution,
    save_solution,
    solutions_for,
    toggle_custom,
    view_solution,
)
from .captcha import solve_captcha_png
from .captcha_store import CaptchaChallenge, save_captcha_image
from .editor import parse_editor
from .models import (
    CaptchaRequired,
    Editor,
    Language,
    RunResult,
    SolverError,
)

__all__ = [
    "CaptchaChallenge",
    "CaptchaRequired",
    "Editor",
    "Language",
    "RunResult",
    "SolverError",
    "open_editor",
    "parse_editor",
    "resolve_language",
    "run_solution",
    "save_captcha_image",
    "save_solution",
    "solutions_for",
    "solve_captcha_png",
    "toggle_custom",
    "view_solution",
]
