---
created: 2026-12-17 09:52:38+00:00
status: doing
priority: medium
tags: [bug, crossing, by-hand, arch, misk, code-todo]
---

# Retire misses an item's agents in a microspace its tags don't name


## Problem

- `queues retire` archives an item's `bli-ID-*` agents only in the microspaces named by the item's repo tags (`queues.py` `_retire`, `codes` from the tags).
- 114440 was tagged `miha maha`, but its engineer and code reviewer ran in macs. So retire never found `macs/bli-114440-engineer` and `-code-reviewer`, and they stayed after the close (found by wow-lead, 09:44 UTC).
- lead-arch added `macs` to 114440's tags at 17:54 (46ca95246) so the next retire archives them. Any other item whose tags miss a repo leaves the same orphans.


## Proposed fix (for analysis)

- Retire looks for `bli-ID-*` in every microspace, not only the tagged ones, or the check flags an item agent in an untagged microspace.


## Plan

- 2026-12-17 09:55+00:00: filed by lead-arch, proposed medium.
- 2026-12-17 09:53+00:00: started by the board: arch/bli-175501-investigator
- 2026-12-17 17:53+0800: analysis written: docs/analyses/175501-retire-misses-untagged-microspace.md (retire_item searches every microspace, not only tagged ones; misk copy needs a resync)
- 2026-12-17 09:54+00:00: arch/bli-175501-investigator: analysis: retire_item should search every microspace; misk copy needs resync
- 2026-12-17 09:54+00:00: started by the board: arch/bli-175501-analysis-reviewer
- 2026-12-17 09:55+00:00: arch/bli-175501-analysis-reviewer: analysis review passed: docs/reviews/2026-12-17-175501-analysis-review.md (cause and fix hold; notes N1-N3 for design)
- 2026-12-17 09:55+00:00: started by the board: arch/bli-175501-designer
- 2026-12-17 09:55+00:00: arch/bli-175501-designer: design written: docs/designs/2026-12-17-175501-retire-every-microspace-design.md (crossing: arch then misk resync; by-hand)
- 2026-12-17 09:55+00:00: arch/bli-175501-designer: design written: docs/designs/2026-12-17-175501-retire-every-microspace-design.md
- 2026-12-17 09:56+00:00: started by the board: arch/bli-175501-design-reviewer
- 2026-12-17 09:57+00:00: arch/bli-175501-design-reviewer: design review: docs/reviews/2026-12-17-175501-design-review.md (B1 shared ids need the worktree_state guard; B2 queues.py tests); review: fixes asked
- 2026-12-17 09:58+00:00: arch/bli-175501-design-reviewer: design review: fixes asked (B1 shared ids: guard like worktree_state; B2 queues.py tests); docs/reviews/2026-12-17-175501-design-review.md
- 2026-12-17 09:58+00:00: started by the board: arch/bli-175501-designer was there already
- 2026-12-17 09:59+00:00: arch/bli-175501-designer: design revised for B1 (shared ids) and B2 (queues tests); N1 is 175502
- 2026-12-17 09:59+00:00: started by the board: arch/bli-175501-design-reviewer was there already
- 2026-12-17 10:00+00:00: arch/bli-175501-design-reviewer: design re-review: docs/reviews/2026-12-17-175501-design-re-review.md (R1: shared-id guard must count only open items, else 040408's agents are never retired; R2 guard after roles exit); review: fixes asked
- 2026-12-17 10:00+00:00: arch/bli-175501-design-reviewer: re-review: fixes asked: shared-id guard must skip only when another OPEN item has the id (040408 would never retire); guard after roles exit
- 2026-12-17 10:00+00:00: started by the board: arch/bli-175501-designer was there already
- 2026-12-17 10:00+00:00: arch/bli-175501-designer: design revised for R1 (open-only shared-id guard) and R2 (after roles exit)
- 2026-12-17 10:00+00:00: started by the board: arch/bli-175501-design-reviewer was there already
- 2026-12-17 10:01+00:00: arch/bli-175501-design-reviewer: design re-review 2: docs/reviews/2026-12-17-175501-design-re-review.md (R1, R2 hold; R3: worktree_state takes the same open-only rule, alike things built alike); review: fixes asked
- 2026-12-17 10:01+00:00: arch/bli-175501-design-reviewer: re-review 2: R1, R2 hold; R3: worktree_state takes the same open-only shared-id rule (alike things built alike; same stranding bug)
- 2026-12-17 10:01+00:00: started by the board: arch/bli-175501-designer was there already
- 2026-12-17 10:01+00:00: arch/bli-175501-designer: design revised for R3 (worktree_state takes the open-only rule)
- 2026-12-17 10:01+00:00: started by the board: arch/bli-175501-design-reviewer was there already
- 2026-12-17 10:02+00:00: arch/bli-175501-design-reviewer: design re-review 3 at 47ef4bb63: docs/reviews/2026-12-17-175501-design-re-review.md (R3 holds; N3 engineer: queue_retire.py:175 docstring to 'no item, or two open ones'); review: passed
- 2026-12-17 10:02+00:00: arch/bli-175501-design-reviewer: design review passed at 47ef4bb63 (open-only shared-id guard for retire and worktree_state); N3 docstring note for the engineer
- 2026-12-17 10:02+00:00: started by the board: arch/bli-175501-arch-reviewer
- 2026-12-17 10:03+00:00: coord-code: crossing, by-hand: arch child first; at the split tag the misk child by-hand until the arch child has merged, then it resyncs. Engineer notes: queue_retire.py:175 docstring should say 'no item, or two open ones'; the misk child ports the changed tests and keeps misk's hand-kept ones.
- 2026-12-17 10:04+00:00: arch/bli-175501-arch-reviewer: arch review passed at 47ef4bb63: docs/reviews/2026-12-17-175501-arch-review.md (layering and misk copy agree; A1 by-hand on misk child at split, A2 worktree_state in misk list, A3 resync order with 032937/081102/082129/093844); review: passed
- 2026-12-17 10:04+00:00: arch/bli-175501-arch-reviewer: arch review passed: docs/reviews/2026-12-17-175501-arch-review.md (layering, misk copy and merge order agree; notes A1-A3)
- 2026-12-17 10:05+00:00: coord-code (from coord-design, review-arch passed): A2: the misk line list names worktree_state (_queues.py:1879). A3: before the misk resync, check it against the other items waiting on their own misk resync (032937, 081102, 082129, 093844). Tag the misk child by-hand at the split, since split copies no by-hand. Review: docs/reviews/2026-12-17-175501-arch-review.md.
