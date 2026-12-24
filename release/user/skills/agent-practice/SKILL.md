---
name:        agent-practice
description: "Use when deciding who starts agents, how transient agents behave, or which roles exist; the practice half of starting agents."
---


# Agent practice

The practice half of starting agents; how the tools work is `fx-agents-start`.


## This suite's practice

The human, 2026-11-19: agents may start agents, for throughput. This is how the fx-agents macrospace does it; a macrospace's or microspace's own `AGENTS.md` wins over it.

- **Only arch starts agents** (its coordinator, `arch/coordinator`): another agent needing help asks `arch`, or mails an agent already active (found with `list-agents`)
- **Mail to `arch` reaches `arch/comms`** (the human, 2026-11-20), which sends arch's requests, handles the replies and schedules the releases; write to `arch` as before
- **A second comms agent** (`arch/comms-2`) may run beside it, each with its own lanes of repos (the plans of the items they cover name them); a repo's agents reply in the thread they were handed, so the answer reaches the comms agent that sent the request, and mail to plain `arch` still reaches `arch/comms`
- **Transient agents** (the human, 2026-11-20): see "Transient agents" below
- **One lead engineer per repo, and an engineer per item,** and no builds or tests but those `arch` schedules
- **A tester, directed by the engineer** (the human, 2026-11-21, for large items with a written spec): arch may start a `<code>/tester` beside a repo's engineer
  - the engineer writes a chunk of code, mails the tester to write its tests (what the chunk does, the spec, the files), and moves on to the next chunk
  - the tester writes the tests in its own `tmp/`, from the spec as much as the code, and mails back the paths
  - the engineer copies them in, runs them in its next build, and commits
  - the tester never edits the repo's tree, builds or runs tests, claims no build slot (the test stage needs none), and asks the engineer, not arch, about the code


### An agent per item

The human, 2026-12-08: "every backlog item gets an engineer, a reviewer, maybe a tester ... Once that backlog item is switched over, the associated agents are retired". The design is arch's `docs/designs/2026-12-08-152254-per-item-agent-subteams-design.md`.

- **Who gets one:** every role that works on one item (analyst or investigator, the reviewers, designer, engineer, tester, publisher), each started with its role so its instructions, rules and skills load
- **Name:** `bli-ID-ROLE`, `bli` for backlog item, the item's 6-digit id, then the role as `start-agent` takes it
  - e.g. `macs/bli-152202-engineer`, `macs/bli-152202-code-reviewer`
  - a second engineer is `bli-152202-engineer-2`
  - the id is the child's when the item was split at code
- **Standing, since their work spans items:** the two leads (`tech-lead` and `flow-lead`), the coordinators, the whipcracker, the gates, and each repo's `lead-eng` as the lead
  - the lead keeps the main checkout, merges into `main`, releases, and takes the mail no item owns
  - the standing repo `reviewer` and `arch/reviewer` retire, and the item's `code-reviewer` does their work
- **Who starts them:** the item's coordinator, when the item enters the stage; the code stage starts the engineer first, and the reviewer with the engineer's first piece
- **They keep the item:** a send-back goes to the same agent by name
- **Worktrees:** an item's engineer works in `worktrees/bli-ID-engineer/`, made by `git-worktree-add` and removed at the merge into `main`; its home is the repo root
- **Between rounds** an agent with nothing to do and no reply outstanding calls `end-agent`, and mail wakes it
- **At switch-over** each writes down what is worth keeping, ends, and is archived an hour later
- **Items under way** finish with the agents they have


### Transient agents

The human, 2026-11-20: a transient agent is an agent started for work that belongs to no item, or beside an item's agents, and can run alongside them.

- **Where transient agents run:** each microspace has its own cap (`agents-per-microspace`, above), so each can hold reviewers and investigators
  - **The usage pacing** counts every agent that is working
  - **In arch:** a transient agent reads the other repos read-only
  - **In a repo's microspace** (`macs/investigator`, `macs/reviewer-2`): it works beside the coding agent, reading, investigating, reviewing and drafting
  - **It mails its findings** to the coding agent, to `arch/comms`, or both, as its task says
  - **It never edits, stages or commits** the repo's code, and runs no builds or tests there (it may commit its own files only where its microspace's instructions say so)
