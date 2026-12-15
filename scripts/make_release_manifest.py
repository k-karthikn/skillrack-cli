"""Generate version.txt + SHA256SUMS + manifest.json for a release.

Usage: python scripts/make_release_manifest.py <version> <out-dir> <artifact...>
Artifact filenames must look like skillrack-cli-<platform>-v<version>.tar.gz|.zip;
the platform key is everything between `skillrack-cli-` and `-v...`.
"""

from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

NAME_RE = re.compile(r"^skillrack-cli-(.+)-v[^/]+\.(?:tar\.gz|zip)$")


def main(argv: list[str]) -> int:
    if len(argv) < 4:
        print(__doc__)
        return 2
    version, out_dir = argv[1].lstrip("v"), Path(argv[2])
    out_dir.mkdir(parents=True, exist_ok=True)
    artifacts: dict[str, dict[str, object]] = {}
    lines: list[str] = []
    for raw in argv[3:]:
        path = Path(raw)
        match = NAME_RE.match(path.name)
        if not match:
            print(f"error: cannot derive platform from {path.name}")
            return 1
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        artifacts[match.group(1)] = {
            "file": path.name,
            "sha256": digest,
            "size": path.stat().st_size,
        }
        lines.append(f"{digest}  {path.name}")
    (out_dir / "version.txt").write_text(version + "\n", encoding="utf-8")
    (out_dir / "SHA256SUMS").write_text("\n".join(sorted(lines)) + "\n", encoding="utf-8")
    manifest = {"version": version, "artifacts": artifacts}
    (out_dir / "manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    print(f"manifest for {version}: {len(artifacts)} artifacts -> {out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
