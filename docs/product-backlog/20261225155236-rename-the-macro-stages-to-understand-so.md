---
created: 2026-12-24 03:26:37+00:00
status: doing
priority: medium
tags: [imp, ux, crossing, wow, app-both, analyse-todo]
---

# Rename the macro stages to Understand, Solve, Create and Release, and coord-design and coord-make to coord-solve and coord-create (ways-of-working part)

- **This item:** the part of arch item 032637 whose files moved to fx-agentic-wow
- **How it was split** (005139 list): queue code, docs and roles moved; mail aliases, arch AGENTS.md, the rename script, wow-design and FXIsoscope demo names stayed
- **The original text follows unchanged;** the harness part stays in arch

## The human's words

- 2026-12-24 03:24+00:00 (to Flow Lead): "Can we rename the macro stages to understand, solve, create and release, please, instead of understand, design, make and release."
- 2026-12-24 03:26+00:00: Y to renaming the coordinators too, so their names keep matching the stages


## The change

- **Macro stages:** Understand, Design, Make, Release become Understand, Solve, Create, Release
- **Coordinators:** `arch/coord-design` becomes `arch/coord-solve`; `coord-make` becomes `coord-create`
- **Only the macro stages change:** the stages inside them (design, code and the rest) keep their names


## Where the names live (Flow Lead's first look, not a full list)

- arch `scripts/queues.py`: `MACRO_STAGES` (about lines 66-69) and the stage-owner map (about line 191)
- arch `scripts/rename-coordinators.py` and its tests
- fx-microskills `_queues.py` and its tests
- FXIsoscope: `OneLevelUITests`, `DemoWindows`
- fx-agents-wow `docs/wow-design.md` (line 97 and others)
- arch `docs/agent-roles.md` and `docs/backlog-queues.md`
- mail aliases for the old coordinator names, so mail in flight still arrives


## Plan

- 2026-12-24 03:26+00:00: filed by tech-lead on Flow Lead's relay (mail 20261224032624-wow-arch); priority none, Flow Lead asks the human for one
- Suggested priority: medium, because it is a naming change with no fault behind it
- 2026-12-24 03:45+00:00: analysis written, docs/analyses/2026-12-24-032637-rename-macro-stages-analysis.md; found `coord-make` does not exist (the code coordinator is still `coord-code`), recommends renaming it to `coord-create`; marked crossing
- 2026-12-24 03:41+00:00: started by the board: arch/bli-032637-analyst
- 2026-12-24 03:43+00:00: arch/coord-analysis: analysis written and committed; moved on by coord-analysis
- 2026-12-24 03:46+00:00: started by the board: arch/bli-032637-analysis-reviewer
- 2026-12-24 03:50+00:00: arch/bli-032637-analysis-reviewer: fixes asked: misses open 055717 (coordinators named by macro stage) and most live coord names; docs/reviews/2026-12-24-144600-032637-analysis-review.md

- Split: the harness part is arch item 032637
