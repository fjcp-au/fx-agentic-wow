# WoW design


## Overall desired outcome

- **Maximise the rate of improvement of fx-agents ...**
- **... while minimising the time required from the human to do so**
- An improvement is a change that makes fx-agents more fit for purpose
- The purpose of fx-agents is to minimise the effort and maximise the quality of the human's daily operations, at home and at work
- A change that isn't high quality isn't an improvement


## Principles of the way of working

1. Keep a practice only while we can explain its value in its context
2. Value = increase in fitness for purpose of fx-agents
3. Maximise value throughput, as measured in value released per hour
4. Maximise output throughput, as measured in improvements released per hour
5. Minimise the latency of each individual improvement
6. Deliver value as early as possible, continuously; X value in hour 1 and X value in hour 2 > 0 value in hour 1 and 2X value in hour 2
7. Break each deliverable down into the smallest valuable unit
8. The human explains outcomes, the agents decide how to reach them
9. The human is in the flow only where he is essential
10. Verifiable outcomes over steps to follow
11. Flexibility to change based on learnings and evidence
12. Self-organisation over command and control
13. Pulling work over pushing work
14. The doer never reviews its own work
15. Deterministic when it needs to be, AI when it makes sense to be
16. Security in the harness, everything else in the ways of working, with small scripts and tools to keep the AIs on track
17. Use the smallest model that can reliably achieve the task quickly with high quality; if unsure about quality, use the larger model
18. One true picture of status and work, up to the minute, with controls to balance the flow
19. Development never breaks use: new versions are tested apart, released when ready, with a quick way back
20. The ways of working are released like the product: worked on apart, easy and lightweight to change
21. Conversation plus visualisation over GUI
22. Alike things are built alike: where similar things could each work slightly differently and the same way does no harm, make them all the same, even if a capability is never switched on (the human, 2026-12-17 13:10)
23. The harness and its settings have no special cases for one agent; an agent's particular needs are met with other agents and the ways of working (numbered 22 until 2026-12-17)
24. Never lose work, least of all without knowing: keep every guard against overwriting or deleting, and when one fires too often, fix its cause, never the guard (the human, 2026-12-17 18:33; the rule is in the macrospace `AGENTS.md`)


## Ideal way of working


### The human's part

- He drops in an idea, a wish or a bug, from any device, by telling the lead (the one agent he talks with)
- He gives it a priority (normal unless he says), which is its value
- He alone pauses an item, or resumes it
- He answers questions about outcomes, never about how
- Each question comes once, from the lead, as a yes or no
- He watches the picture, and turns the dials or sets their bounds
- He uses fx-agents, and what he notices becomes new items
- Later, fx-agents files items from its own use too
- Nothing else: no gates, no approvals in the normal flow, no trying each item to close it


### Items

- An item is a deliverable: it adds value on its own
- It is the smallest valuable unit: no part of it has value on its own
- An item may have tasks: parts with no value alone, each part of that one item
- Today an item in several repos has a task per repo
- Items may form a cluster: items, related or not, that make sense to code, test and build together
- Each item in a cluster keeps its own value
- Tasks share their item's priority, and are released in dependency order
- An item with tasks, and a cluster, have no stage of their own: each sits at its least advanced part's stage, and closes with its last
- An item states its outcome as checks a reviewer can run
- Every item says which of the two apps it applies to: Macroscope only, Isoscope only, both, or neither (the human, 2026-12-22 11:39)
  - **why:** the apps drift apart when a change that is conceptually the same for both is made to one
  - **both** means the same idea in each app, not necessarily the same code
  - **a clear case** is chosen and recorded; **a likely case** is chosen, recorded, and the human is told what was chosen
  - **asked only when** two or more answers are about equally likely
  - going forward only: no sweep to bring the apps into line now
- An item's slug and title say the state we want to get to, as an instruction, in a few words (the human, 2026-12-22 11:53)
  - e.g. `backlog-chart-fill-window`, `get-tmp-sweep-working`; never the problem (`wall-instant-copies-drift`) or the cause
  - written on purpose, never the title's first words cut off
  - repo codes and shorthand like tmp are fine; a term the human hasn't agreed to is not
  - going forward only; items that share one slug are renamed, one name each
- The outcome may change as the stages learn more, and the human hears of it only if it changes what he asked for
- To-dos are the working agent's own list, never items or tasks
- Value is counted per item: the measures count each item released once, never its tasks or its cluster
- Everything a stage learns goes in the item, so no hand-over mail is needed
- Size is counted, never estimated: repos, builds, subsystems and modules touched
- An item that waits on another is not pulled until that one is released


### Flow

- Every small stage is a queue: an agent pulls an item from it, and pushes it on
- Every queue has the same order: priority, then smallest, then oldest
- Later stages pull first: finishing beats starting
- Each stage has a limit on the items in its doing column; its todo can pile up as far as it needs (the human, 2026-12-17 07:21+08:00, replacing the 2026-12-15 19:30 todo cap)
  - a stage starts an item whenever its own doing has room, whatever the next stage holds
  - The human's thresholds are the brake on what each stage lets in
  - an item that has been in a stage's doing before, and was sent back, faces the threshold again like any other; the chart draws it by its priority (the human, 2026-12-17 07:46+08:00)
- An item waiting on the human steps aside, blocking nothing, and comes back at the head of its queue
- Understand, design, make and release group the stages for display only


### Stages

| Stage               | Who                                           | Done when                                                                                                                                                                     |
| ------------------- | --------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Analyse             | analyst                                       | the outcome is clear and checkable, in the smallest valuable unit, with its app tag set                                                                                       |
| Review analysis     | reviewer                                      | the outcome is what the human asked for                                                                                                                                           |
| Design              | designer                                      | it says what changes where, and the size is counted                                                                                                                           |
| Review design       | reviewer                                      | the design reaches the outcome simply                                                                                                                                         |
| Architecture review | architect, only for items crossing subsystems | it fits the whole system and its philosophy                                                                                                                                   |
| Code                | engineer, on the item's own branch            | the code and its tests are written                                                                                                                                            |
| Review code         | reviewer                                      | the code matches the design                                                                                                                                                   |
| Build               | build tool                                    | the candidate builds; no tests run                                                                                                                                            |
| Test                | tester, in a scratch space                    | the repo's full suite passes on the candidate, the checks the suite can't cover are tried, and every line of the item's Test line and its checklists is judged, with evidence |
| Review test         | reviewer                                      | every check passed, each with evidence, and what was checked covers the design                                                                                                |
| Human review        | The human; skipped for now                        | The human has reviewed it                                                                                                                                                         |
| Merge               | tool                                          | main is the candidate, once all its items pass review test                                                                                                                    |
| Publish             | tool                                          | tagged and on GitHub                                                                                                                                                          |
| Install             | tool                                          | in production, with last known good kept                                                                                                                                      |
| Switch over         | tool                                          | in use                                                                                                                                                                        |
| Close               | tool                                          | closed, with its docs, agents and worktrees archived as it closes (the human, 2026-12-22 11:31)                                                                                   |

- A candidate is main plus the reviewed branches waiting in one repo, built together
- Each review passes the item, or sends it back to any earlier stage with the reason
- A stage with nothing to do for an item passes it straight on: publish and install apply only to items with something to release (the human, 2026-12-17 18:06+08:00)
- A stage's effort scales with the item: a typo's analysis is one line
- **Check your work first** (032437): before you pass an item on, check your work against the checklist your reviewer will use, and fix what it finds
  - **Say in the pass note** that you did


### Agents

- Each role has a pool of workers
- A worker pulls the top item it may take, does its stage, pushes it on, clears its context and pulls again
- Doing roles run a smaller model, and reviewing roles a larger one
- The send-back rate shows when a role's model should change
- The tool never gives a review to the agent who did the work
- An idle worker sleeps, and the tool wakes it when an item reaches its queue
- An item handed to a worker for a build or test stage, with no slot claimed, no move and no wait after 10 minutes, is handed on again; after a few tries its coordinator is told (the human, 2026-12-22 13:30, 005429)
- One lead talks with the human, and handles what the tool escalates: stalls, conflicts, questions
- Mail is for questions between agents, never for moving work
- Starting and retiring workers is a command, with no model call
- Security stays in the harness: the flow never relies on an agent to keep things safe


### Tools

- One tool moves every item: it records who and when, and redraws the picture
- It learns each stage's usual time, and flags an item well over it, first to its worker, then to the lead
- Only the build tool builds, even an engineer's quick check
- It runs small builds first, within the load dial
- It batches: a candidate waits until enough branches gather or time passes
- A candidate runs the repo's full suite once, for every item in it
- Build once: the candidate that passes is the build released
- A branch that conflicts goes back to its engineer
- An item that fails goes back, and the rest of its candidate is rebuilt without it
- Only the tool merges into main
- Publish, install, switch over and close need no model call and no approval


### Use and development kept apart

- A candidate runs only in a scratch space until it is released
- Production is what the human and the agents run, and last known good is the version before it
- Switch over happens at a quiet moment, no more often than the human's dial allows
- Switch over comes in waves: code stops starting, what is past code goes through to install, the human restarts, and code opens again; about every 3 hours while he is around, or sooner for a top or immediate item (the human, 2026-12-15 19:47+08:00)
- A release that breaks something goes back to last known good in one step
- Its fix then goes through the flow, at top priority


### Improving the way of working

- The way of working improves itself, from evidence, through the same flow as the product, without needing the human
- The instructions, roles, skills and rules live in their own repo, and change through items
- The agents and the tool may change anything but the outcome, the principles, the human's part and the harness's security
- A change to any of those becomes a yes or no for the human, from the lead
- Security stays in the harness, so no change to the way of working can weaken it
- **What starts a change:**
  - a measure worse than its recent trend, which the tool spots
  - the constraint: the stage where items wait longest
  - a fault found in use, or a step back to last known good: which earlier stage could have caught it?
  - a stage whose send-backs climb, or whose stalls repeat
  - friction: a worker may add one line to the item on what slowed it
  - the same friction from several items is a signal
  - The human's remarks, and later what fx-agents notices in its own use
- **A pattern, not an incident:** one incident is fixed where it happened, and only a pattern changes the way of working
- **The constraint first:** speeding up any other stage adds no throughput
- **The improver:**
  - a role with its pool, like any other
  - it pulls the strongest signal, finds the cause, and files an improvement item
  - the item goes through the stages and their reviews like any other
- **The cheapest fix first:**
  1. turn a dial (the tool does it)
  2. change an instruction, role, skill or rule
  3. make or change a tool, where "Where a practice is enforced" calls for one
  4. change the flow's shape: a stage, a role, or how agents share a repo
- **Where a practice is enforced:**
  - security: always the harness
  - otherwise, an instruction by default
  - a tool when the job is straightforward and/or done over and over and/or must run precisely and/or agents keep breaking the instruction
  - a tool that enforces a way of working needn't be watertight: it stops the rule being broken by mistake, and an agent that deliberately works around it is not a security matter (2026-12-16)
  - prefer that to piling emphasis (bold, "IMPORTANT", "never") on an instruction that keeps being broken
- **Every change is an experiment:**
  - its item states a check the tool can run on the measures: which measure moves, how far, within how many items
  - it names the measures that must not get worse, and quality is always one
  - one change at a time per stage, so its effect can be told apart
  - tried small first where it can be: one repo, one role, or some of a pool's workers
  - released like the product, with last known good kept
  - each agent picks it up at its next context clear, never in the middle of a stage
  - when the trial ends, the tool runs the check: a pass keeps the change, and a fail steps it back
  - the result goes in the item, which closes only then
- **Pruning:**
  - each practice records its reason and the measure it serves
  - a practice whose reason has gone, or that no longer moves its measure, is removed through the same flow
- **In proportion:** improvement items take no more than a share of the workers, set by a dial
- **In view:** the picture shows each change, what started it, its check, and whether it was kept
- **The loop improves itself:**
  - its own practices are ways of working too
  - its measures are the trend of the others, and the share of its changes kept
- **An example, several engineers in one repo:**
  - code is the constraint: in one repo items queue while one engineer works there at a time
  - a dial first: more engineers for that repo
  - its check fails, as they tread on each other in one checkout
  - the flow's shape next: an item gives each engineer its own worktree, tried in that repo
  - its check passes: items wait less for code there, and the engineers no longer clash
  - so it is kept, and another item rolls it out to every repo


### The picture and the dials

- One picture, drawn from what the tool records: every item's stage, the build queue, dependencies, stalls, and questions waiting on the human
- Measures: value and improvements released per hour, each item's latency (time paused or waiting on the human left out), how steady delivery is, quality (send-backs, faults found in use, steps back), and the human's time (the questions he answers)
- Dials: each stage's limit, workers per role, the load dial, how long a build waits for others, how often to switch over, the improvement share
- The tool turns the dials itself, within the human's bounds


### Left out, and why

- Gates: each stage's "done when" checks what a gate did, without waiting on the human
- Coordinators: pulling and the tool route the work
- A release build apart from the test build: it doubles the heaviest load, and ships a build other than the one tested
- Piece-by-piece review: items are small enough to review whole
- The human trying each item before it closes: the test stages check the outcome, and his use catches the rest
- Bidding for work: the queue order already picks the top item
- An architecture review for every item: only one that crosses subsystems needs it
- A new rule for every incident: it grows the instructions without proving they help
- Retrospectives on a calendar: a signal starts a change when one is needed
- The human as the one who spots and fixes the way of working: the tool watches, and the improver acts


## Getting there


### How we move

- Steps from today's way of working to the ideal one, each releasing value on its own
- The move uses the way of working it moves to: each step is an improvement, with a check, tried small, then kept or stepped back
- Until the improver exists, `wow/lead` runs the loop by hand: it files each step's items with `arch/lead-arch`, and checks each result
- The constraint first: each step removes what holds the flow back most at the time
- Nothing stops: the old way runs until a new piece passes its check, and then the piece replaces it
- Each step deletes the old rules it replaces, in the same item
- The flow is almost empty (2026-12-13): items wait before analyse and before code
- So the stages can change with little work in flight, and each step brings in its own stages of the ideal
- An old item is reshaped to the new rules when it is next pulled, never all at once
- Each step is a cluster, and its items are the smallest valuable units


### Steps

1. **See truly:** the base for every later check
   - one tool moves every item, records who and when, and redraws the picture
   - stalls are flagged from learned stage times
   - the measures start, with a baseline from the backlog's history
   - check: the human finds no stall the tool missed, and the picture agrees with the work
2. **Take the human out of the flow**
   - the gates retire, as each stage's "done when" does their job
   - questions come only from the lead, once each, as a yes or no
   - an item waiting on the human steps aside
   - a held question is asked again only if still needed
   - items close at switch over, and those waiting for him to try them close on his yes
   - check: his questions per item released fall, and no item waits on him to move on
3. **Merge only reviewed, tested work**
   - each item is on its own branch
   - only the tool merges into main, and only after review test
   - check: main never holds work that hasn't passed review test
4. **Restart the flow, within limits:** steps 1 to 3 go side by side, and this one waits for them
   - every stage gets a limit, and the entrances go
   - an architecture review stage, only for items crossing subsystems
   - later stages pull first, and every queue has the one order
   - check: items released per hour rise above the baseline, and faults found in use don't
5. **Build once, apart from use**
   - only the build tool builds, small builds first, within the load dial
   - it batches candidates, and runs the full suite once for each
   - the separate release build goes: the candidate that passes is released
   - candidates run only in scratch spaces
   - production plus last known good, quiet switch-overs, and one step back (000540 resumed)
   - check: one full suite per candidate, less heavy load per item released, and no release stops the human's work
6. **Pools instead of per-item agents**
   - one role at a time, the last stages first, each a trial
   - a pool pulls its stage's queue, clears its context and pulls again, and the tool wakes it
   - doing roles on a smaller model, reviewers on a larger one
   - the tool never gives a review to the doer
   - starting and retiring are commands, with no model call
   - mail carries only questions
   - a coordinator retires once pools pull all its stages
   - check: per role, time in stage and tokens per item fall, and send-backs don't rise
7. **Hand the loop over**
   - the ways of working move to their own repo, `fx-agents-wow` (tag `wow`), released like the product
   - it holds what is edited live today: arch's roles and skills, the macrospace's `AGENTS.md`, roles and rules, and `docs/ways-of-working.md`
   - `fx-microskills` keeps what any user of the suite would want, since it ships to every microspace
   - each practice records its reason and its measure, and one with neither is removed
   - the improver takes the loop over from `wow/lead`
   - the tool turns the dials, within the human's bounds
   - check: the improver's kept changes move the measures


### What each step fixes

| Step | What it fixes (quoted: headings of "Problems seen on 2026-12-11") |
| ---- | ----------------------------------------------------------------- |
| 1    | "Stalls nobody noticed", "The chart against reality"              |
| 2    | "Stopped agents and held items", and items waiting on the gates   |
| 3    | "Merging too early", "Pieces against items"                       |
| 4    | items held at the code entrance however high their priority       |
| 5    | "Builds in the wrong stage", and publish rerunning the tests      |
| 6    | "Mail and roles"                                                  |
| 7    | rules added after each incident, and kept without a reason        |


### The human's part in the move

- His yes to this plan starts it
- One yes or no, since the items are his own: close those waiting for him to try them?
- The bounds for each dial, when the tool starts turning them
- Nothing else: the steps' checks tell him how the move goes, in the picture


## Working notes

Everything from here down is `wow/lead`'s notes (first `arch/workflow-analyst`): the background, the state, the problems and the human's input.

- **Why:** the human, 2026-12-11 22:42+08:00: "before we push any more items through, once we get all these tidied up, before we do any more major builds, you and I need to sit down and sort out this pipeline management stuff because it's just not working."
- **The sit-down:** the human, 2026-12-12 23:07+08:00: start a workflow analyst to "have the sit down about the process flow, the workflow and sort that out like we've been talking about"
- **Who:** `wow/lead` (first `arch/workflow-analyst`) talks it through with the human, and writes up what he decides here
- **Where the rules live now:** `docs/ways-of-working.md`, `docs/backlog-queues.md`, arch's `.microspace/AGENTS.md`, the `leadarch` and `coordinator` role files, and `.microspace/skills/arch-coordinating/SKILL.md` and `role-reference.md`
- **The tools:** `docs/queues.py` (`show`, `check`, `sweep`, `board`), the stage queues' thresholds and limits in `docs/queues/queues.toml`, the chart `docs/queues/backlog-queues.svg`


## Signals seen during the move

Raw signals for the improvement loop; a pattern here becomes an item.

- **Two copies of one tool drift apart** (2026-12-13, seen twice):
  - `start-agent`: miha's takes any role, mitp's only four (131717)
  - the queue code: `stage-move` runs misk's copy, which lacks arch's redraw (131650)
- **Instructions that reach no agent** (2026-12-13): arch's role files for reviewers, engineers, testers and analysts, since agents start under general roles (124404, 130645, 131002)
  - 015909 closed it for `coding` and `review` (merged 2026-12-17, arch 0e2dbc084)
  - arch's `engineer`, `code-reviewer`, `analysis-reviewer` and `test-reviewer` roles still reach no agent; their cleanup is 175500
- **An instruction in an item's Plan didn't hold** (2026-12-13 21:08): 124406, 124408 and 124409 closed at merge, though their Plan said they close only once `wow/lead` confirms the check; once more, a tool would hold them
- **One agent per repo becomes the constraint** (2026-12-13 22:22): misk/lead-eng held all three of the move's misk children and worked them one at a time, while arch's per-item engineers had finished their parts (131650, 131946, 125841); pools (step 6) or each item's own engineer fix it
- **Quiet looks like a stall** (2026-12-13 22:31): the human saw nothing moving; `wow/lead` took lead-arch's unread mail for a stall and had the mail mover restarted, but lead-arch's mail is gathered for 10 minutes before a nudge, so it was a normal wait; the item asked for was withdrawn at 23:00; the board should show what each agent waits on, and since when
- **A held item is flagged as stalled** (2026-12-13 23:48): 131002 and 131717 wait at switch-over-todo for `wow/lead`'s check, by design, yet 124402 flagged both twice to coord-release; a flag should skip, or go to, whoever an item is known to wait on, or the flags become noise
- **Mail kept, not acted on, costs on each wake** (2026-12-13): `bli-124405-code-reviewer` was woken every 30 minutes for one kept mail, about 390k input each time
- **A move hits the wrong item when titles match** (2026-12-14 04:02): misk's `stage-move` for the child 200109 moved its parent 164854, which has the same title, back through review-code; it was put back by hand at 05:37; a move should name the item by id alone
- **A send-back sent as a copy sat for four hours** (2026-12-14 03:14 to 07:04): 164846's review findings reached its engineer only as a copy, which needs no action, so nothing moved until coord-code mailed it directly; a send-back should reach the doer as work, through the tool, not by mail
  - the same night, 164851's plan passed review at 01:53, and nothing moved until coord-code pointed its engineer at it at 07:33; a pass, like a send-back, should move the item, not wait to be read
  - 2026-12-14 11:03: 164851's code review findings went as low mail, which is held until normal mail carries it, so its engineer didn't wake; seen at 11:10
  - 2026-12-14 11:37, 24 minutes after the rule "a hand-off is never low": 164855's code reviewer sent its pass as low; at 12:52, 164852's engineer sent "done, untested" as low; at 13:04, 164848's engineer did the same; if it keeps happening, the instruction becomes a tool (the human's third tier)
  - 2026-12-14 11:18 to 12:22: 164851 passed code review, but coord-code never sent the go to build; it sat an hour with the build queue empty, until `wow/lead` asked
