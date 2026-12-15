"""Safe self-update: fetch -> verify -> stage -> smoke-test -> flip `current`.

Nothing changes until the artifact is SHA-256-verified, staged, and its
``--version`` smoke test passes; failures leave the running version intact
and the previous version is kept for ``update --rollback``.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Self

from . import layout
from .archive import ArchiveError, extract_archive, sha256_file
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

GetBytes = Callable[[str], bytes]
Download = Callable[[str, Path], None]


class UpdateError(RuntimeError):
    pass


@dataclass(frozen=True)
class UpdateResult:
    status: str  # "up-to-date" | "updated" | "rolled-back"
    from_version: str
    to_version: str


class _Lock:
    def __init__(self, root: Path) -> None:
        self.path = root / "update.lock"

    def __enter__(self) -> Self:
        try:
            fd = os.open(self.path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError as exc:
            raise UpdateError(
                f"another update/install is running (lock: {self.path}); "
                "if none is, delete that file and retry"
            ) from exc
        os.write(fd, f"{os.getpid()}\n".encode())
        os.close(fd)
        return self

    def __exit__(self, *exc: object) -> None:
        self.path.unlink(missing_ok=True)


def _fetch_manifest(url: str, get_bytes: GetBytes) -> Manifest:
    try:
        return parse_manifest(json.loads(get_bytes(url)))
    except (ValueError, ManifestError) as exc:
        raise UpdateError(f"could not parse release manifest: {exc}") from exc
    except Exception as exc:  # network errors from the fetcher
        raise UpdateError(f"could not fetch release manifest: {exc}") from exc


def check(
    *,
    manifest_url: str = DEFAULT_MANIFEST_URL,
    current_version: str,
    get_bytes: GetBytes | None = None,
    key: str | None = None,
) -> tuple[Manifest, Artifact | None, bool]:
    """Return (manifest, artifact-for-this-platform-or-None, is_newer)."""
    manifest = _fetch_manifest(manifest_url, get_bytes or http_get)
    artifact = manifest.artifacts.get(key or platform_key())
    return manifest, artifact, is_newer(manifest.version, current_version)


def _smoke_test(exe: Path, expected_version: str) -> None:
    try:
        run = subprocess.run(
            [str(exe), "--version"],
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise UpdateError(f"staged binary could not run: {exc}") from exc
    output = (run.stdout + run.stderr).strip()
    if run.returncode != 0 or expected_version not in output:
        raise UpdateError(f"staged binary failed its --version smoke test: {output!r}")


def update(
    *,
    manifest_url: str = DEFAULT_MANIFEST_URL,
    root: Path | None = None,
    current_version: str,
    get_bytes: GetBytes | None = None,
    download: Download | None = None,
    key: str | None = None,
) -> UpdateResult:
    root = layout.ensure_layout(root or layout.install_root())
    get_bytes = get_bytes or http_get
    download = download or http_download
    key = key or platform_key()
    with _Lock(root):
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
        target = layout.version_dir(manifest.version, root)
        if target.exists():
            raise UpdateError(
                f"version {manifest.version} already installed; "
                "use `skillrack-cli update --rollback` to switch versions"
            )
        base = manifest_url.rsplit("/", 1)[0]
        part = root / f".download-{manifest.version}.part"
        staging = layout.versions_dir(root) / f".staging-{manifest.version}-{os.getpid()}"
        try:
            download(f"{base}/{artifact.file}", part)
            if artifact.size is not None and part.stat().st_size != artifact.size:
                raise UpdateError("downloaded size does not match the manifest")
            if sha256_file(part) != artifact.sha256:
                raise UpdateError("SHA-256 mismatch -- refusing to install")
            try:
                extract_archive(part, staging)
            except ArchiveError as exc:
                raise UpdateError(str(exc)) from exc
            exe = staging / layout.EXE_NAME
            if not exe.is_file():
                raise UpdateError(f"archive has no {layout.EXE_NAME} at its root")
            if os.name != "nt":
                exe.chmod(exe.stat().st_mode | 0o111)
            _smoke_test(exe, manifest.version)
            os.rename(staging, target)
        finally:
            part.unlink(missing_ok=True)
            if staging.exists():
                shutil.rmtree(staging, ignore_errors=True)
        layout.set_current(manifest.version, root)
        layout.prune(root, keep={manifest.version, current_version})
        return UpdateResult("updated", current_version, manifest.version)


def rollback(*, root: Path | None = None) -> UpdateResult:
    root = layout.ensure_layout(root or layout.install_root())
    with _Lock(root):
        current = layout.current_version(root)
        previous = layout.previous_version(root)
        if not current or not previous:
            raise UpdateError("no previous version recorded for rollback")
        layout.set_current(previous, root)  # records current as the new previous
        return UpdateResult("rolled-back", current, previous)
