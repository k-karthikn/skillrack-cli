# Step 7 — Endpoint / action map

Status: **documented from mapped areas; several live or mutating flows remain intentionally unverified.** This is a normalized index of observed routes and controls, not a claim that every action is safe to automate.

## Transport conventions

- Base host is session-specific: `https://www.skillrack.com` or `https://skillrack.com`. Keep the host that authenticated successfully; cookies are host-scoped.
- Authenticated pages use Jakarta Faces. Initial page reads are `GET`; JSF actions are form `POST`s carrying the latest `jakarta.faces.ViewState`.
- PrimeFaces Ajax posts include `jakarta.faces.partial.ajax=true`, `jakarta.faces.source`, `jakarta.faces.partial.execute`, and `jakarta.faces.partial.render`; responses are `<partial-response>` XML.
- These routes were observed in the live browser and curated in the linked docs. Exact payload examples and raw traces remain in the source docs; this index deliberately avoids duplicating rotating ViewState values.

## Mapped routes and actions

| Area / action | Route | Method and control | Observed result / status | Source |
|---|---|---|---|---|
| Login page bootstrap | `/faces/ui/login.xhtml` | GET | Establishes application session and ALB cookies | [01-login](01-login.md) |
| Authenticate | `/j_security_check` | POST `j_username`, `j_password` | Redirect; follow redirect manually, then verify protected profile page | [01-login](01-login.md) |
| Verify session / home | `/faces/ui/profile.xhtml` | GET | Authenticated chrome includes Logout | [01-login](01-login.md) |
| Logout (CLI) | Local config/keyring | Local action | Deletes stored keyring entry and cookie cache; browser logout request not captured | [01-login](01-login.md) |
| Open programming levels | `/faces/candidate/trackshome.xhtml` | GET | Level/tutorial navigation | [06-programs-courses](06-programs-courses.md) |
| Expand category / track / set | `/faces/candidate/codeprogramgroup.xhtml` with `gt` and optional `lev` | POST clicked JSF component + ViewState | Same-page server-rendered drill-down; controls can renumber after expansion | [02-problems](02-problems.md), [06-programs-courses](06-programs-courses.md) |
| List and paginate problems | `/faces/candidate/codeprogram.xhtml` | GET then PrimeFaces Ajax POST from `pctbl` | Problem cards; `pctbl_first`/`pctbl_rows` page results | [02-problems](02-problems.md) |
| Open problem detail | `/faces/candidate/codeprogram.xhtml` | POST `pctbl:<row>:j_id_5w` + ViewState | Detail and arithmetic CAPTCHA | [02-problems](02-problems.md) |
| Open standard-code editor | `/faces/candidate/codeprogram.xhtml` | POST `capval` + `proceedbtn` + ViewState | Editor appears after correct CAPTCHA; C CTS 6695 and InfyTQ 8854 observed | [02-problems](02-problems.md) |
| Save standard-code solution | `/faces/candidate/codeprogram.xhtml` | Ajax POST source `j_id_bf` | `Code Saved Successfully!!`; verified on approved C CTS 6695 | [02-problems](02-problems.md) |
| Run standard-code solution | `/faces/candidate/codeprogram.xhtml` | Ajax POST source `j_id_bg`; poll `j_id_9c` | Async result; successful run marks item complete and reveals Proceed Next; verified on approved 6695. InfyTQ run untested | [02-problems](02-problems.md) |
| Proceed to next code problem | `/faces/candidate/codeprogram.xhtml` | POST success control `j_id_9i` | Returns to list; completed item disappeared on 6695 | [02-problems](02-problems.md) |
| Daily challenge / test | `/faces/candidate/dailychallenge.xhtml?k=DC|DT` | GET; full POST `capval` + `proceedbtn` → editor; Ajax Save/Run | States: gate (<600), challenge+captcha, dynamic-name editor, completed card; DC 8400 & DT 8482 solved live 2026-12-20; blur watcher `mp1` never sent | [03-daily-challenge](03-daily-challenge.md) |
| Tests home and schedules | `/faces/candidate/testhome.xhtml?TT=ALL`, `selfschedule.xhtml`, `selfschedulecode.xhtml` | GET; schedule selection not submitted | Read-only lists mapped; no live test started | [04-contests-tests](04-contests-tests.md) |
| Past contest report | `/faces/candidate/completedevents.xhtml` | POST `list:cttbl:<row>:j_id_3q` + ViewState | Read-only event report; Go Back control `eventreport:j_id_6c` | [04-contests-tests](04-contests-tests.md) |
| Profile / reports / stats | `/faces/candidate/{reporthome,reportcenter,codereportcenter,scoreanalysis,timeanalysis,leaderboardmcq,leaderboardtest,leaderboarddailychallenge}.xhtml` | GET; report selection/paging via JSF POST/Ajax | Read-only reports mapped; `Analyse Now` not executed | [05-profile-stats](05-profile-stats.md) |
| Daily Challenge / Daily Test leaderboards | `/faces/candidate/leaderboarddailychallenge.xhtml?RT=DAILYCHALLENGE\|RT=DAILYTEST` | GET; ranking table `j_id_40:statustbl` paged via `status` form; recent tab `j_id_40:recentstatustbl` after tab-switch Ajax POST to `j_id_40` | Read-only; 1000 all-time rows + 200 recent (7*24h) rows each; see [05-profile-stats](05-profile-stats.md) |
| Profile editor gate | `/faces/candidate/manageprofile.xhtml` | GET then password-gate submit | Re-auth gate mapped; unlocked page read-only probed; other editor forms unmapped | [05-profile-stats](05-profile-stats.md) |
| Change account password | `/faces/candidate/manageprofile.xhtml` | Ajax POST source `j_id_3u:j_id_3z` on form `j_id_3u`, render `j_id_3u:msg` | Form/onclick live-probed; payload derived from PrimeFaces contract; live submit not executed (state-changing) | [05-profile-stats](05-profile-stats.md) |
| Tutorial course and unit | `/faces/candidate/codeprogramgroup.xhtml?gt=CODETUTOR`, then `tutorprogram.xhtml` | GET/JSF POST; chapter View control; CAPTCHA then `proceedbtn` | Java tutorial editor and progression mapped; three approved runs documented | [06-programs-courses](06-programs-courses.md) |
| Tutorial Save / Run / next | `/faces/candidate/tutorprogram.xhtml` | Ajax Save `j_id_a2`, Run `j_id_a3`; next `j_id_85` | Three explicitly approved Java tutorial runs passed | [06-programs-courses](06-programs-courses.md) |
| LACS / LAB | `/faces/candidate/{webinarcodetrack,dailywebinar,codeprogramsingle,labcodeprograms}.xhtml` | GET; Schedule/Join controls unexecuted | Empty/no active entries in observed account; do not infer action semantics | [06-programs-courses](06-programs-courses.md) |