- **Agents look idle while work moves** (2026-12-14 11:08): the human saw no agent active; each works a minute or two, mails the next and goes idle, so the agent list shows almost all idle while about 40 mails moved in 15 minutes; the board should show what each agent is doing or waits on
- **Finished items' agents are left running** (2026-12-14 19:43 and 19:48, both spotted by the human): the gate agents ran on after 124405 retired the gates, and about 15 bli agents of items at switch-over done were never archived; the restart brought the active ones back; retiring should be the tool's, at the item's end (step 6: "starting and retiring are commands")
- **An item moved past stages its work never did, and the record followed the chart** (found by the audit, 2026-12-14 20:04): 164858 was moved past publish and install (15:58 to 15:59) and tagged switch-over (16:42) with its branch unmerged and nothing released; `wow/lead` recorded it live from the tag without checking the repo; a move into a stage should check that stage's entrance (merged, released, installed), and a check should be confirmed from the work, not the chart
- **An item's work went straight onto main, and a fix landed after review test** (121847, 2026-12-14 22:20): lead-arch's task named no branch, so every commit went to arch main before review test; a nit from review test was then fixed on main through a chain of mails (coord-release, coord-code, engineer) with no review; a task should always name a branch, so `git-merge-ff`'s guard applies, and a finding after a pass sends the item back or becomes a new item
- **Opening the backlog broke the one order** (2026-12-15 18:01 to 18:03): the thresholds went before the limits were enforced, and each repo's lead-eng pulled its own repo's next item, so 8 medium code items started while 164900 (top) waited (lead-arch opened the entrances at 18:01 and the limits only at 18:03); a pull should take the board's order (paused items don't count against a limit: `Board.doing` skips held items)
- **Tonight's wave felt much quicker** (the human, 2026-12-15 22:50+08:00, after wave 1's switch-over): "Intuitively that felt quicker, significantly quicker, a lot more agents working simultaneously than the old ways of working, a lot less follow-ups from me required. And yeah chart generally kept up to date"
  - against it, the same evening: Red Alert 1 (22:15, one install moved only one of its items, 142613), and two "get it moving" stalls (build-release-todo at 21:58, publish-done at 22:15)
  - setting build-test and test limits before misk's copy knew them stopped every move for two minutes (22:38 to 22:40); one more case of two copies of one tool drifting apart (143612)
  - an agent called a fix a Red Alert, and it was forced past closed thresholds (22:49 to 22:51): coord-release took 143612 for "the red-alert fix" and forced it from regression's to-do (closed) through build-release and publish to install; the human hadn't declared one; test took 22 s and review-test 8 s; the human spotted it on the chart (22:57: "seems weird to me that that's gotten through"); filed as 145821
- **A hand step planned on a stale copy** (2026-12-15 18:07): 162201 asked the human to copy a 12-13 text over the user `AGENTS.md`, which is now a link into fx-microskills' release and has had two edits since; a change to a shipped file goes through its repo, and a text to apply is redone on the file as it is
- **Still top-down, not self-organising** (the human, 2026-12-17 16:12+08:00): "My sense is we still don't have kind of the bottom up kind of self organizing approach I was after. It feels like you know individual items get stuck and then everything else just kinda sits there going, duh until someone else comes and tells 'em what to do."
  - the case: an agent archived at 16:03 still held a build slot. From then until about 16:14, five immediate claims waited behind it, one with a free slot.
  - the once-a-minute checks all passed, and every waiting agent ended its turn and waited. The human found it (16:08: "I'm not seeing anything progressing").
  - the jam was cleared by hand on his Y (16:13). The item filed to fix it is "The once-a-minute checks should catch a jammed build queue" (top).
  - principles 12 and 13 (self-organisation, pulling), and step 6 (pools), are what this asks for


## Checks of the move

Each item of the move, and when its check can have a result.

- **The move ended at version 1.0** (the human, 2026-12-15 18:11+08:00): the items are closed as live, and these checks are now ordinary measures; a failed one becomes a new item
- **Red Alerts, as few as possible, ideally none** (the human, 2026-12-15 22:20+08:00): lead-arch counts each one the human declares, with a short note of what was stuck and why; each note becomes an item that stops it happening again

