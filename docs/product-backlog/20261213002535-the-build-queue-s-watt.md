---
created: 2026-12-13 00:25:35+00:00
status: doing
priority: high
tags: [enh, arch, misk, test-todo]
---

# The build queue's watt budget should depend on whether active cooling is on: run harder with air con or a fan, gentler without


## The change

- The build queue's thermal limits (the watt budget, and the heat cap) should depend on whether the Mac has active cooling.
- With air con or a fan, the Mac can run hard. With neither, the same load heats it far more, so the queue should hold back sooner.
- For the analysis:
  - How the queue knows the cooling state: a setting the human flips, something the Mac reports, or learned from how fast heat rises at a given draw. A learned rule must be deterministic, with no heuristics.
  - What the budget is in each state. Today's stopgap is a fixed 32 W (001619), set while the air con is on.
  - How this fits 001619's learned budget: one learned budget per cooling state, or one budget with a factor.
- Related: [001619](z_archive/20261213001619-the-build-queue-s-watt.md), the watt budget is too low.


## Plan

- Analysis: [002535](../analyses/002535-watt-budget-by-cooling.md): a `cooling` setting: 32 W and the usual heat cap with it, 16 W and a stricter cap without
- Question for the human (y/N, parked): may the code stage install the misk edit, and run `set cooling on` after it?
- 2026-12-13 01:45+00:00: arch/bli-002535-analyst: Analysis done (9e9754f6c): cooling setting in build-queue.toml; 32 W cooled, 16 W uncooled; one misk edit with 001619 and 004847; y/N parked.
- 2026-12-13 01:45+00:00: arch/bli-002535-analysis-reviewer: analysis review started
- 2026-12-13 01:47+00:00: arch/bli-002535-analysis-reviewer: Changes: justify 16 W and the heat cap from the data, before-cooler is not uncooled, 001619 is on misk main and 004847 is 180 s, [heavy] and set cooling; see docs/reviews/2026-12-13-002535-analysis-review.md
- 2026-12-13 01:44+00:00: arch/bli-002535-analyst: analysis started (note moved from a second Plan heading, removed)
- 2026-12-13 01:48+00:00: arch/bli-002535-analyst: fixing review findings
- 2026-12-13 01:49+00:00: arch/bli-002535-analyst: Review fixes done (7f9e7a98c): 16 W and stricter uncooled cap justified from data, code facts, set cooling, one Plan.
- 2026-12-13 01:49+00:00: arch/bli-002535-analysis-reviewer: analysis re-review started
- 2026-12-13 01:50+00:00: arch/bli-002535-analysis-reviewer: Analysis passes (7f9e7a98c): all findings fixed, new figures reproduced; two small wording notes for design in the review file
- 2026-12-13 01:51+00:00: gate: passed to code (option: a cooling setting). cooling on: 32 W and today's heat cap; off: 16 W and moderate allows 0 slots. Defaults taken: one budget per state, not a factor; absent key means off; set cooling on|off flips it. The human's 'stop asking' (01:33 UTC) covers the parked question, so it is dropped: the install is the human's y/N as always, and 'set cooling on' runs straight after it so the budget never drops to 16 W while the cooler is on. One misk edit with 004847 (180 s window), from misk main with 001619's 32 W. Take the reviewer's two notes: 'above all 97', and set checks nobody, so 'the human's word only' is a way of working. High kept.
- Child (arch): [175649](20261217175649-the-build-queue-s-watt.md)
- Child (misk): [175650](20261217175650-the-build-queue-s-watt.md)


## The human's words

The human, 2026-12-13 08:25:

> "high priority item to make the thermal throttling sort of depend on whether whether we've got active cooling enabled or not. So right now I've got active cooling happening I've got an air conditioner above me. We're okay to run pretty hard. But if I was sitting here on my laptop, no air con, no fan, then that would be a very different thing."
