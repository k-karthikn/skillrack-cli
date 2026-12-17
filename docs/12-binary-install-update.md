# Standalone binaries: install, layout, self-update (RETIRED)

Status: **retired as a release channel** (2026-12-17). Releases are
PyPI-only now (`pip install skillrack` / `uv add skillrack`); the GitHub
Release workflow no longer builds binaries or publishes GitHub Release
assets, and `scripts/install.{sh,ps1}` / the in-app updater depend on
those GitHub Release assets. This document is kept as historical design
notes for the former binary channel.

Original status: implemented 2026-12-15 on `feat/binary-releases`. Linux x86_64
verified end-to-end locally (build → install.sh → update → rollback);
Linux arm64 / Windows x64 verified by CI config + smoke steps on first
tag run. `--watch` (Playwright) stays a **pip-only extra**: binary builds
sync core deps (including Pillow for the bitmap captcha decoder), and watch
degrades gracefully without Playwright. Android/Termux uses the pip wheel
(glibc binaries cannot run on Android/Bionic).

## Artifacts (per release, attached to the GitHub Release)

| File | Platform |
|---|---|
| `skillrack-cli-linux-x86_64-v<ver>.tar.gz` | Linux x86_64 |
| `skillrack-cli-linux-arm64-v<ver>.tar.gz` | Linux arm64 |
| `skillrack-cli-windows-x64-v<ver>.zip` | Windows x64 |
| `version.txt`, `SHA256SUMS`, `manifest.json` | installer/updater metadata |
| `install.sh`, `install.ps1` | bootstrap installers (same release, versioned) |

Archives carry the PyInstaller **onedir** contents at the archive root
(`skillrack-cli[.exe]` + `_internal/`), executable bit preserved.
Prototype measured (Linux, Python 3.13): 44 MB unpacked / 22 MB `.tar.gz`;
CI pins Python 3.12. Largest parts: `libpython` (~20 MB) and
`cryptography` (~12 MB, Linux SecretService keyring backend only).

Build: `packaging/skillrack.spec` + `packaging/entry.py` via
`scripts/stamp_version.py` (stamps `skillrack/_version.py`, gitignored,
from `pyproject.toml`), `scripts/package_binary.py`,
`scripts/make_release_manifest.py`. CI matrix lives in
`.github/workflows/release.yml` (`build-binaries` + `release-metadata`);
each binary is smoke-tested (`--version`, `status`) before packaging.
macOS artifacts are *not* built yet (decided: Linux/Windows/Android only);
updater/installers are manifest-driven, so enabling macOS later is a
matrix-only change. Unsigned Windows binaries may trigger SmartScreen.

## Install layout (versioned payload + stable entry)

| | Linux / macOS | Windows |
|---|---|---|
| Root | `${XDG_DATA_HOME:-~/.local/share}/skillrack-cli` | `%LOCALAPPDATA%\Programs\skillrack-cli` |
| Versions | `<root>/versions/<ver>/` | same |
| Current | `<root>/current` symlink → `versions/<ver>` | `<root>/current` junction → `versions\<ver>` |
| PATH entry | `~/.local/bin/skillrack-cli` symlink → `current/skillrack-cli` | `<root>/current` added to *user* PATH |

Overrides: `SKILLRACK_INSTALL_DIR`, `SKILLRACK_BIN_DIR` (POSIX).
Config/credentials/cookies are untouched (config dir, `config.py`).
Why versioned dirs: Windows cannot overwrite a running `.exe`; a flip
never disturbs the running process, and rollback is a repoint.

## Installers

- POSIX: `scripts/install.sh` (Linux; macOS code paths included).
  Detects OS/arch, downloads `version.txt`/`SHA256SUMS`/artifact from
  `releases/latest/download`, verifies SHA-256 (`sha256sum`/`shasum`),
  unpacks to staging → `versions/<ver>`, repoints `current` + bin link,
  warns if the bin dir is not on PATH (never edits shell profiles).
  Re-running reinstalls/repoints.
- Windows: `scripts/install.ps1` — same flow; adds `current` to the
  user PATH (effective in new terminals).
- Both honour `SKILLRACK_RELEASE_BASE` (mirrors/local test servers).
- Manual install without a script: download the artifact for your
  platform, verify against `SHA256SUMS`, unpack — the layout above is
  all the updater needs.

## `skillrack-cli update` (binary installs only)

`skillrack/updater/` (`layout`, `manifest`, `archive`, `fetch`, `apply`):

1. Fetch `manifest.json` from `releases/latest/download`
   (`SKILLRACK_UPDATE_MANIFEST_URL` overrides; mirrors/tests).
2. `--check`: report newer/equal. Plain update: if newer, download only
   this platform's artifact to `<root>/.download-<ver>.part`.
3. Verify size + SHA-256, extract into `versions/.staging-<ver>-<pid>/`
   (archive paths validated: no escapes, no link/special members),
   assert the exe exists, smoke-test `<exe> --version`.
4. Rename staging → `versions/<ver>`, flip `current` (POSIX: atomic
   symlink rename; Windows: junction repoint), record the old version
   in `previous.txt`, prune all but current+previous.
5. `update --rollback` flips back (and toggles `previous.txt`, so a
   second rollback rolls forward). A pid lock file refuses concurrent
   updates. Any failure before the flip leaves the old version live.

SHA-256 in the same release = corruption protection, not authenticity;
add signing (sigstore/minisign) if the threat model ever needs it.

On pip/source installs (and Android/Termux) `update` detects the
unmanaged install, prints the pip hint (`uv tool upgrade skillrack` /
`pip install -U skillrack`), and only `--check` still queries the
manifest. Detection: `sys.frozen` (PyInstaller) or an existing
`current` link under the install root.

## Updating the release process

Nothing extra: `build-binaries` + `release-metadata` run only on
`v*` tags and feed the GitHub Release (see `11-releasing.md`). A failed
binary leg blocks the GitHub Release but not the PyPI publish
(`publish-pypi` needs only the wheel `build` job).
