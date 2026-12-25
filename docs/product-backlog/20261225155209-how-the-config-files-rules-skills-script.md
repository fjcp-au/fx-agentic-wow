---
created: 2026-12-06 14:37:27+00:00
status: doing
priority: medium
tags: [imp, review-design-done, needs-human, crossing]
---

# How the config files, rules, skills, scripts and memory hang together should be drawn as one picture, with a way forward from it (ways-of-working part)

- **This item:** the part of arch item 143727 whose files moved to fx-agentic-wow
- **How it was split** (005139 list): installer and config stay; create-script moved
- **The original text follows unchanged;** the harness part stays in arch

## What

- **A picture** of how every kind of config hangs together: config files, instructions, rules, skills, scripts and memory
  - by level: user, macrospace, microspace
  - by role (see 135630)
  - this machine only (`.local`) against shipped with the system (fx-microskills)
  - what is in git, and what isn't
  - who can write each (agents, the human, the installer)
- **Then a way forward,** which should fall out of the picture, covering:
  - 204744: put the user-level config under source control
  - 135630: roles as a second dimension
  - 082635: review of every entry's kind, level and home
  - tonight's `reported-scripts.local` for the stage-move script (141721)
- **First deliverable:** the diagram, with a map of what exists today


## Plan

- 2026-12-06 14:37+00:00: leadarch: filed on the human's word; medium; to design
- 2026-12-06 15:51+00:00: design started
- 2026-12-06 15:52+00:00: design written; to reviewer-8
- 2026-12-06 15:54+00:00: reviewer-8: design and cogency review in docs/reviews/2026-12-06-143727-design-review.md (macrospace files already in git; stage-move must be user level; D2 reverses the human's 22:31 choice; who-may-write errors; commits and afters missing); back to design for arch/designer-6; review: fixes asked
- 2026-12-06 15:55+00:00: review asked fixes F1-F12; back to designer-6
- 2026-12-06 15:56+00:00: revised; re-check by reviewer-8
- 2026-12-06 15:57+00:00: reviewer-8: re-check 1 in docs/reviews/2026-12-06-143727-design-review.md: F1 to F12 fixed; user-config-commit must be reported tier (safe-script runs aren't audited) and the launch hook needs an owner or goes; review: fixes asked
- 2026-12-06 15:58+00:00: re-check 1: fixes R1,R2; back to designer-6
- 2026-12-06 15:58+00:00: revised R1,R2; re-check
- 2026-12-06 15:59+00:00: reviewer-8: re-check 2 in docs/reviews/2026-12-06-143727-design-review.md: R1, R2 and the should-fixes done; D1 and D3 the human's security calls, D2 a default; review: passed
- 2026-12-06 15:59+00:00: re-check 2 passes (reviewer-8)
- 2026-12-06 15:59+00:00: gate: for the human (security): D1 put ~/.config/fx-agents/ under git, committed at each install by a new reported script user-config-commit (approve once)? D3 keep the user-wide allow letting every agent write the macrospace AGENTS.md, or narrow it to arch's agents? D2 (stage-move stays in reported-scripts.local/, his 22:31 choice) passes on the default


## The human's words

The human, 2026-12-06 14:35+00:00: "I think we've got a backlog item somewhere about putting ... the user level stuff under source control, the stuff that's not from microskills not shipped with the system. I think we need to do a bit of a review of how all these config files and review rules and skills hang together, maybe draw a bit of a picture and then I think the best way forward will kinda fall out of that."

The human, 2026-12-06 14:37+00:00: "They are medium priority."

- Split: the harness part is arch item 143727
