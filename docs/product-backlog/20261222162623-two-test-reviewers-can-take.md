---
created: 2026-12-22 16:26:23+00:00
status: todo
priority: high
tags: [bug, arch]
---

# Two test reviewers can take the same review-test item, and a stale wake check leads to a wrong start


## Plan

- 2026-12-22 16:26+00:00: coord-macs, from test-reviewer-2 (113518, 2026-12-23 03:22): test-reviewer-1 and -2 both started one review-test item; the pass and the fail crossed, and a stale wake check led to a wrong start into code-doing. Also stage-move fail from an arch caller sends an item back from a stage the caller isn't reviewing. Change: stage-move start refuses an item not in the caller's stage, and a review takes the item for one reviewer only before either starts. Suggested priority: high, because it sent work backwards and nearly sent a release out under two opposite verdicts. App tag still to set: app-neither (arch tools).
- 2026-12-23 15:18+00:00: priority high (no-priority review, the human 01:37): two reviewers on one item sent work backwards and nearly released under opposite verdicts
