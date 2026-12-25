---
created: 2026-12-23 20:16:06+00:00
status: doing
priority: top
tags: [bug, arch, code-todo, app-neither]
---

# The check-everything reminder runs from the wrong folder and fails


## Plan

- 2026-12-23 20:16+00:00: Suggested priority: medium, because the hourly check is lost while it fails. Source: arch/coord-analysis 06:37 digest, via wow/flow-lead 2026-12-23 20:15+00:00.
- 2026-12-24 00:59+00:00: started by the board: arch/bli-201606-investigator

- 2026-12-24 01:10+00:00: analysis in docs/analyses/201606-check-everything-wrong-folder.md: the reminder runs in the agent's own shell, whose folder persists after a cd; the relative path fails. Fix: make the command folder-proof ($MS path), update skill line 480, coordinator AGENTS line 78, and re-set each reminder.
- 2026-12-24 00:59+00:00: arch/bli-201606-investigator: Cause: reminder's relative path runs in the agent's persistent shell folder; analysis docs/analyses/201606-check-everything-wrong-folder.md
- 2026-12-24 01:02+00:00: started by the board: arch/bli-201606-analysis-reviewer
- 2026-12-24 01:03+00:00: arch/bli-201606-analysis-reviewer: Sent back: reminder call runs in a fresh shell at miha's stored workdir, not the agent's shell; only coord-analysis failed from a wrong folder; coord-code has 2 reminders. See docs/reviews/2026-12-24-120300-201606-analysis-review.md
- 2026-12-24 01:06+00:00: started by the board: arch/bli-201606-investigator was there already
- 2026-12-24 01:06+00:00: arch/bli-201606-investigator: Analysis fixed: mechanism, evidence, duplicate reminder
- 2026-12-24 01:07+00:00: arch/bli-201606-analysis-reviewer: re-review of 24fc32348 against the 12:03 review's findings
- 2026-12-24 01:09+00:00: arch/bli-201606-analysis-reviewer: Re-review passes: all four findings closed in 24fc32348; review fd978bbb2
- 2026-12-24 01:10+00:00: arch/bli-201606-designer: design at docs/designs/2026-12-24-121000-201606-check-everything-folder-proof-design.md
- 2026-12-24 01:10+00:00: forced: design done, designer's pass did not land
- 2026-12-24 01:11+00:00: started by the board: arch/bli-201606-designer
- 2026-12-24 01:14+00:00: sweep: its agent is gone (no package bli-201606-design-reviewer)
- 2026-12-24 01:15+00:00: arch/bli-201606-design-reviewer: Sent back: substance passes; add the opening note, the Overview/Decisions/Detail order, who confirms $MS, a final reminders check. docs/reviews/2026-12-24-122000-201606-design-review.md
- 2026-12-24 01:16+00:00: arch/bli-201606-design-reviewer: design review of 13d82dcc8: substance sound; form fixes asked; docs/reviews/2026-12-24-122000-201606-design-review.md; review: fixes asked
- 2026-12-24 01:16+00:00: started by the board: arch/bli-201606-design-reviewer
- 2026-12-24 01:17+00:00: arch/bli-201606-designer: Design fixed: opening note, section order, who confirms $MS, final reminders.json check
- 2026-12-24 01:17+00:00: started by the board: arch/bli-201606-design-reviewer was there already
- 2026-12-24 01:18+00:00: arch/bli-201606-design-reviewer: Re-review of b3046b933 passes: all four findings closed; docs/reviews/2026-12-24-122000-201606-design-review.md
- 2026-12-24 01:20+00:00: arch/bli-201606-design-reviewer: re-review of b3046b933: all four findings closed; docs/reviews/2026-12-24-122000-201606-design-review.md; review: passed
