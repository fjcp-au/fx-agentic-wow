---
created: 2026-12-25 12:10:50+00:00
status: todo
priority: medium
tags: [imp, queues]
---

# The board and agents write UTC times and 'the human' in this public repo


## What's wrong

- fx-agentic-wow is public, and its backlog is now public too
- The board's queue code, `fx-pbl-tools` and the agents still write local times with an offset (`+11:00`) into it: Plan lines, `created:`, `moves.jsonl`, `fill-passes.log` and `tested.jsonl`
- Agents also write the human's name in Plan lines ("closed on NAME's yes")
- Each new line has to be cleaned again before a push


## The change

- In this repo, the queue code writes its times in UTC
- `fx-pbl-tools new` writes `created:` in UTC when the backlog asks for it (a setting in an existing config, or a request to fx-pbl-tools)
- An instruction for this macrospace: Plan lines say "the human", never his name
- The pre-push scan already refuses a name; add a check that refuses a new `+HH:00` offset under `docs/`


## Plan

- 2026-12-25 12:10+00:00: filed by wow/lead on the human's word (priority medium), left over from the backlog cleaning
