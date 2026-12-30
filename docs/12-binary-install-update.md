# Standalone binaries: install (one-line installers)

Status: **active again on a simplified channel** (2026-12-30). Releases
publish the standalone binaries as release assets, and `scripts/install.sh`
/ `scripts/install.ps1` install them with one-line commands:

- Linux x86_64: `skillrack-cli-ubuntu-latest.zip`
- Windows x64: `skillrack-cli-windows-latest.zip`

Both are PyInstaller **onedir** archives with `skillrack-cli[.exe]` +
`_internal/` at the archive root, built by the `build-binaries` job in
`.github/workflows/release.yml` (see `11-releasing.md`). Each zip is
produced by the `github-release` job and attached to the GitHub Release.

## Install

Linux:

```sh
curl -fsSL https://raw.githubusercontent.com/k-karthikn/skillrack-cli/master/scripts/install.sh | bash
```

Windows (PowerShell):

```powershell
irm https://raw.githubusercontent.com/k-karthikn/skillrack-cli/master/scripts/install.ps1 | iex
```

- POSIX script: downloads `skillrack-cli-ubuntu-latest.zip` from
  `releases/latest/download`, unpacks it into `~/.local/share/skillrack-cli`
  (`XDG_DATA_HOME` honoured), smoke-tests `skillrack-cli --version`, and
  symlinks `~/.local/bin/skillrack-cli`. Overrides:
  `SKILLRACK_RELEASE_BASE`, `SKILLRACK_INSTALL_DIR`, `SKILLRACK_BIN_DIR`.
- Windows script: downloads `skillrack-cli-windows-latest.zip`, unpacks it
  into `%LOCALAPPDATA%\Programs\skillrack-cli`, smoke-tests `--version`,
  and appends the directory to the user PATH. Override:
  `SKILLRACK_RELEASE_BASE`, `SKILLRACK_INSTALL_DIR`.
- Re-running the installer re-downloads and overwrites the install root.
- `--watch` (Playwright) remains a **pip-only extra**: binary builds sync
  core deps (including Pillow for the bitmap captcha decoder); watch
  degrades gracefully without Playwright. Android/Termux uses the pip
  wheel (glibc binaries cannot run on Android/Bionic).
- The repo is public, so the raw `install.*` URLs (on the default
  `master` branch) and `releases/latest/download` assets resolve without
  auth.

## Current limitations (simplified channel)

- Only Linux x86_64 and Windows x64 zips; no macOS/arm64 artifacts.
- No `SHA256SUMS` / `manifest.json` / `version.txt`, no versioned install
  dirs, and no in-app updater metadata in the release. The layout is flat
  (one install root); re-run the installer to update. `skillrack-cli
  update` on a binary install currently fails at manifest fetch (no
  `manifest.json` asset); pip/source installs print the pip hint instead.
- Unsigned Windows binaries may trigger SmartScreen.

## Historical design notes (earlier binary channel, v0.1.x-v0.2.3)

The rest of this document describes the earlier, more elaborate channel
(versioned payloads, `SHA256SUMS`, `manifest.json`, self-update/rollback).
It is retained for design context only; the release workflow no longer
produces those assets.

## Artifacts (per release