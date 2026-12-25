---
created: 2026-11-28 20:50:00+00:00
status: doing
priority: low
tags: [bug, crossing, code-todo]
---

# maha: big review's minor findings (root lock race, meta TOCTOU, pacing by name, start cap) (ways-of-working part)

- **This item:** the part of arch item 205000 whose files moved to fx-agentic-wow
- **How it was split** (005139 list): Harness Rust stays; the queue code, its README and the moved part (130-242) of `fx-agents-start` moved
- **The original text follows unchanged;** the harness part stays in arch

## Plan

- Found by maha/reviewer-3 in the big review (203937), main @ 08868d8: details, file:line and fix in docs/investigations/2026-11-29-maha-big-review.md
- 2026-12-15 22:08+00:00: arch/bli-205000-analyst: analysis started
- 2026-12-15 22:09+00:00: arch/bli-205000-analyst: analysis written in docs/analyses/205000-maha-big-review-minors.md; all four findings still hold on maha main 01959c3
- 2026-12-15 22:16+00:00: arch/bli-205000-analysis-reviewer: send-back: crossing wrong (ISSUE-007 caps touch mitp miha mito scki misk arch), meta lock touches miha; see docs/reviews/2026-12-16-205000-analysis-review.md
- 2026-12-15 22:16+00:00: arch/bli-205000-analyst: fixing review findings
- 2026-12-15 23:16+00:00: arch/bli-205000-analyst: analysis fixed after review: crossing, repo tags, edge cases, parked questions
- 2026-12-15 23:43+00:00: arch/bli-205000-analysis-reviewer: re-review send-back: Q3 not for the human, per-starter counting needs a choice (arch tag?), StartRefusal at agents.rs:164; see docs/reviews/2026-12-16-205000-analysis-review.md
- 2026-12-16 00:55+00:00: arch/bli-205000-analyst: fixing round 3
- 2026-12-16 01:16+00:00: arch/bli-205000-analyst: round 3 fixes: Q3 removed, queue tool one starter, refs corrected
- 2026-12-16 01:37+00:00: Analysis passed review (9af44cd26), crossing (maha, miha). Parked for the human: Q1 default N (analyst recommends Y), Q2 N, Q3 removed (split is coordinator's call). Designer notes: ISSUE-008 is in no backlog item (line 9). Design needs a bli-205000-arch-reviewer after it.
- 2026-12-17 00:25+00:00: arch/bli-205000-designer: design started
- 2026-12-17 00:27+00:00: arch/bli-205000-designer: design written: docs/designs/2026-12-17-205000-maha-big-review-minors-design.md (005 covered by 002102; no wire change, crossing may drop)
- 2026-12-17 00:29+00:00: arch/bli-205000-design-reviewer: design review started
- 2026-12-17 00:33+00:00: arch/bli-205000-design-reviewer: send-back: caps' defaults refuse today (180 active), 'other' strands queue items, Q2 dropped; crossing stays; see docs/reviews/2026-12-17-205000-design-review.md; review: fixes asked
- 2026-12-17 00:36+00:00: arch/bli-205000-designer: fixing design review findings
- 2026-12-17 00:38+00:00: arch/bli-205000-designer: design revised after review: start-capped reason, limits from live counts, config keys as Decision 2, crossing kept
- 2026-12-17 00:38+00:00: arch/bli-205000-design-reviewer: design re-review started
- 2026-12-17 00:41+00:00: arch/bli-205000-design-reviewer: re-review of 59cedba5f: B1-B3, S1-S6, N1 fixed; crossing stays; 3 builder notes (poll bound, pins, outage mail); review: passed
- 2026-12-17 00:42+00:00: forced: arch/bli-205000-arch-reviewer: forced past full code todo; the human 07:33: "Look let's get them through, as far as we can; the limits and thresholds are set deliberately"
- 2026-12-17 00:47+00:00: arch/bli-205000-arch-reviewer: arch review docs/reviews/2026-12-17-205000-arch-review.md: pass with builder notes A1-A4 (miha/mito arms go with the first pin move onto a tag holding start-capped; DirEntry.head; misk queue copy installed no later than maha's caps; old maha refuses unknown keys); review: passed
- 2026-12-17 00:47+00:00: arch/bli-205000-arch-reviewer: arch review passed with builder notes A1-A4: docs/reviews/2026-12-17-205000-arch-review.md
- 2026-12-17 10:44+00:00: arch/bli-175745-designer: 175745 moves mito's mitp pin to the next mitp minor; if 205000's StartRefusal::StartCapped is released first, 175745's mito step adds its arm in builtins/agents.rs refused, and 205000's mito step then has nothing to add (175745's design, mito Pin)

- Split: the harness part is arch item 205000
