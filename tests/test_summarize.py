"""Tests for grouping, bucketing and totals."""

import datetime as dt
import unittest

from gitstandup.gitlog import Commit, FileChange
from gitstandup.summarize import (
    bucket_name,
    bucket_subject,
    bucket_title,
    collect_buckets,
    commit_date,
    group_by_day,
    hot_files,
    summarize,
)


def make(sha, subject, date, files=(), author="Ada", email="ada@example.com"):
    return Commit(
        sha=sha,
        author=author,
        email=email,
        date=date,
        subject=subject,
        files=[FileChange(path, added, removed) for path, added, removed in files],
    )


COMMITS = [
    make("a" * 40, "feat: add uploader", "2026-12-10T10:15:00+05:30",
         [("src/uploader.py", 12, 3), ("tests/test_uploader.py", 4, 0)]),
    make("b" * 40, "fix typo", "2026-12-10T09:00:00+05:30", [("README.md", 1, 1)], author="Grace"),
    make("c" * 40, "docs: note usage", "2026-12-09T18:40:00+05:30", [("docs/usage.md", 8, 2)]),
    make("d" * 40, "fix(api): handle empty body", "2026-12-08T11:00:00+05:30", [("src/uploader.py", 5, 1)]),
]


class DateTests(unittest.TestCase):
    def test_iso_with_offset(self):
        self.assertEqual(commit_date(COMMITS[0]), dt.date(2026, 12, 10))

    def test_fallback_format(self):
        commit = make("e" * 40, "s", "2026-12-07 08:30:00 +0530")
        self.assertEqual(commit_date(commit), dt.date(2026, 12, 7))

    def test_plain_date(self):
        commit = make("f" * 40, "s", "2026-12-06")
        self.assertEqual(commit_date(commit), dt.date(2026, 12, 6))


class GroupingTests(unittest.TestCase):
    def setUp(self):
        self.days = group_by_day(COMMITS)

    def test_newest_day_first(self):
        self.assertEqual([day.date for day in self.days],
                         [dt.date(2026, 12, 10), dt.date(2026, 12, 9), dt.date(2026, 12, 8)])

    def test_commits_grouped(self):
        self.assertEqual(len(self.days[0].commits), 2)
        self.assertEqual(len(self.days[1].commits), 1)

    def test_day_totals(self):
        self.assertEqual(self.days[0].insertions, 17)
        self.assertEqual(self.days[0].deletions, 4)


class BucketTests(unittest.TestCase):
    def test_bucket_names(self):
        self.assertEqual(bucket_name("feat: add uploader"), "feat")
        self.assertEqual(bucket_name("fix(api): handle empty body"), "fix")
        self.assertEqual(bucket_name("fix typo"), "other")
        self.assertEqual(bucket_name("chore!: drop python 3.8"), "chore")

    def test_bucket_subject_strips_prefix(self):
        self.assertEqual(bucket_subject("feat: add uploader"), "Add uploader")
        self.assertEqual(bucket_subject("fix(api): handle empty body"), "Handle empty body")
        self.assertEqual(bucket_subject("plain subject"), "Plain subject")

    def test_bucket_title(self):
        self.assertEqual(bucket_title("feat"), "Features")
        self.assertEqual(bucket_title("other"), "Other")

    def test_collect_buckets_order(self):
        buckets = collect_buckets(COMMITS)
        self.assertEqual(list(buckets.keys()), ["feat", "fix", "docs", "other"])
        self.assertEqual(len(buckets["other"]), 1)


class HotFileTests(unittest.TestCase):
    def test_most_touched_first(self):
        ranked = hot_files(COMMITS)
        self.assertEqual(ranked[0], ("src/uploader.py", 2))

    def test_limit(self):
        self.assertEqual(len(hot_files(COMMITS, limit=1)), 1)

    def test_one_commit_counts_a_file_once(self):
        commit = make("a" * 40, "s", "2026-12-10T10:00:00Z",
                      [("same.py", 1, 0), ("same.py", 2, 0)])
        self.assertEqual(hot_files([commit]), [("same.py", 1)])


class SummaryTests(unittest.TestCase):
    def setUp(self):
        self.summary = summarize(COMMITS, since_label="3 days ago")

    def test_totals(self):
        self.assertEqual(self.summary.commit_count, 4)
        self.assertEqual(self.summary.insertions, 30)
        self.assertEqual(self.summary.deletions, 7)
        self.assertEqual(self.summary.files_touched, 4)

    def test_authors_by_commit_count(self):
        self.assertEqual(self.summary.authors, ["Ada", "Grace"])

    def test_since_label_kept(self):
        self.assertEqual(self.summary.since_label, "3 days ago")

    def test_to_dict_shape(self):
        payload = self.summary.to_dict()
        self.assertEqual(payload["commit_count"], 4)
        self.assertEqual(len(payload["days"]), 3)
        self.assertIn("hot_files", payload)
        self.assertEqual(payload["days"][0]["date"], "2026-12-10")

    def test_empty_summary(self):
        empty = summarize([])
        self.assertEqual(empty.commit_count, 0)
        self.assertEqual(empty.days, [])
        self.assertEqual(empty.hot_files, [])


if __name__ == "__main__":
    unittest.main()
