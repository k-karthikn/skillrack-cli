# SkillRack — Step 1: Login & Session

Status: **WORKING** (verified in headed persistent Playwright browser)

## Stack
- Server-rendered **Jakarta Faces (JSF) 14 + PrimeFaces** on Java.
- All "pages" are Facelets: canonical URL form `/faces/<page>.xhtml`.
- Dynamic interactions are JSF `POST`s carrying `jakarta.faces.ViewState` (+ `javax.faces.partial.ajax` for Ajax). There is **no REST/JSON API**; results are HTML fragments.
- Fronted by an **AWS Application Load Balancer** (sticky cookies `AWSALB`, `AWSALBCORS`, `AWSALBTG`, `AWSALBTGCORS`).

## Authentication (container FORM auth)
The site uses the servlet-container FORM login mechanism, not a JSF action.

- Auth endpoint: **`POST https://skillrack.com/j_security_check`** (site root).
- Form fields: `j_username`, `j_password` (`application/x-www-form-urlencoded`).
- No captcha on login.
- Success  → `303 See Other` redirect to the originally requested protected resource; authenticated `JSESSIONID` is set (browser-captured 2026-12-25, 494 ms — see `14-network-verification.md`).
- Failure  → `200` with the app's own page: *"Your LoginId and Password combination is Not Valid"* (no redirect).

### The 404 trap (important)
The login page is served at `/faces/ui/profile.xhtml` (and `/faces/login.xhtml`). Its auth form is declared with a **relative** action:

```html
<form method="POST" action="j_security_check"> ... </form>
```

Because the document lives under `/faces/ui/` (or `/faces/`), the browser resolves that to `/faces/ui/j_security_check` (or `/faces/j_security_check`). That path **404s on a top-level navigation**, which is the *"This skillrack.com page can't be found … HTTP ERROR 404"* error.

- A plain `fetch()` POST to those paths returns `200`, but a real form navigation is rejected → do **not** rely on the relative path.
- The correct target is the **absolute root** `https://skillrack.com/j_security_check`.

### Fix used for the interactive browser
Inject a persistent init script that rewrites the auth form's action to the absolute endpoint (survives refreshes):

```js
const ABS = 'https://skillrack.com/j_security_check';
const fix = () => {
  [...document.forms]
    .filter(f => f.elements && f.elements.j_username && f.elements.j_password)
    .forEach(f => f.setAttribute('action', ABS));
};
fix();
document.addEventListener('DOMContentLoaded', fix);
document.addEventListener('submit', fix, true);
new MutationObserver(fix).observe(document.documentElement, {childList:true, subtree:true});
```

For a future CLI, login is trivially `httpx`-able: `POST /j_security_check` with the two fields, keep the returned `JSESSIONID` + AWSALB cookies.

### Post-login 404 artifact (cosmetic)

After a successful `POST /j_security_check`, the container redirects back to the page that triggered auth. If that was `/faces/ui/login.xhtml`, the browser shows:

```
This skillrack.com page can’t be found
No webpage was found for the web address: https://skillrack.com/faces/ui/login.xhtml
HTTP ERROR 404
```

The login **has succeeded** — the session cookie is valid. Just navigate to `/faces/ui/profile.xhtml` and the authenticated page loads. Treat `login.xhtml` as a redirect target only, not a page to render; a CLI should follow the redirect and re-check auth via a protected URL instead of trusting the final 404.

## Session
- Cookies that matter: **`JSESSIONID`** (auth), plus `AWSALB*` sticky-routing cookies and `oam.Flash.RENDERMAP.TOKEN` (flash scope).
- Saved browser storage state: `.auth/auth.json` (git-ignored).
- Post-login verified state: `hasLoginForm:false`, `Logout` present, page `/faces/ui/profile.xhtml`.

### Where the session actually lives (learned the hard way)
The login survives browser restarts only through the **persistent Chromium profile**:

```
~/.cache/ms-playwright/daemon/<daemon-hash>/ud-skillrack-chromium
```

(`playwright-cli -s=skillrack open <url> --headed --persistent`)

- Reopening with `--persistent` came back **already logged in without re-entering the password** — proof that this profile, not `.auth/auth.json`, is the real auth store.
- `.auth/auth.json` is only a snapshot of the same cookies. It is **not** a renewable credential: `JSESSIONID` is session-scoped (`expires=-1`) and dies with the server session, so `state-load` into a fresh profile does **not** log you in.
- **Server-side idle timeout (observed):** reopened the same profile after ~82 min idle → cookie still present, server rejected it, login page shown. Restoring the profile cannot revive an expired server session; a fresh manual login is required. Keep this in mind before long gaps between mapping sessions.
- Dangerous pitfall: running `open <url>` **without** `--headed --persistent` restarts the browser with a throw-away temp profile (`/tmp/playwright_chromiumdev_profile-*`), which silently logs you out and hides the window (headless). **Never do that mid-session.**
  - Correct pattern: `open ... --headed --persistent` **once**, then navigate with `goto <url>` (never `open <url>` again).
  - If the profile is wiped, logging in again is unavoidable.

