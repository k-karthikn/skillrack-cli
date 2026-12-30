# Step 14 — Network-level verification (2026-12-25)

Status: **verified live, read-only**. Transport/edge/mixed-content/session
behaviour reproduced outside the browser (curl, httpx) and inside the headed
persistent Playwright session `-s=skillrack` (user logged in manually).
No state-changing action taken (no solve/run/submit, no feedback save, no
password change, no daily page driven in the browser). Cookie/ViewState
**values never recorded** — names, lengths, and attributes only.

## Edge / DNS / TLS

- Apex, `www`, and `cdn.skillrack.com` all resolve to the same Cloudflare
  anycast addresses (v4+v6); NS = Cloudflare, MX = Zoho. Origin hidden.
- Cert (apex = www): Google Trust Services `WE1`, `CN=skillrack.com`,
  SAN `skillrack.com, *.skillrack.com`, 2026-11-29 → 2027-02-27 (~90 d).
- TLS 1.3 / X25519. **ALPN is `http/1.1` only**: curl offering `h2,http/1.1`
  is answered `http/1.1`; Chrome `nextHopProtocol` is `http/1.1` for
  documents and XHR; HTTP/3 fails to connect. No h2 multiplexing — repeat
  loads rely on the browser cache (PF assets: `Cache-Control: max-age=604800`,
  `cf-cache-status: BYPASS`, served in 0 ms from cache).
- `http://` (apex and www) → `302` to `https://www.skillrack.com/`, and sets
  `AWSALB*` cookies **before** the redirect. Over http the `*CORS` variants
  carry `SameSite=None` **without** `Secure` (dropped by modern browsers).
- `https://skillrack.com/` serves 200 directly — **no apex→www redirect**.
  Host-scoped sessions remain separate (see `01-login.md`).

## Response headers

- HTML/Ajax: `Server: cloudflare`, `cf-cache-status: DYNAMIC`,
  `Cache-Control: private` (pages) / `no-cache` + `Pragma: no-cache` +
  `Expires: -1` (Ajax partials). PF static JS/CSS: `max-age=604800`,
  `Last-Modified: 2024-08-15` (PrimeFaces 14.0.4), `br` when offered.
- **Absent on every response checked:** `Strict-Transport-Security`,
  `Content-Security-Policy`, `X-Frame-Options`, `X-Content-Type-Options`,
  `Referrer-Policy`, `Permissions-Policy`.
- Compression: `br` preferred, then `gzip` (60,102 B page → 5,405 B br /
  5,827 B gzip / ~59 kB identity). The CLI venv has **no `brotli` package**,
  so httpx negotiates gzip only — works, just larger. Cloudflare does not
  block the default `python-httpx` UA (200 + gzip, full cookie set).
- Unknown path → `404`, `Content-Length: 0`, `Allow: GET,OPTIONS,HEAD`,
  still sets `AWSALB*`. `OPTIONS` on `/` and `/faces/index.xhtml` returns
  the full 200 page (no `Allow` header).

## Cookies (names/attributes; values never recorded)

| Name | Host(s) | Len | Attributes |
|---|---|---|---|
| `AWSALB` | apex + www | 124 | non-CORS: no `Secure`/`HttpOnly`; 7-day `Expires` |
| `AWSALBCORS` | apex + www | 124 | `SameSite=None; Secure` (https) |
| `AWSALBTG` | apex + www | 180 | as `AWSALB` |
| `AWSALBTGCORS` | apex + www | 180 | `SameSite=None; Secure` (https) |
| `JSESSIONID` | www only (this login) | 32 hex | `Secure; HttpOnly`, session cookie |
| `oam.Flash.RENDERMAP.TOKEN` | www only | 10 | `Secure; HttpOnly; SameSite=Strict`, session |

- Every anonymous GET mints fresh `AWSALB*` + `JSESSIONID` + oam cookies
  (new session per cookieless hit).
- Browser jar after login held **both** apex and www `AWSALB*` sets (apex
  cookies older, expiring sooner) but `JSESSIONID` only on www — confirms
  the host-scoping pitfall in `01-login.md`; keep the winning host.
- Anonymous home HTML rewrites 21 links/resources with `;jsessionid=…`
  (URL rewriting despite cookies); authenticated pages emit clean hrefs.

## Anonymous auth behaviour

- `GET` of any protected path (`/faces/ui/{login,profile}.xhtml`,
  `/faces/login.xhtml`, `/faces/candidate/{trackshome,codeprogram}.xhtml`)
  unauthenticated → **200 with the identical 11,160-byte login body**, no
  redirect. Session validity therefore **must be judged by body markers**
  (`j_password` present / `Logout` absent), never by status or redirect —
  the CLI already does this.
- `GET /j_security_check` → 200 with a fresh `JSESSIONID` (container
  default), not 405.

## Authenticated flows (browser-captured)

