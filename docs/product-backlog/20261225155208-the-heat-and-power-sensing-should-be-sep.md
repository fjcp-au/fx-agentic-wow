---
created: 2026-12-06 12:59:15+00:00
status: doing
priority: medium
tags: [imp, code-todo]
---

# The heat and power sensing should be separate tools, not built into maha and the build queue (ways-of-working part)

- **This item:** the part of arch item 125915 whose files moved to fx-agentic-wow
- **How it was split** (005139 list): maha stays; build-queue.py moved
- **The original text follows unchanged;** the harness part stays in arch

## What

- **Today** (124139's thermal pacing): the sensing lives inside its users
  - maha's heat sampler reads the thermal pressure level and the Mac's watts, and writes the heat log (113134)
  - the `build-queue` script reads the level itself with `notifyutil` (113135)
- **Wanted:** pull the sensing out into separate tools (a heat level, the watts, and any later software sensors), which maha, the build queue and the agents call
- **Not now:** after 113134 is released (the human, 20:59)


## Plan

- 2026-12-06 12:59+00:00: filed at `medium`, at analyse-todo
- 2026-12-06 15:42+00:00: coord-analysis: new analyst-5
- 2026-12-06 15:49+00:00: coord-analysis: analysis done; reviewer-3 reviewing
- 2026-12-06 15:52+00:00: analysis reviewed by arch/reviewer-3 (docs/reviews/2026-12-06-125915-analysis-review.md); review: passed, nits N1-N3
- 2026-12-06 15:52+00:00: coord-analysis: review passed with nits
- 2026-12-06 15:53+00:00: gate: passed to design; the security line checked: today's reads only (notifyutil, ioreg), nothing new now. For the design gate: if the design makes a sensor a new safe or reported script (a tool), the human approves that new script once. The design settles tool vs library, the owning repo, and ioreg on maha's hub thread. Recommended priority: medium (matches)
- 2026-12-06 15:53+00:00: design started
- 2026-12-06 15:54+00:00: design written at docs/designs/2026-12-06-125915-heat-and-power-sensing-tools-design.md: crate sense + fx-sense in maha, safe script sense in misk; D2 new safe script is the human's
- 2026-12-06 15:55+00:00: design written; to reviewer-2
- 2026-12-06 15:56+00:00: reviewer-2: design review + cogency: fixes asked (F1 drop safe script sense and D2: notifyutil and ioreg work sandboxed; F2 install to ~/.cargo/bin; F3 order with 121140's build-queue change) (docs/reviews/2026-12-06-125915-design-review.md); review: fixes asked
- 2026-12-06 15:56+00:00: review asked fixes F1-F3; back to designer-trouble
- 2026-12-06 15:56+00:00: design revised for review F1-F3 (docs/reviews/2026-12-06-125915-design-review.md)
- 2026-12-06 15:57+00:00: revised; re-check
- 2026-12-06 15:57+00:00: reviewer-2: design re-check passes (F1-F3 fixed; safe script dropped, only D1 is the human's) (docs/reviews/2026-12-06-125915-design-review.md); review: passed
- 2026-12-06 15:57+00:00: re-check passes
- 2026-12-06 15:58+00:00: gate: passed; matches the human's 20:59:06 ask (sensors become separate tools); no security change: no new script, today's reads only, agents run fx-sense in run-shell sandboxed; D1 taken: crate macroharness-sense and binary fx-sense in maha's workspace, no new repo; two nits to the engineer


## The human's words

- 2026-12-06 12:59:06+00:00: "What I would Say is we should log a medium priority item to kind of rip out the sensors in a sense, like the sensing at the heat level, etc., and the software sensors, and those could probably become separate separate tools or something like that. But we don't need to do that right now."

- Split: the harness part is arch item 125915
