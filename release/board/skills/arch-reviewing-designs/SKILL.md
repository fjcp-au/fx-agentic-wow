---
name: arch-reviewing-designs
description: "Use when writing a design, reviewing one (design review or cogency review), briefing a designer, or handing a design to the human: the order a design reads in, the reviews it needs, the notes it opens with, and how its review is recorded."
---

# Writing and reviewing designs

The short pointer is in arch's `AGENTS.md` ("Reviewing designs"); this is the detail behind it.


## The rules

The human, 2026-11-27: "just like we get code reviewed, ... designs should be reviewed just in general and then also specifically for cogency."

- **Every design reads in one order** (the human, 2026-11-29: "Overview, decisions, everything else"): `## Overview` (the idea in a few bullets, with any short scope or idea subsections), then `## Decisions for the human`, then `## Detail for the engineers` (everything else, as `###` sections); the design review checks it
- **The author's own cogency pass first** (the human, 2026-11-29): before calling a design ready for review, its author runs the `cogency-review` skill on it and fixes what it finds; say so in every brief to a designer, and the "ready" mail says it was done
- **Every design is reviewed twice before it goes to the human:**
  - a design review, then a cogency review (the `cogency-review` skill)
  - each by a transient agent that didn't write it, on tier `large` (114028: Sonnet works, Opus reviews)
  - one transient agent may do both, in that order, as separate findings
- **Plan the rollout** (the human, 2026-11-14): a design says how the change's rollout runs itself (migrations at first launch, a shipped script), never manual steps for the human at the end
- **Say which side a rule is on** (the human, 2026-11-23, item 003426): in designs and docs, the harness enforces it, or it is a way of working; a rule that must hold even when an agent errs belongs on the harness side
- **Every design follows the design philosophy** (the human, 2026-12-06): [design-philosophy.md](../../../docs/design-philosophy.md): revise or replace an existing feature before adding one, and leave the suite with fewer or simpler concepts; say so in every brief to a designer
- **Every design follows the layering principles** (the human, 2026-12-03): [layering-principles.md](../../../docs/layering-principles.md) says what each program is for and where new work belongs
  - the author checks the design against them before calling it ready, and the "ready" mail says so; say so in every brief to a designer
  - a design that can't follow one says which and why, in its decisions for the human
  - a design that touches a listed gap says whether it narrows it, leaves it or widens it
- **The design review checks:**
  - it answers the item and the human's answers
  - it fits the architecture, the [design philosophy](../../../docs/design-philosophy.md) and the [layering principles](../../../docs/layering-principles.md), the wire protocol and the other repos
  - it is no more complex than it needs to be
  - edge cases, failure and migration are covered
  - the steps and their "after"s are right and complete
  - **Copies:** `rg` for each list of fixed values or constant the design adds or edits
    - every other file reads it from one home
    - or the design gives the copy's reason and the test that fails when it differs
    - an old copy the design edits is made to read the home, or the design names the item that will
    - the principle is in the [design philosophy](../../../docs/design-philosophy.md), "One home for each fact"
- **The cogency review checks** the document as a read: content, comprehension and convincingness, so the human can read it once and decide
- **Revise, then hand over:** the author (or the macrolead) fixes the findings; a change of substance after the human's comments gets both reviews again; only then is it sent to the human to read
- **Record it** in the item's Plan: who reviewed it, and where the findings are
  - **End each review's Plan line with a marker,** `review: passed` or `review: fixes asked`, so `backlog.py designed` can tell (a line without one reads as "unclear"); the marker is for design and investigation reviews only: a code review's line says `code review: ...`, which `designed` ignores
  - an analysis review's marker counts for a design only when its line names the design
- **A re-review** follows the "Re-reviews" section of the macrospace `review` role's `AGENTS.md` (`$(macrospace-config)/roles/review/AGENTS.md`): check the findings against the commits, not the whole document
- **Never lose a design** (the human, 2026-11-29: "so that we don't forget about those and then later on redo the design"):
  - as soon as a design or investigation is written, even a tentative one, note its path in the Plan of every item it covers
  - before starting a design, check the item's Plan for one already done (`backlog.py designed --stage STAGE` lists them)
  - `queues.py move` to design todo warns when the Plan names a design that passed review
- **Name who changes it** (the human, 2026-11-29 10:30: a file agent opened on a design lacks its context): every new design opens with a short note for any agent reading it:
  - these lines, word for word, in this order, with the names filled in (the human, 11:16: say "fallback contact", and say plainly to contact the author for changes; 2026-12-24: links first, each link's text its file name, and no "if the author is unresponsive" or "by macromail"):
    - `- **Backlog item:** [20261223094500-NAME.md](../product-backlog/20261223094500-NAME.md)` ("Backlog item", never a bare "Item")
    - `- **Analysis:** [094500-NAME.md](../analyses/094500-NAME.md)` (when the item has one)
    - `- **Author:** \`arch/designer-N\``
    - `- **Fallback contact:** \`arch/tech-lead\`` (Tech Lead's address today; use whichever agent holds that role)
    - `- **Don't edit this design yourself:** ask the author, or the fallback contact`
  - existing designs are left as they are