| Flow | Request | Result |
|---|---|---|
| Login | `POST /j_security_check` (303, 494 ms, `Location: /faces/ui/profile.xhtml`, `Content-Length: 0`) | GET profile 200; PF 14.0.4 assets (`theme.css?ln=primefaces-arya&v=e=14.0.4`, jquery, core.js, components.js, …) |
| Category Show (Level 2) | full document POST `codeprogramgroup.xhtml` (477 ms) | body keys exactly `pkglistform:cttbl:0:j_id_41`, `pkglistform_SUBMIT=1`, `jakarta.faces.ViewState`; **query `?gt=&lev=` dropped from request URL** (kept in `Referer`) |
| Track Show | full POST, same URL (514 ms) | keys `pkglistform:j_id_49:0:j_id_4h`, `pkglistform_SUBMIT`, `ViewState`; renders SET001/002/003 (40/25/35) |
| Leaderboard page 2 | XHR POST (461 ms), `Faces-Request: partial/ajax`, `X-Requested-With: XMLHttpRequest`, `Accept: application/xml…` | 200 `text/xml`, `br`; updates `statustbl` (100 rows) + new-ViewState update; **request URL drops `?RT=codetest`** |

- Ajax body (verified): `partial.ajax/source/execute/render=statustbl`,
  `statustbl_pagination=true`, `statustbl_first=100`, `statustbl_rows=100`,
  `statustbl_skipChildren=true`, `statustbl_encodeFeature=true`,
  `status_SUBMIT=1`, `ViewState`. Response `<partial-response>` with
  `<update id="statustbl">` + `<update id="j_id__v_0:jakarta.faces.ViewState:1">`.
- Page-2 rows carry `data-ri="100"…"199"` — **global** row index (rank =
  `data-ri + 1`, as the CLI implements). Supersedes the stale gotcha removed
  from `05-profile-stats.md`.
- Timings (warm, via CF Chennai edge `MAA`): TTFB profile (cold) 876 ms,
  trackshome 303 ms, Level-2 group 391 ms; DOMContentLoaded ≈ load (sync
  scripts block). Unauthenticated curl TTFB ≈ 0.4–0.6 s.
- Console: 2× mixed-content warnings per page — logo requested over
  `http://cdn.skillrack.com/img/logo.gif?pfdrid_c=true`, auto-upgraded to
  https by Chromium. (One `MutationObserver` TypeError in the 2026-12-25
  log is from the agent-injected login-action fix script, not the site.)

## Third parties / CDN

- `cdnjs.cloudflare.com`: Semantic UI 2.4.1 CSS/JS, Font Awesome 6.2.1 —
  **no `integrity`/`crossorigin` (no SRI)**.
- `unpkg.com`: ionicons 4.5.10‑0 CSS + woff2 (font URL says `v=4.5.9-1`).
- `cdn.skillrack.com` is **double-fronted**: Cloudflare in front of
  CloudFront (`Via: …cloudfront.net`, `X-Amz-Cf-Pop: PNQ50`,
  `X-Cache: Hit`), `cf-cache-status: REVALIDATED`, `Age` can exceed
  `max-age=14400`. Profile pics/logo only; app HTML is never cached (`DYNAMIC`).

## Completed-set cards (new observation)

For a completed set the card (`cttbl:<r>:j_id_4s`, form `codetracks`,
action `/faces/candidate/codeprogram.xhtml`) renders **no View button** —
instead: rating stars (`cttbl:<r>:j_id_51_input`), feedback textarea
(`cttbl:<r>:j_id_53`), and `Save Feedback` submit (`cttbl:<r>:j_id_55`).
The documented `cttbl:<r>:j_id_4u` View control is therefore only present
for incomplete sets. `Save Feedback` is state-changing and unmapped in the
CLI — do not submit without explicit approval.

## Logout (partially captured, not executed)

Header `Logout` is `href="#"` with
`PrimeFaces.ab({s:"j_id_14:j_id_25", f:"j_id_14"});return false;` —
a PrimeFaces Ajax POST on nav form `j_id_14`, source `j_id_14:j_id_25`.
Not clicked (would end the mapping session).

## Corrections made from this evidence

- `01-login.md`: login success redirect is **303 See Other**, not 302.
- `05-profile-stats.md`: browser Ajax POST URL carries **no query string**
  (`?RT=` lives in `Referer`/ViewState state; the CLI form below keeps the
  query and works — server ignores it either way); rank gotcha corrected
  to global `data-ri`.

## Still unverified (unchanged — see `07-action-map.md` Known gaps)

InfyTQ 8854 Save/Run + failure paths; non-KICKSTART wrong-answer/
compile-error shapes; `change-password` live submit; live test/contest
participation; certificate claim; pending-program activation
(`viewsolved.xhtml`); other profile-editor saves; daily `mp1` blur-watcher
server effect (deliberately unprobed; daily pages are never driven in the
browser). All mutating flows need explicit per-run approval.
