---
created: 2026-12-15 13:59:50+00:00
status: doing
priority: medium
tags: [imp, ux, crossing, arch, misk, code-todo]
---

# A stage's on and off switch should use clearer words (e.g. engaged or skipped), so off can't be read as closed


## Plan

- The human decided it at 13:58 UTC, medium, through wow/wow-lead (wow's `docs/wow-design.md`, Decisions, 13:58 UTC)
- **The final words need the human's approval before it ships:** the design or review proposes them, and lead-arch asks him once, as a yes or no
- 2026-12-15 14:14+00:00: arch/bli-135950-analyst: starting analysis
- 2026-12-15 14:15+00:00: arch/bli-135950-analyst: analysis written, crossing, one question for the human on the final words
- 2026-12-15 14:18+00:00: Review sent it back (7 findings)
- 2026-12-15 14:18+00:00: arch/bli-135950-analyst: fixing review findings
- 2026-12-15 14:19+00:00: arch/bli-135950-analyst: review findings fixed
- 2026-12-15 14:21+00:00: Analysis passed; crossing, so review arch next
- 2026-12-16 23:36+00:00: arch/bli-135950-designer: starting design
- 2026-12-16 23:45+00:00: arch/bli-135950-designer: design written: docs/designs/2026-12-17-135950-stage-engaged-skipped-design.md (words need the human's Y/N; default yes); review: not yet
- 2026-12-16 23:37+00:00: arch/bli-135950-designer: design written; command stage STAGE engaged|skipped, key kept, 2 repos
- 2026-12-16 23:37+00:00: forced: arch/bli-135950-design-reviewer: started past a full review-arch todo (11 of 4), on the human 07:33: 'follow the limits, get them through'
- 2026-12-16 23:40+00:00: arch/bli-135950-design-reviewer: design review: fixes asked (4 design, 4 cogency): docs/reviews/2026-12-17-135950-design-review.md
- 2026-12-16 23:40+00:00: arch/bli-135950-design-reviewer: design and cogency review of docs/designs/2026-12-17-135950-stage-engaged-skipped-design.md, findings in docs/reviews/2026-12-17-135950-design-review.md; review: fixes asked
- 2026-12-16 23:49+00:00: arch/bli-135950-designer: fixing design review findings


- 2026-12-16 23:55+00:00: arch/bli-135950-designer: design fixed per review (D1 to D4, cogency); no default on the words, nothing merges before the human's yes
- 2026-12-16 23:49+00:00: arch/bli-135950-designer: design fixed per review: no default, no alias, messages listed
- 2026-12-16 23:52+00:00: arch/bli-135950-design-reviewer: re-review of the design at 33150128d
- 2026-12-16 23:52+00:00: arch/bli-135950-design-reviewer: re-review of 33150128d, D1 to D4 and cogency fixed; nits N1 to N4 for the designer to fix in place, no re-review; review: passed
- 2026-12-16 23:52+00:00: arch/bli-135950-design-reviewer: re-review passed; nits N1-N4 fixed in place by the designer, no re-review
- 2026-12-16 23:54+00:00: forced: arch/bli-135950-arch-reviewer: forced start past full code todo (283 of 4), per the human 07:33 'follow the limits, get them through'
- 2026-12-16 23:54+00:00: 2026-12-16 23:54+00:00 lead-arch: Y/N for the human held until he's back: the new words 'engaged' and 'skipped' for a stage's on/off switch (recommendation yes); nothing merges before he answers.
- 2026-12-16 23:56+00:00: arch/bli-135950-arch-reviewer: arch review: fixes asked (A1 022701 conflict, A2 toml comment lost on write, A3, A4): docs/reviews/2026-12-17-135950-arch-review.md
- 2026-12-16 23:56+00:00: arch/bli-135950-arch-reviewer: arch review of 8219b17fc: A1 022701 moves the switch to the queues tool and edits the same lines, A2 queues.toml comment lost on write (queues.py:769), A3 board word flips until install, A4 misk README pin; docs/reviews/2026-12-17-135950-arch-review.md; review: fixes asked
- 2026-12-17 00:12+00:00: arch/bli-135950-designer: fixing arch review findings
- 2026-12-17 00:12+00:00: arch/bli-135950-designer: design fixed per arch review: 022701 order, comment dropped, board flip, README pin
- 2026-12-17 00:12+00:00: arch review fixes A1 to A4 done; re-review
- 2026-12-17 00:13+00:00: arch/bli-135950-design-reviewer: re-review of a987f27e5 (arch review A1 to A4 fixes)
- 2026-12-17 00:14+00:00: arch/bli-135950-design-reviewer: re-review 2 of a987f27e5 (A1 to A4 fixed); nits R1, R2 for the designer to fix in place before review arch: docs/reviews/2026-12-17-135950-design-review.md; review: passed
- 2026-12-17 00:14+00:00: arch/bli-135950-design-reviewer: re-review 2 passed: A1 to A4 fixed; nits R1, R2 to fix in place before review arch
- 2026-12-17 00:21+00:00: design review passed (re-review 2); crossing, so review-arch next
- 2026-12-17 00:22+00:00: arch/bli-135950-arch-reviewer: arch re-review started (A1 to A4)
- 2026-12-17 00:22+00:00: arch/bli-135950-arch-reviewer: arch re-review passed at eb0d12a0b: A1 to A4, R1, R2 fixed; the human's Y/N on the words still open
- 2026-12-17 00:22+00:00: arch/bli-135950-arch-reviewer: arch re-review of eb0d12a0b: A1 to A4 and R1, R2 fixed; docs/reviews/2026-12-17-135950-arch-review.md; review: passed
- 2026-12-17 00:29+00:00: the human 2026-12-17 00:27+00:00 (ask-human): "Y" to "Should a stage's on/off switch use the words engaged and skipped?" (line: stage regression skipped / stage regression engaged). Words approved; it may merge once its reviews pass.
- 2026-12-17 00:30+00:00: the human said Y at 08:27 to engaged and skipped (via lead-arch); design passed design and arch review
- 2026-12-17 05:03+00:00: 043217 (in design) moves pass_over_off's body, its caller in sweep_writes and the off read into docs/queue_sweep.py (misk _queue_sweep.py); whichever of 135950 and 043217 merges second rebases on the other, and if 043217 is first, rename them there too: rg -nw 'pass_over_off|off' docs/queue_sweep.py must find nothing (docs/designs/2026-12-17-043217-move-sweep-writes-design.md, When)
- 2026-12-17 05:22+00:00: arch/bli-050942-designer: 050942 moves held_at_install into docs/queue_notices.py, where it reads self.queues.off; if 050942 reaches main first, this item's rebase renames that read too (no git conflict shows it): rg -n '\.off\b' docs/queue_notices.py must find nothing; see 050942's design, "When"
- 2026-12-17 05:45+00:00: arch/bli-053123-designer: 053123's design (docs/designs/2026-12-17-134500-pause-moves-to-todo-design.md, 'Order') edits the same queues.py code; merge order is set there: 032937 and 045015 first, 053123 before 014304, 043217, 135950
- 2026-12-17 06:16+00:00: arch/bli-054930-designer: 054930 moves the picture classes (Entry, Snapshot, Board, Chart and the rest) from docs/queues.py to docs/queue_pictures.py, and goes first unless this item is in code-doing by then; after it merges, this item's Board and Chart edits go in queue_pictures.py (misk _queue_pictures.py). See docs/designs/2026-12-17-054930-move-pictures-design.md, When
- Child (arch): [175716](20261217175716-a-stage-s-on-and.md)
- Child (misk): [175717](20261217175717-a-stage-s-on-and.md)
- 2026-12-18 02:42+00:00: arch/bli-022055-designer: 022055 (immediate) edits code this item moves (is_held, column_breach, rest_paused, sweep_writes, _move, Snapshot and the board): 022055 merges first; rebase on it and carry its names (WAITING, WAITS_ON, is_waiting, waits_on, rest_held, clear_waits, wait-on, Queues.is_released); see docs/designs/z_archive/2026-12-18-022055-waits-on-item-rests-in-todo-design.md, Order with other items

## The change

- Rename the words of `queues.py active STAGE on|off` (054810) in `queues.py`, the chart, the board and the docs
- "Off" means items pass straight over the stage without entering it; it must not read as "closed", which is a threshold with items waiting in front of the stage
- Candidates from the human: "active or skipped", "engaged or skipped"


## The human's words

- 2026-12-15 13:58+00:00 (relayed by wow/wow-lead): "On and off is not great words ... medium priority improvement to change those words ... active or skipped, I guess ... engaged or skipped ... We can probably decide we can think of some good words during the the review process. Maybe make a note that the words need my final approval"
- 2026-12-15 13:58+00:00, on the regression stage: "So what I'm asking for then is for the regression stage to be off for the time being"
