"""Pure parser for the score-analysis page (topics/subtopics breakdown)."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from ..htmltext import html_to_text

CORRECT_RE = re.compile(r"Correct = (\d+)")
WRONG_RE = re.compile(r"Wrong = (\d+)")


@dataclass
class TopicCard:
    name: str
    correct: int
    wrong: int
    verdict: str | None = None  # STRONG/WEAK (sub-topic cards only)


@dataclass
class ScoreAnalysis:
    previous_at: str | None
    topics: list[TopicCard] = field(default_factory=list)
    subtopics: list[TopicCard] = field(default_factory=list)


class _ScoreBuilder:
    def __init__(self) -> None:
        self.previous_at: str | None = None
        self.topics: list[TopicCard] = []
        self.subtopics: list[TopicCard] = []
        self.section: str | None = None  # None | "topics" | "subtopics"
        self.current_name: str | None = None
        self.pending: dict[str, int] = {}

    def flush(self, verdict: str | None = None) -> None:
        if self.current_name and "correct" in self.pending and "wrong" in self.pending:
            card = TopicCard(
                name=self.current_name,
                correct=self.pending["correct"],
                wrong=self.pending["wrong"],
                verdict=verdict,
            )
            target = self.subtopics if self.section == "subtopics" else self.topics
            target.append(card)
        self.current_name, self.pending = None, {}

    def feed(self, line: str) -> None:
        if line.startswith("Previous Analysis at:"):
            self.previous_at = line.split(":", 1)[1].strip()
        elif line == "Topic Analysis":
            self.flush()
            self.section = "topics"
        elif line.startswith("Sub-Topic Analysis"):
            self.flush()
            self.section = "subtopics"
        else:
            correct = CORRECT_RE.fullmatch(line)
            wrong = WRONG_RE.fullmatch(line)
            if correct and self.current_name:
                self.pending["correct"] = int(correct.group(1))
            elif wrong and self.current_name:
                self.pending["wrong"] = int(wrong.group(1))
                # verdict line (if any) arrives next for subtopics
                if self.section != "subtopics":
                    self.flush()
            elif line in ("STRONG", "WEAK") and self.current_name:
                self.flush(verdict=line)
            elif self.section in ("topics", "subtopics") and not line.startswith(
                ("Correct", "Wrong")
            ):
                self.flush()
                self.current_name = line


def parse_score_analysis(html: str) -> ScoreAnalysis:
    lines = [
        line.strip() for line in html_to_text(html).splitlines() if line.strip()
    ]
    builder = _ScoreBuilder()
    for line in lines:
        builder.feed(line)
    builder.flush()
    return ScoreAnalysis(
        previous_at=builder.previous_at,
        topics=builder.topics,
        subtopics=builder.subtopics,
    )
