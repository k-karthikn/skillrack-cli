"""Safe self-update: fetch -> verify -> stage -> smoke-test -> flip `current`.

Nothing changes until the artifact is SHA-256-verified, staged, and its
``--version`` smoke test passes; failures leave the running version intact
and the previous version is kept for ``update --rollback``.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from . import layout
from .fetch import http_download, http_get
from .manifest import (
    DEFAULT_MANIFEST_URL,
    Artifact,
    Manifest,
    ManifestError,
    is_newer,
    parse_manifest,
    platform_key,
)
from .stage import Download, UpdateError, UpdateLock, install_artifact

GetBytes = Callable[[str], bytes]


@dataclass(frozen=True)
class UpdateResult:
    status: str  # "up-to-date" | "updated" | "rolled-back"
    from_version: str
    to_version: str


def _fetch_manifest(url: str, get_bytes: GetBytes) -> Manifest:
    try:
        return parse_manifest(json.loads(get_bytes(url)))
    except (ValueError, ManifestError) as exc:
        raise UpdateError(f"could not parse release manifest: {exc}") from exc
    except Exception as exc:  # network errors from the fetcher
        raise UpdateError(f"could not fetch release manifest: {exc}") from exc


def _resolve_key(key: str | None) -> str:
    if key:
        return key
    try:
        return platform_key()
    except ManifestError as exc:
        raise UpdateError(str(exc)) from exc


def _prepare_root(root: Path | None) -> Path:
    try:
        return layout.ensure_layout(root or layout.install_root())
    except OSError as exc:
        raise UpdateError(f"cannot prepare install directory: {exc}") from exc


def _flip_current(version: str, root: Path) -> None:
    try:
        layout.set_current(version, root)
    except (layout.LayoutError, OSError) as exc:
        raise UpdateError(f"could not switch current version: {exc}") from exc


def check(
    *,
    manifest_url: str = DEFAULT_MANIFEST_URL,
    current_version: str,
    get_bytes: GetBytes | None = None,
    key: str | None = None,
) -> tuple[Manifest, Artifact | None, bool]:
    """Return (manifest, artifact-for-this-platform-or-None, is_newer)."""
    manifest = _fetch_manifest(manifest_url, get_bytes or http_get)
    artifact = manifest.artifacts.get(_resolve_key(key))
    return manifest, artifact, is_newer(manifest.version, current_version)


def update(
    *,
    manifest_url: str = DEFAULT_MANIFEST_URL,
    root: Path | None = None,
    current_version: str,
    get_bytes: GetBytes | None = None,
    download: Download | None = None,
    key: str | None = None,
) -> UpdateResult:
    root = _prepare_root(root)
    get_bytes = get_bytes or http_get
    download = download or http_download
    key = _resolve_key(key)
    with UpdateLock(root):
        manifest, artifact, newer = check(
            manifest_url=manifest_url,
            current_version=current_version,
            get_bytes=get_bytes,
            key=key,
        )
        if not newer:
            return UpdateResult("up-to-date", current_version, current_version)
        if artifact is None:
            raise UpdateError(f"no binary artifact for platform {key} in this release")
        base = manifest_url.rsplit("/", 1)[0]
        install_artifact(
            artifact=artifact,
            version=manifest.version,
            base=base,
            root=root,
            download=download,
        )
        _flip_current(manifest.version, root)
        layout.prune(root, keep={manifest.version, current_version})
        return UpdateResult("updated", current_version, manifest.version)


def rollback(*, root: Path | None = None) -> UpdateResult:
    root = _prepare_root(root)
    with UpdateLock(root):
        current = layout.current_version(root)
        previous = layout.previous_version(root)
        if not current or not previous:
            raise UpdateError("no previous version recorded for rollback")
        _flip_current(previous, root)  # records current as the new previous
        return UpdateResult("rolled-back", current, previous)
