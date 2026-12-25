---
created: 2026-12-25 02:27:29+00:00
status: done
priority: immediate
tags: [imp, wow, app-neither]
---

# fx-agentic's board has no coordinator, so a finished item whose branch predates a history rewrite can't be closed (--merged is coordinator-only)


## Plan

- 2026-12-25 02:27+00:00: Suggested priority: low, because the four stuck items (fx-agentic 133152, 050001, 050002, 050007) are released and block nothing. The human said yes (2026-12-25 02:10+00:00) to wow/lead closing them; its queues tool refuses --merged, and the package's queues.py run from fx-agentic-wow's release/board/ takes the wrong root (PermissionError on release/board/docs). Options: a coordinator for fx-agentic, or --merged for wow/lead on his word.
- 2026-12-25 03:21+00:00: the human 2026-12-25 03:21+00:00: everything related to moving the ways of working to their own macrospace is immediate, and only those proceed
- 2026-12-25 03:43+00:00: tech-lead: filed without a stage tag; into analyse
- 2026-12-25 03:43+00:00: started by the board: arch/bli-122604-analyst
- 2026-12-25 03:44+00:00: analysis: docs/analyses/122604-merged-override-without-coordinator.md
- 2026-12-25 03:44+00:00: arch/bli-122604-analyst: analysis written; recommend allowing --merged on move in the queues tool
- 2026-12-25 03:45+00:00: started by the board: arch/bli-122604-analysis-reviewer
- 2026-12-25 03:46+00:00: arch/bli-122604-analysis-reviewer: sent back: move closes only with switch-over advance on (keep close or verify); name the live tool copy and fix in package source; option C needs a wrapper. docs/reviews/2026-12-25-122604-analysis-review.md
- 2026-12-25 03:47+00:00: started by the board: arch/bli-122604-analyst was there already
- 2026-12-25 03:47+00:00: arch/bli-122604-analyst: analysis revised for all review findings
- 2026-12-25 03:47+00:00: started by the board: arch/bli-122604-analysis-reviewer was there already
- 2026-12-25 03:48+00:00: arch/bli-122604-analysis-reviewer: re-review passes: close kept, package source named, open points (fx-agentic's copy, advance, items' stage) left to design. docs/reviews/2026-12-25-122604-analysis-review.md
- 2026-12-25 03:48+00:00: started by the board: arch/bli-122604-designer
- 2026-12-25 03:50+00:00: design written: docs/designs/2026-12-25-122604-merged-override-in-queues-tool-design.md (own cogency pass done)
- 2026-12-25 03:50+00:00: arch/bli-122604-designer: design: --merged on move and close in the queues tool; one question for the human
- 2026-12-25 03:50+00:00: started by the board: arch/bli-122604-design-reviewer
- 2026-12-25 03:52+00:00: arch/bli-122604-design-reviewer: sent back: rollout must be the README's copy into reported-scripts.local (not a package install), say the copy lands pending _queues.py changes and changes every agent's tool list, and resolve the facts (a status-done item refuses close). docs/reviews/2026-12-25-122604-design-review.md; review: fixes asked
- 2026-12-25 03:52+00:00: arch/bli-122604-design-reviewer: design fixes asked: rollout step, pending changes in the copy, cache impact, open facts; see docs/reviews/2026-12-25-122604-design-review.md
- 2026-12-25 03:52+00:00: started by the board: arch/bli-122604-designer was there already
- 2026-12-25 03:52+00:00: designer: design revised for all review findings (rollout is the README copy-in, pending changes, cache impact, facts, no question left)
- 2026-12-25 03:52+00:00: arch/bli-122604-designer: design revised for all review findings; no question for the human left
- 2026-12-25 03:52+00:00: started by the board: arch/bli-122604-design-reviewer was there already
- 2026-12-25 03:53+00:00: arch/bli-122604-design-reviewer: re-review passes on 85ee29dec: every finding fixed, no question for the human left. docs/reviews/2026-12-25-122604-design-review.md; review: passed
- 2026-12-25 03:53+00:00: arch/bli-122604-design-reviewer: re-review passes on 85ee29dec: all findings fixed, no question left
- 2026-12-25 04:24+00:00: wow/lead: done in fx-agentic-wow 0.1.5 (--merged on move and close; tests added). Install waits for 0.1.6, then the tool copy into reported-scripts.local (the human's go: agents' caches go cold)
- 2026-12-25 10:29+00:00: flow-lead: closed on the human's yes (10:28 UTC)
