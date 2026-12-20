"""Update lock, artifact verification, and staging into the install root."""

from __future__ import annotations

import contextlib
import os
import shutil
import subprocess
from collections.abc import Callable
from pathlib import Path
from typing import Self

from . import layout
from .archive import ArchiveError, extract_archive, sha256_file
from .manifest import Artifact

Download = Callable[[str, Path], None]


class UpdateError(RuntimeError):
    pass


class UpdateLock:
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
        except OSError as exc:
            raise UpdateError(
                f"cannot create update lock {self.path}: {exc}"
            ) from exc
        try:
            os.write(fd, f"{os.getpid()}\n".encode())
        finally:
            os.close(fd)
        return self

    def __exit__(self, *exc: object) -> None:
        with contextlib.suppress(OSError):
            self.path.unlink(missing_ok=True)


def smoke_test(exe: Path, expected_version: str) -> None:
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


def _verify_download(part: Path, artifact: Artifact) -> None:
    try:
        if artifact.size is not None and part.stat().st_size != artifact.size:
            raise UpdateError("downloaded size does not match the manifest")
        if sha256_file(part) != artifact.sha256:
            raise UpdateError("SHA-256 mismatch -- refusing to install")
    except OSError as exc:
        raise UpdateError(f"could not verify download: {exc}") from exc


def _stage_binary(part: Path, staging: Path, version: str) -> None:
    """Extract the verified artifact and smoke-test the staged binary."""
    try:
        extract_archive(part, staging)
    except ArchiveError as exc:
        raise UpdateError(str(exc)) from exc
    exe = staging / layout.EXE_NAME
    if not exe.is_file():
        raise UpdateError(f"archive has no {layout.EXE_NAME} at its root")
    if os.name != "nt":
        try:
            exe.chmod(exe.stat().st_mode | 0o111)
        except OSError as exc:
            raise UpdateError(
                f"could not mark staged binary executable: {exc}"
            ) from exc
    smoke_test(exe, version)


def install_artifact(
    *,
    artifact: Artifact,
    version: str,
    base: str,
    root: Path,
    download: Download,
) -> None:
    target = layout.version_dir(version, root)
    if target.exists():
        raise UpdateError(
            f"version {version} already installed; "
            "use `skillrack-cli update --rollback` to switch versions"
        )
    part = root / f".download-{version}.part"
    staging = layout.versions_dir(root) / f".staging-{version}-{os.getpid()}"
    try:
        try:
            download(f"{base}/{artifact.file}", part)
        except UpdateError:
            raise
        except Exception as exc:  # network errors from the fetcher
            raise UpdateError(f"download failed: {exc}") from exc
        _verify_download(part, artifact)
        _stage_binary(part, staging, version)
        try:
            os.rename(staging, target)
        except OSError as exc:
            raise UpdateError(
                f"could not install version {version}: {exc}"
            ) from exc
    finally:
        with contextlib.suppress(OSError):
            part.unlink(missing_ok=True)
        if staging.exists():
            shutil.rmtree(staging, ignore_errors=True)
