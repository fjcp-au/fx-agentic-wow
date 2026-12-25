---
created: 2026-12-21 10:54:39+00:00
status: doing
priority: low
tags: [enh, arch, misk, code-todo, app-neither]
---

# No test fails when build-queue's list of package folders drifts from arch's package_path


Suggested priority: low, because nothing is broken today.


## What is wrong

- `safe-scripts/build-queue.py` `_agent_gone` keeps its own list of folders to look for an agent's package: the repo, `agents/` and `worktrees/`
- The list copies arch's `package_path` helper in `queue_retire.py` (design 103537, "Scripts that look for a package")
- A safe script stands alone, so the copy is by design
- No test fails if the two lists drift apart

## What to do

- Add a test, in arch or fx-microskills, that reads both lists and fails when they differ
- It guards two repos, so analysis sizes it

## Where it came from

- Code reviewer of 105023 (misk), 2026-12-21
- Not blocking 105023: its build-queue piece (03f8a75) passed review


## Plan

- 2026-12-22 01:52+00:00: the human answer (flow-lead) 12:47: Y to docs/analyses/2026-12-22-no-priority-review.md
- 2026-12-22 01:56+00:00: the human Y 12:47 to docs/analyses/2026-12-22-no-priority-review.md
- 2026-12-23 15:04+00:00: analysis: docs/analyses/105439-package-folders-drift-test.md
- 2026-12-23 15:07+00:00: started by the board: arch/bli-105439-analyst
- 2026-12-23 15:40+00:00: arch/coord-analysis: analysis written, coordinator move
- 2026-12-23 15:47+00:00: arch/bli-105439-analysis-reviewer: analysis review started
- 2026-12-23 15:50+00:00: arch/bli-105439-analysis-reviewer: send back: worktrees/agents/ is real (arch list has a bug), misk _queue_retire.py is a third list, misk test can import it; see docs/reviews/2026-12-24-105439-analysis-review.md
- 2026-12-23 16:55+00:00: started by the board: arch/bli-105439-analyst was there already
- 2026-12-23 17:43+00:00: arch/bli-105439-analyst: analysis fixed per review; worktrees/agents/ bug in arch list, three lists, misk test
- 2026-12-23 18:26+00:00: started by the board: arch/bli-105439-analysis-reviewer was there already
- 2026-12-23 18:27+00:00: arch/bli-105439-analysis-reviewer: re-review pass: all four findings fixed; note: retire (queue_retire.py:144,163) is hit too; see docs/reviews/2026-12-24-105439-analysis-review.md
- 2026-12-23 18:31+00:00: arch/bli-105439-designer: design written: docs/designs/2026-12-24-105439-package-folders-drift-test-design.md (author cogency pass done)
- 2026-12-23 18:32+00:00: forced: design done, designer's pass did not land
- 2026-12-23 22:13+00:00: started by the board: arch/bli-105439-design-reviewer
- 2026-12-23 22:14+00:00: arch/bli-105439-design-reviewer: design review of docs/designs/2026-12-24-105439-package-folders-drift-test-design.md passed with notes (split at code, arch first, misk child by-hand; resync may need a hand merge); see docs/reviews/2026-12-24-105439-design-review.md; review: passed
- 2026-12-23 22:14+00:00: arch/bli-105439-design-reviewer: design review passed with notes; split at code (arch first, misk child by-hand); docs/reviews/2026-12-24-105439-design-review.md
- Child (arch): [221538](20261223221538-no-test-fails-when-build.md)
- Child (misk): [221539](20261223221539-no-test-fails-when-build.md)
