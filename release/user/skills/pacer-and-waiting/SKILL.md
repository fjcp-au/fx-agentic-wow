---
name:        pacer-and-waiting
description: "Use when another agent is slow to answer, you wait on a reply, or you are about to call `set-pacing`, `agent-sleep`, `agent-wake`, `agent-restart`, `context-compact`, `context-clear` or `send-command`."
---


# Pacer, held agents and waiting

**Use when** another agent is slow to answer, you are waiting on a reply, or you are about to change the pacer, put an agent to sleep or wake it, or restart or compact (under FXMacroscope).

- Covers the agent that waits on a held one, not the held agent, which is not running
- The tools' descriptions say how each is called; this says when


## A slow agent is not a broken one

- **The macro harness holds an agent** when it is limited, or when the pacer has no slot for it; its reply then comes late
- **Don't chase it,** and don't send the same request again: mail waits for it, and sending twice makes two jobs
- **Do other work** meanwhile, and end your turn if nothing else is ready; its reply wakes you
- **To see who is active,** `list-agents`; a quiet agent in that list is waiting, not lost


## The pacer

- **`set-pacing` asks the human y/N on every call,** and is refused while he is away
- **Never change the pacer to speed yourself up:** tell the human if work is blocked on it
- **The night-mode lines in the user's `AGENTS.md`** say what to do while he is away; arch's own rules for the pacer are in its `AGENTS.md`


## Sleep, wake, stop

- **A sleeping agent wakes on mail;** a stopped one waits for the human (or `carry-on-agent`, see the `fx-agents-start` skill)
- **Sleep and wake are for file agents and idle agents;** don't put an agent to sleep to save a limit


## After a relaunch or a hold

- **After a relaunch** agents return through the paced Resuming queue, so they come back one at a time
- **Its first turn carries `[resumed: ...]`:** see the `after-a-cut-off-turn` skill
- **No line says an agent was held:** the held note is for the human's panel only
- **The harness's own lines are** `[resumed: ...]`, `[restart: ...]` (after a reinstall or a restart) and `[place: ...]`


## Sending another agent a command (`send-command`)

- **Use it** to move other named agents to another provider, model or tier, for example when their account is at its limit
- **The call is `send-command AGENT... provider|model|tier NAME`:** one or more named agents (never `all`), then the command and its name, or `default` to remove the pin; the tool's arguments are `agents`, `command` and `name`
- **`/emergency-on` and `/emergency-off` keep their own route and rule:** the human's word only
- **`/claude-account` already moves every agent:** don't send it
- **Each send asks the human y/N:** it is for when he is there, not for night work
- **Never name yourself:** to change your own provider, model or tier, run the command yourself
- **A sent command is a line held for the agent's next prompt:** it goes ahead of the pacer's hold, a stop and a limit's hold
- **A command passes a stop, and the agent stays stopped:** the command runs, but no turn starts and nothing carries it on
- **A sent command that moves a limited agent off the limit's provider lifts the limit, and starts no turn:** it releases no held lines by itself
  - **The held lines go** with the agent's next prompted line, once the macro harness gives it a slot, or at the macro harness's resume
- **The cut turn is not resent after a lift:** when it matters, ask the agent by mail to redo the work
- **One held line per kind:** sending again corrects a send, since a second `/provider` replaces the first (a held `/tier` or `/model` stays)
- **The outcomes to act on:**
  - `not-active`: nothing was sent, and the agent starts on its own pins; switch it from its transcript, or with `--set-default-provider`
  - `too-old`: nothing was sent; the human types the command in that agent's own transcript, as for `not-active`
  - `not-here`: another harness holds the agent
  - `refused`: nothing was sent; the answer's detail says why


## `agent-restart`, `context-compact`, `context-clear`

- **Call one last in a turn:** it takes effect when the turn ends
- **Only when told, when your context is the problem, or at an item's end**
- **The rule for an item's end** is the user `AGENTS.md` section "Clear your context at an item's end"
- **Approval, from miha 144941:** `context-compact` and `context-clear` on yourself ask none; on another agent they still ask the human y/N
- **Uses:** a restart picks up a new tool or instruction; a compact eases a large context
- **Write down first what must outlive it:** a compact keeps a summary, a clear keeps nothing


### Restarting another agent

- **`agent-restart` takes an `agent` field** (`CODE/NAME`, or `NAME` in this microspace); left out, it restarts you at the end of your turn, as before
- **A child** (an agent you started) restarts at once, with no approval: use it on one that is stuck (a lost approval, a hung turn)
  - the target's turn is cut, and its shell commands stop
- **`force`:** a child with a shell running a command is refused, naming the commands; pass `force` only when those commands are the trouble or can be lost
- **Any other agent** asks the human's y/N, which names the commands a yes would stop, and holds you until he answers
- **With the human away, don't ask:** mail the target's starter (`list-agents` shows it), who can restart it with no y/N
- **A stop stays:** a restart does not lift `stop-agent-after-turn`; the agent takes no turn until it is carried on
