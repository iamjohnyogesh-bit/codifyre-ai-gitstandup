"""Command line entry point for gitstandup."""

from __future__ import annotations

import argparse
import sys
from typing import List, Optional, Sequence

from . import __version__
from .gitlog import GitError, read_log
from .render import RENDERERS, render_json, render_markdown, render_text
from .summarize import summarize

PROG = "gitstandup"

FORMATS = ("md", "text", "json")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog=PROG,
        description="Turn your git history into a standup report you can paste anywhere.",
        epilog='Example: gitstandup --since "3 days ago" --out standup.md',
    )
    parser.add_argument("--version", action="version", version=f"{PROG} {__version__}")
    parser.add_argument("--repo", default=".", help="repository path (default: current directory)")
    parser.add_argument(
        "--since",
        default="1 day ago",
        help='start of the window, any git date (default: "1 day ago")',
    )
    parser.add_argument("--until", default=None, help="end of the window, any git date")
    parser.add_argument("--author", default=None, help="only commits matching this author name or email")
    parser.add_argument("--branch", default="HEAD", help="branch or revision to read (default: HEAD)")
    parser.add_argument(
        "--format",
        default="md",
        choices=FORMATS,
        help="output format (default: md)",
    )
    parser.add_argument("-o", "--out", default=None, help="write the report to this file instead of stdout")
    parser.add_argument("--title", default="Standup", help="report title for the markdown heading")
    parser.add_argument("--hot", type=int, default=5, help="how many hot files to list (default: 5)")
    parser.add_argument("--merges", action="store_true", help="include merge commits")
    parser.add_argument("--no-buckets", action="store_true", help="skip the conventional-commit section")
    parser.add_argument("--max", type=int, default=None, help="read at most this many commits")
    return parser


def run(args: argparse.Namespace) -> int:
    try:
        commits = read_log(
            repo=args.repo,
            since=args.since,
            until=args.until,
            author=args.author,
            branch=args.branch,
            include_merges=args.merges,
            max_count=args.max,
        )
    except GitError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2

    summary = summarize(commits, since_label=args.since)
    if args.hot < len(summary.hot_files):
        summary.hot_files = summary.hot_files[: args.hot]

    if args.format == "json":
        output = render_json(summary)
    elif args.format == "text":
        output = render_text(summary)
    else:
        output = render_markdown(summary, title=args.title, show_buckets=not args.no_buckets)

    if args.out:
        try:
            with open(args.out, "w", encoding="utf-8") as handle:
                handle.write(output if output.endswith("\n") else output + "\n")
        except OSError as error:
            print(f"error: cannot write {args.out}: {error}", file=sys.stderr)
            return 2
        print(f"Wrote {args.out} ({summary.commit_count} commits)")
    else:
        sys.stdout.write(output if output.endswith("\n") else output + "\n")
    return 0


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(list(sys.argv[1:] if argv is None else argv))
    if args.hot < 1:
        print("error: --hot must be at least 1", file=sys.stderr)
        return 2
    if args.max is not None and args.max < 1:
        print("error: --max must be at least 1", file=sys.stderr)
        return 2
    return run(args)


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
