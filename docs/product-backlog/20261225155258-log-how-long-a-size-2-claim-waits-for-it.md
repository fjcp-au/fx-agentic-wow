---
created: 2026-12-22 07:06:17+00:00
status: doing
priority: low
tags: [imp, code-todo, app-neither]
---

# Log how long a size 2 claim waits for its second slot (ways-of-working part)

- **This item:** the part of arch item 070617 whose files moved to fx-agentic-wow
- **How it was split** (005139 list): misk top-level `README.md` is not in the list; the rest moved
- **The original text follows unchanged;** the harness part stays in arch

## Plan

- Analysis: docs/analyses/070617-size-2-claim-wait.md; the wait is already logged, so add `size` to `report --by`
- 2026-12-23 15:08+00:00: started by the board: arch/bli-070617-analyst
- 2026-12-23 15:38+00:00: arch/coord-analysis: analysis written, coordinator move
- 2026-12-23 15:46+00:00: arch/bli-070617-analysis-reviewer: analysis review started
- 2026-12-23 15:49+00:00: arch/bli-070617-analysis-reviewer: send back: no why first; size 2 claims are not only candidate runs; build-queue skill is arch's; name the revision; semicolons. See docs/reviews/2026-12-24-070617-analysis-review.md
- 2026-12-23 16:15+00:00: arch/bli-070617-analyst: fixing review findings
- 2026-12-23 16:19+00:00: arch/bli-070617-analyst: review findings fixed
- 2026-12-23 16:29+00:00: arch/bli-070617-analysis-reviewer: re-review of the fixed analysis
- 2026-12-23 16:33+00:00: arch/bli-070617-analysis-reviewer: re-review, focused: all 5 findings closed (b5d4ccad1); see docs/reviews/2026-12-24-070617-analysis-review.md
- 2026-12-23 16:55+00:00: arch/bli-070617-designer: design written: docs/designs/2026-12-24-035442-070617-report-by-size-design.md
- 2026-12-23 16:55+00:00: forced: design ready (item was still in design-todo)
- 2026-12-23 16:57+00:00: started by the board: arch/bli-070617-designer
- 2026-12-23 17:00+00:00: sweep: its agent is gone (no package bli-070617-design-reviewer)
- 2026-12-23 22:14+00:00: started by the board: arch/bli-070617-design-reviewer
- 2026-12-23 22:15+00:00: arch/bli-070617-design-reviewer: send back: the --by list has two more copies (misk README.md:61, arch-coordinating SKILL.md:558); see docs/reviews/2026-12-24-070617-design-review.md; review: fixes asked
- 2026-12-23 22:16+00:00: started by the board: arch/bli-070617-designer was there already
- 2026-12-23 22:17+00:00: arch/bli-070617-designer: design written: report --by size
- 2026-12-23 22:18+00:00: arch/bli-070617-designer: design fixed per review: README and skill lists, arch tag added
- 2026-12-23 22:19+00:00: started by the board: arch/bli-070617-design-reviewer was there already
- 2026-12-23 22:21+00:00: arch/bli-070617-design-reviewer: re-review: finding 1 closed (37591810d); see docs/reviews/2026-12-24-070617-design-review.md; review: passed
- Child (arch): [222219](20261223222219-log-how-long-a-size.md)
- Child (misk): [222220](20261223222220-log-how-long-a-size.md)

- Split: the harness part is arch item 070617
