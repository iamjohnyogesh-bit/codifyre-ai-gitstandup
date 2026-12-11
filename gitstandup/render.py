"""Render a Summary as Markdown, plain text or JSON."""

from __future__ import annotations

import datetime as dt
import json
from typing import Optional, Sequence

from .gitlog import Commit
from .summarize import DayGroup, Summary, bucket_subject, bucket_title


def _plural(count: int, word: str) -> str:
    return f"{count} {word}" if count == 1 else f"{count} {word}s"


def _files_label(commit: Commit) -> str:
    return _plural(commit.file_count, "file")


def _day_label(day: dt.date, today: Optional[dt.date] = None) -> str:
    reference = today or dt.date.today()
    if day == reference:
        return f"Today, {day.day} {day:%B %Y}"
    if day == reference - dt.timedelta(days=1):
        return f"Yesterday, {day.day} {day:%B %Y}"
    return f"{day:%A}, {day.day} {day:%B %Y}"


def _commit_bullet(commit: Commit, with_sha: bool = True) -> str:
    parts = []
    if with_sha:
        parts.append(f"`{commit.short}`")
    parts.append(_files_label(commit))
    parts.append(f"+{commit.insertions}/-{commit.deletions}")
    return f"{commit.subject} ({', '.join(parts)})"


def _headline(summary: Summary) -> str:
    authors = _plural(len(summary.authors), "author")
    return (
        f"{authors} &middot; {_plural(summary.commit_count, 'commit')} &middot; "
        f"{_plural(summary.files_touched, 'file')} &middot; "
        f"+{summary.insertions}/-{summary.deletions}"
    )


def render_markdown(
    summary: Summary,
    title: str = "Standup",
    today: Optional[dt.date] = None,
    show_buckets: bool = True,
) -> str:
    """Markdown report, ready to paste into Slack, Notion or a PR description."""
    window = f" - {summary.since_label}" if summary.since_label else ""
    lines = [f"# {title}{window}", ""]

    if not summary.commits:
        lines.append("No commits in this window.")
        return "\n".join(lines) + "\n"

    authors = ", ".join(summary.authors)
    lines.append(
        f"**{authors}** - {_plural(summary.commit_count, 'commit')} across "
        f"{_plural(summary.files_touched, 'file')}, +{summary.insertions}/-{summary.deletions} lines"
    )
    lines.append("")

    for day in summary.days:
        lines.append(
            f"## {_day_label(day.date, today)} "
            f"({_plural(len(day.commits), 'commit')}, +{day.insertions}/-{day.deletions})"
        )
        lines.append("")
        for commit in day.commits:
            lines.append(f"- {_commit_bullet(commit)}")
        lines.append("")

    if summary.hot_files:
        lines.append("## Most touched files")
        lines.append("")
        lines.append("| File | Commits |")
        lines.append("| --- | --- |")
        for path, count in summary.hot_files:
            lines.append(f"| `{path}` | {count} |")
        lines.append("")

    if show_buckets and any(name != "other" for name in summary.buckets):
        lines.append("## By type")
        lines.append("")
        for name, commits in summary.buckets.items():
            lines.append(f"### {bucket_title(name)} ({len(commits)})")
            lines.append("")
            for commit in commits:
                lines.append(f"- {bucket_subject(commit.subject)} (`{commit.short}`)")
            lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def render_text(summary: Summary, today: Optional[dt.date] = None) -> str:
    """Plain-text report for a terminal or a chat message."""
    window = f" ({summary.since_label})" if summary.since_label else ""
    lines = [f"Standup{window}"]
    if not summary.commits:
        lines.append("No commits in this window.")
        return "\n".join(lines)

    lines.append(
        f"{len(summary.authors)} author(s), {summary.commit_count} commits, "
        f"{summary.files_touched} files, +{summary.insertions}/-{summary.deletions}"
    )
    for day in summary.days:
        lines.append("")
        lines.append(
            f"{_day_label(day.date, today)}  ({len(day.commits)} commits, +{day.insertions}/-{day.deletions})"
        )
        for commit in day.commits:
            lines.append(f"  - {_commit_bullet(commit)}")
    if summary.hot_files:
        lines.append("")
        lines.append("Most touched files")
        for path, count in summary.hot_files:
            lines.append(f"  {path}  ({count})")
    return "\n".join(lines)


def render_json(summary: Summary) -> str:
    """Machine-readable report."""
    return json.dumps(summary.to_dict(), indent=2, ensure_ascii=False)


RENDERERS = {
    "md": render_markdown,
    "markdown": render_markdown,
    "text": render_text,
    "txt": render_text,
    "json": render_json,
}
