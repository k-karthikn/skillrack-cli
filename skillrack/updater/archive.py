"""Checksum + safe archive extraction for downloaded release artifacts.

Extraction rejects absolute/parent-escaping paths, symlink/hardlink and
special-file members, so a hostile or corrupt archive cannot write outside
the staging directory.
"""

from __future__ import annotations

import hashlib
import os
import shutil
import tarfile
import zipfile
from pathlib import Path


class ArchiveError(RuntimeError):
    pass


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _inside(dest_root: Path, candidate: Path) -> Path:
    resolved_root = dest_root.resolve()
    resolved = (dest_root / candidate).resolve()
    if resolved != resolved_root and resolved_root not in resolved.parents:
        raise ArchiveError(f"unsafe archive path: {candidate}")
    return resolved


def _extract_zip(archive: Path, staging: Path) -> None:
    with zipfile.ZipFile(archive) as zf:
        for info in zf.infolist():
            _inside(staging, Path(info.filename))
            if (info.external_attr >> 16) & 0o170000 == 0o120000:
                raise ArchiveError(f"refusing symlink in archive: {info.filename}")
        zf.extractall(staging)


def _extract_tar(archive: Path, staging: Path) -> None:
    with tarfile.open(archive, "r:*") as tf:
        members = tf.getmembers()
        for member in members:
            _inside(staging, Path(member.name))
            if member.issym() or member.islnk():
                raise ArchiveError(f"refusing link in archive: {member.name}")
        for member in members:
            dest = _inside(staging, Path(member.name))
            if member.isdir():
                dest.mkdir(parents=True, exist_ok=True)
            elif member.isfile():
                dest.parent.mkdir(parents=True, exist_ok=True)
                source = tf.extractfile(member)
                if source is None:
                    raise ArchiveError(f"unreadable archive member: {member.name}")
                with source, dest.open("wb") as fh:
                    shutil.copyfileobj(source, fh)
                os.chmod(dest, member.mode & 0o777)
            else:
                raise ArchiveError(f"refusing special file in archive: {member.name}")


def extract_archive(archive: Path, staging: Path) -> None:
    staging.mkdir(parents=True, exist_ok=True)
    try:
        if zipfile.is_zipfile(archive):
            _extract_zip(archive, staging)
        else:
            _extract_tar(archive, staging)
    except ArchiveError:
        raise
    except Exception as exc:  # corrupt archive etc.
        raise ArchiveError(f"could not extract {archive.name}: {exc}") from exc
