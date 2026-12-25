---
created: 2026-11-07 02:42:10+00:00
status: doing
priority: low
tags: [enh, code-todo]
---

# Task agents on cheaper models, with a coordinating agent splitting a deliverable among peers (ways-of-working part)

- **This item:** the part of arch item 024210 whose files moved to fx-agentic-wow
- **How it was split** (005139 list): the new section sits in the part of fx-agents-start that stayed; the role and coordinating edits moved
- **The original text follows unchanged;** the harness part stays in arch

Raised by the human, 2026-11-07.


## The idea

- Start microagents just for specific tasks, each on a model suited to the task (Sonnet or Haiku, say), rather than running everything on Opus.
- A microagent in a microspace acts as the coordinator for a whole deliverable. It splits the work into tasks, hands each to a peer microagent, and puts the results together.
- The coordinator keeps the expensive model for planning and review. The peers do the bulk work on cheaper models, each with a small, focused context.


## Questions

- Answered by the [design](../designs/2026-12-15-182000-024210-task-agents-cheaper-models-design.md) (arch, 2026-12-15); the Claude core's model already comes from the provider table, so the earlier section on it is dropped

- How does the coordinator start a peer, give it a task, and get the result back: macromail, a one-shot session, or the macro harness?
- Who picks the model: the coordinator per task, or a config profile per kind of task?
- Are peers short-lived (one task, then gone) or kept warm for a run of tasks?
- What can a peer touch: the whole microspace, or a subdirectory or branch of its own? How do peers avoid clashing edits?
- How are approvals handled when several peers run at once?
- How does this differ from MACA, which coordinates across microspaces rather than within one?


## Related

- [[20261106225447-on-demand-task-agents]]: on-demand task agents for token and cache efficiency. This item adds the cheaper models and the coordinator.
- [[20261029112650-maca-macro-agent]]: coordination one level up, across microspaces.
- [[20261107023952-extract-macro-harness]]: a likely home for starting and tracking peers.
- [[20261107005023-agents-use-branches]]: peers working on branches could avoid clashing edits.
- [[20261107023506-agents-in-subdirectories]]: peers could each work in a subdirectory.


## Merged in (arch, 2026-11-15)

- [[20261107051615-arch-miha-micl-mama-route]] (route routine turns to a cheaper model) and [[20261107060056-dynamic-model-selection]] (choose the model per turn)


## Plan

- 2026-12-15 10:00+00:00: arch/bli-024210-analyst: starting analysis
- 2026-12-15 10:01+00:00: arch/bli-024210-analyst: Analysis written: tiers, start-agent and mail already exist; recommend a coordinator skill/role only (no code); 4 Y/N questions.
- 2026-12-15 10:04+00:00: arch/bli-024210-analysis-reviewer: reviewing the analysis at 210d1c501
- 2026-12-15 10:04+00:00: arch/bli-024210-analysis-reviewer: sent back: the merged-in per-turn model choice (051615, 060056) is not analysed; item questions on warm peers and MACA unanswered; minor facts and prose
- 2026-12-15 10:06+00:00: arch/bli-024210-analyst: fixing review findings
- 2026-12-15 10:06+00:00: arch/bli-024210-analyst: Review findings fixed: merged-in routing asks, MACA dropped, answers to item questions, prose.
- 2026-12-15 10:18+00:00: arch/bli-024210-analysis-reviewer: re-reviewing the analysis at 84b288741
- 2026-12-15 10:18+00:00: arch/bli-024210-analysis-reviewer: pass at 84b288741: all findings fixed; one slip to fix in passing (MACA dropped 2026-11-27, not 11-07)
- 2026-12-15 10:18+00:00: arch/bli-024210-designer: design started
- 2026-12-15 10:21+00:00: arch/bli-024210-designer: Design: docs/designs/2026-12-15-182000-024210-task-agents-cheaper-models-design.md; a section in fx-agents-start, no code; per-turn routing dropped; 4 Y/N decisions; own cogency and layering checks done
- 2026-12-15 10:21+00:00: arch/bli-024210-design-reviewer: design review started
- 2026-12-15 10:23+00:00: arch/bli-024210-design-reviewer: design review at cc9f7ff98: 7 findings in docs/reviews/2026-12-15-182500-024210-design-review.md (section restates the skill, arch split practice exists, tmp route, small tier rule); review: fixes asked
- 2026-12-15 10:23+00:00: arch/bli-024210-designer: fixing design review findings
- 2026-12-15 10:24+00:00: arch/bli-024210-designer: Review findings fixed: section cut to what is new, arch pointer from the code-stage bullet, no tmp route, merger named, small trial in coordinator role, item text and tags fixed
- 2026-12-15 10:25+00:00: arch/bli-024210-design-reviewer: re-reviewing the design at 2d35f2a96
- 2026-12-15 10:25+00:00: arch/bli-024210-design-reviewer: design re-review at 2d35f2a96: all 7 findings fixed (docs/reviews/2026-12-15-182500-024210-design-review.md); review: passed

- Split: the harness part is arch item 024210
