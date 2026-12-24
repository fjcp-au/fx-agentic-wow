---
created: 2026-12-25 00:31:52+11:00
status: doing
priority: high
tags: [imp, wow, app-neither, review-analysis-doing]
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


## Plan

- 2026-12-25 00:41+11:00: wow/bli-133152-analyst: Analyse started: reading the item and review notes; app tag set to app-neither.
- 2026-12-25 00:41+11:00: wow/bli-133152-analyst: Analysis done: outcome made to one clear result (no either/or); app-neither tag set; skipped list matches the review notes.
- 2026-12-25 01:28+11:00: wow/bli-133152-analysis-reviewer: Review of analysis started
- 2026-12-25 01:28+11:00: wow/bli-133152-analysis-reviewer: Review passed: outcome clear, checkable, one unit; app-neither tag present; skipped list (4 tests + test_backlog.py) is in review-notes-0.1.0.md.
