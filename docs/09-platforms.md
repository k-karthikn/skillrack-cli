# Platform support (cross-platform hardening)

Status: implemented 2026-12-15 on `feat/cross-platform`; verified by offline
tests on Linux. Real Windows / macOS / Android device runs remain a manual
checklist below.

## Support matrix

| Area | Linux | macOS | Windows | Android (Termux / proot-distro) |
|---|---|---|---|---|
| Core CLI (`httpx` auth/browse/solve) | yes | yes | yes | yes |
| Config dir | `$XDG_CONFIG_HOME/skillrack` or `~/.config/skillrack` | `~/Library/Application Support/skillrack` | `%APPDATA%\skillrack` | Termux uses XDG/`~/.config` fallback |
| Credentials | OS keyring, else private `credentials.json` | Keychain, else private file | Credential Locker, else private file | private `credentials.json` (0600) |
| Captcha OCR (optional `ocr` extra) | Pillow + tesseract | Pillow + `brew install tesseract` | Pillow + tesseract on PATH | Pillow + `pkg install tesseract`; else manual fallback |
| Captcha manual fallback (saved PNG + prompt) | yes | yes | yes | yes |
| Watch mirror (optional `watch` extra) | system Chromium-family | installed Chrome/Edge/Chromium/Brave app | installed Chrome/Edge/Chromium/Brave | **unsupported** — clear warning, command continues |
| Bundled `playwright` browser | `uv sync --extra watch` + `playwright install chromium` | same | same | not recommended |

`SKILLRACK_CONFIG_DIR` overrides the config folder everywhere.
Tests can point it at a temp dir without touching user state.

## Python and dependencies

- `requires-python = ">=3.11"`; CLI entry point `skillrack_cli:main`.
- Core (`uv sync`): `httpx`, `inquirerpy`, `keyring`, `rich`.
- Optional extras: `--extra ocr` (`pillow`), `--extra watch` (`playwright`),
  `--extra all` (both).
- Missing Pillow or `tesseract` is **not** an error: OCR returns `None` and
  the captcha flow falls back to saving the PNG + human prompt.
- Missing `playwright` only affects `--watch`; watch failures print
  `watch unavailable: ...` and never abort the command.

## Credential store fallback

Order (`SKILLRACK_CREDENTIAL_STORE=auto|keyring|file`, default `auto`):

1. OS keyring (service `skillrack-cli`): Windows Credential Locker, macOS
   Keychain, Linux Secret Service/KWallet. Unavailable/failed backends
   (headless, fail/null backends, Android) are skipped.
2. `$CONFIG_DIR/credentials.json` — atomic write, mode `0600` on POSIX
   (Windows inherits user-profile ACLs; chmod is best-effort), directory
   `0700` when possible. Contains `{"version":1,"accounts":{<id>:<password>}}`.
   This is plaintext at rest, same trust boundary as `cookies.json`; keep
   the config directory private and never commit it.

Details:

- `SKILLRACK_PASSWORD` is a **read-only** override for reads (CI/headless
  one-offs); it is never written to disk by the tool.
- `SKILLRACK_CREDENTIAL_STORE=keyring` forces keyring-only (fails loudly if
  unavailable); `=file` bypasses keyring entirely.
- `login` stores under both the typed id and the canonical `roll@college`
  id. If storing the password fails after auth succeeded, the session is
  still cached and the command exits 1 with a clear message; it does not
  pretend the password was saved.
- `status` / `whoami` print the active backend (`cred store:` /
  `credential store:`).
- `logout` removes the password from keyring and file plus the cookies.
- `credentials.available()` is true when the selected backend can store
  (keyring available, or config dir is writable for file mode).

## Captcha fallback (non-fatal)

On OCR failure (missing extras/tesseract, blurry image, conflicting votes):

1. Raw PNG is saved before prompting:
   - `--captcha-out PATH`: exact file path;
   - else `--captcha-dir DIR` / `$SKILLRACK_CAPTCHA_DIR` / `captcha-shots/`;
   - unique filename `captcha-<program_id>-<timestamp>.png`.
