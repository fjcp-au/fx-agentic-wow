---
created: 2026-12-22 22:37:15+00:00
status: doing
priority: medium
tags: [imp, crossing, by-hand, code-todo, app-neither, needs-human]
---

# The board's measures can't show 164844's check: released per hour is not like for like, and nothing counts faults found in use (ways-of-working part)

- **This item:** the part of arch item 223715 whose files moved to fx-agentic-wow
- **How it was split** (005139 list): queue code and docs moved; the stay part is only wow-design.md lines mailed to flow-lead
- **The original text follows unchanged;** the harness part stays in arch

## Plan

- 2026-12-22 22:37+00:00: From wow (mail 220037). 164844's check was due 2026-12-22: 'items released per hour rise above the baseline, and faults found in use don't'. It could not be shown (wow-design.md, Checks of the move, e752f7e). Gap 1: measures.txt counts items only from 12-18 (003959), so the weeks before are not comparable: 2.40 an hour for 12-14, against 2.40 and 2.82 before. Recount the earlier weeks the same way. Gap 2: nothing counts faults found in use. A count of bug items filed against a released item would do. Suggested priority: medium (the human sets it).
- 2026-12-23 15:22+00:00: priority medium (no-priority review, the human 01:37): needed to judge the human's 164832 move, but only a measure; nothing broken
- 2026-12-23 15:55+00:00: arch/bli-223715-analyst: analysis in docs/analyses/2026-12-24-223715-board-measures-and-164844-check.md. Gap 1 is already one rule for every week (the 12-18 change comes with 003959's recount), so no work beyond 003959. Gap 2 needs a `fault-of-ID` tag set by whoever files a bug about a released item; faults count only from when the tag starts. Needs the human's yes for the tag.
- 2026-12-23 15:49+00:00: arch/coord-analysis: analysis already written, coordinator move
- 2026-12-23 15:51+00:00: arch/coord-analysis: analysis written
- 2026-12-23 15:56+00:00: arch/bli-223715-analysis-reviewer: analysis review started (analysis file is in docs/analyses/z_archive/, uncommitted)
- 2026-12-23 15:59+00:00: arch/bli-223715-analysis-reviewer: send back: file in z_archive and uncommitted; done-when can't be met (no fault history); the human question not Y/N with recommendation; tags miss misk wow. docs/reviews/2026-12-24-223715-analysis-review.md
- 2026-12-23 16:16+00:00: arch/bli-223715-analyst: fixing the analysis review's findings
- 2026-12-23 16:19+00:00: arch/bli-223715-analyst: review findings fixed; analysis moved, tags misk wow crossing, one yes/no for the human
- 2026-12-23 16:35+00:00: analysis review passed (a86eef058); moved by coordinator, lock refused the reviewer
- 2026-12-23 16:48+00:00: started by the board: arch/bli-223715-designer
- 2026-12-23 16:49+00:00: arch/bli-223715-designer: design in docs/designs/2026-12-24-223715-faults-found-in-use-measure-design.md: one tag fault-of-ID, a faults/100 column from the rule's start, wow lines corrected by mail; tags by-hand, wow dropped (doc lines only). Needs the human's Y/N before code. Analysis review's small notes (semicolons, 785) are in the analysis's archived copy; the design uses 785
- 2026-12-23 16:50+00:00: arch/bli-223715-designer: design ready: docs/designs/2026-12-24-223715-faults-found-in-use-measure-design.md (fault-of-ID tag, faults/100 column); needs the human's Y/N before code
- 2026-12-23 16:52+00:00: the human question (coord-design): Y/N on the fault-of-ID tag for faults found in use (recommendation: yes). Flag needs-human at review-design-done, not before. Set wait-on 003959 at code if not merged.
- 2026-12-23 20:46+00:00: started by the board: arch/bli-223715-design-reviewer
- 2026-12-23 20:47+00:00: arch/bli-223715-design-reviewer: design review: drop check reads a status the history often lacks (read item files instead); derive the start from the first fault-of tag, as staged/asked, not FAULTS_FROM; wow row 164829 text differs; stale refs. docs/reviews/2026-12-24-223715-design-review.md; review: fixes asked
- 2026-12-23 20:47+00:00: arch/bli-223715-design-reviewer: design review: fixes asked; read item files for status, derive start from first fault-of tag; docs/reviews/2026-12-24-223715-design-review.md
- 2026-12-23 20:48+00:00: started by the board: arch/bli-223715-designer was there already
- 2026-12-23 20:49+00:00: arch/bli-223715-designer: design review's fixes made: bugs read from item files (stamp, status, tags), start from the first fault-of tag as staged/asked (FAULTS_FROM dropped), wow rows given old and new text each, refs at 5ac834d6a, size 6 code files
- 2026-12-23 20:50+00:00: arch/bli-223715-designer: review's fixes made: bugs from item files, start from first fault-of tag (9d10ad92d)
- 2026-12-23 21:59+00:00: started by the board: arch/bli-223715-design-reviewer was there already
- 2026-12-23 22:00+00:00: arch/bli-223715-design-reviewer: design re-review of 9d10ad92d: all findings fixed; docs/reviews/2026-12-24-223715-design-review.md; the human's Y/N on the tag still owed before code; review: passed
- 2026-12-23 22:00+00:00: arch/bli-223715-design-reviewer: design re-review passed (9d10ad92d); the human's Y/N on fault-of tag still owed before code
- 2026-12-23 22:02+00:00: started by the board: arch/bli-223715-arch-reviewer
- 2026-12-23 22:05+00:00: arch/bli-223715-arch-reviewer: arch review passed (layering, cross-repo); docs/reviews/2026-12-24-223715-arch-review.md. For the code engineer, no new round: help line is queues.py:697 and misk _queues.py:625; comment that faulted reads git (an uncommitted first tag counts nowhere); match 14-digit ids first or note the 6-digit collision limit
- 2026-12-23 22:02+00:00: arch/bli-223715-arch-reviewer: arch review passed: layering and cross-repo agree; 3 small notes for code in the Plan; docs/reviews/2026-12-24-223715-arch-review.md
- 2026-12-23 22:05+00:00: tech-lead 09:05: the human question held (fault-of-<ID> tag on bugs about released items, counted from the rule's start, no back-fill; rec yes): code is immediate-only and this is medium, so asked when code opens for medium.

- Split: the harness part is arch item 223715
