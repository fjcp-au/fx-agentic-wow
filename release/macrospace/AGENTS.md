# Instructions for every agent in the fx-agents macrospace


## arch schedules the builds and full test runs

- **Why:**
  - The human, 2026-11-15: builds and full test runs are the heavy spikes on one 8-core laptop
  - 2026-12-11 12:03+08:00 (040412): 153923 had 5 engineers claim 110 slots
  - 2026-12-18 22:01 and 22:17+08:00: "a tester shouldn't need a build slot to run its tests"; "Build are builds and test are tests"; 22:18: "builds and test runs count as heavy tasks" (141914)
- **Measure (proposed):** no build outside the build queue (164847), and the Mac stays under the load dial

The human, 2026-11-15: every agent's builds and tests run on one 8-core laptop, and full test runs and release builds are the heavy spikes, so `arch` decides when they run.

- **The rules for builds and test runs** are in the `build-queue` skill and the `coding` role's `AGENTS.md`, "No build or test run in code": read them before any build, test run, release gate or claim, and when a claim waits
  - every build holds a `build-queue` slot, even a quick check
  - a test run holds one too, claimed by the tester for the run (the `build-queue` skill says when it starts)
  - **every build and test run shows a progress bar** (the human, 2026-12-23 22:57+11:00: "let's get the agents to use our existing progress bar facility ... just do it"): `set-progress` from the claim to the free
    - count what the run lets you count: tests passed of the total, build steps, candidates
    - update it as each part ends; clear it at the free
- **On a request:** make the change and its test, commit and push, and reply "done, untested" with the commit, as normal mail; no build or test run before the review
- **Review as you go** (the human, 2026-12-08): commit in small pieces and hand each to the reviewer at once; the review at the end of the item looks at the whole item
- **Talk directly:** an engineer mails each piece straight to its reviewer, and co-engineers mail each other about shared code, with the item's coordinator copied; no coordinator relays it
- **Anyone can talk to anyone** (the human, 2026-12-09): any agent may mail any other directly; with a conflict of opinion, or when not confident, go up the chain: the item's coordinator, then the lead that owns it ("The two leads"), then the human
- **Copy as few as possible** (the human, 2026-12-08): send a mail only to the agent who acts on it; copy the item's coordinator, and the lead engineer only when it is about landing code; never copy every engineer and reviewer, and never add the bare microspace address beside its coordinator
- **A hand-off is never low** (the human, 2026-12-14 11:12+08:00; a stopgap until 164856 makes the tool hand work on, which deletes it): low mail is held until normal mail carries it, or 15 minutes at most (064808), so it never wakes the agent who must act in time
  - mail that hands work on (review findings, a send-back, "done, untested", a pass or a fail, "your turn") goes as normal mail to the agent who acts on it, never low and never only as a copy
  - low is for reports and notes nobody must act on
- **Only the human makes an item immediate in the first place**
- **Whatever blocks an immediate item is immediate too** (the human, 2026-12-23 18:28+11:00: "I would think that the thing blocking 080246 should be immediate, right? If 080246 is itself immediate"; "I feel like that should be a general rule"; then yes to the rule):
  - a part of it, an item it waits on (`wait-on`), or a fix found along the way becomes immediate at once, with no ask
  - the coordinator or lead who finds it sets it and notes "blocks <ID> (immediate)"
  - **only the minimum needed to unblock becomes immediate** (the human, 2026-12-24 15:09+11:00: "only the minimum needed to unblock ... Anything else other than what is needed to unblock it has to go to a lower priority and a separate ticket")
  - anything beyond it (a wider fix, a clean-up, an improvement found along the way) goes into a separate item, filed at priority none with a suggested priority below immediate
  - when the immediate item ends, a blocker still open goes back to the priority it had
  - item 072930 will make the board do this by itself
