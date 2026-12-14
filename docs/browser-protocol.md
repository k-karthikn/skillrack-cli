# Browser session protocol (Playwright, headed)

Moved from AGENTS.md (2026-12-13). Read only when driving the browser.

## Session location

The live login lives in the **persistent Chromium profile**, not in
`.auth/auth.json`:

```
~/.cache/ms-playwright/daemon/<daemon-hash>/ud-skillrack-chromium
```

## Commands

```sh
# Open ONCE (only when not running):
playwright-cli -s=skillrack open https://skillrack.com/faces/ui/profile.xhtml --headed --persistent

# Navigate ALWAYS with goto (never `open <url>` again):
playwright-cli -s=skillrack goto <url>
playwright-cli -s=skillrack eval "() => ({url: location.href, loggedIn: (document.body?.innerText||'').includes('Logout')})"
playwright-cli -s=skillrack run-code "async page => { /* inspect/click */ }"
# strip CLI noise:  ... 2>&1 | sed -n '/### Result/,/### Ran/p'
```

**Never** `playwright-cli -s=skillrack open <url>` while running: it relaunches
headless with a temp profile (`/tmp/playwright_chromiumdev_profile-*`), the
window disappears, cookies are gone, you are silently logged out (cost a
session once). `--headed --persistent` only on the very first `open`.

If the user says the browser isn't visible, verify before arguing:
`ps -eo pid,args | grep -i chromium | grep -v grep` — look for `--headless`
and the `--user-data-dir`.

**Cookies:** never run bare `cookie-list` (prints full values; leaked a live
`JSESSIONID` once). Use `state-save <file>` and read programmatically.

## Login form 404 fix (re-apply after any browser restart)

Relative `action="j_security_check"` resolves to a 404. Via `run-code`,
inject a persistent init script rewriting the form action to
`https://skillrack.com/j_security_check`, then reload. Details: `01-login.md`.

## Session state rules

- `.auth/auth.json` is a snapshot, **not** a renewable credential
  (`JSESSIONID` is session-scoped; `state-load` into a fresh profile ≠ login).
- Persistent profile survives only while the server session lives
  (idle timeout ≈82 min observed → cookie present but rejected).
- User logs in manually; never ask/store their password; never brute-force
  (lockout risk). If the visible login page already has credentials
  populated, clicking **Login** is authorized; otherwise leave fields alone.
- `state-save .auth/auth.json` after meaningful session changes.

## Captcha (browser-side)

Arithmetic PNGs decode locally — not a blocker:
`python3 scripts/solve_captcha.py <png>` or `echo <b64> | python3 scripts/solve_captcha.py -`.
For httpx flows see `skillrack_cli/solver/captcha.py` (same OCR + upscale retry).
