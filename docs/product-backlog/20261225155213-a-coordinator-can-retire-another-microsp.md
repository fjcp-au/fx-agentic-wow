---
created: 2026-12-13 01:16:58+00:00
status: doing
priority: medium
tags: [enh, code-todo]
---

# A coordinator can retire another microspace's finished agents with one mail per repo (ways-of-working part)

- **This item:** the part of arch item 011658 whose files moved to fx-agentic-wow
- **How it was split** (005139 list): harness code stays; the skill and coordinator role moved
- **The original text follows unchanged;** the harness part stays in arch

## The change

- A coordinator (or any agent allowed to) ends or archives a finished agent in any microspace by a harness command, like a slash command, which the harness carries out without a model call
- Today `agent-archive` reaches only the caller's own microspace, so at 09:15 coord-release mailed "retire" to 96 finished agents in other repos; each woke to make an LLM call, and those idle over an hour paid a cold cache write
- Done when: a coordinator retires another microspace's finished agents with one mail per repo (the human, 15:08), and the coordinator role's "Before an install" archive step uses it


## The human's words

- 2026-12-13 01:16+00:00: "yeah, that was unwise. I mean I think probably we should be able to send a like an end command, like a slash command, without rather than a prompt, right? So that it just happens without involving the LLM."
- 2026-12-13 05:53+00:00, on rules A, B and C: "an agent can archive any agent in the same microspace. the microspace is the boundary of writing, just as the macrospace is the boundary of reading."
- 2026-12-13 07:08+00:00, on the design's per-microspace `retire_from` opt-in: "No, you can only archive within your own microspace. If you want to archive an agent in a different microspace, then you message that agent. You mail, you know, that agent or another agent in that microspace and ask for it to archive for what you want."
- 2026-12-13 07:09+00:00: "I've described the microspace as the boundary of writing and the macrospace as the boundary of reading, but I mean actually that's only enforced by the ... sandbox configuration, so it doesn't have to be like that. It's not built into the harness like that. The harness just gives you these two levels to do with as you wish. And ... the one thing that you could say about the macro space is that it's the boundary of coordination or communication between agents."


## Plan

