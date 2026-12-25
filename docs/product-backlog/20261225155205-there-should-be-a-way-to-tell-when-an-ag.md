---
created: 2026-12-06 08:38:55+00:00
status: doing
priority: medium
tags: [imp, code-todo]
---

# There should be a way to tell when an agent is in trouble and needs help (ways-of-working part)

- **This item:** the part of arch item 083855 whose files moved to fx-agentic-wow
- **How it was split** (005139 list): harness code stays; arch-coordinating moved
- **The original text follows unchanged;** the harness part stays in arch

## The human's words

- 2026-12-06 08:38+00:00: "Medium priority internal improvement is some way to work out whether an agent's in trouble and needs assistance."


## Plan

- The human, 08:38 UTC (medium, internal improvement): some way to work out whether an agent is in trouble and needs help. Today's examples: a start that exited at once (083017), a duplicate package showing an agent active elsewhere with mail (083150), engineers that didn't wake on mail (MEMORY, 2026-11-26), stale stop-after-turn holds. Next: analyse which signals exist (maha's log, the agent states, mail age, turn length) and who should watch them. Filed by arch/leadarch
- 2026-12-06 09:46+00:00: analysis by arch/designer, own cogency pass done, checked against the design philosophy and layering principles: [083855-agent-in-trouble.md](../analyses/083855-agent-in-trouble.md). Every case already shows a state, and the missing signal is time: how long in the state, and how long mail has waited. Proposed: maha reports, the macrolead's five-minute check judges and fixes, the scopes show. Awaiting review
- 2026-12-06 09:45+00:00: analysis reviewed by arch/reviewer-2 (design and cogency): [review](../reviews/2026-12-06-agent-in-trouble-review.md). F1 the overlap with 083348 contradicts itself (083348 expects a red state from here; this proposes none); F2 the macrolead can't restart or end another agent, nor lift another's stop; F3-F7 for the designer or small; review: fixes asked
- 2026-12-06 09:50+00:00: analysis revised by arch/designer for F1-F7: the scopes decision names 083348's D1 (its option A matches this default); the macrolead's fixes are only what its tools allow today, with new tools as the other option; adds mail no agent will take, a build told apart by its claim, `arch/comms` checking the macrolead, a filtered check, and maha logging state changes. Back to arch/comms-2 for re-review
- 2026-12-06 09:57+00:00: re-review by arch/reviewer-2 of the revised analysis (sha 8330059965eb): F1 to F7 all taken, 083348's overlap now matches; [review](../reviews/2026-12-06-agent-in-trouble-review.md); review: passed
- 2026-12-06 11:23+00:00: gate: passed on defaults (the macrolead's five-minute check notices and fixes; the scopes show time in state and mail age; no new look; limits in its skill)
- 2026-12-06 11:27+00:00: with arch/designer-trouble
- 2026-12-06 11:29+00:00: design written by arch/designer-trouble, with 083348, own cogency pass done, checked against the design philosophy and layering principles: [trouble-and-envelope-design](../designs/2026-12-06-083348-083855-trouble-and-envelope-design.md). maha sends since and mail age; miha's list-agents gains an older_than filter; the five-minute check judges with limits in its skill. Awaiting design review
- 2026-12-06 11:30+00:00: with arch/reviewer-3
- 2026-12-06 11:34+00:00: design review by arch/reviewer-3 (sha 54a2f73c6783): F1 the conversations item and the summary's mail are maha's wire, not mitp's; F2 since for an off agent has no time source (ends has none, off status worked out on demand); docs/reviews/2026-12-06-083348-083855-design-review.md; review: fixes asked
- 2026-12-06 11:35+00:00: fixes F1, F2 asked; with arch/designer-trouble
- 2026-12-06 11:36+00:00: design re-check by arch/reviewer-3 (sha 16897e3a42d9): F1, F2 and the nits fixed; D1 is the one decision for the human; docs/reviews/2026-12-06-083348-083855-design-review.md; review: passed
- 2026-12-06 11:37+00:00: design passed re-check
- 2026-12-06 11:37+00:00: gate: passed: trouble spotted by time in a state and the age of the oldest mail; maha reports, the five-minute check judges and tells the human; matches his 16:38 ask; defaults taken

- Split: the harness part is arch item 083855
