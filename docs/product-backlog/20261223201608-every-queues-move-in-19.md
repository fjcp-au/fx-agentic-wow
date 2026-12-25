---
created: 2026-12-23 20:16:08+00:00
status: doing
priority: top
tags: [bug, arch, misk, code-todo, app-neither]
---

# Every queues move in 19 arch worktrees says the item needs the coordinator


## Plan

- 2026-12-24 01:03+00:00: analysis in docs/analyses/201608-needs-the-coordinator.md: 19 worktrees are cut-off removals (only deletions); fix is for the sweep to restore then remove them.
- 2026-12-23 20:16+00:00: Suggested priority: medium, because the false warning on every move hides the real ones. Source: arch/coord-analysis 06:37 digest, via wow/flow-lead 2026-12-23 20:15+00:00.
- 2026-12-24 01:01+00:00: started by the board: arch/bli-201608-investigator
- 2026-12-24 01:02+00:00: arch/bli-201608-investigator: analysis in docs/analyses/201608-needs-the-coordinator.md: cut-off removals; sweep should restore then remove
- 2026-12-24 01:04+00:00: arch/bli-201608-analysis-reviewer: analysis review started
- 2026-12-24 01:09+00:00: arch/bli-201608-analysis-reviewer: fixes asked: live code is misk _queue_retire.py (add misk tag); 20 worktrees not 19; kept/deleted facts wrong (*.md deleted); fix remover to refuse before deleting when sandboxed. See docs/reviews/2026-12-24-201608-analysis-review.md
- 2026-12-24 01:10+00:00: started by the board: arch/bli-201608-investigator was there already
- 2026-12-24 01:13+00:00: arch/bli-201608-investigator: analysis revised per review: 20 worktrees, misk copy, corrected cause, remover pre-check fix
- 2026-12-24 01:13+00:00: started by the board: arch/bli-201608-analysis-reviewer was there already
- 2026-12-24 01:14+00:00: arch/bli-201608-analysis-reviewer: re-review passed: all findings fixed; one remover pre-check plus host restore-then-remove in both retire copies; no guard weakened
- 2026-12-24 01:15+00:00: started by the board: arch/bli-201608-designer
- 2026-12-24 01:15+00:00: arch/bli-201608-designer: design in docs/designs/201608-needs-the-coordinator-design.md (restore-then-remove in both sweep copies; remover pre-check)
- 2026-12-24 01:15+00:00: arch/bli-201608-designer: design: sweep restores only-deletions worktrees on host then removes; remover pre-check; both copies
- 2026-12-24 01:18+00:00: started by the board: arch/bli-201608-design-reviewer
- 2026-12-24 01:19+00:00: arch/bli-201608-design-reviewer: design review: fixes asked: header/order; host flag + archive_pass sandboxed call; staged deletions; repeat vs 124758; siblings 112518/111323/090055. See docs/reviews/2026-12-24-201608-design-review.md; review: fixes asked
- 2026-12-24 01:19+00:00: started by the board: arch/bli-201608-designer was there already
- 2026-12-24 01:24+00:00: From 201609's design: its walk fix makes this item's restore walk fast; install both (docs/designs/2026-12-24-122000-201609-sweep-loop-keeps-going-down-design.md)
- 2026-12-24 01:35+00:00: arch/bli-201608-designer: design revised per review: host flag, restore in retire_worktree, sibling items, tests
- 2026-12-24 01:36+00:00: started by the board: arch/bli-201608-design-reviewer was there already
- 2026-12-24 01:37+00:00: arch/bli-201608-design-reviewer: design re-review passed (27d274bba): all 10 findings fixed; size says 4 files but lists 5. See docs/reviews/2026-12-24-201608-design-review.md; review: passed
