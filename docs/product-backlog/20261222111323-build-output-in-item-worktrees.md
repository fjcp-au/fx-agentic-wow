---
created: 2026-12-22 11:13:23+00:00
status: doing
priority: top
tags: [bug, arch, miha, misk, code-todo, app-neither]
---

# Build output in item worktrees fills the disk below the build floor, so every build stops


## What happened

- 2026-12-22 11:07+00:00: free disk fell to 9.9 GiB, then 8.8 GiB, under the build queue's 10 GiB floor (`min-free-gib`), so every claim was held `why=disk`, immediate ones included, during Red Alert 2
- `sweep-rust-caches` freed 2.8 GB, then nothing: it skips repos with cargo running, and it ages out by days, so tonight's builds stay
- Each item worktree keeps its own build output:
  - macs `worktrees/` 38 GB, about 3.2 GB per item
  - miha `worktrees/` 16 GB, isos 13 GB, maha 8.3 GB, scki 7.6 GB (Swift `.build` about 1.1 GB each)
  - scki copies under macs and isos `worktrees/fx-scopekit`, 1.3 GB each
- Worktrees of items past code (switch-over-done, installed) still held theirs: scki 000130 and 093438, miha 051143
- tech-lead freed space by hand (22:14): Homebrew's download cache, those `.build` and `tmp/target` folders, and miha 175819's `tmp/target`: 17 GiB free afterwards


## The outcome wanted

- The disk never falls under the build floor from build output nobody needs
- An item's build output goes once nothing will build in its worktree again (its code is merged and released, or it is at switch over), without waiting for its worktree to be removed
- A low disk is seen before it holds builds, with the folders that use the most named


## The human's words

- None yet: filed by tech-lead from wow/flow-lead's urgent mails 110911 and 111258 (the human asked Flow Lead why progress was slow; the disk was the cause)


## Notes

- Suggested priority: top, because it stopped every build, immediate ones included, during a red alert
- Related: `sweep-rust-caches` (misk), the coordinators' worktree removal (arch coordinator role), the build queue's disk floor
- Analysis should find why finished items' worktrees were still there, and whether the floor's level (10 GiB) suits builds of 3 GB each


## Plan

- 2026-12-22 11:13+00:00: tech-lead: filed
- 2026-12-22 11:15+00:00: started by the board: arch/bli-111323-investigator
- 2026-12-22 11:15+00:00: the human (22:14): "Ok top"; set top by flow-lead
- 2026-12-22 11:17+00:00: analysis: docs/analyses/111323-build-output-in-worktrees.md
- 2026-12-22 11:17+00:00: arch/bli-111323-investigator: analysis in docs/analyses/111323-build-output-in-worktrees.md
- 2026-12-22 11:17+00:00: started by the board: arch/bli-111323-analysis-reviewer
- 2026-12-22 11:21+00:00: arch/bli-111323-analysis-reviewer: sent back: misses 124758's retire-sweep worktree removal and 30 GiB warning; real causes in retire-sweep.json; freeing at build-test breaks test (docs/reviews/2026-12-22-111323-...)
- 2026-12-22 11:21+00:00: started by the board: arch/bli-111323-investigator was there already
- 2026-12-22 11:22+00:00: analysis reworked after the review: docs/analyses/111323-build-output-in-worktrees.md
- 2026-12-22 11:22+00:00: arch/bli-111323-investigator: reworked analysis after review
- 2026-12-22 11:22+00:00: started by the board: arch/bli-111323-analysis-reviewer was there already
- 2026-12-22 11:25+00:00: arch/bli-111323-analysis-reviewer: re-review, focused (only the findings' lines changed): passes; for the designer, from the review's "Left for the designer": fix the `_queues.py:2369` cite (the skip is `:2351-2352`); prefer letting `retire_worktree` ignore the engineer once on main over undoing 105853; never `--force` a removal; warning levels go in `build-queue.toml`, no default in code
- 2026-12-22 11:23+00:00: arch/bli-111323-analysis-reviewer: re-review passes: causes now from retire-sweep.json, free at merge not build-test; small notes for the designer in the Plan
- 2026-12-22 11:23+00:00: started by the board: arch/bli-111323-designer
- 2026-12-22 11:25+00:00: arch/bli-111323-designer: design in docs/designs/2026-12-22-111323-build-output-worktrees-design.md
- 2026-12-22 11:25+00:00: arch/bli-111323-designer: design: docs/designs/2026-12-22-111323-build-output-worktrees-design.md
- 2026-12-22 11:25+00:00: started by the board: arch/bli-111323-design-reviewer
- 2026-12-22 11:29+00:00: arch/bli-111323-design-reviewer: design review in docs/reviews/2026-12-22-111323-build-output-worktrees-design-review.md: build folder list misses macs tmp/swift-build and isos build/ (most of the space); build-queue set wipes the new toml keys; clean needs the stage and must cover published worktrees left standing; add miha tag; review: fixes asked
- 2026-12-22 11:29+00:00: arch/bli-111323-design-reviewer: design review: fixes asked (docs/reviews/2026-12-22-111323-build-output-worktrees-design-review.md): build folder list misses macs and isos output; toml keys wiped by build-queue set; add miha tag
- 2026-12-22 11:29+00:00: started by the board: arch/bli-111323-designer was there already
- 2026-12-22 11:45+00:00: arch/bli-111323-designer: design reworked after review: all findings fixed (docs/designs/2026-12-22-111323-build-output-worktrees-design.md)
- 2026-12-22 11:46+00:00: started by the board: arch/bli-111323-design-reviewer was there already
- 2026-12-22 11:46+00:00: arch/bli-111323-design-reviewer: re-review at 4b15bb0af: all findings fixed; misk engineer must read the new keys through _build_state.BuildControls (_queues.py can't import build-queue.py), with a test that both readers agree (review file, Re-review); review: passed
- 2026-12-22 11:47+00:00: arch/bli-111323-design-reviewer: design re-review at 4b15bb0af passes; misk engineer reads new keys via _build_state.BuildControls with a both-readers test (review file, Re-review)
- Child (arch): [114755](z_archive/20261222114755-build-output-in-item-worktrees.md)
- Child (miha): [114756](20261222114756-build-output-in-item-worktrees.md)
- Child (misk): [114757](20261222114757-build-output-in-item-worktrees.md)
