---
created: 2026-12-20 22:03:34+00:00
status: doing
priority: high
tags: [imp, arch, code-todo, app-neither]
---

# Tokens per released item rose from about 6.75 M to about 10.4 M, and the extra is not yet found

Priority none. Filed from wow's failed check 164853 (Flow Lead, 2026-12-21). Priority is the human's word.

- **Median tokens per released item:**
  - 70 items released 12-14 to 12-16: 6.75 M
  - 280 items released 12-17 to 12-20: 10.39 M
- **Counted:** input and output of each item's bli agents, repeated usage lines filtered.
- **Send-backs per release:** did not rise.
- **Wanted:** find where the extra tokens go, per role and per stage, then cut them.


## Plan

- 2026-12-22 01:52+00:00: the human answer (flow-lead) 12:47: Y to docs/analyses/2026-12-22-no-priority-review.md
- 2026-12-22 08:05+00:00: started by the board: arch/bli-220334-analyst
- 2026-12-22 08:30+00:00: analysis written: docs/analyses/220334-where-the-extra-tokens-per-item-go.md (30% mix, 70% rate: engineer calls +49%, prompt per call +15-25%)
- 2026-12-22 08:08+00:00: arch/bli-220334-analyst: analysis: rise is 30% mix, 70% engineer calls and prompt size
- 2026-12-22 08:10+00:00: started by the board: arch/bli-220334-analysis-reviewer
- 2026-12-22 08:15+00:00: arch/bli-220334-analysis-reviewer: sent back: like-for-like (items with an item engineer) rose only 9.49 to 9.73 M, so the rise is mostly mix; trigger misread; cause still to find. docs/reviews/2026-12-22-220334-extra-tokens-analysis-review.md
- 2026-12-22 08:16+00:00: arch/bli-220334-analyst: revising after review
- 2026-12-22 08:18+00:00: arch/bli-220334-analyst: revised: median rise is mix; mean rise is build-test done by the engineer
- 2026-12-22 08:18+00:00: started by the board: arch/bli-220334-analysis-reviewer was there already
- 2026-12-22 08:19+00:00: arch/bli-220334-analysis-reviewer: re-review: sent back; full-path share fell (29% to 26%) yet their cost doubled, 2.74 of the 4.21 M mean rise, unexplained; target 11 M doesn't follow from a 0.8 M cut. See review file.
- 2026-12-22 08:19+00:00: started by the board: arch/bli-220334-analyst was there already
- 2026-12-22 08:21+00:00: arch/bli-220334-analyst: revised 2: full-path rise stated as open, target from the cut
- 2026-12-22 08:21+00:00: started by the board: arch/bli-220334-analysis-reviewer was there already
- 2026-12-22 08:21+00:00: for the next stage (analysis review): file the follow-on item the analysis asks for, tracing the full-path items' rise (top quartile, over 34 M) stage by stage; the Plan line stamped 19:30 is out of order, written about 19:08
- 2026-12-22 08:22+00:00: arch/bli-220334-analysis-reviewer: second re-review passes: findings 9-12 closed by 6586ee90d; full-path rise stated as open, target 13.3 M from the build-test cut. Follow-on item to file (Plan line).
- 2026-12-22 09:45+00:00: arch/bli-220334-designer: design started
- 2026-12-22 09:46+00:00: arch/bli-220334-designer: design written: docs/designs/2026-12-22-204517-220334-cut-build-test-tokens-design.md (compact before build, brief says build only; follow-on item for full-path rise to be filed by tech-lead)
- 2026-12-22 09:46+00:00: arch/bli-220334-designer: design: compact before build, brief says build only; follow-on item for full-path rise
- 2026-12-22 09:49+00:00: arch/bli-220334-design-reviewer: design review started
- 2026-12-22 09:51+00:00: arch/bli-220334-design-reviewer: design review: compact-first ends the turn and stalls build-test; weigh cold-resume-unattended; coding role line 107; measure tool; follow-on filers. docs/reviews/2026-12-22-220334-cut-build-test-tokens-design-review.md; review: fixes asked
- 2026-12-22 09:53+00:00: arch/bli-220334-designer: design revised after review; coord-design to mail arch/lead-assistant to file two items (misk's queue_fill copy, full-path rise) when the design passes
- 2026-12-22 09:53+00:00: arch/bli-220334-designer: design revision after review
- 2026-12-22 09:55+00:00: arch/bli-220334-designer: design revised after review: compact as last call of stage, cold-resume decision, role line 107
- 2026-12-22 09:55+00:00: started by the board: arch/bli-220334-design-reviewer was there already
- 2026-12-22 09:56+00:00: arch/bli-220334-design-reviewer: design re-review: findings 1-9 closed; new 10: the every-item-agent compaction rule sits only in the coding role; put it in macrospace/AGENTS.md or narrow the claim. See review file; review: fixes asked
- 2026-12-22 09:57+00:00: started by the board: arch/bli-220334-designer was there already
- 2026-12-22 09:57+00:00: arch/bli-220334-designer: design fix: compaction rule goes in macrospace AGENTS.md; skip when context small
- 2026-12-22 09:57+00:00: started by the board: arch/bli-220334-design-reviewer was there already
- 2026-12-22 09:58+00:00: arch/bli-220334-design-reviewer: design second re-review (3a121018e): finding 10 closed, rule in macrospace/AGENTS.md; Decision 1 defaults to no change. See review file; review: passed
- 2026-12-22 10:00+00:00: design passed review; coord-design asked arch/lead-assistant to file misk's queue_fill copy item and the full-path rise item; Decision 1 (cold-resume-unattended) default no change, not holding code
