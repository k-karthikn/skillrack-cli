"""OS keyring backend (Windows Credential Locker / Keychain / Secret Service)."""

from __future__ import annotations

SERVICE = "skillrack-cli"


class KeyringUnavailable(RuntimeError):
    """No usable OS keyring backend on this machine."""


def _keyring():
    try:
        import keyring  # on demand: backend discovery is slow and optional
    except ImportError as exc:  # pragma: no cover - optional core dep
        raise KeyringUnavailable("python package 'keyring' is not installed") from exc
    return keyring


def backend_name() -> str:
    try:
        backend = _keyring().get_keyring()
    except Exception:  # noqa: BLE001 - backend-specific discovery failures
        return "unavailable"
    module = backend.__class__.__module__.replace("keyring.backends.", "")
    return f"{backend.__class__.__name__} ({module})"


def available() -> bool:
    """True when a real (non-null, non-fail) backend class is configured."""
    try:
        kr = _keyring()
        backend = kr.get_keyring()
    except Exception:  # noqa: BLE001 - backend-specific discovery failures
        return False
    module = backend.__class__.__module__
    if module.startswith("keyring.backends.fail"):
        return False
    return not module.startswith("keyring.backends.null")


def get_password(user: str) -> str | None:
    try:
        return _keyring().get_password(SERVICE, user)
    except Exception:  # noqa: BLE001 - backend-specific read failures
        return None


def set_password(user: str, password: str) -> bool:
    if not available():
        return False
    try:
        _keyring().set_password(SERVICE, user, password)
        return True
    except Exception:  # noqa: BLE001 - backend-specific write failures
        return False


def delete_password(user: str) -> bool:
    try:
        _keyring().delete_password(SERVICE, user)
        return True
    except Exception:  # noqa: BLE001 - backend-specific delete failures
        return False
