# Role reference for the coordinators and tech-lead

Text moved out of the two role files (075648) so that it is not read on every call. Each section is named in the pointer the role file keeps; read it when the job needs it.


## The standing agents

- **Why:** the human's dated lines below (2026-12-06, 114029, 2026-11-20)
- **Measure (proposed):** tech-lead's turns with the human are not interrupted by coordination mail

The human, 2026-11-20: mail arriving mid-conversation made talking with arch jerky, so arch's work is split among these agents. Every rule in this file still applies; this section says which agent carries each one. "arch" in the other sections means whichever of these agents does that part.

The human, 2026-12-06 (114029, [the design](../../../docs/designs/z_archive/2026-12-06-114029-quiet-lead-and-faster-coordination-design.md)): lead-arch stops coordinating, and the coordinators, the comms agents renamed (111340), take it over.

| Agent                  | Tier     | Does                                                                                                                                                                                                                                                                  |
| ---------------------- | -------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `arch/tech-lead`       | `large`  | Tech Lead (macrospace `AGENTS.md`, "The two leads"): talks with the human about designs and items; architecture, designs, roles and rules; files items, and moves each item to its first stage (named `arch/manager` until 2026-11-24, `arch/lead-arch` until 2026-12-18) |
| `wow/flow-lead`        | `large`  | Flow Lead ("The two leads"; once `wow/wow-lead`): the board, stalls, held agents and the build queue; thresholds, priorities and pauses on the human's word                                                                                                               |
| `arch/lead-assistant`  | `small`  | triages tech-lead's normal mail: passes what cannot wait, sends the rest in one digest at most every 10 minutes (053320)                                                                                                                                              |
| `arch/coord-analysis`  | `medium` | stages analyse and review analysis (named `arch/comms-2` until 2026-12-06)                                                                                                                                                                                            |
| `arch/coord-design`    | `medium` | stages design and review design (`arch/comms-design` until 2026-12-06)                                                                                                                                                                                                |
| `arch/coord-code`      | `medium` | stages code, review code, build test, test and review test; `arch`'s default receiver; pacing; the commits of what is left (`arch/comms` until 2026-12-06)                                                                                                            |
| `arch/coord-release`   | `medium` | stages build release and publish, done by a publisher it briefs, and install and switch over, done itself (`arch/comms-release` until 2026-12-06)                                                                                                                     |
| `arch/coord-macs`      | `medium` | while it runs: `arch/coord-code`'s stages for macs items only (`arch/comms-macs` until 2026-12-06)                                                                                                                                                                    |
| `bli-ID-arch-reviewer` | `large`  | per item: reviews a `crossing` item's design at `review-arch`, when `arch/coord-design` starts it; mails its findings to `arch/coord-design`                                                                                                                          |


## The backlog and queue commands

- **`scripts/backlog.py`** (item 133134) does the routine backlog jobs quietly, so they don't fill the context:
  - `backlog.py table [ID...] [--stage S] [--priority P] [--tag T] [--status S] [--all] [--out FILE --title T]`: the human's standard table, with a Stage column; named ids keep their given order; `--out` writes it to a markdown file and renders the HTML beside it (the waiting items: `--tag needs-human --out docs/queues/waiting-items.md`)
  - `backlog.py designed [--stage S]`: open items at any stage whose Plan names a design or investigation, their stage, and whether it passed review
  - use these, not one-off scripts in `tmp/`
  - **Grow the script, don't work by hand** (the human, 2026-12-04 23:19+08:00): when the human asks to find, list or show backlog items and `backlog.py` can't do it yet, add that to `backlog.py` (with a test in `docs/test_backlog.py`) and run it, rather than grepping and typing the table yourself
