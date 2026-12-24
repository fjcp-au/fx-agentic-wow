---
created: 2026-12-25 00:31:52+11:00
status: doing
priority: high
tags: [imp, design-doing, wow, app-neither]
---

# Run the board copy's own tests under the board's names


## What

- **The gap:** `release/board/scripts/` holds the board's generated copy of the queue code (`scripts/sync-board.py` writes it)
- **Today:** the suite runs the queue tests on the installed `_` copy only; the board copy's names differ (`queues.py`, not `_queues.py`), so its tests are not run
- **The wanted change:** a test runs the queue tests against the board copy too, under the board names; any test that still cannot run is listed by name, with the reason, in the test's output
- **Where it is written down:** `docs/review-notes-0.1.0.md` ("not run on the board copy")
- **Out of scope:** changing the queue code, or the generator's output

## Test

- **The new test passes** on a clean checkout, in the repo's full suite
- **It fails** when the board copy's code is changed by hand (try one changed line)
- **The skipped list** in the review notes matches what the test skips


## Design

- **One new file:** `tests/test_board_copy.py`, run by the repo's suite (`testpaths = ["tests"]`); no code outside `tests/` changes
- **Idea:** run the queue tests again, in a temp folder, against `release/board/scripts` under the board names
- **Steps of the test:**
  - load `scripts/sync-board.py` by path (importlib, as `test_scan.py` does for `scan.py`) and use its `board_text`
  - copy `tests/suite/queue_code/`, `queue_code_setup.py`, `conftest.py` and `fake_processes.py` into `tmp_path`, each run through `board_text`
  - in the copied `queue_code_setup.py`, point the `sys.path` line at `release/board/scripts`
  - run `pytest` on the copy in a subprocess (`sys.executable -m pytest`), with `--deselect` for each skipped test and `--ignore` for `test_backlog.py`
  - assert exit code 0
- **The skipped list:**
  - one constant in the test holds the four tests and the one file, each with its reason
  - the test prints it (`print`, shown with `-s` and on failure)
  - the test reads the "Tests not run against the board copy" section of `docs/review-notes-0.1.0.md` and asserts every name in the constant appears there, and the reverse
- **Fails on a hand edit:** the copy under test is the real `release/board/scripts`, so a changed line fails the queue tests; a second case edits a copy of the board folder in `tmp_path` by one line and asserts the run exits non-zero
- **Edge cases for the builder:**
  - `test_queues.py` also names `_queues.py`; if `board_text` leaves it, the test adds it to the skipped list and the review notes in the same change
  - the sync generator itself: not changed; its output is read only
- **Size:** one file of about 80 lines, no new dependency


## Plan

- 2026-12-25 00:41+11:00: wow/bli-133152-analyst: Analyse started: reading the item and review notes; app tag set to app-neither.
- 2026-12-25 00:41+11:00: wow/bli-133152-analyst: Analysis done: outcome made to one clear result (no either/or); app-neither tag set; skipped list matches the review notes.
- 2026-12-25 01:28+11:00: wow/bli-133152-analysis-reviewer: Review of analysis started
- 2026-12-25 01:28+11:00: wow/bli-133152-analysis-reviewer: Review passed: outcome clear, checkable, one unit; app-neither tag present; skipped list (4 tests + test_backlog.py) is in review-notes-0.1.0.md.
- 2026-12-25 01:29+11:00: wow/bli-133152-analysis-reviewer: Analysis passes: clear, checkable, smallest unit; app tag ok
- 2026-12-25 01:29+11:00: wow/bli-133152-designer: designing
- 2026-12-25 01:29+11:00: wow/bli-133152-designer: Design written in the item (one file, tests/test_board_copy.py, runs the queue tests against the board copy and checks the skipped list against the review notes)