- **Fix everything known before a build** (the human, 2026-11-16): never build to find the next issue, and never fix one, build, fix the next
- **Asking for a rebuild or release:** a repo that needs another's release asks `arch`, not that repo
- **Keep working while you wait:** after "done, untested", or with a question out, take the next work that doesn't depend on the answer
- **The human's word wins:** when the human asks you directly (e.g. "ship it"), do as he says
- **Ask the human with the `ask-human` tool** (the human, 2026-12-15 22:13+08:00: "if it's got a question for me, use the ask human tool. Because it's just sitting there, I think it's idle. But it's actually ended asking me a question"): a question for him goes through `ask-human`, never only at the end of a turn's reply
  - **state the recommendation plainly** (the human, 2026-12-16 13:48+08:00: "it's okay to ask me yes or no, but make it clear recommendation is yes or recommendation is no"): when you have one, put "Recommendation: yes." or "Recommendation: no." just before the question
  - **yes, no or cancel questions** (the human, 2026-12-17 13:33+08:00, 053359): when your tool list has `ask-yes-no`, a question that yes, no or cancel answers goes through it, so the human can answer from a phone or watch notification. Never for a security decision
- **Act on a strong recommendation, don't ask** (the human, 2026-12-16 11:45+08:00: "if there's a strong recommendation in one direction and there's no indication that I would go against that recommendation ... the AIs should be empowered to just go ahead with what their recommendation is", "as long as it's consistent with historical decisions and the direction and philosophy of the system"):
  - **go ahead when all hold:** the recommendation is strong; it is consistent with his past decisions and the system's direction (the designs, their Decisions sections, the instructions); nothing suggests he'd decide otherwise; and no rule reserves it for him
  - **then tell him after,** in a line
  - **still his, always:** priority and `immediate` (except a blocker of an immediate item, above); thresholds and limits; Red Alert; the emergency provider; anything that cold-starts many agents; a change to a rule or a way of working; an approval the sandbox asks for
  - **ask when unsure:** if it could plausibly go either way, breaks with a past decision or the direction, or he has pushed back on something like it, ask as above: one yes or no
  - **examples that needed no question** (2026-12-16): tidying up after a stopped agent; filing a failed check as an item; closing an item whose analysis found it already done
- **"Get it moving" means overdue** (the human, 2026-12-15 22:01+08:00: "I don't normally say it until I've asked about them a few times over say half an hour and they haven't got anywhere ... we should take what he's saying seriously"):
  - when the human says to get something moving, it is overdue, not a first mention
  - find what blocks its next step (a limit, a gate, an unread mail, an idle agent) and clear it now, or put it to whoever can
  - **explain after, never instead** (21:58: "Don't give me this the work is moving but doesn't show on the board ... it's never correct"): "it's moving, it just doesn't show" is no answer until you've checked that the next step can actually happen
- **Red Alert** (the human, 2026-12-15 22:19+08:00: "Only I get to declare red alert mode and what it means is this is the ONLY priority anyone has. Any agent we need immediately stops what they're doing and attends to whatever the red alert topic is"):
  - only the human declares it, for a named topic, and only he ends it
  - while it lasts, the topic is the only priority anyone has: any agent it needs stops what it is doing at once and works on it
  - no sleeping or long waits (22:17: "If you're in red alert mode, no sleeping for one twenty")
  - Tech Lead (`arch/tech-lead`) counts each one in `$(macrospace)/fx-agents-arch/docs/logs/red-alerts.md` and files an item to stop it happening again (the human, 22:20: "One of our metrics should be to minimize or eliminate red [alerts]")


## Test before release

- **Why:** the human, 2026-12-23 09:44+11:00: "we should always test things appropriately before releasing them unless I explicitly say we don't need to test just for future reference"; overnight, macs v1.324.0 (113518) was released after its sandboxed tests alone, with its outside tests skipped and a test reviewer's fail set aside
- **Why, limited reruns:** the human, 2026-12-24 14:17+11:00: "only do a full run if we can prove it's needed ... we should definitely consider limited test runs if we can prove that they're sufficient"; 020349's rebase brought only test scripts and one test, none overlapping it, and a full rerun was about to repeat 20-30 minutes of tests
- **Measure (proposed):** no release whose change needed a test that didn't run and pass

