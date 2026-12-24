---
created: 2026-12-25 07:31:00+11:00
status: todo
priority: none
tags: [bug, wow]
---

# The suite's no-misk skip rule skips whole files that only mention a script


## What

- `tests/suite/conftest.py` skips a test file when its text contains the stem of a script that needs misk, so a file that only mentions one (a commit-message string in `queue_code/test_queue_check.py`, mentions in `test_front_matter.py` and `test_untracked_files.py`) loses its tests in a public run, with nothing to show it.
- Suggested priority: low. Safe (skips, never fails); found in the code review of 050001.
- Fix: match only `run_script("<stem>"` or a `runpy` of the script path.

## Test

- With misk hidden, the files above run their tests that need no misk, and the files that do run those scripts still skip
