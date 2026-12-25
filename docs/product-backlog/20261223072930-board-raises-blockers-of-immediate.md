---
created: 2026-12-23 07:29:30+00:00
status: doing
priority: medium
tags: [imp, crossing, arch, misk, code-todo, app-neither]
---

# The board raises a blocker of an immediate item to immediate, and drops it back when the immediate item ends


## Plan

- 2026-12-23 07:29+00:00: From wow/flow-lead, 2026-12-23 07:29 UTC, the human's yes (07:28 UTC), 'later' after the instruction edit: the board raises a blocker of an immediate item to immediate by itself (a part of it, or the target of a wait-on), records its old priority, and puts it back when the immediate item ends. Suggested priority: none (the human's call). Related: the rule itself goes to Tech Lead as an instruction edit, not here.
- 2026-12-23 15:28+00:00: priority medium (no-priority review, the human 01:37): the human said yes but 'later'; the instruction rule covers it by hand meanwhile
- 2026-12-23 15:55+00:00: analysis: docs/analyses/2026-12-24-072930-board-raises-blockers-of-immediate-analysis.md
- 2026-12-23 15:56+00:00: arch/bli-072930-analyst: board's start was not recorded; analysis already written
- 2026-12-23 15:57+00:00: arch/bli-072930-analyst: analysis written: docs/analyses/2026-12-24-072930-board-raises-blockers-of-immediate-analysis.md
- 2026-12-23 16:44+00:00: review failed: see docs/reviews/2026-12-24-072930-analysis-review.md
- 2026-12-23 17:07+00:00: arch/bli-072930-analyst: fixing review findings
- 2026-12-23 17:08+00:00: analysis fixed for the review's six findings; now crossing (misk's priority)
- 2026-12-23 17:08+00:00: arch/bli-072930-analyst: analysis fixed for the six review findings; now crossing, misk tag added
- 2026-12-23 17:29+00:00: analysis re-review passed (a5ea3a776)
- 2026-12-23 17:59+00:00: started by the board: arch/bli-072930-designer was there already
- 2026-12-23 18:01+00:00: design: docs/designs/2026-12-24-072930-board-raises-blockers-of-immediate-design.md
- 2026-12-23 18:02+00:00: arch/bli-072930-designer: design written: docs/designs/2026-12-24-072930-board-raises-blockers-of-immediate-design.md (c42d17a90)
- 2026-12-23 20:49+00:00: started by the board: arch/bli-072930-design-reviewer
- 2026-12-23 20:49+00:00: arch/bli-072930-design-reviewer: design review of c42d17a90: B1 the human's lower is re-raised by the next sweep; B2 rollout tags hand raises without a wait-on link, so they drop back; 3 minor; see docs/reviews/2026-12-24-072930-design-review.md; review: fixes asked
- 2026-12-23 20:49+00:00: arch/bli-072930-design-reviewer: design review: fixes asked (2 blocking, 3 minor), docs/reviews/2026-12-24-072930-design-review.md
- 2026-12-23 20:50+00:00: started by the board: arch/bli-072930-designer was there already
- 2026-12-23 20:51+00:00: arch/bli-072930-designer: design revised for the review's B1, B2 and M1-M3: a lower of a reached blocker is refused; rollout links hand raises with wait-on
- 2026-12-23 20:52+00:00: arch/bli-072930-designer: design revised for the review (f6457b4e7): lower of a reached blocker refused; rollout links hand raises with wait-on; M1-M3 fixed
- 2026-12-23 22:01+00:00: started by the board: arch/bli-072930-design-reviewer was there already
- 2026-12-23 22:02+00:00: arch/bli-072930-design-reviewer: re-review of f6457b4e7: B1, B2, M1-M3 fixed; M4 for the engineer at rollout: wait-on holds the root (094509 is in test-doing), check before linking (docs/reviews/2026-12-24-072930-design-review.md); crossing, so next is review-arch; review: passed
- 2026-12-23 22:02+00:00: arch/bli-072930-design-reviewer: re-review of f6457b4e7 passed: all five findings fixed; one rollout note for the engineer (wait-on holds the root); crossing, so next is review-arch
- 2026-12-23 22:04+00:00: started by the board: arch/bli-072930-arch-reviewer
- 2026-12-23 22:05+00:00: arch/bli-072930-arch-reviewer: for the code engineer (from the arch review, no new round): N1 at rollout, wait-on refuses a split parent as the waiter (queues.py:1716), so link the child that waits; N2 a raised item gains immediate's stage-skip exemption (queues.py:2472): add a test that it ends at drop back
- 2026-12-23 22:05+00:00: arch/bli-072930-arch-reviewer: arch review passed: layering and arch/misk agreement hold; two minor notes for the code engineer (N1, N2 in the Plan); docs/reviews/2026-12-24-072930-arch-review.md
- Child (arch): [220708](20261223220708-the-board-raises-a-blocker.md)
- Child (misk): [220709](20261223220709-the-board-raises-a-blocker.md)
- 2026-12-24 04:10+00:00: the human, 2026-12-24 04:09+00:00 (via Flow Lead): only the minimum needed to unblock becomes immediate; anything beyond it goes into a separate item at a lower priority. So the board raises only the blocker itself (the item it waits on, or the part split off to unblock), never a wider fix or clean-up found along the way. Rule in macrospace AGENTS.md, 'Whatever blocks an immediate item is immediate too'.
