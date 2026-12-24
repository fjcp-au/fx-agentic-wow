---
created: 2026-12-25 05:00:00+11:00
status: todo
priority: none
tags: [bug, wow]
---

# A tester cannot start build-test from build-test-todo


## What

- `stage-move start` refused the tester: no granted build claim, then "item is in build-test-todo, the work of engineer; mail your coordinator".
- Suggested priority: low.
- Found by the 133152 rehearsal's tester

## Test

- A public user's run of the repo's tests passes without the private suite where the tests don't need it
