---
created: 2026-12-13 01:53:25+00:00
status: doing
priority: medium
tags: [imp, code-todo]
---

# The build queue's slot log should record each run's result and commit (ways-of-working part)

- **This item:** the part of arch item 015325 whose files moved to fx-agentic-wow
- **How it was split** (005139 list): build-queue moved; macs and isos heavy scripts stay
- **The original text follows unchanged;** the harness part stays in arch

## Plan

- 2026-12-13 01:53+00:00: Filed from the build efficiency analysis (013234, docs/analyses/z_archive/013234-build-efficiency.md, its follow-up table): the slot log should record each run's result and commit, so wasted reruns can be counted. Do this first of the follow-ups.
- 2026-12-13 01:53+00:00: Filed by the analysis coordinator from 013234's follow-up table.
- 2026-12-13 01:53+00:00: arch/bli-015325-analyst: analysis started
- 2026-12-13 01:56+00:00: arch/bli-015325-analyst: analysis in docs/analyses/015325-slot-log-result-and-commit.md (revised after the review: `free` reads the commit itself through MICA_CWD, no y/N parked)
- 2026-12-13 01:56+00:00: arch/bli-015325-analyst: analysis done: docs/analyses/015325-slot-log-result-and-commit.md, commit ea8ff8a2e; small change, keep high, one open y/N parked in Plan
- 2026-12-13 01:56+00:00: arch/bli-015325-analysis-reviewer: analysis review started
- 2026-12-13 01:59+00:00: arch/bli-015325-analysis-reviewer: Changes: hand-run commit must come from MICA_CWD (scripts start at root), hand-claim script runs lose result, tool front matter needs params, sizes disagree; see docs/reviews/2026-12-13-015325-analysis-review.md
- 2026-12-13 01:59+00:00: arch/bli-015325-analyst: fixing review changes
- 2026-12-13 02:00+00:00: arch/bli-015325-analyst: review fixes done, commit a8a0b6182: MICA_CWD checkout, hand-claim script runs, tool params, one size, minors, Plan stamp
- 2026-12-13 02:01+00:00: arch/bli-015325-analysis-reviewer: re-review of the fixed analysis (a8a0b6182) started
- 2026-12-13 02:02+00:00: arch/bli-015325-analysis-reviewer: Pass: all findings fixed; design notes: free must survive a refused MICA_CWD, scripts should pass the dirty-tree hash; review commit 974e4b864
- 2026-12-13 02:02+00:00: gate: passed to code: free takes --result pass|fail|stopped and --commit; without --commit build-queue reads HEAD through follow_caller() (MICA_CWD) and records commit, checkout and a dirty-tree diff hash; report counts reruns; macs _build_slot.py and isos xcode-test.py pass both on their own claims and print them on a hand claim; the coding role says free with --result. Defaults taken: no y/N parked; a timeout or stop records stopped; old lines count as unknown; misk installs first (or the scripts retry free without the flags). Reviewer's notes for code: free must still succeed when MICA_CWD is refused or not a git dir, and the scripts pass the diff hash too. Joins the 004847 and 002535 misk edit only if in time, never holding them back. Tags add macs and isos. High kept.
- 2026-12-16 07:36+00:00: coord-code: 063425's designer recommends dropping --result and the macs _build_slot.py part, since 055008's and 063425's --exit is the same fact; amend this plan when it is briefed (coord-design 15:27)
- 2026-12-16 07:49+00:00: isos part moot (071321): isos main has no BuildSlot or free(); read 071321's analysis before code

- Split: the harness part is arch item 015325
