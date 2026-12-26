---
created: 2026-12-25 08:25:00+00:00
status: todo
priority: none
tags: [bug, queues]
---

# Short item ids clash across backlogs: queues new gave a maha item 122608, which fx-agentic already uses


## What's wrong

- Agents and tools name items by the last six digits of their stamp (122608)
- `queues new` picks a stamp that is free in the backlog it writes to, and checks no other backlog
- On 2026-12-25 it gave 122608 to a maha item, while fx-agentic's 20261225122608 (the board's retire runs) already had it
- A short id that names two items sends notes, moves and closes to the wrong one


## The change

- `queues new` picks a stamp whose six-digit tail is free in every backlog the macrospace knows (arch's and fx-agentic's)
- The queue code's id lookup refuses a short id that matches more than one item, naming both


Suggested priority: high, because a clash can move or close the wrong item without anyone noticing.


## Plan

- 2026-12-25 08:25+00:00: filed by wow/lead, found while releasing 0.1.6
- 2026-12-26 03:55+00:00: wow/lead: picking a free short id belongs in pbl's `new`: noted in fx-pbl-tools' 053645 (within one backlog, and across the backlogs its config names), on the human's yes; this item keeps the board's half, refusing a short id that matches two items
