# Codifyre AI gitstandup

**One command, and your standup is written.**

`gitstandup` reads your git history and turns it into the update you owe someone:
what changed, on which day, in which files, and how much. It writes Markdown you
can paste into Slack, Notion or a PR description, plain text for a terminal or a
chat message, or JSON if something else consumes it.

No dependencies. No configuration. Python 3.9+ and the `git` you already have.

---

## Why this exists

Standups and weekly updates are usually written from memory, so they are vague
("worked on the uploader") or wrong (last week's work reported again). The
history is right there and already accurate: it has the dates, the files and the
line counts. The only hard part is turning it into something readable in the ten
seconds before the meeting starts.

`gitstandup` answers, for any window you ask about:

- What did I actually commit, grouped by day, newest first?
- How big was each change, and how many files did it touch?
- Which files kept coming back (the real work usually hides there)?
- Which commits were features, fixes, refactors, docs, tests, chores?
- What is the one-line summary of the whole window?

## Quickstart

```bash
git clone https://github.com/iamjohnyogesh-bit/codifyre-ai-gitstandup.git
cd codifyre-ai-gitstandup

# today's standup, from the current repository
python3 -m gitstandup

# the last three days, saved to a file
python3 -m gitstandup --since "3 days ago" --out standup.md

# only your own commits
python3 -m gitstandup --since "1 week ago" --author "you@example.com"
```

There is nothing to install. Optional: `pip install -e .` gives you a
`gitstandup` console script.

## What the output looks like

Real output from a small demo repository with eight commits across three days:

```markdown
# Standup - 3 days ago

**Yogesh, Priya** - 8 commits across 12 files, +14/-0 lines

## Today, 11 December 2026 (3 commits, +6/-0)

- docs: document the retry knobs (`f05e445`, 1 file, +1/-0)
- fix: stop dropping the last page of results (`791fcc7`, 2 files, +2/-0)
- feat: add retry with backoff to the uploader (`072a976`, 3 files, +3/-0)

## Yesterday, 10 December 2026 (3 commits, +4/-0)

- fix: handle 429 without sleeping forever (`f3424eb`, 1 file, +1/-0)
- refactor: pull the http client out of the uploader (`416c5f6`, 2 files, +2/-0)
- test: cover the empty-response path (`77549e7`, 1 file, +1/-0)

## Wednesday, 9 December 2026 (2 commits, +4/-0)

- feat: add a --dry-run flag (`b93702d`, 3 files, +3/-0)
- chore: bump the dev requirements (`5ac75d2`, 1 file, +1/-0)

## Most touched files

| File | Commits |
| --- | --- |
| `src/retry.py` | 2 |
| `src/uploader.py` | 2 |
| `README.md` | 1 |
| `docs/configuration.md` | 1 |
| `requirements-dev.txt` | 1 |

## By type

### Features (2)

- Add retry with backoff to the uploader (`072a976`)
- Add a --dry-run flag (`b93702d`)

### Fixes (2)

- Stop dropping the last page of results (`791fcc7`)
- Handle 429 without sleeping forever (`f3424eb`)

### Refactors (1)

- Pull the http client out of the uploader (`416c5f6`)

### Docs (1)

- Document the retry knobs (`f05e445`)

### Tests (1)

- Cover the empty-response path (`77549e7`)

### Chores (1)

- Bump the dev requirements (`5ac75d2`)
```

The same report as plain text, for a terminal or a quick message:

```text
Standup (3 days ago)
2 author(s), 8 commits, 12 files, +14/-0

Today, 11 December 2026  (3 commits, +6/-0)
  - docs: document the retry knobs (`f05e445`, 1 file, +1/-0)
  - fix: stop dropping the last page of results (`791fcc7`, 2 files, +2/-0)
  - feat: add retry with backoff to the uploader (`072a976`, 3 files, +3/-0)

Yesterday, 10 December 2026  (3 commits, +4/-0)
  - fix: handle 429 without sleeping forever (`f3424eb`, 1 file, +1/-0)
  - refactor: pull the http client out of the uploader (`416c5f6`, 2 files, +2/-0)
  - test: cover the empty-response path (`77549e7`, 1 file, +1/-0)

Wednesday, 9 December 2026  (2 commits, +4/-0)
  - feat: add a --dry-run flag (`b93702d`, 3 files, +3/-0)
  - chore: bump the dev requirements (`5ac75d2`, 1 file, +1/-0)

Most touched files
  src/retry.py  (2)
  src/uploader.py  (2)
  README.md  (1)
  docs/configuration.md  (1)
  requirements-dev.txt  (1)
```

## Options

| flag | meaning |
| --- | --- |
| `--repo PATH` | repository to read (default: the current directory) |
| `--since WHEN` | start of the window, any git date like `1 day ago` or `2026-12-01` (default: `1 day ago`) |
| `--until WHEN` | end of the window |
| `--author NAME` | only commits matching this name or email |
| `--branch REF` | branch or revision to read (default: `HEAD`) |
| `--format md\|text\|json` | output format (default: `md`) |
| `-o, --out FILE` | write the report to a file instead of stdout |
| `--title TITLE` | markdown heading (default: `Standup`) |
| `--hot N` | how many most-touched files to list (default: 5) |
| `--merges` | include merge commits (excluded by default) |
| `--no-buckets` | skip the "By type" section |
| `--max N` | read at most N commits |

Exit codes: `0` the report was produced, `2` git refused (not a repository, no
such revision, git missing) or an argument was invalid.

## What it reports

- **A headline**: authors, commits, files touched, lines added and removed.
- **One section per day**, newest first, with that day's totals and one bullet per
  commit: subject, short sha, file count, `+added/-removed`.
- **Most touched files**: the files that came back across commits, because that is
  usually where the real work was.
- **By type**: commits grouped into features, fixes, performance, refactors, docs,
  tests, build, CI, style and chores, with the conventional prefix stripped so the
  line reads like a sentence.
- **Day labels** that say Today and Yesterday instead of making you convert dates.

## How it works

The whole tool is one `git log` call and one parser. It asks git for
`--numstat` plus a custom pretty format, where each commit starts with a NUL byte
and fields are separated by the ASCII unit separator, so no commit subject can
break the parse. Binary files (`-` in numstat) are recorded as binary rather than
counted as zero-line changes. Merge commits are skipped unless you ask for them.
Commit dates are read from the ISO 8601 author date and grouped in the timezone
recorded on the commit, so a commit made at 11pm stays on the day it was made.

Conventional commits are recognised with a small pattern (`type(scope)!: subject`)
and anything else lands in "Other", so the report never hides work because it was
not labelled.

## Project layout

```text
gitstandup/
  __init__.py     version
  __main__.py     python -m gitstandup
  cli.py          arguments, exit codes, file output
  gitlog.py       the git call and the numstat parser
  summarize.py    day grouping, buckets, hot files, totals
  render.py       markdown, text and JSON renderers
tests/
  test_gitlog.py      parsing, malformed input, git error paths
  test_summarize.py   dates, grouping, buckets, hot files, totals
  test_render.py      markdown, text and JSON output
  test_cli.py         end-to-end against a real temporary git repository
```

## Tests

56 unit and end-to-end tests on the standard library `unittest`, including tests
that build a real git repository and commit into it:

```bash
python3 -m unittest discover -s tests -t . -v
```

## License

MIT. Copyright (c) 2026 Yogesh Ramasubbu. See [LICENSE](LICENSE).

---

Built by [Codifyre AI](https://github.com/iamjohnyogesh-bit).