2. CLI commands (`solve`, `solution`, `editor`) call
   `skillrack_cli.cli.captcha_prompt.prompt_for_captcha`: prints the saved
   path + folder to stderr, asks up to 3 times for a numeric answer
   (blank/EOF/non-TTY skips). Interactive mode uses the same helper through
   the InquirerPy prompter and returns to the menu on failure.
3. If skipped/no answer, `solver.CaptchaRequired` (subclass of
   `SolverError`) is raised with `image_path`, `directory`, `program_id`.
   CLI catches it as a normal failure (exit 1, path printed, no traceback);
   interactive catches it and stays in the menu; library callers can show
   the image and retry with `captcha_answer=` or pass a `captcha_prompt`
   callback receiving a `CaptchaChallenge(png, image_path, directory,
   program_id)`.
4. `problems show --captcha-out/--captcha-dir` saves the detail-page PNG
   directly (also prints `no captcha image` cleanly if none exists).

## Windows / stdio notes

- Non-UTF8 stdout/stderr are reconfigured to UTF-8 with `errors="replace"`
  at CLI startup (legacy code pages no longer crash on symbols).
- Config writes retry `os.replace` on transient `PermissionError`
  (antivirus/indexer locks) before failing.
- Captcha OCR subprocess uses UTF-8 with replacement, timeout 15s, and
  `CREATE_NO_WINDOW` on Windows.

## Watch mirror discovery

`skillrack_cli/watch/browser.py`:

- Windows: Chrome, Edge, Chromium, Brave under `%PROGRAMFILES%`,
  `%PROGRAMFILES(X86)%`, `%LOCALAPPDATA%`.
- macOS: same apps under `/Applications` and `~/Applications`.
- Linux: `chromium`, `chromium-browser`, `google-chrome`,
  `google-chrome-stable`, `microsoft-edge`, `brave-browser` on PATH.
- Fallback: Playwright's bundled Chromium when no system browser is found.
- Android/Termux (`TERMUX_VERSION`, `PREFIX` under `com.termux`,
  `ANDROID_ROOT=/system` with `/system/build.prop`): `watch_session`
  prints `watch unavailable: watch browser mirror is not supported on
  Android/Termux; continuing without the headed browser` and yields `None`.
  `--watch` is opt-in per command; the main command still runs.

## Manual verification checklist (real devices, not run in CI)

Windows (PowerShell):

1. `uv sync --extra all`; `uv run skillrack-cli status` shows
   `config dir: C:\Users\<you>\AppData\Roaming\skillrack`.
2. `uv run skillrack-cli login` stores in Credential Locker (or file if
   keyring unavailable); `status`/`whoami` report backend; `logout` clears.
3. `SKILLRACK_CREDENTIAL_STORE=file` login writes `credentials.json` and
   `status` shows `cred store: file (...)`.
4. `problems show ... --captcha-dir shots` saves PNG; `problems solve`
   with OCR forced to fail shows saved path and prompt without crashing.
5. `--watch` finds Edge/Chrome and opens headed mirror (not on Android).

Android Termux / proot-distro:

1. Install Python ≥3.11 + `tesseract` (optional); `pip install .` (or
   `pip install '.[ocr]'`).
2. `skillrack-cli login` succeeds even with no keyring, reports stored in
   `file (...)`, `status` reports `cred store: file (...)`, file mode 0600.
3. `SKILLRACK_PASSWORD=...` overrides reads without writing the secret.
4. Simulate OCR failure (`SKILLRACK_CAPTCHA_DIR=shots`, no tesseract or
   wrong image) → PNG saved, path shown, prompt/retry/skip works.
5. `problems show ... --watch` prints unsupported warning and completes.

macOS:

1. `uv sync --extra all`; keyring uses Keychain (may prompt once).
2. `--watch` discovers `/Applications/Google Chrome.app` (or Edge/Brave).
3. Config lives in `~/Library/Application Support/skillrack`.
