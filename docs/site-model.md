# Site model + hard-won solver rules

Moved from AGENTS.md (2026-12-13). Within-area payloads live in `docs/0*.md`;
this file is the cross-cutting model. Do not re-derive; verify against it.

## Transport model

- **Jakarta Faces 14 + PrimeFaces**, server-rendered, no REST/JSON API.
- Pages `/faces/<area>.xhtml`; one URL often covers list → detail → editor
  via POST-carried state.
- Every state change = form POST with rotating `jakarta.faces.ViewState`
  (always reuse the latest from DOM / last partial response).
- Ajax = same POST + `jakarta.faces.partial.ajax=true`, `.source`, `.execute`,
  `.render`; response is `<partial-response>` XML (`skillrack/partial.py`).
- **PF execute/render lists are SPACE-joined** (comma = one bogus id, action
  silently no-ops) and **PF serializes the whole form** on every partial
  post (see `problems/payload notes` in `docs/02-problems.md`).
- Pagination (datagrid): `<id>_pagination=true`, `<id>_skipChildren=true`,
  `<id>_first`, `<id>_rows`; page size/total in the paginator script config.
- AWS ALB: keep `AWSALB*` cookies together with `JSESSIONID`.
- Auth: container FORM `POST /j_security_check` (`j_username`/`j_password`),
  httpx-able, no captcha. Success is `303` (not 302). Hosts `www.`/apex are
  separate sessions — try www first, remember which host authenticated
  (`session/` package).
- Edge (live-verified 2026-12-25, detail: `14-network-verification.md`):
  Cloudflare-fronted, **HTTP/1.1-only ALPN** (no h2/h3), `br`/`gzip`;
  unauthenticated protected GETs return the login body with **200** (judge
  session validity by body markers); browser JSF POSTs drop the page query
  string (`?gt=&lev=`, `?RT=` survive only in `Referer`/ViewState).

## Entry points / key ids (detail in area docs)

| Area | Entry | Key ids |
|---|---|---|
| Levels home | `candidate/trackshome.xhtml` | — |
| CODETRACK levels 2–6 | `candidate/codeprogramgroup.xhtml?gt=CODETRACK&lev=N` | cat Show `pkglistform:cttbl:<r>:j_id_41`, track Show `pkglistform:j_id_49:<r>:j_id_4h`, set View `cttbl:<r>:j_id_4u` |
| Level 1 tutorials | `candidate/lev1.xhtml` → `?gt=CODETUTOR` | same Show buttons; chapters `j_id_4i:cttbl:<r>:j_id_4q` / `completedtbl:<r>:j_id_4z` |
| Problem list/detail/editor | `candidate/codeprogram.xhtml` | form `pcform`, Solve `pctbl:<r>:j_id_5w`; detail `capval`+`proceedbtn` |
| Free editor | same URL | `txtCode`, Ace `ctracktxtCode`, `langs_input` (C=2, CPP23=9, Java=1, Python3=7), Save/Run by label, poll `j_id_9c`→`progresspanel` |
| Multifib editor | same URL | `#multifibpanel` `<pre>` + blank inputs, Run by label |
| Tutor editor | `candidate/tutorprogram.xhtml` | `txtCode`, Save/Run by label (`j_id_a2`/`j_id_a3` observed) |
| Daily Challenge/Test | `candidate/dailychallenge.xhtml?k=DC\|DT` | captcha `capval`+`proceedbtn`; generated code field (not `txtCode`); hidden `mp1` on window blur — httpx only, never mirror; one-shot per day | `03-daily-challenge.md` |
| View Solved | `candidate/viewsolved.xhtml` | `solcnt` selector `tr\|co\|te`; ⚠️ “Check Pending Programs” state-changing |

## Solver rules (browser editor; httpx equivalents in `solver/`)

- `cs()` sync: set **both** Ace session and `#txtCode` textarea in one
  synchronous block before Run, or editor resets from textarea.
- Stop PrimeFaces polls (`PrimeFaces.widgets[k].stop?.()`) before editing —
  snapshot polls overwrite editor with server state.
- Run is async: “Please wait…” then ~5s poll of `progresspanel` to terminal.
- Results: success (`Great! Your code has passed…` + Proceed Next), wrong
  answer (Input/Expected/Your output), compile error (stderr), custom pass.
- Free-code textarea name can be generated per page load (Daily Challenge/Test
  use e.g. `nzqydny…`); solver discovers it via `Editor.code_field` and uses it
  in snapshot/Save/Run payloads.
- **A successful real Run marks the problem solved** (removed from list).
  Never run unapproved solutions. No separate Submit in KICKSTART — Run evaluates.
- View Solution is client-side only (`showSolution()`), no request.
