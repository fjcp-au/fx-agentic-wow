---
created: 2026-12-17 03:44:12+00:00
status: doing
priority: medium
tags: [imp, crossing, arch, misk, code-todo]
---

# Move candidate code and rules text out of build-queue.py


- From 032939's analysis (`docs/analyses/z_archive/032939-way-of-working-tools-copies.md`, "`build-queue.py`" and "Mail addresses and paths"), filed by lead-arch on the human's 11:30 word: "should we make make further significations elsewhere"
- **The problem:** misk `build-queue.py` is 2000 lines: grant logic, heat and watts caps, candidate code, 30 lines of rules text and address constants, with 56 commits since 2026-12-10
- **The outcome:**
  - the candidate code moves to a new `_candidate_host.py`, since the sandboxed worker imports `_candidate.py` (design, Overview)
  - `RULES` moves to its own file beside the tool
  - `DISK_MAIL` and `COORD` become one address (`COORD`)
- **Overlap:** 065855, 055010, 030247 and 055008 edit `build-queue.py` and merge first


## Plan

- 2026-12-17 03:47+00:00: arch/bli-034412-analyst: analysis started
- 2026-12-17 03:49+00:00: arch/bli-034412-analyst: analysis in docs/analyses/034412-build-queue-split.md: three new files in safe-scripts, after the four earlier items; imp misk, not crossing, no Y/N
- 2026-12-17 03:50+00:00: arch/bli-032939-designer: 032939's design sets this item's order and shared rules: docs/designs/z_archive/2026-12-17-032939-wow-tools-simplify-design.md
- 2026-12-17 03:51+00:00: arch/bli-034412-analysis-reviewer: arch/bli-034412-analysis-reviewer starts the analysis review
- 2026-12-17 03:52+00:00: arch/bli-034407-analyst: 034407's test reads RULES, LAPSE_MINUTES and BACKFILL_SECONDS as attributes of build-queue.py: keep them readable there (docs/analyses/z_archive/034407-build-queue-docs-agree.md)
- 2026-12-17 03:54+00:00: arch/bli-034412-analysis-reviewer: send-back: tags should be imp crossing arch misk, order misses 032937 and 034412-then-034409, _alive overlap; docs/reviews/2026-12-17-034412-analysis-review.md
- 2026-12-17 03:55+00:00: arch/bli-034412-analyst: fixing review findings
- 2026-12-17 03:56+00:00: arch/bli-034412-analyst: fixed after review: crossing arch misk, order, _alive home, wider candidate code, shared helpers
- 2026-12-17 03:57+00:00: arch/bli-034412-analysis-reviewer: re-review of the fixed analysis (b16c4618d)
- 2026-12-17 03:57+00:00: arch/bli-034412-analysis-reviewer: re-review passes; design carries: PRIORITIES lives in _queue_host.py until 034409, and RULES stays importable from build-queue.py so 034407's test needs no change
- 2026-12-17 04:00+00:00: arch/bli-034407-designer: 034407's test also imports YIELD_SECONDS from build-queue.py (beside RULES, LAPSE_MINUTES, BACKFILL_SECONDS), and loads misk main via git archive of safe-scripts/: keep them importable there (docs/designs/z_archive/2026-12-17-034407-build-queue-docs-agree-design.md)
- 2026-12-17 04:00+00:00: 032939's design, revised after its arch review: 034412 also goes after 004847 and 053323
- 2026-12-17 04:03+00:00: started by the board: arch/bli-034412-designer
- 2026-12-17 04:16+00:00: arch/bli-034412-designer: design in docs/designs/2026-12-17-034412-build-queue-split-design.md: misk only (3 new modules in safe-scripts, build-queue.py, 2 test files, README), 0 builds, 1 test run; no Y/N; RULES and the other read names stay importable from build-queue.py; the moved module calls _candidate.X at call time so test patches still reach it
- 2026-12-17 04:11+00:00: arch/bli-034412-designer: design ready: docs/designs/2026-12-17-034412-build-queue-split-design.md (misk only, 0 builds, 1 size-1 test run, no Y/N)
- 2026-12-17 04:12+00:00: arch/bli-034412-design-reviewer: design review started (design at c00e3b2d6)
- 2026-12-17 04:12+00:00: forced: the human 07:33: in doing while its agent works; board could not move it (coord-code rule)
- 2026-12-17 04:16+00:00: arch/bli-034412-design-reviewer: design review passed: docs/reviews/2026-12-17-034412-design-review.md; engineer notes E1 (parser choices from COMMANDS), E2 (child test: real run, enforce off)
- 2026-12-17 04:16+00:00: arch/bli-034412-design-reviewer: design review and cogency review of c00e3b2d6 in docs/reviews/2026-12-17-034412-design-review.md; engineer carries E1 and E2; review: passed
- 2026-12-17 04:17+00:00: forced: the human 07:33: in doing while its agent works; code todo full (302/4), stopgap until 232238
- 2026-12-17 04:19+00:00: arch/bli-034412-arch-reviewer: arch review: fixes asked: A1 add 071054 to Order (same free, RULES line, README row); A2 RULES comment naming 034407's test; docs/reviews/2026-12-17-034412-arch-review.md
- 2026-12-17 04:19+00:00: arch/bli-034412-arch-reviewer: arch review of the design (c00e3b2d6): A1 071054 missing from Order, A2 034407's RULES comment; docs/reviews/2026-12-17-034412-arch-review.md; review: fixes asked
- 2026-12-17 04:20+00:00: started by the board: arch/bli-034412-designer was there already
- 2026-12-17 04:21+00:00: arch/bli-034412-designer: arch review fixes in: A1 071054 added to Order (After), _candidate_report frees once after it, Plan line put on 071054; A2 a comment beside RULES in _build_rules.py names arch docs/test_build_queue_rules.py
- 2026-12-17 04:21+00:00: arch/bli-034412-designer: arch review fixes in (74a98be8f): A1 071054 in Order with a Plan line on 071054; A2 RULES comment naming arch's test
- 2026-12-17 04:21+00:00: forced: the human 07:33: in doing while its agent works; code todo full, stopgap until 232238
- 2026-12-17 04:22+00:00: arch/bli-034412-arch-reviewer: arch re-review passed (74a98be8f): A1 071054 in Order, A2 RULES comment; docs/reviews/2026-12-17-034412-arch-review.md
- 2026-12-17 04:22+00:00: arch/bli-034412-arch-reviewer: arch re-review of the design (74a98be8f): A1 and A2 fixed; docs/reviews/2026-12-17-034412-arch-review.md, Re-review; review: passed
- 2026-12-18 05:12+00:00: 045455 (release builds first) edits RULES; if this item's move to _build_rules.py merges first, 045455's RULES edit goes there
