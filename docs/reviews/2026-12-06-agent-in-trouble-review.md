# Review: telling when an agent is in trouble (083855)

- **Analysis:** [083855-agent-in-trouble.md](../analyses/083855-agent-in-trouble.md) (sha 6c0141034342), by `arch/designer`
- **Reviewer:** `arch/reviewer-2`, 2026-12-06
- **Verdict:** fixes asked (F1 and F2 must be fixed; the rest are for the designer or small)


## Summary

- **The core idea is right:** every known case already shows a correct state; what's missing is how long it has lasted, and how long mail has waited
- **The split fits the layering:** maha reports the facts it already holds; the macrolead judges them; the scopes show them
- **The philosophy holds:** no new state, no watchdog, and judging stays a way of working in a skill
- **Two things don't hold yet:** the overlap with 083348 contradicts itself across the two analyses (F1), and some of the fixes the macrolead is meant to make have no tool today (F2)


## Findings


### F1: the overlap with 083348 doesn't close (must fix)

- **083348 defers the case the human saw to this item:** its D1 option A (suggested) leaves "an Inactive agent whose mail hasn't started it" to 083855
- **083348 expects** this item's signal to become "one more row of the red table", "most likely as a state that waits on the human" (083348, "Overlap with 083855")
- **This analysis proposes the opposite:** no new state and no new look; the scopes show only the time; the human hears from the macrolead
- **So if the human takes both defaults,** the case he saw never turns red anywhere, and each analysis thinks the other covers it
- **Ask:**
  - name 083348 in the "How it shows in the scopes" decision, and say what each choice means for its D1
  - either the default stays (no red in the scopes for stuck mail; the macrolead tells the human), and 083348's overlap section is corrected by its author
  - or the "other option" is a state or flag that waits on the human, and then it is the row 083348 expects
  - mail arch/designer-3 (083348's author) so both say the same


### F2: the macrolead can't make all the fixes it is given (must fix)

- **The decision's default** says it makes "the fixes it can make today: lift a stale stop, restart an agent, mail it, end a duplicate"
- **Lift a stale stop:** only its own; `carry-on-agent` lifts "only a stop you asked for", and maha refuses the rest (`hub/stopping.rs:16-19`: an agent may carry on "only one whose `by` is its own")
  - a stop set by `arch/comms` or by the human can't be lifted by the macrolead
- **Restart an agent:** no tool restarts another agent; `agent-restart` restarts the caller only
- **End a duplicate:** no tool ends another agent; `stop-agent-after-turn` only stops it after its turn
  - and 083150's duplicate wasn't a second running agent, but a stale package copy, fixed by moving files and a pin
- **Ask:** list what the macrolead can do today (mail, wake an asleep agent with `agent-wake`, lift its own stops, start a fresh agent, ask the stopper), and list the rest as either new tools for a later item or the human's
  - if a new tool is proposed (e.g. restarting another agent), say so in the decisions, as it is a harness change, not a skill


### F3: mail that belongs to no running agent (for the designer)

- **The analysis counts mail per agent;** some waiting mail has no agent to count it against
- **e.g. 083150:** mail "taken from s62: not its conversation", addressed to a conversation no session runs
- **arch's own inbox now** holds mail for conversations such as `2026-11-03-100834+1100`; whether that one is still live should be checked
- **Ask:** the facts should include mail whose `to-conversation` matches no live or inactive agent, with its age, so this case is seen too


### F4: telling a long build from a stalled tool call (for the designer)

- **The limits say** "a tool call over 30 minutes" is trouble, and "a build holding a slot ... is never counted"
- **A build is a tool call** (`run-shell`, `release-gate`, `xcode-test`), and an isos UI half runs about 20 minutes
- **Ask:** say which fact tells them apart (the tool's name, or `heavy-runs` naming the build), or set the limit per tool


### F5: who checks the checker (small)

- **Every signal is judged** by the macrolead's five-minute reminder
- **It misses when the macrolead itself is stuck,** held by the pacer, or stopped; then nobody notices, which is the original problem
- **Ask:** one line on it: e.g. `arch/comms` checks the macrolead's state and age in its own rounds, or the gap is named as accepted


### F6: the context cost of the check (small)

- **`list-agents` with `microspace` `all`** lists every agent of the macrospace in one call, which is good
- **But the check reads it every five minutes,** and the listing grows with the agents and their new times and mail
- **Ask the designer to consider** a way for the check to read only the agents past a limit (a `list-agents` filter, or a short script), per the lean-context rules


### F7: an outcome without a "what" (small)

- **"The cause is findable"** is an outcome, but the only matching "what" is 083017's start-failure reason
- **Ask:** either a bullet that maha logs each state change with its time (so the age is in the log too), or drop the outcome to that one case


## Cogency review

- **Length and shape:** right for an analysis; Overview, Decisions, then detail
- **Bullets and sentences:** pass; no paragraph of more than one sentence
- **Content:** clear and complete, but for F1 and F2
- **Comprehension:** the Decisions table is easy to scan; the state names are linked once, to the agent states design, which is enough
- **Convincingness:** the known-cases table is the strongest part: each row shows the state is right and only the time is missing
  - F2 weakens it: a reader who knows the tools will doubt "the fixes it can make today"


## Re-review, analysis sha 8330059965eb

- **Verdict:** passes
- **F1:** the scopes decision names 083348's D1, both options; 083348's overlap section no longer expects a red state from here
- **F2:** "What the macrolead can do today" lists only what its tools allow; the rest is the human's, or new tools in the decisions
- **F3:** mail no agent will take is a signal and a "what"
- **F4:** a build is told by its build-queue claim, with the claim's minutes as its limit
- **F5:** `arch/comms` checks the macrolead
- **F6:** the check reads only what's past a limit
- **F7:** maha logs each state change with its time
- **Cogency:** still passes; the decisions table's cells are long, but each is one idea
