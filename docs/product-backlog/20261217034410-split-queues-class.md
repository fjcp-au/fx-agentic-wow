---
created: 2026-12-17 03:44:10+00:00
status: doing
priority: medium
tags: [imp, crossing, arch, misk, code-todo]
---

# Split the Queues class by job, starting with the move rules


- From 032939's analysis (`docs/analyses/z_archive/032939-way-of-working-tools-copies.md`, "The `Queues` class in arch"), filed by lead-arch on the human's 11:30 word: "should we make make further significations elsewhere"
- **The problem:** `Queues` (`queues.py:1049`) is 1023 lines of a 2726-line file. Moves, stalls, notices, sweeps, snapshots and the board all sit in it, and 87 commits touched the file since 2026-12-10.
- **The outcome:** the class is split by job, starting with the move rules
- **Overlap:** 032937 touches the same lists and goes first; 143128 may move the class to misk


## Merged in: the later moves out of the Queues class, 041921, 043217, 045352, 050942, 052125, 052907, 053702 and 054930

- **Merged:** 2026-12-22, on the human's yes to the medium-priority review (`docs/analyses/2026-12-22-medium-priority-review.md`)
- **Why one item:** each moves a piece of one file, `scripts/queues.py`, and each Plan set an order against the others; one engineer doing them in order on one branch avoids that
- **The moves, in order after this item's move rules:** each into its own `queue_*.py` file, one class per job, one cached property on `Queues`, no behaviour change, misk's copy through 034405's `copy-queue-scripts`

  | Item                                                 | The job to move                                                                                                                                                       | Its design (`docs/designs/`)                             |
  | ---------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------- |
  | [[20261217041921-move-the-queues-class-s]] (041921)  | start rules: `may_start`, `_entrance` (made public: `queue_route.Route.skip_refusal` calls it), `ready`, `startable`, `idle_ready`, `next`                            | `2026-12-17-041921-move-start-rules-design.md`           |
  | [[20261217043217-move-the-queues-class-s]] (043217)  | the sweep and its fact moves: `sweep_writes`, `apply_facts`, `catch_up`, `pass_over_off`; into 034414's `docs/queue_due.py`, or say why not                           | `2026-12-17-043217-move-sweep-writes-design.md`          |
  | [[20261217045352-move-the-queues-class-s]] (045352)  | stalls and idle items: `stalls`, `flag_stalls`, `idle_items`, `idle`; into `docs/queue_stalls.py` beside `Usual` and `Stall`, or say why not                          | `2026-12-17-045352-move-stalls-and-idle-items-design.md` |
  | [[20261217050942-move-the-queues-class-s]] (050942)  | notices: `_owe`, `_notable`, `deliver`, `_wording`, `_told`; `locked` calls `deliver` on a `Queues`                                                                   | `2026-12-17-050942-move-notices-design.md`               |
  | [[20261217052125-move-the-queues-class-s]] (052125)  | parents and splits: `parent_of`, `children`, `least_advanced`, `_sync_parent`, `split` (`@locked`), into `docs/queue_parents.py`; order against 045015                | `2026-12-17-052125-move-parents-and-splits-design.md`    |
  | [[20261217052907-move-the-queues-class-s]] (052907)  | flags: `flag_agents`, and `flag_other_passes` once 022700 is merged; it decides where `OtherPass` lives, so stalls and quick passes are built alike                   | `2026-12-17-052907-move-flags-design.md`                 |
  | [[20261217053702-move-the-queues-class-s]] (053702)  | drawing: `redraw`, `draw`, `draw_build_chart`, `snapshot`, `measures`, `measures_text`                                                                                | `2026-12-17-053702-move-drawing-design.md`               |
  | [[20261217054930-move-the-board-and-chart]] (054930) | the pictures: `Entry`, `StageView`, `BuildView`, `Snapshot`, `Board`, `Column`, `Chart`, into `docs/queue_pictures.py`; they keep their wire form (`Entry.from_json`) | `2026-12-17-054930-move-pictures-design.md`              |

- **Order against other items:** each design's "When" section names the items that touch the same code (for example 053123, 045916, 022055, 052047 and 014304) and which goes first; the merged items' Plans keep the notes left for them by other items' designers
- **054930's misk part** was held with the `by-hand` tag (its arch review A1, `docs/reviews/2026-12-17-054930-arch-review.md`)
- **After the last move:** `Queues` is down to the moves, their lock, what they read, and a few small jobs (controls, migrations, the retire sweep, `item_work`); say then whether any is worth a split
- **What is left, and is this item's step:** all of these moves, in this order, on this item's branch, each a commit of its own


## Plan

