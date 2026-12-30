---
created: 2026-12-30 15:39:00+11:00
status: todo
priority: none
tags: [bug]
---

# A send-back on this board frees its build slot too


## Where it came from

- 034639 makes a send-back (an item moved to an earlier stage, dropped or closed) free the item's build-queue slot
- The board writes a mark file, `docs/queues/sent-back/ID`, in its queue home
- build-queue reads marks only from `fx-agents-arch/docs/queues/sent-back`, fixed in its code like its `BACKLOG` and `QUEUES`
- This macrospace's queue home is fx-agentic-wow (`[queues] home`), so its marks are never seen: a send-back here keeps its slot until the claim times out
- Found by the 034639 engineer, and accepted by the lead


## The change

- build-queue finds the sent-back folder from the claiming item's queue home, not a fixed path
- Or the board writes every mark where build-queue reads it
- A design picks one; the build queue is laptop-wide, so it must work for both macrospaces
