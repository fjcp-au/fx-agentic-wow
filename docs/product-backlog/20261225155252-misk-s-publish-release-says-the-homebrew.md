---
created: 2026-12-17 05:14:47+00:00
status: doing
priority: low
tags: [imp, code-todo]
---

# misk's publish-release says the Homebrew tap is in tools/, but it sits beside the repos (ways-of-working part)

- **This item:** the part of arch item 051447 whose files moved to fx-agentic-wow
- **How it was split** (005139 list): the script and its test moved; misk root `README.md:70` stays
- **The original text follows unchanged;** the harness part stays in arch

## Problem

- misk's `reported-scripts/publish-release.py:2` (the tool description every agent sees) says the Homebrew tap is `tools/homebrew-tap` above the microspace.
- misk `README.md:70` says the same.
- The tap now sits at `fx-agents/homebrew-tap`, beside the repos.
- The code finds it only because `homebrew-tap` comes first in its list (`publish-release.py:302`).
- Found by 050628's design review.


## Fix

- Fix the description and `README.md:70`.
- Drop the `tools/homebrew-tap` fallback and `tests/test_publish_release.py:497`'s `tools/` case.


## Plan

- 2026-12-17 05:15+00:00: started by the board: arch/bli-051447-analyst
- 2026-12-17 05:20+00:00: analysis written: [051447-misk-publish-release-tap-path.md](../analyses/051447-misk-publish-release-tap-path.md); one small misk change, not crossing
- 2026-12-17 05:15+00:00: arch/bli-051447-analyst: analysis written: one small misk change, not crossing
- 2026-12-17 05:17+00:00: arch/bli-051447-analysis-reviewer: analysis review started (on coord-analysis's word)
- 2026-12-17 05:17+00:00: arch/bli-051447-analysis-reviewer: analysis passes; design must also fix arch docs/designs/binary-distribution-design.md:92 (tools/homebrew-tap); arch tag added
- 2026-12-17 05:23+00:00: started by the board: arch/bli-051447-designer
- 2026-12-17 05:23+00:00: design written: docs/designs/2026-12-17-132800-misk-publish-release-tap-path-design.md; one misk change plus one arch doc line, not crossing
- 2026-12-17 05:23+00:00: arch/bli-051447-designer: design written: one misk change, one arch doc line
- 2026-12-17 05:36+00:00: forced: the human 07:33: in doing while its agent works; started by coord-design
- 2026-12-17 05:37+00:00: arch/bli-051447-design-reviewer: design reviewed: docs/reviews/2026-12-17-051447-design-review.md; B1 no owner for the arch line, and two repo tags stop fill at code; N1 arch MEMORY.md:9 goes stale; review: fixes asked
- 2026-12-17 05:37+00:00: arch/bli-051447-design-reviewer: design review: fixes asked (B1 arch line has no owner, two repo tags stop fill at code); docs/reviews/2026-12-17-051447-design-review.md
- 2026-12-17 05:38+00:00: arch/bli-051447-designer: revising design after review fixes
- 2026-12-17 05:38+00:00: arch/bli-051447-designer: design revised: arch edits made, arch tag dropped, item misk-only
- 2026-12-17 05:38+00:00: forced: the human 07:33: in doing while its agent works; started by coord-design
- 2026-12-17 05:39+00:00: arch/bli-051447-design-reviewer: re-review of 74ed4d029: B1 and N1 fixed, arch edits made, item misk-only; nit: misk count is 3 files, not 4; docs/reviews/2026-12-17-051447-design-review.md; review: passed
- 2026-12-17 05:39+00:00: arch/bli-051447-design-reviewer: design re-review passed (74ed4d029): arch edits made, item misk-only; one nit (misk file count)

- Split: the harness part is arch item 051447
