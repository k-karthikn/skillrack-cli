"""Versioned install layout for the standalone binary.

Layout under the install root::

    versions/<version>/skillrack-cli[.exe] (+ _internal/)
    current -> versions/<version>          (symlink POSIX, junction Windows)
    previous.txt                            (version before `current`)

The entry on PATH is ``current`` itself (Windows) or a symlink in
``~/.local/bin`` pointing through ``current`` (POSIX) -- see installers.
Updates install into a NEW version dir and flip ``current``, so a running
process (and Windows' exe lock) is never disturbed, and rollback is a
repoint. Credentials/config live in the config dir, outside this tree.

Overrides (tests / portable installs): ``SKILLRACK_INSTALL_DIR``,
``SKILLRACK_BIN_DIR`` (POSIX PATH entry location).
"""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

from .manifest import is_version_string

APP = "skillrack-cli"
EXE_NAME = "skillrack-cli.exe" if os.name == "nt" else "skillrack-cli"


class LayoutError(RuntimeError):
    pass


def install_root() -> Path:
    override = os.environ.get("SKILLRACK_INSTALL_DIR")
    if override:
        return Path(override).expanduser()
    if os.name == "nt":
        local = os.environ.get("LOCALAPPDATA")
        base = Path(local) if local else Path.home() / "AppData" / "Local"
        return base / "Programs" / APP
    xdg = os.environ.get("XDG_DATA_HOME")
    base = Path(xdg).expanduser() if xdg else Path.home() / ".local" / "share"
    return base / APP



def versions_dir(root: Path) -> Path:
    return root / "versions"


def version_dir(version: str, root: Path) -> Path:
    # Defense in depth: manifest versions are already validated, but
    # version strings are also used to build install paths.
    if not is_version_string(version):
        raise LayoutError(f"unsafe version: {version!r}")
    return versions_dir(root) / version


def current_link(root: Path) -> Path:
    return root / "current"


def ensure_layout(root: Path) -> Path:
    versions_dir(root).mkdir(parents=True, exist_ok=True)
    return root


def list_versions(root: Path) -> list[str]:
    vdir = versions_dir(root)
    if not vdir.is_dir():
        return []
    return sorted(
        p.name for p in vdir.iterdir() if p.is_dir() and not p.name.startswith(".")
    )


def current_version(root: Path) -> str | None:
    link = current_link(root)
    if not os.path.lexists(link):
        return None
    if os.name != "nt":
        try:
            return Path(os.readlink(link)).name or None
        except OSError:
            return None
    resolved = link.resolve()
    return resolved.name if resolved.parent == versions_dir(root) else None


def previous_version(root: Path) -> str | None:
    try:
        text = (root / "previous.txt").read_text(encoding="utf-8").strip()
    except OSError:
        return None
    return text or None


def _write_previous(root: Path, version: str) -> None:
    tmp = root / f".previous.tmp.{os.getpid()}"
    tmp.write_text(version + "\n", encoding="utf-8")
    os.replace(tmp, root / "previous.txt")


def _set_current_windows(link: Path, target: Path) -> None:
    if os.path.lexists(link):
        run = subprocess.run(
            ["cmd", "/c", "rmdir", str(link)],
            capture_output=True,
            text=True,
            check=False,
        )
        if run.returncode != 0 or os.path.lexists(link):
            raise LayoutError(f"could not remove old current junction: {run.stderr.strip()}")
    run = subprocess.run(
        ["cmd", "/c", "mklink", "/J", str(link), str(target)],
        capture_output=True,
        text=True,
        check=False,
    )
    if run.returncode != 0:
        raise LayoutError(f"could not create current junction: {run.stderr.strip()}")


def set_current(version: str, root: Path) -> None:
    """Point ``current`` at an installed version, remembering the old one."""
    target = version_dir(version, root)
    if not target.is_dir():
        raise LayoutError(f"version {version} is not installed under {root}")
    old = current_version(root)
    if old and old != version:
        _write_previous(root, old)
    link = current_link(root)
    if os.name == "nt":
        _set_current_windows(link, target)
        return
    tmp = root / f".current.tmp.{os.getpid()}"
    if os.path.lexists(tmp):
        tmp.unlink()
    tmp.symlink_to(Path("versions") / version)
    os.replace(tmp, link)  # atomic rename of the link itself


def prune(root: Path, keep: set[str]) -> None:
    for name in list_versions(root):
        if name not in keep:
            shutil.rmtree(version_dir(name, root), ignore_errors=True)
