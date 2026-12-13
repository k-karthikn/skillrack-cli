"""Solver entry + Save/Run over httpx (captcha-gated; see docs/02).

Layout: ``captcha`` (OCR assist), ``editor`` (DOM discovery of the two
editor shapes), ``ajax`` (partial-response parsing), ``models``,
``api`` (open_editor / toggle_custom / save_solution / run_solution).

A successful real Run marks the problem solved -- callers must have
explicit approval before invoking a non-custom run.
"""

from .api import open_editor, run_solution, save_solution, toggle_custom
from .captcha import parse_expression, solve_captcha_png
from .editor import parse_editor
from .models import Editor, Language, RunResult, SolverError

__all__ = [
    "Editor",
    "Language",
    "RunResult",
    "SolverError",
    "open_editor",
    "parse_editor",
    "parse_expression",
    "run_solution",
    "save_solution",
    "solve_captcha_png",
    "toggle_custom",
]
