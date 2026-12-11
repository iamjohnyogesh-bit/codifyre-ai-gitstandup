"""Tests for git log parsing."""

import os
import shutil
import tempfile
import unittest

from gitstandup.gitlog import (
    Commit,
    FileChange,
    GitError,
    configured_author,
    parse_log,
    read_log,
    repo_root,
)

HEADER = "\x00"
FIELD = "\x1f"


def header(sha, author, email, date, subject):
    return HEADER + FIELD.join([sha, author, email, date, subject])


SAMPLE = "\n".join(
    [
        header("a" * 40, "Ada Lovelace", "ada@example.com", "2026-12-10T10:15:00+05:30", "feat: add uploader"),
        "12\t3\tsrc/uploader.py",
        "4\t0\ttests/test_uploader.py",
        "",
        header("b" * 40, "Grace Hopper", "grace@example.com", "2026-12-10T09:00:00+05:30", "fix typo"),
        "1\t1\tREADME.md",
        "",
        header("c" * 40, "Ada Lovelace", "ada@example.com", "2026-12-09T18:40:00+05:30", "docs: note usage"),
        "-\t-\tassets/logo.png",
        "8\t2\tdocs/usage.md",
    ]
)


class ParseLogTests(unittest.TestCase):
    def setUp(self):
        self.commits = parse_log(SAMPLE)

    def test_commit_count(self):
        self.assertEqual(len(self.commits), 3)

    def test_fields(self):
        first = self.commits[0]
        self.assertEqual(first.sha, "a" * 40)
        self.assertEqual(first.short, "aaaaaaa")
        self.assertEqual(first.author, "Ada Lovelace")
        self.assertEqual(first.email, "ada@example.com")
        self.assertEqual(first.date, "2026-12-10T10:15:00+05:30")
        self.assertEqual(first.subject, "feat: add uploader")

    def test_numstat_files(self):
        first = self.commits[0]
        self.assertEqual(first.file_count, 2)
        self.assertEqual(first.insertions, 16)
        self.assertEqual(first.deletions, 3)
        self.assertEqual(first.files[0].path, "src/uploader.py")

    def test_binary_files(self):
        binary = self.commits[2].files[0]
        self.assertTrue(binary.binary)
        self.assertEqual(binary.insertions, 0)
        self.assertEqual(binary.path, "assets/logo.png")

    def test_empty_input(self):
        self.assertEqual(parse_log(""), [])

    def test_malformed_header_is_skipped(self):
        text = "\x00bad\x1fx\n1\t1\tfile.txt"  # only two header fields
        self.assertEqual(parse_log(text), [])

    def test_malformed_numstat_is_skipped(self):
        text = header("d" * 40, "A", "a@b.c", "2026-12-10T10:00:00Z", "subject") + "\nnot-a-numstat-line"
        commits = parse_log(text)
        self.assertEqual(len(commits), 1)
        self.assertEqual(commits[0].files, [])

    def test_subject_with_separator_character(self):
        text = header("e" * 40, "A", "a@b.c", "2026-12-10T10:00:00Z", f"odd{FIELD}subject")
        commits = parse_log(text)
        self.assertEqual(commits[0].subject, f"odd{FIELD}subject")


@unittest.skipUnless(shutil.which("git"), "git is not installed")
class GitCommandTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def test_repo_root_rejects_plain_directory(self):
        with self.assertRaises(GitError):
            repo_root(self.tmp.name)

    def test_read_log_rejects_plain_directory(self):
        with self.assertRaises(GitError):
            read_log(self.tmp.name)

    def test_configured_author_never_raises(self):
        # Outside a repo git still answers from the global config, so either a
        # string or None is correct here; the point is that it does not blow up.
        self.assertIn(type(configured_author(self.tmp.name)), (str, type(None)))


class ModelTests(unittest.TestCase):
    def test_commit_totals(self):
        commit = Commit(
            sha="f" * 40,
            author="A",
            email="a@b.c",
            date="2026-12-10T10:00:00Z",
            subject="s",
            files=[FileChange("a.py", 2, 1), FileChange("b.py", 3, 4)],
        )
        self.assertEqual(commit.insertions, 5)
        self.assertEqual(commit.deletions, 5)
        self.assertEqual(commit.file_count, 2)
        self.assertEqual(commit.to_dict()["short"], "fffffff")


if __name__ == "__main__":
    unittest.main()
