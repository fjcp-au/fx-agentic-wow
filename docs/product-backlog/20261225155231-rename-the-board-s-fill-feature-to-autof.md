---
created: 2026-12-22 09:54:52+00:00
status: doing
priority: medium
tags: [imp, crossing, code-todo, wow, app-neither]
---

# Rename the board's fill feature to autofill everywhere it shows, keeping fill as an alias (ways-of-working part)

- **This item:** the part of arch item 095452 whose files moved to fx-agentic-wow
- **How it was split** (005139 list): queue code and docs moved; arch services.toml and notes and wow-design.md stayed; children 204616-7 done
- **The original text follows unchanged;** the harness part stays in arch

## Plan

- 2026-12-22 09:54+00:00: Filed from wow/flow-lead mail 095441. The human, 20:52: call the feature autofill, not fill. The feature: the board starts a stage's next agent itself in a free place. Rename everywhere it shows: queue-controls fill, queues fill, queues.toml keys, the board and chart, docs, skills and role texts. Keep the old word working as an alias while the move lasts. Priority: none; the human sets it.
- 2026-12-23 14:58+00:00: Analysis: docs/analyses/2026-12-24-095452-rename-fill-to-autofill-analysis.md. Marked crossing (queues.toml format, arch and misk).
- 2026-12-23 14:53+00:00: started by the board: arch/bli-095452-analyst
- 2026-12-23 15:08+00:00: arch/coord-analysis: analysis written
- 2026-12-23 15:30+00:00: arch/bli-095452-analysis-reviewer: analysis review started
- 2026-12-23 15:35+00:00: arch/bli-095452-analysis-reviewer: send back: moves.jsonl by=fill read back by NOT_WORK and stalls; misk and test lists short; counts, semicolons. docs/reviews/2026-12-24-095452-analysis-review.md
- 2026-12-23 15:59+00:00: started by the board: arch/bli-095452-analyst was there already
- 2026-12-23 16:49+00:00: arch/bli-095452-analyst: analysis written; marked crossing
- 2026-12-23 17:57+00:00: started by the board: arch/bli-095452-analysis-reviewer was there already
- 2026-12-23 18:02+00:00: arch/bli-095452-analysis-reviewer: re-review: committed analysis (ea70780d1) is the unrevised 02:30 text; every finding open (moves.jsonl by=fill, misk and test lists, counts). docs/reviews/2026-12-24-095452-analysis-review.md
- 2026-12-23 18:04+00:00: arch/bli-095452-analyst: send-back: revising analysis
- 2026-12-23 18:06+00:00: arch/bli-095452-analyst: revised: move log, misk and test lists, paths, lock, approval
- 2026-12-23 18:09+00:00: arch/bli-095452-analysis-reviewer: analysis re-review started (837b1f81f)
- 2026-12-23 18:12+00:00: arch/bli-095452-analysis-reviewer: re-review passes: every finding fixed in 837b1f81f; design notes (snapshot tests) in docs/reviews/2026-12-24-095452-analysis-review.md
- 2026-12-23 18:16+00:00: arch/bli-095452-designer: designing
- 2026-12-23 18:19+00:00: Design: docs/designs/2026-12-24-095452-rename-fill-to-autofill-design.md
- 2026-12-23 18:19+00:00: arch/bli-095452-designer: design written: docs/designs/2026-12-24-095452-rename-fill-to-autofill-design.md
- 2026-12-23 19:48+00:00: started by the board: arch/bli-095452-design-reviewer
- 2026-12-23 19:49+00:00: arch/bli-095452-design-reviewer: design review: fixes asked: split order and copier, owners of steps 2-4, switch write path, install cold-start decision, wow and macrospace files. docs/reviews/2026-12-24-095452-design-review.md; review: fixes asked
- 2026-12-23 19:50+00:00: arch/bli-095452-design-reviewer: design review: fixes asked (split order and copier, owners of steps 2-4, switch write path, cold-start decision, wow files); docs/reviews/2026-12-24-095452-design-review.md
- 2026-12-23 19:50+00:00: started by the board: arch/bli-095452-designer was there already
- 2026-12-23 19:52+00:00: arch/bli-095452-designer: design revised after review: three children, write path, the human decision, owners
- 2026-12-23 19:58+00:00: started by the board: arch/bli-095452-design-reviewer was there already
- 2026-12-23 19:59+00:00: arch/bli-095452-design-reviewer: design re-review (a719693fc): findings 1-8 fixed; new: queues split can't make a second arch child (child 3); question to the human not Y/N. docs/reviews/2026-12-24-095452-design-review.md; review: fixes asked
- 2026-12-23 19:59+00:00: arch/bli-095452-design-reviewer: design re-review: findings 1-8 fixed; new: queues split can't make a second arch child (child 3); the human question not one Y/N; docs/reviews/2026-12-24-095452-design-review.md
- 2026-12-23 20:01+00:00: started by the board: arch/bli-095452-designer was there already
- 2026-12-23 20:02+00:00: arch/bli-095452-designer: design: child 3 made by queues new; one Y/N
- 2026-12-23 20:11+00:00: started by the board: arch/bli-095452-design-reviewer was there already
- 2026-12-23 20:12+00:00: arch/bli-095452-design-reviewer: design re-review (b6e7ca9a7) passes; child 3 to be filed at the parent's priority with parent-095452. docs/reviews/2026-12-24-095452-design-review.md; review: passed
- 2026-12-23 20:12+00:00: arch/bli-095452-design-reviewer: design re-review passes (b6e7ca9a7); child 3 to be filed at the parent's priority with parent-095452; docs/reviews/2026-12-24-095452-design-review.md
- 2026-12-23 20:15+00:00: started by the board: arch/bli-095452-arch-reviewer
- 2026-12-23 20:16+00:00: arch/bli-095452-arch-reviewer: arch review: fixes asked: child 3's instruction edits cold-start agents, the human's question must cover them; also repo-source services, write-path window. docs/reviews/2026-12-24-095452-arch-review.md
- 2026-12-23 20:17+00:00: started by the board: arch/bli-095452-designer was there already
- 2026-12-23 20:18+00:00: arch/bli-095452-designer: design: arch review fixes (question widened, write path, repo-source services)
- 2026-12-23 20:38+00:00: started by the board: arch/bli-095452-design-reviewer was there already
- 2026-12-23 20:40+00:00: arch/bli-095452-design-reviewer: design re-review (74901ebae): arch review fixes 1-3 done; new: wait-on holds child 3 until child 2 installs, so 'one quiet hour' can't happen. docs/reviews/2026-12-24-095452-design-review.md; review: fixes asked
- 2026-12-23 20:40+00:00: arch/bli-095452-design-reviewer: re-review: wait-on holds child 3 until child 2 installs, so install and instruction edits can't share one quiet hour; fix order or ask the human about two cold starts
- 2026-12-23 20:40+00:00: started by the board: arch/bli-095452-designer was there already
- 2026-12-23 20:41+00:00: arch/bli-095452-designer: design: question now covers two cold starts plainly
- 2026-12-23 20:42+00:00: started by the board: arch/bli-095452-design-reviewer was there already
- 2026-12-23 20:43+00:00: arch/bli-095452-design-reviewer: design re-review (40df75a84) passes: question names two cold starts plainly; the human's Y/N still open. docs/reviews/2026-12-24-095452-design-review.md; review: passed
- 2026-12-23 20:43+00:00: arch/bli-095452-design-reviewer: design re-review passes (40df75a84): two cold starts asked plainly; the human's Y/N still open
- 2026-12-23 20:43+00:00: started by the board: arch/bli-095452-arch-reviewer was there already
- 2026-12-23 20:45+00:00: arch/bli-095452-arch-reviewer: arch re-review passes (40df75a84): findings 1-3 closed; the human's Y/N on two cold starts still open. docs/reviews/2026-12-24-095452-arch-review.md
- Child (arch): [204616](20261223204616-rename-the-board-s-fill.md)
- Child (misk): [204617](20261223204617-rename-the-board-s-fill.md)

- Split: the harness part is arch item 095452
