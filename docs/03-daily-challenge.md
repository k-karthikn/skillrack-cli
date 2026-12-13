# Step 3 — Daily Challenge (DC / DT)

Status: **reachable, but ineligible for this account — server-side gate, no client-side bypass.**

## URLs

| Kind | URL |
|---|---|
| Daily Challenge (code) | `/faces/candidate/dailychallenge.xhtml?k=DC` |
| Daily Test (MCQ) | `/faces/candidate/dailychallenge.xhtml?k=DT` |

## Authentication

Both are protected like the rest of the candidate area: unauthenticated → login page (verified). Authenticated → the gate below.

## Eligibility gate (verified with a live logged-in session)

Both `k=DC` and `k=DT` return the same page with:

```
You must have solved at least 600 programs other than DC/DT.
Please solve Tutorials, Tracks programs.
You have solved only 512
```

(Account state at capture: 512 solved.)

## Is it bypassable? No.

Direct-URL access does not leak the challenge. The gated response contains:

- 1 form `j_id_15` (only `j_id_15:j_id_1t_button`, `j_id_15_SUBMIT`, `jakarta.faces.ViewState`)
- 2 tables (page chrome), 1 image, **0** code-challenge nodes
- `hiddenChallengeNodes: 0` — no `#txtCode`, no `.ace_editor`, no program/challenge elements
- body text = only the gate message

So the challenge markup is never rendered; it is a server-side guard, not `display:none`. No URL parameter trick or DOM reveal can bypass it.

The gate does **not** kill the session: after hitting DC and DT, `/faces/ui/profile.xhtml` still showed `Logout` (logged in).

## Navigation

No Daily Challenge link is exposed in the authenticated chrome/menu for an ineligible account (searched anchors/onclick for `dailychallenge`, `Daily`, `DC/DT` → no hits). It becomes relevant only after the 600-program threshold.

## CLI implication

- Implement DC/DT as **gated**: detect the message, surface "not eligible (X/600 solved)", and do not attempt to open a solver.
- Nothing further can be mapped here until the account crosses 600 solved (currently 512 → 88 to go).
- Re-test then; expect the same JSF/PrimeFaces solver pattern as `codeprogram.xhtml` (captcha gate likely), to be confirmed at that time.

## Evidence

- Live probes in session `-s=skillrack` (headed + persistent), 2026-12-13, authenticated as the test account.
- Session stayed valid across DC → DT → profile navigations.
- Raw traces: `.playwright-cli/` (git-ignored).
