"""Interactive list/menu presenters (solved, leaderboards, stats, medals).

Split from ``interactive`` to keep files small; each returns whether a
Press-Enter pause is expected.
"""

from __future__ import annotations

from .. import credentials, leaderboards, medals, session, stats
from ..leaderboards.format import format_entry
from ..problems.solved import fetch_solved
from . import ui
from .context import fail, guarded, own_roll, save_session
from .stats_cmds import (
    format_code_summary,
    print_mcq_detail,
    print_score,
    print_time,
)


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


LEADERBOARD_CHOICES = {
    "code": ("code", "all"),
    "mcq": ("mcq", "all"),
    "dailychallenge": ("dailychallenge", "all"),
    "dailytest": ("dailytest", "all"),
    "dailychallenge (recent)": ("dailychallenge", "recent"),
    "dailytest (recent)": ("dailytest", "recent"),
}


def _leaderboards_menu(client, prompter) -> bool:
    choice = prompter.fuzzy(
        "Leaderboard:",
        choices=[*LEADERBOARD_CHOICES, "Back"],
    )
    if choice == "Back":
        return False
    board, ranking = LEADERBOARD_CHOICES[choice]
    with ui.spinner('Loading leaderboard (all pages)...'):
        result = leaderboards.fetch_board(
            client, board, page=None, ranking=ranking
        )
    own = own_roll()
    labels = [format_entry(entry, own) for entry in result.entries]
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
        print_mcq_detail(detail)
        return True
    if section == "code":
        with ui.spinner('Loading code reports...'):
            rows = stats.fetch_code_reports(client, with_summaries=True)
        labels = [
            f"{r.name} — {r.window}"
            + (
                f" [{r.summary.solved}/{r.summary.total}, {r.summary.points} pts]"
                if r.summary
                else ""
            )
            for r in rows
        ]
        pick = prompter.fuzzy("Code tests:", choices=labels)
        if not pick:
            return False
        idx = next(i for i, r in enumerate(rows) if pick.startswith(r.name))
        summary = rows[idx].summary
        if summary is None:
            with ui.spinner('Loading summary...'):
                summary = stats.fetch_code_summary(client, idx)
        print(format_code_summary(summary))
        return True
    if section == "score":
        with ui.spinner('Loading score analysis...'):
            result = stats.score.fetch_score_analysis(client)
        print_score(result)
        return True
    with ui.spinner('Analyzing time...'):
        time_rows = stats.score.fetch_time_questions(client)
    print_time(time_rows)
    return True


def _profile_menu(client, prompter) -> bool:
    password = credentials.get_password()
    if not password:
        fail("no stored password -- run `login` first")
        return False
    with ui.spinner('Unlocking profile...'):
        info, resume = session.load_profile(client, password)
    save_session(client)
    ui.print_profile_text(session.format_profile(info, resume))
    return True


def _mcq_menu(client, prompter) -> bool:
    from .mcqtests_interactive import schedule_flow, take_flow

    while True:
        choice = prompter.fuzzy(
            "MCQ Tests:",
            choices=["Browse/schedule MCQ test", "Take scheduled test", "Back"],
        )
        if choice == "Back":
            return False
        if choice == "Browse/schedule MCQ test":
            schedule_flow(client, prompter)
        elif choice == "Take scheduled test":
            take_flow(client, prompter)
        save_session(client)


def _medals_menu(client, prompter) -> bool:
    mode = prompter.fuzzy(
        "Team Medals:", choices=["Summary", "Students", "Search", "Back"]
    )
    if mode == "Back":
        return False
    own = own_roll()
    if mode == "Search":
        text = prompter.text("First name:")
        if not text:
            return False
        result, code = guarded(
            lambda c: medals.fetch_medals(c, filter_text=text),
            (medals.MedalsError,),
        )
        if code:
            return False
        print(medals.format_medals(result, own_roll=own, include_students=True))
        return True
    result, code = guarded(
        lambda c: medals.fetch_medals(
            c, students=(mode == "Students")
        ),
        (medals.MedalsError,),
    )
    if code:
        return False
    if mode == "Students":
        labels = [medals.format_student(s, own) for s in result.students]
        if not labels:
            print("no student medals")
            return False
        prompter.fuzzy("Student Medals:", choices=labels)
        return False
    print(medals.format_medals(result, own_roll=own))
    return True