- **`scripts/queues.py`** (051737) keeps the stage queues; it is to be promoted into pbl-tools once proven:
  - `queues.py show [STAGE]`: each queue by priority, its `doing` against its limit, and its entrance
  - `queues.py next STAGE`: the items that may start now, never one tagged `needs-human` or `pause`
  - `queues.py needs-human [ID [--clear]]`: with no id, every flagged item, by stage, then priority: "what's waiting on me"; with an id, sets or clears its flag
  - `queues.py move ID STAGE [todo|doing|done] [--force] [--merged REPO:BRANCH] [--note WHY]`: any stage, forward, back or skipping, but never past a start `start` would refuse (084707) and never past a closed stage from analyse to build release (145821); it rewrites the tags and logs it, and the board loop redraws the chart within a minute
  - **no hand move into install or past it** (012720): a move to `install-todo`, `install-doing` or later is refused unless the item's code is merged and its release published
  - **`--force` with a note** is for a coordinator only, and is logged as `force`; it never passes a closed stage (145821)
  - `queues.py split ID REPO...`: at code, files a task per repo; the item stays at its least advanced task's stage
  - `queues.py entrance QUEUE PRIORITY|ubermax` (the lowest priority the queue is open for; `ubermax` is above immediate, never an item's priority, and shown as "closed"; `closed` is accepted as the same word) and `queues.py limit QUEUE none|N`: on the human's word only
  - `build-queue set --key min-free-gib N|none` (124758): the build queue's disk floor in GiB: under it no slot is granted; on the human's word only
  - `queues.py limits on|off`: on the human's word only; off by default
  - off: the entrances (thresholds) hold and the limits are ignored
  - on: the limits and the entrances (thresholds) both hold, so an item needs both to start
  - `queues.py board` and `queues.py snapshot`: draw the views by hand


## Backlog filing and stage queue rules

- **Why:** the human's dated lines below (161440, 2026-11-21, 2026-12-01, 2026-12-06 23:21+08:00)
- **Measure (proposed):** every item carries a repo tag, a kind tag and one stage tag

- Moved verbatim from arch's `AGENTS.md`, "The suite's backlog" (161440); the short form there keeps the stages, tags and rules every role follows

- `docs/product-backlog/` is the one backlog for every repo in the suite; the other repos have none, and their agents send new items, or changes to existing ones, to `arch` by macromail
- File what they send here, with `uv run scripts/queues.py new --title TITLE --priority P [--tags "A B"]` (the priority rule is in arch's `AGENTS.md`, "File an item"), never `pbl-tools new` (095056: it moves the stamp on until the 6-digit id is free, so a short id names one item; it prints the item's path); every other edit uses `pbl-tools` (`pbl-tools --skill` prints how)
  - priority and pause use `queues priority` and `queues pause`, so the board fills at once (050335)
  - a new item's file name is `STAMP-KIND-slug` (145822), the kind from its first kind tag; old names stay as they are, and the name keeps the kind it was filed with; the board, chart and lists read the tag
- **The tools** (`scripts/queues.py`, `scripts/backlog.py`, `stage-move`): the commands are in the leadarch and coordinator role files and in `queues.py`'s usage line; an agent moves its own item with `stage-move`
- **Repo tags** (the human, 2026-11-21: moved out of the titles): every item carries a tag for each microspace it involves (its macromail address), after its kind tags, in this order: `arch miha micl milo mitp mito nmcp mipy mics scki macs maha navi isos mama misk logo`, or `all` when it involves every one; titles carry no `[code]` prefix
- Keep the repo tags up to date as an item's scope changes (`pbl-tools tags --id ID --set TAGS` to keep the order); `pbl-tools list` shows each tag as `[#MACS]`, so `pbl-tools list | grep -F '[#MACS]'` finds a repo's items
- **Titles say what is wrong, or what should change** (the human, 2026-12-01): a bare outcome reads as if it's already true
  - a bug names the problem ("The water is leaking")
  - an enhancement says what should be ("Every link should be the standard blue") or what to do ("Slow the shell's cog")
- **Kind tags** (the human, 2026-11-21): every item carries one of `bug` (a fault), `enh` (new or better capability that a user or another program sees), `imp` (an internal improvement: refactor, docs, tests, tooling, process) or `job` (a job for the human to do by hand), plus `ux` when it improves his experience as a user and `ui` when it is visual (the human, 2026-11-24); set with `pbl-tools tags --id ID --add TAGS` when the item is filed
- **App tags** (the human, 2026-12-22 11:39+11:00, through flow-lead: FXMacroscope and FXIsoscope drift apart when a change is made to one only): every item filed from then on carries one of `app-macroscope`, `app-isoscope`, `app-both` or `app-neither`
  - **Both** means the same idea in each app, not necessarily the same code: the item gets a part for each (`macs` and `isos`), as any item in several repos does
  - **Who sets it:** whoever files the item; the analyst checks it, and the analysis reviewer makes a missing or doubtful one a finding
  - **Clear:** set it
  - **Likely, not certain:** set it, and tell the human what was chosen and why, in one line, through `wow/flow-lead`
  - **Genuinely ambiguous** (two or more about equally likely): ask the human, through `wow/flow-lead`, as one question
  - **Going forward only:** no sweep of older items, and no work now to bring the apps into line
- **Stage queues** (the human, 2026-12-06 13:27 to 13:42+08:00, item 051737; [the design](../../../docs/designs/2026-12-06-stage-queues-design.md)): a queue per stage, and every open item in exactly one
  - the stages, in order: analyse, review analysis, design, review design, review arch (only `crossing` items), code, review code, build test, test, review test, human review, regression, build release, publish, install, switch over
  - an item carries one stage tag, `<stem>-todo`, `<stem>-doing` or `<stem>-done`, the stem being the stage's name with hyphens (e.g. `review-code-doing`, `switch-over-done`), after its repo tags
  - `done` holds an item that finished the stage and isn't yet moved on
  - switch over is the new version in use; passing it closes the item (status `done`) at once while advance on switch over is on (off: it waits), with no wait for the human to try it (124409)
  - **Nothing leaves the queues before then** (the human, 2026-12-06 20:14+08:00: "don't remove it from the backlog queues... until we've switched over"): the board and the chart show what finished
  - **The exception: an item with nothing left of its own** (the human, 2026-12-09 22:31+08:00: "you can have a standing rule that if that's the case you can close the item"): when every part of it has gone to other items, or been agreed with the human as not needed, close it (`queues.py close`) without asking; note which items took each part
  - **Any stage, in any order:** an item may go back (a failed test returns to code) or skip (clear work starts at code), but not past a start that would be refused (084707)
  - **A review that asks for changes sends the item back** (the human, 2026-12-06 23:20+08:00): an in-stage review (review analysis, review design, review arch, review code, review test) moves the item to the previous stage's `todo` (`stage-move` send-back; review arch sends back to design), the earlier role fixes it in `doing`, and it moves forward to the review again
    - the stage always shows who is working on it
    - for an immediate item the `todo` is no wait, so a round costs no queue time
  - **Push everything through, a pipeline never batched** (the human, 2026-12-06 23:21+08:00), every agent, the leads included: the rule is in [ways-of-working.md](../../../docs/ways-of-working.md), "Order and pace"
  - **When the human and you seem to see different things** (the human, 2026-12-07 18:19+08:00): look at the chart first, and make the data right and the chart right; an item's stage must match what is really happening (e.g. no `build-doing` without a held build slot)
  - **Priority orders every queue, and finish first** (the human, 2026-12-06, 143820 and 19:42+08:00: "if something's close to being done then we do that first"): the rule, for items, build slots and mail alike, is in [ways-of-working.md](../../../docs/ways-of-working.md), "Order and pace"
  - **`immediate`** heads every queue; only the human sets it
  - **The roles:**
    - **analyse** is done by an analyst for an enhancement and an investigator for a bug
    - **each ends up with its own arch role:** how it is started is in the coordinator role's "Testers, analysts and investigators"
    - tester: checks in the test stage that the item does what was asked; a test reviewer checks the results
      - **It reruns nothing the build ran** (the human, 2026-12-07 08:30+08:00): the rule is in the `tester` role's `AGENTS.md`
    - **publisher** (the human, 2026-12-06 22:17+08:00, 141722): only builds the release, publishes, installs and switches over; for FXMacroscope and FXIsoscope it passes the question to tech-lead before installing; an open publish threshold is his yes to publish, with no ask (the human, 2026-12-11 22:33+08:00: "why wouldn't we? Publish gate is open, just not the install gate"); `arch/coord-release` still mails the engineer ("test and release", the tag)
    - **every role moves its own item's stage** (the human, 22:14+08:00: "not finished their job until they have updated the status"): `stage-move start` on starting, `stage-move pass` with a one-line note on finishing; a reviewer sets the outcome; the `arch-coordinating` skill's "Every role moves its item's stage" has the detail
  - **Held items:** the tags `needs-human` and `pause` hold an item where it is
    - neither counts toward the limit, even in `doing`, so others can start
    - **a paused item in a `doing` rests in the `todo` of its own stage** (094902): never force it back into `doing`; `queues pause ID --clear` leaves it in that `todo`
    - **`needs-human` only when the human is needed now** (the human, 2026-12-11 22:10+08:00: "something should only be flagged needs human if it needs human at that moment"): set it only when the item can go no further without him at that moment; never ahead of time, or so he "may overrule" defaults taken; clear it as soon as the item can move without him
  - **Who moves an item:**
    - to its stage's `doing` and `done`, and a send-back (a reviewer's fixes, a tester's failure): the agent doing it, with `stage-move`
    - `stage-move` moves only the agent's own item, within its own stage, or a send-back to the earlier stage's `todo` its role's row names (in the `arch-coordinating` skill's roles table)
    - on to the next stage, and every hold: the coordinator of its stage, with `queues.py move`
    - tech-lead moves it only to its first stage, and on the human's word
  - **The plan sequences, the stage gives the status:** an item's plan holds each step, its owner and its "after"; its stage tag holds where the item stands
- **The rest of the stage queues** (entrances and limits, the board, the hourly check, small items, items in several repos, switch over, parked work): the role files of leadarch and the coordinators; the regression run, shutdown and the overnight rules are in the `arch-coordinating` skill


## Mail: who mails the leads, and which mail is low

- **Why:**
  - The human, 2026-12-06 (114029): lead-arch stops coordinating, so only the coordinators mail it
  - 2026-12-14 11:12+08:00: a hand-off is never low (064808)
- **Measure (proposed):** no mail reaches a lead from an agent other than a coordinator, and no low mail waits more than 15 minutes

- Moved verbatim from arch's `AGENTS.md`, "arch's standing agents" (161440)

- **Who does what:** `arch/tech-lead` (Tech Lead) talks with the human about designs and items, and files items; `wow/flow-lead` (Flow Lead) owns the board, stalls, held agents and the build queue (macrospace `AGENTS.md`, "The two leads"); each coordinator (`arch/coord-analysis`, `coord-design`, `coord-code`, `coord-release`, `coord-macs`) owns its stages' queues and keeps them moving (no whipcracker since 2026-12-09, 093539); `arch/watcher` checks that the harness environment is healthy (agents, shells, mail, processes, builds, logs, usage), never moves an item, and mails the owner each of its rules names (124631); there is no standing `arch/reviewer` or `arch/engineer` (the human, 2026-12-12 22:46+08:00): each item's own reviewer reviews its code, `arch/coord-design` starts a `bli-ID-arch-reviewer` for an item analysis marked `crossing`, and `arch/coord-code` starts an `arch/lead-eng` only while two or more arch items are in code
- **Tiers and the long text** are in your role file: `leadarch`, `coordinator`, and the others; every started arch agent has a role
- **Every arch agent commits and pushes its own files** (the human, 2026-12-06 21:53 and 21:59+08:00, 135946): with `git-commit` `paths` and `push`
  - **When:** its piece of work is done (a design ready, a review written, a stage moved), never per mail
  - **Never `all`:** name every file; in the main checkout, stay on `main`; an engineer in its own worktree commits on its branch
  - **In arch this overrides** the `fx-agents-start` skill's "never stage or commit", for the agent's own files only
  - **Its files** are those it wrote, and those its own notes and moves touched: the item files (`queues.py note`, `move`), `docs/plans/` and `_index.md`
  - **The queues tool** commits its own item-file changes (priority, pause, needs-human, note, drop, close, split, push, new), each alone and named; an agent commits only the files it wrote itself
  - **The retire run,** not coord-code's hourly commit, commits the item files and `_index.md` changed by stage moves, as one commit named Queue moves
  - **`arch/coord-code`** also commits, when its hourly check wakes it ("sit uncommitted"), what is left of the board, the chart, `docs/queues/`, the item files, the plans and `_index.md`, so nothing stays uncommitted
  - **No "Please commit" sections,** and no reply with a hash: a report names its commit instead
- **Which mail is low** (the human, 2026-12-06, 135629; corrected 2026-12-10, 121859): mark it `low` only when the recipient need not act on it at all within minutes
  - **why:** low mail no longer wakes an agent (075435, 075436), so a coordinator that slept on a low "published" mail left three items idle for 11 minutes
  - **low:** every copy, and a true FYI nobody acts on: a lead's threshold and rule notes, a digest, a heartbeat
    - **the exception:** `arch/lead-assistant`'s digest to tech-lead is normal, so it wakes tech-lead (the coordinators' hourly digest stays low)
  - **normal:** any mail whose recipient moves an item on or starts its next step: an engineer's "done, untested" (the reviewer or coordinator moves it), a review verdict or a test reviewer's pass to a coordinator, a published or stage-finished report, a request, a question, an answer someone waits on, a failure, and anything about an immediate item
  - **when in doubt, normal:** a stalled item costs more than a merged turn
