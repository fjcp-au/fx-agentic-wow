---
created: 2026-12-04 11:18:38+00:00
status: doing
priority: low
tags: [enh, ux, needs-human, review-analysis-done]
---

# The Held terminology should be considered throughout the system (ways-of-working part)

- **This item:** the part of arch item 111838 whose files moved to fx-agentic-wow
- **How it was split** (005139 list): The wire, tools and apps stay; `pacer-and-waiting` and the role texts moved
- **The original text follows unchanged;** the harness part stays in arch

## Description

- **The decision** (the human, 2026-12-04 11:16+00:00, in the starting and stopping looks):
  - the agent state Stopped is renamed **Held**: a blue filled sparkle with a pause disc
  - Stopped (has mail) becomes **Held (has mail)**: red filled, with a pause disc
  - Stops after turn becomes **Holding after turn**: green filled, with a pause disc
  - the pacer's pause disc becomes an **hourglass**
  - the stop disc then means ending only: Stopping, Exiting, Exited, and a worker that has stopped
- **This item** (the human, 19:18): consider the full implications of Held, and whether to roll it out everywhere, for example:
  - the tools: `stop-agent-after-turn`, `carry-on-agent`
  - FXMacroscope's and FXIsoscope's buttons and menus (Stop After Turn, Carry On)
  - the wire: the stop's `stopped` state, and `agent_ending: stopped`
  - the docs and skills that say "stopped" for a held agent (the `pacer-and-waiting` skill, the agent states design)
- **Keep apart:** a shell or worker that has stopped has ended, so it stays Stopped


## The human's words

- 2026-12-04 11:16+00:00: "Yeah the hourglass for the pacer and the held status is good for me."
- 2026-12-04 11:18+00:00: "Yeah, that sounds all good.Let's yeah, let's put a follow up item to kind of consider the full implications of that held terminology 'cause we may want to roll that out throughout the throughout the system."
- 2026-12-04 14:30+00:00: "111838. Yeah, let's just talk about that one little bit, put it as waiting."
- 2026-12-04 14:58+00:00: "Let's put them on Uber together with the held the discussion of held. I think we've got one an item about that. Let's move all three of those to Uber, please. Medium priority. All of three of them."


## Plan

- 2026-12-04 11:18+00:00: filed at the human's word (leadarch); priority and wave to ask him
- The human: high, next (leadarch)
- The human (14:30 UTC): status waiting, to talk it through with him before work starts (arch/leadarch)
- The human (14:58 UTC): moved to uber, medium, together with 101150, 123420 and 111838 (the Held discussion); the design docs/z_archive/2026-12-04-agent-start-stop-restore-design.md (passed both reviews, revision ab884b9d2557) stays for when it comes back (arch/leadarch)
- 2026-12-06 09:57+00:00: design review and cogency review by arch/designer-3 of docs/z_archive/2026-12-04-agent-start-stop-restore-design.md, [findings](../reviews/2026-12-06-start-stop-restore-review-111838.md): it is 101150's and 123420's design (both shipped), and never mentions Held, so it isn't a design for 111838; 111838 needs its own design after the human's talk-through; the findings list the names that design must cover (the warning, `lift_stop`, the stopper's note, agent-stop.md); review: fixes asked
- 2026-12-06 10:30+00:00: the human, 10:29 UTC: a to do holds only what an agent can start; waiting on the human, so held at the done before it
- 2026-12-06 11:05+00:00: gate: for the human: you wanted to talk this through; roll Held out everywhere (tools, buttons and menus, the wire's stopped, docs and skills), keeping Stopped only for workers that have ended, or talk first?
- 2026-12-22 00:32+00:00: the human 00:24 UTC (flow-lead): lowered to low from the medium review

- Split: the harness part is arch item 111838
