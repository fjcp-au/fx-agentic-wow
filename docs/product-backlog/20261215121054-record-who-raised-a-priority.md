---
created: 2026-12-15 12:10:54+00:00
status: todo
priority: high
tags: [imp, crossing, arch, misk]
---

# Record who raised a priority threshold, why, and when to review it (forgotten-threshold guard); show it on the board


## Merged in: [[20261215100259-stop-the-factory]]

- **Merged:** 2026-12-22, on the human's yes to the medium-priority review (`docs/analyses/2026-12-22-medium-priority-review.md`)
- **Its problem:** the human wants a mode, "stop the factory", in which all other work stops and only the items he names (one, two or three), or only immediate ones, move, until he switches back
- **The human's words:** 2026-12-15 09:56+00:00, to wow/lead: "I do want the ability to kind of say stop all work and only do immediate priority items. It's almost like a different mode. ... stop the factory, just focus on, for example, this one or two or three item[s]"
- **Its done when:** the human can switch it both ways in one step, and the queues and the chart show which mode is on
- **What happened since:** the human (2026-12-15 19:53 to 11:55 UTC, via wow-lead): it may become one command over the to-do thresholds of 115809 (immediate); the switch-over waves used it by hand, with the old limits written in its Plan to restore after (analyse 2, review-analysis 2, design 1, review-design 1, review-arch 1, code 4, review-code 3, review-test 3; the human, 20:49)
- **Its papers:** a design that passed review and arch re-check, `docs/designs/2026-12-15-183000-100259-stop-the-factory-design.md` (factory mode in `queues.toml`, arch then misk, crossing); code waited on the human's decisions 1 and 4, or their defaults
- **Its overlap:** 052125 and 054930 (both now in 034410, splitting the Queues class) move `is_parent`, `parent_of` and the board's picture classes; follow wherever those have landed
- **What is left, and is this item's step:** "only immediate items move" is what the thresholds do today; what's left is a one-step way back to the thresholds before, and the board saying which mode is on, which is this item's record of who raised a threshold, why, and when to undo it; its repos (misk) and `crossing` are added to this item's tags


## Plan

- 2026-12-22 00:25+00:00: the human answer (flow-lead) 11:23: Y to high, from the 2026-12-22 medium review
- 2026-12-22 00:47+00:00: Merged in 100259: medium-priority review (docs/analyses/2026-12-22-medium-priority-review.md), the human's yes 2026-12-22 00:23+00:00; what each adds is in this item's Merged in section
