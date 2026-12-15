Read first:
- /home/karthi/Projects/skillrack-solutions/docs/README.md,
  ANSWER-FORMATS.md, answer-format-examples.md, answer-formats.json
- /home/karthi/Projects/skillrack-cli/AGENTS.md + docs/HANDOFF.md
  (rules/map only; don't dump everything into AGENTS.md)

TASK: Harvest + write solutions for ALL Level 2 (CODETRACK) programs into
/home/karthi/Projects/skillrack-solutions — statements/ and solutions/.
Coordinates: `problems crawl --level 2` (cached 15 min) gives every
category/track/set/problem; browse with
`problems list --level 2 --category C --track T --set S` (all pages).

Cases:
1. ALREADY SOLVED: on this site solved problems disappear from lists and
   cannot be re-opened — there is NO inspected-answer source, except the
   few already recorded in docs/02-problems.md + answer-format-examples.md
   marked [verified] (7866, 7867, 7868, 7869, 9862). Reuse those verbatim,
   status: verified-recorded. Everything else: treat as unsolved-authored.
2. NOT SOLVED (the vast majority): write the solution from the statement.
   Statement: `problems show --level 2 --category C --track T --set S
   --program-id PID`. Editor contract: `problems editor --level 2 ...`
   (read-only; saves/runs nothing) — record kind, languages, initial_code,
   blanks/template verbatim. NEVER inspect site solutions: no
   `problems solution`, no browser View Solution (points risk).

HARD RULES:
- NO Save, NO Run, NO custom tests, NO verification runs. Write only.
- Language: Python where the editor selector allows it; otherwise the
  fixed language (e.g. Recursion multifib is C-only). Record
  languages_available from the editor probe, never from the track card.
- Classify by contract C1-C6/multifib from initial_code (C2 main
  boilerplate is most common; C3 = function body only, do NOT add main;
  C4 multifib = blanks). Record submit_as: full|snippet|blanks.

FILE FORMAT:
- statements/<pid>.md — YAML frontmatter: program_id, level, category_index,
  track_index, set_index, title, languages_available, language_used,
  contract, shape, submit_as, status: verified-recorded | unsolved-authored.
  Body: full statement text, example program/IO verbatim (indentation
  preserved), initial_code verbatim, blanks template if multifib.
- solutions/<pid>.<ext> — exact txtCode to submit later (ext: py/java/c/cpp);
  multifib instead: solutions/<pid>.blanks (JSON list, fills in order).
- Skip nothing: every set on every Level 2 track. Report counts
  (done/authored/verified-recorded) at the end. Pilot KICKSTART SET001
  first, then the rest in the same session.
- If skillrack-solutions is a git repo, commit per completed track.
  Never commit secrets/cookies/tokens.