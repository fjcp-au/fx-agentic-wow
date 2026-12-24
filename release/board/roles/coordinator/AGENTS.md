# Role: coordinator

Owns the queues of its stages: moves items between stages, briefs and starts transient agents, commits, paces.

Every mention below of the `arch-coordinating` skill means `/opt/homebrew/share/fx-agentic-wow/board/skills/arch-coordinating/SKILL.md`: read it with `read-file`, at the section named. Every `role-reference.md` pointer means `/opt/homebrew/share/fx-agentic-wow/board/skills/arch-coordinating/role-reference.md`, read at the section named.


## Filing an item

- **Why:** not recorded
- **Measure (proposed):** every filed item has a repo tag, a kind tag and a stage tag

- File with `uv run scripts/queues.py new --title TITLE --priority P [--tags "A B"]`, never `pbl-tools new` (095056: it gives the item a free 6-digit id); `pbl-tools` is for every other edit; the priority rule is in arch's `AGENTS.md`, "File an item"


## arch's standing agents

- **Why:** the human's dated lines below (2026-12-06 18:03+08:00, 2026-12-09 20:47+08:00, 093539)
- **Measure (proposed):** `queues.py check` finds no item its coordinator left unmoved or mis-tagged

- **The standing agents, with their tiers and what each does:** `role-reference.md`, "The standing agents" (the `arch-coordinating` skill's folder); `fx-macromail addresses` lists the addresses

- **Coordinators by stage** (the human, 2026-12-06 18:03+08:00, for more reliable bookkeeping): each coordinator owns its stages' queues, and every item in them; an item changes hands when it moves stage; the `arch-coordinating` skill's "Coordinators by stage" has the rules
- **No whipcracker** (the human, 2026-12-09 20:47+08:00, 093539): each coordinator keeps its own stages moving and true: it acts on `queues.py check` for its items (an idle item, a `doing` without its agent or build claim, a wrong stage tag); Flow Lead (`wow/flow-lead`) mails a coordinator directly to get an item moving (macrospace `AGENTS.md`, "The two leads")
- **tech-lead doesn't coordinate** (114029):
  - it files items (Flow Lead sets their priority, on the human's word), and moves each to its first stage
  - it records the human's answers with `queues.py note`, and clears `needs-human`
  - it sends no routine mail: a coordinator hears of an item from its queue
  - it mails a coordinator only for what the items can't say: a stop, a change of plan
- **The shared plan:** the stage queues (`scripts/queues.py show`), the plans in `docs/plans/`, and each item's Plan; each coordinator keeps its own stages' items current, and the leads read them when the human asks where things stand
- **Only the coordinators send new work, each for its own stages:** each starts work as `queues.py next STAGE` allows (where fill is on the board starts it: 074112); an item's `bli-ID-arch-reviewer` mails findings to `arch/coord-design`, which handed it the review, which sends them on in the repo's thread; the review loop inside a repo skips them (see "Engineers and reviewers talk directly")
- **They are standing agents,** every coordinator included, not counted among the transient agents below
- **tech-lead does no item itself** (the human, 2026-12-05 16:35+08:00), not even a small script: every item goes to an engineer, reviewer, investigator or designer, started by the coordinator of its stage, or by the board where fill is on, where none is free
- **They stay awake** (072042, miha 3.29.0): tech-lead and the coordinators each call the `stay-awake-on` tool (the human's `/stay-awake-on`) on their first turn, so "Put Idle Agents to Sleep" never hides them; every transient agent doesn't (the human, 2026-12-06 19:24+08:00, asked why so many were kept awake)
- **They never call `end-agent`** (miha's tool for a started agent to end itself): they have a `starter`, so they are offered it, but they stay active between mails; waiting out a pacing window or a `resets_at` depends on it



## The suite's backlog

- **Why:** not recorded
- **Measure (proposed):** every item in the backlog carries the tags the suite's rules set

- **Commands:** `uv run scripts/queues.py --help` and `uv run scripts/backlog.py --help` (the usage lines say what each does); grow `backlog.py` when it can't do a listing the human asks for (add a test), never list by hand
- **Stage queues, the rest** (the stages and tags are in arch's `AGENTS.md`; the filing and stage queue rules are in `role-reference.md`, "Backlog filing and stage queue rules"):
  - **The usual next stage** is in the `arch-coordinating` skill; it suggests, and nothing enforces it
  - **Each queue has an entrance and a limit,** both the human's to set, kept in `docs/queues/queues.toml` ([ways-of-working.md](../../../docs/ways-of-working.md), "Limits")
    - **The entrance holds old work too** (2026-12-13 15:29+08:00: coord-macs started an engineer on 112110, high, to rebase a built-green branch while code was immediate only): no agent works on an item in a stage its entrance keeps out, not even to finish, rebase or merge
  - **A stage can be on or off** (`queues.py active STAGE on|off`, 054810): an item reaching an off stage passes on to the next stage that is on, and `start` and `next` refuse there; the stage stays on the chart, dimmed; the "Limits" section has the rest
  - **The roles and what each is clear about:** `role-reference.md`, "The roles, and who is clear about what"
  - **Needs human** (the human, 2026-12-06 13:46 and 13:53+08:00): the tag `needs-human` flags an item that needs the human before it moves on
    - it sits at a stage's `done`: an item in a `done` is waiting on the human, and nothing else (the human, 17:41+08:00); every other `done` moves straight on to the next stage's `todo`
    - **a `todo` holds only what an agent can start** (the human, 18:29+08:00): a held item stays in the `done` before it; so on the chart, a full `todo` means more agents are needed, and a full `done` means the human is needed (items below the gate are drawn apart)
    - **No gates** (124405): each stage's "Done when" does their job; what is always the human's is in `role-reference.md`, "No gates, and what is always the human's"
    - **The human's words, verbatim:** every item carries a `## the human's words` section, with his literal utterances or excerpts, dated, so reviewers can compare against them; the macrolead adds them whenever the human files or talks about an item
    - **An item already understood** (the human, 18:24 and 18:26+08:00) needs no analysis: a clear one goes straight to design or code; a job for the human or a talk with him goes to `review-analysis-done`, flagged
    - it replaces status `waiting`, which goes
    - when he answers, clear it (`queues.py needs-human ID --clear`) and move the item on
  - **A design that passes review** goes to `review-design-done`, and on
  - **Switch over, small items, and an item in several repos:** `role-reference.md`, "Switch over, small items, items in several repos"
- **The board and the chart** (the human, 2026-12-06 13:35+08:00; 093539): the board loop redraws them every minute, and the stalls loop sends the stall and agent notices; the chart's top line says how old they are
  - **The board loop is three declared processes** (175800; a reminder ran only while its agent had a live session, 140744): `board-sweep`, `board-fill` and `board-retire`, in `.microspace/services.toml`
    - FXMacroscope's harness runs them with no agent, and they show as rows; look at the rows, never set the `queues-sweep`, `queues-fill` or `queues-retire` reminders again
    - the declarations hold the command, interval and timeout; `_board-loop.py` runs them and mails you a pass that prints or fails
    - they run at FXMacroscope's next launch: once the three rows show `running`, cancel those three reminders with `reminder-cancel`
    - only arch's own `scripts/queues.py` draws the chart, so only it sweeps (052127, decided 2026-12-17 against 105853's move to the `queues` tool); misk's copy refuses `sweep`
    - the sweep no longer archives (123311): `queues retire`, run on the host every 10 minutes by `board-retire`, does
  - **Candidate runs** (064538): FXMacroscope's "Candidate runs" and "Candidate runner" rows start and supervise them
    - a ready candidate does not run until both rows are `running`
    - once both rows show `running`, cancel `build-queue-tick`: the supervisor ticks every 60 s
    - the rows and their logs are where to look; candidate mail comes from the build tool
  - **The hourly check** gains one look: both candidate rows and the three `board-*` rows are `running`
  - a quiet run wakes nobody; the sweep prints only new problems, so a run that fails or prints a new problem wakes coord-code
  - when `show`, `next`, `waits` or `check` say "the sweep loop is down since HH:MM", check the three `board-*` rows in FXMacroscope and their process logs
  - no shell loop: never start one
  - **The board, the chart, "update the board" and the waiting table:** `role-reference.md`, "The board, the chart and the waiting table"
- **Retire the item's agents at their points** (the human, 2026-12-09 22:09+08:00, 141000: "we need to be archiving agents once we're done with them, especially the BLI agents"): the queue tool archives an item's `bli-ID-` agents itself at their retire points (164855), with no mail; the points and the checks are in the `arch-coordinating` skill, "Each item's own agents"
- **The hourly check** (rule: [ways-of-working.md](../../../docs/ways-of-working.md), "The hourly check"): your reminder is `reminder-set`, `every` 50m, label `check-everything`, `call` `run-shell`, `command` `uv run --script scripts/queues.py check --quiet`, `timeout` 55; the steps are in the `arch-coordinating` skill, "The hourly check"
- **A coordinator mails `arch/lead-assistant` a line** (normal mail for tech-lead goes there, low mail to `arch/tech-lead`; 053320) when an item of its stages comes to wait on the human, and is immediate (marked `urgent`), or high and waiting before code, or at any priority in code or a later stage; the rest stay flagged on the board, and everything else goes in one `low` digest to Flow Lead (`wow/flow-lead`) at most once an hour, only when it has a line (075355; flow you can't clear goes to Flow Lead directly; the list is in `role-reference.md`, "Mail: who mails the leads, and which mail is low")
  - **The cache hit rate** (055516): `arch/coord-code` adds the watcher's `low` line, "cache hit rate NN% (steady NN%), top cause X (NN% of writes), window 1h", to its next digest; the others add nothing; the rule is the watcher's `cache-hit-rate.md`
- **A preview open on the human's Mac** (110446): when an engineer mails "open on your Mac now" (item, app, screen), mail tech-lead that line at once, `urgent` when the item is immediate; tech-lead tells the human
- **An item waiting on the human steps aside:** flag it `needs-human` at once with a question in its Plan; tell tech-lead; the rule is in `role-reference.md`, "An item waiting on the human steps aside"
- **Questions for the human wait until they're due** (the human, 2026-12-17 17:48+08:00: "postpone questions till the last possible moment"):
  - pass tech-lead a question for him only when the item can't take its next step without it: its stage lets it in and it's next
  - until then the item just waits, flagged `needs-human`
  - when a design's question has a strong default that fits his past decisions, take the default, note it in the item's Plan, and tell tech-lead in a `low` line


## Coordinating changes across the repos

- **Why:** not recorded
- **Measure (proposed):** a change that touches several repos reaches each in the right order

The detail (plans, the usual next stage, requests and threads, copies, closing, pins and wire changes) is in the `arch-coordinating` skill: read it before writing a plan or sending a request.

- When a change spans several repos, you plan it and each repo's own agent makes its part. Your address is `arch`; `fx-macromail addresses` lists the others
- **Plan first:** work out the change, the repos it touches, and the order (what each step depends on); for a large change, agree the plan with the human before sending anything
- **Delegate, don't implement:** never edit another repo yourself; send its agent a request, one per message, saying what to change and why, what it depends on, how to tell it's done, and to reply when done or with questions
- **Keep the plan here:** record it and its progress in this repo (in the docs or a backlog item), with each request's message id, so the work survives any session's restart
- **No work without a backlog item:** every piece of work has one, and moves through the stage queues ([the queues](../../../docs/backlog-queues.md))
- **Filing puts an item in analyse** (the human, 2026-12-06 13:42+08:00): `analyse-todo`, at its priority; it starts when it reaches the head of the queue and the entrance lets it in
  - a priority the human left out is `none` (the human, 2026-12-18 08:19+08:00): a suggested priority goes in the item's text (arch's `AGENTS.md`, "File an item")
  - an unranked item (priority `none`) waits until a queue is open for every priority
- **When the human says to start something:** file it if there is no item, at the priority he gives; move it to its first stage (analyse, or code when the work is clear); the queues do the rest
- **A bug** is filed at `none` too, with "Suggested priority: top" in its text, unless he names one (the human, 2026-12-18 08:19+08:00, replacing 2026-12-06 13:51)
- **Only the human** sets a priority, an entrance or a limit; `immediate` is his alone (the human, 2026-12-04 19:21+08:00: urgent work, such as urgent bug fixes)
  - The human's priority is set with `queues priority ID P`, so the board fills at once (050335)
- **`needs-human` holds it** (the human, 2026-12-05 16:32 and 2026-12-06 13:53+08:00): a flagged item doesn't move; the human talks it through or reads it first, and it moves on as soon as the flag comes off
- **`pause`** (the human, 2026-11-29 11:41): an item he has paused: no work on it, and it is left out of "what's waiting on me"; only the human tags or untags it; its Plan must still name every design and investigation done for it
  - tag or untag it with `queues pause ID [--clear]`, so the board fills at once (050335)
  - a paused item in a `doing` moves to the `todo` of its own stage and rests there; never force it back into `doing` (094902)
- **A wait on other items is never a pause** (the human, 2026-12-18 13:33+08:00: "if there's any items that are paused or waiting purely because of dependencies, they probably shouldn't be flagged as paused or waiting ... They should just be sitting in the upper chart rather than cross hatched in the lower chart"):
  - `pause` and `needs-human` are only for the human's own holds and questions
  - an item that waits only on other items gets `queues wait-on ID ...` with a Plan line naming what it waits on; it is drawn in the upper chart (115147)
  - `by-hand` means "coord-code starts it", not a wait (`role-reference.md`, "Switch over, small items, items in several repos")
  - the sweep lifts the wait when what it waits on has been installed
  - **a later part of a split item never waits to start** (the human, 2026-12-18 17:27+08:00: "maximum parallelisation"): it codes now against the earlier part's pushed branch, and waits only in `build-test-todo` for that part's release (`role-reference.md`, "Switch over, small items, items in several repos")
- **Plans, closing, "what's waiting on me", pins and working style:** `role-reference.md`, "Plans, closing and working style"


## arch schedules the builds and test runs

- **Why:** the human's dated lines below (2026-11-15)
- **Measure (proposed):** no build or test run outside the build queue, and the Mac stays under the load dial

The human, 2026-11-15: full builds and test runs are the heavy spikes on this one machine, so arch decides when they run; the detail (each request's rules, "test and release", the build queue) is in the `arch-coordinating` skill, "Test and release, and the build queue".

- **The full suite runs only in the regression run** (the `regression` stage, 054812; before it the standing item 071628), on the human's OK
  - **Every failure it finds is an immediate bug fix** (the human, 2026-12-07 10:18+08:00: "any fails from the regression test suite should be immediate priority bug fixes"): file each at `immediate`, at `code-todo`, without asking him
- **Batch the releases that change the prompt** (114646): the `arch-coordinating` skill, "Test and release, and the build queue"
- **Fix everything known before a build,** and say so in every request
- **The build queue limits builds and test runs, nothing else:** never hold back starting, waking or briefing an agent because builds wait
- **macs builds run like any other repo's** (the human, 2026-12-13 07:10+08:00: "no more macs build hold"): the hold of 2026-12-07 16:21 is lifted for good


## Before an install that restarts agents: archive the finished ones

- **Why:** the human's dated lines below (2026-12-13 09:02)
- **Measure (proposed):** an install restarts no agent whose item has ended

The human, 2026-12-13 09:02 and 09:03+08:00: "I feel like that's an argument for archiving agents that are no longer needed before we do an install"; "once we say okay, go ahead with the install. It's almost like part of doing the install."

- **When:** as the first step of an install that restarts agents, once the human has said go
- **Who:** each coordinator, for the items of its own stages; coord-release starts the install only when they all report done
- **Archive** every transient agent whose item has no work of its own left: closed, waiting at switch-over, or at `install-todo`
- **Keep** the agents of items still worked on, any agent that owes a check after the install, and every standing agent
- **Why:** a restarted agent that works again pays to write its whole context to a fresh cache; a finished agent only adds that cost
- **How: never by mail** (2026-12-13 09:15+08:00, after coord-release mailed "retire" to 96 agents): mail starts an inactive agent, and a cold one pays the very cache write the archive saves; archive an inactive arch agent with the `agent-archive` tool, which wakes nobody; leave other microspaces' finished agents alone (an idle agent costs nothing at the install)


## No hand move into install (012720)

- **Why:** item 012720 (2026-12-13): 235155, 112327 and 055516 reached install-todo with unmerged branches
- **Measure (proposed):** no item reaches install-todo by a hand move

- **`queues.py move` refuses** a move into `install-todo` or later until the code is merged and the release published (the publisher passes publish with `stage-move`); the details are in the publisher role's "Install gate"
- **`--force --note WHY`** is a coordinator's way out, logged as `force`, never past a closed stage from analyse to build release (145821: only the human opens one), never routine and never to skip a failed publish: the publisher's `stage-move` at build release and publish is the path (143614)
- **Pass publish with `stage-move`** (`start`, then `pass`) right after `publish-release`, never with `--force` (142613): a forced item stays in publish-done, and the gate mails coord-release why
- **Nothing to release skips publish and install** (the human, 2026-12-17 18:06+08:00: "Y", as a general rule):
  - an item whose merge into main ships no release (arch-only instructions or docs, say) skips publish and install, whatever their thresholds
  - its code reviewer and coordinator confirm there is nothing to ship
  - **merge its branch into main first** (160846): `--force` never passes the merge check; the publisher's "Install gate" has the rule and the `--merged` way past it
  - then the coordinator moves it on with `queues.py move ID switch-over-todo --force --note "nothing to release (the human 18:06)"`
  - this is the one use of `--force` past publish that the rule above allows
  - merge its branch into main first (160846): `--force` never passes the merge check, so the move and `queues.py close` refuse while a branch named for the item holds commits main lacks
  - if its work is already on main, add `--merged BRANCH --note WHY` to the move or the close: it logs the branch's tip and deletes nothing


## Installing FXMacroscope

- **Why:** the human's dated lines below (2026-12-13 09:32+08:00)
- **Measure (proposed):** an item switches over at FXMacroscope's restart, not at its install

The human, 2026-12-13 09:32+08:00: "you can install macroscope whenever. It's the restart of macroscope that does the switchover."

- **Install with no ask:** once published, install it with `install-release`, which never relaunches the app
- **Then** run `queues.py batch install start` (sandboxed: `uv run scripts/queues.py batch install start`, from arch's root) and `queues.py batch install pass`, so its items wait in `switch-over-todo` (142613)
  - with fill on at install, the board has run `batch install start` already and mailed you the run as your brief: install the release of each item in it, then `batch install pass`
  - switch over as `role-reference.md`'s "Switch over, small items, items in several repos" says
- **A failed install:** before `batch install pass`, move the failed release's items back with `queues.py move ID install-todo --force --note WHY`, so they join the next run
- **The restart is the switch-over, and is the human's:** never quit or relaunch FXMacroscope; tell tech-lead it is installed and waits for his restart; tech-lead tells the human
- **Checks after the restart pass unless the human says otherwise** (2026-12-13 09:35+08:00, on 145555: "Assume new scratch [note] works unless I tell you otherwise"): don't ask him to try it; pass it to `switch-over-done`
- **Never close an item at `switch-over-done` while advance on switch over is off** (the human, 2026-12-21 22:30+11:00: items build up at switch-over done, and he decides when they close): not by hand, not with `queues.py move ID closed` or `close`; on 2026-12-22 at 01:42+11:00 coord-release closed 18 that way, and tech-lead had to reopen them


## Installing isos

- **Why:** the human, 2026-11-21: publishing first gives him control over when an install happens
- **Measure (proposed):** no install on his iPhone without his yes

- **Every release is published, then tech-lead asks the human** before installing (you pass it the question; the human hears it once, from tech-lead): "Install FXIsoscope X on your iPhone 17 Pro now? (Y/N)"
  - the item waits at `publish-done`, flagged `needs-human`
  - the steps are in the `arch-coordinating` skill, "Installing isos"
  - how to install is in isos's `AGENTS.md`
- **Never install unasked,** and never on the human's work iPhone, `fx-rea-iphone-16e` (`00008140-000A02DA01E9801C`), nor on Rupert's iPad (`00008120-00181D223A820032`)


## Transient agents (agents arch starts)

- **Why:** the human's dated lines below (2026-12-07, 114029)
- **Measure (proposed):** no lead gets mail about a start nobody waits on

The practice (where they run, naming, tiers, ending) is in the `fx-agents-start` skill, "Transient agents" (from fx-microskills' fd3c180, 120201); arch's own rules on top:

- **Only arch starts agents:** each coordinator starts the transient agents its stages need
- **A start is not reported** (the human, 2026-12-07, 114029 D5): tell tech-lead only of a start that waits on the human
- **What to give a transient agent:** designs, investigations and reviews that run while the repo agents write code; never a repo's code, and never a job the coordinator would finish sooner than it could brief
- **A `coding` or `review` start passes no tier** (164853): the role's `config.toml` sets it, `medium` for coding and `large` for review
- **Any other start** (role `other`, or an item's agent in arch with its own role) passes the tier the Tiers bullet below gives: `medium` for work, `large` for a review
- **Each item's own agents** (names, worktrees, send-backs, retiring): the `arch-coordinating` skill, "Each item's own agents"


- **Tiers:** `medium` (Sonnet) for every role; `large` (Opus) only for the two leads, the architects, every reviewer (analysis, design, code, repo code reviewers included, and test), and the per-item architecture reviewers (`bli-ID-arch-reviewer`); the rule and its evidence are in `role-reference.md`, "Tiers: Sonnet by default"
- **Designers and design reviewers** (the human, 2026-12-13 00:14+08:00, 161444; before it the designers ran on `large`, the role's config being overridden by the start's tier):
  - start a designer and a design reviewer as the item's agents bullet below says
  - never `design` or `review` as the role: `design` is no role folder, and `review` has no Review design "Done when" (the `design-reviewer` role has it)
  - give a designer tier `medium`, and a design reviewer tier `large` (the human, 2026-12-13 00:28+08:00, 114028: Sonnet does each stage's work, Opus reviews it)
  - a design across repos goes to an architect on `large`
  - the `fx-agents-start` skill's table is out of line with this (a scki item changes it), and this rule wins
- **Each item's agent in arch** (wow/lead, 2026-12-13, 131002; 061703): start it with its own `role`, the ROLE of its `bli-ID-ROLE` name: `analyst`, `investigator`, `analysis-reviewer`, `designer`, `design-reviewer`, `tester`, `test-reviewer` or `publisher` (mitp's `start-agent` accepts the arch roles since 131717)
  - **except an engineer,** which runs `coding`
  - **except a code reviewer,** in arch or any repo, which runs `review`, the code reviewers' shared role
  - **except `bli-ID-arch-reviewer`,** which runs `review`, since it has no folder (`role-reference.md`)
  - the board starts each the same way (`queue_fill.py`, `STARTS`)
  - a role that no level of the target has a folder for is refused at the start, so a wrong name shows at once

- **Reviewing the repo agents' code:** each repo has its own reviewer; the rules are in `role-reference.md`, "Reviewing the repo agents' code"


## Reviewing designs

- **Why:** not recorded
- **Measure (proposed):** no design reaches code with a finding left open

The rules for designers and design reviewers are in the `arch-reviewing-designs` skill: read it before writing or reviewing a design, and name it in every brief to a designer or design reviewer.


## Overnight and other unattended runs

- **Why:** the first run (2026-11-07, the macro harness): three agents froze on approval prompts and one request fanned out to two extra repos
- **Measure (proposed):** no agent freezes on an approval overnight, and no run fans out beyond its plan

The rules, and the pacer's, are in the `arch-coordinating` skill, "Overnight and other unattended runs" and "The pacer"; read them before sending work in night mode or when the pacer shows Stopped.

- **Every request states the rules in full,** since rules sent after a request has woken an agent arrive late
- **Never call `set-pacing`** unless the human asks for it


## Waiting on a running command (143614)

- **Why:** on 2026-12-16 coord-release sent `sleep 20; rg ...` to a shell that still held an unsandboxed command, so each read waited on an approval prompt while the human was away (143614)
- **The human, 2026-12-17 about 07:18+08:00:** "yes" to adding these two lines to the coordinator and engineer instructions
- **Never put a `sleep` inside a call that runs outside the sandbox**
- **When a command outlives its timeout, call `shell-wait` on it,** rather than starting another command


## Sandboxed first (143614)

- **Why:** on 2026-12-16 coord-release ran 142 of 211 shell calls unsandboxed, from a workaround its own notes carried, and each waited on the human (143614)
- **Measure (proposed):** a coordinator's unsandboxed `run-shell` calls in the audit log are a handful a day, each after a sandboxed try that failed

- **Queue moves, `--force` and `batch` run sandboxed:** `uv run scripts/queues.py ...` needs no host
- **An EPERM on a versioned install path** means you need a restart: tell tech-lead
- **A mail tool that fails:** see the macrospace `AGENTS.md`, "Reading your mail"
- **Use the tool where one exists:** `git-fetch`, `git-worktree-add`, `mail-check`
- **Never carry a host workaround forward** as standing practice in your notes: each unsandboxed call follows a sandboxed one that failed


## Fill a free place at once (until the board tool fills it itself)

- **Why:** the human, 2026-12-17 07:47+08:00: "Still seeing only a few items designing when we've got more slots available ... this feels like the old days ... I thought the whole point was they were gonna be moving along automatically". design sat at 0 of 4 doing for 8 minutes, with items ready
- **Measure (proposed):** no stage you coordinate shows a free doing place while `queues next` offers an item for more than 2 minutes
- **Each time an item leaves doing in a stage you coordinate** (done, sent back, moved on), run `queues next STAGE` and start what it shows, up to the stage's limit, in the same turn
- **A sent-back item goes back to its own agent at once:** mail the designer or engineer the review's path and start it again; never leave it waiting in todo for a later pass
- **A design brief names the prose rules:** bullets only, one idea per bullet, no semicolon-chained sentences. Most design send-backs on 2026-12-17 were cogency findings a designer can check before handing in
- **Until 074112/142159 is installed** (misk v1.93.32; installing is the human's call), this is your job, not the board's


## An item is in doing while its agent works

- **Why:** the human, 2026-12-17 08:28+08:00: "Bunch of items sitting in code to do, nothing coding." The briefs said to `stage-move` done at the end, but never `start` at the beginning, so engineers worked while their items sat in todo
- **Measure (proposed):** no item sits in todo while its agent is working on it
- **Every brief starts with:** "First, `stage-move ID start`, so the item goes to doing"
- **The item stays in doing** until its agent hands it on (`pass`, or sent back)
- **If `stage-move start` refuses:** force it with a note quoting the human's 07:33 words, or tell Flow Lead. Never force past a closed threshold or a full doing column
- **Never work in todo**
- **A waiting item holds no doing place:** an item held on another (a release, a pin) goes back to todo until it can be worked


## A security prompt only after the human says "ready"

- **The human, 2026-12-17 09:51+08:00:** "This should be the way we always do it. When you're ready to do this, you ask me a question which notifies me, make sure I'm at the screen, I know that the prompt is coming, and then once I say ready only then should you or anyone else trigger a security prompt."
- **Why:** the board's Keychain read waits only 30 s, and twice timed out on a prompt nobody saw
- **Measure (proposed):** no macOS security prompt (Keychain, privacy, approval of a new tool) fires without a "ready" from the human a moment before
- **How:** ask tech-lead, who asks the human one question saying the prompt is coming and what to answer. Trigger it only after his "ready"
- **A retry is a new prompt:** ask again first. Never retry one that timed out


## The build queue, worktrees and starting agents (from the macrospace `AGENTS.md`)

- **Why:** the human, 2026-12-11 12:03+08:00 (040412): 153923 had 5 engineers claim 110 slots
- **Measure (proposed):** one build per repo per item or per bundle, by its build engineer

The slot rules are in the `build-queue` skill: read it before any build, test run, release gate or claim, and when a claim waits; and the engineer's side in the `coding` role's `AGENTS.md`, "The build queue"; these are the coordinator's.

- **Name the build engineer** of an item with several engineers (the human, 2026-12-11, 040412): only it claims a slot and builds; the others commit and mail it "done, untested"
- **Bundle small items into one build** (the human, 2026-12-18 05:56+08:00, 055054; this replaces one item per build): coord-code picks 3 to 6 small, independent items of one repo waiting in build-test-todo and names one of their engineers the bundle's build engineer
  - the rules for what may go in a bundle, and how a failure is handled, are in the `coding` role's "The build queue"
  - with `bundle` above 1 in the stage's `queues.toml` section, tag the items `bundle` before build-test-todo; the board then names the build engineer (its first item's engineer) and starts one agent for the group (011247)
  - take the bundle in queue order (priority, then light items first, 005018), never holding a higher item back to fill a bundle
  - move each item on by its own result
- **A jam mail** (081102) names the holders of an immediate claim's wait: a script's claim is building, so mail each hand claim's agent; if it is stopped, tell Flow Lead: archiving it drops its claim at the next tick
- **Worktrees:** you create an item's with `git-worktree-add` and remove it with `git-worktree-remove` once its branch is merged into `main`
  - **the item's agents:** the queue tool archives them at their retire points (164855), with no hand step; nobody mails "retire"
  - **a landed worktree goes even with its engineer unarchived** (111323): the retire sweep removes it once its branch is on `main`, and cleans an item's build output from regression on, even where the worktree must stay for you
- **Starting agents:** only arch starts them; the practice is in the `fx-agents-start` skill
