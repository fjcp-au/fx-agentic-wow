---
created: 2026-12-08 04:47:59+00:00
status: doing
priority: low
tags: [bug, misk, code-todo]
---

# build-queue claim: claiming again on a waiting claim does not re-rank its priority


## Problem

- Found in regression round 5 (040716), 2026-12-08 12:47: `build-queue claim ITEM --priority immediate` on a waiting claim made at `top` answers waiting but `show` still reads `top` (maha tried twice, scki three times)
- The tool's docs say claiming again renews and re-ranks
- Workaround: `free`, then `claim` again (loses the claim's age)


## Merged in: [[20261216043342-build-queue-help-says-a]]

- **Merged:** 2026-12-22, on the human's yes to the low-priority review (`docs/analyses/2026-12-22-low-priority-review.md`)
- **Also fix the help wording:** build-queue's help says a claim made again keeps its own priority, which reads as ignoring a given priority; say that claiming again re-ranks to the priority given
- **Filed from** this item's analysis (2026-12-16 04:33+00:00); a change to the script's text needs the human's approval, as for the script itself

## Plan

- Reproduce, then re-rank on a renewed waiting claim
- A change to the script needs the human's approval (safe-scripts, misk)
- Priority is the human's to set; filed low, he may raise it
- 2026-12-08 04:48+00:00: bug found in round 5; low until the human sets it
- 2026-12-16 04:27+00:00: arch/bli-044759-analyst: analysis started
- 2026-12-16 04:28+00:00: arch/bli-044759-analyst: Already fixed on main by 212337 (1c94814, v1.80.1) with tests; recommend close, no script change.
- 2026-12-16 04:32+00:00: arch/bli-044759-analysis-reviewer: send-back: cited test 2020 has no rival waiting claim, so it does not show re-ranking; 025425 and docs claims wrong; see docs/reviews/2026-12-16-044759-analysis-review.md
- 2026-12-16 04:33+00:00: arch/bli-044759-analyst: fixing review findings
- 2026-12-16 04:33+00:00: arch/bli-044759-analyst: Fixed review findings: fix is real, add a rival test, then close; help wording filed as 043342.
- 2026-12-16 04:35+00:00: analysis passed review; not crossing; test-only change then close. Engineer: also assert the raised claim's priority in queue.claims()
- 2026-12-16 04:45+00:00: arch/bli-044759-designer: design started
- 2026-12-16 04:50+00:00: arch/bli-044759-designer: design at docs/designs/2026-12-16-124900-build-queue-reclaim-priority-test-design.md (test only)
- 2026-12-16 04:45+00:00: arch/bli-044759-designer: design written: one missing test, no code
- 2026-12-16 04:47+00:00: arch/bli-044759-design-reviewer: send-back: test is right; fix edge-case reasons, pick edit vs sibling, exact -k, where it passes; see docs/reviews/2026-12-16-044759-design-review.md; review: fixes asked
- 2026-12-16 05:03+00:00: arch/bli-044759-designer: fixing design review findings
- 2026-12-16 05:03+00:00: arch/bli-044759-designer: review findings fixed
- 2026-12-16 05:04+00:00: arch/bli-044759-design-reviewer: re-review passed (start refused, code todo full); see docs/reviews/2026-12-16-044759-design-review.md; review: passed
- 2026-12-22 00:14+00:00: Merged in 043342: low-priority review (docs/analyses/2026-12-22-low-priority-review.md), the human's yes 2026-12-22 00:04+00:00; what it adds is in this item's body
