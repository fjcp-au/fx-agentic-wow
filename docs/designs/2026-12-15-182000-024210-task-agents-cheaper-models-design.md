# Task agents on cheaper models: splitting a job among peers

- **Author:** `arch/bli-024210-designer`
- **Fallback contact:** `arch/lead-arch`, if the author is unresponsive
- **Don't edit this design yourself:** ask the author, or the fallback contact, by macromail
- **Backlog item:** [024210](../product-backlog/20261107024210-task-agents-cheaper-models.md)
- **Covers:** how an agent splits a job among peers on cheaper tiers, as written practice; what happens to the merged-in per-turn model routing
- **Leaves to others:** the tiers themselves (miha `docs/model-tiers.md`); who may start agents (the macrospace `AGENTS.md`)
- **Analysis:** [024210-task-agents-cheaper-models.md](../analyses/024210-task-agents-cheaper-models.md), option B; not `crossing`


## Overview

- Every piece the item asks for exists already:
  - tiers per provider (`large` Opus, `medium` Sonnet, `small` Haiku)
  - `start-agent` with a tier, a role and a task
  - results back by macromail
  - a worktree per engineer
- arch's coordinators already work this way, one backlog item at a time: Sonnet does each stage's work, Opus reviews it (114028)
- **What is missing** is that practice written down for any job, not only a backlog stage:
  - how to split the job
  - which tier each part gets
  - how the parts stay apart, and come back together
- **So:** add one section, "Splitting a job among peers", to the shared `fx-agents-start` skill; no new skill, role, tool or code
- **Per-turn model routing** (merged in from 051615 and 060056) is dropped: a peer on a cheaper tier does the same job without losing the prompt cache
- **Size:** small
  - fx-microskills: one new section of under a dozen bullets in one skill, and two changed lines
  - arch: a pointer and, under decision 3, a few words in three instruction files
  - no code, wire or config change
- **Philosophy and layering:**
  - a model built from existing pieces, in instructions
  - adds no concept, and drops one ask (per-turn routing)
  - touches no layer and no layering gap


## Decisions for the human

1. **Write the practice as a section of the shared `fx-agents-start` skill, with no new skill, role or tool.** Default: yes.
   - if no: a separate `splitting-a-job` skill in fx-microskills, same text
2. **Drop automatic per-turn model routing within one conversation.** Default: yes.
   - a switch of model restarts the agent's core, which rewrites its whole prompt cache (about 20 times the price of reading it)
   - an agent can already switch its own tier by hand (`tier`), at that price
   - if no: a new miha item to switch models without a core restart
3. **Trial `small` (Haiku) for mechanical tasks a starter can check.** Default: yes.
   - e.g. a search-and-report, bulk text edits from an exact list, reformatting
   - judged in the existing day-of-work tier check (`role-reference.md`, "Tiers: Sonnet by default")
   - if no: `small` stays unused, as today
4. **The splitting agent keeps its own role's tier, and a reviewer on `large` checks the assembled result (and the plan, when the job spans repos).** Default: yes.
   - the item asked for the coordinator itself on Opus; that predates 114028, where reviewers are Opus and arch's coordinators Sonnet
   - if no: an agent that splits a job runs on `large` while it does


## Detail for the engineers

### fx-microskills: the new section

- **File:** `skills/fx-agents-start/SKILL.md`, a new `##` section after "`start-agent`" and before "If you are the one that was started"
- **The text** (word for word, to be line-edited in review):

```markdown
## Splitting a job among peers

- **When to split, and how to brief:** "Split when the parts are independent" and "Brief it for one pass", above
- **Plan the split first:** list the tasks, each with its inputs, its output and the files it may change
  - no file in two tasks: that alone keeps the peers apart
  - where a build or test runs (code), each peer also works in its own worktree and branch
- **Have the plan reviewed** on `large` before starting the peers, when the job spans repos or the split is not obvious
- **One tier per task, the cheapest that can do it:**
  - `small` for a mechanical task whose output you will check (a search-and-report, edits from an exact list)
  - `medium` for the work
  - `large` for a review, and for a design across repos
- **Each peer mails its result back** in the task's thread, naming its files or its branch
- **Assemble, then review the whole:**
  - put the pieces together and check they fit
  - for code, one agent merges the peers' branches and runs the build: you, or a peer you name in every brief; your macrospace's build rules apply
  - a reviewer on `large` reviews the assembled result
- **One model per conversation:** a tier switch (`tier`) restarts the core and rewrites the whole cache
  - send routine work to a peer on a cheaper tier instead
- **Ending peers:** "Transient agents", "Ending them", below, unless your microspace retires them itself
- **The cap and the pacing:** every peer counts ("Counted, and capped", above)
```

