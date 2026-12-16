"""Public resume page (faces/resume.xhtml) parsing."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from ..htmltext import html_to_text, text_of
from ..htmlutil import first, iter_nodes, parse_html


@dataclass
class Certificate:
    title: str
    date: str | None = None
    url: str | None = None


@dataclass
class ResumeInfo:
    gender: str | None = None
    stats: dict[str, str] = field(default_factory=dict)
    certificates: list[Certificate] = field(default_factory=list)


def _classes(node) -> set[str]:
    return set(node.attrs.get("class", "").split())


def parse_resume(html: str) -> ResumeInfo:
    """Stats + certificates from the public resume page DOM."""
    root = parse_html(html)
    info = ResumeInfo()
    for node in iter_nodes(root):
        classes = _classes(node)
        if "statistic" in classes:
            value_node = first(node, lambda n: "value" in _classes(n))
            label_node = first(node, lambda n: "label" in _classes(n))
            if value_node is not None and label_node is not None:
                info.stats[text_of(label_node)] = text_of(value_node)
        if "card" in classes:
            bold = first(node, lambda n: n.tag == "b")
            if bold is None:
                continue
            text = text_of(node)
            date_match = re.search(r"\d{2}-\d{2}-\d{4} \d{2}:\d{2}", text)
            link = first(
                node, lambda n: n.tag == "a" and "/cert/" in n.attrs.get("href", "")
            )
            info.certificates.append(
                Certificate(
                    title=text_of(bold),
                    date=date_match.group(0) if date_match else None,
                    url=link.attrs.get("href") if link is not None else None,
                )
            )
    text = html_to_text(html)
    if "\nMale\n" in text or text.strip().endswith("Male"):
        info.gender = "Male"
    elif "\nFemale\n" in text:
        info.gender = "Female"
    return info


_KNOWN_STATS = (
    "RANK", "LEVEL", "GOLD", "SILVER", "BRONZE", "PROGRAMS SOLVED",
    "CODE TEST", "CODE TRACK", "DC", "DT", "CODE TUTOR",
)


def resume_lines(resume: ResumeInfo) -> list[str]:
    lines: list[str] = []
    if resume.gender:
        lines.append(f"Gender: {resume.gender}")
    known = {k: resume.stats[k] for k in _KNOWN_STATS if k in resume.stats}
    if known:
        order = ["RANK", "LEVEL", "GOLD", "SILVER", "BRONZE"]
        medals = ", ".join(f"{k.title()} {known[k]}" for k in order if k in known)
        solved_keys = ["PROGRAMS SOLVED", "CODE TEST", "CODE TRACK", "DC", "DT", "CODE TUTOR"]
        solved = ", ".join(f"{k.title()} {known[k]}" for k in solved_keys if k in known)
        if medals:
            lines.append(f"Rank/Level/Medals: {medals}")
        if solved:
            lines.append(f"Solved: {solved}")
    languages = {
        label: value for label, value in resume.stats.items()
        if label not in _KNOWN_STATS
    }
    if languages:
        lines.append("Languages: " + ", ".join(f"{k} {v}" for k, v in languages.items()))
    if resume.certificates:
        lines.append(f"Certificates ({len(resume.certificates)}):")
        for cert in resume.certificates:
            suffix = f" — {cert.date}" if cert.date else ""
            url_suffix = f" — {cert.url}" if cert.url else ""
            lines.append(f"  - {cert.title}{suffix}{url_suffix}")
    return lines
