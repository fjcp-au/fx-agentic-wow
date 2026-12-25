---
created: 2026-12-13 01:53:25+00:00
status: doing
priority: low
tags: [imp, arch, code-todo]
---

# Non-Swift quick checks should claim one build slot, not both


## Plan

- 2026-12-13 01:53+00:00: Filed from the build efficiency analysis (013234, docs/analyses/z_archive/013234-build-efficiency.md, its follow-up table): quick non-Swift checks claim size 2 and take both slots; they should claim size 1.
- 2026-12-13 01:53+00:00: Filed by the analysis coordinator from 013234's follow-up table.
- 2026-12-16 04:36+00:00: arch/bli-015326-analyst: analysing
- 2026-12-16 04:36+00:00: arch/bli-015326-analyst: Rule already says size 1 for non-Swift; add the size 1 case to the coding role and macrospace AGENTS.md
- 2026-12-16 04:39+00:00: arch/bli-015326-analysis-reviewer: sent back: wrong claim on 013234 section 6; approval judged on sandbox not 11:45 rule; size 1 wording must cover every other run (docs/reviews/2026-12-16-015326-analysis-review.md)
- 2026-12-16 04:39+00:00: arch/bli-015326-analyst: fixing review findings
- 2026-12-16 04:40+00:00: arch/bli-015326-analyst: Fixed review findings: scope, approval test, wording, newer evidence
- 2026-12-16 04:43+00:00: arch/bli-015326-analysis-reviewer: re-review passed at 676df43f6 (docs/reviews/2026-12-16-015326-analysis-review.md); stage-move refused, design todo full
- 2026-12-16 04:41+00:00: analysis passed review; not crossing; imp arch. Design: cite the slot log by full path .macrospace/queues/slots.jsonl. Wording is a clarification, so no Y/N for the human; lead-arch told after
- 2026-12-16 05:22+00:00: arch/bli-015326-designer: designing
- 2026-12-16 05:23+00:00: arch/bli-015326-designer: Design written: docs/designs/2026-12-16-015326-non-swift-quick-checks-one-slot-design.md (add size 1 bullet to two AGENTS.md; no decision for the human)
- 2026-12-16 05:26+00:00: arch/bli-015326-design-reviewer: sent back: after-check tool can't show size; rollout timing wrong (symlinked, next turn); split 2 semicolon bullets; reword "every other" (docs/reviews/2026-12-16-015326-design-review.md); review: fixes asked
- 2026-12-16 05:41+00:00: arch/bli-015326-designer: fixing design review findings
- 2026-12-16 05:42+00:00: arch/bli-015326-designer: Design fixed for review D1, D2, C1, C2 (docs/reviews/2026-12-16-015326-design-review.md)
- 2026-12-16 05:42+00:00: arch/bli-015326-design-reviewer: re-review passed at design sha caf5828289fd (docs/reviews/2026-12-16-015326-design-review.md); start refused, code todo full; review: passed
