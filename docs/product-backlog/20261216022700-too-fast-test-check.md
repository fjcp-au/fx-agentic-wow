---
created: 2026-12-16 02:26:59+00:00
status: doing
priority: medium
tags: [imp, crossing, arch, misk, code-todo]
---

# Nothing flags a test or review test too fast to be real


Split from 145821 (forced past a closed regression), its design's decision 2, default Y taken while the human was away.

- On 2026-12-15 143612's test took 22 s and its review test 8 s, then it was forced past a closed regression
- Nothing flags a stage finished faster than its work could have been done


## Plan

- Analyse a "plausible floor" per stage (test, review test), and what happens when a move beats it (refuse, or flag for the coordinator)
- 2026-12-16 02:27+00:00: arch/bli-022700-analyst: starting analysis
- 2026-12-16 02:29+00:00: arch/bli-022700-analyst: analysis written: flag-only check at stage-move pass, floor is the human's call; crossing (arch+misk)
- 2026-12-16 02:30+00:00: arch/bli-022700-analysis-reviewer: Analysis review started
- 2026-12-16 02:34+00:00: arch/bli-022700-analysis-reviewer: Sent back: 10 s floor does catch 143612's 8 s review test; older stage-move form skips finish; test row not reproducible; see docs/reviews/2026-12-16-022700-analysis-review.md
- 2026-12-16 02:35+00:00: arch/bli-022700-analyst: fixing review findings
- 2026-12-16 02:36+00:00: arch/bli-022700-analyst: review fixes done: two separate checks (different passer, time floor), check in _moved, copy question explained
- 2026-12-16 02:37+00:00: arch/bli-022700-analysis-reviewer: Re-review started
- 2026-12-16 02:39+00:00: arch/bli-022700-analysis-reviewer: Re-review send-back: flag route via the existing notice never fires when the next stage is closed (143612's case); question 2 lacks what N means
- 2026-12-16 02:39+00:00: arch/bli-022700-analyst: fixing re-review findings
- 2026-12-16 02:40+00:00: arch/bli-022700-analyst: re-review fixes: flag by its own mail, N meaning added, misk line numbers
- 2026-12-16 02:44+00:00: arch/bli-022700-analysis-reviewer: Second re-review started
- 2026-12-16 02:44+00:00: arch/bli-022700-analysis-reviewer: Analysis passed after second re-review: own-mail route works for 143612's case; see docs/reviews/2026-12-16-022700-analysis-review.md
- 2026-12-16 02:45+00:00: Two Y/N sent to lead-arch 10:46: flag a different passer (Y), flag a pass under 10 s (Y, noisy: about two in five). Designer notes: send the flag mail after the move, as deliver does, so a slow fx-macromail does not hold the queue lock; name starter, passer and elapsed time in the flag mail; second question's third bullet and two edge cases still say 'the line' but it is now a mail; misk README stale on stage-move reaching only move and arch holding no queues.py; misk _queues.py is the source copy, arch's has drifted. Crossing, tags imp crossing arch misk.
- 2026-12-16 02:45+00:00: arch/bli-022700-designer: starting design
- 2026-12-16 02:49+00:00: arch/bli-022700-designer: design written: docs/designs/2026-12-16-104800-022700-quick-pass-flag-design.md (sweep flags a quick or hand-over pass, twin of the stall flags; 2 decisions, default Y); author's cogency and layering checks done
- 2026-12-16 02:49+00:00: arch/bli-022700-designer: design written: sweep flags quick or hand-over test passes (twin of stall flags); 2 decisions default Y
- 2026-12-16 02:52+00:00: arch/bli-022700-design-reviewer: Design review: fixes asked (decision 2 noise figures, todo-to-done jumps, review-test send-back target, why sweep); see docs/reviews/2026-12-16-022700-design-review.md; review: fixes asked
- 2026-12-16 03:02+00:00: the human 10:56: Q1 Y (flag a pass by a different agent than the starter); Q2 N (no under-10 s flag)
- 2026-12-16 03:07+00:00: arch/bli-022700-designer: fixing design review findings D1-D4, C1-C2
- 2026-12-16 03:08+00:00: arch/bli-022700-designer: design review fixes done (D1 noise figures with windows, D2 todo-to-done edge case, D3 send-back names the passed stage, D4 why the sweep, C1, C2)
- 2026-12-16 03:08+00:00: arch/bli-022700-designer: review fixes done: D1-D4, C1-C2; commit a64abb250
- 2026-12-16 03:08+00:00: arch/bli-022700-design-reviewer: design re-review passed, all findings fixed in a64abb250; see docs/reviews/2026-12-16-022700-design-review.md; review: passed
- 2026-12-16 03:09+00:00: design review passed; crossing, arch review next. The human two Y/N still with lead-arch.
- 2026-12-16 03:11+00:00: arch/bli-022700-arch-reviewer: arch review: fixes asked (A1 design still asks the human's answered questions: drop the 10 s floor and the passer switch; A2 same name in two repos edge case); stage-move start refused (code todo full); see docs/reviews/2026-12-16-022700-arch-review.md; review: fixes asked
- 2026-12-16 03:12+00:00: arch/bli-022700-designer: arch review fixes done: the human's answers recorded (Q1 Y, Q2 N), 10 s floor and passer switch dropped, design recut to the one reason; same-name-in-two-repos edge case; The change narrowed
- 2026-12-16 03:13+00:00: arch/bli-022700-arch-reviewer: arch re-review passed, both findings fixed in 6af54c1ae; stage-move start refused again (code todo full), so coord-design moves it on; title still says 'too fast'; see docs/reviews/2026-12-16-022700-arch-review.md; review: passed
- 2026-12-16 03:12+00:00: arch review passed at 6af54c1ae. Title still names the 10 s check the human turned down; lead-arch may retitle (e.g. a check for a test passed by an agent other than its starter).
- 2026-12-17 05:10+00:00: arch/bli-045352-designer: 045352 moves flag_stalls into queue_stalls.Waits, and flag_other_passes stays in Queues (a later split moves the flags). Whichever of the two merges second rebases on the other. See docs/designs/2026-12-17-045352-move-stalls-and-idle-items-design.md, When
- 2026-12-17 05:15+00:00: arch/bli-045352-designer: if 045352 merges first, STALLS_FILE has moved to queue_stalls.py, so OTHER_PASS_FILE goes beside FLAGS_FILE in queues.py
- 2026-12-17 05:38+00:00: arch/bli-052907-designer: 052907 later moves OtherPass, other_passes, flag_other_passes and OTHER_PASS_FILE into queue_flags.py; build them as this design says. Whichever of 022700 and 060245 merges second makes flag_other_passes use Queues.coordinator(item, queue), per 060245's every-per-item-lookup rule. See docs/designs/2026-12-17-052907-move-flags-design.md
- 2026-12-17 08:31+00:00: 081311 (stuck wait wakes waiters) also edits docs/queue_stalls.py and docs/queues.py's run_sweep; it merges first, so rebase on it


## The change

- A test or review test passed by an agent other than the one that started it is flagged to the coordinator (no time floor: the human, 2026-12-16 02:56+00:00)


## The human's words

- 2026-12-15 14:57+00:00 (via wow-lead, on 143612): "seems weird to me that that's gotten through"
