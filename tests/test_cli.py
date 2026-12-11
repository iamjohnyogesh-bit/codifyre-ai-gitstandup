"""End-to-end tests for the command line interface against a real git repo."""

import contextlib
import io
import json
import os
import shutil
import subprocess
import tempfile
import unittest

from gitstandup.cli import main

GIT = shutil.which("git")


@unittest.skipUnless(GIT, "git is not installed")
class CliTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.repo = os.path.join(self.tmp.name, "demo")
        os.makedirs(self.repo)
        self.git("init", "-q")
        self.commit(
            "feat: add uploader",
            {"src/uploader.py": "print('hi')\n", "tests/test_uploader.py": "def test(): pass\n"},
            "2026-12-10T10:15:00+05:30",
        )
        self.commit(
            "fix typo",
            {"README.md": "# demo\n"},
            "2026-12-09T09:00:00+05:30",
        )

    def git(self, *args, env=None):
        completed = subprocess.run(
            ["git", "-C", self.repo, *args],
            capture_output=True,
            text=True,
            env=env,
        )
        if completed.returncode != 0:
            raise AssertionError(completed.stderr)
        return completed.stdout

    def commit(self, message, files, when):
        for name, content in files.items():
            path = os.path.join(self.repo, name)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w", encoding="utf-8") as handle:
                handle.write(content)
        self.git("add", "-A")
        env = {
            **os.environ,
            "GIT_AUTHOR_NAME": "Ada Lovelace",
            "GIT_AUTHOR_EMAIL": "ada@example.com",
            "GIT_COMMITTER_NAME": "Ada Lovelace",
            "GIT_COMMITTER_EMAIL": "ada@example.com",
            "GIT_AUTHOR_DATE": when,
            "GIT_COMMITTER_DATE": when,
        }
        self.git("commit", "-q", "-m", message, env=env)

    def run_cli(self, argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = main(argv)
        return code, out.getvalue(), err.getvalue()

    def test_markdown_report(self):
        code, out, err = self.run_cli(["--repo", self.repo, "--since", "2026-12-01"])
        self.assertEqual(code, 0, err)
        self.assertIn("# Standup", out)
        self.assertIn("feat: add uploader", out)
        self.assertIn("fix typo", out)
        self.assertIn("## Most touched files", out)

    def test_json_report(self):
        code, out, err = self.run_cli(["--repo", self.repo, "--since", "2026-12-01", "--format", "json"])
        self.assertEqual(code, 0, err)
        payload = json.loads(out)
        self.assertEqual(payload["commit_count"], 2)
        self.assertEqual(payload["insertions"], 3)

    def test_text_report(self):
        code, out, err = self.run_cli(["--repo", self.repo, "--since", "2026-12-01", "--format", "text"])
        self.assertEqual(code, 0, err)
        self.assertTrue(out.startswith("Standup"))
        self.assertIn("2 commits", out)

    def test_out_file(self):
        target = os.path.join(self.tmp.name, "standup.md")
        code, out, err = self.run_cli(
            ["--repo", self.repo, "--since", "2026-12-01", "--out", target]
        )
        self.assertEqual(code, 0, err)
        self.assertIn("Wrote", out)
        with open(target, encoding="utf-8") as handle:
            self.assertIn("# Standup", handle.read())

    def test_author_filter_matches_nothing(self):
        code, out, err = self.run_cli(
            ["--repo", self.repo, "--since", "2026-12-01", "--author", "nobody@example.com"]
        )
        self.assertEqual(code, 0, err)
        self.assertIn("No commits in this window.", out)

    def test_not_a_repository(self):
        plain = os.path.join(self.tmp.name, "plain")
        os.makedirs(plain)
        code, out, err = self.run_cli(["--repo", plain])
        self.assertEqual(code, 2)
        self.assertIn("error:", err)

    def test_rejects_bad_hot(self):
        code, out, err = self.run_cli(["--repo", self.repo, "--hot", "0"])
        self.assertEqual(code, 2)
        self.assertIn("--hot", err)

    def test_rejects_bad_max(self):
        code, out, err = self.run_cli(["--repo", self.repo, "--max", "0"])
        self.assertEqual(code, 2)
        self.assertIn("--max", err)

    def test_version_flag(self):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            with self.assertRaises(SystemExit) as caught:
                main(["--version"])
        self.assertEqual(caught.exception.code, 0)
        self.assertIn("gitstandup 1.0.0", out.getvalue())


if __name__ == "__main__":
    unittest.main()
