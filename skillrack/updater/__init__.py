"""Self-update for standalone-binary installs (versioned payloads)."""

from . import layout
from .apply import UpdateResult, check, rollback, update
from .manifest import DEFAULT_MANIFEST_URL, ManifestError, platform_key
from .stage import UpdateError

__all__ = [
    "DEFAULT_MANIFEST_URL",
    "ManifestError",
    "UpdateError",
    "UpdateResult",
    "check",
    "layout",
    "platform_key",
    "rollback",
    "update",
]
