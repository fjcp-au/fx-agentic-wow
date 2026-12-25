---
created: 2026-12-24 13:31:52+00:00
status: doing
priority: high
tags: [imp, wow, app-neither, review-test-done]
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

- **One new file:** `tests/suite/test_board_copy.py`, with `pytestmark = pytest.mark.suite`; no code outside `tests/` changes
- **Why there, and marked:**
  - the queue tests need the private suite: `tests/suite/conftest.py` imports `_git`, `_red_alert` and `_sandbox` from misk paths (`MISK_DIR`)
  - GitHub's workflows run `pytest --ignore=tests/suite`; `scripts/suite-tests.py` runs `-m suite tests/suite` on the laptop before a release
  - a file directly under `tests/` would run on GitHub and fail there
- **Idea:** build a mirror of the repo's folder depth in `tmp_path`, so the copied tests find their paths as they do in the repo, then run the queue tests there against the board scripts
- **The mirror** (`tmp_path/tests/suite/...`, `tmp_path/release/...`):
  - `release/user`: a symlink to the real `release/user` (`conftest.py` and `test_build_chart.py` read the script folders and `safe-scripts/build-queue.py` from it)
  - `release/board`: a symlink to the real one in the normal case; a `copytree` with one line changed in the hand-edit case
  - `tests/suite/conftest.py` and `fake_processes.py`: copied unchanged (`MISK_DIR` is an absolute path, so `_git`, `_red_alert` and `_sandbox` import as before)
  - `tests/suite/queue_code/` and `queue_code_setup.py`: copied through `board_text`, then each `"release" / "user" / "local-reported-scripts"` becomes `"release" / "board" / "scripts"` (plain string replace; the mirror keeps the depth, so the depth-based paths hold)
  - `tests/suite/fixtures` and `snapshots`: symlinked, only if a queue test reads them (the builder checks with `rg`)
  - `pyproject.toml`: copied, so the `suite` marker is known in the run
- **Steps of the test:**
  - load `scripts/sync-board.py` by path (importlib, as `test_scan.py` does for `scan.py`) and use its `board_text`
  - build the mirror, then run `sys.executable -m pytest -q tests/suite/queue_code` with `cwd=tmp_path`, `--deselect` for each skipped test and `--ignore` for `test_backlog.py`
  - assert exit code 0
- **The skipped list:**
  - one constant in the test holds the four tests and the one file, each with its reason
  - the test prints it (`print`, shown with `-s` and on failure)
  - the test reads the "Tests not run against the board copy" section of `docs/review-notes-0.1.0.md` and asserts every name in the constant appears there, and the reverse
- **Fails on a hand edit:** the normal case runs on the real `release/board/scripts`, so a changed line there fails the queue tests; a second case copies the board folder into the mirror, changes one line of `queues.py`, and asserts the run exits non-zero
- **Edge cases for the builder:**
  - `test_queues.py` also names `_queues.py`; if `board_text` leaves it, add it to the skipped list and the review notes in the same change
  - the sync generator itself: not changed; its output is read only
  - the symlinked `release/user` must not let a copied test write into the repo; the builder confirms a clean `git status` after the run
- **Size:** one file of about 100 lines, no new dependency


## Plan

