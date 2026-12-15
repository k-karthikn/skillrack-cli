"""Credential storage facade: OS keyring when usable, private file fallback.

Order (``SKILLRACK_CREDENTIAL_STORE=auto|keyring|file``, default auto):
1. OS keyring (Windows Credential Locker / macOS Keychain / Secret Service).
2. ``config_dir()/credentials.json`` (0600, atomic) when no keyring is
   available or a keyring read/write fails -- e.g. Android Termux/proot,
   headless servers without Secret Service.

``SKILLRACK_PASSWORD`` overrides reads only (CI/headless one-offs; never
written to disk by the tool). Passwords are never printed or placed in argv.
"""

from __future__ import annotations

import os

from . import credentials_file as _file
from . import credentials_keyring as _kr
from .config import config_path, read_json, write_json_private
from .credentials_keyring import KeyringUnavailable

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
    """True when the active backend can store a password."""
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


def _key_variants(user: str) -> list[str]:
    """The same account may be stored as ``113224041083`` or ``113224041083@vec``."""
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
        if _kr.delete_password(key):
            removed = True
        if _file.delete_password(key):
            removed = True
    return removed
