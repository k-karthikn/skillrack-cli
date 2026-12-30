"""Release manifest parsing + platform/version helpers (pure, offline)."""

from __future__ import annotations

import re
import sys
from dataclasses import dataclass

DEFAULT_MANIFEST_URL = (
    "https://github.com/k-karthikn/skillrack-cli"
    "/releases/latest/download/manifest.json"
)


class ManifestError(RuntimeError):
    pass


@dataclass(frozen=True)
class Artifact:
    file: str
    sha256: str
    size: int | None = None


@dataclass(frozen=True)
class Manifest:
    version: str
    artifacts: dict[str, Artifact]


def platform_key(system: str | None = None, machine: str | None = None) -> str:
    """Map (sys.platform, platform.machine) to a release artifact key."""
    system = (system or sys.platform).lower()
    machine = (machine or "").lower()
    if system.startswith("linux"):
        arch = "arm64" if machine in ("aarch64", "arm64") else "x86_64"
        return f"linux-{arch}"
    if system == "darwin":
        arch = "arm64" if machine in ("arm64", "aarch64") else "x86_64"
        return f"macos-{arch}"
    if system.startswith("win"):
        arch = "arm64" if machine in ("arm64", "aarch64") else "x64"
        return f"windows-{arch}"
    raise ManifestError(f"unsupported platform: {system!r}/{machine!r}")


# The version is used to build install paths, so it must be a bare
# dotted-numeric string (an optional leading "v"). Anything else is
# rejected -- separators/".." would escape the install root.
_VERSION_RE = re.compile(r"^v?(\d+(?:\.\d+){0,3})$")


def is_version_string(version: object) -> bool:
    """True when ``version`` is a safe dotted-numeric version string."""
    return isinstance(version, str) and bool(_VERSION_RE.match(version.strip()))


def parse_version(version: str) -> tuple[int, ...]:
    if not is_version_string(version):
        raise ManifestError(f"unparseable version: {version!r}")
    return tuple(int(part) for part in version.strip().lstrip("v").split("."))


def is_newer(candidate: str, current: str) -> bool:
    cand, curr = parse_version(candidate), parse_version(current)
    width = max(len(cand), len(curr))
    cand += (0,) * (width - len(cand))
    curr += (0,) * (width - len(curr))
    return cand > curr


def parse_manifest(data: object) -> Manifest:
    if not isinstance(data, dict):
        raise ManifestError("manifest is not a JSON object")
    version = data.get("version")
    raw_artifacts = data.get("artifacts")
    if not is_version_string(version) or not isinstance(raw_artifacts, dict):
        raise ManifestError("manifest missing version/artifacts")
    parse_version(version)  # validates; raises ManifestError
    artifacts: dict[str, Artifact] = {}
    for key, raw in raw_artifacts.items():
        if not isinstance(key, str) or not isinstance(raw, dict):
            raise ManifestError(f"bad artifact entry: {key!r}")
        file, sha = raw.get("file"), raw.get("sha256")
        if not isinstance(file, str) or not file or "/" in file or "\\" in file:
            raise ManifestError(f"bad artifact file for {key}: {file!r}")
        if (
            not isinstance(sha, str)
            or len(sha) != 64
            or any(c not in "0123456789abcdef" for c in sha.lower())
        ):
            raise ManifestError(f"bad sha256 for {key}")
        size = raw.get("size")
        artifacts[key] = Artifact(
            file=file,
            sha256=sha.lower(),
            size=size if isinstance(size, int) and size >= 0 else None,
        )
    if not artifacts:
        raise ManifestError("manifest has no artifacts")
    return Manifest(version=version, artifacts=artifacts)
