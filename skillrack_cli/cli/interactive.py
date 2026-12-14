"""Interactive home menu (bare `skillrack-cli`): implemented areas only.

Lists (solved counts, leaderboards, report rows) are presented as
fuzzy-search option lists -- all pages fetched up front, one clean
prompt line per screen -- instead of raw prints that scroll away.
Raw statement/profile/score prints keep a Press-Enter pause.
"""

from __future__ import annotations

import httpx

from .. import credentials, leaderboards, problems, session, stats, stats_score
from ..problems.solved import fetch_solved
from .context import fail
from . import ui
from ..watch import watch_session
from .interactive_problems import programming_flow
from .prompter import InquirerPrompter


def _solved_menu(client, prompter) -> bool:
    kind = prompter.fuzzy("View Solved:", choices=["tracks", "tutorials", "tests", "Back"])
    if kind == "Back":
        return False
    with ui.spinner('Loading solved counts...'):
        result = fetch_solved(client, kind)
    labels = [f"{row.count:>4}  {row.title}" for row in result.rows]
    total = f" ({result.total} Programs Solved)" if result.total is not None else ""
    prompter.fuzzy(f"Solved {kind}{total}:", choices=labels)
    return False


def _leaderboards_menu(client, prompter) -> bool:
    board = prompter.fuzzy("Leaderboard:", choices=["code", "mcq", "Back"])
    if board == "Back":
        return False
    with ui.spinner('Loading leaderboard (all pages)...'):
        result = leaderboards.fetch_board(client, board, page=None)
    saved = credentials.saved_username() or ""
    own = saved.split("@")[0] if saved else None
    labels = [
        f"{e.rank:>4}. {e.name} ({e.branch}, {e.registration}) — {e.score}"
        + ("  <- you" if own and e.registration == own else "")
        for e in result.entries
    ]
    prompter.fuzzy(result.note or f"{board} leaderboard:", choices=labels)
    return False


def _stats_menu(client, prompter) -> bool:
    section = prompter.fuzzy("Stats:", choices=["mcq", "code", "score", "time", "Back"])
    if section == "Back":
        return False
    if section == "mcq":
        with ui.spinner('Loading MCQ reports...'):
            rows = stats.fetch_mcq_list(client)
        pick = prompter.fuzzy(
            "MCQ exams:", choices=[f"{r.name} — {r.score} ({r.date})" for r in rows]
        )
        if not pick:
            return False
        idx = next(i for i, r in enumerate(rows) if pick.startswith(r.name))
        with ui.spinner('Loading exam detail...'):
            detail = stats.fetch_mcq_detail(client, idx)
        print(detail.name)
        for line in detail.summary_lines:
            print(f"  {line}")
        for q in detail.questions:
            print(f"  {q.label} {q.secs} [{q.score}] {q.text[:120]}")
        return True
    if section == "code":
        with ui.spinner('Loading code reports...'):
            rows = stats.fetch_code_reports(client)
        pick = prompter.fuzzy(
            "Code tests:", choices=[f"{r.name} — {r.window}" for r in rows]
        )
        if not pick:
            return False
        idx = next(i for i, r in enumerate(rows) if pick.startswith(r.name))
        with ui.spinner('Loading summary...'):
            print(stats.fetch_code_summary(client, idx))
        return True
    if section == "score":
        with ui.spinner('Loading score analysis...'):
            result = stats_score.fetch_score_analysis(client)
        if result.previous_at:
            print(f"Previous Analysis at: {result.previous_at}")
        for card in result.topics + result.subtopics:
            verdict = f" [{card.verdict}]" if card.verdict else ""
            print(f"  {card.name}: Correct = {card.correct}  Wrong = {card.wrong}{verdict}")
        return True
    with ui.spinner('Analyzing time...'):
        time_rows = stats_score.fetch_time_questions(client)
    for row in time_rows:
        print(f"  {row.time_spent}  [{row.topic} / {row.subtopic}]  {row.question[:140]}")
    return True


def _profile_menu(client, prompter) -> bool:
    password = credentials.get_password()
    if not password:
        print(fail("no stored password -- run `login` first"))
        return False
    with ui.spinner('Unlocking profile...'):
        html = session.unlock_profile(client, password)
        info = session.parse_profile(html)
        resume = session.fetch_resume(client, info.profile_url)
    session.save_cookies(client)
    ui.print_profile_text(session.format_profile(info, resume))
    return True


def run_interactive(client, prompter=None, preset_solution=None, preset_blanks=None,
                    watch_enabled: bool = False, watch_dir: str = "watch-shots") -> int:
    with watch_session(client, enabled=watch_enabled, shot_dir=watch_dir) as watcher:
        return _run_loop(client, prompter, preset_solution, preset_blanks, watcher)


def _run_loop(client, prompter, preset_solution, preset_blanks, watcher) -> int:
    prompter = prompter or InquirerPrompter()
    try:
        while True:
            choice = prompter.fuzzy(
                "SkillRack CLI — home:",
                choices=["Programming", "View Solved", "Leaderboards",
                         "Stats", "Profile", "Exit"],
            )
            if choice == "Exit":
                return 0
            printed = False
            if choice == "Programming":
                programming_flow(client, prompter, preset_solution, preset_blanks, watcher=watcher)
                printed = True
            elif choice == "View Solved":
                printed = _solved_menu(client, prompter)
            elif choice == "Leaderboards":
                printed = _leaderboards_menu(client, prompter)
            elif choice == "Stats":
                printed = _stats_menu(client, prompter)
            elif choice == "Profile":
                printed = _profile_menu(client, prompter)
            session.save_cookies(client)
            if printed:
                prompter.text("Press Enter to return to menu...")
    except (KeyboardInterrupt, EOFError):
        print("\ninterrupted")
        return 130
    except (problems.ProblemsError, session.AuthError, httpx.HTTPError) as exc:
        return fail(str(exc))