- **Same file, "Agent roles":** line "`small` is for work the human has chosen to run on Haiku; no role is today" becomes, under decision 3 yes:
  - "`small` is for mechanical tasks whose output the starter checks ("Splitting a job among peers"); no role runs on it"
- **Same file, "Whether to start one":** the bullet "Split when the parts are independent" gains a pointer to the new section

### arch: instructions

- arch already splits an item's code among peers (`arch-coordinating`, "The code stage, per repo": `bli-ID-engineer-2` and on, a worktree each, one build engineer per repo); the design adds no second statement of it
- **`/opt/homebrew/share/fx-agentic-wow/board/skills/arch-coordinating/SKILL.md`, "The code stage, per repo":** the bullet "more engineers: `bli-ID-engineer-2` and on, each with its own worktree" gains a pointer:
  - "how to split the work: the `fx-agents-start` skill, 'Splitting a job among peers'"
- **Other stages keep one agent per role,** so the `-2` names stay as they are
- **Under decision 3 yes, the `small` trial** (024210) goes where coordinators read their tiers:
  - `.microspace/roles/coordinator/AGENTS.md`, "Any other start" bullet: after "`medium` for work, `large` for a review", add "`small` for a mechanical task the starter checks (on trial, 024210)"
  - same file, the "Tiers" bullet: add "`small` (Haiku) only on trial, for a mechanical task its starter checks (024210)"
  - `/opt/homebrew/share/fx-agentic-wow/board/skills/arch-coordinating/role-reference.md`, "Tiers: Sonnet by default": one bullet, "**`small` (Haiku), on trial** (024210): only for a mechanical task its starter checks; the day-of-work check reports it beside the other tiers"
- **Who:** the item's engineer in each repo: `bli-024210-engineer` in arch, and the fx-microskills engineer for the skill

### The item

- Done in the design's fix round: the stale section on the Claude core's model is gone, the Questions link this design, and the tags are `enh arch misk`

### Out of scope

- **A harness tool** that starts a peer, waits and returns its result (option C): not until the written practice shows a real gap
- **Automatic splitting** by a runtime (option D)
- **Cost per task:** can probably be derived from `cache-report` and each segment entry's model field; no new tooling
- **miha leftover:** `crates/microharness/tests/cores.rs:49` still records `MICA_CLAUDE_MODEL`
  - a tidy-up item of its own, not this one

### Rollout

- **The skill ships with the next fx-microskills release,** batched with other changes
  - a release changes the skills path in every agent's context, so it rides an install already planned
- **Agents read the section** when they next read the skill
- No migration, and no step for the human

### Edge cases

- **Only arch starts agents in this macrospace:** the section is general, and arch's coordinators and lead-arch use it here
  - a repo agent that wants a split asks `arch`
- **A full microspace** (`microspace-full`): fewer peers, or re-task idle ones
- **A peer fails or stalls:** its starter re-tasks it, or does the part itself
  - the others carry on, since no file is shared
- **Many peers at once:** each asks its own approvals
  - peers work inside the sandbox, so prompts are rare
- **A peer is archived before assembly:** nothing is lost, since every peer writes its own files in place, or commits to its own branch
- **A peer finds its task touches another's files:** it stops and mails the starter, who re-plans
  - peers never edit outside their own list

### Tests

- Review of the skill text (design review, then a cogency review)
- **First use:** the next item whose stage work splits among several agents follows the section
  - its reviewer notes any gap, and arch files a fix to the section
