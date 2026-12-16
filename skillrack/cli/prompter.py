"""Interactive prompt abstraction (InquirerPy, imported lazily)."""

from __future__ import annotations


class InquirerPrompter:
    """Real terminal prompter backed by InquirerPy (lazy import)."""

    def _inquirer(self):
        from InquirerPy import inquirer  # heavy UI dep: import on demand

        return inquirer

    def select(self, message: str, choices: list[str]) -> str:
        return self._inquirer().select(message, choices=choices).execute()

    def fuzzy(self, message: str, choices: list[str]) -> str:
        """Type-to-filter select; collapses to one line after answering."""
        return (
            self._inquirer()
            .fuzzy(message, choices=choices, max_height=15)
            .execute()
        )

    def confirm(self, message: str) -> bool:
        return bool(self._inquirer().confirm(message).execute())

    def text(self, message: str) -> str:
        return str(self._inquirer().text(message).execute() or "")
