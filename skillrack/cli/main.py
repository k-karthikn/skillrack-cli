"""SkillRack CLI entry point: bare invocation -> interactive; else dispatch."""

from __future__ import annotations

import argparse
import sys

import httpx

from .. import session
from .context import fail, require_client
from .parser import build_parser


def _configure_stdio() -> None:
    """Keep non-ASCII CLI output safe on Windows legacy code pages."""
    for stream in (sys.stdout, sys.stderr):
        try:
            encoding = (getattr(stream, "encoding", "") or "").lower().replace("-", "")
            if encoding and encoding != "utf8" and hasattr(stream, "reconfigure"):
                stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, OSError, ValueError):
            pass


def _preset_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("--solution", help="answer file preset for interactive solve")
    parser.add_argument("--blanks", help="comma-separated blanks preset (multifib)")
    parser.add_argument("--watch", action="store_true",
                        help="mirror interactive navigation in a headed browser")
    parser.add_argument("--watch-dir", default="watch-shots",
                        help="screenshot directory for --watch")
    return parser


def _bare_interactive_args(argv: list[str]) -> argparse.Namespace | None:
    """Parsed presets if argv is empty or only interactive flags; else None."""
    preset, unknown = _preset_parser().parse_known_args(argv)
    return preset if not unknown else None


def main(argv: list[str] | None = None) -> int:
    _configure_stdio()
    args = list(sys.argv[1:] if argv is None else argv)
    try:
        return _dispatch(args)
    except httpx.HTTPError as exc:
        return fail(f"network error: {exc}")
    except session.AuthError as exc:
        return fail(str(exc))


def _dispatch(args: list[str]) -> int:
    preset = _bare_interactive_args(args)
    if preset is not None:
        if sys.stdin.isatty() and sys.stdout.isatty():
            # Heavy InquirerPy dependency: only needed interactively.
            from .interactive import run_interactive

            client = require_client()
            if client is None:
                return fail("not logged in -- run 'login' first")
            if preset.watch:
                print("note: --watch is not supported in interactive mode; "
                      "use `problems solve/show --watch` instead", file=sys.stderr)
            return run_interactive(
                client,
                preset_solution=preset.solution,
                preset_blanks=preset.blanks,
            )
        # Non-interactive (piped/cron): show help instead of hanging.
        build_parser().print_help()
        return 0
    parser = build_parser()
    parsed = parser.parse_args(args)
    return parsed.func(parsed)


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