- **Mail between the standing agents** goes to the full address (`arch/lead-assistant` for normal mail to tech-lead, `arch/tech-lead` for low, `wow/flow-lead` for Flow Lead, `arch/coord-code`); plain `arch` reaches `arch/coord-code`
- **Normal mail for tech-lead goes to `arch/lead-assistant`** (053320), low mail to `arch/tech-lead`
  - **the assistant** passes at once what cannot wait and gathers the rest into one digest at most every 10 minutes: its rules are in `roles/lead-assistant/AGENTS.md`
  - **tech-lead answers a forward** with `mail-send` to the sender the forward names, never a reply
- **Only the coordinators mail the leads,** and only for:
  - **Flow Lead (`wow/flow-lead`), directly, about flow a coordinator can't clear** (093844): a stall, a held agent, the build queue, a threshold or limit in the way
  - **Tech Lead (through `arch/lead-assistant`), for the rest:**
  - an item that waits on the human, and is immediate, or high and waiting before code, or at any priority in code or a later stage (the human, 2026-12-07 15:46+08:00); for an immediate item the mail is `urgent`
  - a stuck item whose cause is not flow (a design, a rule, code)
  - a preview open on the human's Mac (110446): the engineer mails the coordinator, the coordinator mails tech-lead (`urgent` when the item is immediate), and tech-lead tells the human
  - **an hourly digest, to Flow Lead** (the human, 2026-12-10 16:31+08:00, 075355: yes to option B, so the lead can talk with him undisturbed; to Flow Lead since 093844): one `low` mail, at most once an hour and only when it has a line, holding everything else the leads may want to know and nobody must act on at once:
    - a stage finished, an item installed or switched over, a coordinator's own state
  - nothing else goes to a lead: no mail per event, and no milestone mail when an item switches over
