---
created: 2026-12-22 11:43:34+00:00
status: doing
priority: high
tags: [bug, arch, design-todo, app-neither, needs-human]
---

# The board loop's failed mail sends never reach mail-failures.log, so the red banner misses them


- **The fault:** `_board-loop.py` logs a failed send (`:73`, `:77`) only to its service's process log, so 012839's red "Mail failing" banner does not count it
- **The change:** append one line in `mail-failures.log`'s format on each failed send (012839's analysis, "Mail the loop fails to send")
- **Why apart from 012839:** the loop is a safe script, so the change needs the human's OK; and 103504 rewrites the loop first
- **Suggested priority:** high, because the loop's sweep-output mail is the main route to a coordinator, and its failures stay silent
- Split from 012839 by its code review (`docs/reviews/2026-12-22-012839-mail-failing-banner-code-review.md`)


## Plan

- 2026-12-23 15:01+00:00: priority high (no-priority review, the human 01:37): failed board-loop mail stays silent, and that mail is the main route to coordinators (never lose work without knowing)
- 2026-12-23 15:14+00:00: started by the board: arch/bli-114334-investigator
- 2026-12-23 15:15+00:00: arch/bli-114334-investigator: analysis: docs/analyses/2026-12-24-114334-board-loop-failed-mail-reaches-banner-analysis.md; edit send_mail in safe script _board-loop.py (needs the human OK), small, skip design
- 2026-12-23 15:44+00:00: arch/bli-114334-analysis-reviewer: analysis review started
- 2026-12-23 15:48+00:00: arch/bli-114334-analysis-reviewer: send back: 3 loops are sandboxed; retry rate is per pass not per gap; the human's OK needs a Y/N via Tech Lead; why first; style. docs/reviews/2026-12-24-114334-analysis-review.md
- 2026-12-23 16:03+00:00: arch/bli-114334-investigator: fixing the analysis after review
- 2026-12-23 16:06+00:00: arch/bli-114334-investigator: analysis fixed after review
- 2026-12-23 16:14+00:00: arch/bli-114334-analysis-reviewer: re-review of the fixed analysis
- 2026-12-23 16:18+00:00: arch/bli-114334-analysis-reviewer: re-review pass: all findings fixed; Tech Lead must get the human's Y/N (safe script) before code; file the microspace.toml mail cause
- 2026-12-23 16:29+00:00: the human question (coord-design): analysis asks a yes or no before any change to a safe script; held until due, design may be skipped
