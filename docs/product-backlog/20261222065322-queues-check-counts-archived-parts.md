---
created: 2026-12-22 06:53:22+00:00
status: doing
priority: medium
tags: [bug, arch, misk, code-todo, app-neither]
---

# queues check says a repo has no child yet when its archived part is done


## Plan

- 2026-12-22 06:53+00:00: Filed for wow/flow-lead (2026-12-22 06:53+00:00). What happens: queues check reports '<repo> have no child yet -> split' for a parent whose part for that repo is done and archived (in z_archive/, tagged parent-ID). Seen 17:34: 053359 (mitp, mito, scki, macs; parts 175820 to 175823 archived), 080027, 103856, 135300, 004847. Acting on it at 17:45 made duplicate parts, closed or being closed by coord-code. Outcome wanted: the check counts archived parts, so it asks for a split only when a repo truly has no part.
- 2026-12-23 14:46+00:00: Analysis: docs/analyses/065322-queues-check-counts-archived-parts.md (cause: ItemCache globs *.md so archived parts are invisible to unfiled_repos; fix: count z_archive parts)
- 2026-12-23 14:46+00:00: arch/bli-065322-investigator: board's move to doing is missing from the item tag
- 2026-12-23 14:48+00:00: arch/bli-065322-investigator: analysis written: archived parts invisible to unfiled_repos; fix by counting z_archive parts
- 2026-12-23 15:24+00:00: arch/bli-065322-analysis-reviewer: analysis review started
- 2026-12-23 15:28+00:00: arch/bli-065322-analysis-reviewer: send back: misk's copy (_queues.py:2637, _queue_check.py:517) has the same gap and runs the installed check; add misk tag and split step; name revision
- 2026-12-23 15:54+00:00: started by the board: arch/bli-065322-investigator was there already
- 2026-12-23 15:57+00:00: sweep: its agent is gone (no package bli-065322-analyst)
- 2026-12-23 17:03+00:00: analysis revised for review
- 2026-12-23 17:56+00:00: started by the board: arch/bli-065322-analysis-reviewer was there already
- 2026-12-23 18:01+00:00: re-review, focused (commit faaed7726 against the two findings): for the designer, name misk's tests (tests/queue_code/) beside arch's, and the revisions the line numbers were read at (arch c062b205d, misk 8aeb8ed)
- 2026-12-23 18:01+00:00: arch/bli-065322-analysis-reviewer: re-review passes: misk copy covered (lines checked); designer to name misk tests and revisions (Plan line); review 81a0e28e0
- 2026-12-23 18:04+00:00: Design: docs/designs/065322-queues-check-counts-archived-parts-design.md (archived-parts helper; arch then misk; set wait-on at code)
- 2026-12-23 18:05+00:00: forced: design done, designer's pass did not land
- 2026-12-23 18:07+00:00: started by the board: arch/bli-065322-designer
- 2026-12-23 18:10+00:00: sweep: its agent is gone (no package bli-065322-design-reviewer)
- 2026-12-23 19:32+00:00: started by the board: arch/bli-065322-design-reviewer
- 2026-12-23 19:33+00:00: arch/bli-065322-design-reviewer: design review (d736349ef): docs/reviews/2026-12-24-065322-design-review.md; missing header and order, dropped-part close drops a parent, all-archived parents (053359) never close; review: fixes asked
- 2026-12-23 19:33+00:00: arch/bli-065322-design-reviewer: fixes asked: design header/order; dropped-part close drops parent; all-archived parents (053359) stay open; drop cost branch; one z_archive constant. docs/reviews/2026-12-24-065322-design-review.md
- 2026-12-23 19:34+00:00: started by the board: arch/bli-065322-designer was there already
- 2026-12-23 19:35+00:00: arch/bli-065322-designer: design revised for the review's findings
- 2026-12-23 19:37+00:00: started by the board: arch/bli-065322-design-reviewer was there already
- 2026-12-23 23:20+00:00: forced: design review fixes asked; reviewer's send-back did not land
- 2026-12-23 23:21+00:00: started by the board: arch/bli-065322-designer was there already
- 2026-12-23 23:21+00:00: arch/bli-065322-designer: fixes already made in a7e0843d9 (all five findings); passing again for re-review
- 2026-12-23 23:25+00:00: started by the board: arch/bli-065322-design-reviewer was there already
- 2026-12-23 23:27+00:00: arch/bli-065322-design-reviewer: re-review of a7e0843d9 passes; engineer notes: put ARCHIVE in backlog.py as its one home; queues check won't list stuck parents (see review); review: passed
- 2026-12-23 23:27+00:00: arch/bli-065322-design-reviewer: re-review of a7e0843d9 passes; two notes for the engineer in docs/reviews/2026-12-24-065322-design-review.md
- Child (arch): [232903](20261223232903-queues-check-says-a-repo.md)
- Child (misk): [232904](20261223232904-queues-check-says-a-repo.md)
