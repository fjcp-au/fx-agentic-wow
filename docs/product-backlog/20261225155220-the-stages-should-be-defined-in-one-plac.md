---
created: 2026-12-17 03:29:37+00:00
status: doing
priority: medium
tags: [enh, crossing, code-todo, queues, stages]
---

# The stages should be defined in one place, which every copy reads (arch, misk) (ways-of-working part)

- **This item:** the part of arch item 032937 whose files moved to fx-agentic-wow
- **How it was split** (005139 list): code and docs moved; the stage list goes in arch's `queues.toml`
- **The original text follows unchanged;** the harness part stays in arch

The human, 2026-12-17 03:26+00:00 (via wow/wow-lead): "This seems like we're going through a very heavyweight and slow process for what I think is really quite a small change ... If it's not a small change then we've we've designed something wrong".

The human, 03:30 UTC: "carry on with it as it is for now as planned, but make a new top priority item to do that revising of the the way we've implemented the stages ... So that's all top priority but obviously anticipate that they won't start or at least they won't they won't get they won't get into the coding stage, but it's okay for them to start going through the understanding and designing stage."


## Outcome

- Adding a stage is one entry in one place
- Removing or renaming a stage is that entry plus a retag of its items
- Every copy reads that one place:
  - arch: `queues.py`, `backlog.py`, `queue_check.py`
  - misk: `_queues`, `stage-move`, `build-queue`, `git-merge-ff`, `_backlog` and `_queue_check`
- A tool that rewrites `queues.toml` keeps the sections it doesn't know (today an older misk `queue-controls` deletes them)


## Background

- 031430's design (`docs/designs/z_archive/2026-12-17-031430-human-review-stage-design.md`) found the stage list copied in about 20 files across arch and misk
- 031430 goes on as designed, unchanged
- **Flow:** it may go through analyse and design now. Code is open for immediate only, so it stops before code, as the human expects.
- Recorded in wow-design.md, Decisions 11:26 and 11:30


## Plan

