"""Interactive home menu (bare `skillrack-cli`): implemented areas only."""

from __future__ import annotations

import httpx

from .. import credentials, leaderboards, problems, session, stats, stats_score
from ..problems.solved import fetch_solved
from .context import fail
from .interactive_problems import programming_flow
from .prompter import InquirerPrompter


def _solved_menu(client, prompter) -> None:
    kind = prompter.select(
        "View Solved:", choices=["tracks", "tutorials", "tests", "Back"]
    )
    if kind == "Back":
        return
    result = fetch_solved(client, kind)
    total = f" ({result.total} Programs Solved)" if result.total is not None else ""
    print(f"{result.kind}{total}: {len(result.rows)} entries")
    for row in result.rows:
        print(f"  {row.count:>4}  {row.title}")


def _leaderboards_menu(client, prompter) -> None:
    board = prompter.select("Leaderboard:", choices=["code", "mcq", "Back"])
    if board == "Back":
        return
    result = leaderboards.fetch_board(client, board, page=0)
    saved = credentials.saved_username() or ""
    own = saved.split("@")[0] if saved else None
    print(leaderboards.format_board(result, own_roll=own))


def _stats_menu(client, prompter) -> None:
    section = prompter.select(
        "Stats:", choices=["mcq", "code", "score", "time", "Back"]
    )
    if section == "Back":
        return
    if section == "mcq":
        for row in stats.fetch_mcq_list(client):
            print(f"{row.index}  {row.name} (REFID {row.refid}) — {row.score} — {row.date}")
    elif section == "code":
        for row in stats.fetch_code_reports(client):
            print(f"{row.index}  {row.name} (Id-{row.test_id}) — {row.window}")
    elif section == "score":
        result = stats_score.fetch_score_analysis(client)
        if result.previous_at:
            print(f"Previous Analysis at: {result.previous_at}")
        for card in result.topics + result.subtopics:
            verdict = f" [{card.verdict}]" if card.verdict else ""
            print(f"  {card.name}: Correct = {card.correct}  Wrong = {card.wrong}{verdict}")
    else:
        for row in stats_score.fetch_time_questions(client):
            print(f"  {row.time_spent}  [{row.topic} / {row.subtopic}]  {row.question[:140]}")


def _profile_menu(client, prompter) -> None:
    password = credentials.get_password()
    if not password:
        print(fail("no stored password -- run `login` first"))
        return
    html = session.unlock_profile(client, password)
    info = session.parse_profile(html)
    resume = session.fetch_resume(client, info.profile_url)
    session.save_cookies(client)
    print(session.format_profile(info, resume))


def run_interactive(client, prompter=None, preset_solution=None, preset_blanks=None) -> int:
    prompter = prompter or InquirerPrompter()
    try:
        while True:
            choice = prompter.select(
                "SkillRack CLI — home:",
                choices=["Programming", "View Solved", "Leaderboards",
                         "Stats", "Profile", "Exit"],
            )
            if choice == "Exit":
                return 0
            if choice == "Programming":
                programming_flow(client, prompter, preset_solution, preset_blanks)
            elif choice == "View Solved":
                _solved_menu(client, prompter)
            elif choice == "Leaderboards":
                _leaderboards_menu(client, prompter)
            elif choice == "Stats":
                _stats_menu(client, prompter)
            elif choice == "Profile":
                _profile_menu(client, prompter)
            session.save_cookies(client)
            # Pause so output stays readable (100-row boards etc.);
            # without this the home prompt immediately scrolls it away.
            prompter.text("Press Enter to return to menu...")
    except KeyboardInterrupt:
        print("\ninterrupted")
        return 130
    except (problems.ProblemsError, session.AuthError, httpx.HTTPError) as exc:
        return fail(str(exc))
