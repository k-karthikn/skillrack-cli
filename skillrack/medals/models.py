"""Team Medals models + terminal formatting (docs/05)."""

from __future__ import annotations

from dataclasses import dataclass, field


class MedalsError(RuntimeError):
    """Reputation page fetch or parse failed."""


@dataclass
class MedalCounts:
    gold: int = 0
    silver: int = 0
    bronze: int = 0


@dataclass
class BranchMedal:
    branch: str
    counts: MedalCounts


@dataclass
class TeamMedal:
    team: str
    staff: list[str]
    counts: MedalCounts


@dataclass
class StudentMedal:
    rank: int
    name: str
    branch: str
    registration: str
    level: str
    school: int
    counts: MedalCounts


@dataclass
class MedalsResult:
    own: MedalCounts
    branches: list[BranchMedal] = field(default_factory=list)
    teams: list[TeamMedal] = field(default_factory=list)
    students: list[StudentMedal] = field(default_factory=list)
    filter_text: str | None = None


def _counts_text(counts: MedalCounts) -> str:
    return f"GOLD {counts.gold} | SILVER {counts.silver} | BRONZE {counts.bronze}"


def format_student(entry: StudentMedal, own_roll: str | None = None) -> str:
    """One student medal row (``<- you`` marks the caller's own entry)."""
    mine = "  <- you" if own_roll and entry.registration == own_roll else ""
    return (
        f"{entry.rank:>4}. {entry.name} ({entry.branch}, "
        f"{entry.registration}) — {_counts_text(entry.counts)}"
        f" · lvl {entry.level} · school {entry.school}{mine}"
    )


def format_medals(
    result: MedalsResult, own_roll: str | None = None, *, include_students: bool = False
) -> str:
    """Text rendering: own medals, branch/team rankings, optionally students."""
    lines = [f"Your Medals: {_counts_text(result.own)}"]
    if result.branches:
        lines.append("Branch Medal Ranking:")
        lines.extend(
            f"  {entry.branch} — {_counts_text(entry.counts)}"
            for entry in result.branches
        )
    if result.teams:
        lines.append("Teams Medal Ranking:")
        for entry in result.teams:
            staff = f" — {'/'.join(entry.staff)}" if entry.staff else ""
            lines.append(f"  {entry.team} — {_counts_text(entry.counts)}{staff}")
    if include_students:
        title = "Student Medals"
        if result.filter_text:
            title += f" (filter: {result.filter_text})"
        lines.append(f"{title}:")
        lines.extend(format_student(entry, own_roll) for entry in result.students)
    return "\n".join(lines)
