---
created: 2026-12-17 06:19:43+00:00
status: doing
priority: low
tags: [bug, crossing, code-todo, by-hand]
---

# moves.jsonl holds wrong lines from the 14:09-14:11 stash loss (bogus fills and moves), which the measures and the independence check read (ways-of-working part)

- **This item:** the part of arch item 061943 whose files moved to fx-agentic-wow
- **How it was split** (005139 list): code and docs moved; the data file and the correction to arch's own moves log stay
- **The original text follows unchanged;** the harness part stays in arch

## What happened

- On 2026-12-17 between 14:08 and 06:11 UTC, coord-code's stashes on arch main (061434) hid item stage tags while agents kept writing.
- The board and agents then logged moves made from stale tags. Examples (coord-analysis, 061434's analysis):
  - fills that started the reviewers of 112024 and 010618 again
  - a restart of 043051
  - 164859 and 164832 moved from code-todo to code-doing at 14:11:19, under the 010618 reviewer's name
  - a review-arch pass for 050335 (coord-code)
- About 42 real lines also dropped out, such as the board's 14:10 start of 053702.
- The item tags were put right by hand (coord-code; lead-arch in d8d742da5). The log was not.
- The flow measures (`queue_measures.py`) and the independence check (`doers`) read `moves.jsonl`. So a wrong line can skew a measure, or refuse a later reviewer.


## Change

- The analysis lists the wrong and the missing lines from 14:08 to 14:12.
  - Use `git show 'stash@{N}:docs/queues/moves.jsonl'` (the stashes `tmp2` to `tmp12` are kept) and the item files' Plan lines.
- It proposes how to correct them while keeping the log append-only. For example, correction lines that the measures and `doers` honour, rather than editing past lines.
- Hand edits to `moves.jsonl` wait for that proposal.


## Done when

- Nothing that reads `moves.jsonl` counts the 14:09-14:11 lines that were wrong, and the missing moves are recorded.


## Plan

- 2026-12-17 06:20+00:00: started by the board: arch/bli-061943-investigator
- 2026-12-17 06:27+00:00: analysis: [061943-moves-log-stash-lines.md](../analyses/061943-moves-log-stash-lines.md): 26 wrong lines (10 sweeps, 10 fills, 6 others) and 2 missing (053359's review pass); proposed fix is void lines honoured by `Moves._parse`, plus a time sort, in arch and misk's copy (crossing)
- 2026-12-17 06:24+00:00: arch/bli-061943-investigator: analysis: 26 wrong lines, 2 missing; append-only void lines honoured by Moves._parse (arch + misk copy)
- 2026-12-17 06:25+00:00: arch/bli-061943-analysis-reviewer: analysis review started
- 2026-12-17 06:30+00:00: arch/bli-061943-analysis-reviewer: sent back: misses 6 later 034409/041921 lines and the 14:13 repeat passes; 053359 force clash; add crossing misk tags; misk install; see docs/reviews/2026-12-17-061943-analysis-review.md
- 2026-12-17 06:30+00:00: started by the board: arch/bli-061943-investigator was there already
- 2026-12-17 06:33+00:00: arch/bli-061943-investigator: analysis revised for F1-F7, N1-N9: 36 wrong lines, 2 missing, void lines via a queues command, misk copy and install, crossing misk tags
- 2026-12-17 06:32+00:00: arch/bli-061943-investigator: analysis revised for F1-F7 and N1-N9; 36 wrong lines, 2 missing, void lines via queues command, misk copy and install
- 2026-12-17 06:33+00:00: arch/bli-061943-analysis-reviewer: re-review of revised analysis (b5225ea16)
- 2026-12-17 06:34+00:00: arch/bli-061943-analysis-reviewer: re-review passed: F1-F7 fixed; small points R1-R5 for design (docs/reviews/2026-12-17-061943-analysis-review.md, "Re-review")
- 2026-12-17 06:34+00:00: started by the board: arch/bli-061943-designer
- 2026-12-17 06:39+00:00: design: [2026-12-17-061943-moves-log-stash-lines-design.md](../designs/2026-12-17-061943-moves-log-stash-lines-design.md): retract and restore lines honoured by Moves._parse (time-sorted), queues.py amend FILE with the 36 retracts and 2 restores, run after the arch merge; misk ports Move/Moves; tagged by-hand: coord-code splits arch then misk; no Y/N
- 2026-12-17 06:39+00:00: arch/bli-061943-designer: design docs/designs/2026-12-17-061943-moves-log-stash-lines-design.md: retract/restore lines via queues.py amend, Moves._parse honours them; misk port; by-hand split
- 2026-12-17 06:39+00:00: started by the board: arch/bli-061943-design-reviewer
- 2026-12-17 06:42+00:00: arch/bli-061943-design-reviewer: design review: B1 time sort breaks tests timed "t" (11 in arch and misk test_queues.py), B2 name the arch child's engineer as amend's runner; N1-N5 small; see docs/reviews/2026-12-17-061943-design-review.md; review: fixes asked
- 2026-12-17 06:42+00:00: arch/bli-061943-design-reviewer: design review: fixes asked: B1 sort vs "t"-timed tests, B2 name amend's runner; docs/reviews/2026-12-17-061943-design-review.md
- 2026-12-17 06:42+00:00: forced: the human 07:33: back to its designer, in doing while it works (coord-design)
- 2026-12-17 06:44+00:00: arch/bli-061943-designer: design revised for the design review's B1, B2 and N1-N5 (8d408c206)
- 2026-12-17 06:44+00:00: forced: the human 07:33: back to its reviewer, in doing while it works (coord-design)
- 2026-12-17 06:45+00:00: arch/bli-061943-design-reviewer: design re-review: B1, B2, N1-N5 fixed (8d408c206); see docs/reviews/2026-12-17-061943-design-review.md, Re-review; review: passed
- 2026-12-17 06:45+00:00: arch/bli-061943-design-reviewer: design re-review passed at 8d408c206: B1, B2, N1-N5 fixed; crossing, so review-arch next
- 2026-12-17 06:46+00:00: forced: the human 07:33: in doing while its agent works; started by coord-design
- 2026-12-17 06:48+00:00: arch/bli-061943-arch-reviewer: arch review passed at 8d408c206: layering and philosophy hold across arch and misk; small notes N1-N3 for the engineers; docs/reviews/2026-12-17-061943-arch-review.md; review: passed
- 2026-12-17 06:48+00:00: arch/bli-061943-arch-reviewer: arch review passed at 8d408c206: layering and philosophy hold; notes N1-N3; docs/reviews/2026-12-17-061943-arch-review.md
- 2026-12-22 00:32+00:00: the human 00:24 UTC (flow-lead): lowered to low from the medium review

- Split: the harness part is arch item 061943
