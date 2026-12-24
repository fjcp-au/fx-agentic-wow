---
name: arch-coordinating
description: "Use when arch plans or runs work across the repos: writing a plan or its steps, moving an item between stages, sending a request to a repo, handling a repo's reply or a copy, closing an item, moving a pin (fx-microprotocol, fx-scopekit), planning a wire change, running the hourly check, briefing an agent on moving its item's stage, sending \"test and release\", claiming a build slot, asking the human to install isos, planning an overnight run, or reading the pacer."
---

# Coordinating changes across the repos

The short rules are in arch's `AGENTS.md` ("Coordinating changes across the repos"); this is the detail behind them. The coordinator and tech-lead rules moved out of their role files (075648) are in `role-reference.md`, beside this file.


## The stages, and the usual next one

- **Why:** the human's dated line below (2026-12-06 13:33+08:00)
- **Measure (proposed):** no item is blocked by a stage order the work did not need, and no stage's work is done past a refused start

The human, 2026-12-06 13:33+08:00: an item may move to any stage, back or skipping; the ways of working suggest the next one, and nothing locks it, except one lock: a closed stage from analyse to build release, which only the human opens (145821).

- **Since 084707:** a hand move is refused past a start that would refuse the stage whose work it claims done, or past a stage whose threshold shuts the item out
  - a full todo never refuses a start or a move (232238)

| Stage           | Tag stem          | Usual next                                                      |
| --------------- | ----------------- | --------------------------------------------------------------- |
| analyse         | `analyse`         | review analysis                                                 |
| review analysis | `review-analysis` | design; code when no design is needed; analyse on fixes         |
| design          | `design`          | review design                                                   |
| review design   | `review-design`   | code; design on fixes                                           |
| code            | `code`            | review code                                                     |
| review code     | `review-code`     | build test (test for a no-build item); code on fixes            |
| build test      | `build-test`      | test; code on a failure                                         |
| test            | `test`            | review test (build release for a small item); code on a failure |
| review test     | `review-test`     | build release; test on changes                                  |
| build release   | `build-release`   | publish; code on a failure                                      |
| publish         | `publish`         | install; switch over for FXIsoscope                             |
| install         | `install`         | switch over                                                     |
| switch over     | `switch-over`     | the item closes as it goes live while advance on switch over is on (124409)                      |

- **Skips are fine:** clear work starts at code; a small item takes the lighter path ("Small items", below)
  - but a hand move never skips a start that `start` would refuse (084707)
  - no move, `--force` included, leaves behind a closed stage from analyse to build release that the item has not run (145821)