- 2026-12-17 03:47+00:00: arch/bli-034410-analyst: analysis started
- 2026-12-17 03:49+00:00: arch/bli-034410-analyst: analysis in docs/analyses/034410-split-queues-class.md: arch only, not crossing, no Y/N
- 2026-12-17 03:50+00:00: arch/bli-032939-designer: 032939's design sets this item's order and shared rules: docs/designs/z_archive/2026-12-17-032939-wow-tools-simplify-design.md
- 2026-12-17 03:51+00:00: arch/bli-034410-analysis-reviewer: analysis review started
- 2026-12-17 03:55+00:00: arch/bli-034410-analysis-reviewer: send back: crossing+misk tag (manifest, README:28, _queue_watch CODE, tests), order misses 034405, _next_stage tests :1902-1916, queue_watch.py:25 CODE, backlog-queues.md:48-51 claim
- 2026-12-17 03:55+00:00: arch/bli-034410-analyst: fixing review findings
- 2026-12-17 03:56+00:00: arch/bli-034410-analyst: analysis fixed after review: crossing, misk added, order, tests, watcher
- 2026-12-17 03:57+00:00: arch/bli-034410-analysis-reviewer: analysis re-review started
- 2026-12-17 03:58+00:00: arch/bli-034410-analysis-reviewer: re-review pass: B1-B5, M1-M6 fixed; designer carries R1-R6 (cite :65-67, line 110 split, two sources, test at :3042)
- 2026-12-17 04:00+00:00: started by the board: arch/bli-034410-designer
- 2026-12-17 04:03+00:00: arch/bli-034410-designer: design in docs/designs/2026-12-17-034410-split-queues-class-design.md: move rules to docs/queue_route.py (`Route`), `_next_stage` dropped, misk via 034405's script; no Y/N; analysis R1-R6 carried
- 2026-12-17 04:03+00:00: arch/bli-034410-designer: design: docs/designs/2026-12-17-034410-split-queues-class-design.md (move rules to queue_route.py, misk via 034405's script, no Y/N)
- 2026-12-17 04:03+00:00: forced: the human 07:33: in doing while its agent works; board fill could not move it, coordinator forced
- 2026-12-17 04:10+00:00: arch/bli-034410-design-reviewer: design review: fixes asked (B1 misk steps must use 034405's add/resync/mark, B2 size, S1, C1-C3): docs/reviews/2026-12-17-034410-design-review.md
- 2026-12-17 04:10+00:00: arch/bli-034410-design-reviewer: design review and cogency review in docs/reviews/2026-12-17-034410-design-review.md: misk steps must follow 034405's add, resync and mark (B1), recount size (B2), S1, C1-C3; review: fixes asked
- 2026-12-17 04:11+00:00: arch/bli-034410-designer: fixing design review findings B1, B2, S1, C1-C3, N2
- 2026-12-17 04:11+00:00: arch/bli-034410-designer: design revised after review: misk steps by 034405's add, resync, mark (B1), size recounted (B2), tests re-ported at the copied commit (S1), C1-C3, N2, N3 stamp fixed
- 2026-12-17 04:11+00:00: arch/bli-034410-designer: design revised after review (d03a25ad6): B1, B2, S1, C1-C3, N2, N3 fixed
- 2026-12-17 04:12+00:00: forced: the human 07:33: in doing while its agent works; board could not move it (coord-code rule)
- 2026-12-17 04:14+00:00: design re-review passed: B1, B2, S1, N2, N3, C1-C3 fixed; S2 (misk steps after arch merges) left as a suggestion: docs/reviews/2026-12-17-034410-design-re-review.md; review: passed
- 2026-12-17 04:14+00:00: arch/bli-034410-design-reviewer: design re-review passed (d03a25ad6): all findings fixed; S2 suggestion only; docs/reviews/2026-12-17-034410-design-re-review.md
- 2026-12-17 04:15+00:00: forced: the human 07:33: in doing while its agent works; code todo full (301/4), stopgap until 232238
- 2026-12-17 04:17+00:00: arch/bli-034410-arch-reviewer: arch review: fixes asked: A1 misk test re-port must re-apply README:43, A2 file the next split item, A3 misk after arch merges; docs/reviews/2026-12-17-034410-arch-review.md
- 2026-12-17 04:17+00:00: arch/bli-034410-arch-reviewer: arch review in docs/reviews/2026-12-17-034410-arch-review.md: A1 misk test re-port must re-apply misk README:43, A2 file the next split item, A3 misk steps after arch merges; review: fixes asked
- 2026-12-17 04:18+00:00: started by the board: arch/bli-034410-designer was there already
- 2026-12-17 04:19+00:00: Design revised 04:22 UTC after the architecture review (A1 misk test hand list, A2 next split filed as 041921, A3 misk steps after arch merges); back to review-arch for the re-review.
- 2026-12-17 04:20+00:00: arch/bli-034410-designer: design revised after the architecture review (A1-A3); for the arch re-review by bli-034410-arch-reviewer
- 2026-12-17 04:20+00:00: forced: the human 07:33: in doing while its agent works; code todo full, stopgap until 232238
- 2026-12-17 04:21+00:00: arch/bli-034410-arch-reviewer: arch re-review passed (66051946d): A1-A3, S1 fixed; docs/reviews/2026-12-17-034410-arch-re-review.md
- 2026-12-17 04:21+00:00: arch/bli-034410-arch-reviewer: arch re-review of 66051946d in docs/reviews/2026-12-17-034410-arch-re-review.md: A1-A3, S1 fixed; review: passed
- 2026-12-17 15:02+00:00: 053123 (094902) also edits _move, column_breach and the sweep: whichever merges second carries the rebase
- 2026-12-18 02:42+00:00: arch/bli-022055-designer: 022055 (immediate) edits code this item moves (is_held, column_breach, rest_paused, sweep_writes, _move, Snapshot and the board): 022055 merges first; rebase on it and carry its names (WAITING, WAITS_ON, is_waiting, waits_on, rest_held, clear_waits, wait-on, Queues.is_released); see docs/designs/z_archive/2026-12-18-022055-waits-on-item-rests-in-todo-design.md, Order with other items
- 2026-12-22 00:47+00:00: Merged in 041921, 043217, 045352, 050942, 052125, 052907, 053702, 054930: medium-priority review (docs/analyses/2026-12-22-medium-priority-review.md), the human's yes 2026-12-22 00:23+00:00; what each adds is in this item's Merged in section
- 2026-12-22 11:41+00:00: arch/bli-112945-designer: 112945 (immediate) changes stalls, flag_stalls, _advanced, workers and removes HANDOFF/HANDOFF_LEAD/REHAND_AFTER; it goes first, rebase on it
- 2026-12-22 11:51+00:00: 112554: scripts/queue_watch.py is gone (the board loop draws on requests now)
