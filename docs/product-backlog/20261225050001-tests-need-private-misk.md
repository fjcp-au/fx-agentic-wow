---
created: 2026-12-25 05:00:00+11:00
status: todo
priority: immediate
tags: [bug, wow]
---

# The suite tests import private misk code


## What

- `tests/suite/conftest.py` imports `_sandbox` (and friends) from `~/Development/fx-agents/fx-microskills`, so a public user's test run fails, and the sandboxed run fails here too.
- Priority: immediate; blocks 094500 (immediate). Fix only the minimum. Fix before the next release of fx-agentic-wow.
- Found by the 133152 rehearsal's tester

## Test

- A public user's run of the repo's tests passes without the private suite where the tests don't need it
