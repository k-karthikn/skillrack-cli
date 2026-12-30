"""Interactive home menu (bare `skillrack-cli`).

List/menu presenters live in ``interactive_lists``; this module owns
the home loop, dispatch and error handling.
"""

from __future__ import annotations

import httpx

from .. import problems, session
from ..codetests import CodeTestError
from ..leaderboards import LeaderboardError
from ..mcqtests import McqTestError
from ..medals import MedalsError
from ..stats import StatsError
from .context import fail, save_session
from .interactive_lists import (
    _leaderboards_menu,
    _mcq_menu,
    _medals_menu,
    _profile_menu,
    _solved_menu,
    _stats_menu,
)
from .interactive_problems import programming_flow
from .prompter import InquirerPrompter

_ERRORS = (
    problems.ProblemsError,
    session.AuthError,
    httpx.HTTPError,
    LeaderboardError,
    StatsError,
    MedalsError,
    McqTestError,
    CodeTestError,
)


def run_interactive(client, prompter=None, preset_solution=None, preset_blanks=None) -> int:
    prompter = prompter or InquirerPrompter()
    while True:
        try:
            choice = prompter.fuzzy(
                "SkillRack CLI — home:",
                choices=["Programming", "MCQ Tests", "View Solved", "Leaderboards",
                         "Team Medals", "Stats", "Profile", "Exit"],
            )
            if choice == "Exit":
                return 0
            printed = False
            if choice == "Programming":
                programming_flow(client, prompter, preset_solution, preset_blanks)
                printed = True
            elif choice == "MCQ Tests":
                printed = _mcq_menu(client, prompter)
            elif choice == "View Solved":
                printed = _solved_menu(client, prompter)
            elif choice == "Leaderboards":
                printed = _leaderboards_menu(client, prompter)
            elif choice == "Team Medals":
                printed = _medals_menu(client, prompter)
            elif choice == "Stats":
                printed = _stats_menu(client, prompter)
            elif choice == "Profile":
                printed = _profile_menu(client, prompter)
            save_session(client)
            if printed:
                prompter.text("Press Enter to return to menu...")
        except (KeyboardInterrupt, EOFError):
            print("\ninterrupted")
            return 130
        except _ERRORS as exc:
            fail(str(exc))
            continue
