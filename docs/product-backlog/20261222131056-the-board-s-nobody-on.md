---
created: 2026-12-22 13:10:56+00:00
status: doing
priority: medium
tags: [imp, arch, misk, code-todo, app-neither]
---

# The board's nobody-on-it rule lacks tests for worked parents, a full stage, a standing agent's items and a held claim


Follow-up of 112945's code review ([review](../reviews/z_archive/2026-12-23-112945-board-finds-items-code-review.md), R3). Design tests 112945 shipped without:

- a worked parent at code-done, `advance` on, moves to review-code-todo and the next pick starts `bli-ID-code-reviewer` (080246)
- the second "nobody on it" time with the stage full: no start; `-2` on the next pass with room
- a standing agent with two items and no session: one wake, counted once against `act-per-pass`
- a held build claim on a doing item with nobody on it: nothing happens

Suggested priority: high, because the worked-parent path is the 080246 stall and only its `is_container` check has a unit test.


## Plan

- 2026-12-22 13:11+00:00: filed by the 112945 code reviewer; priority none, suggested high
- 2026-12-23 15:07+00:00: priority medium (no-priority review, the human 01:37): missing tests for the board path behind the 080246 stall; guards a regression, fixes nothing broken
- 2026-12-23 15:25+00:00: analysed: [analysis](../analyses/131056-nobody-on-it-rule-tests.md); four tests in `tests/test_queue_fill.py`, no code change, not crossing
- 2026-12-23 15:20+00:00: started by the board: arch/bli-131056-analyst
- 2026-12-23 16:49+00:00: arch/bli-131056-analyst: analysis written: four tests, no code change
- 2026-12-23 18:06+00:00: analysis review fail (df6c31f02): test 3 asserts what the code does, not the design; see docs/reviews/2026-12-24-131056-analysis-review.md
- 2026-12-23 18:08+00:00: started by the board: arch/bli-131056-analysis-reviewer
- 2026-12-23 18:08+00:00: arch/bli-131056-analyst: review A1-A3 fixed
- 2026-12-23 18:11+00:00: arch/bli-131056-analysis-reviewer: re-review of c2739df1e
- 2026-12-23 18:12+00:00: arch/bli-131056-analysis-reviewer: analysis passes on re-review of c2739df1e: A1-A3 closed (one wake mail per standing agent, fixed in this item, misk tag); review f5c088eab
- 2026-12-23 18:16+00:00: forced: small immediate fix, analysis enough: design skipped