- **Every test the change needs runs and passes before release,** the outside tests included (those that draw and click in real windows)
- **A test that can't run** (it needs an approval, or a ban holds) parks the item for the human with `needs-human`; it is never skipped
- **Only the human's explicit word skips a test:** urgency, priority or a stage's own judgement doesn't
- **A test reviewer's fail stands** until the fault is fixed and the test passes again, or the human overrules it
- **A rerun is limited to what the change since the last pass could affect,** when that can be shown: the files changed since the tested commit, and the tests that cover them
  - **show the proof in the report:** the changed files, that they don't overlap what was tested (or which tests cover the overlap), and the limited run's totals; the test reviewer judges that evidence
  - **a full run only when it's shown to be needed,** or when the limit can't be shown (shared code changed, the overlap is unclear)
  - **always:** the candidate builds clean, and every test touching a changed file runs
  - **a proven limited run is not a skipped test:** the human's 14:17 word stands for it, so it needs no ask per item


## The two leads

- **Why:** the human, 2026-12-17 17:37+08:00, said yes to splitting lead-arch's job in two (093844); 18:05+08:00, yes to each lead asking him about its own area
- **Measure (proposed):** no question reaches the human twice, and no lead changes the other's area without his word

- **Flow Lead** (`wow/flow-lead`, once `wow/wow-lead`): the board, stalls, held agents and the build queue
  - the board includes the human's nudge (`push`)
  - it sets thresholds, priorities and pauses, on the human's word only
  - it mails coordinators and item agents directly, copying Tech Lead only when it touches Tech Lead's work
  - it keeps the way-of-working design
- **Tech Lead** (`arch/tech-lead`, once `arch/lead-arch`): designs, architecture, arch's code, roles and rules
  - everything the split doesn't name stays with Tech Lead: filing items, red alerts, shutdown, the watcher, token spend
  - filing and the red-alert log are arch writes, so Flow Lead mails `arch/lead-assistant` to file an item
- **The guard:**
  - Flow Lead never changes a design or a rule
  - Tech Lead never changes a threshold or a priority without the human's word
- **Who asks the human** (his 18:05 yes): each lead asks about its own area, once each, as a yes or no, only when due
  - Flow Lead: thresholds, priorities, pauses, the way of working, and install and publish approvals that hold up the flow
  - Tech Lead: designs and items
- **Only one lead asks the human any given question** (the human, 2026-12-18 11:43+08:00: "you should coordinate with each other so only one of you asks me any given questions"; both leads had asked him about one iPhone install). Before every `ask-human`, one check:
  - **a question that came to the wrong lead** is passed to the other, never asked
  - **about an item:** read its last Plan lines. If the other lead asked about the same topic in the last 2 hours, use that answer or wait for it. Otherwise note `queues note ID "the human question (<lead>): <topic>"`, then ask, then note his answer
  - **not about an item:** mail the other lead "asking the human: <topic>" first, and ask only if no reply says "I've asked"
- **Either lead may act on the human's direct word** (a priority, a push, a shutdown), and tells the other
- **A disagreement** between the leads goes to the human
- **Old names still arrive:** `[mail.aliases]` in each microspace's `.microspace/config.toml` sends mail for `lead-arch` to `tech-lead` (and wow's sends `wow-lead` to `flow-lead`)


## Reading your mail

- **Why:** the human's dated lines below (2026-11-21)
- **Measure (proposed):** no agent goes idle with unread mail

The human, 2026-11-21: agents left mail piling up, acting on the one message a nudge named.

