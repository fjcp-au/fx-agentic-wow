---
created: 2026-12-22 11:40:29+00:00
status: doing
priority: high
tags: [imp, crossing, by-hand, code-todo, app-neither]
---

# The board can't tell an idle agent with a live session from a working one (ways-of-working part)

- **This item:** the part of arch item 114031 whose files moved to fx-agentic-wow
- **How it was split** (005139 list): maha listing change stays; the board's use of it is moved queue code
- **The original text follows unchanged;** the harness part stays in arch

- **The problem:** maha's `conversations` reply gives a status only for an agent no session runs (`wire.rs` `ConversationInfo.status`: "absent while a session runs it")
  - so the board (112945) counts any agent with a session as "on it", even one whose turn ended and that nothing will wake
  - such an item waits for maha's idle end (60 minutes), or the learned-span stall mail
- **What should change:** the listing also says, for a running agent, whether it is idle and since when, so the board can judge it as nobody on it after `act-after`
- **Links:** 112945 (its design: `docs/designs/2026-12-22-112945-board-finds-items-with-nobody-on-them-design.md`, "Who is on it")
- Suggested priority: high, because it is the one stall case 112945 leaves open


## Plan

- 2026-12-22 11:41+00:00: filed by arch/bli-112945-designer as 112945's follow-up
- 2026-12-22 13:09+00:00: started by the board: arch/bli-114031-analyst
- 2026-12-22 13:20+00:00: analysis written: `docs/analyses/2026-12-23-114031-board-tell-idle-from-working-analysis.md`
- 2026-12-22 13:10+00:00: arch/bli-114031-analyst: Analysis written: maha adds status and status_since for running agents; board treats idle past act-after as nobody on it.
- 2026-12-22 13:11+00:00: started by the board: arch/bli-114031-analysis-reviewer
- 2026-12-22 13:13+00:00: arch/bli-114031-analysis-reviewer: Analysis passes; 7 findings for the design (status widening hits app readers, arch code too, waits on 112945): docs/reviews/2026-12-23-114031-board-tell-idle-from-working-analysis-review.md
- 2026-12-22 13:13+00:00: started by the board: arch/bli-114031-designer
- 2026-12-22 13:17+00:00: arch/bli-114031-designer: design written: docs/designs/2026-12-23-114031-board-tells-idle-agent-from-working-design.md (maha adds idle_since for running agents with nothing to wake them; board mails an idle agent once per stay at act-after, coordinator at tell-after; never moves or replaces it). Tagged by-hand: maha any time, arch after 112945 merges, misk after the arch merge
- 2026-12-22 13:17+00:00: arch/bli-114031-designer: Design ready: docs/designs/2026-12-23-114031-board-tells-idle-agent-from-working-design.md; own cogency pass done; layering and philosophy checked; tagged by-hand
- 2026-12-22 13:17+00:00: started by the board: arch/bli-114031-design-reviewer
- 2026-12-22 13:21+00:00: arch/bli-114031-design-reviewer: design review: B1 an engineer waiting on its own reviewer reads as idle (count the item's other agents), B2-B5 small, B6 112945 last_active bug mailed: docs/reviews/2026-12-23-114031-board-tells-idle-agent-design-review.md; review: fixes asked
- 2026-12-22 13:22+00:00: arch/bli-114031-design-reviewer: design review: fixes asked; B1 engineer waiting on its own reviewer reads as idle, B2-B5 small: docs/reviews/2026-12-23-114031-board-tells-idle-agent-design-review.md
- 2026-12-22 13:22+00:00: started by the board: arch/bli-114031-designer was there already
- 2026-12-22 13:23+00:00: arch/bli-114031-designer: design revised for review B1-B6: the item's other bli-ID agents keep it on it (engineer waiting on its reviewer); causes one home in queue_stalls; presence-read age accepted; arch child waits on 112945 via wait-on, misk split after the arch merge; anonymous hub, not frozen book; idle_since and last_active both epoch seconds
- 2026-12-22 13:23+00:00: arch/bli-114031-designer: Design revised for review B1-B6 at f52d0d140; ready for re-review
- 2026-12-22 13:24+00:00: started by the board: arch/bli-114031-design-reviewer was there already
- 2026-12-22 13:24+00:00: arch/bli-114031-design-reviewer: re-review at f52d0d140: B1-B6 settled; one note for coord-code on the arch split's timing (in the review): docs/reviews/2026-12-23-114031-board-tells-idle-agent-design-review.md; review: passed
- 2026-12-22 13:25+00:00: arch/bli-114031-design-reviewer: design re-review at f52d0d140 passes: B1-B6 settled; note for coord-code on the arch split's timing in docs/reviews/2026-12-23-114031-board-tells-idle-agent-design-review.md
- 2026-12-22 13:25+00:00: coord-design: design passed review-design at f52d0d140; arch part waits on 112945 merge; split arch first, wait-on 112945 on the arch child, misk later (reviewer's note: split runs a fill pass at once)
- 2026-12-22 13:25+00:00: started by the board: arch/bli-114031-arch-reviewer
- 2026-12-22 13:31+00:00: arch/bli-114031-arch-reviewer: for the maha engineer at code (A1): name the new `Hub` method `agent_idle_since`, since `Hub` already has a field `idle_since` (`hub.rs:1516`, the hub's own idle time); the wire field stays `idle_since`
- 2026-12-22 13:31+00:00: arch/bli-114031-arch-reviewer: for the maha engineer at code (A2): add a line to `docs/technical-design.md:306` (the idle end) that its wake checks live in `wakes_itself`, shared with the listing's `idle_since`
- 2026-12-22 13:27+00:00: arch/bli-114031-arch-reviewer: arch review passes at f52d0d140: layering and wire agree; A1 (Hub method name) and A2 (maha tech-design line) as Plan lines for code: docs/reviews/2026-12-23-114031-board-tells-idle-agent-arch-review.md

- Split: the harness part is arch item 114031
