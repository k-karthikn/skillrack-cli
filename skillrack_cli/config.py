"""Filesystem locations + small safe-IO helpers.

Per-platform config root:
- ``SKILLRACK_CONFIG_DIR`` overrides everything (tests/portable installs).
- Windows: ``%APPDATA%\\skillrack``
- macOS: ``~/Library/Application Support/skillrack``
- Linux / Termux / proot: ``$XDG_CONFIG_HOME/skillrack`` or
  ``~/.config/skillrack``.

Everything that can contain a secret lives under the config dir with
owner-only permissions (0600 on POSIX; user-profile ACLs on Windows).
"""

from __future__ import annotations

import json
import os
import sys
import tempfile
import time
from pathlib import Path

APP_DIR_NAME = "skillrack"


def _platform() -> str:
    if os.name == "nt":
        return "windows"
    if sys.platform == "darwin":
        return "macos"
    return "posix"


def _config_root() -> Path:
    if _platform() == "windows":
        appdata = os.environ.get("APPDATA")
        if appdata:
            return Path(appdata).expanduser()
        return Path.home() / "AppData" / "Roaming"
    if _platform() == "macos":
        return Path.home() / "Library" / "Application Support"
    xdg = os.environ.get("XDG_CONFIG_HOME")
    return Path(xdg).expanduser() if xdg else Path.home() / ".config"


def config_dir() -> Path:
    base = os.environ.get("SKILLRACK_CONFIG_DIR")
    if base:
        return Path(base).expanduser()
    return _config_root() / APP_DIR_NAME


def config_path() -> Path:
    return config_dir() / "config.json"


def cookies_path() -> Path:
    return config_dir() / "cookies.json"


def _private_dir(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)
    try:
        path.chmod(0o700)
    except OSError:
        pass  # Windows: chmod is advisory; %APPDATA% is already user-private.


def read_json(path: Path) -> dict:
    try:
        with path.open("r", encoding="utf-8") as fh:
            data = json.load(fh)
    except FileNotFoundError:
        return {}
    except (OSError, json.JSONDecodeError):
        return {}
    return data if isinstance(data, dict) else {}


def _replace(tmp: str, path: Path) -> None:
    # Windows can transiently refuse os.replace (antivirus/indexer holds it).
    for attempt in range(5):
        try:
            os.replace(tmp, path)
            return
        except PermissionError:
            if attempt == 4:
                raise
            time.sleep(0.05)


def write_json_private(path: Path, data: dict) -> None:
    """Atomic write with 0600 permissions (temp file + rename)."""
    _private_dir(path.parent)
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), prefix=".tmp-", suffix=".json")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(data, fh, indent=2, sort_keys=True)
            fh.flush()
            os.fsync(fh.fileno())
        try:
            os.chmod(tmp, 0o600)
        except OSError:
            pass
        _replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def forget_file(path: Path) -> bool:
    try:
        path.unlink()
        return True
    except FileNotFoundError:
        return False
    except OSError:
        return False
