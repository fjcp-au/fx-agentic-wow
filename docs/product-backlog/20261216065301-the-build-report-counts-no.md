---
created: 2026-12-16 06:53:01+00:00
status: doing
priority: medium
tags: [imp, arch, code-todo]
---

# The build report counts no failed runs per item


- Once 055008 ships, a `free` line of the slot log (`.macrospace/queues/slots.jsonl`) carries `exit`, the run's exit code
- arch's `docs/build_report.py` doesn't read it, so nobody sees failed runs per item
- The report should count `free` lines with a non-zero `exit` per item, and show lines with no `exit` as unknown
- A candidate's free (`run` is `candidate REPO`) covers several items (`item` plus `also`)
  - The blamed item is in `queues/candidates/candidates.jsonl` (`failed`)
  - So the count takes it from there, rather than blaming every item on the line
- Order: after 055008's misk release is installed, and after 055005 merges into main (both edit `build_report.py`)
- From 215926, merged in here 2026-12-18 05:30+00:00: the report also compares how often bundled claims (several items) rerun against single-item claims, as 055054's bundling analysis asked
- Filed by arch/bli-055008-designer, from [055008's design](../designs/z_archive/2026-12-16-055008-slot-log-exit-code-design.md)


## Plan

- 2026-12-16 06:53+00:00: arch/bli-055008-designer: filed as 055008's follow-up
- 2026-12-16 07:23+00:00: arch/bli-065301-analyst: analysis started
- 2026-12-16 07:25+00:00: arch/bli-065301-analyst: analysis written: docs/analyses/065301-build-report-failed-runs.md; arch only, not crossing
- 2026-12-16 07:30+00:00: arch/bli-065301-analysis-reviewer: send-back: candidate match looks the wrong way in time; slot lines have no also key; frees with no held ran nothing. docs/reviews/2026-12-16-065301-analysis-review.md
- 2026-12-16 07:34+00:00: arch/bli-065301-analyst: fixing review findings
- 2026-12-16 07:41+00:00: analysis fixed (1c727d180)
- 2026-12-16 07:42+00:00: analysis fixed (1c727d180)
- 2026-12-16 07:43+00:00: analysis fixed (1c727d180)
- 2026-12-16 07:43+00:00: analysis fixed (1c727d180)
- 2026-12-16 07:52+00:00: arch/bli-065301-analysis-reviewer: re-review: send back; a lapse (crashed script run) counts as unknown, not nothing; match bound and line 105 (review file, Re-review of round 2)
- 2026-12-16 07:53+00:00: arch/bli-065301-analyst: fixing round 2 findings
- 2026-12-16 07:53+00:00: arch/bli-065301-analyst: round 2 fixed: lapses count unknown, candidate match bounded, free with no label explained
- 2026-12-16 07:54+00:00: analysis passed re-review (940d39511); misk/arch build report; designer: line 70 vs 71 (only lines that carry held), add the lapse rule to 'What to count' (105-115), keep one total (1208 vs 1211 at 54 and 68)
- 2026-12-16 08:05+00:00: arch/bli-065301-designer: design written: docs/designs/2026-12-16-155800-065301-build-report-failed-runs-design.md; arch only, not crossing, no decisions for the human; consistent with 055009's design
- 2026-12-16 07:58+00:00: arch/bli-065301-designer: designing
- 2026-12-16 07:58+00:00: arch/bli-065301-designer: design written: docs/designs/2026-12-16-155800-065301-build-report-failed-runs-design.md
- 2026-12-16 08:04+00:00: arch/bli-065301-design-reviewer: design review: fixes asked; stopped runs, heavy runs under a joined claim, wrong skill line, 055009 shared lines, order. docs/reviews/2026-12-16-065301-design-review.md; review: fixes asked
- 2026-12-16 08:25+00:00: arch/bli-065301-designer: design revised for review findings D1-D4 and cogency C1-C4; ready for re-review
- 2026-12-16 08:22+00:00: arch/bli-065301-designer: revising design after review
- 2026-12-16 08:32+00:00: arch/bli-065301-design-reviewer: design re-review (906a6630a): D1-D4 and C1-C4 fixed; three minor notes, no send-back. docs/reviews/2026-12-16-065301-design-review.md, Re-review; review: passed
- 2026-12-18 05:28+00:00: tech-lead: 215926 merged in: the report also compares reruns of bundled claims against single-item claims

## The human's words

- None on this item
