---
created: 2026-12-16 07:13:20+00:00
status: doing
priority: medium
tags: [imp, code-todo]
---

# arch's code-reviewer role folder reaches almost no reviewer: fold it into review or delete it (ways-of-working part)

- **This item:** the part of arch item 071322 whose files moved to fx-agentic-wow
- **How it was split** (005139 list): role files and tests moved; role memory and reviewer notes stayed in arch
- **The original text follows unchanged;** the harness part stays in arch

From 053323's arch review and coord-design (2026-12-16 07:10+00:00): almost every `bli-ID-code-reviewer` runs the macrospace `review` role (`macrospace/roles/review/AGENTS.md`). arch's `.microspace/roles/code-reviewer/` reaches 1 package of 130, and 16 code reviewers were started as `coding`.

## Plan

- Fold what `.microspace/roles/code-reviewer/` says into `macrospace/roles/review/`, or delete it if `review` already covers it.
- Check the coordinators' start rule names `review` for code reviewers (061703 fixes the analysis reviewers).
- Instructions only.
- 2026-12-16 07:23+00:00: arch/bli-071322-analyst: analysis started
- 2026-12-16 07:24+00:00: arch/bli-071322-analyst: analysis written: docs/analyses/071322-code-reviewer-role-folder.md (fold into review, delete folder; no the human decision)
- 2026-12-16 07:30+00:00: send-back: see docs/reviews/2026-12-16-071322-analysis-review.md
- 2026-12-16 07:32+00:00: arch/bli-071322-analyst: fixing review findings
- 2026-12-16 07:34+00:00: arch/bli-071322-analyst: analysis round 2: review findings F1-F8 fixed
- 2026-12-16 07:48+00:00: analysis passed re-review (434a87245); code stage: write role-reference 285/288 as 'the item's coordinator copied'; deleting the folder's config.toml needs the human's sandbox approval; misk follow-up for SKILL.md:227 is in 071323
- 2026-12-16 08:47+00:00: arch/bli-071322-designer: design started
- 2026-12-16 08:58+00:00: arch/bli-071322-designer: design written: docs/designs/2026-12-16-165500-071322-code-reviewer-role-folder-design.md; no decisions for the human; sandbox approval at code stage for deleting config.toml; merge after 061703
- 2026-12-16 08:49+00:00: arch/bli-071322-designer: design written: moves 3 folder-only items into review/AGENTS.md, deletes folder; 1 repo, no decisions
- 2026-12-16 23:35+00:00: forced: arch/bli-071322-design-reviewer: forced past full code todo, per the human 07:33 'follow the limits, get them through'; design and cogency review started
- 2026-12-16 23:38+00:00: arch/bli-071322-design-reviewer: design and cogency review: docs/reviews/2026-12-17-071322-design-review.md (D1-D3, C1 must fix; D4-D6, C2 minor); review: fixes asked
- 2026-12-16 23:38+00:00: arch/bli-071322-design-reviewer: send-back: see docs/reviews/2026-12-17-071322-design-review.md (D1-D3, C1 must fix)
- 2026-12-16 23:50+00:00: arch/bli-071322-designer: design fixes per review started
- 2026-12-17 00:00+00:00: arch/bli-071322-designer: design round 2: D1-D6, C1, C2 fixed (docs/reviews/2026-12-17-071322-design-review.md); 061703 merges first, no fallback
- 2026-12-16 23:51+00:00: arch/bli-071322-designer: design round 2: review findings fixed; 061703 merges first
- 2026-12-16 23:54+00:00: arch/bli-071322-design-reviewer: re-review of round 2 (18ebfb8ec)
- 2026-12-16 23:55+00:00: arch/bli-071322-design-reviewer: design round 2 re-reviewed; review: passed (two minor notes)
- 2026-12-16 23:55+00:00: arch/bli-071322-design-reviewer: re-review passed: D1-D6, C1, C2 fixed; two minor notes in the review

## The change

- A code reviewer's rules live in the role it actually runs.

## The human's words

- None yet. Priority medium: the human left it out.

- Split: the harness part is arch item 071322
