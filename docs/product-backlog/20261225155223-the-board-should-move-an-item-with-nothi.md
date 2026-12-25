---
created: 2026-12-17 10:05:49+00:00
status: doing
priority: medium
tags: [enh, crossing, by-hand, code-todo]
---

# The board should move an item with nothing to release past publish and install by itself (ways-of-working part)

- **This item:** the part of arch item 175503 whose files moved to fx-agentic-wow
- **How it was split** (005139 list): parent of 175513 and 175514; all moved except arch's own `AGENTS.md` stage list
- **The original text follows unchanged;** the harness part stays in arch

## The human's words

- 2026-12-17 10:06+00:00, to wow-lead's "Should items with nothing to release skip publish and install? (Y/N)": "Y", as a general rule.


## The change

- An item with nothing to release skips publish and install, whatever their thresholds. Its code reviewer and coordinator confirm there is nothing to ship.
- Until this item is done, the coordinator moves such an item by hand: `queues.py move ID switch-over-todo --force` (coordinator role, "No hand move into install").
- This item makes the board do it: for example, a mark that the reviewer or coordinator sets, which the move code reads to pass over publish and install.
- The queue code is copied in misk's `local-reported-scripts/`, so the change crosses arch and misk.


## Plan

- 2026-12-17 10:08+00:00: filed by lead-arch at wow-lead's request, proposed medium. 055012 is the first case.
- 2026-12-17 10:06+00:00: started by the board: arch/bli-175503-analyst
- 2026-12-17 10:07+00:00: Analysis: docs/analyses/175503-board-skips-publish-nothing-to-release.md. A tag no-release makes following() skip publish and install, like small; crossing arch+misk, by-hand.
- 2026-12-17 10:07+00:00: arch/bli-175503-analyst: analysis written; a no-release tag read by following(), crossing arch+misk, by-hand
- 2026-12-17 10:07+00:00: started by the board: arch/bli-175503-analysis-reviewer
- 2026-12-17 10:08+00:00: arch/bli-175503-analysis-reviewer: analysis passes: no-release tag read by following/preceding and install_refusal's needs; notes for design in docs/reviews/2026-12-17-175503-analysis-review.md
- 2026-12-17 10:09+00:00: started by the board: arch/bli-175503-designer
- 2026-12-17 10:13+00:00: Design: docs/designs/2026-12-17-175503-board-skips-publish-nothing-to-release-design.md. Tag no-release (set by coord-release on the code reviewer's pass note) read by following/preceding and install_refusal's needs; check lines for the wrong-tag and late-tag cases; misk by resync after arch merges; stays by-hand
- 2026-12-17 10:13+00:00: arch/bli-175503-designer: design written: no-release tag set by coord-release on the code reviewer's note, read by following/preceding and the install gate; check lines for wrong and late tags; misk by resync; crossing, by-hand
- 2026-12-17 10:13+00:00: started by the board: arch/bli-175503-design-reviewer
- 2026-12-17 10:16+00:00: arch/bli-175503-design-reviewer: design review: B1 copy installs (docs/scripts, misk local-reported-scripts) aren't nothing to release; B2 gate misses arch-only and .md-only wrong tags; S1 coord-release passes build release itself, no publisher; docs/reviews/2026-12-17-175503-design-review.md; review: fixes asked
- 2026-12-17 10:16+00:00: arch/bli-175503-design-reviewer: fixes asked: B1 copy installs aren't nothing to release; B2 gate misses arch-only and .md-only wrong tags; S1 no publisher for a tagged item. docs/reviews/2026-12-17-175503-design-review.md
- 2026-12-17 10:16+00:00: started by the board: arch/bli-175503-designer was there already
- 2026-12-17 10:18+00:00: design round 2: fixed B1 (copy installs keep install, untagged), B2 (gate can't see arch or markdown; coord-release's check is the guard), S1 (coord-release passes build release, no publisher), N1, N2; docs/designs/2026-12-17-175503-board-skips-publish-nothing-to-release-design.md
- 2026-12-17 10:18+00:00: arch/bli-175503-designer: design round 2: B1, B2, S1, N1, N2 fixed (arch f172b2edb)
- 2026-12-17 10:18+00:00: started by the board: arch/bli-175503-design-reviewer was there already
- 2026-12-17 10:19+00:00: arch/bli-175503-design-reviewer: re-review round 2 (f172b2edb): B1, B2, S1 fixed, N1, N2 taken; docs/reviews/2026-12-17-175503-design-review.md; review: passed
- 2026-12-17 10:19+00:00: arch/bli-175503-design-reviewer: design re-review round 2 passes: B1, B2, S1 fixed; docs/reviews/2026-12-17-175503-design-review.md
- 2026-12-17 10:19+00:00: started by the board: arch/bli-175503-arch-reviewer
- 2026-12-17 10:22+00:00: arch/bli-175503-arch-reviewer: arch review of the design (f172b2edb): layering and misk's copy agree; notes N1 ways-of-working.md:35 stage list, N2 wow-design stage table (mail wow-lead), N3 a future build-release fill must skip no-release; docs/reviews/2026-12-17-175503-arch-review.md; review: passed
- 2026-12-17 10:21+00:00: arch/bli-175503-arch-reviewer: arch review passes (f172b2edb): layering and misk's copy agree; notes N1-N3 in docs/reviews/2026-12-17-175503-arch-review.md
- Child (arch): [175513](20261217175513-the-board-should-move-an.md)
- Child (misk): [175514](20261217175514-the-board-should-move-an.md)
- 2026-12-18 16:03+00:00: Overlap with 123625 (nothing-to-release for an unmerged branch): both change install_refusal and the same coordinator bullets. 123625's design will name the merge order; coord-code, keep the order in mind at code.

- Split: the harness part is arch item 175503
