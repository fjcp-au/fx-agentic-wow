---
created: 2026-12-07 05:57:17+00:00
status: doing
priority: low
tags: [imp, code-todo]
---

# The coordinators should be named after the macro stages they run (ways-of-working part)

- **This item:** the part of arch item 055717 whose files moved to fx-agentic-wow
- **How it was split** (005139 list): the queue code and skill moved; arch AGENTS.md and the rename script stay
- **The original text follows unchanged;** the harness part stays in arch

## What

- **One coordinator per macro stage,** named after it:

  | Now            | Stages                        | New name                                   |
  | -------------- | ----------------------------- | ------------------------------------------ |
  | coord-analysis | analyse, review analysis      | coord-understand                           |
  | coord-design   | design, review design         | coord-design (same)                        |
  | coord-code     | code to review test           | coord-make                                 |
  | coord-release  | publish, install, switch over | coord-release (same)                       |
  | coord-macs     | Make, macs items only         | coord-make-macs, or folded into coord-make |

- **Everything that names them changes with them:**
  - the instruction files (arch's `AGENTS.md`, the macrospace `AGENTS.md`);
  - the skills (`arch-coordinating` and any other that names a coordinator);
  - the mail routing (plain `arch` now reaches coord-code);
  - memory entries, briefs and scripts that name them.
- **Orderly:** done in planned order, just after a restart, while everything is quiet.


## Depends on

- [121341](z_archive/20261206121341-approve-5-min-shown-unanswered.md): agent renames are held until it is fixed.


## The human's words

- 2026-12-07 05:52+00:00: "I feel like we probably could rename the coordinators maybe once everything is silent ... there's one coordinator per ... macro stage I think. And the coordinators should be therefore named after the macro stages."
- 2026-12-07 05:56+00:00: "just after we restart ... we also need to update the instruction files, the skills and the mail ... routing, yes, I agree ... File it as ... High priority please ... Don't remind me, file it as an item. Work through it in order, in an orderly manner."


## Plan

- 2026-12-07 05:57+00:00: filed by leadarch at high, at design-todo: the design is the ordered plan of every file, route and agent to rename, and coord-macs's fate (recommend a default).
- 2026-12-07 06:03+00:00: designer-5 started
- 2026-12-07 06:08+00:00: arch/designer-5: design written: docs/designs/2026-12-07-055717-coordinators-named-by-macro-stage-design.md
- 2026-12-07 06:09+00:00: reviewer-7 started
- 2026-12-07 06:14+00:00: arch/reviewer-7: design and cogency review: docs/reviews/2026-12-07-055717-design-review.md; mail-routing step not needed (recipient is a stamp), 121341 is a duplicate of 051041, scki-1 should be misk-1, a missed test file; send back to design-todo; review: fixes asked
- 2026-12-07 06:15+00:00: review asked fixes; designer-5 revising
- 2026-12-07 06:18+00:00: designer-5 fixed all 12; reviewer-7 re-check
- 2026-12-07 06:20+00:00: arch/reviewer-7: re-check of 96461c3fe: all 12 findings fixed, two nits; docs/reviews/2026-12-07-055717-design-review.md (Re-check); review: passed
- 2026-12-07 06:24+00:00: gate: passed; matches the human's 13:52/13:56 (one coordinator per macro stage, named after it; orderly, after a restart, while quiet; instructions, skills, mail); rename is his own ask, and he approves each agent-rename y/N at arch-1, so no separate okay needed; defaults taken: D1 fold coord-macs into coord-make, D2 wait for 051041, D3 keep '(named X until DATE)' notes; nits for the engineer: step 1's closed entrances would hold 055717 itself, so move it to code-doing first (or by hand); arch-1's After should list quiet
- 2026-12-07 09:50+00:00: started: arch/engineer-4
- 2026-12-07 09:52+00:00: arch/engineer-4: docs/rename-coordinators.py (69cf6037e): dry run by default, --apply swaps the names in the live files; coord-macs lines and the queues.py RECIPIENTS are covered or listed
- 2026-12-07 09:53+00:00: code done: 69cf6037e on main; review the script
- 2026-12-07 09:54+00:00: reviewer-9 started
- 2026-12-07 09:55+00:00: review-code passed (reviewer-8); no build for a script, claim nothing
- 2026-12-07 09:57+00:00: code review (reviewer-9) of 69cf6037e: review: fixes asked: S1 stray note in file-sessions-design.md, S2 .toml in suffixes; to engineer-4
- 2026-12-07 09:57+00:00: reviewer-9 asked fixes S1 S2 (reviewer-8 passed with nits); engineer-4 fixes, then back to review
- 2026-12-07 09:58+00:00: fixes c5aa3a542 on main; tests run in engineer-4's build slot
- 2026-12-07 09:58+00:00: re-review fixes S1 S2 at c5aa3a542
- 2026-12-07 10:00+00:00: re-review passed (reviewer-9); tests run in engineer-4's 081945 slot; nit: add test file to SKIP
- 2026-12-07 10:00+00:00: leadarch: fix round from review, continuing work already in code (code closed to new work only)
- 2026-12-08 00:17+00:00: no engineer holds it; stage made true (the human 08:14)
- 2026-12-16 06:48+00:00: arch/bli-060245-designer: 060245 adds REPO_COORDINATORS {macs: arch/coord-macs} to docs/queues.py and misk's _queues.py; when coord-macs is retired (D1), remove the macs entry in both copies
- 2026-12-16 07:09+00:00: arch/bli-060245-arch-reviewer: docs/rename-coordinators.py swaps names only in arch's files; misk's local-reported-scripts/_queues.py also names arch/coord-code (RECIPIENTS, LOOP_TOLD, PULL_OVERRIDE, lines 90, 134, 142) and follows only by a misk resync; the design's line 127 ("queues.py needs no change") is stale (docs/reviews/z_archive/2026-12-16-060245-arch-review.md, A5)
- 2026-12-17 04:12+00:00: arch/bli-032937-designer: 032937 makes the queue code read each stage's coordinator from queues.toml's coordinator keys; whichever of 055717 and 032937 merges second makes the rename cover those keys (after 022701, an edit the human approves at its prompt)
- 2026-12-17 05:06+00:00: coord-design 13:08: docs/agent-roles.md names coord-code and coord-macs; 032504's new table must follow this rename (arch review N1).
- 2026-12-17 10:33+00:00: arch/bli-175511-designer: 175511's check reminder lives on arch/coord-macs; when coord-macs retires, arch/coord-make sets the same reminder (docs/designs/2026-12-17-185500-service-state-check-design.md)
- 2026-12-22 00:32+00:00: the human 00:24 UTC (flow-lead): lowered to low from the medium review

- Split: the harness part is arch item 055717