**CLI consequence:** do not build the CLI on browser storage state. Log in directly with `POST /j_security_check` and keep the returned cookies (`JSESSIONID` + `AWSALB*`) per run, re-login on redirect-to-login.

## Authenticated navigation (top menu)
| Label | URL |
|---|---|
| Home | `/faces/ui/profile.xhtml` |
| Reports | `/faces/candidate/reporthome.xhtml` |
| Profile | `/faces/candidate/manageprofile.xhtml` |
| Help | `/faces/candidate/help.xhtml` |
| Code/MCQ Tests | `/faces/candidate/testhome.xhtml?TT=ALL` |
| Programming | `/faces/candidate/trackshome.xhtml` |
| Prime Content | `/faces/candidate/codeprogramgroup.xhtml?lev=100&gt=CODETRACK` |
| Paid Events | `/faces/candidate/eventviewpaid.xhtml` |
| Live Assisted Coding Sessions | `/faces/candidate/webinarcodetrack.xhtml` |
| E-Certificates | `/faces/candidate/certificates.xhtml` |
| Buy Plans | `/faces/candidate/credits.xhtml` |
| Past Contests | `/faces/candidate/completedevents.xhtml` |
| CTC Indicator | `/faces/candidate/ctc.xhtml` |
| Articles | `/faces/ui/articles.xhtml` |
| Team Medals | `/faces/ui/reputation.xhtml` |
| Notifications | `/faces/ui/notification.xhtml` |

## CLI auth layer (implemented)

`skillrack/` now has a working auth layer — no browser, pure `httpx`:

| Command | Does |
|---|---|
| `skillrack-cli login [--user ROLL]` | hidden password prompt → `POST /j_security_check` → verifies a protected page → stores the password in the **OS keyring** (or automatic private-file fallback) and cookies in the platform config dir (0600) |
| `skillrack-cli login --password-stdin` | same, password piped on stdin (scripts). There is deliberately **no** `--password` flag |
| `skillrack-cli whoami` | reuses cached cookies, auto re-logins from the credential store if they expired; prints active credential backend |
| `skillrack-cli profile show [--ask-password]` | clears the profile re-auth gate, then prints the unlocked page |
| `skillrack-cli logout` | deletes password entries from **both** keyring and file fallback, the cookie file, the remembered login id, and the watch browser profile |
| `skillrack-cli status` | paths, active credential backend, whether a password/cookie cache exists |

Storage (cross-platform; details/checklist in [09-platforms.md](09-platforms.md)):
- Password: OS keyring (service `skillrack-cli`, account = roll number) when usable;
  otherwise automatic fallback to private `$CONFIG_DIR/credentials.json` (atomic, 0600
  on POSIX) — needed on Android Termux/proot, headless servers, keyring-less hosts.
- Only the username is written to `config.json` (0600); cookies go to `cookies.json`
  (0600) in the same config dir.
- Config dir: Linux `$XDG_CONFIG_HOME/skillrack` or `~/.config/skillrack`; macOS
  `~/Library/Application Support/skillrack`; Windows `%APPDATA%\skillrack`.
  `SKILLRACK_CONFIG_DIR` overrides everything (used by tests).
- Env controls: `SKILLRACK_CREDENTIAL_STORE=auto|keyring|file` (default auto),
  `SKILLRACK_PASSWORD` (read-only override, never written to disk).
- `login` no longer aborts when no keyring exists: it stores in the file fallback
  and reports `password stored in file (...)`. If storing fails after auth
  succeeded, cookies remain usable and the command reports the failure clearly.
- `status` / `whoami` print the active backend (`cred store:` / `credential store:`).

**Login id format.** The site header renders `NAME-<roll>@<college>` (here
`TEST USER-123456789012@vec`), and that `roll@college` string is what the login form
expects — `123456789012` alone is not the login id. `login` accepts it verbatim, warns when the
`@` is missing, and prints the canonical id from the page after authenticating. On success the
secret is filed under **both** the typed id and the canonical `roll@college`, so later lookups
work either way; `get_password` additionally falls back from `roll@college` to the bare roll.

### Login flow: bootstrap first, then the FORM POST

`POST /j_security_check` on its own is not enough. Verified behaviour:

