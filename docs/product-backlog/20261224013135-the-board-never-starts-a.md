---
created: 2026-12-24 01:31:35+00:00
status: todo
priority: high
tags: [bug, arch, app-neither]
---

# The board never starts a parent item's own design or design-review work, so it sits in todo until a coordinator steps in


## Plan

- 2026-12-24 01:31+00:00: From wow/flow-lead (2026-12-24 01:31 UTC): 051144 (top) is a parent; its part is 120537. Its redesign (ec9f2311a) was its own work. At 11:56 the design stage held it with no wait. It sat in review-design-todo from 11:56 to 12:31, with 0 of 5 doing, while queues next review-design said nothing may start there. coord-design started the reviewer by hand at 12:31. Likely cause: scripts/queues.py enterable (about line 1640) treats a parent as never able to enter a stage ('not held or a parent'). That suits parents whose work is all in their parts, not a parent with a design of its own. Wanted: a parent with its own stage work (design, design review) starts like any other item, or queues check flags it as stuck. Suggested priority: high, because it stalls a top item.
