"""Private 0600 file credential backend for keyring-less devices.

Used on Android (Termux / proot-distro) and any headless host without a
Secret Service / KWallet daemon. Same trust boundary as the cached cookie
file: owner-only permissions under the config directory, never printed,
never committed. The password must be reversible because the profile
gate asks for the raw password again.
"""

from __future__ import annotations

from pathlib import Path

from ..config import config_dir, read_json, write_json_private


def path() -> Path:
    return config_dir() / "credentials.json"


def _accounts() -> dict[str, str]:
    raw = read_json(path()).get("accounts")
    if not isinstance(raw, dict):
        return {}
    return {
        k: v for k, v in raw.items() if isinstance(k, str) and isinstance(v, str)
    }


def get_password(user: str) -> str | None:
    return _accounts().get(user)


def set_password(user: str, password: str) -> None:
    accounts = _accounts()
    accounts[user] = password
    write_json_private(path(), {"version": 1, "accounts": accounts})


def delete_password(user: str) -> bool:
    accounts = _accounts()
    if user not in accounts:
        return False
    del accounts[user]
    write_json_private(path(), {"version": 1, "accounts": accounts})
    return True


def exists() -> bool:
    return bool(_accounts())
