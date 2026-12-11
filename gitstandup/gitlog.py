"""Read a git history and parse it into commit records.

Standard library only: git is called as a subprocess, the output is parsed here.
"""

from __future__ import annotations

import subprocess
from dataclasses import dataclass, field
from typing import List, Optional, Sequence

# Record separator for our custom pretty format. NUL cannot appear in a commit
# subject, so it is a safe "start of commit" marker.
RECORD_MARKER = "\x00"
FIELD_SEPARATOR = "\x1f"

LOG_FORMAT = "%x00%H%x1f%an%x1f%ae%x1f%aI%x1f%s"


class GitError(Exception):
    """Raised when git is missing or refuses the request."""


@dataclass
class FileChange:
    """One file touched by a commit, as reported by --numstat."""

    path: str
    insertions: int = 0
    deletions: int = 0
    binary: bool = False

    def to_dict(self) -> dict:
        return {
            "path": self.path,
            "insertions": self.insertions,
            "deletions": self.deletions,
            "binary": self.binary,
        }


@dataclass
class Commit:
    """A single commit and the files it changed."""

    sha: str
    author: str
    email: str
    date: str  # ISO 8601, author date
    subject: str
    files: List[FileChange] = field(default_factory=list)

    @property
    def short(self) -> str:
        return self.sha[:7]

    @property
    def insertions(self) -> int:
        return sum(change.insertions for change in self.files)

    @property
    def deletions(self) -> int:
        return sum(change.deletions for change in self.files)

    @property
    def file_count(self) -> int:
        return len(self.files)

    def to_dict(self) -> dict:
        return {
            "sha": self.sha,
            "short": self.short,
            "author": self.author,
            "email": self.email,
            "date": self.date,
            "subject": self.subject,
            "files": [change.to_dict() for change in self.files],
            "insertions": self.insertions,
            "deletions": self.deletions,
        }


def parse_log(text: str) -> List[Commit]:
    """Parse ``git log --numstat`` output produced with :data:`LOG_FORMAT`."""
    commits: List[Commit] = []
    current: Optional[Commit] = None

    for line in text.splitlines():
        if line.startswith(RECORD_MARKER):
            parts = line[1:].split(FIELD_SEPARATOR)
            if len(parts) < 5:
                current = None
                continue
            sha, author, email, date = parts[0], parts[1], parts[2], parts[3]
            subject = FIELD_SEPARATOR.join(parts[4:])
            current = Commit(sha=sha, author=author, email=email, date=date, subject=subject)
            commits.append(current)
            continue

        if current is None or not line.strip():
            continue

        columns = line.split("\t")
        if len(columns) != 3:
            continue
        added, removed, path = columns
        if added == "-" or removed == "-":
            current.files.append(FileChange(path=path, binary=True))
            continue
        try:
            current.files.append(
                FileChange(path=path, insertions=int(added), deletions=int(removed))
            )
        except ValueError:
            continue

    return commits


def _git(args: Sequence[str]) -> str:
    try:
        completed = subprocess.run(
            ["git", *args],
            capture_output=True,
            text=True,
            check=True,
        )
    except FileNotFoundError as error:  # pragma: no cover - depends on the machine
        raise GitError("git is not installed or not on PATH") from error
    except subprocess.CalledProcessError as error:
        message = (error.stderr or error.stdout or "").strip()
        raise GitError(message or f"git {' '.join(args)} failed") from error
    return completed.stdout


def read_log(
    repo: str = ".",
    since: Optional[str] = None,
    until: Optional[str] = None,
    author: Optional[str] = None,
    branch: str = "HEAD",
    include_merges: bool = False,
    max_count: Optional[int] = None,
) -> List[Commit]:
    """Run ``git log`` and return parsed commits, newest first."""
    args = ["-C", repo, "log", "--numstat", "--date=iso-strict", f"--pretty=format:{LOG_FORMAT}"]
    if not include_merges:
        args.append("--no-merges")
    if since:
        args.append(f"--since={since}")
    if until:
        args.append(f"--until={until}")
    if author:
        args.append(f"--author={author}")
    if max_count:
        args.append(f"--max-count={int(max_count)}")
    args.append(branch)
    return parse_log(_git(args))


def repo_root(repo: str = ".") -> str:
    """Absolute path of the repository root, or a GitError if this is not one."""
    return _git(["-C", repo, "rev-parse", "--show-toplevel"]).strip()


def configured_author(repo: str = ".") -> Optional[str]:
    """The email git would use for a commit here, if one is configured."""
    try:
        email = _git(["-C", repo, "config", "user.email"]).strip()
    except GitError:
        return None
    return email or None
