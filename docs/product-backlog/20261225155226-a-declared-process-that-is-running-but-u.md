---
created: 2026-12-17 14:50:07+00:00
status: doing
priority: medium
tags: [enh, crossing, by-hand, code-todo]
---

# A declared process that is running but unhealthy should be able to say so, and alert the human (ways-of-working part)

- **This item:** the part of arch item 175811 whose files moved to fx-agentic-wow
- **How it was split** (005139 list): `_board-loop.py` moved; maha, scki, macs stay
- **The original text follows unchanged;** the harness part stays in arch

## Problem

- A declared process whose loop fails but keeps running stays `running`, so it never goes `failed`
- [175807](20261217175807-a-declared-process-that-fails.md) alerts the human only on `failed`, so such a process reaches nobody
- The [175800 design](../designs/z_archive/2026-12-17-222522-175800-board-loop-stops-at-limit-design.md), "The alert, filed as its own item", names this gap; until it closes, the board loop mails coord-code itself


## Done when

- A running declared process can report that it is unhealthy, and that report reaches the human by the route 175807 builds


## Plan

- 2026-12-17 14:50+00:00: filed by arch/bli-175807-designer, split out of 175807's design ([175807 design](../designs/2026-12-17-225200-175807-declared-process-failed-alert-design.md), "Left to others")
- 2026-12-17 14:51+00:00: started by the board: arch/bli-175811-analyst
- 2026-12-17 14:58+00:00: analysis: [175811 analysis](../analyses/2026-12-17-225800-175811-declared-process-unhealthy.md); a health file maha reads, new state `unhealthy`, alert by 175807's route; crossing; build after 175807
- 2026-12-17 14:51+00:00: arch/bli-175811-analyst: analysis written: health file maha reads, new unhealthy state, alert by 175807's route; crossing
- 2026-12-17 14:52+00:00: started by the board: arch/bli-175811-analysis-reviewer
- 2026-12-17 14:54+00:00: arch/bli-175811-analysis-reviewer: review analysis failed ([review](../reviews/2026-12-17-175811-analysis-review.md)): B1 mitp has no process-state list and needs at most a spec line (fix the tags, order and done-when); B2 the arch part waits for 175800's code; minor m1-m6. Re-review, focused, on the diff
- 2026-12-17 14:54+00:00: arch/bli-175811-analysis-reviewer: analysis review failed: mitp has no process-state list (fix tags, order, done-when); arch part waits for 175800's code; see docs/reviews/2026-12-17-175811-analysis-review.md
- 2026-12-17 14:56+00:00: started by the board: arch/bli-175811-analyst was there already
- 2026-12-17 15:00+00:00: arch/bli-175811-analyst: analysis revised after review: mitp out (nothing to change), arch part waits for 175800's code, health-max-age dropped, marker-line option weighed, stopped state named ([review](../reviews/2026-12-17-175811-analysis-review.md))
- 2026-12-17 14:56+00:00: arch/bli-175811-analyst: revised: mitp out, arch waits for 175800, setting dropped
- 2026-12-17 14:58+00:00: started by the board: arch/bli-175811-analysis-reviewer was there already
- 2026-12-17 14:59+00:00: arch/bli-175811-analysis-reviewer: re-review passed ([review](../reviews/2026-12-17-175811-analysis-review.md), "Re-review, focused"); every finding closed but two small ones
- Designer: drop "and a config format" from the analysis's `crossing` reason, since no setting is left; no new round needed
- 2026-12-17 14:59+00:00: arch/bli-175811-analysis-reviewer: re-review passed: mitp out, arch waits for 175800, setting dropped, stopped state named; designer drops "config format" from crossing reason
- 2026-12-17 15:02+00:00: started by the board: arch/bli-175811-designer
- 2026-12-17 15:07+00:00: design: [175811 design](../designs/2026-12-17-230600-175811-declared-process-unhealthy-design.md): the process prints 'fx-macroharness-health: unhealthy REASON' (or ok), maha reads its log every 15 s, new state unhealthy, alert by 175807's route; 4 repos (maha, scki, macs, arch), 3 builds; by-hand (maha after 175807, macs after scki, arch after 175800); analysis's crossing reason fixed (no config format)
- 2026-12-17 15:07+00:00: arch/bli-175811-designer: design written: health line in the process log, maha reads it, new unhealthy state, alert by 175807's route; 4 repos, 3 builds, by-hand
- 2026-12-17 15:09+00:00: started by the board: arch/bli-175811-design-reviewer
- 2026-12-17 15:12+00:00: arch/bli-175811-design-reviewer: design review: fixes asked (docs/reviews/2026-12-17-175811-design-review.md): B1 10-min repeat, B2 flag clear at exit, B3 echoed lines forge health, B4 arch drops streak mail too early; review: fixes asked
- 2026-12-17 15:12+00:00: started by the board: arch/bli-175811-designer was there already
- 2026-12-17 21:43+00:00: design revised after review (docs/reviews/2026-12-17-175811-design-review.md): B1 the 10-minute repeat fires on a repeated unhealthy line too; B2 the flag clears at each exit after a steady healthy run, and before an unhealthy is written; B3 others' text must not start a line (log() stamps every line, protocol.md says so); B4 the streak mail stays; m1-m5 fixed
- 2026-12-17 21:43+00:00: arch/bli-175811-designer: design revised after review: B1-B4 and m1-m5 fixed (68e4ebc83); cogency, philosophy and layering checks done
- 2026-12-17 21:43+00:00: started by the board: arch/bli-175811-design-reviewer was there already
- 2026-12-17 21:44+00:00: arch/bli-175811-design-reviewer: design re-review passed (docs/reviews/2026-12-17-175811-design-review.md, "Re-review, focused"): B1-B4 and m1-m5 closed; crossing, so on to review-arch; review: passed
- 2026-12-17 21:45+00:00: started by the board: arch/bli-175811-arch-reviewer
- 2026-12-17 21:48+00:00: arch/bli-175811-arch-reviewer: arch review passed ([review](../reviews/2026-12-18-175811-arch-review.md)): layering and cross-repo agreement hold; small findings A1-A3 left to code, below; no re-review
- macs engineer (A1): add `.unhealthy` beside `.running` in 081634's `processControlEntries` switch (Stop), with a test row; 081634 is already coded, so it won't do it
- maha engineer (A2): `look` reads all new bytes in 64 KiB chunks and keeps the last health line, so a lone `ok` before a large burst isn't lost; test it
- arch engineer (A3): 175800 is merged, so the arch part can go once maha's is in; the streak mail is at `_board-loop.py:127-128`; every board loop process (`board-sweep`, `board-fill`, `board-retire`) prints the line
- 2026-12-17 21:48+00:00: arch/bli-175811-arch-reviewer: arch review passed: layering and cross-repo agreement hold; A1-A3 small, left to code as Plan lines (docs/reviews/2026-12-18-175811-arch-review.md)
- 2026-12-22 11:23+00:00: arch/bli-103504-designer: 103504 merges first and changes Loop.once; rebase onto it, and put the sweep's step name (from sweep.json) in the unhealthy reason
- 2026-12-22 11:28+00:00: 103504 design: no step names; unaffected, rebases onto 103504 after it merges

- Split: the harness part is arch item 175811
