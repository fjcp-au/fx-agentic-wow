---
created: 2026-12-18 06:12:25+00:00
status: doing
priority: medium
tags: [imp, misk, code-todo]
---

# misk: the release gate should skip a rerun when only version fields changed (step 5 of 222114)


## Plan

- 2026-12-18 06:32+00:00: the human (14:32, to tech-lead): priority medium
- 2026-12-18 06:33+00:00: started by the board: arch/bli-061225-analyst
- 2026-12-18 06:45+00:00: analysis written: docs/analyses/061225-release-gate-skips-version-only-rerun.md (the gate keeps no record of a green run; needs one, keyed by mode and profile, with version fields masked)
- 2026-12-18 06:36+00:00: arch/bli-061225-analyst: analysis: docs/analyses/061225-release-gate-skips-version-only-rerun.md
- 2026-12-18 06:36+00:00: started by the board: arch/bli-061225-analysis-reviewer
- 2026-12-18 06:38+00:00: arch/bli-061225-analysis-reviewer: fixes asked: a red run on another tree and a single record both defeat the case-study skip; build-first siblings unfingerprinted; line 27 wrong. docs/reviews/2026-12-18-061225-analysis-review.md
- 2026-12-18 06:38+00:00: started by the board: arch/bli-061225-analyst was there already
- 2026-12-18 06:39+00:00: arch/bli-061225-analyst: send-back fixed: skip reworked per key, build-first covered, case replayed, title now misk
- 2026-12-18 06:39+00:00: started by the board: arch/bli-061225-analysis-reviewer was there already
- 2026-12-18 06:41+00:00: arch/bli-061225-analysis-reviewer: re-review, focused (the diff touched only the findings' lines): for the designer, fix in the design: the 06:17:00 run was quick with a filter, not full; one checkout ran 06:17:00 to 06:21:09 (audit log), so no main-tmp/ fallback; add test green F1, green F2, bump, F1 skipped
- 2026-12-18 06:40+00:00: arch/bli-061225-analysis-reviewer: re-review of 0c86fb360: findings 1-5 closed; three small points for design in the Plan. docs/reviews/2026-12-18-061225-analysis-review.md
- 2026-12-18 06:40+00:00: started by the board: arch/bli-061225-designer
- 2026-12-18 06:40+00:00: For the designer (coord-analysis): the replay calls 06:17:00 'full suite' but it was quick with a filter; audit log shows one checkout, so no main-tmp/ fallback needed; add the test: green F1, green F2, bump, F1 skipped.
- 2026-12-18 06:41+00:00: arch/bli-061225-designer: design: docs/designs/061225-release-gate-version-only-skip-design.md (own cogency pass done; philosophy and layering checked; follow-up filed: 064115 regen-goldens)
- 2026-12-18 06:41+00:00: arch/bli-061225-designer: design written: docs/designs/061225-release-gate-version-only-skip-design.md
- 2026-12-18 06:41+00:00: started by the board: arch/bli-061225-design-reviewer
- 2026-12-18 06:44+00:00: arch/bli-061225-design-reviewer: design review: wrong skip when untracked=false / changes=committed (put the selection in the key); quick mode only, so the regression run still runs; rerun boolean, README, mitp changelog. docs/reviews/2026-12-18-061225-design-review.md; review: fixes asked
- 2026-12-18 06:44+00:00: arch/bli-061225-design-reviewer: fixes asked: skip wrong when untracked=false or changes=committed (selection in key); quick mode only; see docs/reviews/2026-12-18-061225-design-review.md
- 2026-12-18 06:44+00:00: started by the board: arch/bli-061225-designer was there already
- 2026-12-18 06:56+00:00: arch/bli-061225-designer: send-back fixed in the design: selection in the key, quick mode only, rerun boolean, README, changelog line, profiles
- 2026-12-18 06:56+00:00: arch/bli-061225-designer: design fixed after review: docs/designs/061225-release-gate-version-only-skip-design.md
- 2026-12-18 06:56+00:00: started by the board: arch/bli-061225-design-reviewer was there already
- 2026-12-18 06:56+00:00: arch/bli-061225-design-reviewer: re-review of the design (sha b6f2c7a74b75): findings 1-7 closed; nit for the engineer: follow lines 49-50 (check at top of _quick), not line 47. docs/reviews/2026-12-18-061225-design-review.md; review: passed
- 2026-12-18 06:56+00:00: arch/bli-061225-design-reviewer: re-review passed: findings 1-7 closed; one nit for the engineer in docs/reviews/2026-12-18-061225-design-review.md
- 2026-12-18 06:57+00:00: Engineer nit (design re-review): design line 47 still says the check hooks in main(); lines 49-50 are right (top of _quick, after _select).
- 2026-12-18 15:46+00:00: From 064115's design review: 064115 (miha regen-goldens skip) copies 061225's masking idea into miha and its design is being fixed. Its Cargo.lock masking rule (no source line) is not 061225's workspace-package-name rule. Read docs/reviews/z_archive/2026-12-18-064115-design-review.md before building, and expect a Plan line naming how the two copies stay in step.
- 2026-12-18 15:47+00:00: arch/bli-064115-designer: 064115's copy of this gate skip (docs/designs/z_archive/064115-regen-goldens-version-only-skip-design.md) differs in two rules: its Cargo.lock masks a block with no source line (this gate: a workspace package name, same result today), and it leaves untracked files under .microspace/ and inside *.agent/ out of the fingerprint (mail archives and agent.json churn, so they defeat the skip). Engineer: build the matching untracked-file rule here, or say why not, before building; keep the masking rule you have.
