---
created: 2026-12-26 16:44:34+11:00
status: todo
priority: none
tags: [bug, wow]
---


# The candidate supervisor keeps its build slots after a candidate run ends broken


## What happened (2026-12-26)

- The fx-macroscope candidate run for one item ended "broken" at 15:42+11:00
- `_candidate-supervisor.py` still held its size-2 build queue claim for that item an hour later, with no run under it (`candidates-running.json` was `{}`)
- With the limit at 4, the head of the queue needed 2 slots, so 13 claims waited behind an idle hold
- `tick` missed it: it drops only the claims of gone or self-stopped agents, and the supervisor's process was alive
- It was cleared by hand: `build-queue.py --command free` on the host, with `MICA_AGENT` set to the supervisor's name, behind the human's approval


## The change

- When a candidate run ends with no result (broken, stopped, refused), the supervisor frees its claim at once
- Or `tick` drops a supervisor claim with no candidate running


## Suggestions

- Suggested priority: high, because one broken run can stall the whole build queue


## Plan

- 2026-12-26 17:13+11:00: moved from the fx-agents arch backlog (054434), on the human's yes: the code lives only here (`release/board/safe-scripts/_candidate-supervisor.py`, `release/user/safe-scripts/build-queue.py`)
