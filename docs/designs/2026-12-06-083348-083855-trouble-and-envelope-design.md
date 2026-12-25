# Design: an agent in trouble, and the red mail envelope (083348, 083855)

- **Author:** `arch/designer-trouble`
- **Fallback contact:** `arch/leadarch`, if the author is unresponsive
- **Don't edit this design yourself:** ask the author, or the fallback contact, by macromail
- **Backlog item:** [083348](../product-backlog/20261206083348-mail-envelope-red.md), the red mail envelope
- **Backlog item:** [083855](../product-backlog/20261206083855-agent-in-trouble.md), an agent in trouble
- **Analyses:** [083348-mail-envelope-red.md](../analyses/083348-mail-envelope-red.md) and [083855-agent-in-trouble.md](../analyses/083855-agent-in-trouble.md), both passed review and their gate


## Overview

- **The mail envelope turns red when the agent waits on the human:** Failed, Needs approval, Has a question, Paused for credit, Unknown
- **Every other envelope is a quiet grey** (the secondary label colour), not today's orange: orange no longer means anything on an agent's row
- **This is narrower than the human asked:** he asked for red on every inactive agent with mail
  - the reason: mail usually starts an inactive agent within seconds, so red at every wake would stop meaning "needs you"
  - the gate took this default, and the human may overrule it (D1)
- **An agent in trouble is spotted by time:** its state is right, but has lasted too long, or its mail has waited too long
- **maha reports the times:** how long each agent has been in its state, and how old its oldest mail is
- **The macrolead's five-minute check judges them,** fixes what its tools allow, and tells the human the rest, one line per agent
- **The scopes show the times** in words beside the state; no new state and no new look
- **So the case the human likely saw** (mail on an off agent that never started it, 083150) is never red: the macrolead tells him instead


## Decisions for the human

