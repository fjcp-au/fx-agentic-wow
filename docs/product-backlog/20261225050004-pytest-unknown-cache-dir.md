---
created: 2026-12-25 05:00:00+11:00
status: todo
priority: none
tags: [bug, wow]
---

# pytest warns about an unknown cache_dir option


## What

- pytest prints "Unknown config option: cache_dir" from `pyproject.toml`.
- Suggested priority: low.
- Found by the 133152 rehearsal's tester

## Test

- A public user's run of the repo's tests passes without the private suite where the tests don't need it