- 2026-12-17 03:30+00:00: arch/bli-032937-analyst: analysis started
- 2026-12-17 03:33+00:00: arch/bli-032937-analyst: analysis written: one source is queues.toml section order plus group and coordinator keys; split in parts; stops before code
- 2026-12-17 03:34+00:00: arch/bli-032937-analysis-reviewer: analysis review started
- 2026-12-17 03:39+00:00: arch/bli-032937-analysis-reviewer: sent back: part 1 alone not enough (A1), remove/rename unanswered (A2), 031430 revised design overlaps part 2 (A3); docs/reviews/2026-12-17-032937-analysis-review.md
- 2026-12-17 03:40+00:00: arch/bli-032937-analyst: fixing review findings A1 to A11
- 2026-12-17 03:41+00:00: arch/bli-032937-analyst: analysis fixed for A1 to A11: both arch and misk parts needed, add-only answered, 031430 revision, who may change
- 2026-12-17 03:42+00:00: arch/bli-032937-analysis-reviewer: re-review of the fixed analysis (45fbfbba1)
- 2026-12-17 03:42+00:00: arch/bli-032937-analysis-reviewer: re-review passed: A1 to A11 fixed; Outcome to be reworded for add-only before design; notes for designer in docs/reviews/2026-12-17-032937-analysis-review.md
- 2026-12-17 03:43+00:00: arch/bli-032937-designer: designer started
- 2026-12-17 03:53+00:00: arch/bli-032937-designer: design written: docs/designs/2026-12-17-032937-stages-in-one-place-design.md, stage sections in queues.toml carry group and coordinator, every copy reads them, 031430 merges first, D1 (a written copy of the list in the docs) parked, default no
- 2026-12-17 03:54+00:00: arch/bli-032937-designer: design written (4c96353eb): docs/designs/2026-12-17-032937-stages-in-one-place-design.md, cogency pass and layering check done, D1 parked default no
- 2026-12-17 03:55+00:00: arch/bli-032937-design-reviewer: design review started
- 2026-12-17 04:01+00:00: arch/bli-032937-design-reviewer: design review: sent back: coordinator lists still copy the key (B1), 053323 and 022701 not named (B2, B3), D1-D4; docs/reviews/2026-12-17-032937-design-review.md; review: fixes asked
- 2026-12-17 04:01+00:00: started by the board: arch/bli-032937-designer was there already
- 2026-12-17 04:10+00:00: arch/bli-032937-designer: design revised for B1 to B3 and D1 to D4: coordinator lists name groups, 053323 merges first and this adapts, this merges before 022701, whose move to .macrospace/queues/ (the human 11:17) takes the stage list with it, so a stage change then needs the human's approval; Plan lines on 053323 and 022701
- 2026-12-17 04:09+00:00: arch/bli-032937-designer: design revised (9864e2e28) for B1-B3, D1-D4: groups in coordinator lists, 053323 first, before 022701 (stage list moves with queues.toml), Plan lines on both
- 2026-12-17 04:09+00:00: forced: the human 07:33: in doing while its agent works; board fill could not move it, coordinator forced
- 2026-12-17 04:11+00:00: arch/bli-032937-design-reviewer: re-review: B1-B3, D1-D4 fixed; R1: name 055717 (rename script misses queues.toml coordinator keys) + Plan line; C1, C2 long sentences (docs/reviews/2026-12-17-032937-design-review.md)
- 2026-12-17 04:11+00:00: started by the board: arch/bli-032937-designer was there already
- 2026-12-17 04:12+00:00: arch/bli-032937-designer: design revised for the re-review: 055717's coordinator rename covers queues.toml's coordinator keys, whichever merges second (R1), Plan line on 055717, two long sentences split (C1, C2)
- 2026-12-17 04:12+00:00: arch/bli-032937-designer: design revised for the re-review: R1 (055717's rename covers the coordinator keys), C1, C2
- 2026-12-17 04:13+00:00: arch/bli-032937-design-reviewer: re-review 2 of 7e05dc484
- 2026-12-17 04:13+00:00: arch/bli-032937-design-reviewer: re-review 2 passed: R1 (055717), C1, C2 fixed; review: passed (docs/reviews/2026-12-17-032937-design-review.md)
- 2026-12-17 04:15+00:00: forced: the human 07:33: in doing while its agent works; code todo full (301/4), stopgap until 232238
- 2026-12-17 04:20+00:00: arch/bli-032937-arch-reviewer: arch review: fixes asked (A1: git-merge-ff and build-queue share misk's _stage_gate.py reader); docs/reviews/2026-12-17-032937-arch-review.md
- 2026-12-17 04:20+00:00: arch/bli-032937-arch-reviewer: arch review of the design at 7e05dc484 in docs/reviews/2026-12-17-032937-arch-review.md (A1: one shared reader of queues.toml in misk's safe-scripts/_stage_gate.py for git-merge-ff and build-queue); review: fixes asked
- 2026-12-17 04:20+00:00: started by the board: arch/bli-032937-designer was there already
- 2026-12-17 04:21+00:00: arch/bli-032937-designer: design revised for the arch review's A1: misk _stage_gate.py becomes the shipped side's one queues.toml reader (queues_file, read_stages), called by git-merge-ff and build-queue; point_queues takes STAGE_FILE from paths.controls
- 2026-12-17 04:21+00:00: arch/bli-032937-designer: design revised for the arch review's A1: misk _stage_gate.py is the one shipped reader of queues.toml
- 2026-12-17 04:21+00:00: forced: the human 07:33: in doing while its agent works; code todo full, stopgap until 232238
- 2026-12-17 04:23+00:00: arch/bli-032937-arch-reviewer: arch re-review passed at 7866ff6c1: A1 fixed (one shared queues.toml reader in misk _stage_gate.py); D1 still parked for the human
- 2026-12-17 04:23+00:00: arch/bli-032937-arch-reviewer: arch re-review at 7866ff6c1 (docs/reviews/2026-12-17-032937-arch-review.md): A1 fixed, D1 still parked for the human; review: passed
- 2026-12-17 05:25+00:00: arch/bli-050840-designer: 050840 (immediate) adds reads of queues.STAGES (queue_fill.choose) and RECIPIENTS (queue_fill.hand_over) in arch and misk; convert them to stage_order() and coordinator_of() when this rebases onto it
- 2026-12-17 05:31+00:00: arch/bli-050942-arch-reviewer: 060245 (top, code-todo) adds REPO_COORDINATORS, COORDINATORS and Queues.coordinator built from RECIPIENTS, which this item removes; neither design names the other: whichever merges second rebuilds them over coordinator_of, in arch and misk (050942's arch review A2)
- 2026-12-17 05:45+00:00: arch/bli-053123-designer: 053123's design (docs/designs/2026-12-17-134500-pause-moves-to-todo-design.md, 'Order') edits the same queues.py code; merge order is set there: 032937 and 045015 first, 053123 before 014304, 043217, 135950
- Child (arch): [094856](20261217094856-the-stages-should-be-defined.md)
- Child (misk): [094857](20261217094857-the-stages-should-be-defined.md)
- 2026-12-22 11:51+00:00: 112554: scripts/queue_watch.py is gone (the board loop draws on requests now)

- Split: the harness part is arch item 032937
