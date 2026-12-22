"""Credential storage facade: OS keyring when usable, private file fallback.

Order (``SKILLRACK_CREDENTIAL_STORE=auto|keyring|file``, default auto):
1. OS keyring (Windows Credential Locker / macOS Keychain / Secret Service).
2. ``config_dir()/credentials.json`` (0600, atomic) when no keyring backend
   works (Termux, headless servers). ``SKILLRACK_PASSWORD`` overrides reads
   only; passwords are never printed or placed in argv.
"""

from __future__ import annotations

import os

from ..config import config_path, read_json, write_json_private
from . import file_backend as _file
from . import keyring_backend as _kr
from .keyring_backend import KeyringUnavailable

SERVICE = _kr.SERVICE
MODES = ("auto", "keyring", "file")


class CredentialStoreError(RuntimeError):
    """The requested credential backend could not store the password."""


def credential_store_mode() -> str:
    value = os.environ.get("SKILLRACK_CREDENTIAL_STORE", "auto").strip().lower()
    return value if value in MODES else "auto"


def keyring_available() -> bool:
    return _kr.available()


def _file_usable() -> bool:
    try:
        config_path().parent.mkdir(parents=True, exist_ok=True)
        return os.access(config_path().parent, os.W_OK)
    except OSError:
        return False


def available() -> bool:
    mode = credential_store_mode()
    if mode == "keyring":
        return keyring_available()
    if mode == "file":
        return _file_usable()
    return keyring_available() or _file_usable()


def file_path():
    return _file.path()


def backend_name() -> str:
    mode = credential_store_mode()
    if mode == "file":
        return f"file ({_file.path()})"
    if keyring_available():
        return _kr.backend_name()
    if mode == "keyring":
        return "unavailable (keyring requested)"
    return f"file ({_file.path()})"


def remember_username(username: str) -> None:
    data = read_json(config_path())
    data["username"] = username
    write_json_private(config_path(), data)


def saved_username() -> str | None:
    value = read_json(config_path()).get("username")
    return value if isinstance(value, str) and value else None


def forget_username() -> bool:
    """Remove the remembered login id. Logout forgets the identity, too."""
    data = read_json(config_path())
    if not data.pop("username", None):
        return False
    write_json_private(config_path(), data)
    return True


def store_password(username: str, password: str) -> str:
    """Store and remember; returns a human-readable backend description."""
    mode = credential_store_mode()
    if mode in ("auto", "keyring") and keyring_available():
        if _kr.set_password(username, password):
            remember_username(username)
            return f"keyring ({_kr.backend_name()})"
        if mode == "keyring":
            raise CredentialStoreError(
                f"OS keyring ({_kr.backend_name()}) failed to store the password"
            )
    if mode == "keyring":
        raise KeyringUnavailable(
            "no OS keyring backend found (unset SKILLRACK_CREDENTIAL_STORE "
            "or set it to 'file' to use the private 0600 file store)"
        )
    try:
        _file.set_password(username, password)
    except OSError as exc:
        raise CredentialStoreError(f"cannot write {_file.path()}: {exc}") from exc
    remember_username(username)
    return f"file ({_file.path()}, mode 0600)"


def update_password(new_password: str, login_id: str | None = None) -> str:
    """Update the stored password after a successful site password change."""
    username = saved_username() or login_id
    if not username:
        raise CredentialStoreError(
            "no stored login id to update -- run 'login' to store the new password"
        )
    stored = store_password(username, new_password)
    if login_id and login_id != username:
        stored = store_password(login_id, new_password)
    return stored


def _key_variants(user: str) -> list[str]:
    """The same account may be stored as ``123456789012`` or ``123456789012@vec``."""
    variants = [user]
    bare = user.split("@", 1)[0].strip()
    if bare and bare != user:
        variants.append(bare)
    return variants


def get_password(username: str | None = None) -> str | None:
    env = os.environ.get("SKILLRACK_PASSWORD")
    if env:
        return env
    user = username or saved_username()
    if not user:
        return None
    mode = credential_store_mode()
    keys = _key_variants(user)
    if mode in ("auto", "keyring") and keyring_available():
        for key in keys:
            password = _kr.get_password(key)
            if password:
                return password
    if mode in ("auto", "file"):
        for key in keys:
            password = _file.get_password(key)
            if password:
                return password
    return None


def forget_password(username: str | None = None) -> bool:
    user = username or saved_username()
    if not user:
        return False
    removed = False
    for key in _key_variants(user):
        removed = _kr.delete_password(key) or removed
        removed = _file.delete_password(key) or removed
    return removed
