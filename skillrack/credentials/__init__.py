"""Credential storage package: OS keyring first, private 0600 file fallback.

``store`` is the facade; ``keyring_backend`` and ``file_backend`` are the
pluggable stores. Import from this package, not the backend modules.
"""

from . import file_backend, keyring_backend  # noqa: F401  (patch points)
from .store import (
    MODES,
    SERVICE,
    CredentialStoreError,
    KeyringUnavailable,
    available,
    backend_name,
    credential_store_mode,
    file_path,
    forget_password,
    forget_username,
    get_password,
    keyring_available,
    remember_username,
    saved_username,
    store_password,
    update_password,
)

__all__ = [
    "MODES",
    "SERVICE",
    "CredentialStoreError",
    "KeyringUnavailable",
    "available",
    "backend_name",
    "credential_store_mode",
    "file_path",
    "forget_password",
    "forget_username",
    "get_password",
    "keyring_available",
    "remember_username",
    "saved_username",
    "store_password",
    "update_password",
]
