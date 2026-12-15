# skillrack-cli

A terminal client for [skillrack.com](https://skillrack.com) (Jakarta Faces +
PrimeFaces, driven over plain `httpx` form POSTs — no browser automation in
the client itself).

## Install

Requires Python ≥3.11 — or install a standalone binary (no Python needed):

```sh
# Linux/macOS binary: grab install.sh from the latest GitHub Release
# (see docs/12-binary-install-update.md), verify it if you like, then:
curl -fsSL https://github.com/k-karthikn/skillrack-cli/releases/latest/download/install.sh | sh
# Windows binary: download install.ps1 from the latest GitHub Release and run it in PowerShell.
# Android/Termux: pkg install python, then `pip install skillrack` (no binary build).
# Binary installs update themselves: skillrack-cli update [--check|--rollback]
```

```sh
uv sync                        # core: auth/browse/solve (manual captcha fallback)
uv sync --extra ocr            # + Pillow for local captcha OCR (needs tesseract)
uv sync --extra watch          # + Playwright for --watch headed mirror
# or: uv sync --extra all
uv run skillrack-cli --help
```

Platform support matrix + manual device checklist: [`docs/09-platforms.md`](docs/09-platforms.md).

## Usage

```sh
skillrack-cli                       # interactive menu (TTY only; --solution sol.py preset)
skillrack-cli login                 # password -> OS keyring (or private 0600 file), cookies cached 0600
skillrack-cli whoami                # verify the cached session + report credential store
skillrack-cli profile show          # unlock the profile gate, print profile
skillrack-cli status                # paths, credential backend, password/cookie presence

skillrack-cli problems levels
skillrack-cli problems categories --level 2
skillrack-cli problems tracks    --level 2 --category 0
skillrack-cli problems sets      --level 2 --category 0 --track 1
skillrack-cli problems list      --level 2 --category 0 --track 1 --set 0 [--page N]
skillrack-cli problems show      --level 2 --category 0 --track 1 --set 0 --program-id 9866
skillrack-cli problems crawl     --level 2 --out catalogue.json [--max-problems N]

# Solver (captcha OCR assist; a successful real run marks the problem solved)
skillrack-cli problems solve --level 2 --category 0 --track 1 --set 0 \
  --program-id 9862 --blanks "void,int N,N>0,N-1,N" \
  --custom-input "5" --custom-expected "1 2 3 4 5"     # safe custom test

# Captcha OCR failure never crashes: raw PNG is saved and you're asked for the
# answer (or it raises CaptchaRequired for library callers):
#   --captcha-out captcha.png | --captcha-dir shots | SKILLRACK_CAPTCHA_DIR=shots
#   --captcha 48 (provide answer directly; retry without restarting)
```

Credentials live in the OS keyring (service `skillrack-cli`); when no
keyring is usable (headless servers, Android Termux/proot, Windows without
Credential Locker access) they fall back automatically to a private 0600
`credentials.json` in the platform config dir (Linux
`~/.config/skillrack`, macOS `~/Library/Application Support/skillrack`,
Windows `%APPDATA%\skillrack`). Force with
`SKILLRACK_CREDENTIAL_STORE=auto|keyring|file`; override reads with
`SKILLRACK_PASSWORD` (never written). Passwords never go through argv.
`login --debug` prints a cookie-names-only trace on failure. Session
cookies are cached 0600 in the same config dir. `logout` clears both
keyring and file entries.

## Tests

```sh
uv run python -m unittest discover -s tests   # offline, mocked transport
```

## Docs

Exploration notes (the evidence every command is built on), working
agreement, and current status live in `docs/` — start with
[`docs/HANDOFF.md`](docs/HANDOFF.md), then `AGENTS.md`.
