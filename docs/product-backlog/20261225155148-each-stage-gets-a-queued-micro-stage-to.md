---
created: 2026-12-23 09:01:24+00:00
status: doing
priority: top
tags: [enh, test-todo, parent-001609]
---

# Each stage gets a queued micro-stage: to do, queued, doing, done; the threshold gates to do → queued, and a send-back returns to queued (arch) (ways-of-working part)

- **This item:** the part of arch item 090124 whose files moved to fx-agentic-wow
- **How it was split** (005139 list): queue code and docs moved; arch's own AGENTS.md line and queue notes stayed (design 001609, "wow, docs and tests")
- **The original text follows unchanged;** the harness part stays in arch

## Plan

- Parent: [001609](20261223001609-stage-queued-micro-stage.md)
- Siblings: [090125](20261223090125-each-stage-gets-a-queued.md) (misk)
- The parent's design gives the merge order. Mail arch/coord-code before merging, or before a step that needs a sibling's code, if a sibling must merge first.
- Code reviewer: read the siblings' branches where the children meet (a wire type, a copied file, a call across repos), and raise a mismatch with arch/coord-code.
- 2026-12-23 09:07+00:00: started by the board: arch/bli-090124-engineer
- 2026-12-23 09:35+00:00: arch/bli-090124-engineer: code written (queued micro-stage, tests, docs); untested, existing tests need updating by the tester
- 2026-12-23 09:38+00:00: started by the board: arch/bli-090124-code-reviewer
- 2026-12-23 09:38+00:00: arch/bli-090124-code-reviewer: sent back: held-on-the human items rest in to do; hand move to -queued skips the line; promotions uncommitted; tests missing; see docs/reviews/2026-12-23-090124-code-review.md
- 2026-12-23 09:43+00:00: started by the board: arch/bli-090124-engineer was there already
- 2026-12-23 09:54+00:00: arch/bli-090124-engineer: round 2: all 8 findings addressed; old tests in test_queues updated by reading, the rest (fill, check, gate, measures, stalls) left for the tester's run
- 2026-12-23 10:00+00:00: started by the board: arch/bli-090124-code-reviewer was there already
- 2026-12-23 10:02+00:00: arch/bli-090124-code-reviewer: passed at 2f7f7bfee, all findings closed; build-test: old queue test fixtures that start from -todo will fail, send those back to the engineer as one list; see docs/reviews/2026-12-23-090124-code-review.md
- 2026-12-23 18:53+00:00: arch/bli-090124-engineer: build-test: running queue tests
- 2026-12-23 20:47+00:00: arch/bli-090124-engineer: Old queue tests moved to the queued stage; full suite shows only main's 34 failures (by name).
- 2026-12-23 20:48+00:00: coord-code: commit 49fd6f590 (Migration.status_for treats a queued item as not started) was added after code review; test-reviewer to check it in review-test
- 2026-12-23 20:49+00:00: started by the board: arch/bli-090124-tester
- 2026-12-23 23:16+00:00: fill: nobody on it: bli-090124-tester has had no session for 114 minutes

- Split: the harness part is arch item 090124
