---
created: 2026-12-22 08:03:22+00:00
status: doing
priority: high
tags: [imp, crossing, code-todo, app-both]
---

# Consider dropping persistent shells: each run-shell call gets its own short-lived shell (ways-of-working part)

- **This item:** the part of arch item 080322 whose files moved to fx-agentic-wow
- **How it was split** (005139 list): parallel-work skill moved; harness repos and misk `SYSTEM-PROMPT.md` stayed
- **The original text follows unchanged;** the harness part stays in arch

## Plan

- 2026-12-22 08:03+00:00: Filed for wow/flow-lead (2026-12-22 08:03+00:00) at high, the human's word (19:03): 'This is a high priority one, not a top or an immediate.' the human, 19:03: rethink persistent shells for the AIs; a sequence of tool calls, each with its own transient shell if need be, is probably the way to go; the shell and tool-call concepts are tangled; a shell can run several commands in one call, so a persistent one may not be needed; it would simplify things conceptually and visually. Outcome to analyse: each run-shell call runs in its own short-lived shell, no state kept between calls, if that holds up; tools simpler to understand and to show in the apps. Weigh what persistent shells give today: a persistent cd or venv; named shells for servers and watchers; resume; shell-wait and shell-interrupt past a timeout; the human watching the shared terminal; the shell rows in both apps; the return-home step; the instruction texts about shells. Repos: likely miha, mito, macs, isos, misk; the analysis decides.
- 2026-12-22 08:06+00:00: started by the board: arch/bli-080322-analyst
- 2026-12-22 08:10+00:00: Analysis done: `docs/analyses/080322-per-call-shells-analysis.md`. It holds up: each `run-shell` call gets a fresh shell, and a command past its timeout stays as a background command for `shell-wait` and `shell-interrupt`. Marked crossing; added mitp, maha, scki. Open for design: the human's `$` lines and take-control, a concurrency limit, start-up cost.
- 2026-12-22 08:07+00:00: arch/bli-080322-analyst: Analysis: docs/analyses/080322-per-call-shells-analysis.md; per-call shells hold up, background commands kept; crossing.
- 2026-12-22 08:09+00:00: started by the board: arch/bli-080322-analysis-reviewer
- 2026-12-22 08:11+00:00: arch/bli-080322-analysis-reviewer: Sent back: run-shell has no cwd argument; the persistent cd is miha's stored working directory, not shell state, so weigh it apart. Review: docs/reviews/2026-12-22-080322-per-call-shells-analysis-review.md
- 2026-12-22 08:12+00:00: started by the board: arch/bli-080322-analyst was there already
- 2026-12-22 08:44+00:00: arch/bli-080322-analyst: Fixed review findings: cwd is miha's stored directory (W1/W2 weighed), one-shot fallback exists, cache cold-start noted.
- 2026-12-22 08:44+00:00: started by the board: arch/bli-080322-analysis-reviewer was there already
- 2026-12-22 08:45+00:00: arch/bli-080322-analysis-reviewer: Re-review, focused: passes, findings 1-5 closed. For the designer: weigh shipping the mito and miha tool change before the apps' rows change (finding 6). Review: docs/reviews/2026-12-22-080322-per-call-shells-analysis-review.md
- 2026-12-22 08:46+00:00: coord-design: crossing. Designer: consider shipping the mito and miha tool change before the apps' rows change. The install cold-starts every agent's cache: the human must say go first (raise via Flow Lead at install).
- 2026-12-22 09:47+00:00: arch/bli-080322-designer: design started
- 2026-12-22 09:52+00:00: arch/bli-080322-designer: Design: docs/designs/2026-12-22-080322-per-call-shells-design.md. Fresh shell per call, closed once its result is collected; cd still carries (Decision 1, default yes, not holding). Agent side (mito, maha, miha, misk) installs first, together, on the human's go (cold-starts every agent); apps (scki, macs, isos) after, wait-on the mito child. Own cogency pass done; layering and philosophy checked.
- 2026-12-22 09:52+00:00: arch/bli-080322-designer: Design ready: docs/designs/2026-12-22-080322-per-call-shells-design.md (801f65178); Decision 1 (keep cwd) defaults yes, not holding
- 2026-12-22 09:54+00:00: started by the board: arch/bli-080322-design-reviewer
- 2026-12-22 09:57+00:00: arch/bli-080322-design-reviewer: Sent back: closing each shell loses the apps' view of finished commands (say what the human sees); 2nd unsandboxed call refused only after his y/N. Review: docs/reviews/2026-12-22-080322-per-call-shells-design-review.md; review: fixes asked
- 2026-12-22 09:58+00:00: started by the board: arch/bli-080322-designer was there already
- 2026-12-22 10:04+00:00: design review fixes in: apps keep a closed shell's terminal per place and ship first; miha refuses a second unsandboxed call before the y/N (mitp BusyShell.held, a release); name-in-use refusal marked new; start cost measured (~150 ms) with a ceiling; overlaps 032742, 032743, 033713. No new decision for the human.
- 2026-12-22 10:04+00:00: arch/bli-080322-designer: design review findings 1-8 fixed (apps keep a closed shell's terminal and ship first; 2nd unsandboxed call refused before the y/N); no new decision
- 2026-12-22 10:04+00:00: started by the board: arch/bli-080322-design-reviewer was there already
- 2026-12-22 10:05+00:00: arch/bli-080322-design-reviewer: Re-review passes, findings 1-8 closed (apps keep each place's terminal; 2nd unsandboxed call refused before the y/N). Decision 1 open, defaults yes. Review: docs/reviews/2026-12-22-080322-per-call-shells-design-review.md; review: passed
- 2026-12-22 10:06+00:00: started by the board: arch/bli-080322-arch-reviewer was there already
- 2026-12-22 10:10+00:00: arch/bli-080322-arch-reviewer: Sent back: apps merge shell rows (layering :36/:48, move to maha or a Decision); $ lines fall to shell 1; 092335 notice must count as collection. Review: docs/reviews/2026-12-22-080322-per-call-shells-arch-review.md; review: fixes asked
- 2026-12-22 10:11+00:00: arch/bli-080322-designer: fixing the architecture review's findings 1-8
- 2026-12-22 10:13+00:00: arch review fixes in: maha keeps each place's closed row and screen (ShellInfo.closed, shown) so the apps merge nothing; $ lines follow the kept place; closing counts 092335's command_ended; macs shell-1 guards, one canOpen home in scki, mito shell_run.rs, step-3 order (mito no later than maha), line shells close at line end. No new decision for the human.
- 2026-12-22 10:14+00:00: arch/bli-080322-designer: arch review findings 1-8 fixed: maha keeps closed rows (apps merge nothing), $ lines follow the kept place, closing counts 092335's notice; no new decision
- 2026-12-22 10:14+00:00: started by the board: arch/bli-080322-design-reviewer was there already
- 2026-12-22 10:16+00:00: arch/bli-080322-design-reviewer: Re-review, focused: arch-review fixes 1-8 in; sent back: maha's other arms treat a kept closed row as open (close, ! reopen, $ cwd, input); tree rows (rows.rs) copy the shown name. review: fixes asked
- 2026-12-22 10:16+00:00: started by the board: arch/bli-080322-designer was there already
- 2026-12-22 10:17+00:00: design re-review fixes 9-10 in: maha's watcher arms treat only a row not closed as open (input refused, ! reopens, $ line takes the conversation's cwd); close of a closed row dropped in maha, a remembered close drops an open one; rows.rs reads shown and closed (NavNode.closed). No new decision.
- 2026-12-22 10:18+00:00: arch/bli-080322-designer: Re-review fixes 9-10 in (b7b1144dd): maha treats only a row not closed as open; close of closed/open rows; tree rows read shown and closed. No new decision; focused re-review.
- 2026-12-22 10:18+00:00: started by the board: arch/bli-080322-design-reviewer was there already
- 2026-12-22 10:18+00:00: arch/bli-080322-design-reviewer: Re-review, focused (b7b1144dd): findings 9-10 closed. Small for review-arch: fix the header Date line's broken link. Decision 1 open, defaults yes. Review: docs/reviews/2026-12-22-080322-per-call-shells-design-review.md; review: passed
- 2026-12-22 10:18+00:00: started by the board: arch/bli-080322-arch-reviewer was there already
- 2026-12-22 10:19+00:00: arch/bli-080322-arch-reviewer: Re-review passes, findings 1-8 closed (maha keeps closed rows; $ lines follow the place; 092335 collection counted). Code stage: fix header Date link; derived-name Swift copy needs home comment+test. Review: docs/reviews/2026-12-22-080322-per-call-shells-arch-review.md; review: passed
- 2026-12-22 10:20+00:00: the human question (coord-design): Decision 1, keep the working directory between calls, default yes, holds nothing; due when code opens. Install of the agent side cold-starts every agent: the human's go through Flow Lead.

- Split: the harness part is arch item 080322