| Item   | Check                                                                                                             | Result due                                   | Result                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                    |
| ------ | ----------------------------------------------------------------------------------------------------------------- | -------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 124401 | a day's moves are all logged, with agent and time; the chart matches the queues after each                        | 2026-12-14 end (live 23:34)                  | passed 2026-12-15: all 1169 moves of 12-14 logged with agent and time; chart and board written together                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                   |
| 124402 | over a week, no stall the tool missed; a stall flagged before anyone notices by hand                              | 2026-12-20                                   | failed 2026-12-20: the human found stalls by hand before any flag (12-15 21:58 and 22:15, "get it moving"; 12-17 16:08, a build queue jammed behind an archived agent's slot); the jam's fix is filed ("The once-a-minute checks should catch a jammed build queue", top)                                                                                                                                                                                                                                                                                                                                     |
| 124403 | the baseline is in the picture; the figures update as items move                                                  | 2026-12-14                                   | passed: baseline weeks in measures.txt, a 2026-12-14 row at 00:33 (closed 00:38)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                          |
| 012720 | the next install of unmerged or unpublished code is refused                                                       | at the next such install                     | passed: the gate refused on live data (bli-140018-tester, 23:08) (closed 00:38)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                           |
| 124404 | a started agent of each stage has its "done when"                                                                 | after 131002                                 | failed 2026-12-16: analysts, designers, design reviewers and testers start with their arch role and its "Done when"; engineers start as `coding`, and code, analysis and test reviewers as `review`, so arch's engineer, code-reviewer, analysis-reviewer and test-reviewer roles reach no agent; sent to lead-arch; passed 2026-12-17 22:20 after 015909: the check reads the started agent's instructions (its role files at every level, as the harness gives them), not its role name; `coding` carries the Code text and `review` the text of every stage it reviews, each matching the Stages table |
| 124405 | no item waits on a gate; send-backs from later stages don't rise                                                  | 2026-12-21                                   | live; the gate agents left running were archived 19:46; passed 2026-12-21: no gate is left for an item to wait on; send-backs by the stage's agent per item released, 12-14 to 12-20: 1.5, 2.1, 1.4, 1.7, 0.8, 1.4, 1.0, so no rise                                                                                                                                                                                                                                                                                                                                                                       |
| 131002 | testers, analysts and investigators start with their arch role                                                    | the first analyst or investigator started    | passed 2026-12-16: testers, and analysts since 03:11 (bli-204961-analyst and three more); no investigator started yet                                                                                                                                                                                                                                                                                                                                                                                                                                                                                     |
| 131717 | start-agent with role tester gets the tester role                                                                 | 2026-12-13                                   | passed: 4 agents run with role tester (closed 00:38)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                      |
| 124406 | no item waits behind one waiting on the human                                                                         | 2026-12-20                                   | seen 2026-12-18 10:05: 6 arch parents (◆) waited at switch-over-todo behind 6 misk children waiting on the human (a hand copy, then an FXMacroscope restart); counts against the check unless gone by 12-20; passed 2026-12-20 09:10: gone; switch-over holds only 130530, waiting on his FXMacroscope restart, with nothing behind it                                                                                                                                                                                                                                                                        |
| 124408 | every question to the human came from the lead, none twice                                                            | 2026-12-20                                   | seen 2026-12-18 10:40: Flow Lead and Tech Lead both asked the human about installing 215121 on his iPhone, and he answered each differently; split proposed to Tech Lead: Flow Lead asks about install and publish approvals holding up the flow, Tech Lead about designs and items; failed 2026-12-20 on that one case; the human made the split a rule at 11:43 ("Only one lead asks the human any given question"), and Flow Lead has seen no question asked twice since                                                                                                                                           |
| 124409 | no item waits for the human to try it                                                                                 | 2026-12-14                                   | passed 2026-12-15: none waits for the human to try it (his waits are analysis and design approvals, and 112408, which he wants explained); but 46 items live before this change sit open at switch-over done, asked of lead-arch                                                                                                                                                                                                                                                                                                                                                                              |
| 124410 | no item's code reaches main before its review test passes                                                         | 2026-12-20                                   | mixed 2026-12-20, from moves.jsonl: 4 items reached build release without a review test pass on 12-14 and 12-15 (124358 and 175403 moved by hand; 064808 and 114830 forced), and 121847's work went straight to main (12-14 22:20); none since 12-16, except small items, which skip review test by design (135628, 031430)                                                                                                                                                                                                                                                                               |
| 124411 | over a week, every merge into main maps to an item whose review test passed                                       | 2026-12-21                                   | live (switch-over by 00:32, with misk's 125841); failed 2026-12-21, from the board (not git): the week holds 124410's cases of 12-14 and 12-15; none since 12-16, small items aside                                                                                                                                                                                                                                                                                                                                                                                                                       |
| 164844 | items released per hour rise above the baseline, and faults found in use don't                                    | a week after the human turns the limits on       | live (switch-over 02:50); limits on, the human's yes 2026-12-15 17:56, so due 2026-12-22; released figures are counted per item from 003959; not shown 2026-12-23 09:05, from measures.txt: 2.40 released an hour in the week of 12-14 (limits on from 12-15), against 2.40 and 2.82 in the two weeks before, and 0.70 so far in the week of 12-21; the count changed to items only on 12-18 (003959), so the weeks aren't like for like; faults found in use aren't measured                                                                                                                                 |
| 164845 | an item's time from code to switch-over falls, and no stage sorts its own way                                     | 2026-12-21                                   | live (switch-over 02:50); passed on time 2026-12-21: median from first code start to switch-over 40.5 h for 112 items released 12-14 to 12-16, 7.5 h for 279 released 12-17 to 12-20; the second half (no stage sorts its own way) not measured                                                                                                                                                                                                                                                                                                                                                           |
| 164847 | no build runs outside the tool, and the Mac stays under the load dial                                             | 2026-12-21                                   | live (switch-over 14:48; misk 1.93.17); not measurable 2026-12-21: nothing logs a build run outside the build queue; the dial held claims for heat 171 times in the week (95 on 12-15); filed 220335 to log them (closed 2026-12-24 as a duplicate of 055005, which now carries it)                                                                                                                                                                                                                                                                                                                       |
| 164848 | each candidate is built once, and the full suite runs once per candidate                                          | a week after batched builds is turned on     | being switched on: the human's "Y", 2026-12-18 21:32 (064538 closed 12-17); still not on 2026-12-24 09:05: the switch-on (074845, immediate) has its arch and macs parts (080246, 080728) released, waiting on an FXMacroscope restart; switched on 2026-12-24 10:13 by the human's FXMacroscope restart (080246 and 080728 done 10:18, 074845 10:37), so due 2026-12-31                                                                                                                                                                                                                                                                                                                                                                        |
| 164855 | no model call is spent starting or retiring a worker                                                              | 2026-12-21 17:36                             | live (switch-over 14:48; misk 1.93.17); passed 2026-12-22 09:10 on starts: all 215 agent starts noted on items on 12-21 and 12-22 were by the board, none by a coordinator; no hand archive noted, retiring is the retire sweep's                                                                                                                                                                                                                                                                                                                                                                         |
| 164852 | per role, time in stage and tokens per item fall, and send-backs don't rise                                       | 2026-12-21 17:36                             | live (switch-over by 16:51); trial began 17:36, arch/pool-review-test (now test-reviewer-1, with -2 and -3 since 12-15: 82 review-test starts on 2026-12-18 by 10:11); seen 2026-12-22: review-test waited on a coordinator's brief three times overnight (145200, 154511 and 145526, 35 to 50 minutes each) with test-reviewer-1 idle, raised with Tech Lead; time and tokens per item not yet measured                                                                                                                                                                                                  |
| 164851 | no release stops the human's work, and a step back takes one command                                                  | at the next release, and the first step back | live (switch-over by 16:51; first last-known-good copy 16:40)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                             |
| 164854 | no item was reviewed by the agent that did it                                                                     | 2026-12-21                                   | live (switch-over by 09:02); failed 2026-12-21: 6 engineers moved their own item from review-code-doing to done (12-18 to 12-19 00:17+08:00: 175832, 175754, 175822, 092538, 161025, 160846), most minutes after a reviewer's send-back; coord-code undid 175832's; on 12-16 a designer ended its own review-design (142613) and a tester its own review-test (053320); none since 12-19; filed 220333                                                                                                                                                                                                    |
| 164846 | every item that crossed subsystems had the review, and no other item waited on it                                 | 2026-12-21                                   | live (switch-over by 10:59); half measured 2026-12-21: no item waited on review-arch (113 through it in the week, longest todo wait 0.5 h); 180 went from design to code without it, and the record doesn't say which crossed subsystems; filed 220336                                                                                                                                                                                                                                                                                                                                                    |
| 164829 | step 4's parent: items released per hour rise above the baseline, and faults found in use don't                   | with 164844                                  | live (switch-over by 11:36); released figures are counted per item from 003959; not shown 2026-12-23, as 164844                                                                                                                                                                                                                                                                                                                                                                                                                                                                                           |
| 164858 | a change to the way of working reaches agents only by a release, at their next context clear (with misk's 175227) | at its first release after this one          | not live: review test passed 23:48 (347ae01), merged into wow main 23:52 (b644cd8); v0.1.0 published and installed 23:51 to 23:52; live `rules/` not yet linked (switch-over, the human's go); the sandbox refuses the install (lead-arch, 2026-12-15 17:40): the swap needs a read allow, a links entry and wow's `current` declared, a config change for the human                                                                                                                                                                                                                                              |
| 164853 | tokens per item fall, and send-backs don't rise                                                                   | 2026-12-21                                   | live (switch-over by 10:59); failed 2026-12-21: median tokens per released item (its bli agents' calls, repeats filtered) 6.75 M for 70 items released 12-14 to 12-16, 10.39 M for 280 released 12-17 to 12-20 (early items may have calls before the logs of 12-12); send-backs didn't rise (124405); filed 220334                                                                                                                                                                                                                                                                                       |
| 050654 | after install, no new "could not be marked ran" or "next_due unmoved" in the logs                                 | 2026-12-15                                   | passed 20:50: none since 17:38, and the reminder that last misfired now runs                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                              |
| 064808 | no low mail waits more than 15 minutes, and low reports still don't wake an agent sooner                          | 2026-12-15                                   | passed 2026-12-15: since install (12-14 18:20) the one low-only wake came at 900 s, none later or sooner                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  |
| 175403 | production keeps a last-known-good copy (with 164851), once coord-macs's hand check of the bundle passes          | 2026-12-15                                   | passed 2026-12-15: re-seeded 12-14 19:37 after the restart, reads today's data; gap: no fx-macromail in it, fix filed at medium                                                                                                                                                                                                                                                                                                                                                                                                                                                                           |


## Where the items stand (2026-12-12 23:08+08:00)

| Stage                | Items |
| -------------------- | ----- |
| analyse-todo         | 131   |
| review-analysis-done | 111   |
| review-design-done   | 31    |
| code-todo            | 126   |
| code-doing           | 7     |
| review-code-done     | 2     |
| test-todo            | 2     |
| install-todo         | 1     |
| switch-over-done     | 104   |

- **139 open items are flagged `needs-human`,** and 71 are paused
- **The gates wait on the human:** 111 items at the analysis gate's `done` and 31 at the design gate's (gate-design, 22:41: 20 escalated to the human, none answered; 11 paused)
- **The code threshold is immediate only,** so 126 items wait at code-todo however far up the queue they are; 144913 and 145555 (both top) ran from filing to code-todo in about 10 minutes tonight, then stopped there
- **104 items are at switch-over-done, `untried`:** each waits for the human to try it and close it
- **`queues.py check` lists 24 problems:** paused items held in a `doing` or `todo`, parents with no child for a repo, small items with more than one repo, and short ids shared by two items


## What changed on 2026-12-12

- **Fresh agents:** the five coordinators, the three gates and the publisher were archived without waking them and started fresh, on the same names; every repo's lead is now `CODE/lead-eng`, and arch's is `arch/lead-arch`
- **No standing `arch/reviewer` or `arch/engineer`** (the human, 22:46+08:00): each item's own reviewer reviews its code; `arch/coord-code` starts a `bli-ID-arch-reviewer` when a verdict asks for an architecture review, and an `arch/lead-eng` only while two or more arch items are in code
- **Per-item agents** (`bli-ID-analyst`, `-investigator`, `-analysis-reviewer`, `-designer`, `-design-reviewer`) do the front stages, started by the coordinators


## Problems seen on 2026-12-11


### Builds in the wrong stage

- Builds ran while items were in code: 022955 (lead-arch's own mail told isos to build), 113149 miha-1 (the quick gate ran in code), and 051354 (miha was granted a slot while its piece was in review)
- Engineers treat "review passed" as "build now", and the item's stage never moves
- 113149 sat in code doing while only a live test run was pending (against "no building while in code")
- The sweep marks an item test doing when a build slot names it, even when the slot is a publish build (005056, mito release)


### Pieces against items

- Review goes piece by piece ("review as you go"), but a stage belongs to the whole item
- maha/reviewer passed 032501 and 140744 pieces but could not claim them: "Item is in code-doing, so I couldn't claim it"
- Multi-repo parents bounce between stages: 140744 was dragged to review-code by its scki child, then sent back to code
- Children are not filed: 110710 (macs, now dropped), 135300 (macs, isos), and more flagged by `queues.py check`
- 110710: `check` said its least advanced child was at install-todo, but its maha part had not been coded
- 051354 sat at build-doing while its misk-1 and mitp-1 doc parts were still being coded and reviewed


### Merging too early

- The human, 2026-12-11 23:05: merge into main only after review test passes; today unfinished items merge early (miha main carried 4 items past v3.96.0; 133819 merged yet back at code todo), so a regression run or another item's release takes in unreviewed, untested code
- To talk through: build and test on the item branch, merge at publish, rebase and conflicts between parallel branches, a quick rerun after the merge
- 150511's macs part merged into macs main before its miha part was even released, so macs main carried code waiting on a miha install
- isos/engineer pushed run-6 ui-2 test fixes to main before review; the reviewer passed them after


### Stalls nobody noticed

- 113149 (top) sat at code-doing for 11 hours with no commit
- 050702, 051354 and 115117 went quiet for hours
- 022955 sat at code-todo for 20 minutes after a failed test review
- The coordinators did not catch any of these; the human spotted them on the chart
- 104435's publish freed its slot after 2m21s with no tag and the engineer idle: its tests finished, its turn ended with "I'll read it next turn", and nothing woke it (the same stall as 134009)
- run-6 requests went to the repo engineers as low mail, so none woke for 30 minutes


### Stopped agents and held items

- maha/reviewer was stopped with no recorded reason, which blocked two items
- `needs-human` was set ahead of time (fixed by the 2026-12-11 22:10 rule)
- A parent was not paused when its children were (015636)
- A dropped item (120644) kept its build-todo tag for 4 days and showed as an immediate item waiting at build; close and drop should strip the stage tag


### The chart against reality

- Stage tags lag behind the work, so the human sees "code doing" for items that have built, merged and tested
- `pbl-tools` tag changes do not redraw the chart; `queues.py push` moved 022955 but did not redraw it


### Mail and roles

- Build-slot "go" mails reach arch as copies, cross-labelled between repos
- Repo agents keep mailing lead-arch, not their coordinator
- Engineers ask lead-arch coordinator questions; mails cross (051354: "go" before the move, "free" after it)
- Publish still sends the engineer "test and release", so a publish reruns tests the build and test stages already ran, and takes a build slot inside the publish stage
- One standing engineer per repo also did that repo's builds and publishes, so code parts waited behind build and publish work (since 2026-12-12 each item has its own engineers, and the repos' leads are `lead-eng`)


## The human's input, organised

The human's brain dump at the sit-down (2026-12-13 17:10 to 17:39+08:00), with his earlier ideas from this doc and from 002045, 000540, 005018 and 011658; nothing here is decided yet.


### 1. What we work on

- **Three things to keep apart:**
  - the product: fx-agents itself
  - building it: the development, which we do with fx-agents
  - how we work: the way we use fx-agents to build fx-agents
- **Using fx-agents:** the human uses it all day, every day, for his work, on his home laptop, work laptop, home phone and work phone
- **Developing fx-agents,** on the home laptop:
  - he drops in ideas, wishes and bugs, and new versions are built behind the scenes
  - later, fx-agents watches its own use and improves itself; for now his requests are enough
- **Changing how we work** (17:39): easy and lightweight
  - maybe the ways of working are a thing of their own, like a separate repo: worked on apart, released, then used when ready
  - today the line isn't clear enough, so "we kinda tread on our own toes"
  - open (002045): is a change to how we work a backlog item, or its own track? Where does it live, who may make it, and how does it reach the agents apart from a product release?


### 2. What to optimise

- **Throughput first:** improvements per hour is the key measure
- **Time in the queue second:** watch it and keep it low, leaving out time paused or waiting on the human
- **Feel the improvements coming through:** small niceties shouldn't back up behind one big infrastructure change
- **Take the human out of the flow,** except where he is essential:
  - he states outcomes and principles, ideally testable or verifiable
  - he relies on the agents to reach them
- **Never stop his work:** topic 11
- **Done means switched over** (the human, 2026-12-15 19:46+08:00): "an item doesn't count as done until I have actually switched over"
- **Token cost, not token count** (the human, 2026-12-15 19:29+08:00): "the goal is not minimising token usage, it's minimising token cost, or token spend"; so more cache reads can beat fewer tokens


### 3. Principles

- **Agile, not command and control:**
  - the early process was top-down
  - aim for self-organising, autonomous behaviour, of each agent and of teams
- **Timeless principles, explained:** keep those whose value we can explain; drop practices that no longer fit an AI world
- **Outcomes over steps:**
  - the stages are one way to reach outcomes
  - work back to the outcomes, then either design new stages, or explain the outcomes to the AIs and let them work out how
  - we learn more at each stage, so an outcome reached a different way is fine, for the stages and for each item
  - e.g. 011658's title and "Done when" went stale as its design learned more
- **Room for the AIs to overperform:** don't over-constrain them
- **Where a rule lives:**
  - security (sandboxing, what the AIs can do): in the harness
  - everything else: in instructions and ways of working, as far as possible
  - small deterministic scripts and tools: they keep an AI on track and save tokens
  - mechanical acts with no model call (011658, 09:16): "an end command, like a slash command ... so that it just happens without involving the LLM"


### 4. The process

- **A cycle, not a one-way flow:** understand, design, make, release, use; using it feeds back into understand
- **No gates:**
  - everything is a small stage
  - the big stages only group them for display
  - all that matters lives in the small stages
- **Understand:**
  - analyse: requirements, or investigate a bug; a smaller model
  - review analysis: a larger model; the two cycle until it passes
  - no architecture review at the end
- **Design:**
  - design: a smaller model
  - review design: a larger model; the two cycle until it passes
  - architecture review: a large model looks at the design against the whole system and its philosophy, not only the technical architecture
  - it can send the item back to any earlier stage, so analyse to review design cycles until it passes
- **Make:**
  - code, review code, build for testing, test, review test, human review; each can go back to any earlier one
  - human review is skipped for now: a reminder to make items easy for the human to review (the human, 2026-12-17 11:13+08:00)
  - build for testing is its own stage: builds are by far the heaviest load
  - likely no architecture review at the end, if the design passed one and the code follows it
  - review test may also check that what was built matches the design, and that any difference is acceptable
- **Release:**
  - build for release, its own step
  - publish: package it and put it on GitHub
  - install on this laptop
  - switch over: the new version in use, e.g. after a restart
  - closed; later, archived


### 5. Work items

- **Deliverables and tasks:**
  - a backlog item (a deliverable) has value
  - a task (a to-do) is only something done to deliver it
  - model them apart: a principle that has stood the test of time
- **Parents and children:** big outcomes split into pieces
  - run independent pieces in parallel where it helps
  - focus, to get one thing through fast, where that helps
- **Clusters** (2026-12-11 16:19): group related items under a parent with one priority, so they move, and maybe are scheduled, as a unit
- **2026-12-18 (003959):** "task" now means a part of one item with no value alone, and to-dos are an agent's own list
- **2026-12-18 (003959):** a cluster is a parent tagged cluster
- **Dependencies** (2026-12-11 08:43): track when an item waits on another, and show it
- **Size by counting, never estimating:**
  - which builds an item needs (each subsystem's build time and load are known)
  - how many subsystems, and modules within them, it touches
  - how long items are likely to take, from evidence (09:41)


### 6. Scheduling and load

- **Size in scheduling:** of three equally valuable items, one big and two small, do the two small first
- **Light items first** (005018, 08:50), so builds can bundle several items
- **Who picks the work** (14:19):
  - agents choose their next item, by who is best suited from what is in their context, maybe by bidding
  - an item nobody takes goes to a new agent
- **Balancing the flow:** controls to let more or fewer items through each part; by hand for now, the system balancing itself later
- **A load dial:** the human sets how much load development may put on the home laptop at any moment, so it doesn't get in the way of his other work


### 7. Builds

- **Their own thing:** heavy, and the agents love running them
- **A build tool** beside pbl-tools: the queue, priorities, temperature and load
- **Only from the stages meant to build:** build for testing, build for release
- **Scheduling:**
  - hold a build until enough items gather or time passes, unless an item is about to arrive
  - small builds before big ones
- **Shown apart from the stages** (08:55): today an item waiting for a slot is drawn in its stage, so the bars flip as slots come and go (004317)


### 8. Merging and parallel work

- **A big topic of its own:** managing merges, parallel development and worktrees
- **Merge into main only after review test passes** (2026-12-11 23:05)


### 9. Tracking and the picture

- **Deterministic tracking:** code tracks the stages, not AIs editing tags
  - agents pull from a queue and push to a queue, with no hand-offs between them
  - the tools they use update the stage and the chart as they go
- **A reliable picture:** the process and where every item is, up to the minute; this matters most
  - an overview, with the controls of topic 6
  - dependencies and the build queue shown (topics 5 and 7)
- **Stalls nobody noticed, and the chart lagging,** have been a real pain


### 10. Agents and roles

- **Roles:** a role that shapes an agent's prompt is good
  - open: fixed traditional roles (designer, engineer, tester), or agents that move between roles
  - maybe a role is a skill, or much broader than today (14:21)
  - the one firm rule may be that the doer never reviews its own work
- **Models:** smaller models do, larger models review (topic 4)
- **Finished agents** (011658): one agent per role per item leaves many to retire, and retiring them costs tokens
  - at 09:15, 96 finished agents were each mailed "retire"; each woke for a model call, and those idle over an hour paid a cold cache write
- **Boundaries** (011658, 13:53 to 15:09):
  - an agent archives only inside its own microspace; for another microspace's agents, it mails that microspace and asks
  - the write and read boundaries are this suite's sandbox config, not built into the harness
  - by design, the macrospace is the boundary of coordination and communication between agents


### 11. Using fx-agents safely while it is developed

- **Releases never stop the human's work:**
  - no constant interruptions from new versions
  - a new version never leaves him unable to work, or he gets working again quickly and easily
- **Use kept apart from development:** never affect the fx-agents he uses until a new version is fully tested and ready
  - test new builds in a scratch microspace, never by installing (2026-12-11 08:28)
  - three installs on the laptop (000540, paused, to think about only): development, production and last known good, switched by running different executables, with no rollbacks


## Also open

- A review routine for `docs/hard-won-knowledge.md`
- 103735 and 004603 are paused, on the human's word only


## Decisions

(`wow/lead` writes each decision here, dated, with the human's words.)

- **2026-12-13 17:59+08:00, the outcome:** "maximise the rate of improvement of the FX agent suite while minimising the human's involvement"; improvement "is better if it is more fit for purpose. And the purpose is support the human's daily operations"; quality is part of improvement (17:58: "if it's not high quality, it's not improvement")
- **2026-12-13 18:00+08:00, the purpose, refined:** "the human's daily operations at home and at work. And rather than support, minimize the effort and maximise the quality"
- **2026-12-13 19:40+08:00, review test:** done when "every check passed and what was checked" covers the design, not "what was built matches the design" (code review already checks that); "covers" was Micah's suggestion, and the human said "yes"
- **2026-12-13 19:43+08:00, the ideal workflow adopted as written:** "Yeah, I love it ... you can remove the stopped here. It's excellent."
- **2026-12-13 19:53+08:00, improving the way of working adopted as written:** "Fantastic. Love it too. You can remove the (draft) marker."
- **2026-12-13 20:06+08:00, the ways of working's repo:** a new repo, apart from `fx-microskills`, which ships to every microspace; named `fx-agents-wow` ("Ways of working. I kinda like the acronym WOW for that"), tag `wow`
- **2026-12-13 20:07+08:00, the plan for getting there adopted, not started:** "you can take the draft marker off that and you can record the plan as adopted. Don't actually start it yet"
- **2026-12-13 20:09+08:00, a home for the way of working:** the `fx-agents-wow` repo and microspace (mail code `wow`) made now, this design moved into it as `docs/wow-design.md`, and the analyst moved there as `wow/lead`; the human: "I need to be talking to you, because you're coordinating the move. You're like changing the universe within which lead arch operates"
- **2026-12-13 20:18+08:00, the move started:** "So yeah okay let's do it. I'm in your hands."
- **2026-12-13 20:33+08:00, the move's items at priority `immediate`:** "yes" (code is open only to `immediate`, and step 4 needs steps 1 to 3 through it)
- **2026-12-13 20:35+08:00, the items waiting for the human to try them close:** "yes", asked whether to close the items at switch-over-done marked untried (about 100), since items now close when they go live
- **2026-12-13 21:08+08:00, 012720 to priority `immediate`:** "Y" (it blocks step 3, and sat 11 hours at the code threshold)
- **2026-12-13 21:26+08:00, where a practice is enforced:** harness for security, else instructions by default, a tool for jobs straightforward, repeated, needing precision, or whose instruction keeps being broken ("There's actually kind of three tiers of where something is enforced ... Security, then it's the harness. Otherwise, default to instructions unless it's like very straightforward and repetitive ... and also important that it execute precisely ... Or it's done over and over again"; then "put and slash or between each of the phrases")
- **2026-12-14 00:44+08:00, only the move is coded, no backlog:** asked whether to open code to `top`: "No, don't do any coding, I just want to do the swap over to the new ways of working ... coding that is required for [the] swap is fine, but don't do any backlog"
- **2026-12-14 00:45+08:00, steps 4 to 7 sent now, side by side:** "Y", asked whether to send them to lead-arch now at `immediate`, side by side where they don't touch the same code, with step 4's limits built but off until he opens the backlog
- **2026-12-14 01:26+08:00, production and last known good built now (164851, 000540 resumed in his shape):** "Y", asked whether to build two complete, independent installations side by side, switched by running one or the other with no rollbacks; a release goes into production only; production is copied over last known good once it has run a day with no switch back; nothing restarts running agents or the app
- **2026-12-14 11:12+08:00, a hand-off is never low mail:** "Y", asked whether to have lead-arch add a rule that anything handing work on (findings, done, pass or fail) is never sent as low; a stopgap until 164856 has the tool hand work on
- **2026-12-14 14:45+08:00, low mail is held at most 15 minutes:** "Y", asked whether to ask lead-arch for an item that caps the hold on low mail at 15 minutes, then wakes the agent anyway; three hand-offs went low in under two hours after the rule
- **2026-12-14 14:48+08:00, the build tool only reports, coord-code moves (164848, through lead-arch):** "y", asked "Should the build tool only report each build's result, with coord-code then moving the items using its approved queue tool?"; replaces the outcome moving the item itself; earlier, 13:08, "n" to a sandbox rule letting agents write every repo's `.git`
- **2026-12-14 14:49+08:00, sandboxed agents may write `.macrospace/candidates/` only (164848, through lead-arch):** "Y", asked "Should agents in the sandbox be allowed to write one new folder, .macrospace/candidates/, and nothing else new?"; on the condition that nothing unsandboxed ever runs code or git there, so candidate runs stay sandboxed, under macs's supervision too (064538)
- **2026-12-14 14:51+08:00, the switch ends with the four in progress and the trial pool:** "Y", asked whether to have lead-arch move the remaining changes to the backlog at normal priority (the improver, releasing the way of working from its own repo, mail carrying only questions, the batched-build follow-ups), so the switch ends once 164848, 164851, 164852 and 164858 are live and the trial pool works; 164858's own installer child, 175227, stays with it (corrected 14:52); after 18 hours, the human: "I'm amazed at how long that's taking"
- **2026-12-14 17:57+08:00, FXMacroscope's supervision of batched builds goes to the backlog (064538):** "Y", asked whether to move it to normal priority, since the sandbox folder (14:49) lets the switch run batched builds without it; asked after the human: "Just checking ... we are doing what you expected us to do and we're not doing a whole bunch of extra things"
- **2026-12-14 18:52+08:00, the switch is done; batched builds stays off until 064538 comes back:** "Y", asked after wow/lead corrected 17:57 (164848's worker script is in 064538's branch, so batched builds can't run without it); builds go on one item at a time through the build tool (164847)
- **2026-12-14 18:55+08:00, three closing answers, asked for lead-arch:** "Y" to installing misk 1.93.21, which closes 164848's own work, before the restart of FXMacroscope (he asked first "do you recommend that they do that?", and wow/lead said yes); "Y" to 175400 dropping to medium; "Y" to filing the fix to the misk installer's data check at high
- **2026-12-14 19:48+08:00, fx-macromail in the last-known-good copy (175403's hand check):** "Y", asked "Should I have lead-arch file a fix to add the mail program to the last-known-good copy, at normal priority? (Y/N)"
- **2026-12-14 19:53+08:00, an independent audit of the move against what was agreed:** "yes", asked "Should I have lead-arch start a fresh agent to check that what you and I agreed in the design is in place as agreed, reporting to you directly? (Y/N)"; his idea, after wow/lead offered an audit of its own reports: "Better to have maybe an agent that looks back at the designs of what you and I discussed and agreed. And then make sure that that's been implemented as discussed and agreed"
- **2026-12-14 20:00+08:00, principle 22, no special cases for one agent:** "Yes", to adding "the harness and its settings have no special cases for one agent; an agent's particular needs are met with other agents and the ways of working"; his idea, on lead-arch's 10-minute mail wait: "I think we should kind of have a principle against that ... We can also just deal that by having a second agent that ... is like the assistant to lead arch ... We don't need to have a special setting in the settings file and then presumably special logic in macro mail and macro mail is kind of considered part of the harness"
- **2026-12-14 20:01+08:00, an assistant for lead-arch replaces its mail wait:** "Y", asked "Should I have lead-arch file this, at high priority, so the assistant replaces lead-arch's mail wait and the unused wait feature is then removed from the harness? (Y/N)"; the assistant, on the small model, takes lead-arch's mail at once, handles acknowledgements and routing, passes on urgent mail and decisions at once, and sends the rest as a digest at most every 10 minutes; then `arch/lead-arch = 600` leaves `[macroharness.mail-wait-for]`, and the unused feature is removed later, at medium
- **2026-12-14 20:05 to 20:08+08:00, three answers on the audit of the move** (arch's `docs/audits/2026-12-14-wow-move-audit.md`):
  - "Y" to "Should lead-arch send this change back to testing and take it through to its first real release? (Y/N)": 164858, never merged or released
  - "go ahead" to "Should lead-arch delete the old and extra rules the audit lists, keeping only those backed by a decision of yours, and bring you any it's unsure of? (Y/N)"
  - "Y" to "Should lead-arch file each of these as an item at normal priority, to bring them in line with the design? (Y/N)": the tool merges, the queue order includes "smallest", parents carry no stage, a send-back goes where the fault began
- **2026-12-14, the human's answers given inside the move's items** (copied from each item's log, after the audit found them missing here; approvals of single files and installs are left in the items):
  - 164846, 10:45 and 10:51: "Y" and "y", a `[review-arch]` stage in `queues.toml`, open-for none, limit none, notify and advance on, like review design
  - 164846, 10:52: "y", resync the queue code copies that `stage-move` runs
  - 164847, 10:57: "y", release-gate keeps claiming its build slot by hand, with xcode-test and cargo going through `build-queue run` (a sandbox rule ruled out; a reported release-gate advised against)
  - 164847, 11:48: "Y", cargo builds and tests keep booking their slot by hand after all, so only xcode-test goes through `build-queue run` (a reported cargo wrapper advised against; a sandbox rule ruled out)
  - 164852, 10:43: "Y", the wake-check script, and `pull = true` on `[review-test]`
  - 164852, 20:08: "Y", `arch/pool-review-test` turns on stay-awake, after the 19:35 restart left it inactive
  - 164853, 10:44: "y", the two role configs: coding on the medium model, review on the large
  - 164855, 10:46: "y", the start command reads maha's share token from the Keychain
  - 164855, 10:47: "y", the queue tool archives an item's finished agents by itself
  - 164855, 10:48: "y", the hourly check gains a catch-up sweep of finished agents
  - 164858, 10:45: "Y", wow's `scripts/build-release.py` and `pyproject.toml`
  - 175227, 15:38: "y", misk's `fx-agents-install.py` gains an fx-agents-wow installer
- **2026-12-14 20:23+08:00, fix 164855's retire sweep:** "Y", asked "Should lead-arch file a fix for both problems at high priority? (Y/N)"; the sweep runs sandboxed, so it has never archived, and it picks agents of items waiting on the human or at switch-over; high, not the top lead-arch suggested, since today it's clutter and inactive agents cost nothing; filed as 123311
- **2026-12-14 20:26+08:00, the Claude account stays as it is; a logging fix for switches by hand:** first "change the ordinance settings file, switch us back over to Anthropic One and file that small logging fix" (20:24); told the impact (every agent's cache goes cold, about 3 to 5M tokens written; One at 81% of its week), "let's not waste the warm ... case, leave it how it is for now"; then "Y" to "Should lead-arch file it at normal priority? (Y/N)", for the log to say who switches the account by hand; filed as 123312
- **2026-12-14 20:27+08:00, delete "balance the macro stages" (121847):** "Yeah, I think delete that rule ... maybe at some point we might think about it. But I think it would only ever be a means to an end. Really the principle is let's do what we need to do to maximise throughput etc. as described in the existing rules"
- **2026-12-14 20:28+08:00, delete the "Dreaming" rule, keep 004603 (121847):** "Yeah okay, I'm okay to delete it for now from version one point zero of our ways of working, but I don't wanna forget it, so make sure that there is a backlog item captured for it"; 004603 stays paused on the backlog, at high
- **2026-12-14 20:48+08:00, delete the retired gate and whipcracker roles' leftovers (121847):** "Y" to "Should lead-arch delete the retired gate and whipcracker leftovers? (Y/N)"; their settings files, their sandbox allow lines in arch's config, and `docs/whip_check.py`
- **2026-12-14 20:48+08:00, small items go through review test (121847):** "y" to "Should small items go through review test like every other item? (Y/N)"; the board's code let them skip it, against "merge into main only after review test passes" (2026-12-11 23:05); a fix at normal priority, filed as 125556
- **2026-12-15 17:43+08:00, the improver (164901) to high, and what it waits on (164900) to top:** "Let's make that improve high priority, please"; then, asked "Should I have lead-arch raise 164900 to high as well? (Y/N)": "Yes, in fact make one six four nine hundred top priority"
- **2026-12-15 17:45+08:00, lead-arch proposes a limit for each stage (164844):** "Y", asked "Should I have lead-arch propose a cap for each stage? (Y/N)", told that code still takes only immediate items, so 164900 and 164901 can't start, and that he says yes or no to the numbers before any limit goes on
- **2026-12-15 17:56+08:00, the stage limits go on, and the entrances go (164844):** asked "Should lead-arch turn the caps on? (Y/N)", with lead-arch's numbers (analyse 3, review analysis 2, design 3, review design 2, review arch 1, code 4, review code 3, build test 2, test 2, review test 1, build release 1, publish 2, install 1, switch over none), told it ends his rule of 2026-12-13 09:41 (only immediate items coded): "That sounds good ... you can go ahead and turn all those limits on"
  - a new item, for later: "I do want the ability to kind of say stop all work and only do immediate priority items. It's almost like a different mode ... We don't need that right now ... stop the factory, just focus on, for example, this one or two or three items"
- **2026-12-15 18:05 to 18:07+08:00, 164858's swap design, decisions 1 to 3, put by wow/lead at the human's request ("Please ask Wow Lead this question"):**
  - 1, install wow in `~/.local/share/fx-agents/wow/`, inside the folder agents can already read: "Do what you recommend" (wow/lead recommended yes)
  - 2, wow's `current` declared in the harness code: "Y"
  - 3, an engineer moves his two hand-added sandbox lines into `microspace.local.toml`, in one approved step: "Y"
- **2026-12-15 18:07+08:00, keep the Mac awake on battery too (093950):** "Y", asked "Should FXMacroscope keep the Mac awake on battery too, while agents work? (Y/N)", with a menu setting to turn it off
- **2026-12-15 18:11+08:00, the ways of working are version 1.0, fully live; the move ends:** "Y", asked "Should I declare the ways of working version 1.0, fully live, on those terms? (Y/N)", after "I'm pretty keen for us to get across to these new ways of working and then declare, great, okay, we're done, version 1.0, the ways of working are now fully live" (18:10)
  - the terms: the move's items close now, as live; their checks carry on as ordinary measures `wow/lead` watches, and a failed one becomes a new item
  - the unfinished pieces become ordinary backlog items at the priorities the human set: the rules released from this repo (164858, 175227, 164832), the improver (164900, 164901), batched builds (164848, 064538), and the clean-up follow-ups
  - nothing about how work runs changes
- **2026-12-15 18:14+08:00, no `wow-lead` role for now; who the human talks to:** "Yes, that sounds good", asked "Should I update my instructions for after the move, and leave the role question to the improver item? (Y/N)"; and "I'm gonna talk to Lead Ark about the actual system we're building overall, but if there's a change to the ways of working, I'm gonna come and talk to you"
- **2026-12-15 19:05+08:00, the token-efficiency check (105113) to immediate:** "Let's make the token check immediate, probably please"; asked for at 18:41: "have a look at our token usage and make sure that all of our token efficiency improvements are having the desired effect"
- **2026-12-15 19:07+08:00, lower limits before code; a fix so a stage pulls only when the next has room (164844):** "yes and yes", asked "Should lead-arch lower the caps to design 1, design review 1 and analysis 2? (Y/N)", and told the lasting fix would be filed (filed as 110943, immediate under the human's 2026-12-06 rule; the tool counts only doing, so design kept pulling with 188 items in code-todo); his question to lead-arch at 19:04: "I notice we've got quite a backlog building up in code to do. Do we wanna decrease the limits on the earlier stages perhaps?"
- **2026-12-15 19:11+08:00, an analyst looks at memory use, immediate (111636):** "Y", asked "Should I make it immediate, like the token check? (Y/N; N makes it high)"; asked for at 19:08: "I noticed memory pressure rising. Might be worth having a look at memory usage with another analyst as well. I know that's been a bit of a challenge for us sometimes"
- **2026-12-15 19:15+08:00, practices with no recorded reason stay, marked (164900):** "Y", asked "Should I keep them all, marked 'Why: not recorded', and leave the improver (164901) to give each a reason or propose cutting it? (Y/N)"; the list was core mechanics (what a code review checks, how coordinators file items, the plan's State column, protocol pins)
- **2026-12-15 19:22+08:00, an item to look into starting fewer transient agents (from 105113):** "Yeah, that's a good idea", asked "Should lead-arch file an item that measures this and proposes options, without changing anything yet? (Y/N)"; his follow-up, put in its scope: "how does prompt caching work if the prefix matches? ... what if the new conversation goes one, two, three, four, twelve? Does the one, two, three, four come out of the cache?"
- **2026-12-15 19:29+08:00, order what starts every agent from most shared to most specific, its own item; the goal is token cost:** at 19:28: "optimise our instructions and the sections of our instructions ... from most common to least common, then to more specific, then to most specific. That way we could maximise prompt caching even across agents of different role kinds"; asked "Should lead-arch file this as its own item ... at medium? (Y/N)", he answered: "yes, I guess you need to keep in mind that the goal is not minimising token usage, it's minimising token cost, or token spend, which is subtly different"
- **2026-12-15 19:30+08:00, a stage's limit also caps its todo (110943, decision 1):** "Y", asked "Should a stage's limit cap its waiting line as well, as planned? (Y/N)", told that code's 188 waiting would stop analysis, design and their reviews from starting anything, possibly for days
- **2026-12-15 19:31+08:00, immediate items start even when the next stage is full (110943, decision 2, against the design's default):** "Y", asked "Should immediate items start even when the next stage is full? (Y/N)", with my recommendation: they are few, go to the front of the line, and fit his "stop the factory" mode
- **2026-12-15 19:47+08:00, switch over in waves, the first now:** "Y", asked "Should I have lead-arch run switch-over in waves like this, starting now? (Y/N)": stop starting new code, finish everything past code through install, then he restarts and switches over, about every 3 hours or sooner for a top or immediate item; at 19:46: "we kinda need to switch over in waves ... remember that we're optimizing for ... throughput and an item doesn't count as done until I have actually switched over"
- **2026-12-15 19:55+08:00, to-do priority thresholds back, alongside the doing limits; immediate:** "Yeah that sounds great and let's make this an immediate immediate priority improvement", asked "Should lead-arch file that fix, and use thresholds for the waves and stop the factory? (Y/N)"; at 19:53: "things only leave to do if they're above the priority threshold for that stage ... and there was a free slot in the doing whip limits for that stage" (the tool ignored the thresholds while limits were on)
- **2026-12-15 20:49+08:00, review test's limit from 1 to 3, two more pool reviewers:** "Y", asked "Should review test's limit go from 1 to 3? (Y/N)"; wave 1 was held at review test, with 7 items behind one reviewer
- **2026-12-15 20:52+08:00, wave 1 pauses everything before build-release:** "I'd quite like to essentially pause everything that is to the left of build release ... by closing all of the earlier stages or raising them to immediate only and then letting what's in build release and beyond drain through"; until 115809 is installed, limits of 0 do it, with the thresholds set to immediate ready for it
  - **To restore after the switch-over** (the human, 20:57: "let's remember what the limits are currently so we can restore them", in his shorthand `22/111/43--3/-21--`, grouped understand / design / make / release, `-` for none):
    - analyse 2, review-analysis 2
    - design 1, review-design 1, review-arch 1
    - code 4, review-code 3, build-test none and test none (the heavy pool of 3), review-test 3
    - build-release none, publish 2, install 1, switch-over none, close none
    - every threshold (`open-for`) none
- **2026-12-15 21:42+08:00, thresholds for after the restart: at each group's entrance, then through:** "Y", asked "Should lead-arch set these thresholds now: analysis medium+, design medium+, code high+, and the rest open? (Y/N)"; at 21:38: "If we allow it through code, we should allow it to get all the way through"
  - limits stay at 0 until the restart, then go back to the list above; the thresholds take effect once 115809 is installed
  - install closes between waves, so a wave backs up at install-todo, and opens when he goes live ("we're gonna need to set that to close some other time"); not set yet
  - at the time, analysis had 1 item at medium or above, design none, and code 48
- **2026-12-15 21:46+08:00, cool mode after the restart: limit 1 through Understand, Design and Make; replaces the restore list above:** "I think I agree with you doing all of those things", asked "Should lead-arch, after your restart, set: every Understand, Design and Make stage to 1, the shared heavy slots to 1, publish to no limit, and install to 1? (Y/N)"; at 21:42: "the active cooling won't be operating on this machine anymore. So I think just one one at a time ... we can kind of have a you know a cool mode and a warm mode or something like that down the track"
  - **pipelines, not batches:** "pipelining is very much what I want to do, not batch staging of things"; the only batch is the wave before install, for "the sensitivity of installing a wave and needing to roll back ... and not continually updating my working tools while I'm working on them"
  - **no one-item-down-the-line mode:** "That's what immediate mode is ... for in a sense. But we don't need to build it in"
  - **applied at 22:12, before the restart:** "Let's clean up all the stages because we can start things moving along now"; limit 1 from analyse to review-test (build-test and test through the heavy pool of 1 until 135212), analyse and design medium, code high, regression on and closed
  - **now, only what doesn't disrupt the release:** "whatever you can do now without disrupting our ... release process go right ahead"; everything from build-release todo on goes through to switch-over, and he switches over, "before anything else enters the release macro stage"
- **2026-12-15 21:50+08:00, build-test and test get their own limits again, beside the heavy pool; immediate:** "yes", asked "Should lead-arch file an item to give build test and test their own limits again, alongside the shared build slots, at immediate? (Y/N; N makes it high)"; at 21:48: "I'm not sure that it is valid for build test and test to have no limit of their own. I understand they need to also adhere to the build limit, but I do think that those micro stages should have limits of their own as well"
  - reverses the 2026-12-07 one-build-queue design's "Separate stage limits go"
  - the pool caps the Mac's load; a stage limit caps the items at that point, lets build-test pause while build-release runs, and gives review-code's "next has room" check a limit to test
- **2026-12-15 21:58+08:00, the regression stage off (skipped) for now; better words than on and off, medium:** at 21:57 he asked for a stage status "skipped ... meaning everything just goes over it without entering it", which is 054810's `active off`; asked "Should lead-arch rename a stage's 'off' to 'skipped' ...? (Y/N)", he answered: "On and off is not great words ... medium priority improvement to change those words ... active or skipped ... engaged or skipped ... We can probably decide ... during the review process. Maybe make a note that the words need my final approval ... So what I'm asking for then is for the regression stage to be off for the time being"
  - closed is a threshold, and items wait in front of the stage; off means items go over it
- **2026-12-15 22:00+08:00, regression back on, closed (reverses 21:58's off; the words item stands):** "now that we've got everything past regression ... we can actually leave regression on closed ... and that'll allow everything to back up behind it and then we can open it up and let it go"
- **2026-12-15 22:01+08:00, "get it moving" from the human means overdue: clear the blocker now, explain after:** "y", asked "Should lead-arch add that rule to the instructions every agent reads? (Y/N)"; at 22:01: "I don't normally say it until I've asked about them a few times over say half an hour and they haven't got anywhere ... it should be taken as this is something that the human has been asking about for a while now, and we should take what he's saying seriously"; at 21:58: "Don't give me this the work is moving but doesn't show on the board ... it's never correct. Always a half an hour later, oh yeah, yeah, you are right, it is stuck"
  - **the default, 22:03:** "if I say that, assume I'm right unless you can prove I'm wrong, rather than assuming I'm wrong until I ask you to prove I'm right"; replaced at 22:06 by the general principle below
- **2026-12-15 22:06+08:00, a general principle in the user-level instructions: if you're going to tell the human they're wrong, prove it:** "That sounds good, I think probably going to rather than gonna, but other than that, it's good", asked "Should lead-arch put 'if you tell the human they're wrong, prove it' in the user-level instructions, in place of 'assume the human is right'? (Y/N)"; at 22:04: "potentially the first thing you do is try to prove the human is wrong. That's okay. But don't just tell them they're wrong. Prove that they're wrong ... Not assume the human is right. It's just if you're gonna tell the human they're wrong, prove that they're wrong"
- **2026-12-15 22:13+08:00, every agent asks the human a question with the `ask-human` tool, never only at the end of a turn:** "Lead art needs to stop just ending its turn with a question ... if it's got a question for me, use the ask human tool. Because it's just sitting there, I think it's idle. But it's actually ended asking me a question. And that's a general rule for all of the agents ... Otherwise I won't necessarily know that they've got a question for me"
- **2026-12-15 22:19+08:00, Red Alert mode: only the human declares it, and its topic is the only priority:** "Only I get to declare red alert mode and what it means is this is the ONLY priority anyone has. Any agent we need immediately stops what they're doing and attends to whatever the red alert topic is"; asked whether lead-arch should add a Red Alert rule for every agent; at 22:17: "We should make Red Alert mode a thing", and "If you're in red alert mode, no sleeping for one twenty"
  - **a measure, 22:20:** "One of our metrics should be to minimize or eliminate red [alerts]"; "Yes add to design", asked whether to add the measure and have lead-arch count each Red Alert; see "Checks of the move"
  - **no new kind of mail, 22:23:** Red Alert mail is urgent mail, with the cap of 3 per 10 minutes lifted while the human's Red Alert lasts: "given how urgent email works I'm fine for red alert mail to basically [work] the same. The only thing is that red alert can only be triggered by me and like you say has no cap. So essentially it's just an urgent mail. We don't need a new priority of mail. It just gives permission to ignore the urgent email [cap]"; asked whether to file an item for a Red Alert mail
  - **while it lasts (my proposal, not yet his words; lead-arch kept only "no sleeping or long waits"):** no sleep or wait over 30 seconds, urgent mail, a recheck after each step, and a report to the human at each move
  - **Red Alert 1 ended, 23:00:** "red alert mode is off now by the way"; then night mode for every agent ("I'm gonna go and do some other stuff, so I guess night mode for everybody please")
- **2026-12-15 22:26+08:00, analyse opens to low and above (was medium; limit stays 1):** "You can also drop the threshold for analyze to low and above"
- **2026-12-15 22:30+08:00, design opens to low and above too (was medium; limit stays 1):** "Just [before] a restart you can change design threshold to low and above as well"
- **2026-12-15 22:37+08:00, build-test and test limit 1 once 135212 is live (their own limits, beside the build queue's):** "have we got that change where build test and test and build release get their own limits in addition to the build queue limits? If so, can we set their limits to one as well?"
  - **22:38 to 22:40:** set early, they made `stage-move` refuse every move (misk's copy of queues.py predates 135212); coord-code set them back to none; misk resync 143612 (top) comes first
- **2026-12-15 22:42+08:00, every micro stage can have its own limit, build-release included; the heavy ones also obey the build queue's:** "build test should be able to have its own limit, test should be able to have its own limit, and build release should all should be able to have its own limit. Basically every [micro stage] should be able to have its own limit. Some of them also need to adhere to the build queue limitations in addition"; asked whether lead-arch should file an item so the build release micro stage gets its own limit
- **2026-12-15 22:43+08:00, code's limit stays 1; 143612 waits for 231939, which was building:** "No, it's okay. Let 231939 finish first ... is 231939 building? If it is, let it finish and then put 143612 through. But if 231939 is just sitting there waiting in the queue for a build, yeah, let 143612 skip that queue"; asked whether to set code's limit to 2 until 143612 is through
  - **his view, not yet an item:** "that queue should be a priority queue probably. You shouldn't be able to hold a slot to build unless you actually are building ... as soon as you come off the front of the queue you start building"
- **2026-12-15 22:53+08:00, a maha item: after a restart, mail already waiting doesn't wake an idle agent:** "yes", asked "Should I ask lead-arch to file an item for the macroharness: after a restart, mail waiting for an idle agent doesn't wake it? (Y/N)"
- **2026-12-15 22:55+08:00, copy misk 1.93.27's queue scripts into the live scripts folder (143612):** "Y", asked "Should the release coordinator copy them? (Y/N)", after "I mean what do you recommend?"
- **2026-12-15 22:57+08:00, an item's kind shows in new file names and on the chart (BUG, ENH, IMP, JOB):** "Y", asked whether lead-arch should file it: new file names start with the kind in capitals after the id, the chart and board put it before each title, the first tag stays the one source, and existing file names stay; at 22:53: "it's not always obvious from looking at an item whether we're describing something bad or something good ... maybe we should prefix the slugs with B U G or ENH or IMP"
- **2026-12-15 22:59+08:00, an item leaves code before its build is claimed, so a waiting build holds no code slot (his 22:43 view):** "Y", asked whether lead-arch should file it: a coding-role rule, plus a `queues.py check` flag for an item at code-doing with a build waiting
- **2026-12-16 09:52+08:00, on "night mode", the agent he tells checks the laptop is on mains power and the HDMI dongle is in:** "can you update the ways of working so that when I switch on night mode, when I say it's night mode, you check that I've got the laptop plugged in and the HDMI dongle plugged in"; after the night of 12-15 to 12-16, when the Mac slept from 23:11, on battery (80% to 50%), awake only for short maintenance wakes
  - **in the macrospace `AGENTS.md`** (lead-arch, 92886261d): the display check runs unsandboxed, because sandboxed `system_profiler` lists no displays
  - **a reported script for both checks, 10:00:** "Y", asked "Should lead-arch file an item for a small script that does both checks (power and the HDMI dongle) without asking you each time? (Y/N)"
- **2026-12-16 10:47+08:00, the build queue grants by priority, then first come, first served; booked minutes leave the order:** "Y", asked whether lead-arch should file it (size only sets the slots taken, a fixed lapse replaces each claim's minutes, a claim takes its item's priority); at 10:46: "I'm not sure about this whole booking of build durations. I feel like possibly just getting in the queue to do a build is the way to go. Some builds are pretty heavy and some are pretty light. I reckon that might be enough"; after the full test run waited 18 minutes behind shorter bookings
- **2026-12-16 11:38+08:00, code opens to high and above (was medium):** "Can you move the threshold for code to high and above please?"
- **2026-12-16 11:40+08:00, publish and install open for one mitp release (024924), then close again:** "Y", asked "Should lead-arch open publish and install just for that one mitp release, then close them again straight after? Switch-over stays closed. (Y/N)"; mito's last failing test in the full test run needs it
- **2026-12-16 11:41+08:00, analyse, review-analysis, design, review-design and review-arch take a limit of 4 (were 2):** "Let's raise the limits for [analyse], all those micro stages, and design, all those micro stages, to a limit of four"
- **2026-12-16 11:45+08:00, agents act on a strong recommendation instead of asking the human:** "a few too many sort of questions coming to me. I feel like if there's a strong recommendation in one direction and there's no indication that I would go against that recommendation ... it's not breaching any rules or anything like that ... the AIs should be empowered to just go ahead with what their recommendation is"
  - **and consistent with the past, 11:45:** "as long as it's consistent with historical decisions and the direction and philosophy of the system"; a break with either still goes to him
  - **still his** (what a rule reserves): priority and `immediate`, thresholds and limits, Red Alert, the emergency provider, cold-starting many agents, rule and way-of-working changes, sandbox approvals; sent to lead-arch for the macrospace `AGENTS.md`
- **2026-12-16 13:19+08:00, code opens to top and above (was high):** "Let's raise the code threshold to top and above please."
- **2026-12-16 13:25+08:00, a low-cost assistant agent triages lead-arch's mail, replacing its 10-minute hold:** "that makes it a central bottleneck ... I'd rather have like a separate low cost kind of lead arc PA that gets all the messages, summarizes them and then ... decides which ones go through to lead arc straight away and which ones get held"
  - **immediate, and the hold stays until then:** "No, just get that assistant made ASAP a media priority" (dictated: immediate), asked "Should I ask lead-arch to turn off the 10-minute hold now, as a stopgap until that assistant agent exists? (Y/N)"
- **2026-12-16 13:27+08:00, a fresh token-cost analysis, high:** "Y", asked "Should lead-arch file a fresh analysis of token cost, at high, focused on arch's calls and those writes? (Y/N)"; at 13:26: "Have you done a token efficiency analysis recently?"; arch made 91% of the last 12 hours' calls, and writes were 4% of tokens but likely near half the spend
- **2026-12-16 13:28+08:00, a build-efficiency analysis, high:** "Also a build efficiency analysis?"; high taken from the token-cost analysis just before, told him after, under the 11:45 rule
  - **both immediate, 13:30:** "No, those analyses should be immediate, please."
- **2026-12-16 13:44+08:00, a tool may enforce a way of working that keeps being broken, not watertight:** on 053323 (the build queue refuses a claim for an item in code): "in general I'm not a fan of enforcing anything other than security things in the harness or the tools but ... in this one where we're having troubles repeatedly and the impact is quite high I do support ... upgrad[ing] the tools to enforce ... not building without permission"; "if an AI really, really wanted to it, it could work around it, which is okay ... it is good to have it enforced, you know, ninety nine percent of the time"; "we could spend a lot of time putting important and stars and bolding and do never do this in the instructions whereas just updating code so we just can't do it unless it really tries really hard deliberately I think is a good thing"
- **2026-12-16 13:46+08:00, a setting goes in an existing config file that fits, not a new one:** "I've noticed a tendency to kind of create brand new config files and brand new config settings. Sometimes for things that just don't need it"; settings stay out of code and documented in config, "but I feel like proliferating config files is not the way to do that"; "we've got stuff at the user level, stuff at the macrospace level, stuff at the microspace level, stuff at the agent level ... the role level ... it's okay to have ... a config per ... each major entity or entity type ... but ... if there's an existing config file that is logically appropriate, we should use that rather than creating a new one"
  - **in every agent's instructions, 13:48:** "Yes please", asked "Should I ask lead-arch to add this rule to every agent's instructions? (Y/N)", with design and code reviewers flagging a new config file or an unneeded setting; in the macrospace `AGENTS.md` (fb10bdad5)
  - **to lead-arch, 13:47:** "As few config files as is pleasant and makes sense, but no fewer"
- **2026-12-16 13:48+08:00, a question to the human states its recommendation plainly:** "I'm also liking ... the format of the questions that you and Lead Ark are asking me ... The only thing I'd like is ... a very clear recommendation if ... you have one from you or lead arc. So you know it's okay to ask me yes or no, but make it clear recommendation is yes or recommendation is no"
- **2026-12-16 13:53+08:00, publish and install open for the regression batch; switch-over stays closed:** "Y", asked "Should lead-arch open publish and install for these items? (Y/N)" with "Recommendation: yes", after regression run 7 passed at 13:47 and 18 items reached build-release-todo
  - **install closed again, 14:29; releases gather at publish:** "somehow our install stage got opened and now things are being installed. That shouldn't really have happened. They should have bundled up in publish really"; my 13:53 question had wrongly put install beside publish; by 14:30 four items were installed (scki and macs fixes, two misk), and maha v1.227.0 (015351, 070947, 114440) was installing; install closed at 14:30
  - **the board follows what's installed, 14:40:** "Y", asked "Should lead-arch move those four to switch-over, where the other installed items wait? (Y/N)" with "Recommendation: yes"; maha v1.227.0 had gone in at 14:30, so 114440, 015351, 070947 and 105113 were installed while the board showed them at publish-done
- **2026-12-16 13:59+08:00, code takes a limit of 4 (was 2), still top and above:** to lead-arch: "Reckon we can increase the code micro stage limit to four as well."
- **2026-12-16 15:40+08:00, the board tool fills a free place itself, immediate:** "shouldn't that be something that's kind of enforced or triggered deterministically rather than by the AI, like if there's three slots, something grabs something and pulls it in? It was the whole problem with the other one that we were constantly waiting on the AIs to chase up what was going on"; then "Y", asked "Should the board tool start the next item itself whenever a stage has a free place? (Y/N)" with "Recommendation: yes"
  - **why:** code had 2 free places from 15:11 with 27 top or immediate items waiting, and nothing had started since 14:10
  - **what it does:** when an item leaves a stage's doing, the tool takes the next item allowed in, starts its agent in its own worktree and moves it to doing; the coordinator supervises; one agent per free place, so at most the limit
  - **follows** the 13:44 decision; 060245 (renewed notices) is folded in or built on
- **2026-12-16 16:58+08:00, a forced move gets past a full next stage only, left to wow-lead:** on 084707's question, "i have no idea. ask wow lead."; wow-lead answered yes at 22:17
  - **what it means:** `queues move --force`, given only on the human's word, gets past a full next stage; it never gets past a closed threshold or a full doing column
  - **why:** a full next stage is back-pressure, which already gives way for immediate items (2026-12-15 19:31); thresholds and limits stay the human's
  - **asked of 084707:** the move record says it was forced, with the human's words as the reason
- **2026-12-17 07:18+08:00, no pause inside an approved call (143614):** "yes", asked "Should I have lead-arch add these two lines to the coordinator and engineer instructions? (Y/N)" with "Recommendation: yes"
  - **the lines:** never put a `sleep` inside a call that runs outside the sandbox; when a command outlives its timeout, call `shell-wait` on it
  - **why:** on 2026-12-16 coord-release's `sleep 20; rg` went to a shell still holding an unsandboxed command, so it waited for the human's approval from 17:06 to 22:15, and the release side stopped
- **2026-12-17 07:21+08:00, a stage's limit caps only its own doing; the todo cap of 2026-12-15 19:30 is dropped:** "I'm not sure I'm loving this logic where something only starts stage like micro stage A if there's room in microstage B. Like that's why we've got within each micro stage to do doing done. So that things can pile up in to do if we choose of microstage B."; then "yes", asked "Should each stage's limit cap only its own doing column, so items can pile up in the next stage's to-do? (Y/N)" with "Recommendation: yes"
  - **why:** on 2026-12-16 code had free places from 15:11 to 16:20 but couldn't start, because code review's todo was full; coordinators forced items past the check by hand
  - **the catch, accepted:** nothing stops upstream making more than downstream takes; his thresholds are the brake
  - **immediate:** "Y" (07:22), asked "Should this change be marked immediate, so it goes ahead of other work? (Y/N)" with "Recommendation: yes"
  - **code's threshold raised to immediate (07:22), in the same talk:** "Let's raise the threshold on code to do to be immediate and above, please, or immediate only."
  - **until the code lands (07:33):** "let's get them through, you know, as far as we can and like the limits and the threshold are set deliberately. Mostly. So let's follow them please."; told it would start up to 11 agents at 50–100k tokens each; so coordinators force past a full next stage, never a closed threshold or a full doing column
  - **follows on:** the board tool drops the next-stage check (`full_next`); 084707 is rescoped; the 12-15 19:31 immediate exception and the 12-16 forced-move answer no longer apply to a full next stage
- **2026-12-17 07:46+08:00, a sent-back item faces the threshold again, when it starts and on the chart; immediate:** "Now that we've decided to not do that we need to tweak the way the chart's drawing"; then "Yes, please, immediate priority.", asked "Should a sent-back item face the threshold again, both when it starts and on the chart? (Y/N)" with "Recommendation: yes"
  - **why:** a high item sent back from code review sat above code's immediate-only line on the chart; the start rule (084707's "an item that entered the stage before passes") let it start again past the threshold, so the chart showed what the rule did
  - **what changes:** `queues.py`'s start rule and the chart's split at the threshold both drop the "entered doing before" pass, in arch and in misk's copy
  - **the cost, accepted:** half-done work can wait longer; no running tokens, only catching up with main when it resumes; the human raises its priority to let one through, as with 135106 at 07:40
- **2026-12-17 07:56+08:00, install misk v1.93.32 (the board fills free places itself), fill still off:** "Y", asked "Should I have lead-arch install misk v1.93.32 and copy its board scripts into place? (Y/N)" with "Recommendation: yes"
  - **why:** at 07:47 "I thought the whole point was they were gonna be moving along automatically"; free places in design sat empty while starts waited on coordinators
  - **impact told:** no agent restarts; three tool descriptions change, so a one-time cache rewrite of about 1M tokens (at most 5M)
  - **only this release:** install opens for misk v1.93.29–.32 and closes again; turning fill on is asked stage by stage
- **2026-12-17 08:25+08:00, fill on for design, review-design and review-arch, once installed:** "y", asked "Should I have lead-arch turn the fill on for design, design review and architecture review, once the install is done? (Y/N)" with "Recommendation: yes"
  - **why these first:** they don't build, so they add no load, and their free places sat empty that morning
  - **the rest:** every other stage is asked on its own later; code and review-code need pull off first
- **2026-12-17 09:51+08:00, ask first, then trigger a security prompt only on the human's "ready":** "This should be the way we always do it. When you're ready to do this, you ask me a question which notifies me, make sure I'm at the screen, I know that the prompt is coming, and then once I say ready only then should you or anyone else trigger a security prompt."
  - **why:** the fill's first Keychain read (09:45:57) raised a macOS prompt he didn't expect; it timed out at 30 s, the board marked an hour's outage, and the retry at 09:48:34 timed out the same way; at his "ready" the retry worked and he answered "Always Allow"
  - **where:** macrospace-wide, for every agent (sent to lead-assistant for `$(macrospace-config)/AGENTS.md`)
- **2026-12-17 09:54 and 09:57+08:00, the fill's start bug is immediate, and fill is off until its fix is installed:** "Y" (09:54), asked "Should 015253 be raised to immediate? (Y/N)" with "Recommendation: yes"; then yes (09:57, asked by lead-arch) to switching fill off for design, review-design and review-arch until then
  - **why:** at 09:51 fill's first start was refused by maha (409 "stream is closed"), so every pass would count a failed try against an item; coordinators fill free places by hand meanwhile
- **2026-12-17 11:07+08:00, never stop yourself while you wait for an answer:** "Y", asked "Should I ask lead-arch to add that line? (Y/N)" with "Recommendation: yes"; the line: "never stop yourself while you wait for an answer: end your turn, and mail will wake you"
  - **why:** within the hour the publishers of 002700 and 002658 each called `stop-agent-after-turn` on themselves while waiting; a stopped agent never reads its mail, so both items sat in publish with nobody on them, and only the human or the agent itself can lift such a stop
  - **where:** macrospace-wide, for every agent (sent to lead-assistant for `$(macrospace-config)/AGENTS.md`)
- **2026-12-17 11:13+08:00, a human review stage at the end of Make, skipped for now; immediate:** "Can you add a human review micro stage at the end of the make macro stage? Switch it off for the time being. We don't need new structures, it's more of just a reminder to me they want to think about how we can sort of optimise optimise things for ease of human reviewing"; asked "Should lead-arch file it at medium?", he answered "immediate"
  - **where:** after review test, last in Make; `active = false`, so items pass straight over it
  - **no new structures:** only the stage itself, so the board shows it
- **2026-12-17 11:26 and 11:30+08:00, a small change should be small; three top items to find out why one wasn't:** at 11:26: "This seems like we're going through a very heavyweight and slow process for what I think is really quite a small change ... If it's not a small change then we've we've designed something wrong"; 031430's design had found the stage list copied in about 20 files across arch and misk. Asked whether to re-scope 031430 to fix that first, he said no: "carry on with it as it is for now as planned, but make a new top priority item to do that revising of the the way we've implemented the stages and also file a top priority analyst to work out like how did we get into that situation ... we should be so many reviews we should be you know not building overly complex things that are so effortful to change. And what what might we do to avoid getting ourselves into such a situation again? And then maybe another analyst look at have we done this elsewhere in our ways of working support tools? ... And should we make make further significations elsewhere. So that's all top priority but obviously anticipate that they won't start ... they won't get into the coding stage, but it's okay for them to start going through the understanding and designing stage"
  - **the three items, all top:** the stages defined in one place; an analysis of how the reviews let an overly complex design through, and how to stop it again; an analysis of where else the way-of-working tools have done the same, and what to simplify
  - **031430 goes on as designed**
  - **filed:** 032937 (stages in one place), 032938 (why the reviews missed it), 032939 (where else)
  - **11:42, 032938's topic paused:** asked whether design and code reviewers should get a "copies" check (the first of two rule questions from 032938's analysis), he answered "I'm really asking a bigger-picture question. Let's pause this topic, and I'll come back to it later"; neither question is applied, and 032938 waits for him
- **2026-12-17 12:03+08:00, the build-queue rules written once (035346):** "Y", asked "Should the build-queue rules be written once, with the copies cut? (Y/N)" with "Recommendation: yes"
  - **where (replaced 2026-12-18, about 14:30+08:00):** the human said Y to tech-lead to put the rules in a build-queue skill of their own, with one-line pointers from the coding role, the coordinator role and the macrospace `AGENTS.md`; 035346 went back to design-todo for it
  - **where, as first decided:** only in `$(macrospace-config)/AGENTS.md`, with the copies in the coding role's and the coordinator role's `AGENTS.md` cut
  - **why:** each rule line was kept in three places and the copies had drifted before (065855); found by 032939's design review
- **2026-12-17 12:16 and 12:19+08:00, analysts sort the items waiting at review-analysis-done, one per priority; top:** at 12:16, dictated: "send off an analyst to have a look at maybe even two analysts ... One analyst per priority to have a look at all these forward items or waiting on human items ... the same format ... see whether ... they could just progress ... Independently without me ... Especially check to see whether the system's moved on and they need to actually potentially go back into analysis"; asked to confirm the reading at top, he said "Sounds good, the only thing is it only applies to once in review analysis done right now, please"
  - **scope:** only the items at review-analysis-done (111 at 12:19: 15 top, 29 high, 39 medium, 28 low; 93 waiting on the human, 18 paused)
  - **each item is sorted:** done or overtaken, closed; the system has moved on, back to analysis; can go ahead under "act on a strong recommendation", moved on; truly needs the human, a summary in one format for every item (the decision, the recommendation, what his answer unlocks)
  - **12:33, the same sort for review-design-done; questions stop for now:** after 11 top answers and the first high question, he said "Okay that's enough. That's enough questions for now, thank you.We apply the same process to the item sitting in the review design done please"
    - **scope:** only the items at review-design-done (38 at 12:34: 4 top, 17 high, 12 medium, 5 low), filed at top beside 041749
    - **the remaining questions wait:** 27 high, 36 medium and 23 low from 041749, starting with 042604 and 215441 (still unanswered), asked one at a time when he is ready
- **2026-12-17 13:00+08:00, every new item is filed with a proposed priority:** "y", asked "Should every new item be filed with a proposed priority? (Y/N)" with "Recommendation: yes"
  - **the rule:** never none; bugs top, unsure medium; the human confirms or changes it
  - **why:** 023907 and 044840 had no priority and sat below the gate at analyse-todo unseen until he spotted them (12:56); he set both to low
  - **replaced 2026-12-18 08:19:** new items are filed at none again (see below)
- **2026-12-17 13:02 to 13:06+08:00, fill on for every stage, triggered on change, immediate:** "I thought we had built a design that would move things along straight away when they were able to move next"; "whenever the any attribute of a backlog item changes we should check can it move forward to the next stage and if so, do it"; "when I say check, I mean deterministically"; then, asked "Should fill be switched on for analyse, analysis review, code, code review, build for testing and test? (Y/N)" with "Recommendation: yes": "I mean switch it all on and I think make it possible to be switched on for all the stages that it currently can't be switched on for and switch them on too ... timer is good as a backup, but ideally we want it more like interrupt driven. So when an attribute changes, that then triggers triggers the check. If you need to make those separate items, that's fine. But all of them are immediate priority"
  - **now:** pull off for code and review-code; fill on for analyse, review-analysis, code, review-code, build-test and test, beside design, review-design and review-arch
  - **filed at immediate:** every stage fillable (review-test, build-release, publish, install, switch-over), each switched on as it ships; the fill check runs at once on any change to an item or a gate, deterministically, with the timer as a backup
  - **why:** he kept spotting items that could move but hadn't (switch-over, code, analyse); the 12-16 decision (074112) was built, but switched on for 3 stages only, and runs on a timer
  - **not this:** a wow-lead stall check every 5 minutes ("Five minutes is too slow, but I also don't want something running like every minute that's gonna chew up tokens"); cancelled
- **2026-12-17 13:10+08:00, principle 22, alike things are built alike:** "if there's multiple places that are similar, multiple things that are similar and we could implement each one of them subtly differently, but there's no harm in implementing them all the same. I would say make them all the same because then it's easier to understand. Even if we don't actually use it. Like why have special logic to say this stage can be pulled through automatically, that stage can't? Just make 'em all able to be pulled through automatically and maybe we never turn it on for the one that can't. But it actually makes the code simpler to have additional functionality, somewhat paradoxically"
  - **first use:** every stage can be filled (the 13:06 item); if a stage has a real reason not to be, he wants to hear it ("if there was a good reason for the not to be on for those stages or not to be you know selectable for those stages let me know")
- **2026-12-17 13:25+08:00, one Python for every process (064538):** asked whether only sandboxed processes should move to the toolbox's Python, with host processes kept on the Mac's `/usr/bin/python3` (3.9); he said no: "Everything should use the the what is it, the UV managed Python"
  - **so:** every declared process, sandboxed or on the host (isos's install page included), runs on the uv-managed Python; principle 22 applies, with no split
- **2026-12-17 13:27+08:00, the limit bar looks like the threshold bar (052047):** asked whether to drop the threshold bar's dark outline from the limit bar, since the outline would hide half of a one-place gap (4 pixels); he said no: "I think just draw draw the bar the same as the as as as the one for the for the threshold. If we want to draw it a little bit higher so that you know the bottom of the bar is ends at the top of where an item would be if it was stacked up. At that level, we can do that. But I I mean I think the bar for the limit can look the same as the bar for the for the threshold"
  - **so:** the same bar, outline included; to keep a one-place gap visible, it may sit higher, with its bottom edge at the top of the last item a full column would hold
- **2026-12-17 13:31+08:00, a paused item sits in to-do, not doing (032938):** asked whether a paused item should stop counting against its stage's doing limit, since 032938 (paused) held a review-design place while 050840 (immediate) waited; he said: "Yeah, I didn't I didn't mean it to be paused in design review. I guess you should probably go back to [review design] to do rather than doing and sit paused in to do"
  - **so:** 032938 goes back to review-design-todo, paused there, and 050840 takes the place
  - **the general rule, wow-lead's reading, to confirm with him:** pausing an item in a doing column moves it back to that stage's to-do column, so a paused item never holds a doing place
- **2026-12-17 14:00+08:00, the board splits several-repo items at code (053826):** asked whether the board should split an item spanning several repos into one part per repo at code, start an engineer on each, and have coord-code coordinate the parts in place of a lead engineer; he said "Y"
  - **why:** 050335 and 050840 (immediate) sat in code-todo with free places, since fill skips several-repo items for the coordinator
  - **changes:** the 2026-12-09 17:32 rule, "if there's multiple going ... we need a lead engineer"
  - **still by hand:** an item whose repos are too tightly joined to split
- **2026-12-17 16:15+08:00, a stuck wait wakes the agents behind it, who clear it themselves (immediate):** "Y, but immediate", asked "When a wait goes wrong (a dead build slot, a free slot nobody gets, a review nobody picks up), the tools spot it by rule and wake the agents stuck behind it. Those agents clear it themselves, or ask whoever can. A coordinator steps in only if they can't. Should I file that as a top-priority change to the way of working ...? (Y/N)" with "Recommendation: yes"
  - **why:** his signal at 16:12, "still top-down" (see "Signals seen during the move"), and the orphaned build claim of 16:03 to 16:14
  - **so:** the tools spot a stuck wait deterministically and wake the waiters, not the coordinator; a woken waiter clears the jam or asks whoever can; escalation (coordinator, lead-arch, the human) comes last
  - **toward:** principles 12 and 13, and step 6 (pools)
- **2026-12-17 16:14+08:00, a free build slot goes to a light claim that fits, even past an immediate heavy one (081102):** told that the build queue's rule "an immediate heavy claim is never passed" kept a slot idle while light immediate claims waited: "I don't see how that's valid. Like an urgent heavy build and light builds behind it and a slot being free. I would think a slot being free would mean light builds would automatically move ahead just with our current configuration. I should don't think we should need to change anything to make that happen"
  - **clarified, 16:15:** "I think that's poorly worded. I think an urgent heavy build is never never skipped or you know, never held back by anything else, but it's totally fine for quicker things to overtake it, that's fine"
  - **so:** a free slot never sits idle while a waiting claim fits it, so quicker claims may overtake an urgent heavy one; but nothing holds the urgent heavy one back: it is never skipped over for good, and gets both slots as soon as they can be had; the rule is reworded to say that, and no new setting is added
  - **changes:** the build queue's rule from 2026-12-16 (025425's order); priority, then first come, first served, still orders the claims that fit
- **2026-12-17 16:38+08:00, a hand-off nobody picks up wakes its sender after 5 minutes, its coordinator after 20 (081311):** "Y", asked "Should a hand-off nobody picks up wake its sender after 5 minutes, and the coordinator after 20? (Y/N)" with "Recommendation: yes"
  - **why:** today a to-do stall waits for twice the learned usual time, which is hours; his word on 081311 was "within a few minutes of its hand-off"
  - **so:** fixed spans for a hand-off (an item in to-do that may start, with nobody on it); items being worked on keep their learned times
  - **changes:** 124402's "no fixed timeouts", for to-do only
- **2026-12-17 17:18+08:00, wow-lead becomes Flow Lead, a peer of lead-arch, which becomes Tech Lead (direction; the split comes to him as a note for a Y/N):** asked about the relationship: "I feel like maybe we should allow you to go direct, kind of re-jig your relationship with Lead Arc and make you more like a peer of Lead Arc than I don't know kind of a in a sense an overseer of Lead Arc"; on the proposed split: "That does sound good and I actually like those names. I like you actually being Flow Lead and I like Lead Arc being renamed to Tech Lead"
  - **the split proposed:** Flow Lead owns the board's flow (thresholds, priorities and pauses on his word, stalls, the build queue, held agents) and the way of working, and talks to coordinators and item agents directly; Tech Lead owns designs, architecture, technical questions, and arch's code, roles and rules; coordinators take when and in what order from Flow Lead, what and how from Tech Lead; a clash goes to the human
  - **why:** every fix this afternoon went wow-lead, then lead-arch, then a coordinator, then the agent, adding minutes, and the chain stopped while lead-arch was held
  - **watch:** Flow Lead must not become the new centre; its job is to find repeated stalls and get them fixed (081311, 081102), not to push each item along
- **2026-12-17 17:30+08:00, a started build always runs to its end; priority acts only at hand-offs (081102):** asked whether light builds should always overtake a waiting heavy immediate build and be asked to give way after 2 minutes, he answered: "Oh I think I think we're taking this a little bit too literally maybe a little bit too complicated. Once something's started building, it should be allowed to finish building. Yeah? Now I don't mean finishing building, having a problem looping around, building again. I mean once it starts a build, it should be allowed to finish that build, whatever its priority is, right? So priority decisions should only take in it take effect when something is moving between micro stages, yeah? So does that kind of answer your question? It's not really yes or no."
  - **so:** no build is interrupted or asked to give way, whatever its priority; a fix and rebuild is a new claim; priority orders claims only when one is granted; no timers and no new settings
  - **refines:** the 16:14 and 16:15 decision above; the analyst of 081102 settles who gets a freed slot inside this rule, and brings it back only if it can't
- **2026-12-17 17:37+08:00, the Flow Lead and Tech Lead split, with both renames:** "yes", asked "Should we make this split and the two renames? (Y/N)" with "Recommendation: yes"
  - **Flow Lead (was wow-lead):** the board, stalls and held agents; the build queue; thresholds, priorities and pauses, on his word only; mails coordinators and item agents directly, copying lead-arch only when it touches its work; keeps this design
  - **Tech Lead (was lead-arch):** designs, architecture, arch's code, roles and rules
  - **a disagreement** between the two goes to the human
  - **how:** lead-arch edits its own role and rules and does both renames, checking first that mail to the old names still arrives; wow-lead updates its own instructions
  - **the guard:** Flow Lead never changes a design or a rule; Tech Lead never changes a threshold or a priority without his word
  - **completes:** the 17:18 direction above
- **2026-12-17 17:39+08:00, reviews check for copies, and code keeps a list in one place (032938):** "Y" to each, asked "Should design and code review each gain a 'Copies' check? (Y/N)" and "Should the design philosophy gain a rule that a list or constant in code lives in one place? (Y/N)", both with "Recommendation: yes"
  - **why:** reviewers treated each copy of a list as one more place to edit, so each new stage was added to every copy by hand
  - **extends:** "one source of truth" from documents to code
- **2026-12-17 17:48+08:00, fewer questions for the human, asked at the last possible moment:** "can you try to kind of minimize questions to me? Like, you know, if you need to ask me a question, okay, but like I've been getting a lot of questions. And I yeah, I feel like maybe not all of them really needed to be asked of me. Like yeah. I guess kind of postpone questions till the last possible moment if if possible."
  - **so:** a question goes to him only when an item can't take its next step without it, e.g. its stage's threshold lets it in and it's next; until then it waits, with the item marked as waiting on him
  - **and:** act on a strong recommendation without asking, as the 2026-12-16 rule says, and tell him after only where it matters
  - **why:** this afternoon he was asked about 032938 while code was closed to it, and about the priority of an item whose split already applied
- **2026-12-17 18:05+08:00, each lead asks the human directly about its own area (093844):** "Y", asked "Should each lead ask you directly about its own area? (Y/N)" with "Recommendation: yes, provided both of us follow your 17:48 rule: ask only when the item can't move without you"
  - **so:** Flow Lead asks about thresholds, priorities, pauses and the way of working; Tech Lead about designs and items; one at a time, as a yes or no, only when due
  - **taken without asking, on the 2026-12-16 rule:** old mail addresses keep working through two alias lines (`lead-arch` and `tech-lead`, `wow-lead` and `flow-lead`), as his 17:37 yes was conditional on mail to the old names still arriving
- **2026-12-17 18:06+08:00, an item with nothing to release skips publish and install:** "Y", asked "Should items with nothing to release skip publish and install? (Y/N)" with "Recommendation: yes"
  - **the rule:** whatever their thresholds; its reviewer and coordinator confirm it has nothing to ship
  - **why:** 055012 (instruction text only, already on main) sat in publish-todo, as publish is open only to immediate items
- **2026-12-17 18:20+08:00, publish fully open:** "publish can be just completely completely open", answering whether publish should open for top
  - **install stays immediate only (18:50):** "No, it's okay. Let's let them bank up at install to do, that's fine", asked whether install should open for top with "Recommendation: yes"
- **2026-12-17 18:33+08:00, principle 24, never lose work, least of all without knowing:** to lead-arch, on 062046's proposal to drop edit-file's sha check: "I'm dead against you know deleting things irrevocably unless there's a really good reason to and like overwriting a change inadvertently is like the worst kind of deleting something because you don't know that you've done it"
  - **so:** the rule is in the macrospace `AGENTS.md` (arch d377a68c5); the duplicate principle number 22 is fixed, with "no special cases for one agent" now 23
- **2026-12-17 22:19+08:00, the understand, design and make stage limits go from 4 to 10:** "maybe we raise all the limits to ten instead of four"
  - **why:** anthropic3's weekly allowance resets before midnight, its five-hour window about 03:00; spend the window on this week's allowance
  - **the stages:** analyse, review-analysis, design, review-design, review-arch, code, review-code, build-test, test and review-test
  - **unchanged:** regression (1), the build queue (2) and every threshold
- **2026-12-17 22:27+08:00, clear items filed at code are sized small (175757):** "Y", asked "Should lead-arch mark clear, single-repo, low-risk items small when it files them straight into code? (Y/N)" with "Recommendation: yes"
  - **why:** 240 of 611 items skip analysis and design, but only 19 carry `small`, so most still went through review test
  - **so:** one line in arch's coordinating skill; when in doubt, the full path; a wrong `small` goes back by the existing send-back
- **2026-12-17 22:52+08:00, the code threshold opens to high and above:** "Can you also drop the threshold on code to do on the code micro stage? Can you drop it to high and above please?"
  - **was:** top and above
- **2026-12-17 22:53+08:00, chart changes immediate; 221817 to medium:** "two two one eight one seven can at least become just medium priority ... file the chart changes as immediate please"
  - **the chart:** the lower chart loses its limits and its column headers' threshold and limit text; both charts lose the counts after the stage group names
- **2026-12-17 22:55+08:00, publish closed; the pacer off until the human and wow-lead discuss it:** "can you close publish probably now, please ... As long as they go ahead", meaning the items in publish doing carry on to install-todo; and "turn off the pacer until you and I discuss turning it back on again"
  - **so:** publish's entrance is closed and the pacer's policy is off; turning it on again is a conversation first
- **2026-12-17 23:03+08:00, 073547 to medium; the hub start timeout bug immediate:** "O seven three five four seven, let's make it medium ... And the time out bug, yeah, immediate"
  - **the bug:** under load an agent fails to start with "fx-macroharness didn't answer in time", and the human restarts it by hand (22:58: "otherwise yeah it's gonna break overnight and I'm not gonna be here to fix it")
- **2026-12-17 23:05+08:00, the stage limits go from 10 to 5; the pacer's override ended:** "I think maybe the machine w ten ten simultaneous is a bit too much, I think maybe, yeah. Let's drop it down to five."
  - **why:** every core at its top speed, though not hot, and agents failing to start ("fx-macroharness didn't answer in time")
  - **the stages:** the same ten as at 22:19
  - **the pacer:** he approved ending the maximum override he had declined at 22:55, so the policy, off, is in force
- **2026-12-17 23:15+08:00, publish opens to immediate only:** "Can you change publish to a media only, please?" (dictated; "immediate only")
  - **was:** closed since 22:55
- **2026-12-18 05:52+08:00, publish fully open:** "Also you can open up the publish microscope." (dictated; read as the publish threshold)
  - **was:** immediate only since 23:15
  - **just before:** 094839 (micl's part of 055011) raised to immediate on his Y at 05:47, so 055011 could publish
- **2026-12-18 05:56+08:00, builds bundle small items (055054, with 005018):** "Y", asked whether build engineers should bundle 3 to 6 small, independent items of one repo into one build
  - **the rule (055054's analysis):** miha and maha freely; macs and isos only items in different files, never with a UI or screenshot item; a failing item is pulled out and the rest rerun once
  - **was:** one item per build
  - **just before:** 005018 (light items first, so a heavy build can bundle several) raised to immediate (05:55: "set O5018 to a media please")
- **2026-12-18 08:19+08:00, new items are filed at priority none unless the human gives one:** "I think I'd like to go back to BLIs having 'none' as priority rather than 'medium' unless I specify a priority; that way it's clear whether I've thought about the priority or not"
  - **replaces:** 2026-12-17 13:00 (a proposed priority, never none)
  - **an agent's suggested priority** goes in the item's text, never in its priority
  - **the analysis threshold stays at low:** asked whether to open it to none so unprioritised items are still analysed ("Recommendation: yes"): "that's fine, it's visible to me on the chart"
- **2026-12-18 08:32+08:00, screen and UI-test items may bundle too, when they change different screens:** "I think we might want to relax the rule for the screen and UI test items, 'cause that they're the really heavy builds as well. I feel like if they're on different screens maybe it it's okay to bundle them."
  - **replaces:** 05:56's "never with a UI or screenshot item" for macs and isos
  - **why it came up:** at 08:31, 24 of build-test's 67 waiting items were macs and isos, mostly screen changes, so the 05:56 rule would have built them nearly one at a time, and theirs are the heaviest builds
- **2026-12-18 10:07+08:00, install fully open and build-release closed, to push everything through before one FXMacroscope restart:** "Okay open install completely but close Close build release. So the items that are building in build release go through but nothing new comes in. And then let's push through everything's in build release and publish and install. Let's get it all pushed through."; asked whether to open install to top so the restart loads all the waiting installs
- **2026-12-18 10:32+08:00, Flow Lead always asks the human for an item's priority:** "And maybe like always ask me for a priority."; after he answered "top" (005930) and "immediate" (022055) to yes-or-no questions that proposed a lower priority
  - **how Flow Lead reads it:** a new item filed at none, or an item whose priority is in question, gets one question to the human asking which priority, with a recommendation, not a yes or no on one value
  - **with 08:19 and 17:48:** an item still files at none; the question comes when the item would otherwise wait at a threshold for want of a priority
- **2026-12-18 11:43+08:00, only one lead asks the human any given question:** "I notice you and Lead Ark asking me similar questions, not the same ones at the same time. Like you both asked me about installing the iOS app. I feel like you should coordinate with each other so only one of you asks me any given questions."
  - **areas:** Flow Lead asks about thresholds, priorities, pauses, the way of working, and install and publish approvals holding up the flow; Tech Lead about designs and items; a question that reaches the wrong lead is passed to the other, not asked
  - **one check before every ask:** for an item, note it on the item first (`queues note ID "the human question (<lead>): <topic>"`) and skip the ask when the other lead asked about it in the last 2 hours; for anything else, mail the other lead first
  - **where it lives:** "The two leads" in the macrospace AGENTS.md, added by Tech Lead at 11:43
- **2026-12-18 11:44+08:00, build-test open for immediate only:** "Can we set the threshold for build test to immediate please?"; at the change, build-test held 82 todo (2 immediate, 14 top, 66 high) and 12 doing (6 immediate)
- **2026-12-18 11:54+08:00, build-release open for immediate only (was closed since 10:07):** "Let's set build release to immediate only please."; at the change, 3 immediate items waited in build-release todo (220048, 025522, 030636), coord-release was told, and 4 top items were still in doing from before the close
- **2026-12-18 12:08+08:00, staffing stays an agent per role (C); no trial of a doer and a checker (B):** "No, I don't want to do that please ... this wasn't about increasing quality, it was about maintaining quality and decreasing token costs. So it sounds like we're already doing the best thing."
  - **the finding he acted on:** 175804 found no option cheaper than C; A, B and D cost 23% to 26% more, because one agent's context keeps growing
  - **closes:** 175804, 221817 (settled on C) and 175808 (the trial), by coord-design and coord-analysis
- **2026-12-18 12:54+08:00, release builds should go before test builds:** "immediate. and add a top priority item to make release builds take priority over test builds."
  - **why it came up:** top release claims (maha 194308 and 000327, mitp 004344) had waited about 2h50m, and the iPhone install 215121 1h07m, while new immediate build-test claims kept going ahead
  - **stopgap:** those items, with 215120 and 175512, raised to immediate, and their claimants asked to claim again at immediate; among equal priorities a release claim goes first, being further through the stages
  - **the lasting change:** an item asked of lead-assistant at top
- **2026-12-18 13:00+08:00, switch-over closed until everything is through to it:** "If that's just waiting for a a macroscope restart, then it could just be sitting in switchover to do, right? We probably should close the switchover stage until we get everything through to it."
  - **why it came up:** 175800 waited in switch-over-todo flagged needs-human, only because its first FXMacroscope launch raises a Keychain prompt the human must answer
  - **at the change:** switch-over held 38 todo and 0 doing; items now gather in its todo until the one restart
- **2026-12-18 13:33+08:00, a wait on other items is not a pause:** "if there's any items that are paused or waiting purely because of dependencies, they probably shouldn't be flagged as paused or waiting, right? ... They should just be sitting in the upper chart rather than cross hatched in the lower chart."
  - **pause and waiting-on-the human** are for his own holds and questions only
  - **a wait on another item** is a by-hand hold in the stage's todo, with a Plan line naming what it waits on
  - **why it came up:** 035346 (immediate) was paused in code-todo only until 055010, 055008 and 034407 merge; it went back to code-todo, held by-hand; no other paused item waited only on other items
- **2026-12-18 17:27+08:00, a split item's parts are coded in parallel:** asked whether coord-code should start the later parts of top items before their first parts merge, he said "Yes, please. Especially for a ... set of related backlog items, maximum parallelisation, please."
  - **every part starts at once:** a later part codes against the earlier part's pushed branch and is code-reviewed as usual
  - **the wait moves to build-test:** it waits in build-test-todo, held by-hand, until the release it pins to is out, then moves its pin and goes on
  - **held in code only** when there is nothing yet to code against, with the reason in a Plan line
  - **the cost accepted:** a small rework if the earlier part changes in its own testing
  - **why it came up:** code-doing held 1 of 5 while the top items' later parts (175745, 220049, 175829, 022055, 175821, 175823) waited unsplit for their first parts to clear the build queue
- **2026-12-18 17:47+08:00, switch-over opened after an unplanned restart:** FXMacroscope's memory ran away (4.5 GB at 17:33, 328 GB at 17:37), it died, and it came back at 17:41; asked whether to open switch-over now with a limit of 5, he said "Y"
  - **the restart counts:** the versions installed before it are live, so the items gathered in switch-over-todo go through
  - **limit 5:** each check starts an agent, and a limit of 10 had swamped the hub on 2026-12-17
  - **still his, one by one:** the hand copy of misk's scripts, and 175800's Keychain prompt
- **2026-12-18 17:50+08:00, switch-over closed without a check per item:** "with the switch over ones, ... it's probably a lot we can just close off, right? ... I'll come back to you if there's a problem, yeah."
  - **closed in a batch:** coord-release closes the items in switch-over-todo with no check agent for each, and the human reports anything wrong
  - **left open:** an item that needs a step a close would skip: a security prompt, a hand copy, a device, or a change not yet live
- **2026-12-18 18:46+08:00, scki's three heavy builds share one, as a one-off:** asked whether 175822, 023328 and 005930 should share one build after 1h40m in the build queue, he said "Y"
  - **one claim, one full run:** scki's lead-eng runs the three reviewed branches together; a failure sends back only the branch that caused it
  - **still open:** whether builds share in general (055054)
- **2026-12-18 about 20:30+08:00, finish the top items, then stop building for the night:** asked to raise the build queue to 4 slots, he said "No but just look into pushing things along a bit"; asked to open build-test to high, he said "No, I wanna get all the top party things through and just close it off for the night, stop building for a while and actually use it"
  - **the build queue stays** at 2 slots and 32 W, and build-test at top only
  - **then:** one bundled install and restart, and no new builds after it
- **2026-12-18 21:28 to 21:32+08:00, no second full suite at release, and batched builds on:** asked why build-release reruns the full suite, he said "That should be done in the test phase"
  - **164849 immediate (21:28):** "Can you make one six four eight four nine immediate priority please?"
  - **164848 (21:30):** "Well let's make one six four eight four eight also immediate"; it was already closed, with its batched builds released but off since 2026-12-14 18:52
  - **batched builds on tonight (21:32):** "Y", asked "Should batched builds be switched on tonight?" with "Recommendation: no"; this ends the 2026-12-14 18:52 "off until 064538 comes back"
  - **then held, 21:34:** as built, the candidate sync took every build-test-todo item past its top-only entrance, and no suite had passed a sandbox probe; asked whether 133257 should be immediate, with batching on repo by repo after it, he said "Y"
  - **so:** batching takes only what build-test's entrance lets through, and each repo switches on after its probe passes
- **2026-12-18 21:45 to 21:50+08:00, immediate only while the human is at dinner:** he said, dictated, to set "all of the thresholds to immediate", "all of the limits to five", and "the items that are sitting in switch over to do to immediate priority"
  - **thresholds:** every active stage is open for immediate only
  - **limits:** every active stage's limit is 5 (build-release, publish and install had none)
  - **the build queue stays** at 2 slots and 32 W: "all of the limits" was read as the stages'
  - **priorities:** 175821 and 050527 (switch-over) immediate; asked whether parent 175745 should be immediate too, as its children were, he said "Y" (21:50)
- **2026-12-18 22:01 to 22:17+08:00, build-test only builds; the test stage runs the tests, with no build slot:**
  - **22:01:** "For God's sake, a tester shouldn't need a build slot to run its tests"; 140355 (the test stage out of the build queue's heavy stages) made immediate on his "Y" (22:05)
  - **22:16:** "So the build test runs the full suite as design. No, it it should just do the build. It's not build and test, it is build the test. And then the very next micro stage, test, is about running the tests"
  - **22:17,** asked whether a tester running the full suite should hold a build slot (recommendation: yes): "Build are builds and test are tests. Build are not tests and tests are not builds"
  - **so:** build-test compiles the candidate and runs no tests; the test stage runs the full suite and tries what it can't cover; tests hold no build slot, and the test stage's own limit caps how many run at once
  - **this reverses** the stage table's "the candidate builds and passes the repo's full suite", and the tester role's "Rerun nothing the build ran"
- **2026-12-18 22:18+08:00, no limit on tests tonight; a heavy task queue to think about tomorrow:** "we need not a build queue but a [...] heavy task queue and so builds and test runs count as heavy tasks but for now just yeah keep the build queue for builds and we don't have any limits on the tests. Just for tonight"
  - **tonight:** the build queue is for builds only, and tests hold no build slot
  - **the test stage keeps its limit of 5:** I read "no limits on the tests" as the stage's limit and set it to none; at 22:20 he said "Why have we lost the test limit five? That's a reasonable thing", so it went back to 5
  - **an item, immediate and paused:** the build queue becomes a heavy task queue, with builds and test runs both heavy tasks
- **2026-12-18 22:19 to 22:21+08:00, nothing to compile, no build stages:** "something seems very wrong to me that we've been mainly adding on changes to scripts and instructions and yet it's been progressing so slowly behind seemingly build after build after build"; asked "Should an item with nothing to compile pass straight through build-test and build-release?" (recommendation: yes), he said "Y"
  - **so:** a change to scripts, instructions, docs or config takes no build slot; its tests run once, in test
  - **why:** script items waited 10 to 16 minutes for slots behind Xcode and Swift builds, for runs of about a minute; misk's suite ran as its "build", twice for 125912
  - **142039 immediate (22:21):** "Y"
- **2026-12-18 22:22+08:00, code closed:** "Can you close the code microstage please?"; at the change, code held 1 doing (164849, immediate, carries on) and no immediate item in todo
- **2026-12-18 22:35+08:00, code reopened for immediate only (142039):** "Y"
- **2026-12-18 23:29+08:00, thresholds high and above; install and switch-over closed; 141914 unpaused:** "can you drop all the thresholds to high and above please, except close install and switch over please? And also unpause that one immediate item that's paused."
- **2026-12-18 23:33+08:00, no-priority bugs and efficiency items raised to high:** "If there are any bugs sitting in no priority or any anything that would improve throughput, build efficiency, token efficiency, anything like that, then can you please flag them as high priority?"; 25 raised; 090058 left as a likely duplicate of 015459; doc, UX, refactor and test-only items left at none
- **2026-12-19 06:35+08:00, every stage closed:** "can you close all of the stages please because I've got to wrap this up, pack up and everything, so we need to close off whatever we can pause everything, so close all the stages and let's see where that gets us."
- **2026-12-19 06:37+08:00, everything in build-test doing, test doing, publish, install and switch-over made immediate:** "Now everything that's in build test doing or test doing or anywhere in publish, anywhere in install or anywhere in switchover, can you make them all immediate priority please?"; raised 053359 101059 175825 104631 074814 130530 105349 124023 064115 044147 (141914, 160654 and 160655 were already immediate)
- **2026-12-19 06:40+08:00, every stage opened to immediate only:** "Y", asked "Should I open every stage to immediate only?" with "Recommendation: yes"; each install still needs his yes
- **2026-12-19 06:51+08:00, every stage before publish closed again:** "Okay, I think we have to close all of the stages except for publish install switchover please"; analyse to build-release closed; publish, install and switch-over stay open for immediate only
- **2026-12-19 06:53+08:00, build-release reopened to immediate only:** "We can leave build release at immediate only as well."
- **2026-12-19 06:54+08:00, items in build-test doing and test doing paused:** "can we explicitly pause the items in build test and test place or build test doing and test doing please?"; paused 101059 053359 175825 130530 044147 074814 105349; their agents told to stop and free their build-queue claims
- **2026-12-19 06:57+08:00, misk 1.93.61 installed (160655, 141914):** "Y", asked "Should I install misk 1.93.61 now?" with "Recommendation: yes"; every agent restarted cold
- **2026-12-19 07:00+08:00, 124023 sent straight through install, once:** "It's okay this one time one two four oh two three just send it straight through to install and such when it's ready."; only this item, every other install still needs his yes
- **2026-12-19 14:40+11:00, every immediate item demoted to top:** "Can you demote all immediate items to top please"; 053359 175825 101059 130530 044147 074814 105349 (all paused), and 232523 232524 232525 230836 004930 (off the board); no open item is left at immediate
- **2026-12-19 14:42+11:00, every stage opened to immediate only:** "Now open all the stages to immediate only"; analyse to review-test opened (build-release to switch-over already were)
- **2026-12-19 14:45+11:00, build queue limit set to 0:** "Set the build queue to zero so nothing builds"; was 2
- **2026-12-19 14:47+11:00, every stage closed:** "Close all stages"; analyse to switch-over closed
- **2026-12-20 00:04+11:00, every stage opened to top at limit 1, and work set going:** "Can you set the limits for all of the micro stages to one, please? And can you open all of the micro stages to top and above please and then can you set everything going?"; "micro stages" read as every stage, analyse to switch-over; the items paused at 2026-12-19 06:54+08:00 unpaused (053359 175825 101059 130530 044147 074814 105349); build queue limit back to 2
- **2026-12-20 00:08+11:00, build queue limit set to 1:** "Setting everything to one because I don't have a lot of active cooling available to me"; asked whether the build queue should be 1 too (CPU at 99 °C), he said Y
- **2026-12-20 00:09+11:00, 165213 raised from high to top:** asked whether to raise it, since the test items 130530, 103011 and 044147 wait on it and the stages admit top only; he said Y
- **2026-12-20 00:09+11:00, early stages opened wider at limit 5, the rest to high:** dictated: open analyse and review-analysis "completely with a limit of five", "and design to low and above with a limit of five in each of the microstages there"; "I feel like maybe in the review analysis we actually propose a priority for things that have no priority"; then "where I said the stages to top and above, let's open them to high and above"
  - analyse and review-analysis: fully open, limit 5
  - design, review-design and review-arch: low and above, limit 5 (review-arch read as one of design's stages)
  - code to switch-over: high and above, limit 1 still
- **2026-12-20 00:16+11:00, analysis and design stages back to limit 1:** "I think we should set the limits for the understand and design micro stages including review design and review arc ... to one. The machine's running pretty hot"; analyse, review-analysis, design, review-design and review-arch at limit 1, thresholds unchanged
- **2026-12-20 00:17+11:00, suggested priorities accepted for tonight:** "am I right that the analyse or review analysis stages propose a priority for their items? I am happy to accept that priority for tonight"; items reaching design at priority none get the suggested priority from their text or analysis: 170347 top, 094627 medium, 093720 low, 094319 low; 090058 suggests none and stays at none; a 50-minute check covers the rest of the night
- **2026-12-20 00:25+11:00, switch-over closed, night rules:** "can you close switch over please?"; and "night rules please. Try to avoid asking for any approvals"; Mac on mains with its external display
- **2026-12-20 01:10+11:00, build queue disk floor set to 10 GiB:** asked whether to hold back new builds while free disk is under 10 GiB (18 GiB free, down 6 GiB in an hour); he said Y
- **2026-12-20 08:09+11:00, morning answers:**
  - 165213: install the repo-test script now; he said "yes"
  - switch-over opened to high and above, limit 1; he said Y
  - 074814: install FXIsoscope 1.226.4 on his iPhone 17 Pro now; he said Y
  - 090058 set from none to low; he said Y
- **2026-12-20 10:26+11:00, every stage immediate only, no limits:** "Let's make all the stages immediate only and remove their limits, but leave the build queue at 1"; all stages open for immediate only with no limit; build queue limit 1 unchanged
- **2026-12-20 10:30+11:00, top items in doing raised to immediate:** "Then upgraded all the top priority thing that are in a 'doing' micro stage to 'immediate'"; 175825 (test) and 044147 (build-release)
- **2026-12-20 16:38+11:00, 130530 to immediate:** "130530 to immediate please"
- **2026-12-20 16:46+11:00, 175825 paused:** after hearing iPhone full test runs take up to 105 min, "Ok let's pause it"; read as 175825, the only item with work left; paused, with its parent 053359 back in build-test-todo
- **2026-12-21 21:32+11:00, 103302 filed at immediate:** "can you log that as an immediate priority and get somebody onto that straight away please?"; FXMacroscope crashes on Edit of a markdown file opened in a new window; filed by lead-assistant, set immediate by flow-lead; the board started its investigator at once
- **2026-12-21 21:35+11:00, 103536 and 103537 filed at immediate:** "clean up the docs directory ... Maybe Agents Arc needs a scripts directory" (103536) and "a directory in each repo just called agents ... that's where we by default create all the agents" (103537); asked whether both should be immediate, recommendation yes, he said "Y"
- **2026-12-21 22:30+11:00, items stop closing at switch-over done:** "I'd like to close actually not the switchover state, but I'd like to close the closed state ... I'd like to have everything build up there and if anything has been closed this evening, can we have that go back to maybe switch over done"
  - closing at switch-over done is in arch's code (124409), with no switch to turn it off
  - asked whether to file the change at immediate, with 105016 and 105018 (closed at 22:08 and 22:09) put back, and to close switch-over's threshold until it's built; recommendation yes, he said "Y"
  - switch-over's threshold closed by flow-lead; filed by lead-assistant as 113206, at immediate
  - "I don't see any items back in closed or switch over" (22:43): tech-lead put 105016 and 105018 back at switch-over done by hand at once, rather than waiting for 113206
  - 23:46: 113206's design makes switch-over's `advance` the switch (on: items close at switch-over done); flow-lead turned it off under this decision, before the new code lands
- **2026-12-21 23:03+11:00, 161025 and 150225 raised to immediate:** the misk release for 103536 and 103537 relinks `microspace.toml`, which stops every agent start until 161025 lands; asked whether to raise the fix, recommendation yes, he said "Y"; the misk install is held to go once with 105023
  - 23:48: asked whether to install miha 3.108.7 (161025) on its own first, as it cold-starts nothing; recommendation yes, he said "Y"
- **2026-12-22 01:17+11:00, one combined install for 103536 and 103537:** miha 3.109.0 (105017) with misk v1.93.64 (105023, 105943, 114630), so about 40 active agents cold-start once; recommendation yes, he said "y"
  - 01:20: installed, with macs 1.319.0 (103302, 105021); `--check` passes; 105016 and 105018 still at switch-over done, so flow-lead reopened switch-over's threshold (immediate), under the 22:30 decision, with advance still off
  - 01:42: after the human's FXMacroscope restart, coord-release closed all 18 items at switch-over done by hand, as its role text said; tech-lead put them back at 01:46 and changed the coordinator role: never close at switch-over done while advance is off
- **2026-12-22 01:46+11:00, agent-filter fixes filed at immediate:** "log and get resolved overnight as an immediate priority ... Since they're all related, you could minimise the number of builds needed"
  - asked whether Isoscope's drop-down should replace Macroscope's pill too, recommendation yes; he said no: "in Macroscope I want to continue using the filter pill in the window title bar. I just want it to be in the correct order"
  - filed as 144915 (macs: pill order Selected, Needs attention, Active agents, All agents, All files) and 144916 (isos: the drop-down at top level and in folders, not inside an agent, with Macroscope's options less Selected)
  - 01:50: "another annoying bug ... the little attention dot on the little multi-window button. But when I tap on it, it doesn't take me to anything that needs my attention ... throw that in the mix as well"; filed as 145024 (isos), immediate, built with 144916
  - 01:51: the provider usage chart under Isoscope's filter pill "needs a bit more vertical space"; added to 144916, as the pill's room frees it
  - 01:54: Isoscope's macrospace title "shudders backwards and forwards between the big one and the small one" while scrolling; filed as 145432 (isos), immediate, built with 144916
  - 01:55: "I really don't need that 'started by' information on the agent screen"; filed as 145526 (isos), immediate, built with the others
  - 01:57: Isoscope's agent rows lose their names: one "started spinning and the names have disappeared", and "the FX Scope kit agents, both of them, with no names visible at all ... if we can get that fixed, that'd be fantastic"; filed as 145814 (isos), immediate, built with the others
  - 02:43: Isoscope has no show or hide idle agents setting like Macroscope's, only "sleeping idle agents, which is a pretty poor substitute"; asked whether to file it at immediate in the same build: "Y but get rid of the action of sleeping idle agents"; filed as 154511 (isos), immediate, built with the others
- **2026-12-22 01:49+11:00, night rules:** "it's night-time rules, so I won't be giving any approvals. Do the best you can overnight, please"; the Mac was on AC power with its external displays connected; arch told to park steps that need him
- **2026-12-22 09:59 to 10:04+11:00, the morning's answers:** all asked by Flow Lead, one at a time, in this order (the minutes on the item notes are when each was noted)
  - install Isoscope 1.227.0 on his iPhone (144916, 145432, 145526, 154511, 150943 in one release): "Y"
  - install Macroscope 1.319.1 (145201), the restart being his: "yes but i don't think that's correct about going cold. i think the caching survives a restart"; checked in the log of his 01:42 restart, he was right: agents with an unchanged prompt that had called within the hour read their cache, and only changed prompts or an hour's gap wrote it afresh
  - raise 081226 (the isos test host fault that fails every full suite) from low to top: "y"
  - priority of 213029 (FXMacroscope's CPU use when idle), suggested high: "immediate"
  - raise 101059 and 105349 to immediate, open since 12-21: "Y"
  - priority of 225911 (the test reviewer sits idle until briefed by hand; three waits of 35 to 50 minutes overnight), suggested high: "immediate"
- **2026-12-22 10:18 to 13:32+11:00, the rest of the morning:** asked by Flow Lead, one at a time
  - after 10:18, priority of 231843 (an agent the board stopped at its stage's end shows "Stopped (has mail)" as needing attention), suggested medium: "Y"
  - 10:21, starred agents always show (232647, built in December, its scopekit part waiting at test since 12-19 because test was open to immediate only): raise 175646, 175647, 175648 to immediate: "Y"
  - 10:22, on his word, agent colours off: `[macroscope] agent-color-default = "none"` in his `macrospace.toml` ("It's not really doing what I intended"); took effect at his 10:42 restart
  - 10:23, the judder fix (145432) failed on his phone; Flow Lead sent it back to analysis, still immediate
  - 10:45, priority of 234443 (an agent held from starting by the heat shows nothing; his idea, a flame icon), suggested medium: "Y"
  - 10:49, unpause 175825 (paused 12-20 16:46 for its 105-minute Isoscope suite) so it shares the next Isoscope build's suite, and raise its sibling parts 175818, 175819, 175824 to immediate: "Y"; he had first asked whether last night's Isoscope run took 105 minutes (it took about 86: unit and two UI sets)
  - 10:50, on his word ("set like a analyst agent off to look at all of the low priority items we've got in the backlog and work out if they're actually worthwhile or not"): Tech Lead started four analysts on the 267 low items
  - 10:54, priority of 235331 (hiding idle agents should also hide idle agents that only have a reminder): immediate, "Y"
  - 11:01, on his word ("Can we clear its email or something so that it doesn't constantly show up as needing attention?"): mama/lead-eng's one unread note (low, from 12-17) moved to its mail archive; the case added to 231843
  - 11:04, the low-priority review (fx-agents-arch `docs/analyses/2026-12-22-low-priority-review.md`): close the 49 drops "Y"; merge the 10 merges "Y"; raise 204557, 223842, 190037, 061904 (with 190037, the same kind) and 175749 to medium "Y"
  - 11:06, on his word: the same review for every open medium item (360); Tech Lead started five analysts at 11:10
  - 11:21, close the items in switch-over done (all installed and in use; the advance switch stays off): "Yeah, close everything except 150943" (Isoscope's part of the missing agent names, open until its maha part 150942 is installed); closed by hand by coord-release
  - 11:23 to 11:24, the medium review (fx-agents-arch `docs/analyses/2026-12-22-medium-priority-review.md`): close the 34 drops "Y"; merge the 33 merges "Y"; raise 115933, 022701 and 121054 to high "Y"; lower the 67 to low "Y"
  - 11:26, on 103537 (only new agents went into `agents/`; moving the existing ones was never put to him): "let's archive the agents we can archive. Let's move the agents we can move"; he had moved a live agent by telling it to move itself; that's item 104328, set medium, then 11:30 immediate on his word ("I think one oh four three two eight should be immediate, right?")
  - 11:31, a way-of-working change: "as part of closing a backlog item we also archive all the associated things like the designs and all the agents, etcetera"; archive means move, never delete; 11:32, priority immediate: "Y"; filed through lead-assistant
  - 11:34, 000520 (the board chart as an HTML page that fills its window, coded 12-18, waiting at test since 12-19) and its parts 175816, 175817 raised to immediate: "Y"
  - 11:39, a way-of-working change: "Can we make sure that every backlog item ... it's clear whether it applies to only macroscope, only isoscope, both or neither. And if that's not clear, then clarify with me ... if it's almost definitely one of those situations, just choose it and tell me what you've chosen. Only ask me if it's genuinely ambiguous ... Don't bring them into sync now, but just the way of working going forward please"; in Items above; the role and skill edits through lead-assistant
  - 11:41, on his word: the same review for every open high and top item ("include high and top and a review them the same way we did low and medium"); Tech Lead started four analysts at 11:43
  - 11:47 to 11:53, a way-of-working change: slugs and titles say what we want, briefly ("we should in general focus on what is the outcome we want, and then succinctly describe that outcome"; "we're saying the state we want to get to"); repo codes and shorthand are fine; no terms he hasn't agreed ("I hate that term the hub"); on the revised examples, "those are greatly improved"; in Items above; filed through lead-assistant
  - 11:56 to 11:58, the high and top review (fx-agents-arch `docs/analyses/2026-12-22-high-priority-review.md`): close the 17 drops "Y"; merge the 2 merges "Y"; raise 051143, 175721, 123625, 160846, 160847 to immediate and 105743 to top "Y"; lower the 14 "Y"; let the review's picks past the immediate-only thresholds by raising them to immediate (about 20, 105743 among them) "Y"
  - 12:17, raise 010234 (the board's stall mail fails since 02:07: fx-macromail can't read microspace.toml in the sweep's sandbox) to immediate: "Y"
  - 12:21, the 051143 stopgap, a deny on `$(user-state)/emergency/` first in his user-level `microspace.local.toml`, added by Flow Lead with his approval: "Y"
  - 12:27, the top items: raise 175720 and its parent 035411 to immediate, so 175721's responsiveness fix can land "y"; 235016 and 192807 "y high but not paused" (both had been top and paused on his 12-18 word)
  - 12:29, raise 062147 (fx-macroharness's timed work, which the immediate 065150 waits on) to immediate: "y"; 053814 (a board sweep holds the queue lock for minutes), suggested high: "immediate"
  - 12:35, install FXIsoscope 1.227.1 on his iPhone (145432, the judder diagnostic build): "y"
  - 12:42, add local denies for `$(user-state)/emergency.prev/` and `emergency.new/` (051143, agents can read the API key), as for `emergency/` at 12:21: "Y"
  - 12:36, asked for an analyst to recommend a priority for each open item with none; 12:47, the analyst's priorities, drops, merges, stages and app tags (arch `docs/analyses/2026-12-22-no-priority-review.md`), 220333 at immediate: "Y"
  - 13:06, the Mac at heavy thermal pressure (about 13 W drawn), so the build queue let nothing run (12 immediate claims waiting): "it's okay to pause builds until the temperature goes down"; he turned the Mac for more airflow
  - 13:30, how long the board waits before handing a quiet build- or test-stage item on again (005429), suggested 20 minutes: "seems a bit long, how sure can we be that it's stuck?"; told a wrong guess only mails the same agent its task again, 10 minutes: "Y"
  - 13:32, install FXIsoscope 1.228.0 on his iPhone (175825, yes/no/cancel from a phone or watch notification): "Y"
- **2026-12-22 15:16 to 17:22+11:00, the afternoon:** asked by Flow Lead, one at a time
  - 15:16, priority of 041716 (two FXMacroscope windows never affect each other), suggested high: "Immediate"; 15:23 he asked for an Opus, large-tier investigator "with quite firm instructions to find out what the hell is going on"
  - 17:22, with active cooling on the Mac (lid closed), raise the build queue limit from 1 to 4 so two test runs can go at once (11 testers waiting, some over 5 hours; the heat check and the 32 W budget stay): "Yes"
  - 17:45, raise immediate 081659's open parts (175628, 175629, 175631, 175632, 175634) from high to immediate, to match the item, as the immediate-only thresholds held them from 12:32: "Y"
  - 17:48, raise 053359's new parts (064352 mitp, 064353 mito, 064354 scki, 064355 macs) from top to immediate, like its other parts at 10:49 "so the whole feature lands together": "y" (they turned out to copy parts already shipped, so coord-code closed them)
  - 17:54, file the token-efficiency and build-efficiency analyses he asked for at 17:53 as immediate, so analyse lets them in now: "y"
  - 17:56, raise 042032 (macs: move disk reads off the main thread, ready for test since 12-19) and 042033 (macs: calm the sidebar), both split from immediate 035411, from high to immediate: "Y"
  - 18:15, set 071415 (the large tier runs Opus at medium effort, not high, his own decision at 18:13) to immediate and send it straight to code: "Y"
  - 18:19, set 070616 (measure test runs' watts, then set how many slots they claim) to immediate, as 7 builds waited behind two size-2 test runs at 21 W of 32, and a test run adds about 4 W against a build's 10: "Y"
  - 18:21, set 071843 (fx-microharness's built-in large-tier effort, sibling of 071415) to immediate: "yes, but I think I would also prefer that we don't have, you know, defaults and fallbacks like that built into the code and they have to be specified in the config file. And if something that we must know is not specified in the config file, then that's an error." (passed to tech-lead as a rule question)
  - 18:22, no built-in default for a setting is a general rule, "the case for a long, long time": "We don't build config settings, defaults, etc. into the code. We make them explicit in the shipped config file ... and if they're not set in the config file then that is an error and we can't start until that's addressed" (tech-lead added it to the macrospace AGENTS.md; sweep 072127)
  - 18:45, raise the build-queue limit from 4 to 6, as every open immediate item was running, waiting for a slot (19 claims, all immediate) or waiting on one of those, at 19 W of the 32 W budget, heat nominal; the watt budget still guards: "yes"
  - 18:49, file an immediate item to finish switching batched builds on (133257's part B, the per-repo probes and `candidates.toml`, was never done or filed, and the ready check fails), and to rank runs that deliver more items ahead of ones that deliver fewer, even older ones; he had asked at 18:46 "can you prioritize the ... multiple deliverable slot requests higher?": "Y"
  - 18:49, make 074845 (the batched-builds item) the one immediate item: "let's actually decrease all of the top priority items to high priority ... And then let's open all of the stages to top and above and then let's decrease all of the current immediate items to top so they basically keep going and that new one about the batched builds we make that immediate"
    - the old top items went to high, every stage's threshold to top, and every other open immediate item to top
    - build-queue claims already waiting keep immediate until they are claimed again
  - 18:56 and 18:57, 231843, 075554 and 075555 to top ("it's very annoying"); 19:03, 080322 (consider dropping persistent shells) filed at high: "This is a high priority one, not a top or an immediate"
  - 19:04, the analyse and review-analysis thresholds to high: "Let's open the analysis and review analysis micro stages to high priority and above"
  - 19:09, the batched-builds dials for the first `candidates.toml` (080246): a batch runs at 3 reviewed branches in a repo, or when the oldest has waited 30 minutes: "y"
  - 19:45, clear Xcode's caches to free disk: "Y"; not done, since coord-code freed 19 GiB from finished worktrees' build folders first
  - 19:58, Red Alert 2: "Red alert  stop everything": a 041716 test performed every FXMacroscope menu item, opening real apps and starting a harness in the live FXMacroscope
    - every active agent stopped except the two leads, board fill off on every stage, build-queue limit 0
  - 20:01, 085937 (the cause) to immediate: "immediate priority fix that bug in the tests and don't do anything else until that's fixed"
  - 20:05, 090533 filed (Red Alert stops everything dead with one `/red-alert` command, no approval): "I think Red Alert should just stop everything dead ... As hard as we can"; priority "immediate"; 20:06, "Y" to starting it now alongside 085937, its builds and tests waiting for 085937's fix
  - 20:10, every stage's threshold to immediate only, and the immediate items' agents carried on: "now that we know that probably it wasn't my computer being hacked we can probably move forward with all of these immediate items ... Just the immediate items for now"; fill stays off, the red alert stays open
    - the build-queue limit, 0 since the red alert, is raised a slot at a time, only when an immediate item's build waits, so queued builds of other items take no slot: "Y" (20:16)
  - 20:18, 091135 (every test run inside a sandbox profile, the wider guard after 085937) to high, not immediate: "O nine one one three five can be high priority"
  - 20:24, 092335 (an agent is told when a command that outlived its timeout ends, so it never waits with long timeouts or sleep loops) to high: first "top priority for that one about the getting notified when commands finish, background tasks finish", then at once "Actually no, sorry, sorry, high priority please."
  - 20:37, the top and high items left in build-test doing and test doing paused, so doing shows only what moves: "The only stuff that's supposed to be progressing is immediate stuff", then "Y"; their agents were already stopped or inactive, and each goes back to its stage's to do until he unpauses it
    - 20:40, the same for 062147 and 082041 in code doing and 051143 in build-release doing, on his "There's still some red items sitting in code doing"
  - 20:41, analyse, review-analysis, design, review-design and review-arch opened to high and above: "Open up analyse and review analysis to high priority and above. Open up design, review, design, review, arc to high priority and above."; every other stage stays immediate only
  - 20:42, build-release, publish, install and switch-over fully open: "Open up all the release stages completely."
  - 20:48, fill on for every stage, so the board starts each stage's next agent itself instead of waiting on a coordinator: "Y", after "There's items sitting in analyse to do, get them moving, design to do, get them moving" (20:47); review-test has pull on, so fill is refused there
    - 20:52, the feature is called autofill: "Let's call that feature autofill by the way, not just fill" (the rename filed through lead-assistant)
  - 20:52, 051143 (top, build-release) unpaused: "There's red items sitting in build release to do and install to do get them moving"
  - 20:52, a macs test run on a tree without 085937's fix opened real apps again ("What the hell those crazy tests are running again?"): both macs runs killed and 085937's tester stopped; no macs test run on a tree without the fix until it is on main
  - 20:59, 071415 and 073541 (misk v1.93.71) held in install, to go in one misk install with 093436's release so agents re-write their caches once: "N - as long as 093436 is immediate prio"
  - 21:11, 015502 and 015503 (a board sweep never holds queues.lock for minutes) set to immediate and 015502 unpaused: "set one five five oh three and oh two to immediate priority please", then "Yes, make them all immediate, all unpaused."
  - 21:14, 101427 (each doing item's line shows its progress) filed and set high: "Make it high priority."
  - 21:18, the no-priority items in analyse todo given the priorities an analyst proposed, except 075707: "The rest is fine"
    - built-in timing and limit settings are "okay for development tools, just not for the actual FXAgen suite production code"; the narrowing of the 18:22 no-built-in-defaults rule sent to lead-assistant
  - 21:40, 103504 (the board's sweep times out under load, so the board stops moving) set to immediate: "yes"
  - 21:46, 092138 (the build queue drops a live engineer's claim as agent-gone, which blocked 093439 and 085937) set to immediate: "Y"
  - 22:02, FXIsoscope 1.229.0 (093440, the Red Alert banner) installed on the human's iPhone: "Y"
  - 22:14, 111323 (finished items' build output fills the disk below the build floor, so every build stops) set top: "Ok top"
  - 22:27, 112554 (the board chart redraws the instant its data changes, not on a timer) set top: "that should be top, please"
  - 22:30, a new item (the board still leaves items with nobody on them, which 005429 misses) filed as immediate, part of Red Alert 2: "Y"
  - 22:31, every immediate-only stage (code, review-code, build-test, test, review-test, human-review, regression) opened to top and above, as before the red alert: "I think we can then open all stages to ... top and above. I think we were open to top and above before the red alert, right?"; analyse to review-arch stay at high and above, the release stages fully open, the red alert stays open
  - 22:32, the build-queue limit back to 6, and the 20:16 rule (limit equal to the immediate items' held slots) dropped, so top items' builds and tests run again, immediate claims still first: "Y"
  - 22:39, Red Alert 2 ended, and every item paused at 20:37 and 20:40 unpaused, the macs ones too: "I think you can unpause all of them, right? Because we've fixed up the ... red alerts test case. So I think we can end the red alert status."
  - 22:44, the build-queue limit from 6 to 8, as a trial while the Mac runs hot (CPU at 99 °C): "raise it to eight. Let's see how we go ... let's give it a go at eight and see what happens"
  - 23:47, 3 macs worktrees' Swift build folders deleted (103011, 103850, 112110) when the disk fell under the queue's 10 GiB floor and no slot was granted: Y
  - 2026-12-23 00:03, 112945's stall spans (the board acts after 5 minutes with nobody on an item, 10 for builds; tells the coordinator after 20; wakes or starts at most 3 agents a minute): "Y", after a plainer rewording; 114031 (an idle agent with a live session) set to high: "Y"
- **2026-12-23 09:44+11:00, test before release:** "we should always test things appropriately before releasing them unless I explicitly say we don't need to test"
  - the case: macs v1.324.0 (113518, the new-look transcript) was published overnight on sandboxed tests alone; the outside tests (real windows, clicks, snapshots) were skipped as needing his approval, and two test reviewers' verdicts disagreed
  - so a release waits for every test its change needs, the outside tests included; a skipped test is parked for the human, never released round
  - only the human's explicit word skips a test; urgency or "the human wants it by morning" doesn't
- **2026-12-23 09:50+11:00, immediate-only thresholds for the new macs:** "make one one three five one eight and any associated things immediate priority and then ... set all the thresholds to immediate only just to get this through. As quickly as possible"
  - done: 113518, 175721, 213029 and 080940 (macs v1.324.2) set to immediate; every stage's threshold set to immediate only
  - the old thresholds come back on his word once the release is installed and switched over: analyse to review-arch high, code to regression top, build-release to switch-over fully open
  - 09:49, the release stages reopened: "we can open them fully. It's just the earlier stages"; build-release to switch-over fully open again, the earlier stages stay immediate only, limits unchanged
  - 09:59, analysis and design reopened to top: "We can also open the understand and design stages ... to top and above"; analyse to review-arch open for top and above, code to human-review still immediate only
- **2026-12-23 10:11+11:00, priorities:** "one six two four ten, make that immediate. Make 162258 and 163914 and 163915 and also 190029 all of them top"; set at 10:11 (162410) and 10:22 (the rest, after queues.lock was held by a slow move of 113518)
- **2026-12-23 10:14+11:00, rerun the test gaps before installs:** asked whether the parked installs had all the appropriate tests (they hadn't: 093434, 150222, 120538, 142346, 080940 had gaps), "Y" to rerunning each gap in full, outside runs included, before any install
- **2026-12-23 11:11 to 11:13+11:00, the immediate items' blockers:** from a check of every immediate item not yet switched over
  - "Y" to installing macs v1.324.3 (113518, with 175721, 213029, 080940) as soon as it's published; the FXMacroscope restart stays his
  - "Y" to 171928 immediate (the misk candidate-build "conflict" bug that parks 074845, 080246, 080728)
  - "Y" to 112554 immediate (103504's step 2 waits on its merge)
  - 11:12: "make one five o triple two immediate" (150222): already immediate; its outside run had passed at 10:50
- **2026-12-23 11:15+11:00, a queued micro-stage (001609, top):** "to do, cued, doing, done. And so the thresholds apply to the to-do stage ... if they have to go back for another turn, they go straight back to cued, they don't go back to to do again"
  - the threshold gates to do → queued; queued items wait for a free place; a send-back returns to queued; back to to do only in an odd case
- **2026-12-23 about 11:26+11:00, 190029 immediate:** asked "Should I make 190029 immediate?", the human said "Y"
  - why: every board write repeats the same 81 address lookups under queues.lock, about 100 s each, so other writes give up after 5 s; 190029's fix (look them up once) cures the long lock as well as the slow check
  - 11:39: "this lock is crazy ... something must be quite radically wrong there and we need to work around that": a cache of the lookup went ahead of 190029's design, through Tech Lead
- **2026-12-23 11:53+11:00, 112554 force-push:** asked "Should the engineer force-push `feat/112554-board-redraw` with lease?", the human said "Y"
- **2026-12-23 about 12:52+11:00, 074312 unpaused:** 12:42: "did we have an item about showing the thinking ... that would fit nicely into the new transcript design ... you click on the working thing and it shows us all of the thinking in real time"; asked "Should I lift 074312's pause and send its design back to be fitted into the new transcript design?", the human said "Y"
- **2026-12-23 12:58+11:00, 015654 immediate:** asked "Should I make 015654 immediate?" (porting the 190029 lock workaround to misk's installed queue code, then test, release and install), the human said "Y"
- **2026-12-23 13:01+11:00, transcript fidelity at top (020349):** 12:59: the shipped transcript (113518, macs v1.324.3) "doesn't really look very much like the design mock-ups" (colours, outlines, spacing, the I-beam cursor, failures tinted rather than the red X alone); told an item would compare the app with the mockup and fix every gap, the human said "Yeah, cool. Thank you. Top priority."
  - 13:04: one Opus reviewer per mockup section, merged results, coding in parallel, one bundled round of build and test
  - 13:06: asked "Should I make 020349 immediate?", the human: "No, leave it at top for now please. Let's get all the stuff that's in flight done and released. And then take it from there."
- **2026-12-23 13:13+11:00, miha v3.112.0 installed past the coverage floor:** told it carries 093434, 175628, 175819 and 150222, coverage is 94.37% against the 95% floor (94.36% already at v3.110.0, so not this release's doing), and every active agent goes cold once; asked "Should I install miha v3.112.0 now?", the human said "Y"
- **2026-12-23 15:15+11:00, misk v1.93.79 installed past the coverage floor:** told it carries the lock fix (015654), 120538, 142346 and 171928/023715, the full outside suite failed only on 3 known tests and 1 order-dependent one, coverage is 99% against the 100% floor (misses in files the items didn't touch), and no agent restarts; asked "Install misk v1.93.79 now?", the human said "Y"
- **2026-12-23 15:55+11:00, 020349 waits for the immediate items to switch over:** told its analysis (7 file-disjoint coding packages) and design had passed, asked "Make 020349 immediate, so coding starts now?", the human said "Not quite yet, let's get everything that's in progress built and out there and switched over. In progress meaning immediate priority. But not 020349 yet."
- **2026-12-23 17:40+11:00, the switch-over done items closed:** told 106 items were at switch-over done (36 immediate, 70 top), all live after the 17:20 FXMacroscope restart, with parents whose parts are open kept open; asked "Have coord-release close all the switch-over done items now?", the human said "Yes, and also remember to archive any design documents, agents, etc. that we can archive."
- **2026-12-23 18:28+11:00, whatever blocks an immediate item is immediate too:** on 080728's hung test blocking 080246, the human said "I would think that the thing blocking 080246 should be immediate, right? If 080246 is itself immediate", then "I feel like that should be a general rule"; asked "Should I make "whatever blocks an immediate item is immediate too" a standing rule, as above?" (a part, an item it waits on, or a fix found along the way becomes immediate at once, with no ask; back to its old priority if still open when the immediate item ends; in every agent's instructions now, the board doing it itself later; setting an item immediate in the first place stays his), the human said "Y"
- **2026-12-23 19:16+11:00, the macs probe skips its sandbox-only tests:** asked whether the batched-build probe may leave out the macs tests that can't pass sandboxed (Launch Services file and link tests, cold-start and load-timing tests), with each item's host test run still running them, the human said "Y and add a high prio bli to see if we can make them work inside the sandbox" (filed as 082012)
- **2026-12-23 19:56+11:00, finish the immediate items first:** asked "Make 020349 immediate?", the human said "No I want to get everything done and locked in before we start on anything new. Get all immediate things done ASAP."
- **2026-12-23 20:00+11:00, code and review-code open for top:** the human said "Drop code and review code thresholds to top and above, and make sure all the new transcript stuff is top prio"; asked which transcript items, he said "074312 = top, the others how they are" (020349 was already top)
- **2026-12-23 20:09+11:00, the composer item is top too:** told what the composer and link-policy items are, the human said "104258 = top, others leave how they are" (its parts 175624 to 175627 with it; 113055 stays medium)
- **2026-12-23 20:39+11:00, analyse and review-analysis open for high:** the human said "You can drop the understand micro stages to high and above"; at 20:41: "Also the design micro stages" (design, review-design and review-arch open for high)
- **2026-12-23 21:20 and 21:22+11:00, the ways of working move out, by his plan (094500, high):** "I'd prefer just to stop everything and then have you and fellow agents in the FX agents wow microspace kind of move everything into the FX agents wow microspace ... fix up all the other repos. I would prefer not to use symbolic links, I'd rather use an installed version if possible. Ideally homebrew install would do the install"; step two makes it its own macrospace, `fx-agentic`, a peer of `fx-agents`, with fx-agents-wow becoming `fx-agentic-swe`; then "let the stuff that's in progress at the moment the immediate items, let those go through. In parallel, yes, rework the plan. But do not start executing the plan until I say so"
- **2026-12-23 22:57+11:00, progress bars on builds and tests now, a better version as a medium item:** "let's get the agents to use our existing progress bar facility to track whatever progress they can. And like let's just do that immediately. Like I don't think we need a backlog item for that, just just do it. And then let's make a medium priority item for a you know, your suggestion regarding a better version of that"; the agents `set-progress` from claim to free; the better version, where the queue reads each run's own progress, is the medium item (20261223115743)
- **2026-12-23 22:59+11:00, the ways of working are assembled alongside, then switched over once (094500):** "assemble the new ways of working macro space and microspace and leave all the existing stuff how it is and then do a switch over once we've got it all assembled rather than kind of doing those two things in parallel"; this replaces the two moves (first into fx-agents-wow, then to fx-agentic) in the retooling plan
- **2026-12-24 01:37+11:00, analysis and design open for low and above; a large analyst sets the no-priority items' priorities, never immediate:** "drop the threshold for the understand and design macro stages to low and above and allocate a large analyst to decide priorities for all the 'no priority' items, but don't let it assign immediate to any"; the entrances of analyse, review-analysis, design, review-design and review-arch are low; the analyst sets each priority on his word for this batch
- **2026-12-24 02:09+11:00, make open for top and above, build release for immediate only:** "set the build release micro state threshold to immediate only"; "set all the make micro stages to top and above" (code, review code, build for testing, test and review test; human review stays off)
- **2026-12-24 03:40+11:00, understand and design stages limited to 5 each:** "y" to "Set a limit of 5 on each understand and design stage?"; load had reached 295 with arch at about 99 agents, most started after the 01:37 drop to low, and board fill failed every pass from 02:28
- **2026-12-24 07:31+11:00, build queue limit 1 for a quiet window:** "ok" to "Should I drop the build limit to 1 until those two window runs are done?"; 094504 (immediate) and 175814 need load under about 30 for their window tests; back to 8 after them
- **2026-12-24 07:58+11:00, build queue limit 2:** raised from 1 by Flow Lead, since 094504's claim is size 2 and a limit of 1 could never grant it
- **2026-12-24 08:05+11:00, 121304 immediate:** "Make it immediate", after "what is 121304"
- **2026-12-24 08:13+11:00, immediate items only, 4 build slots:** "concentrate on getting the white items done", then "yes" to "Should I give build slots to immediate items only, 4 at a time, until they're done?"
  - build queue limit 4
  - code, review-code, build-test, test and review-test open for immediate only (were top and above)
  - the 175814 and 175632 window tests wait until the immediate items are done
  - back to top and above, and limit 8, only on the human's word
- **2026-12-24 10:13+11:00, FXMacroscope restart:** "yes"
- **2026-12-24 10:39+11:00, no heads-up before a harness approval:** "no need to give me a heads up on approvals", except macOS prompts such as privacy permissions or the Keychain, which still wait for his "ready"
- **2026-12-24 10:48+11:00, 094500's plan redone by its designer:** "Definitely get the designer to redo the plan please"
- **2026-12-24 10:50 and 10:52+11:00, the closes:** yes to closing the items at switch-over; coord-release closed them
- **2026-12-24 11:08+11:00, Claude account to anthropic1:** "Y"
- **2026-12-24 11:58+11:00, 201605 to 201609 at top:** "Top"
- **2026-12-24 12:58 and 12:59+11:00, limits of 5:** "Can you set limits of five for code and review code please? and also review test", then "Also for publish and install please"; thresholds unchanged
- **2026-12-24 13:06+11:00, testers work through every line:** "Y" to testers working through every line of the item's Test line and every checklist it names, each pass or fail with its evidence, never a pass with a line unchecked; his question (13:05): "shouldn't it be going through quite a detailed checklist of things to test?"; 020349's tester had judged 2 of 5 sections; Tech Lead put it in the tester and test-reviewer roles (06c91bac8)
- **2026-12-24 14:17+11:00, 020349 skips its full rerun after a rebase:** "Y" to releasing after a clean build plus QuitAfterWaitTests, since v1.327.1 brought only test scripts, that one test, a doc and the version, with no file overlapping 020349; asked after "Far out, is a whole new run really needed?" (14:16)
- **2026-12-24 14:17+11:00, limited test runs when proven sufficient:** "only do a full run if we can prove it's needed ... we should definitely consider limited test runs if we can prove that they're sufficient"
  - a rerun covers what the change since the last pass could affect, with the proof in the report (changed files, their overlap, the tests that cover them); the test reviewer judges it
  - a full run only when it's shown to be needed, or the limit can't be shown
  - sent to Tech Lead for the macrospace "Test before release" rule and the tester and test-reviewer roles
- **2026-12-24 14:24 and 14:26+11:00, the macro stages become Understand, Solve, Create, Release:** "Can we rename the macro stages to understand, solve, create and release, please, instead of understand, design, make and release"; "Y" to renaming coord-design and coord-make to coord-solve and coord-create as well; filed as 032637
- **2026-12-24 14:26+11:00, a large analyst proposes priorities for the unprioritised items:** "set ... a large analyst going on the items that have no priority to assign them a priority ... Just don't assign any of them immediate"
- **2026-12-24 14:30+11:00, code onward stays immediate-only:** "N" to opening code through build-release to top and above while 020349 finishes
- **2026-12-24 14:50+11:00, every stage immediate only:** "can you set the threshold for all microstages to be immediate only, please?"
- **2026-12-24 14:55 and 15:00+11:00, a one-off skip of the board's housekeeping, then items as normal:**
  - 14:55: "just comment it out of the script right now without without raising a backlog item. Settle the thresholds then comment it back in again"; done, then restored
  - 15:00: "That was just a one time thing for turning off this stuff in the script. Absolutely back to normal, file items for everything please"; 035452 reopened
- **2026-12-24 15:05+11:00, 040135 then 094500, nothing else:** "once 040135 ... has gone through then please kick off the immediate priority one about moving ways of working to its own macrospace"; 094500 set immediate, held until then
- **2026-12-24 15:09+11:00, only the minimum blocker becomes immediate:** "only the minimum needed to unblock ... Anything else other than what is needed to unblock it has to go to a lower priority and a separate ticket"
- **2026-12-24 17:22 and 17:23+11:00, 094500 step 1 closed, step 2 starts:** Y to closing step 1's parts (050101 to 050106) and the queued-commits fix's parts (045304, 045305); then Y to starting step 2 at once, still immediate and the only work
- **2026-12-24 18:21+11:00, Flow Lead decides the move's installs:** Y to installing misk v1.93.82 (070742, the board's wake fix), then "if you're simply proceeding with the plan and doing the install is the logical next step on the plan, and you can't think of any problems with it, then for the purposes of this move to the new ways of working, carving it out, migrating to it and everything, I authorise you to make that decision yourself for each install"
- **2026-12-24 18:28+11:00, the step 4 parts paused:** Y to pausing 063609 to 063613, 064216 and 064427 until the switch-over, since the board kept waking an arch publisher for each about every 10 minutes
- **2026-12-18 10:06+08:00, items, tasks and clusters (003959):** asked whether every child is a task: "mainly no"
  - **an item** has value on its own
  - **a task** has none alone: it is part of one item, done with that item's other tasks
  - **a cluster** groups items, related or not, that make sense to code, test and build together; a hand-filed group of valuable items is a cluster, not a parent of tasks
  - **his 2026-12-11 clusters idea stays;** see "Items" and "5. Work items"
