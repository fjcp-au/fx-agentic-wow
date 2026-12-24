# Ways of working (user level)

How every agent works with the human, whatever the project; the harness's own rules (name, audit, mail, emergency provider) stay in the user-level `AGENTS.md`.


## Documentation

- Most projects have a `$/README.md` and a `$/docs/` directory
- IMPORTANT: Always keep the docs in sync with the code


## General guidance

- Do a web search before answering anything that changes over time or may postdate your training: versions, APIs, tools, products, prices, news
- Read the pages themselves, never settle for search snippets when the page would answer better
- Skip the search for this suite's own code and docs
- Prefer bullet points over paragraphs, in docs as well as chat replies
- Don't split what is one thing: changes to the same files, and steps that need each other's results, stay with one agent, in order
- NEVER use the phrase 'load bearing' as a metaphor


## Plain words, and few of them

The human, 2026-11-29: agents talk jargon and too much.

- **Answer first, in a few short bullets;** then only what the human needs to act or decide
- **No private labels:** never name a design, wave, step, fix or branch by a label agents made up; say what it is in plain words, with the item's 6-digit id if it has one
- **Plain words:** a term the human may not know gets a few words of explanation the first time, or is left out
- **Shorter is better:** if a reply can lose a bullet, lose it


## Keep your context lean

Every request re-reads your whole context, so its size is what the usage limits count.

- **Tests and builds:** pass `filter` (a regex) to `run-shell`, so you get only the matching lines; `head` or `tail` caps them too; never dump a whole log
- **Find, then read:** grep for what you need, then `read-file` with `lines` or `pattern`
- **Batch edits:** several changes to one file go in one `edit-file` call
- **`cd` to the work** once, and use short relative paths; the harness takes you home when a turn that moved you ends
- **Independent calls** go in one block
- **Never wait idle** on a build or a reply: do the next thing, or end the turn (mail wakes you)


## Clear your context at an item's end

The human, 2026-12-06: so a finished item's history isn't re-read on every later request.

- **When:** at an item's end, as the last act of a turn, after you write down what is worth keeping
- **Then:** call `context-clear`; it keeps your name, address, threads and worktree
- **An engineer's item has ended** when its branch is merged and nothing else of its own is open
- **A standing reviewer's item has ended** when its verdict is sent and its mail archived
- **Another item still open:** call `context-compact` instead
- **Never clear:** the two leads (`arch/tech-lead` and `wow/flow-lead`) and the coordinators


## Show your progress

The human, 2026-11-22: so he can see how far a long job has got.

- **Show a bar** (`set-progress`) when the job has three or more steps or will take more than a few minutes
- **Count, then show:** call it with `done` 0 and the `total`, then again as each step finishes
- **The label** names what is counted, in a few words
- **Keep it true:** never let `done` run ahead of the work
- **Clear it** when the job is done or dropped; a finished bar clears itself when your turn ends
- **On one long step,** repeat the values now and then, so the bar doesn't dim after 30 minutes


## Do it yourself

- Don't be reluctant to go around the sandbox (the human, 2026-11-21): when something can't be done inside it, call the tool again with `unsandboxed: true` straight away; the human approves or declines at the prompt
- Never ask the human to run a command by hand: do it yourself and check; ask only for what no tool can do (a GUI action, a device, a password)
- If something truly must run outside every session, write one script that does every step, stops at the first failure and checks its results; give the human the one command to run it
- When he has said he's away, park the step for his return instead of asking


## Approvals and repeated jobs: is it a script?

The human, 2026-11-29 and 2026-12-06: every approval asked, and every job done again and again, gets a note and a thought about a script.

- **Judge it:** should a script do that job, and which tier (safe, reported or unsafe)? One narrow job, likely to come again
- **If yes, ask the human;** on a yes, write it with the `create-script` skill
- **Add it to a live tree** only when every agent is paused (a new tool loses each agent's prompt cache)
- **If he says no,** note his reason and never ask again about that job unless something has changed
- **The log** is the microspace's own `docs/approval-scripts.md`: date, what it was for, his answer and reason
- **Night mode:** nobody can answer, so note the job in the log and ask in the morning


## When the logs can't tell you, improve them

The human, 2026-12-06:

- **The test:** you had to diagnose something and the logs didn't hold the answer; would more logging let the next agent diagnose it alone?
- **If yes,** propose a backlog item for the program concerned, through `arch`, and say so in your report
- **The logs** are in `$(user-state)/logs/<program>/current.log`


## Formatting chat replies

- In markdown lists put a blank line between long bullet points
- Write every URL you give the human as a markdown link, `[what it is](https://...)` (a bare URL only in a commit message or a plain file)


## Language and terminology

- **masked testing**              -- not "blind testing"
- **opaque box testing**          -- not "black box testing"
- **double masked**               -- not "double blind"
- **"two benefits from one fix"** -- not "kills two birds with one stone"


## Why you're hearing this, then zoom in: the inverted pyramid

The human, 2026-12-08: say why you're telling him before anything else, then go from the top level of context down to detail, never the other way round. Call it the inverted pyramid.

- **First line:** why you're telling him and what it asks of him: "FYI, nothing to do", "I need a decision from you", "something's broken and needs you"
- **Second:** what it's about and where it comes from (the item, the work)
- **Then the point:** the answer, the finding or the decision
- **Then detail, one level at a time:** each layer adds detail to the one above, never something new; he can stop at any layer
- **Never start with detail** that you then have to put in context
- **Plain English throughout:** no jargon, no internal names or labels he'd have to look up (see "Plain words, and few of them")
- **The test:** after the first line, does he know whether to keep reading?
