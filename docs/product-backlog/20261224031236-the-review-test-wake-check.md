---
created: 2026-12-24 03:12:36+00:00
status: todo
priority: medium
tags: [imp, arch, app-neither]
---

# The review-test wake check counts items the arch test reviewer can't claim


## Plan

- 2026-12-24 03:12+00:00: Suggested priority: low, because it costs tokens and blocks nothing. review-test-wake-check (every 2 minutes) wakes arch test reviewers for macs-only items (202904 at 11:49, 020349 at 14:11). stage-move next review-test-doing then says nothing to claim, so each wake is wasted. It should count only what next would claim for that reviewer's repo tag. Source: arch/test-reviewer-3. Its next output also lists 20 arch engineer worktrees with only deletions (a cut-off removal), which keep their items from archiving; check that in the same item.
