"""Single source for the displayed version.

Resolution order:
1. ``skillrack._version`` -- stamped at binary-build time from
   ``pyproject.toml`` (see ``scripts/stamp_version.py``); this is what a
   frozen binary carries, since it has no pyproject beside it.
2. Installed distribution metadata (``pip``/``uv tool`` installs).
3. ``pyproject.toml`` in a source checkout (dev runs).
4. ``0.0.0+unknown`` -- last resort; packaging smoke tests must never see it.
"""

from __future__ import annotations

from importlib import metadata
from pathlib import Path

UNKNOWN = "0.0.0+unknown"


def _from_pyproject() -> str | None:
    path = Path(__file__).resolve().parent.parent / "pyproject.toml"
    try:
        import tomllib

        with path.open("rb") as fh:
            return str(tomllib.load(fh)["project"]["version"])
    except (OSError, KeyError, TypeError, ValueError):
        return None


def get_version() -> str:
    try:
        from ._version import __version__

        return str(__version__)
    except ImportError:
        pass
    try:
        return metadata.version("skillrack")
    except metadata.PackageNotFoundError:
        pass
    return _from_pyproject() or UNKNOWN


__version__ = get_version()
