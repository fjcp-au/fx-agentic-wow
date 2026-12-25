---
created: 2026-12-22 01:28:39+00:00
status: doing
priority: top
tags: [bug, arch, app-neither, build-release-todo]
---

# A failed stall mail reaches a person


## Plan

- 2026-12-22 01:28+00:00: Suggested priority: high, because the sweep's stall mail has failed silently since 02:07 and nobody was told. Split from 010234 and 011138: repeated mail failures should reach a person (a counter or a flag on the board).
- 2026-12-22 01:52+00:00: the human answer (flow-lead) 12:47: Y to docs/analyses/2026-12-22-no-priority-review.md
- 2026-12-22 01:54+00:00: the human Y 12:47 to docs/analyses/2026-12-22-no-priority-review.md
- 2026-12-22 08:06+00:00: started by the board: arch/bli-012839-investigator
- 2026-12-22 08:07+00:00: arch/bli-012839-investigator: analysis in docs/analyses/2026-12-22-012839-failed-stall-mail-reaches-a-person-analysis.md: all alert routes are mail, so none worked; fix is a mail-failing part in the board's pulse line, read from mail-failures.log; arch only, small
- 2026-12-22 08:07+00:00: arch/bli-012839-investigator: analysis in docs/analyses/2026-12-22-012839-failed-stall-mail-reaches-a-person-analysis.md: show failing mail in the board's pulse line
- 2026-12-22 08:09+00:00: started by the board: arch/bli-012839-analysis-reviewer was there already
- 2026-12-22 08:11+00:00: arch/bli-012839-analysis-reviewer: Sent back: the pulse is the chart's faint 8px grey footer, not on the board; done-when contradicts the 1-hour window. See docs/reviews/2026-12-22-012839-failed-stall-mail-analysis-review.md
- 2026-12-22 08:13+00:00: started by the board: arch/bli-012839-investigator was there already
- 2026-12-22 08:44+00:00: arch/bli-012839-investigator: analysis revised for review: red banner on board and chart pages, window and last-at defined, loop's own failures logged
- 2026-12-22 08:44+00:00: started by the board: arch/bli-012839-analysis-reviewer was there already
- 2026-12-22 08:45+00:00: arch/bli-012839-analysis-reviewer: Re-review passes: all findings closed. For the coder: analysis line 14's Snapshot.to_html is Board.to_html (queues.py:3129). Review: docs/reviews/2026-12-22-012839-failed-stall-mail-analysis-review.md
- 2026-12-22 08:45+00:00: coord-design: small; analysis says design can be skipped. Skip when design opens for its priority. Analysis wording: Snapshot.to_html is really Board.to_html (queues.py:3129). _board-loop.py change needs the human's OK: raise via lead when the item's turn comes.
- 2026-12-22 09:42+00:00: forced: design skipped: small and clear (coord-design); see Plan notes
- 2026-12-22 11:23+00:00: arch/bli-103504-designer: 103504 merges first and edits _board-loop.py and the sweep's flags; rebase onto it
- 2026-12-22 11:28+00:00: 103504 design: draw moves to a separate 'draw' command, so the red banner moves there; rebase onto 103504
- 2026-12-22 11:38+00:00: the human 22:39 (to tech-lead): Y to top, with 015328, as part of making the board fast (103504's split)
- 2026-12-22 11:39+00:00: started by the board: arch/bli-012839-engineer
- 2026-12-22 11:41+00:00: arch/bli-012839-engineer: banner on board and chart from mail-failures.log (queues.py, tests, docs); loop's own failed-send line left out: needs the human's OK; 103504 not merged yet, rebase later
- 2026-12-22 11:42+00:00: started by the board: arch/bli-012839-code-reviewer
- 2026-12-22 11:43+00:00: arch/bli-012839-code-reviewer: Sent back: the banner's count caps at ~250 (64 KB tail) and can say fewer than failed; say "at least N" or read back. Loop's line filed as 114334. Review: docs/reviews/2026-12-22-012839-mail-failing-banner-code-review.md
- 2026-12-22 11:44+00:00: started by the board: arch/bli-012839-engineer was there already
- 2026-12-22 11:44+00:00: arch/bli-012839-engineer: fix for review finding: "at least N" when the tail starts inside the hour; test added
- 2026-12-22 11:45+00:00: started by the board: arch/bli-012839-code-reviewer was there already
- 2026-12-22 11:45+00:00: arch/bli-012839-code-reviewer: Re-review passes: finding 1 closed by 68a971925 ("at least N" for a cut tail, tested). Loop's line is 114334. Review: docs/reviews/2026-12-22-012839-mail-failing-banner-code-review.md
- 2026-12-22 13:16+00:00: sweep: a build slot is held for it
- 2026-12-22 13:18+00:00: arch/bli-012839-engineer: Nothing to compile; 629 tests pass (queues, snapshot, chart).
- 2026-12-22 13:18+00:00: started by the board: arch/bli-012839-tester
- 2026-12-22 13:25+00:00: arch/bli-012839-tester: tester: 7 banner tests pass; full suite has the same 32 failures as main (sandbox, unrelated)
- 2026-12-22 13:26+00:00: arch/test-reviewer-1: review-test started by the pool
- 2026-12-22 13:26+00:00: arch/test-reviewer-1: Sent back: tested 68a971925 predates 103504 (now on main); merge conflicts in tests/test_queues.py. Rebase onto main as the Plan says, resolve, and rerun the banner tests on the rebased head. queues.py auto-merges; banner flows through Snapshot into draw
- 2026-12-22 13:53+00:00: sweep: a build slot is held for it
- 2026-12-22 14:00+00:00: arch/bli-012839-engineer: Rebased onto main as fix/012839-mail-failing-banner-2; 642 tests pass.
- 2026-12-22 14:00+00:00: started by the board: arch/bli-012839-tester was there already
- 2026-12-23 00:39+00:00: held under the human's 2026-12-23 hold; nobody on it
- 2026-12-23 17:29+00:00: started by the board: arch/bli-012839-tester was there already
- 2026-12-23 17:40+00:00: fill: nobody on it: bli-012839-tester has had no session for 10 minutes
- 2026-12-23 18:05+00:00: started by the board: arch/bli-012839-tester was there already
- 2026-12-23 18:15+00:00: fill: nobody on it: bli-012839-tester has had no session for 8 minutes
- 2026-12-23 19:04+00:00: forced: test passed on 18f6434fd (5 banner tests; full suite 32 fails same as main); stage-move refused in todo
- 2026-12-23 19:05+00:00: arch/test-reviewer-2: test-reviewer-2 starts the test review
- 2026-12-23 19:07+00:00: arch/test-reviewer-2: Fail: tested 18f6434fd (12-23 00:28) is behind main and conflicts in tests/test_queues.py; 103504 step 2 and 112554 changed drawing since. Rebase, resolve, rerun banner tests on rebased head, record the tree.
- 2026-12-23 19:39+00:00: sweep: a build slot is held for it
- 2026-12-23 19:40+00:00: arch/bli-012839-engineer: Rebased onto main as fix/012839-mail-failing-banner-3 (ab373dd43); 662 tests pass.
- 2026-12-23 19:45+00:00: started by the board: arch/bli-012839-tester-3 was there already
- 2026-12-23 19:56+00:00: arch/bli-012839-tester-3: tester: rebased ab373dd43: 5 banner tests pass; full suite 1611 pass, 34 fail, all also fail on main (queue_start, roles_done_when, measures, 2 queue_fill)
- 2026-12-23 19:57+00:00: arch/test-reviewer-2: test review started
- 2026-12-23 19:58+00:00: arch/test-reviewer-2: Pass: ab373dd43 (banner-3) merges clean on main 5eac8b592 (tree 12d619d5f); 5 banner tests pass; 34 suite fails all fail on main too; main's only later code change (015328 measures cache) is apart from the banner.
- 2026-12-23 19:58+00:00: passed through human-review, regression (off)
