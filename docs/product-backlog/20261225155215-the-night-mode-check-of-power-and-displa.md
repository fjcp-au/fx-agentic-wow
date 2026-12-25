---
created: 2026-12-16 02:16:44+00:00
status: doing
priority: medium
tags: [imp, code-todo]
---

# The night-mode check of power and display needs an unsandboxed prompt each night (ways-of-working part)

- **This item:** the part of arch item 021644 whose files moved to fx-agentic-wow
- **How it was split** (005139 list): script and approval log stay in arch; macrospace `AGENTS.md` moved
- **The original text follows unchanged;** the harness part stays in arch

- The macrospace `AGENTS.md`, "Night mode: check the Mac before the human leaves" (92886261d), has the agent check mains power and the HDMI dongle when the human says night mode
- `pmset -g batt` works sandboxed, but `system_profiler SPDisplaysDataType` lists no displays in the sandbox, so the display check needs the human's y/N each night


## Plan

- A reported script (like `mac-temperature`, source in `docs/scripts/`) that does both checks and prints pass or fail for each
- Installed just before the human's next restart; then the `AGENTS.md` section names the tool instead of the unsandboxed call
- 2026-12-16 02:17+00:00: arch/bli-021644-analyst: analysis started
- 2026-12-16 02:24+00:00: arch/bli-021644-analyst: analysis written: one reported script for power and display, arch only, not crossing
- 2026-12-16 02:24+00:00: arch/bli-021644-analysis-reviewer: Reviewing the analysis at b88691a0f
- 2026-12-16 02:28+00:00: arch/bli-021644-analysis-reviewer: Sent back: written time after commit; power and display rules contradict the section and own edge case; wow missed in repo search; sources. docs/reviews/2026-12-16-021644-analysis-review.md
- 2026-12-16 02:29+00:00: arch/bli-021644-analyst: fixing review findings
- 2026-12-16 02:31+00:00: arch/bli-021644-analyst: analysis fixed after review: tier safe, strict display and power rules, sources named
- 2026-12-16 02:32+00:00: arch/bli-021644-analysis-reviewer: Re-reviewing the analysis at 32f31b68d
- 2026-12-16 02:33+00:00: arch/bli-021644-analysis-reviewer: Re-review passed at 32f31b68d; non-blocking N1-N3 and designer notes in docs/reviews/2026-12-16-021644-analysis-review.md
- 2026-12-16 02:34+00:00: Designer notes: N1 line 29 times the sandboxed pmset run wrongly (10:23:37, not 10:32); N2 'night mode' also matches files in misk, macs, mitp, isos, none about this check; N3 line 45 'two fixed commands' is a count. Apple external display has vendor id 610 and would count as built-in, so the check false-fails (safe way); list as edge case. Explain each command to the human before asking approval of clamshell and no-dongle samples (he declined pmset until explained). Plan and macrospace section say 'reported': design changes both to 'safe'. Tags imp arch; not crossing.
- 2026-12-16 02:34+00:00: arch/bli-021644-designer: design started
- 2026-12-16 02:35+00:00: arch/bli-021644-designer: Design written: docs/designs/021644-night-mode-check-script-design.md; safe script night-mode-check, one Y/N for the human (default yes)
- 2026-12-16 02:36+00:00: arch/bli-021644-design-reviewer: Design review: sent back: AGENTS.md edit must wait for install; decision should ask the tier, not the script; stale section bullet; Written time. docs/reviews/2026-12-16-021644-design-review.md; review: fixes asked
- 2026-12-16 02:52+00:00: arch/bli-021644-designer: fixing design review findings
- 2026-12-16 02:52+00:00: arch/bli-021644-designer: Design fixed after review (D1-D5, C1-C3): steps in order, decision asks the tier
- 2026-12-16 02:53+00:00: arch/bli-021644-design-reviewer: re-review of design fixes at 4faf29742 passed; stage-move start refused (code todo full), coord-design to move it. docs/reviews/2026-12-16-021644-design-review.md; review: passed
- 2026-12-16 02:53+00:00: design review passed. Engineer: install waits until every agent is paused; AGENTS.md edit only after the install; decision 1 (tier: safe, default Y) still to ask the human via lead-arch, build the script as safe unless he says reported.


## The change

- One tool call, no prompt, says whether the Mac is on mains power and has an external display


## The human's words

- 2026-12-16 01:52+00:00 (via wow-lead): "can you update the ways of working so that when I switch on night mode, when I say it's night mode, you check that I've got the laptop plugged in and the HDMI dongle plugged in."
- 2026-12-16 ~02:00 UTC (via wow-lead): "Y" to a reported script for both checks; priority not asked, so medium for him to change

- Split: the harness part is arch item 021644
