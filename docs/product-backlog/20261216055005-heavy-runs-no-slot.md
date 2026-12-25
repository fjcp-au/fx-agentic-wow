---
created: 2026-12-16 05:50:05+00:00
status: doing
priority: medium
tags: [imp, arch, code-todo]
---

# Heavy build and test runs take no build-queue slot


- Some heavy build and test runs take no build-queue slot, and nothing reports them
- Found by the build-efficiency analysis, [053322](../analyses/z_archive/053322-build-efficiency.md) "Builds outside the rules" and "Fixes to file"


## Plan

- Report runs without a slot from the audit log; never block them, as the human decided for 164847 (2026-12-14 10:57 and 11:48)
- 053323 covers refusing a claim in code; release-gate and cargo keep claiming by hand (164847)
- 2026-12-16 05:51+00:00: arch/bli-055005-analyst: analysis started
- 2026-12-16 05:53+00:00: arch/bli-055005-analyst: analysis in docs/analyses/055005-heavy-runs-no-slot.md; marked crossing (arch, misk)
- 2026-12-16 05:59+00:00: arch/bli-055005-analysis-reviewer: send back: isos release builds hold no slot, heavy list misses macs/isos tools, report not in the human's 164847 answers; docs/reviews/2026-12-16-055005-analysis-review.md
- 2026-12-16 06:00+00:00: arch/bli-055005-analyst: fixing the review findings
- 2026-12-16 06:01+00:00: arch/bli-055005-analyst: review findings fixed in docs/analyses/055005-heavy-runs-no-slot.md
- 2026-12-16 06:03+00:00: arch/bli-055005-analysis-reviewer: re-review after the analyst's fixes in 041d51dce
- 2026-12-16 06:04+00:00: arch/bli-055005-analysis-reviewer: re-review of 1b63ecfc5 (report in build_report.py, tags imp arch)
- 2026-12-16 06:05+00:00: arch/bli-055005-analysis-reviewer: pass on 1b63ecfc5: report in arch docs/build_report.py, tags imp arch. Correction to Plan line 17: the basis is 164847's check (line 49), not the human's answers. Review doc, re-review section
- 2026-12-16 06:05+00:00: arch/bli-055005-designer: designing
- 2026-12-16 06:06+00:00: arch/bli-055005-designer: design in docs/designs/2026-12-16-055005-heavy-runs-no-slot-design.md (cogency pass and layering check done by author; review pending)
- 2026-12-16 06:07+00:00: arch/bli-055005-designer: design in docs/designs/2026-12-16-055005-heavy-runs-no-slot-design.md; no decisions for the human
- 2026-12-16 06:11+00:00: arch/bli-055005-design-reviewer: send back: watcher line recounts runs (--since needs a time), size not counted, semicolon chains, 3 cogency fixes; docs/reviews/2026-12-16-055005-design-review.md; review: fixes asked
- 2026-12-16 06:27+00:00: arch/bli-055005-designer: fixing review findings B1-B3
- 2026-12-16 06:27+00:00: arch/bli-055005-designer: design review findings B1-B3 and cogency fixes made
- 2026-12-16 06:28+00:00: arch/bli-055005-design-reviewer: re-review of 63c7c2e52 passes; start refused (code todo full), coord-design to move it; docs/reviews/2026-12-16-055005-design-review.md; review: passed


## The change

- To be designed


## The human's words

- None on this item; priority medium by default (an improvement he hasn't set)