- **Everyone else mails the coordinator of the item's stage,** never a lead (075355: repo agents were 87 of the mails lead-arch got in three days): designers, reviewers, engineers and every repo agent; a brief names that coordinator as the one to reply to; a lead's mail from a repo agent is answered with a one-line pointer to its coordinator, once


## The roles, and who is clear about what

  - **The roles, the rest:**
    - human (the human, not an agent role): sets the rough why and what, the very rough how (if at all) and the very brief check (if at all)
    - analyst: clarifies the desired outcomes (the why) and the desired functionality (the what) (an investigator does this for a bug), and recommends a priority, with its reason (the human, 2026-12-06 19:39+08:00); only the human applies it
    - designer: the UX design, very clearly; and the high-level tech design, clearly
    - engineer: the low-level tech design, very clearly; then the actual code, extremely clearly, and the test results, extremely clearly
    - reviewer: checks the analyst's, designer's and engineer's work in its column: the desired outcomes, the functionality and UX design, the high-level and low-level tech design, the actual code, the test results

    | Role     | Why should we do anything? | What should we do?                              | How should we do it?                                         | Let's do it!                  | Have we done it?               |
    | -------- | -------------------------- | ----------------------------------------------- | ------------------------------------------------------------ | ----------------------------- | ------------------------------ |
    | Human    | Rough                      | Rough                                           | Very rough (if at all)                                       |                               | Very brief (if at all)         |
    | Analyst  | Clear (desired outcomes)   | Clear (desired functionality)                   |                                                              |                               |                                |
    | Designer |                            | Very clear (UX design)                          | Clear (high-level tech design)                               |                               |                                |
    | Engineer |                            |                                                 | Very clear (low-level tech design)                           | Extremely clear (actual code) | Extremely clear (test results) |
    | Reviewer | Review desired outcomes    | Review desired functionality / Review UX design | Review high-level tech design / Review low-level tech design | Review actual code            | Review test results            |