1. `GET /faces/ui/login.xhtml` — the JSF app creates its session and the ALB hands out
   `AWSALB*` stickiness cookies. Skipping this gives the container nothing to attach to.
2. `POST /j_security_check` with **only** `j_username` / `j_password` (no ViewState, no
   `_SUBMIT` marker — that form is plain container auth), `Referer`/`Origin` set to the login
   page. Sent with `follow_redirects=False` so the response can be classified.
3. Walk the `Location` from the 303 by hand — the redirect may carry `;jsessionid=…`, which is
   the only place the new session id appears.
4. Verify `GET /faces/ui/profile.xhtml` shows `Logout`.

Failure signatures:

| Response | Meaning |
|---|---|
| 200 with *"Your LoginId and Password combination is Not Valid"* (and still `name="j_password"`) | credentials rejected — **no retry, no lockout risk taken** |
| 303, but the follow-up page is still the login form | accepted, session did not stick (host/domain problem) |

`JSESSIONID` is **host-scoped**: `skillrack.com` and `www.skillrack.com` each have their own, and
the browser jar carries both. A login POSTed to `www` can leave the authenticated id on the apex
domain, so the next `www` GET sees the anonymous one. Because of that the CLI tries
`https://www.skillrack.com` then `https://skillrack.com`, and remembers the winning host in
`cookies.json` (`base_url`), which `_client()` reuses. A rejection is never retried on the second
host.

`login --debug` prints the trace (`GET/POST`, status, `Location`, cookie **names** only, never
values) so a failure can be reported without leaking a session.

**Verified live 2026-12-13** (real account, `www` won, no fallback needed):

```
logged in as TEST USER (123456789012@vec)
session cached in ~/.config/skillrack/cookies.json (host: https://www.skillrack.com)
password stored in Keyring (SecretService)
```

followed by `status` → `config file: present`, `username: 123456789012@vec`, `password: stored`,
`whoami` → authenticated, and `profile show` printing the unlocked editor. Note the earlier
failure was **not** a bad password: the pre-bootstrap POST was accepted but the authenticated
`JSESSIONID` never reached the next request.

Cross-platform follow-up (2026-12-15): keyring-less hosts (e.g. Android
Termux/proot) use the private `credentials.json` fallback; `login` prints
`password stored in file (<path>, mode 0600)` and `status` shows
`cred store:  file (<path>)`. Offline tests cover keyring, file fallback,
`SKILLRACK_CREDENTIAL_STORE`, `SKILLRACK_PASSWORD`, dual-id lookup, and
logout clearing both stores and the remembered login id. See [09-platforms.md](09-platforms.md).

`profile` with no subcommand runs `show` (same defaults, `--ask-password` / `--raw` still work).

### Two independent states (this trips people up)

| State | Evidence in `status` | What works |
|---|---|---|
| cookies cached only (e.g. imported from the browser) | `cookies: present`, `config file: missing`, `password: not stored` | `whoami` |
| full `login` done | `config file: present`, `username: …`, `password: stored` | everything, including `profile show` |

`profile show` fails with *"no password available to unlock the profile gate"* when only the
first state holds — the gate needs the password itself, not just the session. Run `login` once
(or `profile show --ask-password` for a single command).

### Profile re-auth gate — confirmed payload

`GET /faces/candidate/manageprofile.xhtml` renders a second password form. The gate is form
`j_id_3i` (its **own** `jakarta.faces.ViewState`, distinct from the nav form `j_id_14`):

```html
<input id="j_id_3i:j_id_3l" name="j_id_3i:j_id_3l" type="password" placeholder="Your Current Password">
<button id="j_id_3i:j_id_3m" name="j_id_3i:j_id_3m" type="submit">Proceed</button>
<input type="hidden" name="j_id_3i_SUBMIT" value="1">
<input type="hidden" name="jakarta.faces.ViewState" value="…">
```

Captured browser submit (live-verified 2026-12-17 — the submitter button is included):

```
j_id_3i:j_id_3l=…&j_id_3i:j_id_3m=&j_id_3i_SUBMIT=1&jakarta.faces.ViewState=<from j_id_3i>
```

The `<button>` has no `value`, but its name is still posted with an empty value. That
`j_id_3i:j_id_3m=` field is required: without it JSF never invokes the Proceed action,
the gate simply re-renders (no error message), and the CLI misleadingly reports a rejected
password. One attempt only: a second wrong password could risk a lockout, so the CLI does
not retry.

## Open question for the CLI engine
Login itself is `httpx`-friendly. Whether the rest of the app can be driven purely by `httpx` depends on how much of each page is rendered server-side vs. fetched via JSF Ajax; decided after mapping the Problems area.