- 2026-12-13 01:20+00:00: the human, 09:20: '11658 high': priority confirmed high
- 2026-12-13 01:21+00:00: the human, 09:21: paused
- 2026-12-13 02:24+00:00: pushed: the human, 10:24: 'You can unpause all three of those'
- 2026-12-13 02:25+00:00: arch/bli-011658-analyst: analysis started
- 2026-12-13 02:26+00:00: arch/bli-011658-analyst: analysis written: docs/analyses/011658-coordinator-ends-or-archives-another-agent.md; recommend high
- 2026-12-13 03:19+00:00: arch/bli-011658-analysis-reviewer: analysis review started
- 2026-12-13 03:23+00:00: arch/bli-011658-analysis-reviewer: sent back: 09:15 agents were active not inactive; starter rule misses the install step; wrong banner (see 015351); repo codes (mito); docs/reviews/2026-12-13-011658-analysis-review.md
- 2026-12-13 03:23+00:00: arch/bli-011658-analyst: fixing review findings
- 2026-12-13 03:24+00:00: arch/bli-011658-analyst: review findings fixed, commit fe792834a
- 2026-12-13 03:24+00:00: arch/bli-011658-analysis-reviewer: re-review of fe792834a started
- 2026-12-13 03:25+00:00: arch/bli-011658-analysis-reviewer: analysis passed (fe792834a); note: lead-eng is protected by the mail-recipient refusal, not rule B (its starter is arch); see the review
- 2026-12-13 03:25+00:00: gate: escalated, a security rule (who may archive whose agent): the human, may any arch agent archive an agent that any arch agent started, in any repo (rule B), with the starred agent, each repo's mail recipient (lead-eng) and a working agent still refused, yes or no? (else rule A, its exact starter only, or rule C, a list you edit)
- 2026-12-13 05:53+00:00: the human, 13:53: none of A, B or C: any agent may archive any agent in its own microspace, never another's ('the microspace is the boundary of writing, just as the macrospace is the boundary of reading'); the design must work inside that boundary (e.g. a harness command the target microspace carries out, no LLM call)
- 2026-12-13 05:53+00:00: arch/bli-011658-designer: designing
- 2026-12-13 05:54+00:00: arch/bli-011658-designer: design written: docs/designs/2026-12-13-135900-coordinator-retires-another-agent-design.md (retire command, target microspace grants; 3 decisions for the human); cogency pass done
- 2026-12-13 05:54+00:00: arch/bli-011658-design-reviewer: design review started
- 2026-12-13 05:56+00:00: arch/bli-011658-design-reviewer: sent back: self-archive path missing in maha; old MICA not caught; mitp missing; gate facts; macrospace default; rollout; outcome; docs/reviews/2026-12-13-011658-design-review.md review: fixes asked
- 2026-12-13 05:56+00:00: arch/bli-011658-designer: fixing design review findings
- 2026-12-13 05:57+00:00: arch/bli-011658-designer: design fixed per review: maha stops and archives on the held retire line; mitp added; no macrospace default; rollout and outcome check named
- 2026-12-13 05:57+00:00: arch/bli-011658-design-reviewer: design re-review started
- 2026-12-13 05:57+00:00: arch/bli-011658-design-reviewer: design re-review passed, all findings fixed; docs/reviews/2026-12-13-011658-design-review.md review: passed
- 2026-12-13 05:58+00:00: gate: for the human: security (who may archive whose agent, and a new protected-config grant). Your 13:53 rule was 'never another microspace's'; the design keeps agent-archive same-microspace, but lets a microspace opt in, in its own config.toml (retire_from = ["arch"]), to arch retiring its idle agents; maha does the stop and archive, with no model call. Yes or no to: 1 that per-microspace opt-in (one config approval per repo); 2 any unstarred agent there that isn't its mail recipient, not only arch's own children; 3 no separate 'end' command for now?
- 2026-12-13 07:08+00:00: the human, 15:08: decision 1 no: no retire command, no retire_from opt-in; archiving stays inside an agent's own microspace; to archive another microspace's agents, mail that agent or another agent of that microspace (e.g. its lead-eng) and ask it to archive them. Decisions 2 and 3 fall away. Back to design: redo it on that basis (e.g. one mail per microspace listing the agents, so one LLM call per repo, not one per agent)
- 2026-12-13 07:08+00:00: arch/bli-011658-designer: redoing design on the human's 15:08 decision
- 2026-12-13 07:09+00:00: arch/bli-011658-designer: design redone: one list-mail per repo to its lead-eng; text-only, no code; tags miha mito maha no longer needed
- 2026-12-13 07:09+00:00: arch/bli-011658-design-reviewer: review of the redone design (mail to lead-eng) started
- 2026-12-13 07:09+00:00: the human, 15:09: the write and read boundaries are this suite's sandbox config, not built into the harness; the harness only gives the two levels; what the macrospace is, by design, is the boundary of coordination and communication between agents
- 2026-12-13 07:10+00:00: arch/bli-011658-design-reviewer: redone design: item-point retire drops notes; inactive never archived; coordinator should stop; Decisions heading; install wait; cost repeats; docs/reviews/2026-12-13-011658-design-review.md review: fixes asked
- 2026-12-13 07:10+00:00: arch/coord-design: item title and Done-when still ask for a command with no LLM call; the human ruled that out at 15:08; the design (mail to lead-eng) supersedes them
- 2026-12-13 07:10+00:00: arch/bli-011658-designer: fixing redone-design review findings R1-R6
- 2026-12-13 07:11+00:00: arch/bli-011658-designer: design fixed per review R1-R6
- 2026-12-13 07:11+00:00: arch/bli-011658-design-reviewer: re-review of R1 to R6 fixes started
- 2026-12-13 07:11+00:00: arch/bli-011658-design-reviewer: redone design re-review passed, R1 to R6 fixed; two notes for code stage; docs/reviews/2026-12-13-011658-design-review.md review: passed
- 2026-12-13 07:11+00:00: gate: passed: follows the human's 15:08 rule (archive only inside your own microspace; mail that microspace to ask); text only (the coordinator role file, arch-coordinating, two misk skill lines); no code, config or security change. Defaults taken, the human's to overrule: one list-mail per repo to its lead-eng after the coordinator stops the active finished agents; at an install it waits up to ten minutes for replies; a finished agent is no longer mailed 'retire' and waits for the next sweep's list. The title and Done-when still name a no-LLM command: the design supersedes them (coord-design, 15:10)

- Split: the harness part is arch item 011658
