---
created: 2026-12-08 12:46:31+00:00
status: doing
priority: medium
tags: [enh, code-todo, process]
---

# A background watcher agent that keeps checking the state of everything (ways-of-working part)

- **This item:** the part of arch item 124631 whose files moved to fx-agentic-wow
- **How it was split** (005139 list): the watcher role and the skill moved; arch AGENTS.md stays
- **The original text follows unchanged;** the harness part stays in arch

## The human's words

- 2026-12-08 12:46+00:00: "High priority item. Maybe have a background agent whose job is just to constantly monitor what's going on and the general state of things, and make sure everything seems right. Over time we can learn what might go wrong and add to the rules for it to check."
- 2026-12-08 15:27+00:00 (the scope): "Yeah, 124631 is more about monitoring the harness environment itself, not about dealing with individual backlog items."
- 2026-12-08 11:20+00:00 (the need behind it): "please don't make me prompt you to check the state of everything in reality and to make sure the chart is up to date."


## What

- One agent whose only job is to watch the whole macrospace and make sure things look right
- It reports what is wrong to the coordinator who owns it, and to the human only when he is needed
- Its checks are a rules file that grows: each time something goes wrong that it should have caught, a check is added


## What already exists, for the analyst

- **leadarch's 10-minute reminder** (`rm-2026-12-08T112046Z`) checks:
  - the sweep heartbeat (`docs/queues/sweep.json`)
  - items ready but idle for over 5 minutes
  - `build-queue show`
  - `queues.py check`
  - stale immediate items
