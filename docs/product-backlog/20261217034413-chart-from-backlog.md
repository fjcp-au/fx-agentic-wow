---
created: 2026-12-17 03:44:13+00:00
status: doing
priority: medium
tags: [imp, crossing, arch, misk, code-todo]
---

# Take the chart's repo colours and the priority list from backlog.py


- From 032939's analysis (`docs/analyses/z_archive/032939-way-of-working-tools-copies.md`, "The repo tag list"), filed by lead-arch on the human's 11:30 word: "should we make make further significations elsewhere"
- **The problem:** `queues.py:166` (`REPO_COLORS`) repeats the repo list, and `queues.py:79` (`PRIORITIES`) repeats `backlog.py:40`
- **The outcome:** both read the lists from `backlog.py`
- **Overlap:** 034406 adds `wow` to `REPOS` first


## Plan

- 2026-12-17 03:49+00:00: arch/bli-034413-analyst: analysis started
- 2026-12-17 03:50+00:00: arch/bli-034413-analyst: analysis in docs/analyses/034413-chart-colours-and-priorities-from-backlog.md: PRIORITIES read from backlog, colours stay, legend order from REPOS; crossing arch+misk, no Y/N
- 2026-12-17 03:50+00:00: arch/bli-032939-designer: 032939's design sets this item's order and shared rules: docs/designs/z_archive/2026-12-17-032939-wow-tools-simplify-design.md
- 2026-12-17 03:52+00:00: arch/bli-034413-analysis-reviewer: Analysis review started
- 2026-12-17 03:55+00:00: arch/bli-034413-analysis-reviewer: Send-back: other repos hold PRIORITIES (isos, macs, misk build-queue); overlap misses 031430/065855, 011743 is done; legend effect misstated. docs/reviews/2026-12-17-034413-analysis-review.md
- 2026-12-17 03:56+00:00: arch/bli-034413-analyst: fixing review findings
- 2026-12-17 03:56+00:00: arch/bli-034413-analyst: review findings fixed: other priority copies named, overlap with 031430 and 065855, legend effect is order only
- 2026-12-17 03:58+00:00: arch/bli-034413-analysis-reviewer: Analysis re-review (done read-only at 12:00) resumed now a place has freed
- 2026-12-17 03:58+00:00: arch/bli-034413-analysis-reviewer: Re-review pass: B1-B3 fixed; M4, M5, M7 and style left for the designer. docs/reviews/2026-12-17-034413-analysis-review.md
- 2026-12-17 04:08+00:00: started by the board: arch/bli-034413-designer
- 2026-12-17 04:24+00:00: arch/bli-034413-designer: design in docs/designs/2026-12-17-034413-chart-from-backlog-design.md: queues.py drops PRIORITIES and Priority for backlog's, new priority-colour test, no legend edit (034406's order test holds it), colours stay; misk by resync; size 2 repos, 0 builds, 2 filtered test runs; no Y/N
- 2026-12-17 04:10+00:00: arch/bli-034413-designer: design: docs/designs/2026-12-17-034413-chart-from-backlog-design.md; queues.py takes PRIORITIES and Priority from backlog, priority-colour test, no legend edit; no Y/N
- 2026-12-17 04:11+00:00: arch/bli-034413-design-reviewer: design review started
- 2026-12-17 04:11+00:00: forced: the human 07:33: in doing while its agent works; board could not move it (coord-code rule)
- 2026-12-17 04:13+00:00: arch/bli-034413-design-reviewer: design and cogency review: ready; minor M1-M4, C1 for the designer or engineer. docs/reviews/2026-12-17-034413-design-review.md; review: passed
- 2026-12-17 04:13+00:00: arch/bli-034413-design-reviewer: design and cogency review: ready, minor M1-M4 and C1 only; docs/reviews/2026-12-17-034413-design-review.md
- 2026-12-17 04:14+00:00: forced: the human 07:33: in doing while its agent works; code todo full (301/4), stopgap until 232238
- 2026-12-17 04:16+00:00: arch/bli-034413-arch-reviewer: arch review: fixes asked (A1: hold build_state.PRIORITIES with the guard test, 034409 keeps it); docs/reviews/2026-12-17-034413-arch-review.md
- 2026-12-17 04:16+00:00: arch/bli-034413-arch-reviewer: arch review of the design at 90183b52a in docs/reviews/2026-12-17-034413-arch-review.md (A1 blocking, N1-N3); review: fixes asked
- 2026-12-17 04:17+00:00: arch/bli-034413-designer: fixing arch review A1 and N1-N3
- 2026-12-17 04:21+00:00: arch/bli-034413-designer: design revised for arch review A1 (guard test also holds build_state.PRIORITIES), N1-N3, and design review M1, M3, M4, C1: docs/designs/2026-12-17-034413-chart-from-backlog-design.md
- 2026-12-17 04:18+00:00: arch/bli-034413-designer: design revised (337b56914): guard test also holds build_state.PRIORITIES (A1); N1-N3 and M1, M3, M4, C1 fixed
- 2026-12-17 04:18+00:00: forced: the human 07:33: in doing while its agent works; code todo full, stopgap until 232238; arch re-review after fix
- 2026-12-17 04:19+00:00: arch/bli-034413-arch-reviewer: arch re-review of 337b56914: passes (A1 guard test holds build_state.PRIORITIES; N1-N3 fixed)
- 2026-12-17 04:19+00:00: arch/bli-034413-arch-reviewer: arch re-review of 337b56914; review: passed
- 2026-12-17 06:16+00:00: arch/bli-054930-designer: 054930 moves the picture classes (Entry, Snapshot, Board, Chart and the rest) from docs/queues.py to docs/queue_pictures.py, and goes first unless this item is in code-doing by then; after it merges, this item's Chart edits and the Priority annotation go in queue_pictures.py (misk _queue_pictures.py). See docs/designs/2026-12-17-054930-move-pictures-design.md, When
