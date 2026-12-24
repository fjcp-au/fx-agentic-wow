---
created: 2026-12-25 05:00:00+11:00
status: todo
priority: immediate
tags: [bug, wow]
---

# release/user has no safe-scripts or unsafe-scripts folders


## What

- `tests/suite/conftest.py` puts `release/user/safe-scripts` and `unsafe-scripts` on its path, but the package ships neither folder.
- Priority: immediate; blocks 094500 (immediate). Fix only the minimum. Fix before the next release of fx-agentic-wow, with the item above.
- Found by the 133152 rehearsal's tester

## Test

- A public user's run of the repo's tests passes without the private suite where the tests don't need it