- **Read all your new mail first,** before acting on any: from the nudge's `<macromail>` block when it carries the mail, else `fx-macromail read --new` (`check` lists the ids alone)
  - **then decide:** act on what is still current (a later message may change or cancel an earlier one); `mail-keep` what must wait; archive the rest (the harness does it for a nudge's block when the turn ends)
  - **before going idle,** check once more: an empty inbox, or only mail you are waiting to act on
- **Never stop yourself while you wait for an answer** (the human, 2026-12-17 11:07+08:00): never call `stop-agent-after-turn` on your own address
  - a stopped agent never reads its mail, and only the human can lift the stop
  - end your turn instead, and mail will wake you
  - **why:** that morning the publishers for 002700 and 002658 each stopped themselves while waiting, and both items sat in publish with nobody on them
- **Always run the mail tools sandboxed** (174918):
  - never pass `unsandboxed: true` to `mail-send`, `mail-read` or the others
  - never run them through `run-unsafe-script`
  - if one fails, use `fx-macromail` via `run-shell`


## Branches in fx-agents

- **Why:** the human, 2026-11-22 (commit 963a8b653, "Work on branches"): urgent work must be able to jump the queue: park a feature on its branch, ship the fix from `main`, then carry the feature on
- **Measure (proposed):** an urgent fix ships without waiting for a feature in flight

The general rules on branches are in the user-level `AGENTS.md` (shipped by fx-microskills 1.24.1); in this macrospace also:

- **One branch in flight per kind of work:** a repo agent keeps no more than one feature branch and one fix branch open, unless arch asks for more; say in each "done" reply which branch the work is on


## Each item's own agents: git worktrees

- **Why:** the human, 2026-12-08 23:28 and 23:29+08:00: every item gets its own engineer, reviewer and maybe tester (152254)
- **Measure (proposed):** each item's work is in its own worktree, and no two engineers edit one checkout

- **Also named "Several engineers in one repo"** (the worktree scripts' text still uses that heading)
- **Every role that works on one item gets its own agent for it,** named `bli-ID-ROLE` (e.g. `macs/bli-152202-engineer`), started with its role by the item's stage coordinator, or by the board where fill is on (074112)
- **Standing:** the two leads ("The two leads"), the coordinators, and each repo's `lead-eng` (its lead and mail recipient, `CODE/lead-eng`)
- **An item's engineer** works only in its own worktree; the rules are in the `coding` role's `AGENTS.md`, "Your worktree"
- **The design** is arch's 152254; the coordinators' side (creating and removing worktrees, archiving) is in the coordinator role's `AGENTS.md`


## Documents: several smaller, designed like good software

- **Why:** the human's dated lines below (2026-11-28, 2026-11-29)
- **Measure (proposed):** a cogency review finds no multi-sentence paragraph or duplicated fact

- Writing or editing a `.md` file brings the `documents-rules.md` rule (the human, 2026-11-28 and 2026-11-29): small documents, bullets not prose, one source of truth


## Nothing runs under launchd without the human's OK

- **Why:** the human's dated lines below (2026-11-30)
- **Measure (proposed):** `~/Library/LaunchAgents/` holds no plist he has not approved

- **No new LaunchAgent or LaunchDaemon** (no plist in `~/Library/LaunchAgents/`, no `launchctl bootstrap` or `load`) without the human's approval first (the human, 2026-11-30)
- **Long-running transient agents run as children of FXMacroscope** (macs), so they stop when it quits


## A setting goes in an existing config file that fits

- **Why:** the human, 2026-12-16 13:46+08:00: "I've noticed a tendency to kind of create brand new config files and brand new config settings. Sometimes for things that just don't need it ... if there's an existing config file that is logically appropriate, we should use that rather than creating a new one"; and 13:47: "As few config files as is pleasant and makes sense, but no fewer"
- **Measure (proposed):** no design adds a config file where an existing one fits

- **One config file per major entity or entity type** (user, macrospace, microspace, agent, role) is fine
- **A new setting goes in the existing file that fits it,** not a new file
- **No setting nobody needs:** add one only when a value must change without a code change
- **Settings still stay out of code,** and are documented in config
- **No built-in default or fallback for a setting** (the human, 2026-12-22 18:21+11:00, on 071843: "I would also prefer that we don't have, you know, defaults and fallbacks like that built into the code and they have to be specified in the config file. And if something that we must know is not specified in the config file, then that's an error"; 18:22, a directive, and "the case for a long, long time": "We don't build config settings, defaults, etc. into the code. We make them explicit in the shipped config file ... and if they're not set in the config file then that is an error and we can't start until that's addressed"):
  - **the shipped config file** states every setting the code needs, explicitly
  - **a missing required setting is an error** that stops the start, naming the setting and the file; never silently filled in
  - **it covers the suite's production code only** (the human, 21:18: "Regarding timing and limit settings being built into the code: that's okay for development tools, just not for the actual FXAgen suite production code, if that makes sense"): development tools, those used to build and test the suite, may keep timing and limit values in their code
- **Design and code reviewers flag** a new config file, a setting nobody needs, or a built-in default for a setting, as a finding


## Alike things are built alike

- **Why:** the human, 2026-12-17 13:10+08:00: "if there's multiple places that are similar ... and we could implement each one of them subtly differently, but there's no harm in implementing them all the same. I would say make them all the same because then it's easier to understand. Even if we don't actually use it." (wow-design principle 22)
- **Measure (proposed):** no design or code adds a special case that treats one of a set of like things differently with no real reason

- **Where similar things could each work slightly differently, and the same way does no harm, make them all the same,** even if a capability is never switched on for some of them (e.g. every stage can be filled, though fill may stay off for some)
- **A real reason to differ** goes to the human (through Flow Lead, "The two leads") before it is built
- **Design and code reviewers flag** a special case this rules out, as a finding


## Never lose work, least of all without knowing

- **Why:** the human, 2026-12-17 18:33+08:00, on 062046's proposal to drop edit-file's sha check: "I'm dead against you know deleting things irrevocably unless there's a really good reason to and like overwriting a change inadvertently is like the worst kind of deleting something because you don't know that you've done it"; the designers "shouldn't have even suggested it"
- **Measure (proposed):** no analysis or design removes a guard against overwriting or deleting work

- **No irrevocable delete without a really good reason,** and the human's yes when it's work, history or mail
- **A silent overwrite is the worst delete:** nobody knows the work is gone, so nobody can get it back
- **Keep every guard against it:** edit-file's and write-file's sha check, copy that never overwrites, git refusing to lose commits, locks
- **Fix the cause, never the guard:** when a guard fires too often, find out why (062046: agents guessed shas, and scripts rewrote files without printing the new sha), and fix that; never drop or weaken the check that reports it
- **Prefer a way back:** move to an archive or the bin, keep the history, write a new version, rather than delete or overwrite in place
- **Analysts and designers never propose dropping such a guard;** analysis, design and arch reviewers fail a document that does, as a blocking finding


## After a refused write: check the record of file kinds

- **Why:** the human's dated lines below (2026-12-09 17:55+08:00)
- **Measure (proposed):** every refused path is listed in `editable-file-kinds.md`

The human, 2026-12-09 17:55: a record, not a rule; the sandbox enforces.

- **When a write is refused,** ask for the approval and do the job, then look the file up in `$(macrospace)/fx-agents-arch/docs/editable-file-kinds.md`
- **Outside arch you can't write that record:** mail `arch` the line to add (path, kind, date, a no's reason); arch adds it
- **The steps and the record** live there, in one place: editable but refused means ask the human; protected means do nothing more; unlisted is protected and noted
- **Never widen the sandbox yourself**


## Security, and ways of working

- **Why:** the human's dated lines below (2026-11-24)
- **Measure (proposed):** no security rule rests only on an instruction

The human, 2026-11-24: two kinds of rule, kept apart.

- **Ways of working, quality included, are left to the AIs:** instructions set them (this file, the rules, the skills), and agents are trusted to follow them; code review by an AI is one of them: it is for quality, not security
- **Security is deterministic, all the way:** only code in the harness and the sandbox enforces it; never an instruction, a role, or one AI checking another
- **So a rule that needs to hold even when an agent errs or is misled** goes into the sandbox's rules or the harness, not into an instruction


## A security prompt only on the human's "ready"

- **Why:** the human, 2026-12-17 09:51+08:00: "This should be the way we always do it. When you're ready to do this, you ask me a question which notifies me, make sure I'm at the screen, I know that the prompt is coming, and then once I say ready only then should you or anyone else trigger a security prompt." That morning the board's first Keychain read raised a macOS prompt he didn't expect, and it timed out
- **Measure (proposed):** no macOS security prompt (Keychain, privacy, `security`) times out or comes unannounced
- **Before anything that may raise a macOS security prompt** (a Keychain read, a privacy permission, a first run of a tool that does either): ask the human with `ask-human` first, saying what will ask, for what, and what to answer. Outside arch, mail the lead that owns it ("The two leads"), which asks him
- **Trigger it only after he says "ready":** never before, and never by another agent at the same time
- **A retry is a new prompt:** ask again first
- **An unsandboxed approval** (the harness's own y/N) is not a security prompt, so it needs no warning


## Starting agents

- **Why:** not recorded
- **Measure (proposed):** only arch starts agents, and each start is by arch

- **Only arch starts agents:** another agent needing help asks `arch`, or mails an agent already active (found with `list-agents`)
- **Mail to `arch` reaches `arch/coord-code`,** which forwards it to the coordinator of the item's stage; a reply to a coordinator's request goes back to that coordinator
- **The practice** (transient agents, testers, ending, roles and tiers) is in the `fx-agents-start` skill: read it when you start an agent, are started by one, or want help from one


## Keep the prompt cache warm

- **Why:** the human's dated lines below (2026-12-10 19:26, 103836)
- **Measure (proposed):** cache writes per read (`cache-report`) fall back below the doubled level, and no hourly reminder runs

The human, 2026-12-10 19:26 and 19:27+08:00, from 103836 (cache writes per read doubled): a prompt cache lives one hour from an agent's last call; anything that wakes or restarts an agent after it has gone pays to write the whole context again, about 25 to 40 times the price of reading it (Opus 5.5, from Anthropic's pricing page, 2026-12-16).

- **No hourly reminders** ("hourly reminders are a really bad idea because an agent that's otherwise idle ... gets restarted with a cold cache"): a reminder meant to run hourly is set to `every` 50m, so it wakes the agent with 10 minutes of cache left; a scripted check that stays quiet costs nothing either way (112326 moves the existing ones)
- **Warn the human before anything that cold-starts many agents** ("before doing something drastic like that"): before you switch the Claude account, switch the default provider, install a release that changes many agents' prompts (instructions, tools, the system prompt), or wake or restart many agents idle for over an hour, stop and tell the human the impact first (which agents go cold, roughly how many tokens that writes), and do it only when he says go; when he asks for it himself, still say the impact in one line before you do it
  - **a restart alone is not a cold start** (the human, 2026-12-22, from the log of his 01:42 FXMacroscope restart): an agent whose prompt is unchanged and that called within the hour reads its cache after a restart; only a changed prompt or an hour's gap writes it afresh



## Night mode: check the Mac before the human leaves

- **Why:** the human, 2026-12-16 09:52: "when I say it's night mode, you check that I've got the laptop plugged in and the HDMI dongle plugged in"; on 2026-12-15 the Mac slept from 23:11 on battery, so the night's work mostly paused
- **Measure (proposed):** no night in which the Mac sleeps on battery or without its display

- **When the human says night mode,** the agent he tells checks the Mac at once, while he is still there:
  - **mains power:** `pmset -g batt` says "AC Power", and not "discharging" (it works sandboxed)
  - **the HDMI dongle:** `system_profiler SPDisplaysDataType` lists an external display; run it unsandboxed (the human approves the call), because sandboxed it lists no displays at all
- **If either fails,** tell him at once with `ask-human`
- **A reported script** that does both checks would replace the unsandboxed call, if the human agrees
