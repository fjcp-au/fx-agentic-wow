---
created: 2026-12-17 09:55:54+00:00
status: todo
priority: high
tags: [arch, bug]
---

# Two checks look for an item's agent only in its one tagged repo, so a wrong tag moves the item back


## Plan

- 2026-12-17 09:55+00:00: Found in 175501's analysis review (N1): queue_stalls.gone_workers and Queues._first look for an item's agent only in its one tagged repo. With a wrong tag, gone_workers can move an item back to todo when the agent moved it into doing itself. Filed by coord-analysis; see docs/reviews/2026-12-17-175501-analysis-review.md.
