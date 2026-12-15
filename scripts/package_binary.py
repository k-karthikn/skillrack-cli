"""Pack a PyInstaller onedir folder into a release artifact.

Usage: python scripts/package_binary.py <platform-key> <onedir> <out-dir>
Writes skillrack-cli-<platform>-v<pyproject-version>.tar.gz (POSIX) or
.zip (windows-*) with the executable at the archive root, preserving the
executable bit in tar (and in zip external attributes).
"""

from __future__ import annotations

import sys
import tarfile
import tomllib
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def version() -> str:
    with (ROOT / "pyproject.toml").open("rb") as fh:
        return str(tomllib.load(fh)["project"]["version"])


def main(argv: list[str]) -> int:
    if len(argv) != 4:
        print(__doc__)
        return 2
    platform, onedir, out_dir = argv[1], Path(argv[2]), Path(argv[3])
    exe = onedir / ("skillrack-cli.exe" if platform.startswith("windows") else "skillrack-cli")
    if not exe.is_file():
        print(f"error: {exe} not found (PyInstaller output missing?)")
        return 1
    out_dir.mkdir(parents=True, exist_ok=True)
    name = f"skillrack-cli-{platform}-v{version()}"
    files = sorted(p for p in onedir.rglob("*") if p.is_file())
    if platform.startswith("windows"):
        target = out_dir / f"{name}.zip"
        with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as zf:
            for path in files:
                arc = path.relative_to(onedir).as_posix()
                info = zipfile.ZipInfo(arc)
                if path == exe:
                    info.external_attr = 0o755 << 16
                zf.writestr(info, path.read_bytes())
    else:
        target = out_dir / f"{name}.tar.gz"
        with tarfile.open(target, "w:gz") as tf:
            for path in files:
                tf.add(path, arcname=path.relative_to(onedir).as_posix())
    print(target.name)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
