---
created: 2026-12-23 20:16:09+00:00
status: doing
priority: top
tags: [bug, arch, misk, code-todo, app-neither]
---

# The sweep loop keeps going down


## Plan

- 2026-12-23 20:16+00:00: Suggested priority: top, because stages stop being set from facts while the sweep is down (last down 05:54). Source: arch/coord-analysis 06:37 digest, via wow/flow-lead 2026-12-23 20:15+00:00.
- 2026-12-24 01:04+00:00: started by the board: arch/bli-201609-investigator
- 2026-12-24 01:09+00:00: Analysis: docs/analyses/201609-sweep-loop-keeps-going-down.md. Cause: each sweep pass takes 34-47 s of its 55 s limit, 28 s of it walking ~43k mail files per worktree (holds_conversation) for 20 closed items that never finish archiving; a killed pass means no heartbeat and 'down'. Fix: skip mail in the walk, drop retire_worktrees from the sandbox sweep, clear the stuck items.
- 2026-12-24 01:09+00:00: arch/bli-201609-investigator: Cause found: sweep passes near the 55 s limit because retire walks ~43k mail files per worktree; analysis written
- 2026-12-24 01:11+00:00: arch/bli-201609-analysis-reviewer: analysis review started
- 2026-12-24 01:13+00:00: arch/bli-201609-analysis-reviewer: fail: walk fixes 'skip ignored folders'/'only agents/' weaken the conversation guard; say how the 20 stuck items clear; misk's copy walks too, add misk. See docs/reviews/2026-12-24-201609-analysis-review.md
- 2026-12-24 01:14+00:00: started by the board: arch/bli-201609-investigator was there already
- 2026-12-24 01:15+00:00: arch/bli-201609-investigator: Analysis fixed after review: guard kept, misk added, clearing by coordinator
- 2026-12-24 01:16+00:00: arch/bli-201609-analysis-reviewer: analysis re-review started
- 2026-12-24 01:17+00:00: arch/bli-201609-analysis-reviewer: re-review pass: all three blocking findings fixed; small notes for design in docs/reviews/2026-12-24-201609-analysis-review.md
- 2026-12-24 01:19+00:00: arch/bli-201609-designer: designing
- 2026-12-24 01:21+00:00: Design: docs/designs/2026-12-24-122000-201609-sweep-loop-keeps-going-down-design.md (no decisions for the human)
- 2026-12-24 01:21+00:00: arch/bli-201609-designer: design written, no decisions for the human
- 2026-12-24 01:21+00:00: started by the board: arch/bli-201609-design-reviewer
- 2026-12-24 01:22+00:00: arch/bli-201609-design-reviewer: design review fail: fix 3 contradicts the scope and duplicates 201608 (drop it); misk does have run_sweep. See docs/reviews/2026-12-24-201609-design-review.md; review: fixes asked
- 2026-12-24 01:22+00:00: arch/bli-201609-design-reviewer: fixes asked: drop fix 3 (left to 201608), correct misk run_sweep fact; docs/reviews/2026-12-24-201609-design-review.md
- 2026-12-24 01:23+00:00: started by the board: arch/bli-201609-designer was there already
- 2026-12-24 01:24+00:00: Design revised after review: fix 3 dropped (left to 201608), misk run_sweep noted, test and size named
- 2026-12-24 01:24+00:00: arch/bli-201609-designer: design revised per review: fix 3 dropped, misk run_sweep noted
- 2026-12-24 01:24+00:00: started by the board: arch/bli-201609-design-reviewer was there already
- 2026-12-24 01:25+00:00: arch/bli-201609-design-reviewer: design re-review pass at e392c4c40: all findings fixed; docs/reviews/2026-12-24-201609-design-review.md; review: passed
- 2026-12-24 01:25+00:00: arch/bli-201609-design-reviewer: design re-review passed at e392c4c40; no decisions for the human
