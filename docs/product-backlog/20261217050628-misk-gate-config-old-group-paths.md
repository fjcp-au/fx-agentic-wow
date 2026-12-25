---
created: 2026-12-17 05:06:28+00:00
status: doing
priority: low
tags: [imp, misk, code-todo]
---

# misk's gate-config test files name repo group folders that no longer exist

## Problem

- misk test files name the old repo group folders (`_common/`, `tools/`, `gateway/`, `microagent/`). The repos now sit side by side in `fx-agents/`.
- The files:
  - `tests/gate_configs/fx-macroharness/release-gate.toml:6`
  - `tests/gate_configs/fx-microharness/release-gate.toml:8-9`
  - `tests/gate_configs/fx-microharness/cases.json` (`../../tools/` and `../../gateway/`, 29 each)
  - `tests/fixtures/build-error.log` (one `microagent/`)
- Found by 044840's analysis and its review (`docs/analyses/044840-arch-readme-group-folders.md:91`, `docs/reviews/2026-12-17-044840-analysis-review.md:80`, `:102`).

## Fix

- Change the paths to the side-by-side layout, and keep misk's tests passing.

## Plan

- 2026-12-17 05:06+00:00: lead-arch: priority low proposed (as 044840, which the human set low at 12:56); the human confirms or changes it.
- 2026-12-17 05:07+00:00: arch/bli-050628-analyst: analysis started
- 2026-12-17 05:07+00:00: arch/bli-050628-analyst: analysis written: misk-only test-data path fix, item already names all files, no questions
- 2026-12-17 05:08+00:00: arch/bli-050628-analysis-reviewer: analysis review started
- 2026-12-17 05:10+00:00: arch/bli-050628-analysis-reviewer: analysis review passed with notes for the design: docs/reviews/2026-12-17-050628-analysis-review.md (53afe03e9)
- 2026-12-17 05:11+00:00: started by the board: arch/bli-050628-designer
- 2026-12-17 05:12+00:00: arch/bli-050628-designer: design written: docs/designs/2026-12-17-050628-misk-gate-config-paths-design.md (cogency pass done)
- 2026-12-17 05:12+00:00: arch/bli-050628-designer: design written: docs/designs/2026-12-17-050628-misk-gate-config-paths-design.md
- 2026-12-17 05:12+00:00: forced: the human 07:33: in doing while its agent works; started by coord-design
- 2026-12-17 05:14+00:00: arch/bli-050628-design-reviewer: design review: fixes asked (tap fallback's stale text needs an item, test run needs --no-cov, counts in prose); docs/reviews/2026-12-17-050628-design-review.md
- 2026-12-17 05:14+00:00: arch/bli-050628-design-reviewer: design e38e8f20d reviewed in docs/reviews/2026-12-17-050628-design-review.md; review: fixes asked
- 2026-12-17 05:15+00:00: arch/bli-050628-designer: design revised after review (0ce0f9956): files 051447, --no-cov, counts named
- 2026-12-17 05:20+00:00: started by the board: arch/bli-050628-designer was there already
- 2026-12-17 05:20+00:00: arch/bli-050628-designer: design revised after review, fixes in 9fd0becce
- 2026-12-17 05:31+00:00: forced: the human 07:33: in doing while its agent works; started by coord-design
- 2026-12-17 05:31+00:00: arch/bli-050628-design-reviewer: design re-review passed (9fd0becce); not crossing; docs/reviews/2026-12-17-050628-design-review.md
- 2026-12-17 05:31+00:00: arch/bli-050628-design-reviewer: design 9fd0becce re-reviewed in docs/reviews/2026-12-17-050628-design-review.md, not crossing; review: passed
