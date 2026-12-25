# Telling when an agent is in trouble (083855)

- **Author:** `arch/designer`
- **Fallback contact:** `arch/leadarch`, if the author is unresponsive
- **Don't edit this analysis yourself:** ask the author, or the fallback contact, by macromail
- **Backlog item:** [083855](../product-backlog/20261206083855-agent-in-trouble.md)


## Overview

- **The problem:** an agent gets stuck, and nobody notices until the human asks why nothing moves
- **What the cases share:** each stuck agent already shows a state (Starting, Stopped (has mail), Active elsewhere, Paused till reset, Tool running)
  - the state is right
  - what's wrong is that it has lasted far too long, often with mail waiting
- **So the missing signal is time:** how long each agent has been in its state, and how long its oldest mail has waited
- **The outcome wanted:** an agent in trouble is noticed within minutes, by the macrolead first, and by the human only when it needs him
- **The proposed shape:** maha reports the facts; the macrolead's five-minute check judges them; the scopes only show them
  - no watchdog in the harness, and no new agent state


## Decisions for the human

| Decision                   | Default proposed                                                                                                                                                                                                                    | The other option                                                                                              |
| -------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------- |
| Who notices first          | The macrolead, in its five-minute check; it tells the human only what it can't fix                                                                                                                                                      | The scopes flag it to the human directly                                                                          |
| How it shows in the scopes | The existing state, with how long it has lasted and the mail waiting; no new look. Matches [083348](083348-mail-envelope-red.md)'s D1 option A: an off agent whose mail hasn't started it is never red, and the macrolead tells you | 083348's D1 option B: its envelope turns red once mail has waited a minute or two, using this item's mail age |
| Who judges "too long"      | The macrolead, from limits in its skill (e.g. Starting over 2 minutes)                                                                                                                                                              | maha, with limits in its config                                                                               |
| What the macrolead may do  | Only what its tools allow today (see "What the macrolead can do today"); the rest comes to you                                                                                                                                      | New tools to restart another agent and lift any stop: a harness change, for a later item                      |


## Detail for the designer

### Desired outcomes (why)

- **Work keeps moving:** a stuck agent costs the queue its slot until someone notices
- **The human isn't the monitor:** today he finds most of these by asking why nothing has moved
- **Found in minutes, not hours:** e.g. the engineers that didn't wake on mail sat for hours (MEMORY, 2026-11-26)
- **Fixed by whoever can:** an agent fixes what its tools allow, and the human gets the rest
- **Few false alarms:** a long build or a pacer hold is normal, and must not read as trouble
- **The cause is findable:** maha's log shows how the agent got there, so its fix can be filed

### The known cases

| Case                                                            | What shows today                                | What's missing                                  |
| --------------------------------------------------------------- | ----------------------------------------------- | ----------------------------------------------- |
| A start that exits at once (083017)                             | Exited or Failed                                | the true reason: `start-agent` says "bad-model" |
| A stale copy of a package, active elsewhere, with mail (083150) | Active elsewhere                                | that its mail can never be delivered            |
| Engineers that didn't wake on mail (MEMORY, 2026-11-26)         | Idle or off; maha's log "mail held"             | how long the mail has waited                    |
| A stale stop after turn (MEMORY, 2026-12-04 and 12-05)          | Stopped (has mail); "held (stopped), 8 waiting" | how long it has been held                       |
| Stuck at Starting (080931, 002753)                              | Starting                                        | how long it has been starting                   |
| Not resuming after a usage limit (121617)                       | Paused till reset                               | that the reset time has passed                  |
| Tool calls that stall (101208)                                  | Tool running                                    | how long the call has run                       |

- **Each cause has its own item:** this item is about noticing, not about fixing those causes

### The signals that exist

- **The agent states** ([the agent states design](../z_archive/2026-12-01-agent-states-design.md)): maha sends each agent's state to the scopes
- **`list-agents`:** gives each agent's state, but neither since when nor its mail
- **maha's log:** a line each time mail is held, with the reason (no agent, stopped, held elsewhere) and the count waiting
- **maha's log:** each session's end, with how it ended and its exit code
- **The mail itself:** each message's id is its UTC send time, so its age is known
- **Mail no agent will take:** `fx-macromail check --all` counts mail per conversation, including conversations no agent runs (083150's "not its conversation")
- **The build queue:** each claim names the agent's address and its minutes

### Desired functionality (what)

- **Each agent's state says since when:** in `list-agents`, and in the scopes beside the state
- **Each agent's mail says what waits:** the count of unread messages, and the age of the oldest
- **Mail no agent will take is counted too:** mail for a conversation no live or inactive agent holds, with its age
- **The check reads only what's past a limit:** e.g. a `list-agents` filter for agents in a state other than Idle for longer than N minutes, or with mail older than N, so the five-minute check stays small
- **The macrolead's five-minute check reads them:** it lists every agent whose state, or whose oldest mail, has lasted past that state's limit
- **The limits live in the macrolead's skill:** e.g. Starting over 2 minutes, mail unread over 10 minutes while the agent is idle or off, Paused till reset past its reset time
  - **a tool call:** while the agent holds a build-queue claim, the tool is a build, and its limit is the claim's minutes
  - **any other tool call:** over 30 minutes
  - **the pacer holding a turn:** never counted as trouble
- **The macrolead fixes what it can,** then checks again next round (see below)
- **The human hears of the rest:** one line per agent it can't fix, with the state, how long, and what was tried
- **Who checks the checker:** `arch/comms` checks the macrolead's state and age in its own rounds, and tells the human if it is stuck
- **maha logs each state change with its time,** so the log shows how an agent got into trouble
- **A start that fails says why:** `start-agent` and maha's log give the real reason (the 083017 fix covers the misread)

### What the macrolead can do today

- **Mail the agent:** mail starts an inactive agent
- **Wake an asleep agent:** `agent-wake`
- **Lift its own stops:** `carry-on-agent` lifts only a stop the caller set
- **Ask whoever set a stop:** `arch/comms`, or the human
- **Start a fresh agent:** `start-agent`, when the old one can't be brought back
- **The human's, for now:** restarting another agent, lifting another's stop, and a stale package copy (083150), which is fixed by moving files

### Fit with the principles

- **Design philosophy:** revises what exists, adding no concept
  - the states gain a time
  - `list-agents` gains the mail
  - the existing five-minute check gains a step
  - judging is the AI's job, in a skill, so no script polices the agents
- **Layering:** maha owns the facts, as it holds the sessions and the mail; the scopes only show them
  - it neither narrows nor widens the gap "the macro harness runs suite services", since maha only reports more of what it already knows

### Out of scope

- **Fixing each cause:** each has its own item, listed in the table above
- **Workers' trouble** (a shell that hangs): the agent that owns the shell sees it already
