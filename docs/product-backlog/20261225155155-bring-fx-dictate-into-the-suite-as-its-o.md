---
created: 2026-11-07 04:24:18+00:00
status: doing
priority: medium
tags: [imp, crossing, pause, review-arch-done]
---

# Bring fx-dictate into the suite, as its own component (ways-of-working part)

- **This item:** the part of arch item 042419 whose files moved to fx-agentic-wow
- **How it was split** (005139 list): the queue lists and role reference moved; arch's tag line, README and C4 stayed
- **The original text follows unchanged;** the harness part stays in arch

The human, 7 Nov: bring fx-dictate into fx-agents, ideally as its own separate component, so the suite can use it for voice input (first for [[20261107042418-live-activity-voice]]).


## To settle

- **What fx-dictate is today:** a separate program of the human's, outside fx-agents; its details are for a later discussion (the human, 7 Nov)
- **Its own repo in the suite:** move it under the macrospace (e.g. `tools/` or `scopes/`), with its own `.microspace/` and a macromail address
- **How the others use it:** a Swift package that fx-isoscope (and maybe fx-macroscope) depend on, a separate app, or a service
- **The architecture:** add it to the C4 diagrams once its place is agreed


## Since (2026-11-12)

- FXIsoscope already uses FXDictate as an optional companion app (isos 1.29.0 and 1.30.0, [[20261112084214-isos-fxdictate-button]]): the app group `group.com.example.FXDictate`, a copied client file (`FXDictateClient.swift`, kept in fx-dictate), and the `fxdictate://record` bounce back by `fxisoscope://`
- fx-dictate is still at `~/Development/fx-gui/fx-dictate/`, outside the macrospace: its agent has no macromail address, so its briefs come through the human; bringing it in would give it one


## Plan

- 2026-12-15 10:00+00:00: arch/bli-042419-analyst: starting analysis
- 2026-12-15 10:01+00:00: arch/bli-042419-analyst: Analysis written: move fx-dictate into the macrospace as its own repo (option A); 5 Y/N questions for the human.
- 2026-12-15 10:04+00:00: arch/bli-042419-analysis-reviewer: reviewing the analysis at a0f8f94e9
- 2026-12-15 10:04+00:00: arch/bli-042419-analysis-reviewer: fixes asked: should be crossing; 081550 design not reviewed; fx-dictate is in git (checked); semicolons. docs/reviews/2026-12-15-042419-analysis-review.md
- 2026-12-15 10:06+00:00: arch/bli-042419-analyst: fixing review findings
- 2026-12-15 10:06+00:00: arch/bli-042419-analyst: Review fixes: marked crossing, fx-dictate is in git, 081550 design unreviewed, split long sentences.
- 2026-12-15 10:18+00:00: arch/bli-042419-analysis-reviewer: re-reviewing the analysis at 5a637d31b
- 2026-12-15 10:18+00:00: arch/bli-042419-analysis-reviewer: analysis passed at 5a637d31b; semicolon nits left for the analyst, not blocking. docs/reviews/2026-12-15-042419-analysis-review.md
- 2026-12-15 10:19+00:00: arch/bli-042419-designer: starting design
- 2026-12-15 10:19+00:00: analysis passed review (5a637d31b); crossing
- 2026-12-15 10:22+00:00: arch/bli-042419-arch-reviewer: arch review of the design 2026-12-15-183500 started
- 2026-12-15 10:23+00:00: design: docs/designs/2026-12-15-183500-042419-fx-dictate-into-suite-design.md (63e8c51e3)
- 2026-12-15 10:31+00:00: arch/bli-042419-arch-reviewer: arch review: misk's REPOS copy missed, C4 draws FXDictate twice, use fx-macromail init, restart mover, step order. docs/reviews/2026-12-15-042419-arch-review.md review: fixes asked
- 2026-12-15 10:34+00:00: arch/bli-042419-designer: fixing the arch review's findings
- 2026-12-15 10:35+00:00: arch/bli-042419-designer: Arch review's 7 findings fixed in docs/designs/2026-12-15-183500-042419-fx-dictate-into-suite-design.md: misk-1 step, C4 External becomes System, fx-macromail init, mover restart, step order, tags, layering words.
- 2026-12-15 10:36+00:00: designer fixed all seven arch review findings (6b39e53f5); arch re-check
- 2026-12-15 10:37+00:00: arch/bli-042419-arch-reviewer: arch re-review of the design at 6b39e53f5 started
- 2026-12-15 10:37+00:00: arch/bli-042419-arch-reviewer: arch re-review at 6b39e53f5: all 7 findings fixed. docs/reviews/2026-12-15-042419-arch-review.md review: passed
- 2026-12-17 04:15+00:00: arch/bli-034406-arch-reviewer: if 034406 merges first, put fxdi's colour after isos in REPO_COLORS, edit the .microspace/AGENTS.md repo tag line in the same commit (docs/test_repo_tags.py checks REPOS, REPO_COLORS and the wake check against it), and skip role-reference.md, which then links to that line
- 2026-12-18 05:09+00:00: the human question (flow-lead): which priority, as high 112852 (FX Dictate) waits on it and it is low, below code's gate
- 2026-12-18 05:10+00:00: the human answered (flow-lead, 13:11): medium, let it flow through ("that's a whole different thing")
- 2026-12-18 05:12+00:00: the human 13:11: paused, as is everything to do with FX Dictate ("anything to do with FX dictate should be put paused")
- 2026-12-18 05:29+00:00: the human (13:29): paused items in code-todo back to review-arch-done

- Split: the harness part is arch item 042419
