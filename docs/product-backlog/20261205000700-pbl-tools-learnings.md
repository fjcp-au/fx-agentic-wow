---
created: 2026-12-05 00:07:00+00:00
status: dropped
priority: low
tags: [imp, arch, pause, review-analysis-done, needs-human]
---

# pbl-tools should do what we now do by hand and in backlog.py: write up the learnings as improvements


## What the human asked

- The human, 2026-12-05 00:06+00:00: write up what we've learnt from using pbl-tools as improvements to pbl-tools, for example tags added and removed automatically when an item moves from one state to another.


## Learnings to start from

- **Tags that follow a state:** closing an item should take off its wave and stage tags and add `untried`; today `backlog.py close` does it. Stale stage tags were left on 37 items outside any wave until stripped by hand (2026-12-05).
- **Stage tags in order, one per stage:** `backlog.py stage` sets them; pbl-tools could know the stages and refuse two tags for one stage.
- **Stage tags lag the plan:** they lagged the wave plan all night (2026-12-04); a check against the plan, or tags moved by the same command that moves a step, would stop it.
- **Ambiguous short ids:** `--id 002334` matched two items; a full stem was needed.
- **The standard table** (ID, Priority, Status, Wave, Paused, Item, Notes) is printed by `backlog.py table`, not pbl-tools (see 103624, pbl-tools wave tables).
- **Plan lines** are added with `docs/plan.py`, not pbl-tools.
- **Repo tags in a fixed order:** `tags --set` keeps them, but nothing checks the order.
- **Which of these belong in pbl-tools itself,** and which stay in arch's own `docs/backlog.py`, is part of the write-up.


## The human's words

- 2026-12-05 00:06+00:00: "Can you put an item on the backlog medium priority next wave to kind of write up all our learnings from using PBL tools into an sort of improvement in PBL tools like I don't know the ability to have tags added and removed automatically when something moves from one one state to another or something like that."


## Merged in: [[20261201103624-pbl-tools-wave-tables]]

- **Merged:** 2026-12-22, on the human's yes to the medium-priority review (`docs/analyses/2026-12-22-medium-priority-review.md`)
- **Its problem:** the human often asks for items as a table, and arch builds each one by hand from shell loops: slow, costly in tokens, easy to get wrong (the human, 2026-12-01 10:36+00:00: "We should really probably enhance PBL tools to generate these tables for you")
- **What it asked for:** a `pbl-tools` command that prints a GFM table in the standard columns (ID, Priority, Status, Stage, Paused, Item, Notes), filtered by stage, status, priority or any tag, sorted by priority; a configurable list of tags forms a column, rather than stages built into the tool
- **Its papers:** an analysis, `docs/analyses/20261201103624-pbl-tools-standard-table.md`; a design that passed review, `docs/designs/2026-12-06-103624-pbl-tools-standard-table-design.md` (review: `docs/reviews/2026-12-06-103624-design-review.md`); written when waves, not stages, ordered the work
- **Waiting on the human (its D1, 2026-12-07):** pbl-tools lives outside the macrospace (`~/Development/fx-apps/fx-pbl-tools/`), with no address: will he open an agent there and give it this design, or bring fx-pbl-tools into the macrospace?
- **What is left, and is this item's step:** the table command, as one of the learnings this item writes up, with the same question to the human; both items were paused on 2026-12-18


## Plan

- 2026-12-05 00:07+00:00: filed at the human's word (arch/leadarch): medium, next wave.
- pbl-tools lives outside this macrospace (installed with uv as `fx-pbl-tools`); find its repo before planning the change.
- 2026-12-05 10:14+00:00: next to uber (the human)
- 2026-12-06 08:10+00:00: analysis docs/analyses/000700-pbl-tools-learnings.md (arch/investigator-2): an improvement; queues.py already covers some learnings; the pbl-tools repo is not in the macrospace; the human to name it and say what folds in; analysis review: not yet
- 2026-12-06 10:27+00:00: analysis review (arch/reviewer-3): docs/reviews/2026-12-06-pbl-tools-learnings-analysis-review.md; repo is ~/Development/fx-apps/fx-pbl-tools; plan.py gone; review: fixes asked
- 2026-12-06 10:35+00:00: analysis re-check (arch/reviewer-3), sha cd2901f41ce6: fixes in (arch/analyst-4); review: passed
- 2026-12-06 11:05+00:00: gate: for the human: pbl-tools is outside the macrospace (~/Development/fx-apps/fx-pbl-tools); who works on it, and should queues.py's generic parts (tags, close, drop) fold in, or only note, check and table?
- 2026-12-18 05:14+00:00: the human 13:14: paused, as is anything that changes fx-pbl-tools
- 2026-12-22 00:32+00:00: the human 00:24 UTC (flow-lead): lowered to low from the medium review
- 2026-12-22 00:47+00:00: Merged in 103624: medium-priority review (docs/analyses/2026-12-22-medium-priority-review.md), the human's yes 2026-12-22 00:23+00:00; what each adds is in this item's Merged in section
- 2026-12-26 03:55+00:00: wow/lead: moved to fx-pbl-tools' own backlog, on the human's yes (now that fx-pbl-tools is in this macrospace): the table as its 035252, tags that follow a status (and stage tags in order) as 035253, ambiguous short ids into its 053645, Plan lines as 035255; dropped here
