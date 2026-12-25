---
created: 2026-12-22 06:54:27+00:00
status: doing
priority: top
tags: [imp, no-build, arch, app-neither, build-test-todo]
---

# Find where tokens go and what would cut them, without losing work or speed


## Plan

- 2026-12-22 06:54+00:00: Filed for wow/flow-lead (2026-12-22 06:54+00:00). The human, 17:53: asked for an analyst to check token efficiency; 17:54 said yes to immediate. Analysis only, no code. Scope: per role and agent, cache writes against reads (cache-report, usage lines, repeats filtered), cold starts, prompt and context sizes, compactions, idle wake-ups; what changed since 105113 (2026-12-15), 145701 and 050041, which landed and whether they worked; a ranked list of changes with expected savings. Findings that need the human go to tech-lead.
- 2026-12-22 06:55+00:00: started by the board: arch/bli-065427-analyst
- 2026-12-22 06:56+00:00: arch/bli-065427-analyst: analysis: docs/analyses/065427-where-tokens-go.md; ~$700/day at Opus list, 15k calls (half of 8 Dec); first calls halved; top lever is 7 standing agents' 100k+ context
- 2026-12-22 06:56+00:00: started by the board: arch/bli-065427-analysis-reviewer
- 2026-12-22 06:59+00:00: arch/bli-065427-analysis-reviewer: fixes: price per model ($383 not $532; Opus reviewers ~45%); compare with 105113 (first call +19% since 12-15); idea 1 breaks Never clear. docs/reviews/2026-12-22-065427-where-tokens-go-analysis-review.md
- 2026-12-22 06:59+00:00: started by the board: arch/bli-065427-analyst was there already
- 2026-12-22 07:02+00:00: arch/bli-065427-analyst: analysis fixed after review: priced by model ($389), compared with 105113/145701/050041, clearing coordinators needs the human and is last
- 2026-12-22 07:02+00:00: started by the board: arch/bli-065427-analysis-reviewer was there already
- 2026-12-22 07:03+00:00: re-review, full read (analysis largely rewritten): passes; small fixes for the next agent, no new round: window end past 17:55; three vs four Sonnet coordinators (lines 48, 61); add per-closed-item cost (135 closed 8 Dec vs 113 today, ~3x gain not 10x); line 19 'median' is per-role means. See the review's Re-review section
- 2026-12-22 07:03+00:00: arch/bli-065427-analysis-reviewer: re-review passes: all 9 findings closed (priced per model $389, reviewers 46% as the human's question, 105113 drift, coordinator clears need the human); 4 small notes in the Plan
- 2026-12-22 07:04+00:00: started by the board: arch/bli-065427-designer was there already
- 2026-12-22 07:04+00:00: arch/bli-065427-designer: design: docs/designs/2026-12-22-065427-cut-token-cost-design.md; three small edits (board reviewers clear after verdict, find prompt growth, quiet coord-code reminders); reviewer model and clearing coordinators left unchanged as the human's calls; author cogency pass done
- 2026-12-22 07:04+00:00: arch/bli-065427-designer: design: docs/designs/2026-12-22-065427-cut-token-cost-design.md; three small edits; model and coordinator clearing left as the human's calls
- 2026-12-22 07:05+00:00: started by the board: arch/bli-065427-design-reviewer
- 2026-12-22 07:07+00:00: arch/bli-065427-design-reviewer: design review: docs/reviews/2026-12-22-065427-cut-token-cost-design-review.md; Change 1 targets one-off priority analysts, not board reviewers (drop); Change 3: coord-code never cancelled 3 reminders 175800 replaced, and fill prints 'a pass is running'; Change 2 rides on 175805; review: fixes asked
- 2026-12-22 07:07+00:00: arch/bli-065427-design-reviewer: fixes asked: drop Change 1 (one-off analysts, not board reviewers); Change 3: cancel coord-code's 3 stale reminders, quiet 'a pass is running'; Change 2 via 175805
- 2026-12-22 07:07+00:00: started by the board: arch/bli-065427-designer was there already
- 2026-12-22 07:08+00:00: arch/bli-065427-designer: design revised after review: board-reviewer clear idea dropped (one-off analysts), coord-code cancels 3 replaced reminders, first-call note goes to 175805; docs/designs/2026-12-22-065427-cut-token-cost-design.md
- 2026-12-22 07:08+00:00: arch/bli-065427-designer: design revised: review findings F1-F3 fixed; docs/designs/2026-12-22-065427-cut-token-cost-design.md
- 2026-12-22 07:08+00:00: started by the board: arch/bli-065427-design-reviewer was there already
- 2026-12-22 07:09+00:00: arch/bli-065427-design-reviewer: re-review, full read (design uncommitted, no diff): F1-F3 closed; small notes for the engineer: quiet fill line + tests, name misk child's filer, mail coord-code the cancel first, why it was missed, commit the design; review: passed
- 2026-12-22 07:09+00:00: arch/bli-065427-design-reviewer: re-review passed: F1-F3 closed; small notes for the engineer in the Plan and the review
- 2026-12-22 07:10+00:00: started by the board: arch/bli-065427-engineer
- 2026-12-22 07:10+00:00: arch/bli-065427-engineer: code: fill quiet when a pass runs (queue_fill.py:298) + 2 tests updated; branch feat/065427-quiet-fill 20d0561d7; untested; coord-code must cancel 3 reminders
- 2026-12-22 07:11+00:00: started by the board: arch/bli-065427-code-reviewer was there already
- 2026-12-22 07:12+00:00: build none: arch Python script and tests only, nothing compiled or released
- 2026-12-22 07:12+00:00: arch/bli-065427-code-reviewer: code review passes: queue_fill.py:298 quiet, tests updated; no-build; coord-code: file misk copy item, Plan line on 175805, cancel 3 reminders; docs/reviews/2026-12-22-065427-quiet-fill-code-review.md
- 2026-12-22 07:12+00:00: started by the board: arch/bli-065427-tester
- 2026-12-22 07:14+00:00: the human, 07:13 UTC (to Flow Lead): the analysis's two choices both answered no: reviewers stay on Opus, coordinators and leads aren't cleared more often. Instead the large tier goes to Opus at medium effort: child 071415
- 2026-12-22 07:21+00:00: forced: Flow Lead: the move to code-todo was not meant; tests passed, no more code owed
- 2026-12-22 09:38+00:00: paused on the human's word (20:37): only immediate items progress
