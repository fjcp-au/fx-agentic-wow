---
created: 2026-12-17 11:01:57+00:00
status: doing
priority: high
tags: [imp, no-build, arch, test-todo]
---

# Design rounds per item are not counted, so the cost of design review is unknown


## Plan

- 2026-12-17 11:02+00:00: started by the board: arch/bli-175755-analyst
- 2026-12-17 19:02+0800: analysed: [docs/analyses/175755-design-rounds-per-item.md](analyses/175755-design-rounds-per-item.md). Rounds are countable from moves.jsonl today (1.8 design starts per item, 300 of 443 items sent back); build a read-only `queues.py rounds`, tokens as a second step. Not crossing.
- 2026-12-17 11:02+00:00: arch/bli-175755-analyst: analysis written: rounds countable from moves.jsonl; add read-only queues.py rounds
- 2026-12-17 11:02+00:00: started by the board: arch/bli-175755-analysis-reviewer
- 2026-12-17 14:13+00:00: arch/bli-175755-analysis-reviewer: for the designer: fix the figures (F1), build on Move.is_back not a new definition and count the 94 straight-to-design-doing send-backs (F2), weigh measures first (F3), decide how rounds is reached (F4), see [the review](../reviews/2026-12-17-175755-analysis-review.md); re-review, full read: the definition is new text
- 2026-12-17 14:13+00:00: arch/bli-175755-analysis-reviewer: analysis passed: outcome right; designer fixes figures, builds on Move.is_back, weighs measures (review 2026-12-17-175755-analysis-review.md)
- 2026-12-17 14:15+00:00: started by the board: arch/bli-175755-designer
- 2026-12-17 14:16+00:00: arch/bli-175755-designer: design written: [docs/designs/2026-12-17-175755-design-rounds-per-item-design.md](../designs/2026-12-17-175755-design-rounds-per-item-design.md); new read-only queues.py rounds on Move.is_back, tokens as step 2, not crossing; author cogency pass done
- 2026-12-17 14:16+00:00: arch/bli-175755-designer: design written: new read-only queues.py rounds on Move.is_back, tokens as step 2, not crossing
- 2026-12-17 14:17+00:00: started by the board: arch/bli-175755-design-reviewer
- 2026-12-17 14:20+00:00: arch/bli-175755-design-reviewer: design review: [review](../reviews/2026-12-17-175755-design-review.md); B1 step 2 copies 175746's token_report and contradicts 190138's line 69, B2 one round definition (68 items differ, 33 moves back from code), B3 count split parents up to their split (101 have design moves); N1-N5; re-review reads B1-B3 in full; review: fixes asked
- 2026-12-17 14:20+00:00: arch/bli-175755-design-reviewer: fixes asked: B1 reuse 175746 token_report, reconcile with 190138; B2 one round definition; B3 count split parents; review 2026-12-17-175755-design-review.md
- 2026-12-17 14:20+00:00: started by the board: arch/bli-175755-designer was there already
- 2026-12-17 14:32+00:00: arch/bli-175755-designer: design revised for the review (B1 to B3, N1 to N5): no new command, rounds are a --rounds view of 175746's token_report.py on a pure queue_rounds.py; one round definition; split parents counted to their split; step 2 waits for 175746's merge. Re-review reads B1 to B3 in full
- 2026-12-17 14:32+00:00: arch/bli-175755-designer: design revised: rounds as a --rounds view of token_report on queue_rounds.py; one round definition
- 2026-12-17 14:32+00:00: started by the board: arch/bli-175755-design-reviewer was there already
- 2026-12-17 14:34+00:00: arch/bli-175755-design-reviewer: design re-review: [review](../reviews/2026-12-17-175755-design-review.md), Re-review; B1-B3 and N1-N5 closed; for the engineer: R1 priority is the human's (never move 175746 up yourself), R2 children from Queues.children(), R3 shared ids as 175746 does, R4 stage order from Move.is_back's, R5 name the design agents in token-report.md, R6 see 175751; re-review, focused was not enough (full read: the diff rewrote the document); review: passed
- 2026-12-17 14:34+00:00: arch/bli-175755-design-reviewer: design re-review passed: B1-B3 closed; small notes R1-R6 for the engineer in the review and Plan
- 2026-12-17 14:42+00:00: Order (coord-design): step 2 (tokens per round) waits until 175746 merges; step 1 can go first.
- 2026-12-17 21:57+00:00: started by the board: arch/bli-175755-engineer
- 2026-12-17 21:58+00:00: arch/bli-175755-engineer: step 1 written: docs/queue_rounds.py and tests, untested; step 2 (--rounds view) waits for 175746's merge
- 2026-12-17 21:59+00:00: started by the board: arch/bli-175755-code-reviewer
- 2026-12-17 22:00+00:00: arch/bli-175755-code-reviewer: step 1 matches design; C1 children() misses closed children (285 of 530), C2-C5 small; step 2 not written (waits for 175746); review 2026-12-18-175755-code-review.md
- 2026-12-17 22:08+00:00: started by the board: arch/bli-175755-engineer was there already
- 2026-12-17 22:08+00:00: arch/bli-175755-engineer: review C1-C5 fixed, untested (commit 2672619f9); edits queues.py (all_children); step 2 still waits for 175746
- 2026-12-17 22:08+00:00: started by the board: arch/bli-175755-code-reviewer was there already
- 2026-12-17 22:09+00:00: arch/bli-175755-code-reviewer: step 1 passed: C1-C5 closed in 2672619f9 (all_children keeps closed children); step 2 split to 220911; review 2026-12-18-175755-code-review.md
- 2026-12-18 21:14+00:00: Python only, no build; to the tester
