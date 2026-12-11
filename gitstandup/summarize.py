"""Turn a list of commits into the shape a standup report needs."""

from __future__ import annotations

import datetime as dt
import re
from collections import Counter
from dataclasses import dataclass
from typing import Dict, List, Optional, Sequence, Tuple

from .gitlog import Commit

# Conventional-commit prefixes, in the order they are worth reporting.
BUCKETS: Tuple[Tuple[str, str], ...] = (
    ("feat", "Features"),
    ("fix", "Fixes"),
    ("perf", "Performance"),
    ("refactor", "Refactors"),
    ("docs", "Docs"),
    ("test", "Tests"),
    ("build", "Build"),
    ("ci", "CI"),
    ("style", "Style"),
    ("chore", "Chores"),
)

_BUCKET_RE = re.compile(r"^(?P<kind>[a-zA-Z]+)(?:\([^)]*\))?!?:\s*(?P<rest>.+)$")


@dataclass
class DayGroup:
    """All commits made on one calendar day."""

    date: dt.date
    commits: List[Commit]

    @property
    def insertions(self) -> int:
        return sum(commit.insertions for commit in self.commits)

    @property
    def deletions(self) -> int:
        return sum(commit.deletions for commit in self.commits)


@dataclass
class Summary:
    """Everything a renderer needs about one span of history."""

    commits: List[Commit]
    days: List[DayGroup]
    authors: List[str]
    hot_files: List[Tuple[str, int]]
    buckets: Dict[str, List[Commit]]
    since_label: Optional[str] = None

    @property
    def commit_count(self) -> int:
        return len(self.commits)

    @property
    def insertions(self) -> int:
        return sum(commit.insertions for commit in self.commits)

    @property
    def deletions(self) -> int:
        return sum(commit.deletions for commit in self.commits)

    @property
    def files_touched(self) -> int:
        return len({change.path for commit in self.commits for change in commit.files})

    def to_dict(self) -> dict:
        return {
            "since": self.since_label,
            "commit_count": self.commit_count,
            "insertions": self.insertions,
            "deletions": self.deletions,
            "files_touched": self.files_touched,
            "authors": list(self.authors),
            "days": [
                {
                    "date": day.date.isoformat(),
                    "commits": [commit.to_dict() for commit in day.commits],
                    "insertions": day.insertions,
                    "deletions": day.deletions,
                }
                for day in self.days
            ],
            "hot_files": [{"path": path, "commits": count} for path, count in self.hot_files],
            "buckets": {
                name: [commit.to_dict() for commit in commits]
                for name, commits in self.buckets.items()
            },
        }


def commit_date(commit: Commit) -> dt.date:
    """Calendar date of a commit in its own recorded timezone."""
    text = commit.date.strip()
    try:
        return dt.datetime.fromisoformat(text).date()
    except ValueError:
        pass
    for fmt in ("%Y-%m-%dT%H:%M:%S%z", "%Y-%m-%d %H:%M:%S %z", "%Y-%m-%d"):
        try:
            return dt.datetime.strptime(text, fmt).date()
        except ValueError:
            continue
    return dt.date.today()


def group_by_day(commits: Sequence[Commit]) -> List[DayGroup]:
    """Group commits by day, newest day first."""
    grouped: Dict[dt.date, List[Commit]] = {}
    for commit in commits:
        grouped.setdefault(commit_date(commit), []).append(commit)
    return [
        DayGroup(date=day, commits=sorted(grouped[day], key=lambda item: item.date, reverse=True))
        for day in sorted(grouped, reverse=True)
    ]


def bucket_name(subject: str) -> str:
    """Conventional-commit type for a subject, or 'other'."""
    match = _BUCKET_RE.match(subject.strip())
    if not match:
        return "other"
    kind = match.group("kind").lower()
    known = {name for name, _ in BUCKETS}
    return kind if kind in known else "other"


def bucket_title(name: str) -> str:
    for key, title in BUCKETS:
        if key == name:
            return title
    return "Other"


def bucket_subject(subject: str) -> str:
    """Subject with a conventional prefix removed, first letter capitalised."""
    match = _BUCKET_RE.match(subject.strip())
    text = match.group("rest") if match else subject.strip()
    text = text.strip()
    if not text:
        return subject.strip()
    return text[0].upper() + text[1:]


def hot_files(commits: Sequence[Commit], limit: int = 5) -> List[Tuple[str, int]]:
    """Files touched by the most commits, most first."""
    counter: Counter = Counter()
    for commit in commits:
        for path in {change.path for change in commit.files}:
            counter[path] += 1
    ranked = sorted(counter.items(), key=lambda item: (-item[1], item[0]))
    return ranked[:limit]


def collect_buckets(commits: Sequence[Commit]) -> Dict[str, List[Commit]]:
    """Group commits into conventional-commit buckets, dropping empty ones."""
    buckets: Dict[str, List[Commit]] = {}
    for commit in commits:
        buckets.setdefault(bucket_name(commit.subject), []).append(commit)
    ordered: Dict[str, List[Commit]] = {}
    for name, _ in BUCKETS:
        if name in buckets:
            ordered[name] = buckets[name]
    if "other" in buckets:
        ordered["other"] = buckets["other"]
    return ordered


def summarize(commits: Sequence[Commit], since_label: Optional[str] = None) -> Summary:
    """Build the report model for a set of commits."""
    ordered = sorted(commits, key=lambda item: item.date, reverse=True)
    counts = Counter(commit.author for commit in ordered)
    authors = [name for name, _ in sorted(counts.items(), key=lambda item: (-item[1], item[0]))]
    return Summary(
        commits=ordered,
        days=group_by_day(ordered),
        authors=authors,
        hot_files=hot_files(ordered),
        buckets=collect_buckets(ordered),
        since_label=since_label,
                                )
