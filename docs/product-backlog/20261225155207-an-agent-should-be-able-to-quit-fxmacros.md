---
created: 2026-12-06 12:52:34+00:00
status: doing
priority: medium
tags: [enh, review-analysis-done, needs-human]
---

# An agent should be able to quit FXMacroscope on the human's word, with his approval (ways-of-working part)

- **This item:** the part of arch item 125234 whose files moved to fx-agentic-wow
- **How it was split** (005139 list): harness code stays; the coordinator role moved
- **The original text follows unchanged;** the harness part stays in arch

## What

- **Today:** quitting FXMacroscope is a human-only command, so no agent is offered it; the standing rule is that only the human quits or relaunches it
- **Wanted:** a tool an agent can call when the human asks it to quit FXMacroscope ("kill everything"), asked y/N every call
- **Quitting is a kill, not a shutdown:** agents stop mid-step, with work uncommitted; the orderly shutdown is arch's procedure (`.microspace/AGENTS.md`, "Shutdown")
- **Security:** a new kind of host action, so the human approves the design; every call shows in the audit log
- **For analysis:** whether a relaunch belongs with it; how the standing rule changes ("only on the human's word" rather than "never")


## Plan

- 2026-12-06 12:52+00:00: filed at `medium`, at analyse-todo; every entrance is closed (the human, 20:43), so it waits
- 2026-12-06 15:42+00:00: coord-analysis: investigator-c
- 2026-12-06 15:42+00:00: investigator-c started
- 2026-12-06 15:44+00:00: coord-analysis: handed to reviewer-7
- 2026-12-06 15:47+00:00: reviewer-7: analysis review asks for changes (small): one tool name, stop stays never-agent, audit measure survives the quit, a question on which agents get it; docs/reviews/2026-12-06-125234-analysis-review.md
- 2026-12-06 15:47+00:00: coord-analysis: review asked small fixes; investigator-c revising
- 2026-12-06 15:48+00:00: coord-analysis: revised; reviewer-7 re-checking
- 2026-12-06 15:48+00:00: reviewer-7: re-review passes; security, so its gate escalates to the human; docs/reviews/2026-12-06-125234-analysis-review.md
- 2026-12-06 15:48+00:00: coord-analysis: review passed
- 2026-12-06 15:49+00:00: gate: for the human: security: a new kind of host action, an agent asking to quit FXMacroscope behind your y/N on every call. Approve it? Defaults offered: the quit skips the end-sessions question; no relaunch (stays by hand); every agent is offered it (alternative: leadarch only); named macs-quit (a name for you to agree). Recommended priority: medium (matches)


## The human's words

- 2026-12-06 12:51:53+00:00: "Yeah, like quitting macroscope is kind of kill everything. Not shut down, but kill everything."
- 2026-12-06 12:52:10+00:00: "Do you have the ability to quit macroscope with a yourself, like with a slash command or something?"
- 2026-12-06 12:52:28+00:00: "Let's put down the backlog, medium priority."

- Split: the harness part is arch item 125234