- **The sweep loop** (coord-code's shell `queues-sweep`) redraws the chart every minute and writes `sweep.json`
- **The whipcracker** (`cache-report`) watches cache writes
- The watcher may take over the reminder's checks, so leadarch's context is not spent on them


## Things that went wrong today that it could have caught

- An item stuck at code-doing after its engineer finished (093539, 19:23--19:41)
- An item wrongly flagged as waiting on the human (093539)
- An engineer installing while the install threshold was closed (macs, v1.282.9)
- Two chart redrawers racing each other (`queues.py watch` and the sweep)
- Kept mail duplicated in the archive and left in the inbox (bug 102234; 8 in macs at 20:43)
- Mail piling up in inboxes, which needs telling apart: live traffic to busy agents, or stuck mail


## Questions for analysis

- Its tier: a small model may be enough for most checks, escalating to a larger one
- How often it checks, and what it may fix itself versus only report
- Where its rules live, and who may add to them


## Plan

- 2026-12-08 12:47+00:00: analyst-6 started
- 2026-12-08 12:47+00:00: analyst-6 started
- 2026-12-08 12:48+00:00: analysis docs/analyses/20261208205500-124631-background-watcher-agent.md
- 2026-12-08 12:48+00:00: reviewer-6 started
- 2026-12-08 12:48+00:00: review started
- 2026-12-08 12:48+00:00: pass, not small
- 2026-12-08 12:51+00:00: designer-10 briefed
- 2026-12-08 12:51+00:00: gate: the human 20:50: 'I'm not sure I want anything built into the harness for this. I think we just give it some markdown instructions. It can always set itself to the appropriate model.' So: no role config.toml, no new script, nothing in the harness; the watcher is a role AGENTS.md and rules/ only, and it sets its own model; report only at first, never moves an item. Design to answer the review's notes (heartbeat overlap, which checks a script could run, the cost of a round, who notices when the watcher is idle)
- 2026-12-08 12:51+00:00: gate: passed; markdown-only role on the human's word, no config file
- 2026-12-08 12:51+00:00: gate: restored; my move back to todo crossed designer-10's start (20:51)
- 2026-12-08 12:51+00:00: arch/designer-10: design written: docs/designs/2026-12-07-124631-background-watcher-agent-design.md
- 2026-12-08 12:52+00:00: the human's answer: markdown only, no config.toml; designer revises
- 2026-12-08 12:52+00:00: arch/designer-10: revised: markdown only, per the human's gate answer (83554175d)
- 2026-12-08 12:53+00:00: reviewer-8 briefed
- 2026-12-08 12:53+00:00: design review started
- 2026-12-08 12:54+00:00: design and cogency review: docs/reviews/2026-12-08-124631-design-review.md, F1 to F4, C1 to C3; review: fixes asked
- 2026-12-08 12:56+00:00: review asked fixes F1-F4, C1-C3
- 2026-12-08 12:56+00:00: arch/designer-10: fixes from review applied (F1-F4, C1-C3)
- 2026-12-08 12:57+00:00: re-check by reviewer-8
- 2026-12-08 12:58+00:00: design re-check passed (588810de6): docs/reviews/2026-12-08-124631-design-review.md; review: passed
- 2026-12-08 12:59+00:00: review passed (reviewer-8)
- 2026-12-08 12:59+00:00: gate: passed; defaults taken: D1 a new watcher role, D2 report only at first, D3 every 10 min by day and 30 at night, D4 leadarch's reminder stays a week; markdown only, as the human answered; the human may overrule
- 2026-12-08 13:40+00:00: 21:40: a check to add: an agent with a y/N prompt up (once 134008 makes it visible); 153923's prompt sat about 15 min unseen
- 2026-12-08 15:28+00:00: leadarch: back to design on the human's scope (23:27): the watcher watches the harness environment (agents, shells and loops, mail delivery, processes, builds, prompts left up, logs, usage), not backlog items; item checks (stuck, idle, wrong tags, needs-human flags, ready-but-idle) go to whip_check.py and the whipcracker (switched on 23:24); night rounds at most hourly (the human 23:13); designer-10 revises, then re-review
- 2026-12-08 15:27+00:00: the human 23:27: scope is the harness environment, not backlog items; design revises
- 2026-12-08 15:27+00:00: back to design per the human 23:27: harness-environment watcher; designer-10 revising
- 2026-12-08 15:28+00:00: arch/designer-10: revised: watches the harness environment, not items
- 2026-12-08 15:28+00:00: re-review by reviewer-8
- 2026-12-08 15:29+00:00: design re-review (environment scope): review: fixes asked (F5 to F8)
- 2026-12-08 15:30+00:00: re-review asked F5-F8; designer-10 fixing
- 2026-12-08 15:30+00:00: arch/designer-10: fixes F5-F8, N2 applied
- 2026-12-08 15:31+00:00: re-check by reviewer-8
- 2026-12-08 15:31+00:00: design re-check: review: passed
- 2026-12-08 15:33+00:00: review passed (reviewer-8)
- 2026-12-08 15:33+00:00: gate: passed (environment scope, the human 23:27); defaults taken: D1 a new watcher role, D2 report only at first, D3 every 10 min by day and hourly at night; D4 not taken: the human stopped leadarch's 10-minute reminder at 23:02, so it stays stopped and is not restarted for an overlap week; coord-code's hourly check covers a stopped watcher; the human may overrule
- 2026-12-08 15:39+00:00: engineer-watcher wrote the role in tmp/2026-12-08-233654+0800/watcher/ (not placed under .microspace/); stays at code-todo, below the code threshold
- 2026-12-11 05:33+00:00: Back to design: no design ready for an agent to code from (leadarch, 13:33)
- 2026-12-11 05:35+00:00: sent to design in error, 13:33; design passed its gate
- 2026-12-11 05:35+00:00: sent to design in error, 13:33; design passed its gate (coord-design, on leadarch's word)
- 2026-12-11 05:36+00:00: arch/bli-124631-engineer: building the watcher role files and the text edits
- 2026-12-11 05:42+00:00: the human 13:41: yes to the nine roles/watcher/ allow lines, the same as every other role ('if we're just giving the Watcher the same permissions as every other role does then yeah for sure that's fine')
- 2026-12-11 05:46+00:00: the human 13:46: leadarch cancels its own 10-minute environment check as soon as the watcher is running, not after a week (replaces D4's week)
- 2026-12-11 09:50+00:00: bli-124631-engineer 17:49: roles/watcher/ cannot be created (Operation not permitted); needs the human to add allow lines for roles/watcher/ (folder, AGENTS.md, MEMORY.md, rules/) in arch .microspace/config.toml, or create the folder himself
- 2026-12-11 14:29+00:00: leadarch 22:30: paused on the human's word (22:29), it waits on him
- 2026-12-15 10:07+00:00: coord-code: paused, held in a doing; back to the done before per lead-arch
- 2026-12-23 15:09+00:00: the human (02:03, Y to flow-lead after arch/held-items-review): unpaused, roles/watcher/ now exists

- Split: the harness part is arch item 124631
