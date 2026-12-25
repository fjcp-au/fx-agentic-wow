---
created: 2026-12-22 07:13:09+00:00
status: doing
priority: medium
tags: [imp, misk, code-todo, app-neither]
---

# misk's copy of queue_fill stays quiet when a pass is already running


## Plan

- 2026-12-22 07:13+00:00: Filed for arch/coord-code (2026-12-22 07:13+00:00). 065427 made arch's scripts/queue_fill.py:298 return nothing, not 'a pass is running', when another pass runs, so the reminder does not wake an agent. misk's copy needs the same change: _queue_fill.py:296, and its tests at tests/queue_code/test_queue_fill.py:649 and :687.
- 2026-12-23 14:50+00:00: started by the board: arch/bli-071309-analyst
- 2026-12-23 14:51+00:00: analysis: docs/analyses/071309-misk-fill-quiet-when-pass-running.md
- 2026-12-23 14:51+00:00: arch/bli-071309-analyst: analysis done: one line and two test expectations in misk
- 2026-12-23 15:25+00:00: arch/bli-071309-analysis-reviewer: analysis review started
- 2026-12-23 15:28+00:00: arch/bli-071309-analysis-reviewer: analysis review: pass, notes only (name misk rev 8aeb8ed, docstring at :290, two semicolons); docs/reviews/2026-12-24-071309-analysis-review.md
- 2026-12-23 16:39+00:00: arch/bli-071309-designer: design: docs/designs/2026-12-24-071309-misk-fill-quiet-when-pass-running-design.md; arch tag dropped (code is in misk alone)
- 2026-12-23 16:43+00:00: forced: design ready (item was still in design-todo)
- 2026-12-23 17:16+00:00: started by the board: arch/bli-071309-design-reviewer
- 2026-12-23 17:16+00:00: arch/bli-071309-design-reviewer: design review: docs/reviews/2026-12-24-071309-design-review.md; review: passed
- 2026-12-23 17:17+00:00: arch/bli-071309-design-reviewer: design review passed, no findings: docs/reviews/2026-12-24-071309-design-review.md
