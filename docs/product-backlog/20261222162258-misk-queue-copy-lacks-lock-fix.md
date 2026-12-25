---
created: 2026-12-22 16:22:57+00:00
status: doing
priority: top
tags: [bug, arch, misk, app-neither, build-release-todo]
---

# misk's copy of the queue code lacks 150221's fix (retire deferred until queues.lock is released)


## Plan

- 2026-12-22 16:23+00:00: Mail from coord-code (162245). 150221 merged into arch main at 9766ad49d. misk's branch for 142346 does not carry it (misk lead-eng, via coord-release), and 142346 releases without it. The 11 misk hand copies still wait for the human's morning yes. Suggested priority: top, since every queue move waits on the lock until the port is released. Overlap: 20261222150221 is the arch-side fix; this item is the misk copy.
- 2026-12-22 23:22+00:00: started by the board: arch/bli-162258-investigator
- 2026-12-22 23:36+00:00: analysis: docs/analyses/162258-misk-queue-copy-lock-fix.md. Misk (pin 83a60bf7b, released v1.93.78) lacks both 144956 and 150221; port the 19 code lines and 35 test lines by hand into misk's `_queues.py` and move the pin to 9766ad49d.
- 2026-12-22 23:22+00:00: arch/bli-162258-investigator: analysis: misk lacks 144956 and 150221; hand port ~19 code and 35 test lines, move pin to 9766ad49d
- 2026-12-22 23:23+00:00: started by the board: arch/bli-162258-analysis-reviewer was there already
- 2026-12-22 23:23+00:00: arch/bli-162258-analysis-reviewer: analysis passes: claims checked against arch diff and misk's _queues.py; review docs/reviews/162258-analysis-review.md
- 2026-12-22 23:24+00:00: started by the board: arch/bli-162258-designer
- 2026-12-22 23:24+00:00: design: docs/designs/2026-12-23-102418-misk-queue-copy-lock-fix-design.md (hand port of 144956 and 150221 into misk, pin to 9766ad49d); author cogency pass done
- 2026-12-22 23:24+00:00: arch/bli-162258-designer: design written: docs/designs/2026-12-23-102418-misk-queue-copy-lock-fix-design.md
- 2026-12-22 23:24+00:00: started by the board: arch/bli-162258-design-reviewer
- 2026-12-22 23:25+00:00: arch/bli-162258-design-reviewer: design review of 16b4cbfba: passes, notes N1-N5 for the engineer (N1: the keep test is new, needed for misk's 100% coverage); docs/reviews/162258-design-review.md; review: passed
- 2026-12-22 23:25+00:00: arch/bli-162258-design-reviewer: design review passed (16b4cbfba); notes N1-N5 in docs/reviews/162258-design-review.md
- 2026-12-22 23:26+00:00: design passed review (16b4cbfba); review notes N1-N5 for the engineer: N1 add the keep-case test, N3 add a new README pin bullet, don't rewrite line 63
- Child (arch): [090054](z_archive/20261223090054-misk-s-copy-of-the.md)
- Child (misk): [090055](20261223090055-misk-s-copy-of-the.md)
