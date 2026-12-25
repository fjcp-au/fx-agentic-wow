---
created: 2026-12-22 04:20:23+00:00
status: doing
priority: medium
tags: [imp, all, code-todo, app-neither]
---

# Decide whether each repo's agents/ folder should be tracked or ignored in git


## Plan

- 2026-12-22 04:20+00:00: From arch/bli-104328-engineer (mail 20261222042002). Since 104328 every repo's agent packages live in agents/. About 100 untracked agent.json files sit across repos (103537), and arch's six tracked ones were moved by commit c2ddf9207. Decide track or ignore. No suggested priority. Related: 103537 (done; the layout itself, not the tracking decision). Dup check at 15:20: none open.
- 2026-12-23 14:50+00:00: Analysis in docs/analyses/042023-agents-folder-tracking.md. Recommendation: track standing agents (leads, coordinators, publisher), ignore per-item `bli-*` via `agents/**/bli-*.agent/` in every repo's .gitignore. Not crossing; app-neither.
- 2026-12-23 17:25+00:00: Analysis revised after review (docs/analyses/042023-agents-folder-tracking.md). New recommendation: ignore all `*.agent/` in every repo and untrack what is tracked (arch, wow, microtoolbox), as macromail and scopekit already do. It reverses c2ddf9207, so it needs the human's yes. Tag changed to `all`.
- 2026-12-23 14:52+00:00: arch/coord-analysis: board start never landed; analysis already written
- 2026-12-23 14:54+00:00: arch/coord-analysis: analysis written
- 2026-12-23 15:23+00:00: arch/bli-042023-analysis-reviewer: analysis review started
- 2026-12-23 15:26+00:00: arch/bli-042023-analysis-reviewer: send back: misses macromail/scopekit/microtoolbox ignore rules, leaves standing agents untracked, bli-* misses rr-file etc., tags need all; see docs/reviews/2026-12-24-042023-analysis-review.md
- 2026-12-23 15:44+00:00: started by the board: arch/bli-042023-analyst was there already
- 2026-12-23 16:25+00:00: fill: nobody on it: bli-042023-analyst has had no session for 40 minutes
- 2026-12-23 16:49+00:00: analysis committed ba256399d
- 2026-12-23 17:12+00:00: review failed: docs/reviews/2026-12-24-042023-analysis-review.md
- 2026-12-23 17:15+00:00: arch/bli-042023-analyst: fixing review findings
- 2026-12-23 17:16+00:00: arch/bli-042023-analyst: revised: ignore all agent packages everywhere; needs the human yes
- 2026-12-23 17:21+00:00: re-review failed: docs/reviews/2026-12-24-042023-analysis-review.md
- 2026-12-23 17:24+00:00: arch/bli-042023-analyst: fixing second review findings
- 2026-12-23 17:26+00:00: arch/bli-042023-analyst: cite 545b22a90; name misk/miha docs; goes to the human as yes/no
- 2026-12-23 17:47+00:00: arch/bli-042023-analysis-reviewer: second re-review (278db152b) started
- 2026-12-23 17:48+00:00: arch/bli-042023-analysis-reviewer: pass: findings fixed; needs the human's yes before design (reverses 545b22a90); see docs/reviews/2026-12-24-042023-analysis-review.md
- 2026-12-23 17:56+00:00: the human question (tech-lead): should each repo's agents/ folder be ignored by git instead of committed (reverses 545b22a90)?
- 2026-12-23 20:10+00:00: the human's answer on 2026-12-24: N, agents/ folders are not ignored; 545b22a90 (commit the agents' packages) stands. Design the item on that basis (or close it if nothing is left).
- 2026-12-23 20:11+00:00: arch/bli-042023-designer: design docs/designs/2026-12-24-042023-agents-folder-tracking-design.md: the human said N, so packages stay tracked; only a one-time commit of untracked packages is left; no code; cogency pass done; review: not yet
- 2026-12-23 20:14+00:00: started by the board: arch/bli-042023-designer
- 2026-12-23 20:14+00:00: forced: design done (4d8f6472d), designer's pass did not land
- 2026-12-23 20:21+00:00: arch/bli-042023-design-reviewer: design review: fixes asked: sweep misses z_archive/, gap regrows, other repos unowned, 3 ignored repos need the human; see docs/reviews/2026-12-24-042023-design-review.md
- 2026-12-23 20:21+00:00: started by the board: arch/bli-042023-design-reviewer
- 2026-12-23 20:22+00:00: arch/bli-042023-design-reviewer: design review of 4d8f6472d in docs/reviews/2026-12-24-042023-design-review.md; review: fixes asked
- 2026-12-23 20:23+00:00: arch/bli-042023-designer: design revised for review findings: queues retire commits packages by path in every repo; one Y/N for the human on the three ignoring repos; review: pending
- 2026-12-23 20:24+00:00: arch/bli-042023-designer: design revised after review: queues retire commits packages in every repo
- 2026-12-23 20:35+00:00: started by the board: arch/bli-042023-design-reviewer was there already
- 2026-12-23 20:37+00:00: arch/bli-042023-design-reviewer: re-review of 5d5090b7b: first findings fixed; new: tracked packages vs release builds, worktree copies, main-only; see docs/reviews/2026-12-24-042023-design-review.md
- 2026-12-23 20:37+00:00: started by the board: arch/bli-042023-designer was there already
- 2026-12-23 20:38+00:00: arch/bli-042023-design-reviewer: re-review of 5d5090b7b in docs/reviews/2026-12-24-042023-design-review.md; review: fixes asked
- 2026-12-23 20:39+00:00: arch/bli-042023-designer: design fixed after re-review: release builds checked, worktrees, main-only
- 2026-12-23 20:40+00:00: started by the board: arch/bli-042023-design-reviewer was there already
- 2026-12-23 20:41+00:00: arch/bli-042023-design-reviewer: second re-review of 372638f83 passed; the human Y/N on the three ignoring repos still open (code same either way); see docs/reviews/2026-12-24-042023-design-review.md
- 2026-12-23 20:42+00:00: arch/bli-042023-design-reviewer: second re-review of 372638f83 in docs/reviews/2026-12-24-042023-design-review.md; review: passed
- 2026-12-23 20:43+00:00: Open Y/N for the human (due at install, via tech-lead): keep macromail, scopekit and microtoolbox ignoring their packages? Recommendation yes. Code is the same either way, so it does not wait.
