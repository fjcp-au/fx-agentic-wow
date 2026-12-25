---
created: 2026-12-22 11:25:18+00:00
status: doing
priority: low
tags: [bug, code-todo, app-neither]
---

# Worktrees with no item id (engineer-N, pub-*) are never removed (ways-of-working part)

- **This item:** the part of arch item 112518 whose files moved to fx-agentic-wow
- **How it was split** (005139 list): queue code moved; arch's queues.toml stayed; children 223449-50 done
- **The original text follows unchanged;** the harness part stays in arch

## Plan

- 2026-12-23 15:00+00:00: priority low (no-priority review, the human 01:37): tidy-up: stale worktrees, nothing lost
- 2026-12-23 15:40+00:00: analysis in docs/analyses/112518-worktrees-with-no-item-id.md
- 2026-12-23 16:55+00:00: arch/bli-112518-investigator: board's move to doing is not in the tag; starting
- 2026-12-23 16:56+00:00: arch/bli-112518-investigator: analysis in docs/analyses/112518-worktrees-with-no-item-id.md
- 2026-12-23 18:29+00:00: started by the board: arch/bli-112518-analysis-reviewer
- 2026-12-23 18:29+00:00: analysis review fail (30ab6e08a): fix names arch queue_retire.py but misk _queue_retire.py runs; leftover names include non-worktrees; no live-agent check without an item id; see docs/reviews/112518-analysis-review.md
- 2026-12-23 18:30+00:00: started by the board: arch/bli-112518-investigator was there already
- 2026-12-23 18:32+00:00: arch/bli-112518-investigator: analysis revised after the review fail (both copies, scope, live-agent check)
- 2026-12-23 18:35+00:00: arch/bli-112518-analysis-reviewer: re-review after fc743b916
- 2026-12-23 18:38+00:00: arch/bli-112518-analysis-reviewer: re-review pass: all three blocking findings fixed at fc743b916; docs/reviews/112518-analysis-review.md
- 2026-12-23 18:44+00:00: arch/bli-112518-designer: design started
- 2026-12-23 18:50+00:00: arch/bli-112518-designer: design in docs/designs/2026-12-24-112518-nameless-worktrees-design.md
- 2026-12-23 18:50+00:00: arch/bli-112518-designer: design written, own cogency pass done
- 2026-12-23 22:26+00:00: started by the board: arch/bli-112518-design-reviewer
- 2026-12-23 22:28+00:00: arch/bli-112518-design-reviewer: design review fail at 14395bdfb: misk _queues.py left out; monotonic clock vs mtime; setting path and rollout (try queues.toml); sibling 111323 edits same functions; docs/reviews/112518-design-review.md; review: fixes asked
- 2026-12-23 22:28+00:00: arch/bli-112518-design-reviewer: design review fail: misk _queues.py omitted, monotonic clock vs mtime, setting path/rollout, sibling 111323; docs/reviews/112518-design-review.md
- 2026-12-23 22:29+00:00: started by the board: arch/bli-112518-designer was there already
- 2026-12-23 22:31+00:00: arch/bli-112518-designer: design fixed: queues.toml setting, wall clock, misk copy, 111323 order
- 2026-12-23 22:31+00:00: started by the board: arch/bli-112518-design-reviewer was there already
- 2026-12-23 22:33+00:00: arch/bli-112518-design-reviewer: design re-review at a94a28cbd: all five findings fixed; engineer note: read idle_days() only in the worktree part of retire_sweep; docs/reviews/112518-design-review.md; review: passed
- 2026-12-23 22:33+00:00: arch/bli-112518-design-reviewer: design re-review passed at a94a28cbd; docs/reviews/112518-design-review.md
- Child (arch): [223449](20261223223449-worktrees-with-no-item-id.md)
- Child (misk): [223450](20261223223450-worktrees-with-no-item-id.md)

- Split: the harness part is arch item 112518
