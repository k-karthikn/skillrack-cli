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

## Test-page init scripts (2026-12-25, user-supplied)

Scheduled test/daily-style pages auto-close or lock out on
mouse-leave/blur, and block copy/paste in the Ace editor. Disable
both **at launch, for every page**: `playwright-cli open` has no
`--init-script` flag, so open headed+persistent on `about:blank`,
register at **context** level, then `goto` (context init scripts
re-run on every later navigation/new page — verified live):

```sh
playwright-cli -s=skillrack open about:blank --headed --persistent
playwright-cli -s=skillrack run-code --filename=.playwright-cli/init-skillrack.js
playwright-cli -s=skillrack goto https://skillrack.com/faces/ui/profile.xhtml
```

Script (`.playwright-cli/init-skillrack.js`, git-ignored; content
reproduced here so it can be recreated anywhere):

```js
async page => {
  await page.context().addInitScript(() => {
    const ABS = 'https://skillrack.com/j_security_check';
    const fixLogin = () => { // known login 404 fix (see 01-login.md)
      try {
        [...document.forms]
          .filter(f => f.elements && f.elements.j_username && f.elements.j_password)
          .forEach(f => f.setAttribute('action', ABS));
      } catch (e) {}
    };
    try { fixLogin(); } catch (e) {}
    document.addEventListener('DOMContentLoaded', fixLogin);
    document.addEventListener('submit', fixLogin, true);
    try {
      new MutationObserver(fixLogin).observe(document.documentElement, {childList: true, subtree: true});
    } catch (e) {}

    try { // anti-close: page must always look focused/visible
      Object.defineProperty(document, "visibilityState", { get: () => "visible", configurable: true });
      Object.defineProperty(document, "hidden", { get: () => false, configurable: true });
      Document.prototype.hasFocus = () => true;
    } catch (e) {}
    ["visibilitychange", "blur", "mouseleave", "mouseout"].forEach(eventName => {
      window.addEventListener(eventName, e => { e.stopImmediatePropagation(); }, true);
      document.addEventListener(eventName, e => { e.stopImmediatePropagation(); }, true);
    });

    const fixSelection = () => { // copy/paste bypass, incl. Ace
      try {
        if (document.documentElement) {
          document.documentElement.style.userSelect = "text";
          document.documentElement.style.webkitUserSelect = "text";
          document.documentElement.style.msUserSelect = "text";
        }
        document.querySelectorAll(".ace_content").forEach(el => {
          el.style.userSelect = "text";
        });
      } catch (e) {}
    };
    fixSelection();
    document.addEventListener("DOMContentLoaded", fixSelection);
    document.addEventListener("load", fixSelection);
    try {
      new MutationObserver(fixSelection).observe(document.documentElement, {childList: true, subtree: true});
    } catch (e) {}
    ["copy", "cut", "paste", "contextmenu"].forEach(type => {
      document.addEventListener(type, e => e.stopImmediatePropagation(), true);
    });
    document.addEventListener("keydown", e => {
      if (e.ctrlKey || e.metaKey) e.stopImmediatePropagation();
    }, true);
  });
}
```

Verify after any navigation:
`eval "() => ({v: document.visibilityState, h: document.hidden, f: document.hasFocus()})"`
must return `visible / false / true`. Note the Ctrl-key blocker also
blocks Ctrl+A inside Ace — use programmatic editor APIs instead of
keyboard select-all (see `04-contests-tests.md` chunked insert). Do
not rely on init scripts alone mid-test: still never refresh, go
back, or navigate away from test pages (two navigations out = lockout).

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
For httpx flows see `skillrack/solver/captcha.py` (same bitmap decoder).
