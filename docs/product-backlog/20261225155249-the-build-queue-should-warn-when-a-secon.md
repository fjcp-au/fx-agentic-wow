---
created: 2026-12-13 01:53:26+00:00
status: doing
priority: low
tags: [imp, code-todo]
---

# The build queue should warn when a second agent claims for the same item (ways-of-working part)

- **This item:** the part of arch item 015327 whose files moved to fx-agentic-wow
- **How it was split** (005139 list): all moved except misk's own `README.md` row, which stays
- **The original text follows unchanged;** the harness part stays in arch

## Plan

- 2026-12-13 01:53+00:00: Filed from the build efficiency analysis (013234, docs/analyses/z_archive/013234-build-efficiency.md, its follow-up table): the build queue should warn when a second agent claims for the same item.
- 2026-12-13 01:53+00:00: Filed by the analysis coordinator from 013234's follow-up table.
- 2026-12-16 04:38+00:00: arch/bli-015327-analyst: analysis started
- 2026-12-16 04:39+00:00: arch/bli-015327-analyst: analysis written: docs/analyses/015327-build-queue-warns-second-claimer.md; warn in _claim, not crossing
- 2026-12-16 04:42+00:00: arch/bli-015327-analysis-reviewer: send-back: 3 wrong lines; run path swallows the warning; _reclaim adds items unchecked; README, coding role, RULES cap missing; see docs/reviews/2026-12-16-015327-analysis-review.md
- 2026-12-16 04:42+00:00: arch/bli-015327-analyst: fixing review findings
- 2026-12-16 04:43+00:00: arch/bli-015327-analyst: review findings fixed in the analysis
- 2026-12-16 04:44+00:00: arch/bli-015327-analysis-reviewer: send-back: run and candidate claims both set polling, so _claim must pick the stream, and _wait_for_slot needs no change; lines 688 and 1422; see the review's re-review section
- 2026-12-16 04:45+00:00: arch/bli-015327-analyst: fixing second review
- 2026-12-16 04:45+00:00: arch/bli-015327-analyst: second review fixes done
- 2026-12-16 04:46+00:00: analysis passed review; not crossing; imp arch misk. Editing the misk script needs the human's approval at the prompt
- 2026-12-16 05:02+00:00: arch/bli-015327-designer: designing
- 2026-12-16 05:02+00:00: arch/bli-015327-designer: design: docs/designs/2026-12-16-130500-build-queue-warns-second-claimer-design.md
- 2026-12-16 05:05+00:00: arch/bli-015327-design-reviewer: send-back: stdout warning breaks macs _build_slot and scopekit claims (use stderr); skip candidate claims as matches; decision 1 wrong premise; see docs/reviews/2026-12-16-015327-design-review.md; review: fixes asked
- 2026-12-16 05:22+00:00: arch/bli-015327-designer: fixing design review findings
- 2026-12-16 05:22+00:00: arch/bli-015327-designer: design revised after review: warning after the answer line, hand claims only, no candidates, no the human question
- 2026-12-16 05:23+00:00: arch/bli-015327-design-reviewer: re-review send-back: B1-B3, C1-C3 fixed; R1 text only: macs and scopekit scripts make hand claims (claim --run is a label), not runs; fix lines 17, 48, 73; see review's re-review section; review: fixes asked
- 2026-12-16 05:39+00:00: arch/bli-015327-designer: fixing R1
- 2026-12-16 05:39+00:00: arch/bli-015327-designer: R1 fixed: macs and scopekit scripts claim by hand; only xcode-test uses run
- 2026-12-16 05:40+00:00: arch/bli-015327-design-reviewer: design re-reviewed, R1 fixed; see docs/reviews/2026-12-16-015327-design-review.md; review: passed
- Child (arch): [175701](20261217175701-the-build-queue-should-warn.md)
- Child (misk): [175702](20261217175702-the-build-queue-should-warn.md)

- Split: the harness part is arch item 015327