## Implementation boundary

Implemented CLI support covers authentication, session checks, logout, profile display, profile change-password (offline-verified; live submit awaits approval), **read-only problem browsing with full pagination** (`problems levels|categories|tracks|sets|list|show`), the **catalogue crawler** (`problems crawl`), the **solver** (`problems solve`: captcha bitmap decode → editor → Save/Run+poll; multifib shape live-verified, free-editor shape implemented from mapped payloads) over httpx, and **Daily Challenge/Test** (`daily show|open|solve`; httpx only, gate/completed states handled). The rest of the routes are evidence for future commands, not implemented contracts. Before adding an action, use its source doc to confirm the required form fields, current ViewState handling, response parsing, and state-change consequences. Keep live-test participation, certificate claiming, pending-program activation, other profile editing, and unapproved solution runs out of scope until their specific flows are mapped and authorized.

## Known gaps

- InfyTQ ProgramID 8854 Run/Save results and failure path are not tested.
- Non-KICKSTART wrong-answer/compile-error behavior is not verified; the documented failure shapes come from the basic solver mapping and tutorial probes.
- Live test participation, other profile editor saves, certificate claim, score recomputation, and pending-program activation do not have complete action contracts. Change-password live submission/response text is still unverified (form markup + Ajax payload mapped; offline tests only).
- Engine choice is settled for the mapped form flows: **httpx core** (auth + read-only drill-down verified live 2026-12-13). Daily Challenge/Test are mapped and implemented; the daily blur watcher (`mp1`) server effect is deliberately unprobed. Browser automation remains the evidence/mapping tool and the fallback for JS-only behavior.
