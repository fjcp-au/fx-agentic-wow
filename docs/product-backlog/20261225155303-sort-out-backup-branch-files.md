---
created: 2026-12-25 12:10:50+00:00
status: todo
priority: medium
tags: [imp, code]
---

# Sort out the stale code and test files left on the pre-cleaning backup branch


## What's wrong

- Local main ran apart from origin/main while releases 0.1.5 to 0.1.7 were cherry-picked across
- On 2026-12-25 local main was reset to origin/main; its old state is kept on the local branch `backup-before-sanitise-9c7af35`
- That branch differs from origin/main in about 40 files outside `docs/`
- Most of them are old copies of code that has since shipped, but some are work that never shipped:
  - `scripts/check-drift.py` and `tests/test_check_drift.py`
  - `tests/suite/test_splits.py` and `tests/suite/test_user_matches_misk.py`
  - `release/copied-from.toml`
  - the drift-record change in 8b91324


## The change

- Diff the branch against origin/main and sort each file into shipped already, still wanted or dropped
- Bring what is still wanted onto a branch from origin/main, then test, review and release it
- Delete the backup branch only on the human's yes


## Plan

- 2026-12-25 12:10+00:00: filed by wow/lead on the human's word (priority medium), left over from the backlog cleaning