- **Standing in every repo:** its lead `engineer`, not counted as a transient agent; reviewers are per item
- **When the cap refuses a start,** re-task or end a transient agent before asking the human
- **Named by role alone** (the human, 2026-11-21): `researcher`, `investigator`, `designer`, `engineer`, `tester`, `analyst`, `reviewer`, in the order the work runs
  - **A second of a role** for no item (a transient agent) in one microspace adds `-2`, `-3`; an item's agent is `bli-ID-ROLE`
  - **Each role** is defined in "Agent roles" below
- **Pick a tier,** as set out under "Whether to start one" and "Tiers, not models" (a bullet in "Agent roles")
- **Ending them:** when a transient agent has no more work, its starter mails it to end itself (`end-agent`, from fx-microharness 3.3.0) and tells the human
  - **A transient agent on an older version,** or one that doesn't end, is left for the human to close


### Agent roles

The human, 2026-11-21: the roles that proved useful on the macs CPU work. An agent's name is its role (`macs/engineer`); a second of a role in one microspace adds `-2`, then `-3` (`macs/investigator-2`); a refused `name-taken` offers the free one. Only the engineer touches the repo's tree; every other role writes in its own `tmp/` and mails what it finds.

The stage roles split the questions between them (the human, 2026-12-06); the Human row is the human, not an agent role, so the roles table further down has no human row:

| Role     | Why should we do anything? | What should we do?                               | How should we do it?                                          | Let's do it!                  | Have we done it?               |
| -------- | -------------------------- | ------------------------------------------------ | ------------------------------------------------------------- | ----------------------------- | ------------------------------ |
| Human    | Rough                      | Rough                                            | Very rough (if at all)                                        |                               | Very brief (if at all)         |
| Analyst  | Clear (desired outcomes)   | Clear (desired functionality)                    |                                                               |                               |                                |
| Designer |                            | Very clear (UX design)                           | Clear (high-level tech design)                                |                               |                                |
| Engineer |                            |                                                  | Very clear (low-level tech design)                            | Extremely clear (actual code) | Extremely clear (test results) |
| Reviewer | Review desired outcomes    | Review desired functionality<br>Review UX design | Review high-level tech design<br>Review low-level tech design | Review actual code            | Review test results            |

The rows below run in the order the work does (the human, 2026-11-29).

The human, 2026-12-06: roles become open names.

- **One folder each** under `roles/` at any level
- **Each has its own** instructions, rules, skills, tier and tools
- **A name with no folder** loads nothing extra

- **Until miha and maha are installed with the new mitp pin,** set none of the new names on an agent: `leadarch`, `coordinator`, `analysis-reviewer`, `design-reviewer`, `code-reviewer`, `test-reviewer`, `publisher`, `gate`
- **Their rows are the plan:** `reviewer` stays the one reviewer role until then
- **The shipped recipe lines** (`@include .../roles/$(role)/...`) wait for the miha install: `$(role)` is a syntax error before it, and `SYSTEM-PROMPT.md` ships from miha's assets (design change in progress, 135630/135631)
- **`researcher` has no role folder on purpose:** it loads nothing extra
- **Tiers here are each role folder's `config.toml`** in arch (the human, 2026-12-13, 114028):
  - the doers (researcher, analyst, investigator, designer, engineer, tester, publisher) run on `medium`
  - every reviewer and the `gate` run on `large`