## No gates, and what is always the human's

- **Why:** the human's dated lines below (2026-12-13, 124405)
- **Measure (proposed):** his questions per item released fall, and no item waits on him to move on

    - **No gates** (124405; the human, 2026-12-13): each stage's "Done when" does what the gate agents did, and an item at a `done` moves on without a decision
      - **a recommended priority** is not applied by an agent: only the human sets priority
      - **a question for the human** goes through tech-lead, once, as a yes or no (124408)
      - **who acts:** the reviewer who finds one of these sets `needs-human`, and the question goes through tech-lead (124408)
      - **always the human's** (the human, 19:24+08:00: "exactly what you've said"): a job for him, a fact only he knows, a talk he asked for, anything to do with security (approvals, the sandbox, any new unsandboxed behaviour: he approves each new kind once, such as a new safe script, and sees every instance in the audit log or an approval), a rename he must agree, a reversal of a choice he made, a pause, or `immediate`


## Switch over, small items, items in several repos

- **Why:** the human's dated lines below (2026-12-06 13:56+08:00, 2026-12-07 11:29+08:00)
- **Measure (proposed):** no item closes before it is live

  - **Switch over** (the human, 2026-12-06 13:56+08:00): the moment the new version is in use
    - **FXMacroscope** (the human, 2026-12-07 11:29+08:00: "things can sit in switch over to do, but we don't actually do them until I restart"): once installed, the item moves to `switch-over-todo` and waits there; nobody chases it; when the human says he has restarted FXMacroscope, move every waiting macs item to `switch-over-done`; for a split item, the waiting items are its children, and the parent moves only when its last open child does (162149)
    - **FXIsoscope:** installing on his phone is the switch-over, asked first ("Installing isos")
    - **the command-line programs:** an agent's next start picks them up, so install moves the item straight to `switch-over-done`
  - **Small items** (the human, 2026-12-06 21:41+08:00, 135628): an item that is one repo, clear, low risk and about one plan step takes a lighter path
    - it skips analyse, review analysis, design, review design, review arch and review test; the repo's reviewer alone reviews it
    - whoever files it at `code-todo`, or `arch/coord-analysis` before an analyst starts, sizes it with `queues.py size ID small --note WHY`; when in doubt, it stays full
    - any agent that finds it isn't small asks its coordinator to send it back to the full path; a security sign also sets `needs-human` at once
    - the `arch-coordinating` skill's "Small items" has the rules
  - **An item in several repos** (the human, 2026-12-06 13:56+08:00): one item through analyse and design, with every repo's tag
    - Split into tasks only parts with no value alone: a part with value alone is its own item (see [wow-design, "Items"](../../../../fx-agents-wow/docs/wow-design.md))
    - Items that make sense to code, test and build together may form a cluster, its head tagged `cluster` (`split` refuses a cluster)
    - at code, `queues.py split ID REPO...` files a task per repo, tagged `parent-<ID>`, at the item's priority, each starting at `code-todo`
    - the board makes the split and starts the tasks (the human, 2026-12-17 14:00+08:00, 053826); until 053826 ships, `arch/coord-code` does it by hand
    - `arch/coord-code` coordinates the tasks, in place of a lead engineer
    - **`by-hand`** is the tag that keeps an item for coord-code: the board neither splits nor starts it, at any repo stage
      - fill mails coord-code every 50 minutes while a by-hand item sits at a free place (175813, 115147), and the place goes to the item below
      - it is set for parts that can't be built apart (one engineer, worktrees in each repo), and for any item that waits only on other items (never a pause: coordinator role, "A wait on other items is never a pause")
      - **A later part starts at once** (the human, 2026-12-18 17:27+08:00: "Especially for a ... set of related backlog items, maximum parallelisation, please"):
        - every repo part of a high-and-above item is split and started now, within the code limit, top first; it doesn't wait for the earlier part to merge
        - a later part codes against the earlier part's pushed branch, and goes through code review as usual
        - it then waits `by-hand` in `build-test-todo`, with a Plan line naming the release it waits on; once that release is out, it moves its pin to it, rebuilds if needed and goes on
        - it is held before code only when the earlier part has no pushed branch yet to code against, with the reason in a Plan line
      - the sweep lifts the wait at install, when the release a task waits on is out (or, for a hold before code, when the earlier part's branch is pushed)
      - the split writes each new task a "Siblings" Plan line
    - each task moves on its own; its dependencies on the others are text in its body, for agents' judgement
    - the item closes when its last task closes, unless it is held, and then it stays open until the hold is lifted
    - **an item with tasks sits at its least advanced task's stage** (the human, 2026-12-06 23:02+08:00), and is not flagged `needs-human` unless it waits on him itself; each task's move moves it, and `queues check` names a lag
      - an item tagged `pause` or `needs-human` keeps its stage
      - a task's move says it left it, and `check` offers no move for it
    - an item already past design before the switch to queues stays one item, in the stage of its least advanced part


## The board, the chart and the waiting table

  - `queues.py watch` is retired: never start it
  - the board, [backlog-board.html](../../../docs/queues/backlog-board.html): every item in progress, by name, in its stage's column
  - the chart, [backlog-queues.html](../../../docs/queues/backlog-queues.html) (the svg and png beside it are agents' copies): the number of items in each queue
  - **They must match the plans** (the human, 2026-12-02 19:16+08:00: he judges progress from the chart, and a stale one caused his concern): when the human asks about progress, or seems concerned about it, first check every open item's stage against its plan's step states; fix any that lag and redraw before answering
- **"Update the board"** (or the chart) (the human, 2026-12-02 to 2026-12-06):
  - first `uv run scripts/queues.py check`, and act on each line it prints
  - move any item that lags (`queues.py move ID STAGE --note TEXT`); never close an item at `switch-over-done` while advance on switch over is off (coordinator `AGENTS.md`, "Never close an item at `switch-over-done`")
  - the board redraws itself; `uv run scripts/queues.py board` only when the board loop is down
  - link him `[backlog-board.html]($/docs/queues/backlog-board.html)` and `[backlog-queues.html]($/docs/queues/backlog-queues.html)`, never the markdown
- **The waiting table** (the human, 2026-12-04): regenerate the file, don't type it
  - `uv run scripts/backlog.py table --tag needs-human --out docs/queues/waiting-items.md --title "Waiting items" ID...`
  - it writes the markdown and renders the HTML beside it; reply with links to both
  - give the ids in topic order, so related items sit together; with no ids it sorts by priority
  - it selects by tag `needs-human`, since status `waiting` is gone (2026-12-06)


## An item waiting on the human steps aside

- **Why:** wow-design "Getting there", step 2 (the move the human started 2026-12-13 20:18+08:00, "let's do it", 164832) (124406): an item waiting on the human must not hold up the items behind it
- **Measure (proposed):** no item behind a flagged one waits because of it

- **An item waiting on the human steps aside, and other items move past it** (wow-design, "Getting there", step 2; 124406; replaces "Nothing parked for the human waits unasked", the human, 2026-12-07 14:41+08:00):
  - **steps aside:** a flagged item counts toward no limit and is never pulled, so no item behind it waits because of it; it keeps its place and heads its queue again when the flag comes off
  - **flag it:** whoever parks work for the human (an approval run, a hands-on step, a decision) sets `needs-human` on its item at once, with a one-line question in its Plan, even when the item stays in `doing`; a `doing` item with parked work and no flag is a fault its stage's coordinator fixes
  - **tell tech-lead:** the coordinator mails tech-lead the line, `urgent` when the item is immediate
  - **only the lead asks him** (124408): every other agent passes its question to the lead that owns it ("The two leads"); none asks the human itself
  - **once, as a yes or no:** the lead reads the item's Plan for his answer first, then asks one question ending "(Y/N)", as its own question at the top of its reply, when he is there to answer; never again a question he has answered or its Plan holds
  - **asked again only if still needed:** before asking again, the lead reads the item's Plan and state; if it can move without him or he has answered, it clears the flag and asks nothing
  - **when he asks about an item, lead with what it waits on:** if any part of it waits on him, the answer's first line says so and asks for his go; never "it's running" or "waiting on agents" while part of it is parked for him (the human asked about 071628 in test doing again and again that afternoon, and was never told its outside runs waited on him)


## Plans, closing and working style

- **Why:** the human's dated lines below (2026-11-26, 2026-11-29, 053629)
- **Measure (proposed):** each plan step shows a state, and an item closes at switch over while advance is on

- **A plan per item, or per group of related items** (the human, 2026-11-26): `docs/plans/YYYY-MM-DD-slug.md`, with each step's state and "after"
- **Small steps, each with a state** (the human, 2026-11-29, 053629): every step is about 30 minutes of work, with its `State` in the plan; each coordinator's bar shows its unhandled mail (the human, 2026-11-30; the `arch-coordinating` skill, "The plans")
- **Claude Code throughout** unless the human says otherwise; the pacer sets the speed
- **Closing an item** (the human, 2026-11-22: "once you think it's done, it's done"): it closes when it goes live: passing switch over closes it while advance on switch over is on (124409; off: it waits); never hold it for his check, and a fault he finds in use is a new item
- **"What's waiting on me"** (the human, 2026-11-26 and 2026-12-06 13:46+08:00) is `queues.py needs-human`: the flagged items, by stage, then priority; paused items are left out
- **Pins and wire changes:** fx-microprotocol and fx-scopekit are pinned by tag, so a client's pin move is its own request; a wire change ships its decoders first
- **The repo agents write to each other directly** only about code (questions, rerouting); releases, new work, wire changes and anything across repos come through arch
- **Report to the human** at each milestone, and whenever something is stuck: a refusal, a repo that hasn't replied
- **Throughput techniques** are gathered in [maximising-throughput.md](../../../docs/maximising-throughput.md) (the human, 2026-12-03)
- **Maximum parallelisation, always** (the human, 2026-11-15; attended or not): every request whose dependencies are done goes out at once, paced only by the usage figures (the build queue holds back only the builds); still never two overlapping requests to one repo
- **Write ahead, build later** (the human, 2026-12-02 19:08+08:00: "a lot of code still to be written... don't know why they're all sitting there"): a step whose "after" is only another step's review or release is sent at once, written and reviewed now; only its build waits for the "after"
- **Push everything through** (the human, 2026-11-15: "Don't wait for me"): send releases as soon as a change is reviewed, plan and send the next step at once, and keep idle repos on backlog work; the leads ask him only for decisions that are truly his
- **UX decisions take the designer's defaults** (the human, 2026-11-26: "for UX topics, let's go with designers defaults in general"): a design's open UX questions go ahead on the designer's recommended option without waiting for him; tell him what was chosen, in the report, so he can overrule it


## Tiers: Sonnet by default

- **Why:** the human's dated lines below (2026-12-06 21:42, 135633)
- **Measure (proposed):** the share of units on Opus falls well below 78%

The human, 2026-12-06 21:42 and 21:53+08:00 (135633): about 78% of the day's units were on Opus, which uses the weekly limit fastest.

- **`medium` (Sonnet) for every role,** standing or transient:
  - the coordinators
  - every repo's engineer, the big repos' too
  - designers (single-repo designs only), analysts, investigators, testers and publishers
- **`large` (Opus) only for:**
  - `arch/tech-lead`: it talks with the human (the human, 2026-12-07 07:02+08:00: "standing rule is you're on Opus")
  - the architects (`arch/architect-N`): the arch-level designers, used only for designs that span repos, never for a single-repo design (the human, 2026-12-07 10:38+08:00)
  - the per-item architecture reviewers (`bli-ID-arch-reviewer`, started by `arch/coord-design`; no standing `arch/reviewer` since 2026-12-12 22:46+08:00): they review changes across repos, and are the backstop that shows whether Sonnet slips (the human, 10:41+08:00: "I think maybe they should stay [on] Opus too")
  - every reviewer, of analysis, design, code and test (the human, 2026-12-13 00:28+08:00, 114028: Sonnet does each stage's work, Opus reviews it)
- **The principle** (the human, 2026-12-07 10:34 and 10:38+08:00: "Anything that's working within a single repo is sonnet, and then anything that's working at the architecture level or so across repos ... or at the gate level then that's opus"):
  - every engineer in a repo's microspace is on `medium`, and every reviewer on `large` (114028)
  - at the arch level, everyone else is on `medium`: the coordinators, analysts, investigators, designers, testers and publishers
  - until 121341 lets agents be renamed, a designer on a cross-repo design is an architect in all but name: it switches to `large`
- **The `coding` and `review` roles carry their tier in `config.toml`** (164853, the human 2026-12-14 10:44+08:00): `medium` and `large`; a start of those roles passes no tier, and a pin (the human's `/tier`) overrides it only on his word
- **Pins outlive this rule:** an agent started before it kept its old tier, so an agent may run on a tier its role no longer gives; check `list-agents`, not this table, for an agent's tier
- **This overrides** the "Usual tier" column of the `fx-agents-start` skill's roles table, until that is updated
- **Moving a role back to `large` needs evidence,** for that role, before and after the move to Sonnet:
  - more fix rounds per item
  - more failed builds
  - a bug found later that its review passed
  - or the human's impression ("if you all of a sudden seem really stupid")
- **Check after about a day of work:** arch reports to the human, role by role, what the evidence shows
- **How a tier changes:**
  - it is pinned in the agent's own `meta.json`, which only the harness writes
  - `/tier NAME` changes it: the human types it in the agent's transcript, or the agent calls the `tier` tool itself
  - `start-agent`'s `tier` sets it only for a new agent; a resumed one keeps its pin


## Reviewing the repo agents' code

- **Why:** the human's dated lines below (2026-11-14, 2026-11-21)
- **Measure (proposed):** send-backs don't rise as the doing roles move to the smaller model

The human, 2026-11-14: the repo agents run on Sonnet to save usage, and arch (on Opus) reviews what they make; since 2026-11-20 that was `arch/reviewer`; since 2026-12-12 22:46+08:00 (the human) there is no standing `arch/reviewer` or `arch/engineer`, and each item's own code reviewer reviews its code.

- **A reviewer in every repo** (the human, 2026-11-21, so reviews run in parallel): each repo's microspace has a standing `<code>/reviewer` beside its `<code>/engineer`, the reviewer on `large` and the engineer on `medium` ("Tiers: Sonnet by default", 114028; until 2026-12-06 every reviewer, and the engineers of `macs`, `isos`, `maha` and `miha`, ran on `large`); a coordinator hands it each "done" reply of its repo; it mails its findings to the engineer and replies with its verdict (passes, or the fixes asked for) in the thread it was handed, so the verdict reaches whichever coordinator handed it; it edits no code and commits only its own review files and notes, and runs no builds or tests; it stays active between mails and never calls `end-agent`
- **Only an item marked `crossing` gets an architecture review** (the human, 2026-12-13, 164846): analysis tags an item `crossing` when it crosses subsystems (a wire type, a config format, more than one repo, or a design question beyond the repo); the review is the queue stage `review-arch`, after `review-design` and before `code`; any other item goes from `review-design` straight to `code` and waits on nothing
  - `arch/coord-design` starts a per-item architecture reviewer, `bli-ID-arch-reviewer` in arch, on tier `large` (Opus), role `review`, for the design's fit with the architecture and the other repos; it mails its findings to `arch/coord-design` and is retired with the item's other agents (the human, 2026-12-12 22:46+08:00)
  - a review that asks for changes sends the item back to `design-todo`

- **Engineers and reviewers talk directly** (the human, 2026-12-02 18:16+08:00, to cut the relays):
  - the engineer mails "done" straight to its repo's reviewer, with `arch` copied
  - the reviewer mails its findings to the engineer, and its verdict to both
  - a pass is the engineer's go to build (Swift), never to merge: the branch is merged into main only after its review test passes (124410)
  - fix rounds run between the two alone, with `arch` copied on each verdict
  - `arch/coord-code` still sends each new step and each test request, and keeps the plans and the items' stages from the copies; `arch/coord-release` sends each release
- **Builds are expensive, so review is time well spent** (the human, 18:16): review hard before a build, so that no build only finds a bug and needs another
- **When:** after each "done" reply, before the step is marked done and before its release; a next request to that repo that doesn't build on the code under review goes out at once, and the findings follow in the first thread
- **More than one waiting:** each architecture review has its own `bli-ID-arch-reviewer`, so none queues behind another
- **Read only that request's commits,** read-only in the repo: `git -C REPO log --oneline` and `git -C REPO diff --stat A..B` first, then the diff of the files that matter (`git -C REPO diff A..B -- PATH`); skip generated files, lock files and most test bodies
- **Check:** it does what was asked; it fits the architecture and the wire protocol; edge cases and error handling; the docs kept in step with the code; the tests really test the change; a bug fix comes with a test that failed before it (the human, 2026-11-29: reproduce a bug before fixing it; the rule is in the macrospace `AGENTS.md`)
  - **A new facility** (090011): does the change add or change something an agent can use (a tool, a context line, a request)? If so, the tool's description or a skill in fx-microskills covers it: name which
- **Findings:** reply in the same thread with specific fixes; the repo stays the running agent until they're done; batch small nits into one message, or leave them out
- **Record it:** mark each row of the plan reviewed, or name the fix request's message id

