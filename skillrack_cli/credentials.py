"""Credential storage.

The password is kept in the OS keyring (Secret Service / KWallet / macOS
Keychain / Windows Credential Locker) via the ``keyring`` package -- never in
a file, never in argv, never in shell history.

Only the *username* (roll number) is stored on disk, in
``~/.config/skillrack/config.json`` (mode 0600), so we know which keyring
entry to look up.
"""

from __future__ import annotations

from .config import config_path, read_json, write_json_private

SERVICE = "skillrack-cli"


class KeyringUnavailable(RuntimeError):
    """No usable keyring backend on this machine."""


def _keyring():
    try:
        import keyring  # noqa: PLC0415
    except ImportError as exc:  # pragma: no cover - dependency is declared
        raise KeyringUnavailable("python package 'keyring' is not installed") from exc
    return keyring


def backend_name() -> str:
    try:
        backend = _keyring().get_keyring()
    except Exception:
        return "unavailable"
    module = backend.__class__.__module__.replace("keyring.backends.", "")
    return f"{backend.__class__.__name__} ({module})"


def available() -> bool:
    """True when a real (non-null, non-fail) backend is usable."""
    try:
        kr = _keyring()
        backend = kr.get_keyring()
    except Exception:
        return False
    module = backend.__class__.__module__
    if module.startswith("keyring.backends.fail"):
        return False
    if module.startswith("keyring.backends.null"):
        return False
    return True


def remember_username(username: str) -> None:
    data = read_json(config_path())
    data["username"] = username
    write_json_private(config_path(), data)


def saved_username() -> str | None:
    value = read_json(config_path()).get("username")
    return value if isinstance(value, str) and value else None


def store_password(username: str, password: str) -> None:
    if not available():
        raise KeyringUnavailable(
            "No OS keyring backend found. Start a Secret Service provider "
            "(GNOME Keyring / KWallet) or set one up before logging in."
        )
    _keyring().set_password(SERVICE, username, password)
    remember_username(username)


def _key_variants(user: str) -> list[str]:
    """The same account may be stored as ``113224041083`` or ``113224041083@vec``."""
    variants = [user]
    bare = user.split("@", 1)[0].strip()
    if bare and bare != user:
        variants.append(bare)
    return variants


def get_password(username: str | None = None) -> str | None:
    user = username or saved_username()
    if not user:
        return None
    for key in _key_variants(user):
        try:
            password = _keyring().get_password(SERVICE, key)
        except Exception:
            return None
        if password:
            return password
    return None


def forget_password(username: str | None = None) -> bool:
    user = username or saved_username()
    if not user:
        return False
    removed = False
    for key in _key_variants(user):
        try:
            _keyring().delete_password(SERVICE, key)
            removed = True
        except Exception:
            continue
    return removed
