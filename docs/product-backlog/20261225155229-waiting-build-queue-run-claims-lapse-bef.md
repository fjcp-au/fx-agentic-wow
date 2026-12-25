---
created: 2026-12-22 07:06:15+00:00
status: doing
priority: medium
tags: [imp, crossing, code-todo, app-neither]
---

# Waiting build-queue run claims lapse before they get a slot (36 a week) (ways-of-working part)

- **This item:** the part of arch item 070615 whose files moved to fx-agentic-wow
- **How it was split** (005139 list): build-queue and its skill moved; isos docs stayed
- **The original text follows unchanged;** the harness part stays in arch

## Plan

- 2026-12-24: analysed: docs/analyses/070615-waiting-run-claims-lapse.md (a waiting run is killed at its wrapper's 30-minute timeout and its claim lapses; two smaller causes)
- 2026-12-23 14:49+00:00: arch/bli-070615-analyst: analysing
- 2026-12-23 14:52+00:00: arch/bli-070615-analyst: analysis done: docs/analyses/070615-waiting-run-claims-lapse.md
- 2026-12-23 15:24+00:00: arch/bli-070615-analysis-reviewer: reviewing the analysis
- 2026-12-23 15:30+00:00: arch/bli-070615-analysis-reviewer: send back: counts by cause wrong; timeout also in isos xcode-test.py:33; tags miss arch and isos; cause 2 already fixed by 092138; see docs/reviews/2026-12-24-070615-analysis-review.md
- 2026-12-23 15:56+00:00: started by the board: arch/bli-070615-analyst was there already
- 2026-12-23 16:53+00:00: fill: nobody on it: bli-070615-analyst has had no session for 56 minutes
- 2026-12-23 17:08+00:00: started by the board: arch/bli-070615-analyst was there already
- 2026-12-23 17:19+00:00: arch/bli-070615-analyst: analysis fixed after review: counts, two wrappers, cause 2 already fixed, crossing
- 2026-12-23 17:44+00:00: analysis re-review: send back, small count fixes (docs/reviews/2026-12-24-070615-analysis-re-review.md)
- 2026-12-23 17:47+00:00: started by the board: arch/bli-070615-analyst was there already
- 2026-12-23 17:47+00:00: arch/bli-070615-analyst: xcode-test counts fixed (40 + 4, 33 isos + 7 arch)
- 2026-12-23 17:50+00:00: arch/bli-070615-analysis-reviewer: re-review after the analyst's fixes to counts and line numbers
- 2026-12-23 17:51+00:00: arch/bli-070615-analysis-reviewer: analysis re-review passed (e2e930a13): counts sum to 63, line numbers fixed; design note: grace-period key needs build-queue Controls
- 2026-12-23 18:02+00:00: started by the board: arch/bli-070615-designer
- 2026-12-23 18:03+00:00: arch/bli-070615-designer: design: docs/designs/2026-12-24-070615-waiting-run-keeps-its-place-design.md (a run waits 5 min then hands back; a waiting run claim outlives its process as the agent's hand claim; misk + arch skill; isos tag dropped, no isos change)
- 2026-12-23 18:03+00:00: arch/bli-070615-designer: design done: docs/designs/2026-12-24-070615-waiting-run-keeps-its-place-design.md (misk build-queue + arch skill; isos dropped)
- 2026-12-23 19:34+00:00: started by the board: arch/bli-070615-design-reviewer
- 2026-12-23 19:36+00:00: arch/bli-070615-design-reviewer: design review: fixes asked: takeover only for agent_run claims (rules :146); atomic hand-back under lock; 3 minor; docs/reviews/2026-12-24-070615-design-review.md; review: fixes asked
- 2026-12-23 19:37+00:00: started by the board: arch/bli-070615-designer was there already
- 2026-12-23 19:38+00:00: arch/bli-070615-designer: design review fixes made: takeover only for run claims, hand-back under the lock, minor text (98464d909)
- 2026-12-23 19:44+00:00: started by the board: arch/bli-070615-design-reviewer was there already
- 2026-12-23 19:44+00:00: arch/bli-070615-design-reviewer: design re-review of 98464d909: all 5 findings fixed (docs/reviews/2026-12-24-070615-design-review.md); crossing: goes to review-arch; review: passed
- 2026-12-23 19:46+00:00: started by the board: arch/bli-070615-arch-reviewer
- 2026-12-23 19:47+00:00: arch/bli-070615-arch-reviewer: arch review: send back: isos docs say xcode-test never exits 75 (technical-design.md:837,841; .microspace/AGENTS.md:40); add isos docs step, keep isos tag; docs/reviews/2026-12-24-070615-arch-review.md
- 2026-12-23 19:49+00:00: isos tag restored: arch review asks a docs-only isos step (design step 7)
- 2026-12-23 19:50+00:00: arch/bli-070615-designer: fixing the arch review's findings
- 2026-12-23 19:51+00:00: arch/bli-070615-designer: arch review fixes: isos docs-only step 7, isos tag back, exit 75 matches macs WAITING_EXIT (20250d84e)
- 2026-12-23 19:52+00:00: started by the board: arch/bli-070615-design-reviewer was there already
- 2026-12-23 19:55+00:00: arch/bli-070615-design-reviewer: design re-review of 20250d84e: both arch review findings fixed (isos docs step 7, 75 matches macs) (docs/reviews/2026-12-24-070615-design-review.md); crossing: goes to review-arch; review: passed
- 2026-12-23 19:55+00:00: arch/bli-070615-design-reviewer: design re-review of 20250d84e passed: isos docs step 7 and exit 75 match macs; crossing, so review-arch again
- 2026-12-23 19:56+00:00: started by the board: arch/bli-070615-arch-reviewer was there already
- 2026-12-23 19:57+00:00: arch/bli-070615-arch-reviewer: arch re-review of 20250d84e passed: isos docs step 7 and exit 75 matching macs close both findings (docs/reviews/2026-12-24-070615-arch-review.md)
- Child (misk): [195917](20261223195917-waiting-build-queue-run-claims.md)
- Child (arch): [195918](20261223195918-waiting-build-queue-run-claims.md)
- Child (isos): [195919](20261223195919-waiting-build-queue-run-claims.md)

- Split: the harness part is arch item 070615