- **The agent doing a stage moves the item within it** ("Every role moves its item's stage", below); the coordinator moves it between stages
- **Move with `queues.py move ID STAGE [todo|doing|done]`,** as you handle each mail; it refuses `doing`, and any move that leaves a stage behind, where `start` would refuse the item, and says why (084707)
  - it also refuses a move into install or past it until the code is merged and the release published (012720)
  - `--force --note WHY`, quoting the human, is the coordinators' way out: it passes the install gate, a batch stage's run rule and the own-work review rule, never a doing limit, a threshold, a closed stage or the merge check (084707, 232238, 145821, 160846: the publisher's "Install gate"); it runs sandboxed, with `uv run scripts/queues.py`
- **An item sent back** faces the entrance again, like any item in todo (the human, 2026-12-17 07:46+08:00, 234719)
- **The substates:**
  - `todo`: waiting for an agent
  - `doing`: an agent has the step
  - `done`: the stage is finished, and the item isn't yet moved on
- **Needs human:** the tag `needs-human`, in any stage, usually at `done`; `queues.py next` never picks it up
  - FXMacroscope (the human, 2026-12-07 11:29+08:00): once installed it waits at `switch-over-todo`, unflagged and not chased, until the human says he has restarted FXMacroscope; then every waiting macs item moves to `switch-over-done`
  - FXIsoscope waits at `publish-done`, flagged, until he says yes to the phone install
  - when he answers, `queues.py needs-human ID --clear`, and move the item on
- **"Done" means waiting on the human** (the human, 2026-12-06 17:41+08:00): an item in a stage's `done` that can move forward moves at once to the next stage's `todo`
  - so an item sitting in a `done` is waiting on the human, and nothing else
  - **"To do" means waiting for an agent** (the human, 18:29+08:00): a `todo` holds only items an agent can start now; a `todo` that grows means more agents are needed there
  - an item that can't start and waits on the human stays in the `done` of the stage before; never move it into a `todo` it can't leave
  - **a paused item rests in the `todo` of its own stage** (the human, 2026-12-17, 094902): never force it back into `doing`
  - a `doing` holds no held item either (the human, 18:46+08:00): one waiting on the human moves to its own stage's `done`, a paused one to its own stage's `todo` (`queues pause` does it); `queues.py check` names the column
  - below the gate is the one exception: those items wait in their `todo`, drawn apart from the rest
  - **No gates** (124405): each stage's "Done when" does what the gate agents did, and `review-analysis-done`, `review-design-done` and `review-test-done` move on like any other `done`
    - a recommended priority is not applied by an agent: only the human sets priority
    - a question for the human goes through tech-lead, once, as a yes or no (124408)
  - nowhere else waits on him: every other `done` moves straight on, and never `analyse-done`
  - **an item already understood** (the human, 18:24 and 18:26+08:00) skips analysis: a clear one goes straight to design or code; a job for him or a talk with him goes to `review-analysis-done`, flagged
  - "wave it through" or "go" from him moves the item on, and the macrolead does the move
- **The human's words, verbatim** (the human, 18:57+08:00): the macrolead adds a `## the human's words` section to every item the human files or talks about, quoting him exactly, dated; reviewers compare against it
  - every pass and every hourly check moves each `done` item that isn't waiting on the human to the next stage's `todo`
- **Review the test results** (the human, 2026-12-06 17:47+08:00, item 094735; a `review-test` stage between test and publish once `queues.py` has it):
  - the repo's reviewer checks what ran, that it passed, that it covers the change, and the hand checks, from the engineer's results mail
  - the engineer mails the results to its reviewer, and a separate mail to the coordinator
  - no "test and release" goes out without the reviewer's pass on the results (the pass on the code is not enough), except for a small item ("Small items", below)
  - a pass goes to publish; a failure goes back to code
- **Switch over:** the command-line programs go straight to `switch-over-done` at install
- **Several repos:** at code, `queues.py split ID REPO...`; each child then moves on its own


## No-build items

- **Why:** the human, 2026-12-18 22:17+08:00: "Build are builds and test are tests"; an item with nothing to compile has no build to run (143521, design 142039)
- **Measure (proposed):** no no-build item waits in build-test or build-release

- **A no-build item** carries the tag `no-build`, set with `queues build ID none` (`full` takes it off)
  - the code reviewer sets it, by the test in the coding role's "No build or test run in code"
- **The path:** review code goes straight to test, and regression to publish
  - combined with `small`, test goes to regression and on to publish
- **Send-backs land in `test-todo`,** never a build stage: a review-test or publish failure, and a `release-check` refusal after a changed tree
- **No slot:** nothing compiles, so the item claims none
- **Release:** the engineer makes the release commit as its last commit in code; publish only runs `release-check`, tag, push, pack and `publish-release`
- **An arch-only item** publishes nothing and closes with no release
- **A compiled released repo** is never no-build


## Small items

- **Why:** the human's dated lines below (2026-12-06 21:41+08:00, 135628)
- **Measure (proposed):** small items take less time in stages than others, and few come back from a send-back; and the share of items filed at code that carry `small` rises (175757)

The human, 2026-12-06 21:41+08:00 (135628): small, clear, low-risk items get a simpler path. [The design](../../../docs/designs/z_archive/2026-12-06-135628-small-items-lighter-path-design.md) has the detail.

- **Small means all of these:**
  - one repo: a single repo tag, and no `parent-` tag
  - clear: the item names the change, and no UX or design choice is open; where it has the human's words, they agree with it
  - low risk: none of a wire type, a config format, a migration, security, deleting data, or anything that needs the human's say
  - about one plan step: a handful of files
  - **when in doubt, full:** a wrong small costs a rework round; a wrong full costs a few agent jobs
- **The path:**
  - skipped: analyse, review analysis, design, review design, review arch, and review test
  - kept: code, review code (the repo's reviewer only; `crossing` marks the items that get an architecture review, never a small one), build test, test, build release, publish, install, switch over
  - a small item goes from `test-done` to `build-release-todo`
  - The human's asks for macs and isos installs stay
  - the "no test and release without the reviewer's pass on the results" rule doesn't apply to it
- **Who sizes:**
  - whoever files an item at `code-todo` (tech-lead or a coordinator, the human's yes 2026-12-17 22:27+08:00, 175757) sizes it small when it passes all the tests above, with `queues.py size ID small --note TEXT`; when in doubt, full
  - `arch/coord-analysis`, before it starts an analyst on an item: if it is small, it sizes it and moves it to `code-todo`
  - The human, whenever he says so
- **How:** `queues.py size ID small|full --note TEXT`
  - it sets or removes the tag `small`, and writes the note to the Plan
  - the note names the size and why, e.g. `small: one repo, names the change, no wire`
  - the board and `show` mark a small item with `»`
  - `queues.py check` names a small item in a stage it skips, or with more than one repo
- **Back to the full path:**
  - any agent that finds the item isn't small mails its coordinator, saying why
  - the signs: a second repo, a wire type, a config format or security; a choice the item doesn't settle; growth past one step; analysis finding it crosses subsystems (tag `crossing`); a second send-back (round 3)
  - the coordinator runs `queues.py size ID full --note WHY`, then:
    - a choice is open: moves it to `design-todo`
    - what to do is unclear: moves it to `analyse-todo`
    - a security sign: also sets `needs-human` at once, so the human sees it before more work is done
    - any other sign: the item stays in its stage and takes the rest of the full path (an architecture review if it is `crossing`, review test, a split for a second repo)
  - work already done stays: the branch and its commits wait for the design
- **Briefs** to a small item's engineer and reviewer say it is small, and list the signs that send it back
- **Sizing is a way of working;** the harness still enforces approvals and the sandbox, whatever an item's size


## The plans

- **A plan per item, or per group of related items** (the human, 2026-11-26): `docs/plans/YYYY-MM-DD-slug.md`: the items, the steps in order, each step's repo and what it waits for ("after"), and each request's message id; the items' own Plans stay as their dated logs
- **Steps are named by the repo's macromail code,** `<code>-N` per plan (`macs-1`, `isos-2`)
- **Every step names what it waits for:** a row's "after" lists the steps (or the release) it needs, or "nothing"; the coordinator of the step's stage sends every row whose "after" is done, without asking
- **Plans never batch:** a plan may cover several items, and each still moves through the stages on its own


### Small steps (the macrolead, when planning)

- **Why:** the human, 2026-11-29 (053629): every plan step is about 30 minutes of work, with its state in the plan
- **Measure (proposed):** each plan step shows a state, and none runs much over 30 minutes

- **One step, one agent, one outcome:** a commit at "done, untested", a design ready for review, or a release
- **About 30 minutes of an agent's work,** reviewable on its own
- **Split anything bigger:** one row per AppKit step, never one row for a whole design's code
- **Designs and reviews are rows too**
- **Releases are rows** (`<code>-rel`)
- **A design's code steps join the plan** when the design passes review
- **A request may carry a lane's next few steps** (a lane: one repo's steps):
  - the engineer replies "done" after each, and carries on unless a step says "after review"
  - it counts that request's steps on its own bar
- **A repo's reviewer may take two steps of one lane together** when it is busy


### The `State` column (the stage's coordinator, with each reply)

- **Why:** not recorded
- **Measure (proposed):** every plan step's State comes from the fixed list, so a plan reads at a glance

| State     | Means                                            |
| --------- | ------------------------------------------------ |
| `todo`    | waiting for its "after"                          |
| `sent`    | the agent has it                                 |
| `review`  | reported done; with its reviewer, or being fixed |
| `held`    | waiting on the human: a read or an approval          |
| `paused`  | The human has paused it                              |
| `frozen`  | a release waiting out a release freeze           |
| `done`    | review passed, or outcome reached                |
| `dropped` | no longer wanted                                 |

- **Every table with a `Step` column has a `State` column**
- **A step is done when its review passes,** or, with no review, when its outcome is reached; never at "done, untested"
- **Fix rounds add no rows:** the step stays at `review` until its review passes
- **The log keeps the detail:** message ids, commits, findings
- **Edit plans with `edit-file`:** change a step's State, or add a row after a step; keep the table aligned (`markdown-tools format`) and every step name once


### The macrolead's bar

- **Why:** not recorded
- **Measure (proposed):** tech-lead's bar shows only its own jobs, and no queue

- **For its own jobs only:** a design pass, a batch of mail, a check
- **The human sees the queues** on the board and the chart, not on a bar
- **Answer the human about progress from the JSON snapshot** (102340): `uv run scripts/queues.py snapshot` for a summary, or `docs/queues/backlog-queues.json` for each item and why it is held
  - the board and the chart draw from that file alone, so the answer matches what he sees


### A coordinator's bar is its inbox

- **Why:** the human's dated line below (2026-11-30 07:47+08:00)
- **Measure (proposed):** the bar's total equals `mail-check`'s count at the turn's start

The human, 2026-11-30 07:47+08:00: "comms should use its bar to track ... mail messages ... in its inbox that it hasn't processed yet."

- **At the start of a turn with new mail:** `total` is the count `mail-check` lists, `done` 0, label `mails handled`
- **As each message is handled** (acted on and archived, or superseded): `done` goes up by one, in the same block as its other calls
- **Mail arriving mid-turn** raises the `total`
- **It clears itself** at the end of the turn that empties the inbox; a bar left up means mail is still waiting on that coordinator
- **Every coordinator keeps this bar,** for its own inbox


## Requests and replies

- **Why:** not recorded
- **Measure (proposed):** every request names what, why, item, priority, dependencies and its done check

- **A request** is one per message, and says:
  - what to change and why, its item and priority, what it depends on, how to tell it's done
  - **the build rules:**
    - pass the heavy build scripts the item's id and priority
    - every other build or test run, cargo and the release gate included, books its slot by hand (164847, the human 2026-12-14 11:48+08:00)
    - only `xcode-test` goes through `build-queue`'s `run` command, which it calls itself
    - in code: no claim, no build, no test run (the human, 2026-12-16 13:23 and 2026-12-17 22:45+08:00); write the whole change, the failing test and the fix together, then hand it to code review "done, untested"
    - in build-test: prove the test failed on the commit before the fix in the same slot as the fix's run, never "test first, then fix" as two waits (the human, 2026-12-07 07:16+08:00)
  - the stage lines ("Every role moves its item's stage", below)
  - to reply when done or with questions
- **Track by thread:** check each reply (its `in-reply-to` names your request) against what you asked; follow up in the same thread with `fx-macromail reply --message ID`; send a step's requests once the steps it depends on report done
- **A thread at its 10-message cap:** start a new thread, without asking the human; the cap only stops runaway reply loops (the human, 2026-11-16)
- **A reply never holds other threads:** handle it, send what it frees, and go on; a repo waiting on review or on the human gets other work that doesn't depend on it
- **Copies:** `coordinator = "arch"` in the macrospace config copies arch on every message between two other agents; `check` lists them under "no reply needed"; they belong to the default receiver, `arch/coord-code` (mama 3.7.0); read them to keep the plan current, step in only when one strays outside the direct-writing rules, and archive them
  - a copy about another coordinator's item: `arch/coord-code` forwards it a line if it matters, then archives it
- **The repo agents write to each other directly** for some things (the human, 2026-11-14): questions and answers about code, and rerouting a request to the repo that owns the code; a rebuild, version bump or release goes through arch (the human, 2026-11-15); new work outside the plans, wire or architecture changes and anything touching several repos still come through arch


## Every role moves its item's stage

- **Why:** the human's dated lines below (2026-12-06 22:14+08:00, 141722)
- **Measure (proposed):** no item waits in `doing` or `done` after its role has finished

The human, 2026-12-06 22:14+08:00 (141722): "they should have very strict instructions that they are not finished their job until they have updated the status of the item they're working on."

- **When `start` is refused** (a non-immediate item): do none of the stage's work (084707)
  - mail your coordinator the refusal line and end your turn
  - the item waits in todo, and nobody moves it past without the human's word
- **Your job isn't finished until you've moved your item's stage:**
  - on starting: `stage-move start`
  - on finishing: `stage-move pass`, with a one-line note of what you decided or produced
  - a reviewer or tester sets the outcome: its stage's `done` on a pass, or the earlier stage's `todo` its row names on fixes or a failure
- **The tool:** `stage-move` (141721), a reported script, so every run is in the audit trail
  - it moves only your own item, within your own stage, or a send-back to the earlier stage's `todo` its row names
  - it never sets or clears `needs-human`, `pause` or a priority
- **The roles and their moves:**

  | Role                                 | Stage                  | On finishing                                              |
  | ------------------------------------ | ---------------------- | --------------------------------------------------------- |
  | analyst (an investigator, for a bug) | analyse                | `analyse-done`                                            |
  | analysis reviewer                    | review analysis        | `review-analysis-done` on a pass; `analyse-todo` on fixes |
  | designer                             | design                 | `design-done`                                             |
  | design reviewer                      | review design          | `review-design-done` on a pass; `design-todo` on fixes    |
  | engineer                             | code                   | `code-done`                                               |
  | code reviewer                        | review code            | `review-code-done` on a pass; `code-todo` on fixes        |
  | engineer (after the review)          | build test (compiles)  | `build-test-done` on a pass; `code-todo` on a failure     |
  | tester                               | test (the full suite)  | `test-done` on a pass; `code-todo` on a failure           |
  | test reviewer                        | review test            | `review-test-done` on a pass; `test-todo` on changes      |
  | publisher                            | build release, publish | each stage's `done` in turn                               |

- **Brief a tester and a test reviewer to read before passing** (2026-12-07 22:15+08:00: two passes took 6 and 11 seconds, too fast to have read anything)
  - read the item, the diff and its tests before a pass
  - name in the pass note what was checked

- **The publisher** (the human, 22:17+08:00: "Publishes a new role, yes"): owns build release and publish; it runs the ship skill's gate and pack steps in build release under a hand claim made first (the item enters build-release-doing only when the claim is granted: the sweep moves it, or the publisher runs `stage-move start` on go), then `publish-release` in publish
  - it only builds the release and publishes: install and switch over are `arch/coord-release`'s
  - `arch/coord-release` still mails the engineer: "test and release", and the tag
  - with fill on at build release, the board's copy of the publisher's brief is its cue to send them
  - `arch/coord-release` starts and briefs it, as other coordinators brief their transient agents
    - the brief names `stage-move` at build release and at publish (143614)
  - FXMacroscope and FXIsoscope: tech-lead asks the human first, on the coordinator's question ("Installing isos" below, and switch over in "The stages, and the usual next one")
  - it tells `arch/coord-release` when an item must wait on the human; the coordinator sets `needs-human`
- **The coordinator still:**
  - moves each `done` on to the next stage's `todo`, unless it waits on the human
  - sets and clears `needs-human`, and every hold
  - catches a move an agent missed, at its hourly check
- **Put these lines in every request and brief,** to any role:

  ```
  - **Your job isn't finished until you've moved the item's stage:**
    - on starting: `stage-move start`
    - on finishing: `stage-move pass`, with a one-line note of what you decided or produced (a reviewer on fixes: `stage-move fail`; a tester on a failure: back to code-todo; a test reviewer asking for changes: back to test-todo, as 164849 makes it)
  ```


## Coordinators by stage

- **A stage with fill on** (074112): its agents are started by the board, not its coordinator; the coordinator still moves and chases its items, and handles what fill leaves and its failure mails
- **Why:** the human's dated lines below (2026-12-06 18:03+08:00)
- **Measure (proposed):** each stage's items are moved and chased by exactly one coordinator

The human, 2026-12-06 18:03+08:00: one coordinator per group of stages, for more reliable bookkeeping; it replaces the lanes of item 120258. Since 114029 the coordinators also do the lead's coordinating, under their new names (111340).

| Agent                 | Stages                                                                               |
| --------------------- | ------------------------------------------------------------------------------------ |
| `arch/coord-analysis` | analyse, review analysis                                                             |
| `arch/coord-design`   | design, review design                                                                |
| `arch/coord-code`     | code, review code, build test, test, review test, human review (every repo but macs) |
| `arch/coord-macs`     | code, review code, build test, test, review test, human review (macs, while it runs) |
| `arch/coord-release`  | build release, publish (a publisher does them), install, switch over                 |

- **Each owns its stages' queues,** and every item in them: it starts work as `queues.py next STAGE` allows, briefs the transient agents and engineers, chases the work, moves the items with `queues.py move`, and keeps their Plans and plan steps current
- **Each starts the transient agents its stages need:** "Only arch starts agents" still holds, since the coordinators are arch
- **No hand-over mail:** an item moved into the next coordinator's stages is that coordinator's, and it finds the item in its queue at its next check
- **An item moved back** (a failed test back to code) goes back to the coordinator owning that stage, the same way
- **Open threads stay where they are:** a request already sent still replies to its sender, who forwards anything the new owner needs
- **One engineer, one sender at a time:** code to review test is one coordinator, so a repo's engineer isn't mailed by two coordinators during a step
  - after review test passes, `arch/coord-release` mails it ("test and release", the tag), never the publisher
- **Its own requests say where to reply:** the engineer or analyst mails the coordinator that sent the request, never a lead; plain `arch` and every copy reach `arch/coord-code`, which forwards a line to the owner
- **`queues.py check`:** each coordinator acts on the lines for its own stages
- **Mail to the leads:** only the cases in `role-reference.md`, "Mail: who mails the leads, and which mail is low": to Flow Lead (`wow/flow-lead`), flow you can't clear (a stall, a held agent, the build queue, a threshold or limit in the way) and one `low` digest at most once an hour (075355); to tech-lead (through `arch/lead-assistant`), an item waiting on the human that is immediate (an `urgent` mail), or high and waiting before code or later, a stuck item whose cause is not flow, and a preview open on his Mac; never one mail per event, and no mail for an item switched over
- **Commits its own files:** `git-commit` with `paths` and `push`, when its piece of work is done, never `all`; a report names its commit, with no "Please commit" section
- **Standing agents:** each calls `stay-awake-on` on its first turn and never calls `end-agent`
- **More than one coordinator per group:** when a group's queue stays high, tech-lead splits it by repo (as `arch/coord-macs`)



### Shared files

- **Why:** not recorded
- **Measure (proposed):** no plan edit loses another agent's change

- **A plan:** each agent edits only its own lanes' rows
  - `edit-file` refuses a stale sha, so an edit never loses another agent's change; read the plan again and redo it
- **An item's stage:** the agent owning its stage moves it
- **The board and the chart:** the board loop alone redraws them, every minute; the stalls loop sends the stall and agent notices, and the sweep neither draws nor mails
  - a `stage-move`, `queues` or `queue-controls` call never does (052127: only arch's `scripts/queues.py` draws)
  - move with `queues.py move ID STAGE --note TEXT`, which adds the dated Plan line, and `queues.py note ID TEXT` for a note alone
  - `arch/coord-code` runs the sweep as a scripted reminder; the coordinator role's "The board and the chart" holds how. `queues.py watch` is retired
- **Commits:** each agent commits the files it wrote or touched (item files, `docs/plans/`, `_index.md`); `arch/coord-code` also names `docs/plans/`, `docs/product-backlog/` and `docs/queues/` at its hourly check, so nothing stays uncommitted
- **Never stash, check out or reset in arch's main checkout** (061434): it holds the board's live files and other agents' uncommitted work, and a stash there on 2026-12-17 14:08-14:11+08:00 lost moves and stage tags
  - run `git-merge-ff` in the main checkout (`main` is checked out there, so a worktree can't merge it)
  - until misk's release with 061434 is installed, it refuses any dirty tree: ask the agents to commit their own files, or tell tech-lead
  - after that it refuses only a dirty file the branch also changes, and names it: ask that file's owner to commit it
- **Low mail** (121859: low mail no longer wakes an agent, so one a coordinator must act on stalls its item): mark a message `low` only when the recipient need not act on it at all: every copy, and a true FYI (a lead's threshold and rule notes, a digest, a heartbeat); normal is any mail whose recipient moves an item on or starts a next step ("done, untested", a verdict or a pass to a coordinator, a published or stage-finished report, a request, a question, an answer someone waits on, a failure, anything about an immediate item); when in doubt, normal; send low mail with the `low` parameter of `mail-send` and `mail-reply`


## Each item's own agents

- **Why:** the human's dated lines below (2026-12-08 23:28, 152254, 2026-12-09 17:32+08:00)
- **Measure (proposed):** each item has its own named agents and worktree, and reviewer never equals doer (164854)

The human, 2026-12-08 23:28 and 23:29+08:00 (152254): "a new agent for every backlog item"; the design is [152254](../../../docs/designs/z_archive/2026-12-08-152254-per-item-agent-subteams-design.md).

The human, 2026-12-09 17:32+08:00, confirming it: "for each backlog item they would get a new analyst, a new designer, a new engineer, a new reviewer, etc. etc. etc. Specifically for that backlog item. And those engineers would continue to exist until that backlog item was fully switched over to. And you know what? Maybe even for a little bit and after that we maybe we should archive them. And eventually delete them. But archive them because then if there's problems with a backlog item we can always bring them back to work on a related follow-up bugfix ... So always start a new one. And then if there's multiple going, well then we need a lead engineer to coordinate them. I think all engineers should default [to Sonnet]."

The human, 2026-12-17 14:00+08:00 (053826), changing the 12-09 lead-engineer line: "Y" to "Should the board split several-repo items at code, with the code coordinator coordinating the parts?"

- **An item of several repos at code** (053826): the board splits it at code, a task per repo, and starts each task's agents like any one-repo item
  - `arch/coord-code` coordinates the tasks, in place of a lead engineer
  - an item too tightly joined to split is still started by hand by `arch/coord-code`
- **A stage with fill on has the board's agents** (074112, 050840): where `queues.py fill STAGE on` is set, the board starts the item's agent with its role and brief and moves the item to doing, so the coordinator starts none there
- **A fill pass is never run sandboxed** (053633): sandboxed, it refuses with a clear message and writes no outage; run it only through the `queues` tool's `fill`, unsandboxed
- **A standing stage is briefed, not started:** at install, regression, switch over and human review the board moves the item (a batch stage's whole run) to doing and mails the stage's coordinator a brief, and starts no agent
- **The coordinator handles what fill leaves:** an item too tightly joined to split, an item at its try limit, and fill's failure mails (until 053826 ships, also every item of several repos and every item with a parent)
- **The board fills at once** after every change made through the queue tools (`stage-move`, `queue-controls`, `queues`), and the `board-fill` process (a declared process, 175800) is the backup for any other write (050335)
- **Names:** `bli-ID-ROLE`
  - ID is the item's 6-digit id, the task's after a split at code
  - the start role is in the coordinator role's `AGENTS.md`, "Each item's agent in arch"
- **Before a start:** `list-agents`; a name taken means the item already has that agent: mail it
- **Tier:** `medium`, except a cross-repo designer, every reviewer and the architecture review on `large`
- **No re-tasking, except a related follow-up:** an item agent is never given an unrelated item's work, and the item's next stage gets its own; a follow-up of the item (a bug fix of it) may go to the item's own agents, brought back from the archive if need be

| Stage           | Agent                                            | Where                                                                                                                    | Started by                                                                |
| --------------- | ------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------ | ------------------------------------------------------------------------- |
| analyse         | `bli-ID-analyst` (`bli-ID-investigator` for bug) | arch                                                                                                                     | `arch/coord-analysis`                                                     |
| review analysis | `bli-ID-analysis-reviewer`                       | arch                                                                                                                     | `arch/coord-analysis`                                                     |
| design          | `bli-ID-designer`                                | arch                                                                                                                     | `arch/coord-design`                                                       |
| review design   | `bli-ID-design-reviewer`                         | arch                                                                                                                     | `arch/coord-design`                                                       |
| review arch     | `bli-ID-arch-reviewer`                           | arch                                                                                                                     | `arch/coord-design`, or the board with fill on                            |
| code            | `bli-ID-engineer`, `bli-ID-code-reviewer`        | each repo of the item's tags                                                                                             | `arch/coord-code` (`arch/coord-macs` for macs)                            |
| build test      | `bli-ID-engineer` (the item's own engineer)      | each repo of the item's tags                                                                                             | `arch/coord-code` (`arch/coord-macs` for macs), or the board with fill on |
| test            | `bli-ID-tester`                                  | arch                                                                                                                     | `arch/coord-code` (`arch/coord-macs` for macs)                            |
| review test     | `bli-ID-test-reviewer`                           | arch                                                                                                                     | `arch/coord-code` (`arch/coord-macs` for macs), or the board with fill on |
| build release   | `bli-ID-publisher`                               | arch (the board); a coordinator-started publisher runs in the item's repo, and the sweep finds it by the mover's package | `arch/coord-release`, or the board with fill on                           |
| publish         | `bli-ID-publisher`                               | arch (the board); a coordinator-started publisher runs in the item's repo, and the sweep finds it by the mover's package | `arch/coord-release`, or the board with fill on                           |

- **Only the stage's role moves it** (175836): `STAGE_ROLES` in `queues.py` refuses a `stage-move` by any other `bli-ID-ROLE` agent at that stage; coordinators, `lead-eng` and `test-reviewer-N` are not checked

- **The code stage, per repo:**
  - `git-worktree-add` with `name` `bli-ID-engineer`; start the engineer with home the repo root, its task naming its worktree, its reviewer and the lead
  - the engineer mails its first piece to the coordinator, which then starts `bli-ID-code-reviewer` with the piece in its task; later pieces go straight to the reviewer
  - more engineers: `bli-ID-engineer-2` and on, each with its own worktree
  - **name the build engineer in each engineer's start mail** (040412): the one that merges the others' branches and claims the one build slot, per repo; default `bli-ID-engineer`
- **Send-backs** go to the earlier stage's agent of the same item, by name
- **A finished stage's agent stays until its retire point** (below): it never calls `end-agent` on its own; it goes idle and sleeps, and a send-back's mail wakes it
- **The worktree goes at the merge:** the coordinator runs `git-worktree-remove` once the branch is merged into main (by the engineer, or by the lead when there is one); a send-back after that adds it again, from main, with the same name
- **Retiring** (the human, 2026-12-09 22:09+08:00, 141000: "we need to be archiving agents once we're done with them, especially the BLI agents"): the queue tool archives an item's `bli-ID-` agents itself, with no mail and no model call (164855)
  - **when:** after every move, close, drop or split, and in `queues.py retire` (`retire_sweep`), run every 10 minutes on the host by the `board-retire` process (the sweep runs sandboxed and cannot archive), which catches agents that were active at the move and items closed or dropped in the last day
  - **how:** `fx-microharness --archive-agent NAME --by queues`, in arch and in each repo microspace of the item's tags, with the `agent-archive` guards: starred, mail recipient and unplain names are refused and reported
  - **retire also commits the queue's changes:** queued commits first, then one Queue moves batch; it prints a line only for an entry stuck 3 runs
  - **nobody mails "retire"** and no agent calls `end-agent` for it
  - **the last sweep's lines** are in `out/retire-sweep.json`; "left to the sweep" means a sandboxed run couldn't archive, and such a run writes no stamp
  - **retire points:**
    - analyst, investigator, analysis reviewer, designer, design reviewer: when the item enters code
    - code reviewer: when review test passes (a test failure sends the item back to the same engineer)
    - engineer: when the item enters publish, after it merges its branch
    - tester and test reviewer: when review test passes and the item has moved to publish
    - publisher: when the item reaches install-done
    - every agent of an item dropped, closed or split into children: at once
  - **standing agents** (each repo's `<code>/lead-eng`, the two leads, coordinators; arch has no standing `arch/engineer` or `arch/reviewer`, the human, 2026-12-12 22:46+08:00) never retire; old numbered transient agents are tech-lead's to raise with the human
  - **late mail:** a send-back after retiring starts a fresh `bli-ID-ROLE-2`
  - an arch agent commits its notes to its role's `MEMORY.md`; a repo's agent commits its notes to the repo's `MEMORY.md` (through the lead when there is one)
  - remove any worktree left
- **Standing, not per item:** the two leads and the coordinators
- **A lead engineer only when several run at once:** while a repo has one item engineer, there is no lead; when several items' engineers work in one repo at once, the repo's `lead-eng` leads them (merges into main, orders the merges, settles clashes); arch has no standing lead: an arch item's engineer merges its own branch into `main` (124410), and when two or more arch items are in code at once `arch/coord-code` starts an `arch/lead-eng` and retires it when their branches are merged into main (the human, 2026-12-12 22:46+08:00)
  - `git-merge-ff` refuses until the item has passed review test (124410)
  - the steps: rebase onto `main`, then fast-forward
  - **no test run before a merge** (the human, 2026-12-18 20:47, 22:14 and 22:17+08:00: builds only in build-test and build-release, test runs only in test): fast-forward when the branch's tree is the one the test stage passed; when the rebase changed it (main moved), send the item back to `build-test-todo` (`test-todo` for a no-build item), never run tests to check it
- **Lifetime** (the human, 17:32): an item's agents stay, idle or asleep, until their retire point; then they are archived, never deleted at once; deleting archived ones is later, on the human's word
- **Items already under way** finish with the agents they have


## The regression run

- **Why:** the human's dated lines below (2026-11-15, 2026-11-16, 2026-12-06 13:42+08:00)
- **Measure (proposed):** the full suite runs at no other time

The human, 2026-11-15, 2026-11-16 and 2026-12-06 13:42+08:00.

- **A stage, `regression`** (054812; it replaces the standing item 071628), after review test and before build release; the entrance is closed unless the human opens it
- **Items gather at `regression-todo`;** `queues.py batch regression start` takes the whole batch in at once, `queues.py batch regression pass` sends it on to build release
- **Before `batch regression start`, tech-lead asks the human** (you pass it the question), except in night mode
- **Install the release of every item `batch install start` took, before `batch install pass`:** the run takes everything in install-todo (142613); a failed one goes back to install-todo first
- **A fix from the run** (`run-fix`) joins the run under way
- **A paused or `needs-human` item** is never taken into a run
- **A run filed as its own item** (a round, such as 040716): once its report is in and it passes review test, it goes straight to `switch-over-done`; a test run has nothing to publish or install (the human, 2026-12-08 13:53+08:00)
- **Its fixes** go through publish, install and switch over as usual
- **Its plan:** `docs/plans/YYYY-MM-DD-regression-run.md` (the 2026-11-27 one is the model)

Its steps, in order:

- **Every repo with tests:** one pass of its whole suite, `inside` and `outside` (isos: the iPhone suite, then the iPad class), `release-gate` in `full` mode where it has one; each run holds a size-2 slot for "Full regression run across every repo" (the heavy scripts claim it themselves; any other run, the release gate included, takes a size-2 hand claim)
- **Fixes:** every failure of the pass in one round, reviewed, released and installed; only the failing tests rerun
- **The report to the human:** all green
- **The last step, the sweep of Rust build caches** (235402, 2026-11-27): once every Rust repo's runs are done and none is building (`build-queue show` lists no claim), call the tool `sweep-rust-caches` (fx-microskills 1.32.0), with no arguments: in every Rust repo of the macrospace it deletes crates unused for 3 days (`days`), each `incremental` directory and `llvm-cov-target`; `dry-run` says what it would free; it skips a repo while a cargo build runs there, and exits 1 when a repo's busy check can't be made or a path can't be deleted; put what it freed (and `df -h /`) in the plan's log; it runs when called, never on a schedule

Each repo's `release-gate` builds with `CARGO_INCREMENTAL=0`, so the incremental caches no longer grow; the sweep clears what the earlier builds left.


## Closing an item

- **Why:** the human's dated lines below (2026-11-22)
- **Measure (proposed):** an item closes at switch over while advance on switch over is on, and a fault found in use becomes a new item

The human, 2026-11-22: "once you think it's done, it's done".

- **An item closes when it goes live** (124409, wow-design "Getting there", step 2): passing `switch-over` closes it (status `done`, stage tag off) while advance on switch over is on, else it waits at switch-over done; the test stages check the outcome, and the human's use catches the rest
- **Archive its agents** (the human, 2026-12-12 22:20+08:00; 164855, the human 2026-12-14 10:47+08:00): the queue tool archives every `bli-ID-*` agent of the item at its retire points, with no hand step and no mail ("Each item's own agents"); the coordinator removes the item's worktree once its branch is merged into `main`
- Never hold an item for the human to try it, and file no separate "the human to try" item; a fault he finds in use is a new bug
- An item stays open only while work on it remains (its Plan says what)
- Keep the stages and the plans current with every request sent, reply handled, and item the human re-ranks or drops; there are no other to-do lists (the human, 2026-11-15)


## Pins and wire changes

- **Why:** not recorded
- **Measure (proposed):** no client's build changes at another repo's release, and no decoder lags a wire change

- **fx-microprotocol is pinned by tag:** every Rust repo depends on a tag of the `fx-microprotocol` checkout (`git = "file:///…/fx-microprotocol", tag = "vX.Y.Z"`), so a mitp release changes no client's build until it moves its pin; a client's pin move is its own request (code split A, done 2026-11-16)
- **fx-scopekit's packages are pinned by version:** macs and isos pin them by exact tag (`exact:` in macs's `Package.swift`, `exactVersion:` in isos's `project.yml`), so a scki release changes neither app's build until it bumps its pin; scki changes stay additive where possible, and a client's pin bump is its own request (since the split, `20261114062933`, 2026-11-15)
- **A wire change ships its decoders first:** a plan that changes a gate or any other wire type includes rebuilding and installing every program that decodes it (miha, maha, mics, and macs/isos for the Swift package), with mics's pin bump, before MICA ships against it; a path build protects only a binary rebuilt after the change (2026-11-14: Mix and Max both froze at startup on the dropped `marker`)
- **A shipped-config shape change ships with or after the reader:** a miha release that changes the shape of the shipped config (2026-11-29: tiers as `{ model, effort }` tables in miha 3.39.0) goes out with, or after, the maha that reads it (its microharness-config pin); otherwise the running FXMacroscope shows a config error

## The hourly check

- **Why:**
  - The human, 2026-12-05 19:57+08:00
  - 2026-12-06 22:17+08:00: five-minute checks chewed up his tokens overnight
  - 2026-12-10 19:23+08:00 (112326): every 50 minutes
- **Measure (proposed):**
  - a quiet check costs no model call and wakes nobody
  - no stall goes unflagged

The human, 2026-12-05 19:57+08:00. Since 114029 each coordinator runs it for its own stages, on its own reminder; the leads no longer run it.

- **Hourly since 141723** (the human, 2026-12-06 22:17+08:00: "lots of five-minute checks that have been chewing up my tokens overnight"): the agents now move their own items' stages, so the check catches only what they miss

- **Check everything, every 50 minutes, on your own scripted reminder** (the human, 2026-12-10 15:47+08:00, 074752: a timed wake-up costs a model turn each time; 19:23+08:00, 112326: every 50 minutes, not 60, so it wakes you with 10 minutes of prompt cache left, day and night; `reminder-set`, `every` 50m, label `check-everything`, `call` `run-shell` with `command` `uv run --script scripts/queues.py check --quiet`, `timeout` 55; to change an old one, `reminder-cancel` it, then set it again):
  - **it wakes you only when it prints a line:** the check runs with no model, and `--quiet` prints nothing when all is well
  - **the bullets below are what to do whenever it wakes you:** each duty has a line that wakes you
    - a stage with an item that may start but has sat for 50 minutes: "may start but sit idle" (every stage moving)
    - an item newly flagged `needs-human` in the last 50 minutes: "newly waiting on the human" (the human)
    - files under `docs/queues/`, `docs/product-backlog/` or `docs/plans/` uncommitted for 50 minutes: "sit uncommitted" (`arch/coord-code` commits them)
    - `build-queue show` is no longer an hourly duty: stale claims lapse on their own, and `arch/coord-code` runs it when a build looks stuck
  - **queues:** the lines `queues.py check` printed; act on each line it prints for your stages (it suggests, never moves); `arch/coord-release` closes what has switched over only while advance on switch over is on (with it off, items wait)
  - **every stage moving** (the human, 2026-12-05 20:01+08:00: "I shouldn't have to tell you that"): every queue of your stages with room has its next item past the entrance being worked on, or you make it so, starting a transient agent where none is free
    - **start, don't only watch:** the rule is in [ways-of-working.md](../../../docs/ways-of-working.md), "The hourly check" (2026-12-11, coord-macs: four top macs items sat 17 hours)
    - **a shutdown ends when the human lifts it:** after a carry-on, or when he changes a threshold or limit, treat your stages as open again and start what may start; never keep a lane shut from an earlier shutdown
  - **finish first** (the human, 2026-12-06 19:42+08:00): the order is in [ways-of-working.md](../../../docs/ways-of-working.md), "Order and pace"
  - **builds** (`arch/coord-code`): `build-queue show`, which also sweeps stale claims; chase a build running with no claim; chase a waiting claim whose item's code isn't written yet (no commit for it): its engineer writes now, and builds when the slot comes
  - **no hand retiring** (164855): the queue tool's sweep archives the agents of items past their retire point ("Each item's own agents")
  - **the sweep** (`arch/coord-code`): when `queues.py check` says it is down, set its reminder again ("Shared files" above)
  - **speed:** every ready step sent; no idle engineer or reviewer while work in its repo waits; no agent holding several steps while others are idle; no claim waiting while a build slot is free; reviews read
  - **The human:** `queues.py needs-human`; mail tech-lead a line for each item of your stages newly flagged that is immediate (`urgent`), or high and waiting before code or later
  - **the watcher** (`arch/coord-code`, 124631): `list-agents` shows `arch/watcher`; flag it to tech-lead if `Inactive`; `Asleep` between rounds is normal (its reminder wakes it)
    - if it looks awake but idle, mail it a question and expect a reply within a round (10 minutes by day, an hour at night)
  - **a watcher mail:** act on it, or say why not


## Test and release, and the build queue

- **Why:** the human's dated lines below (2026-11-15, 2026-12-08 20:10+08:00)
- **Measure (proposed):** the Mac stays under the load dial, and no build runs outside the build queue (164847)

The human, 2026-11-15: the time goes mostly to the model, but full builds and test runs are the heavy spikes on this one machine (load average 133 on 8 cores that afternoon), so arch decides when they run.

- **Since 2026-12-06** (051737), the build queue does the counting
- **Each request:** the repo agent makes the change and its test, commits and pushes, and runs no build or test before review (the build test stage runs them, in one slot); no full suite, version bump, tag, release or install; replies "done, untested". Say so in every request
- **Review each piece as it is finished** (the human, 2026-12-08 20:10+08:00: "As each engineer finishes their bit, that bit gets reviewed, rather than waiting for all engineers to finish everything before anything gets reviewed"): when an item is split among engineers, or one engineer commits it in pieces, a reviewer takes each piece as soon as it is committed; the end of the item is never a single big review; plan the steps so they can be reviewed this way, as much as possible (the human, 20:30+08:00; the macrospace `AGENTS.md`, "Review as you go"); the review at the end of the item still checks the whole item
- **"Test and release":** arch sends it for an item as soon as its code review passes; it covers:
  - the targeted tests (a repo with a `release-gate` runs it in `quick` mode, no coverage; `full` only in the regression run: the human, 2026-11-16)
  - fixes, a version bump, tag and release
  - install (isos: published to its install page; see below)
  - a release carries whatever has passed in that repo; it never waits for another item, except a prompt-changing release (below)
- **Batch the releases that change the prompt, and warn the human first** (the human, 2026-12-10 19:46+08:00, 114646, from 113149: 3.93.0 sent every agent's cache cold on install; until 113149's real fix lands):
  - **which:** a release that changes the shipped system prompt or the tool list (e.g. miha, misk, mitp, a new curated script; the release check, 114647, will say so once it exists)
  - **no open-ended hold:** as soon as such a release is ready to install, `arch/coord-release` passes tech-lead the cold-start cost and what else that changes the prompt is close; tech-lead asks the human once, ending "(Y/N)", and he says "go now" or "wait for X", so nothing is held without his knowing; a release that doesn't change the prompt is not held
  - **warn first:** before installing, tech-lead tells the human in one line how many agents go cold and roughly how many tokens that writes (coord-release passes it the figures), and install only on his go (the macrospace `AGENTS.md`, "Keep the prompt cache warm")
- **New code gets targeted tests; the full suite is the regression run** (the human, 2026-11-15, after isos's 13 full-suite releases that day: "just not twenty times a day"):
  - **targeted tests,** for each change and its release: the tests of the new or changed code, and of what it touches or interacts with (unit or UI, whichever cover it), and nothing more; a repo whose whole unit suite takes about a minute may run that instead
  - **no full run before the code is complete** (the human, 2026-12-08 20:08+08:00: "let's not do any complete tests of a subsystem that is not yet fully coded. It's a bit wasteful"): an item's full suite, or a whole subsystem's, waits until every code change of the item has landed; while coding, targeted tests only
  - **the regression run:** every repo's full suite (isos: with the iPad class); its failures are fixed and released in that run
  - **it is a stage, `regression`** (054812; before it, the standing item 071628), after review test: items gather at `regression-todo`, and `queues.py batch regression start` runs them as one batch
  - **before `batch regression start`, tech-lead asks the human** (you pass it the question, with why it's needed this time, as a yes or no); if he's away or doesn't answer, it doesn't run
  - **night mode is the exception:** when its turn comes in night mode, it runs without asking
  - **after the run,** it returns to `test-todo`
  - no full suite runs at any other time, on any repo, without the human's OK (a "test and release" is targeted tests only)
  - no test is dropped
- **Fix everything known before a build** (the human, 2026-11-16: "if there's multiple issues known, fix them all ... before doing a build"):
  - every repo, every build
  - a request lists all the known issues at once
  - arch batches what it knows for a repo into one request, not a fix per build
  - the rule is in `$(macrospace-config)/AGENTS.md` too
- **Swift builds (isos, macs) are the expensive part** (the human, 2026-11-16, after isos built nine times for one pin move); say so in every request to them:
  - after a pin move, search for every name the release notes rename or remove and fix them all before the first build
  - one build per round of fixes, and a test run is that build: no separate `build` or `build-for-testing` first
  - run only the touched test classes (`only`), not the whole unit suite
  - **review before the build** (the human, 2026-11-16: "you review the code before it gets built and tested"):
    - the agent writes the change without building, commits it on a branch and pushes it
    - arch reviews the diff
    - only on arch's "build" does it run the one build (the touched test classes)
    - the minimum builds and tests throughout
- **The build queue** (the human, 2026-12-06 13:32+08:00, replacing the load rules and `heavy-runs`): at most 2 size units of builds and test runs at once, release builds first (045455), then by priority, then time
  - **the repos' side** (sizes, claiming and freeing, lapses, "waiting"; `build-queue run` is `xcode-test`'s own) is in the `build-queue` skill: say so in every request
  - **the limit** is one pool for the `build-test` and `build-release` stages together (publish left it) (233224); the test stage holds no slot, but each test run claims one for the run and frees it after, none for a `no-build` item (the human, 2026-12-18 22:01 and 22:18+08:00; 140814, 140815, 160655, 141914): `limit` and `enforce` in `$(macrospace-config)/queues/build-queue.toml`, set with `build-queue set` on the human's word (it asks no approval: the human, 2026-12-16 10:57+08:00)
    - Flow Lead may also adjust it, on the human's word (macrospace `AGENTS.md`, "The two leads")
    - every heavy stage (build-test, build-release) takes a limit of its own beside the pool (135212, 145042)
    - `queues.toml` gets no `[heavy]` table: `migrate-heavy` is gone (030247)
    - `set enforce on` at the switch-over, on the human's word, the same way
  - **an item enters `build-test` or `build-release` doing only with a granted claim** (054829): `stage-move start` is refused at those stages without one, fill starts the agent and leaves the item in todo, and the sweep moves it on the grant (and back to todo when the wait for a slot runs out)
  - **an immediate claim** that has waited 2 minutes asks the holders below it to yield (mail, and `build-queue check` between a script's phases); the hourly check chases a holder that was asked and hasn't freed; the tool never ends a process
  - **held back by the Mac** (121140, 124139): the heat cap and the watt budget hold new grants; the agent's rule is in the `build-queue` skill (end your turn: mail wakes you when the slot is free); `uv run scripts/watt-report.py` measures the result (heavy minutes with and without a build, before and after the go-live)
  - `claim none`: a build with no item (a pin move), ranked `high`
  - say so in every request
- **Where the slots' time goes** (002928; the human, 2026-12-07): read it, don't guess
  - **the slot log:** `build-queue report [--days N] [--by repo|item]` (once misk releases its log): median and p90 wait, idle and held time, and hours at cap 1 and cap 0; the Mac's sleep is left out of those times (055009; arch's `scripts/build_report.py` copies misk's sleep helpers, kept equal by `docs/test_build_report.py`)
  - **the dispatch wait:** `uv run scripts/queues.py waits [--since TIME] [--until TIME]`: how long items sit in each stage's `todo` before its `doing`, from `docs/queues/moves.jsonl`; run it before and after a change to the dispatch
  - **a long `test-todo` wait** is the test coordinator's to fix: more testers, or dispatch on entering `test-todo`
- **The build queue limits builds and test runs, nothing else** (the human, 2026-12-02 18:58+08:00): never hold back starting an agent, waking it, or giving it work (designs, reviews, writing code) because builds wait; only its build or test run waits
- **Track** the untested commits in their backlog items


## Installing isos

- **Why:** the human's dated lines below (2026-11-21)
- **Measure (proposed):** no install on his iPhone without his yes

- **Every release is published** (the human, 2026-11-21: "it means I have a bit of control over when it happens"): a release ends with `publish-iphone` and the install page link (its address is in the leadarch role's `MEMORY.md`, kept out of the public package) in the report to him
- **Then tech-lead asks him** (the human, 2026-12-06 11:35 and 13:56+08:00; you pass it the question): "Install FXIsoscope X on your iPhone 17 Pro now? (Y/N)"
  - the item waits at `publish-done`, flagged `needs-human`
  - on his yes, `install-iphone` to `fx-iphone-17-pro`, at once; that is its switch-over, so the item goes straight to switch over
  - with no answer, or a no, nothing is installed: an install restarts the app under him, so never install unasked
- `install-iphone` to `fx-iphone-17-pro` only
- Never install on the human's work iPhone, `fx-rea-iphone-16e` (`00008140-000A02DA01E9801C`) (the human, 2026-11-14; the UDID corrected 2026-11-24, from `devicectl`), nor on Rupert's iPad (`00008120-00181D223A820032`, which this line named by mistake before)


## Overnight and other unattended runs

- **Why:** the human's dated lines below (2026-11-07)
- **Measure (proposed):** no agent freezes on an approval overnight, and no run fans out beyond its plan

Learned on the first one (2026-11-07, the macro harness): three agents froze, or would have, on approval prompts, and one request fanned out to two more repos than planned.

- **Before the human leaves:** tell him everything he must do first (repos, remotes, restarts, anything needing approval), and agree the agent limit (how many may work at once) with him
- **Every request states the rules in full,** not just "no approvals":
  - ask for no approval at all: skip any step that needs one (the release gate, `cargo` fetches outside the sandbox, installs, anything unsandboxed) and park it for the human; a prompt with nobody there freezes the agent
  - commit and push what the sandbox allows; tag only where the repo's release needs no host step
  - send nothing to other repos: report to `arch`, which sends the next requests itself
  - reply to `arch` when done, stuck, or parked
- **A protocol change wakes its clients:** mitp writes to every client of a wire it changes; tell it not to, and send those requests yourself, paced to the limit
- **Pace from here:** count the agents a message will wake (the recipient, and whoever it might write to) before sending; the pacer (below) decides how many run at once
- **Every agent is on the Claude subscription** (the human, 2026-11-14; tiers from miha 3.27.0):
  - doers run on tier `medium` (Sonnet), reviewers, the leads, and the architects on `large` (135633, 114028; `AGENTS.md`, "Tiers: Sonnet by default")
  - the default provider is `claude-code`; none is on the API
  - all their use counts against the one allowance, so the pacer below always applies
  - sequence by dependencies, and never send one repo two requests that would overlap
- **On the API instead** (the human, 2026-11-16, when the subscription's window ran out: every agent moved to `anthropic-sonnet`, arch to `anthropic-opus`):
  - since miha 3.27.0 that is one switch, `fx-microharness --set-default-provider anthropic`, for every agent on a tier
  - try another Claude account first: `fx-microharness --claude-account NAME`, or FXMacroscope's Claude Account menu
  - it moves every agent on `claude-code` to that account at its next turn, and the agents held at the limit carry on (102001, miha 3.29.0)
  - it is the human's switch, as it runs outside the sandbox; `--usage` names the active account
  - on the API, the usage figures don't apply
  - at most 4 agents working at once, standing and transient agents included, and only the agreed work
- **Use the subscription, don't save it** (the human, 2026-11-15):
  - it's paid whether used or not, and the API is the expensive source of tokens
  - an unused window is waste, so keep agents busy (the pacer holds the rest)
  - never move work to an API provider to spare the subscription
- **Rules reach late:** a note sent after a request has woken an agent arrives after it has started, so the rules belong in the first message
- **Keep a parked list** in the tracking item (releases, installs, approvals, questions) for the human's morning report


## The pacer

- **Why:** the human's dated lines below (2026-11-28)
- **Measure (proposed):** usage stays within the weekly limit with no manual speed setting

- **The pacer sets the speed** (the human, 2026-11-28; in use since 2026-11-29; it replaced the three speeds):
  - **What it is:** code in fx-macroharness (maha), not an instruction an agent follows
  - **What it does:** every minute it reads the usage figures and decides how many agents may be in a turn at once (the slots)
  - **A running turn is never cut:** the pacer holds only the start of a turn
  - **The policy is the human's:** `finish`, `maximum`, `economy` or `off`; leave it as he set it
  - **Never call `set-pacing`** unless the human asks for it; it asks him y/N each time
  - **Where to look:** the Pacer row in FXMacroscope (its pane gives the speed, the reason and each window), or `fx-microharness --usage`
- **Sending work under the pacer:**
  - send every request whose "after" is done; the pacer holds the agents it must
  - a held agent is waiting for a slot, not stuck: don't re-send or nudge it
  - when the pacer shows Stopped, send nothing new; after the reset, send each stalled agent a resume note in its thread
  - the account switch and any mail to the human about the limits are the macrolead's


## Fewer round trips

The suite-wide lean-context rules are in the user-level `AGENTS.md`; the home microspace's own are in its `.microspace/AGENTS.md`, "Fewer round trips".
