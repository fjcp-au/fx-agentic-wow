---
created: 2026-12-24 14:31:43+00:00
status: done
priority: immediate
tags: [imp, app-neither, wow]
---

# queue-controls' description says it runs on fx-agents-arch's data, but it follows the macrospace's [queues] home

- **The fault:** misk `local-reported-scripts/queue-controls.py` line 2 says "It runs a reviewed copy of arch's queue code on the macrospace's fx-agents-arch data"
  - since 094500 step 1, `_arch.queues_home()` (`_arch.py:50`) takes the backlog folder from the caller's macrospace `[queues] home`
  - so in fx-agentic it acts on fx-agentic-wow's data; the text made wow/lead hold back from using it (2026-12-24 14:30+00:00)
- **Fix:** say "on the backlog folder that the macrospace's `[queues] home` names"; check the other queue scripts' descriptions for the same words
- **Suggested priority:** low, because only the wording is wrong and the code does the right thing

## The human's words

- None on this item

## Plan

- 2026-12-24 14:32+00:00: tech-lead filed it from wow/lead's question about fill in fx-agentic
- 2026-12-25 03:21+00:00: the human 2026-12-25 03:21+00:00: everything related to moving the ways of working to their own macrospace is immediate, and only those proceed
- 2026-12-25 03:22+00:00: started by the board: arch/bli-143143-analyst
- 2026-12-25 03:22+00:00: analysis: docs/analyses/143143-queue-script-descriptions-analysis.md
- 2026-12-25 03:22+00:00: arch/bli-143143-analyst: analysis done: three script descriptions (queue-controls, queues, stage-move) to reword
- 2026-12-25 03:23+00:00: started by the board: arch/bli-143143-analysis-reviewer
- 2026-12-25 03:24+00:00: arch/bli-143143-analysis-reviewer: fail: scripts now ship in the fx-agentic-wow package (misk 063610), so a hand edit of ~/.config is lost at install; fix there, fix the misk tag/owner. docs/reviews/143143-queue-script-descriptions-analysis-review.md
- 2026-12-25 03:24+00:00: started by the board: arch/bli-143143-analyst was there already
- 2026-12-25 03:25+00:00: analysis revised after review: fix goes in fx-agentic-wow user/local-reported-scripts, tag misk changed to wow
- 2026-12-25 03:25+00:00: arch/bli-143143-analyst: revised: fix in fx-agentic-wow package scripts, tag now wow, approval via normal review/install
- 2026-12-25 03:25+00:00: started by the board: arch/bli-143143-analysis-reviewer was there already
- 2026-12-25 03:25+00:00: arch/bli-143143-analysis-reviewer: pass: revised analysis puts the fix in fx-agentic-wow's package scripts, tag wow, normal review/install; all three findings fixed
- 2026-12-25 03:26+00:00: started by the board: arch/bli-143143-designer
- 2026-12-25 03:26+00:00: arch/bli-143143-designer: design: docs/designs/2026-12-25-143143-queue-script-descriptions-design.md
- 2026-12-25 03:26+00:00: arch/bli-143143-designer: design done: reword three script descriptions and one README line in fx-agentic-wow; docs/designs/2026-12-25-143143-queue-script-descriptions-design.md
- 2026-12-25 03:26+00:00: started by the board: arch/bli-143143-design-reviewer
- 2026-12-25 03:26+00:00: small item, analysis enough, design skipped (coord-design)
- 2026-12-25 03:27+00:00: arch/bli-143143-design-reviewer: design review done after coord-design moved it to code-todo: docs/reviews/143143-queue-script-descriptions-design-review.md (3 small findings for the engineer; build-queue.py hardcodes fx-agents-arch, worth its own item); review: passed
- 2026-12-25 04:24+00:00: wow/lead: done in fx-agentic-wow 0.1.5 (185da68, tag v0.1.5; suite 3734 passed). Install waits for 0.1.6 (122607, 122608) so there's one install
- 2026-12-25 10:29+00:00: flow-lead: closed on the human's yes (10:28 UTC)
