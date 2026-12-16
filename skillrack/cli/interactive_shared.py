"""Shared helpers for the interactive CLI flows (prompts, labels, output)."""

from __future__ import annotations

from . import ui


def _pick(prompter, message: str, labels: list[str]) -> int:
    choice = prompter.fuzzy(message, choices=[*labels, "Back"])
    if choice == "Back" or choice not in labels:
        return -1  # fuzzy no-match returns None -- treat as Back, never crash
    return labels.index(choice)


def set_labels(sets, solved_map: dict[str, int]) -> list[str]:
    labels = []
    for program_set in sets:
        count = solved_map.get(program_set.title)
        if program_set.status:
            tag = f"[{program_set.status.upper()}] "
        elif count and program_set.challenges_count:
            tag = (
                "[COMPLETED] "
                if count >= program_set.challenges_count
                else f"[PARTIAL {count}/{program_set.challenges_count}] "
            )
        else:
            tag = ""
        labels.append(f"{tag}{program_set.title}")
    return labels


def _print_detail(detail) -> None:
    ui.print_statement(detail)


def _print_solutions(prompter, solutions: dict) -> None:
    """Show View Solution code; pick a language first when several exist."""
    labels = list(solutions)
    if len(labels) > 1:
        choice = prompter.select(
            "Solution language:", choices=[*labels, "All languages"]
        )
        if choice in solutions:
            labels = [choice]
    for label in labels:
        print(f"--- {label} ---")
        print(solutions[label])


def _fetch(message, fn, *args, **kwargs):
    with ui.spinner(message):
        return fn(*args, **kwargs)