- **D1: which envelopes turn red** (a narrowing of what the human asked, so his to confirm)
  - **Default (the gate's):** only when the agent waits on him, as above
  - **The other option:** every inactive agent with mail, as he asked; it flashes red at each wake
- **The rest takes the designers' and the gate's defaults,** listed under each repo below; none touches security or renames anything


## Detail for the engineers


### What the human sees

- **The envelope:**

  | The agent's state              | Envelope   | Its words (tooltip and screen reader)        |
  | ------------------------------ | ---------- | -------------------------------------------- |
  | Failed                         | red        | "3 messages; it failed, and may fail again"  |
  | Needs approval, Has a question | red        | "3 messages, delivered after you answer"     |
  | Paused for credit              | red        | "3 messages, delivered after you add credit" |
  | Unknown                        | red        | "3 messages; the app can't tell its state"   |
  | Held (has mail)                | quiet grey | "3 messages wait for you to carry it on"     |
  | every other state              | quiet grey | "3 messages"                                 |

  - one message says "1 message"
  - the words end with the oldest's age when over a minute: "3 messages, the oldest 12 min old"
  - an active agent's envelope stays, in quiet grey (default: no rule to hide it mid-turn)
  - the recipient mark (the envelope on the agent that gets its microspace's mail) is unchanged
- **The state's time:** wherever an app already names the state, it adds how long it has lasted, once over a minute: "Held (has mail) for 14 min"
  - FXMacroscope: the state icon's tooltip (`stateLabel`), on every agent row
  - FXIsoscope: the agent screen's status block, and the row's screen-reader label
  - the time ticks each minute; under a minute it says nothing
- **What the human hears from the macrolead:** one line per agent it couldn't fix, e.g. "`miha/engineer`: Starting for 6 min; restart it (I can't)"


### mitp (fx-microprotocol): the wire

- **`AgentEntry`** (the `list-agents` entry) gains, each optional and omitted when unknown:
  - `since`: when its `status` began
  - `mail`: how many messages wait for it
  - `mail_oldest`: when the oldest of them was sent
- **The `agents` answer** gains `unclaimed`: mail for a conversation no agent holds, each `{microspace, conversation, mail, mail_oldest}`; omitted when none
- **`SummaryFields`** gains `status_since`, beside its `status`
- **Every time is offset-aware,** as `started` is: `2026-12-06 11:40:00+00:00`
- **Additive only:** a minor bump; older readers ignore them; docs in `agents` and `docs/agent-status.md`
- **maha's own wire carries the rest** (below): the summary's `mail_oldest`, and the `conversations` item's


### maha (fx-macroharness): the facts

- **Its own wire** (`macroharness-wire`): the summary's `mail_oldest`, beside the `mail` maha inserts; `ConversationInfo` gains `status_since` and `mail_oldest`, beside its `status` and `mail`
- **`since` for an agent it runs:** when maha last saw its `status` change; a restart's new session starts a new one
- **`since` for an off agent,** whose status is worked out on demand (`off_status`):

  | Off status       | `since` is                                       | Its source                        |
  | ---------------- | ------------------------------------------------ | --------------------------------- |
  | Exited, Failed   | when its session ended                           | a new end time (below)            |
  | Inactive         | when its session ended                           | a new end time; absent if none    |
  | Held             | when it was held                                 | the stop's `at`                   |
  | Held (has mail)  | the later of the stop's `at` and the oldest mail | the stop, and the mail's ids      |
  | Active elsewhere | when maha first saw the other lock               | in memory; absent after a restart |

- **The new end time:** maha records the time of every session end it sees (an exit, a failure, Stop Now, a close, a shutdown)
  - `RememberedEnd` is `deny_unknown_fields`, so an older maha would refuse a new field in it
  - so the times go in a file of their own beside it (default), which an older maha never reads, and a downgrade still starts
- **`mail_oldest`:** from the oldest waiting message's id, which is its UTC send time, given with the local offset
- **`unclaimed`:** the mover's "not its conversation" holds, already counted, with their oldest message
- **Logging:** an `info` line per status change, with the agent, the old and new status and the time, so the log shows how an agent got stuck
  - except a change between two working states (Waiting on AI, Tool running, Compacting), which comes at every tool call
- **No judging in maha:** it holds no limits and raises no alarm


### miha (fx-microharness): `list-agents`

- **It shows the new fields** in each entry, and the `unclaimed` list
- **A new optional filter, `older_than`:** minutes per status token, plus `mail` for mail age, e.g. `{"starting": 2, "waiting-on-worker": 30, "mail": 10}`
  - an agent is listed when its status is named and has lasted longer than that, or its oldest mail is older than `mail`
  - unclaimed mail is listed when older than `mail`
  - with no filter, every agent is listed, as today
- **Why a filter:** the check runs every five minutes over every microspace, so it reads only what is past a limit
- **It holds no limits itself:** the caller passes them; the filter is a general piece any agent can use
- **Layering:** `list-agents` stays a miha tool (the listed gap); this neither narrows nor widens it


### scki (fx-scopekit): the rule and the words

- **`AgentStatus.mailMark(count:oldest:now:)`** returns the envelope's tone (`needsYou` when `waitingOnYou`, else the quiet grey) and its words, as the table above
- **The state's time words:** `"for 14 min"`, `"for 2 h 10 min"`, nil under a minute; one helper both apps call
- **Decoding:** reads `status_since` and `mail_oldest` on the summary and the `conversations` item; absent means no time shown
- **`SessionStatusKind.tone`'s comment** ("Orange means this needs you") is corrected to the rule for the looks


### macs (FXMacroscope) and isos (FXIsoscope): draw it

- **macs:** the list's `mailMark` (`ListNavigatorController.swift`), `SessionRow.swift` and `ViewerRow.swift` take tone and words from `mailMark`; the state tooltip adds the time words
- **isos:** the sidebar row's mail slot, and the mail-waiting rows (`envelope.badge.fill`, today orange), take tone and words from `mailMark`; the agent screen's status block adds the time words
- **Other oranges** (the attention tone, the audit rows, warnings) are left alone; a sweep of orange on agent rows is filed as its own item (default)


### arch: the five-minute check

- **A new step in the `arch-coordinating` skill's "The five-minute check":** `list-agents`, `microspace` `all`, with `older_than` the limits below
- **The limits live in the skill,** to be tuned there:

  | Listed when                                | Limit  |
  | ------------------------------------------ | ------ |
  | Starting, Restarting, Exiting              | 2 min  |
  | Tool running (`waiting-on-worker`)         | 30 min |
  | Paused till reset                          | 10 min |
  | mail unread, any state, and unclaimed mail | 10 min |

  - mail age covers the off and held cases (Inactive, Held (has mail), Active elsewhere, Failed): with no mail, none of them is trouble
  - Tool running with a build-queue claim (`build-queue show`) is a build: its limit is the claim's minutes
  - Paused till reset is trouble only once its `limit`'s reset time has passed
  - old mail on a working agent is normal mid-turn: only its Tool running limit counts
  - Paused by pacer is never trouble, so it isn't named
- **What the macrolead tries first,** with today's tools only:
  - mail an agent that is off or idle with old mail; `agent-wake` one that is asleep
  - `carry-on-agent` a stop it set itself; ask `arch/comms` about one it set
  - `start-agent` a fresh one when the old can't be brought back
- **What goes to the human,** one line per agent, after one try: a restart, another's stop, a stale package copy (083150), a stall mid-tool, a missed reset
- **Who checks the checker:** `arch/comms` reads `list-agents` for `arch/leadarch` with the same limits as it handles each burst of mail, and tells the human if the macrolead is stuck
- **Side:** all of this is a way of working; nothing in the harness enforces it


### Rollout and order

- **No migration:** every field is optional, so each program ships on its own and shows nothing until the one below sends it
- **The steps** (each about 30 minutes; the plan names them):

  | Step   | What                                                       | After                    |
  | ------ | ---------------------------------------------------------- | ------------------------ |
  | mitp-1 | the new fields                                             | nothing                  |
  | scki-1 | `mailMark`, the time words, decode the fields              | mitp-1                   |
  | maha-1 | running agents' `since`; `mail_oldest`; log status changes | mitp-1                   |
  | maha-2 | off agents' `since` and the end times; `unclaimed`         | maha-1                   |
  | miha-1 | show the fields; the `older_than` filter                   | mitp-1                   |
  | macs-1 | the envelope and the state tooltip                         | scki-1                   |
  | isos-1 | the envelope, the mail-waiting rows and the status block   | scki-1                   |
  | arch-1 | the five-minute check's step and limits                    | maha-2, miha-1 installed |

- **The red envelope ships without maha:** scki-1, macs-1 and isos-1 need only today's `status` and `mail`; mail ages show once maha-1 is installed, off agents' times once maha-2 is


### Fit with the principles

- **Design philosophy:** it revises what exists and adds no concept
  - the envelope takes its colour from the existing `waitingOnYou`, and orange as "needs you" goes
  - the states gain a time, `list-agents` gains the mail and a general filter
  - judging stays with the AI, in a skill; no script polices the agents
- **Layering:** maha owns the facts; scki holds the rule; the apps only draw; the gap "the apps carry domain logic" is left as it is


### Out of scope

- **Fixing each cause** (083017, 083150, 080931, 121617, 101208): each has its own item
- **New tools for the macrolead** to restart another agent or lift another's stop: a harness change, for a later item if the check shows they're needed
