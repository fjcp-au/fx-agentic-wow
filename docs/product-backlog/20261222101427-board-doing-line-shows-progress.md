---
created: 2026-12-22 10:14:27+00:00
status: doing
priority: high
tags: [imp, arch, code-todo, wow, app-neither]
---

# The board draws each doing item's line as far as its progress, so a new item is a dot and a finished one spans the column


## Plan

- 2026-12-22 10:14+00:00: Filed from wow/flow-lead mail 101416, for the human (10:14 UTC). The human's words: give each doing item's line a length showing its progress through the stage: a dot at zero, half the column at half, full width at done. Analyst to find where progress comes from (set-progress done of total, steps in the Plan, the stage's own steps) and what the chart draws when an agent reports none. Priority none; the human sets it.
- 2026-12-22 10:15+00:00: started by the board: arch/bli-101427-analyst was there already
- 2026-12-22 10:15+00:00: the human (10:14 UTC, via flow-lead): "Make it high priority."
- 2026-12-22 10:25+00:00: Analysis written: docs/analyses/101427-board-doing-progress-line.md. Progress comes from each doing item agent's set-progress value in its conversation/meta.json; the chart draws no per-item line today, so it is a new mark; none reported shows a hollow dot (recommended).
- 2026-12-22 10:16+00:00: arch/bli-101427-analyst: analysis done: docs/analyses/101427-board-doing-progress-line.md
- 2026-12-22 10:16+00:00: started by the board: arch/bli-101427-analysis-reviewer
- 2026-12-22 10:17+00:00: arch/bli-101427-analysis-reviewer: Sent back: the human said each doing item is already a horizontal line (it is: unit-high slices) and asked to shorten it; analysis calls it a new mark. Done when contradicts the hollow-dot recommendation. See docs/reviews/2026-12-22-101427-analysis-review.md
- 2026-12-22 10:18+00:00: started by the board: arch/bli-101427-analyst was there already
- 2026-12-22 10:18+00:00: arch/bli-101427-analyst: fixed the review findings: each doing item its own slice, hollow dot for none, standing stages and stale rule covered
- 2026-12-22 10:18+00:00: started by the board: arch/bli-101427-analysis-reviewer was there already
- 2026-12-22 10:19+00:00: arch/bli-101427-analysis-reviewer: Re-review, focused (only the findings' lines changed): passes. For design: an item claimed from a pool (lead-eng in code, test-reviewer-N in review test) has no bli-ID-ROLE package, so it reads as none unless design finds the claiming agent.
- 2026-12-22 10:19+00:00: started by the board: arch/bli-101427-designer
- 2026-12-22 10:20+00:00: arch/bli-101427-designer: design written: docs/designs/2026-12-22-101427-board-doing-line-progress-design.md (pool-claimed items show a hollow dot; one repo, no build)
- 2026-12-22 10:20+00:00: arch/bli-101427-designer: design done: docs/designs/2026-12-22-101427-board-doing-line-progress-design.md
- 2026-12-22 10:23+00:00: board's move lost to queues.lock; reviewer started
- 2026-12-22 10:23+00:00: arch/bli-101427-design-reviewer: Fixes asked: hollow dot unseen at 3 px slices (unit 4 px); rollout line wrong (only arch's queues.py draws) and misk copy undecided; 4 minor. docs/reviews/2026-12-22-101427-design-review.md; review: fixes asked
- 2026-12-22 10:24+00:00: started by the board: arch/bli-101427-designer was there already
- 2026-12-22 10:25+00:00: arch/bli-101427-designer: design revised for the review's findings
- 2026-12-22 10:25+00:00: started by the board: arch/bli-101427-design-reviewer was there already
- 2026-12-22 10:26+00:00: arch/bli-101427-design-reviewer: Re-review of 12f110f0f: all findings fixed (faint dot for none, rollout via arch sweep, misk left to next resync). docs/reviews/2026-12-22-101427-design-review.md; review: passed