- 2026-12-24 13:41+00:00: wow/bli-133152-analyst: Analyse started: reading the item and review notes; app tag set to app-neither.
- 2026-12-24 13:41+00:00: wow/bli-133152-analyst: Analysis done: outcome made to one clear result (no either/or); app-neither tag set; skipped list matches the review notes.
- 2026-12-24 14:28+00:00: wow/bli-133152-analysis-reviewer: Review of analysis started
- 2026-12-24 14:28+00:00: wow/bli-133152-analysis-reviewer: Review passed: outcome clear, checkable, one unit; app-neither tag present; skipped list (4 tests + test_backlog.py) is in review-notes-0.1.0.md.
- 2026-12-24 14:29+00:00: wow/bli-133152-analysis-reviewer: Analysis passes: clear, checkable, smallest unit; app tag ok
- 2026-12-24 14:29+00:00: wow/bli-133152-designer: designing
- 2026-12-24 14:29+00:00: wow/bli-133152-designer: Design written in the item (one file, tests/test_board_copy.py, runs the queue tests against the board copy and checks the skipped list against the review notes)
- 2026-12-24 14:29+00:00: wow/bli-133152-designer: design done: one test file, tests/test_board_copy.py
- 2026-12-24 14:31+00:00: wow/bli-133152-design-reviewer: Design review started
- 2026-12-24 14:31+00:00: wow/bli-133152-design-reviewer: Send back: copied conftest.py imports _git/_red_alert/_sandbox from private misk paths and breaks in tmp; copied test files read repo paths by depth; new test needs the suite marker for GitHub. See mail.
- 2026-12-24 14:32+00:00: wow/bli-133152-designer-2: redesigning after send-back
- 2026-12-24 14:40+00:00: wow/bli-133152-designer-2: Redesigned: file moves to tests/suite with the suite marker; tmp mirror keeps repo depth, symlinks release/user, copies conftest unchanged (misk by absolute path), rewrites queue_code paths to release/board/scripts.
- 2026-12-24 14:33+00:00: wow/bli-133152-designer-2: Redesigned: tests/suite file with suite marker; depth-keeping tmp mirror
- 2026-12-24 14:33+00:00: wow/bli-133152-design-reviewer-2: Second design review started
- 2026-12-24 14:33+00:00: wow/bli-133152-design-reviewer-2: Design passes: all three send-back points answered (tests/suite + suite marker, depth-keeping tmp mirror, conftest copied with absolute misk path); skipped list matches review notes.
- 2026-12-24 14:34+00:00: wow/bli-133152-engineer: coding started
- 2026-12-24 14:35+00:00: Code: branch bli-133152, commit 40aa348 (tests/suite/test_board_copy.py), untested
- 2026-12-24 14:35+00:00: wow/bli-133152-engineer: test_board_copy.py written on bli-133152 (40aa348), untested
- 2026-12-24 14:35+00:00: wow/bli-133152-code-reviewer: review started
- 2026-12-24 14:35+00:00: wow/bli-133152-code-reviewer: Code review passed: matches design; file is tests/suite/ not tests/ (fine: needs the suite). Not run by me; build-test must confirm the hand-edit case fails.
- 2026-12-24 14:35+00:00: wow/bli-133152-code-reviewer: Verdict: pass. One file, 93 lines, matches design; skipped list equals review notes; hand-edit case present. Deviation: file is tests/suite/test_board_copy.py, not tests/. No architecture review needed.
- 2026-12-24 14:58+00:00: tester: commit 40aa348, test_board_copy.py 3 passed in 168s (unsandboxed, slot claimed/freed); inside it the mirrored queue tests 1262 passed, 4 skipped, 4 deselected. Hand-edit case (LIMITS line changed in a tmp_path copy only) fails the queue tests as required; git status clean. Not tried: stage-move refused me (item in build-test-todo is engineer's); build-test-done/test moves need the coordinator.
- 2026-12-24 17:56+00:00: wow/bli-133152-tester: test: results already run on 40aa348, see Plan note
- 2026-12-24 17:57+00:00: wow/bli-133152-tester: test pass: 3 passed (board-copy queue tests 1262 passed, 4 skipped); hand-edit case fails as required
- 2026-12-24 17:57+00:00: wow/bli-133152-test-reviewer: review test started
- 2026-12-24 17:58+00:00: test-reviewer verdict PASS: tested commit 40aa348 and tree 4e26564 match tested.jsonl and the branch; all 3 Test lines judged: (1) 3 passed incl. mirrored queue tests 1262 passed; (2) hand-edit (LIMITS line) fails as required; (3) skipped-list test passes and its 4 names equal review notes (4 deselected). Not rerun, by role.
- 2026-12-24 17:58+00:00: wow/bli-133152-test-reviewer: Review test passed: all 3 Test lines have evidence; commit and tree match.
- 2026-12-25 02:24+00:00: the human 2026-12-25 02:10+00:00: yes, wow/lead closes it (no regression run; 050007's history check run by wow/lead). Evidence: one new test file only; the 0.1.4 full suite passed, 3731 passed, 4 skipped, with it.
