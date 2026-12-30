"""Solution providers for scheduled code tests.

The library ships no solutions: callers supply code per ProgramID via a
plain ``{ProgramID: code}`` mapping, a callable, or any object with
``solution_for(program_id)``. Worked examples for one past template live
in ``user_scripts/codetest_solutions_1434.py`` (pass its ``SOLUTIONS``
dict explicitly).
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Protocol


class SolutionProvider(Protocol):
    def solution_for(self, program_id: int | None) -> str | None: ...


class DictSolutionProvider:
    """Provider backed by a ``{ProgramID: source}`` mapping."""

    def __init__(self, mapping: Mapping[int, str]) -> None:
        self._mapping = dict(mapping)

    def solution_for(self, program_id: int | None) -> str | None:
        if program_id is None:
            return None
        return self._mapping.get(program_id)


def as_provider(solutions) -> SolutionProvider | None:
    """Normalise a mapping / callable / provider into a provider (or None)."""
    if solutions is None:
        return None
    if hasattr(solutions, "solution_for"):
        return solutions  # type: ignore[return-value]
    if isinstance(solutions, Mapping):
        return DictSolutionProvider(solutions)
    if callable(solutions):
        fn: Callable[[int | None], str | None] = solutions

        class _CallableProvider:
            def solution_for(self, program_id: int | None) -> str | None:
                return fn(program_id)

        return _CallableProvider()
    raise TypeError(
        "solutions must be a {ProgramID: code} mapping, a callable, "
        "or an object with solution_for(program_id)"
    )