| Role                | Standing? | Usual tier | Does                                                                                                                                                                                                                                                                                            | Reports to                                                                          |
| ------------------- | --------- | ---------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------- |
| `researcher`        | no        | `medium`   | looks outside the repo: the web, Apple's and other vendors' docs, other projects, prior art; reports with its sources                                                                                                                                                                           | its starter                                                                         |
| `analyst`           | no        | `medium`   | clarifies the outcomes we are after: makes the why clear (the desired outcomes) and the what clear (the desired functionality), from the outside, as a user would see it; the analyse stage of an enhancement (an investigator does it for a bug), before the designer                          | its starter                                                                         |
| `investigator`      | no        | `medium`   | finds the cause of a fault or answers a question about the code, logs and running system; read-only                                                                                                                                                                                             | its starter, or the engineer                                                        |
| `designer`          | no        | `medium`   | makes the what very clear, as the UX design, and the how clear, as the high-level tech design, as a written design for review                                                                                                                                                                   | its starter                                                                         |
| `engineer`          | lead only | `medium`   | makes the how very clear (the low-level tech design), then does it: makes the code extremely clear (the actual code) and the test results extremely clear, and commits the repo's code and tests; the lead is the one standing engineer per repo, and each item has its own; directs its tester | `arch`                                                                              |
| `tester`            | no        | `medium`   | writes tests for each chunk the engineer names, from the spec as much as the code, in its `tmp/`                                                                                                                                                                                                | the engineer                                                                        |
| `reviewer`          | no        | `large`    | reviews desired outcomes, desired functionality, UX design, high-level and low-level tech design, actual code and test results of each "done" change, read-only, before it is marked done or released; says whether it needs an architecture review                                             | the engineer, and the coordinator (`arch/coord-code`) whose thread it was handed in |
| `analysis-reviewer` | yes       | `large`    | reviews the analyst's desired outcomes and desired functionality, read-only                                                                                                                                                                                                                     | the analyst, and its coordinator                                                    |
| `design-reviewer`   | yes       | `large`    | reviews UX design and high-level tech design, read-only; reads arch's `arch-reviewing-designs` skill                                                                                                                                                                                            | the designer, and its coordinator                                                   |
| `code-reviewer`     | no        | `large`    | reviews low-level tech design, actual code and test results of each "done" change, read-only, before it is marked done or released                                                                                                                                                              | the engineer, and the coordinator whose thread it was handed in                     |
| `test-reviewer`     | no        | `large`    | reviews test results and whether the tests cover the spec, read-only                                                                                                                                                                                                                            | the engineer or tester; its coordinator starts it and gets the report               |
| `publisher`         | yes       | `medium`   | tags, publishes and installs a release when its coordinator says                                                                                                                                                                                                                                | its coordinator                                                                     |
| `gate`              | yes       | `large`    | holds a stage's gate: checks an item meets the stage's entrance rules before it moves on                                                                                                                                                                                                        | its coordinator                                                                     |
| `coordinator`       | yes       | `medium`   | moves items through a stage's queue; runs the hourly check, the build queue and pacing                                                                                                                                                                                                          | `leadarch`                                                                          |
| `leadarch`          | yes       | `medium`   | the architect and manager: the backlog, queues and entrance rules, and the human's questions                                                                                                                                                                                                        | The human                                                                               |

- **Standing roles** stay active between mails and never call `end-agent`; the others (an item's agents, and transient agents) end when their work is done, under the rules above and in "If you are the one that was started"
- **Tiers, not models** (from miha 3.27.0): arch starts each agent on a tier (`start-agent`'s `tier`), never a provider or a model, so one switch of the default provider (`fx-microharness --set-default-provider`) moves every agent; each provider maps the tiers to its own models (on `claude-code`, `large` is Opus, `medium` Sonnet and `small` Haiku; miha's `docs/model-tiers.md` has the per-provider tables)
- **The tiers were renamed** (the human, 2026-11-28): the old `small` (Sonnet) is now `medium`, and the old `tiny` (Haiku) is now `small`
  - `small` is for work the human has chosen to run on Haiku; no role is today
  - a pinned `small` or `tiny` migrates once at first launch, so no running agent changes model
  - an old note's "`small`" means Sonnet
- **The human may move agents for a while:** a remap of a tier (`large = "fable"`) moves every agent on it; a provider pin keeps one agent where it is
