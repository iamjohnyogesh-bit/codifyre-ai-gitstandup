"""Tests for the Markdown, text and JSON renderers."""

import datetime as dt
import json
import unittest

from gitstandup.gitlog import Commit, FileChange
from gitstandup.render import render_json, render_markdown, render_text
from gitstandup.summarize import summarize


def make(sha, subject, date, files=(), author="Ada"):
    return Commit(
        sha=sha,
        author=author,
        email="ada@example.com",
        date=date,
        subject=subject,
        files=[FileChange(path, added, removed) for path, added, removed in files],
    )


COMMITS = [
    make("a" * 40, "feat: add uploader", "2026-12-10T10:15:00+05:30",
         [("src/uploader.py", 12, 3), ("tests/test_uploader.py", 4, 0)]),
    make("b" * 40, "fix typo", "2026-12-10T09:00:00+05:30", [("README.md", 1, 1)], author="Grace"),
    make("c" * 40, "docs: note usage", "2026-12-09T18:40:00+05:30", [("docs/usage.md", 8, 2)]),
]

TODAY = dt.date(2026, 12, 10)


class MarkdownTests(unittest.TestCase):
    def setUp(self):
        self.summary = summarize(COMMITS, since_label="3 days ago")
        self.md = render_markdown(self.summary, today=TODAY)

    def test_title_and_window(self):
        self.assertTrue(self.md.startswith("# Standup - 3 days ago"))

    def test_summary_line(self):
        self.assertIn("**Ada, Grace** - 3 commits across 4 files, +25/-6 lines", self.md)

    def test_day_headings(self):
        self.assertIn("## Today, 10 December 2026 (2 commits, +17/-4)", self.md)
        self.assertIn("## Yesterday, 9 December 2026 (1 commit, +8/-2)", self.md)

    def test_commit_bullets(self):
        self.assertIn("- feat: add uploader (`aaaaaaa`, 2 files, +16/-3)", self.md)

    def test_hot_files_table(self):
        self.assertIn("| `src/uploader.py` | 1 |", self.md)

    def test_bucket_section(self):
        self.assertIn("### Features (1)", self.md)
        self.assertIn("- Add uploader (`aaaaaaa`)", self.md)

    def test_custom_title_and_no_buckets(self):
        md = render_markdown(self.summary, title="Weekly notes", today=TODAY, show_buckets=False)
        self.assertTrue(md.startswith("# Weekly notes"))
        self.assertNotIn("## By type", md)

    def test_empty_window(self):
        self.assertEqual(
            render_markdown(summarize([])),
            "# Standup\n\nNo commits in this window.\n",
        )


class TextTests(unittest.TestCase):
    def setUp(self):
        self.summary = summarize(COMMITS, since_label="1 day ago")
        self.text = render_text(self.summary, today=TODAY)

    def test_header(self):
        self.assertTrue(self.text.startswith("Standup (1 day ago)"))

    def test_totals_line(self):
        self.assertIn("2 author(s), 3 commits, 4 files, +25/-6", self.text)

    def test_day_and_bullets(self):
        self.assertIn("Today, 10 December 2026  (2 commits, +17/-4)", self.text)
        self.assertIn("  - feat: add uploader (`aaaaaaa`, 2 files, +16/-3)", self.text)

    def test_hot_files(self):
        self.assertIn("Most touched files", self.text)

    def test_empty(self):
        self.assertEqual(render_text(summarize([])), "Standup\nNo commits in this window.")


class JsonTests(unittest.TestCase):
    def setUp(self):
        self.payload = json.loads(render_json(summarize(COMMITS, since_label="3 days ago")))

    def test_top_level_keys(self):
        for key in ("since", "commit_count", "insertions", "deletions", "files_touched", "days", "hot_files", "buckets"):
            self.assertIn(key, self.payload)

    def test_values(self):
        self.assertEqual(self.payload["commit_count"], 3)
        self.assertEqual(self.payload["insertions"], 25)
        self.assertEqual(self.payload["days"][0]["date"], "2026-12-10")

    def test_commit_shape(self):
        commit = self.payload["days"][0]["commits"][0]
        self.assertEqual(commit["short"], "aaaaaaa")
        self.assertEqual(commit["files"][0]["path"], "src/uploader.py")

    def test_is_valid_json_for_empty_summary(self):
        payload = json.loads(render_json(summarize([])))
        self.assertEqual(payload["commit_count"], 0)


if __name__ == "__main__":
    unittest.main()
