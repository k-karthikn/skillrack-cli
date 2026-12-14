"""stats commands: mcq/code reports, score snapshot, time questions."""

from __future__ import annotations

import argparse

import httpx

from .. import session, stats, stats_score
from .context import fail, require_client


def _client_or_none():
    client = require_client()
    if client is None:
        print(fail("not logged in -- run 'login' first"))
    return client


def cmd_stats_mcq(args: argparse.Namespace) -> int:
    client = _client_or_none()
    if client is None:
        return 1
    try:
        if args.view is not None:
            detail = stats.fetch_mcq_detail(client, args.view)
            session.save_cookies(client)
            print(detail.name)
            for line in detail.summary_lines:
                print(f"  {line}")
            for q in detail.questions:
                print(f"  {q.label} {q.secs} [{q.score}] {q.text[:120]}")
            return 0
        rows = stats.fetch_mcq_list(client)
    except httpx.HTTPError as exc:
        return fail(f"network error: {exc}")
    except (stats.StatsError, session.AuthError) as exc:
        return fail(str(exc))
    session.save_cookies(client)
    for row in rows:
        print(f"{row.index}  {row.name} (REFID {row.refid}) — {row.score} — {row.date}")
    return 0


def cmd_stats_code(args: argparse.Namespace) -> int:
    client = _client_or_none()
    if client is None:
        return 1
    try:
        if args.view is not None:
            summary = stats.fetch_code_summary(client, args.view)
            session.save_cookies(client)
            print(summary)
            return 0
        rows = stats.fetch_code_reports(client)
    except httpx.HTTPError as exc:
        return fail(f"network error: {exc}")
    except (stats.StatsError, session.AuthError) as exc:
        return fail(str(exc))
    session.save_cookies(client)
    for row in rows:
        print(
            f"{row.index}  {row.name} (ScheduleId-{row.schedule_id}, "
            f"Id-{row.test_id}) — {row.window}"
        )
    return 0


def cmd_stats_score(args: argparse.Namespace) -> int:
    client = _client_or_none()
    if client is None:
        return 1
    try:
        result = stats_score.fetch_score_analysis(client)
    except httpx.HTTPError as exc:
        return fail(f"network error: {exc}")
    except (stats.StatsError, session.AuthError) as exc:
        return fail(str(exc))
    session.save_cookies(client)
    if result.previous_at:
        print(f"Previous Analysis at: {result.previous_at}")
    for card in result.topics:
        print(f"  {card.name}: Correct = {card.correct}  Wrong = {card.wrong}")
    for card in result.subtopics:
        verdict = f" [{card.verdict}]" if card.verdict else ""
        print(f"  {card.name}: Correct = {card.correct}  Wrong = {card.wrong}{verdict}")
    return 0


def cmd_stats_time(args: argparse.Namespace) -> int:
    client = _client_or_none()
    if client is None:
        return 1
    try:
        rows = stats_score.fetch_time_questions(
            client, mins=args.mins, secs=args.secs, recent=args.recent
        )
    except httpx.HTTPError as exc:
        return fail(f"network error: {exc}")
    except (stats.StatsError, session.AuthError) as exc:
        return fail(str(exc))
    session.save_cookies(client)
    for row in rows:
        print(f"  {row.time_spent}  [{row.topic} / {row.subtopic}]  {row.question[:140]}")
    return 0
