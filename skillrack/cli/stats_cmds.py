"""stats commands: mcq/code reports, score snapshot, time questions."""

from __future__ import annotations

import argparse

from .. import stats
from .context import guarded


def print_mcq_detail(detail) -> None:
    print(detail.name)
    for line in detail.summary_lines:
        print(f"  {line}")
    for question in detail.questions:
        print(f"  {question.label} {question.secs} [{question.score}] "
              f"{question.text[:120]}")


def print_score(result) -> None:
    if result.previous_at:
        print(f"Previous Analysis at: {result.previous_at}")
    for card in result.topics + result.subtopics:
        verdict = f" [{card.verdict}]" if card.verdict else ""
        print(f"  {card.name}: Correct = {card.correct}  Wrong = {card.wrong}{verdict}")


def print_time(rows) -> None:
    for row in rows:
        print(f"  {row.time_spent}  [{row.topic} / {row.subtopic}]  "
              f"{row.question[:140]}")


def format_code_summary(summary: stats.CodeSummary) -> str:
    # The site joins per-set counts with commas ("2,4"); show their sum.
    return (
        f"Total Challenges: {summary.total}  Solved: {summary.solved}  "
        f"Points: {summary.points}  Resume Count: {summary.resume_count}"
    )


def cmd_stats_mcq(args: argparse.Namespace) -> int:
    if args.view is not None:
        detail, code = guarded(
            lambda c: stats.fetch_mcq_detail(c, args.view), (stats.StatsError,)
        )
        if code:
            return code
        print_mcq_detail(detail)
        return 0
    rows, code = guarded(stats.fetch_mcq_list, (stats.StatsError,))
    if code:
        return code
    for row in rows:
        print(f"{row.index}  {row.name} (REFID {row.refid}) — {row.score} — {row.date}")
    return 0


def cmd_stats_code(args: argparse.Namespace) -> int:
    if args.view is not None:
        summary, code = guarded(
            lambda c: stats.fetch_code_summary(c, args.view), (stats.StatsError,)
        )
        if code:
            return code
        print(format_code_summary(summary))
        return 0
    rows, code = guarded(
        lambda c: stats.fetch_code_reports(c, with_summaries=True),
        (stats.StatsError,),
    )
    if code:
        return code
    for row in rows:
        print(
            f"{row.index}  {row.name} (ScheduleId-{row.schedule_id}, "
            f"Id-{row.test_id}) — {row.window}"
        )
        if row.summary is not None:
            print(f"   {format_code_summary(row.summary)}")
    return 0


def cmd_stats_score(_: argparse.Namespace) -> int:
    result, code = guarded(stats.score.fetch_score_analysis, (stats.StatsError,))
    if code:
        return code
    print_score(result)
    return 0


def cmd_stats_time(args: argparse.Namespace) -> int:
    rows, code = guarded(
        lambda c: stats.score.fetch_time_questions(
            c, mins=args.mins, secs=args.secs, recent=args.recent
        ),
        (stats.StatsError,),
    )
    if code:
        return code
    print_time(rows)
    return 0
