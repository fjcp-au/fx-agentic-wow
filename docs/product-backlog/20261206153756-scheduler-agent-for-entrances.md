---
created: 2026-12-06 15:37:56+00:00
status: doing
priority: low
tags: [enh, arch, review-analysis-done, needs-human]
---

# Consider a scheduler agent that adjusts each queue's priority entrance to manage load and heat


## Why

- The Mac throttles under load, which makes everything slower than a lighter load would be
- Someone has to hold the load below that point, by opening and closing the queues' entrances


## What

- **Consider** an agent, a scheduler, that adjusts each stage's priority entrance (and limits) to manage load, heat and throughput
- **The whipcracker** gets items through as fast as it can, within the entrances and limits in force
- **The scheduler** keeps the load from exceeding the thermal throttle point; the two pull against each other, which may help
- **leadarch** decides what to do and why, not when
- Open questions: what it reads (heat, build queue, usage, queue sizes), how far its authority goes (the human sets priorities, entrances and limits today), what it may never touch


## The human's words

- 2026-12-06 15:37+00:00: "...consider having some kind of scheduling analyst... an agent that adjusts the thresholds of the various queues, various stages, the priority gates, to try to manage load and throttling and throughput. The whipcracker is all about getting stuff through as quickly as possible within the limits that are placed, and the scheduler is all about not exceeding the thermal throttling. So the two of them kind of slightly in tension together, which might be helpful. And you're all about, okay, what should we actually be doing? Not when do we do it."


## Plan

- 2026-12-06 15:44+00:00: coord-analysis: investigator-c
- 2026-12-06 15:44+00:00: investigator-c started
- 2026-12-06 15:45+00:00: coord-analysis: handed to reviewer-2
- 2026-12-06 15:48+00:00: reviewer-2: analysis review: fixes asked (D1 where bounds are enforced, D2 contradictory defaults incl. closed shuts out immediate, D3 builds.log lines are 121140's) (docs/reviews/2026-12-06-153756-analysis-review.md)
- 2026-12-06 15:49+00:00: coord-analysis: revised; reviewer-2 re-checking
- 2026-12-06 15:49+00:00: reviewer-2: analysis re-check passes (D1-D3 fixed; nits: 'an hour closed' wording, MICA_AGENT can be set by a command) (docs/reviews/2026-12-06-153756-analysis-review.md)
- 2026-12-06 15:49+00:00: coord-analysis: review passed; delegating entrances is the human's decision
- 2026-12-06 15:49+00:00: gate: for the human: entrances and limits are yours to set; delegate them to a scheduler within bounds you own (your own setting always wins)? Defaults offered: a script with logging first, then an agent; it never changes the build limit; it lowers an entrance no further than high and never closes one; it reports only failed holds and a queue closed for an hour. Recommended priority: medium (matches)
- 2026-12-22 00:33+00:00: the human 00:24 UTC (flow-lead): lowered to low from the medium review
