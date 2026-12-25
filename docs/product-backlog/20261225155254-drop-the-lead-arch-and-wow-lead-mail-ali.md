---
created: 2026-12-17 10:09:34+00:00
status: doing
priority: low
tags: [enh, by-hand, code-todo, wow]
---

# Drop the lead-arch and wow-lead mail aliases once nothing sends to the old names (ways-of-working part)

- **This item:** the part of arch item 175507 whose files moved to fx-agentic-wow
- **How it was split** (005139 list): the alias tables and the harness repos stay; the sweep reaches moved instructions and roles
- **The original text follows unchanged;** the harness part stays in arch

## Problem

- 093844 renames lead-arch to tech-lead and wow-lead to flow-lead, with two-way mail aliases in mama (`[mail.aliases]` in arch's and wow's `.microspace/config.toml`)
- Its design says the aliases go "once nothing sends to the old names", but no step does it (093844's arch review, A1)
- Left in place, the old names live on in code, instructions and habits, and nobody notices


## The change

- Find every sender of the old names: arch code (the hardcoded `lead-arch` address), instructions, skills, roles, misk scripts, and the mail archive since the switch-over
- Change each to the new name
- When a week of mail shows none to the old names, remove the two alias lines (a config edit: the human's approval)


## Plan

- Proposed priority medium (an enhancement, the human left it out)
- Waits for 093844's switch-over
- 2026-12-17 10:10+00:00: arch/lead-arch: filed from 093844's arch review A1 (coord-design's mail)
- 2026-12-17 10:25+00:00: arch/bli-175507-analyst: analysis written: docs/analyses/175507-drop-lead-mail-aliases.md. Archive shows only the resolved agent, so mama must log alias hits (add to 175505); then sweep leftovers, watch a week, remove the lines with the human's approval
- 2026-12-17 10:09+00:00: started by the board: arch/bli-175507-analyst
- 2026-12-17 10:10+00:00: arch/bli-175507-analyst: analysis written; mama must log alias hits, then sweep, watch a week, remove with the human's OK
- 2026-12-17 10:11+00:00: started by the board: arch/bli-175507-analysis-reviewer
- 2026-12-17 10:12+00:00: arch/bli-175507-analysis-reviewer: sent back: the week must start at the renames (no alias hit before), the drop isn't the human's word, say where old Fallback lines point. Review: docs/reviews/2026-12-17-175507-analysis-review.md
- 2026-12-17 10:12+00:00: started by the board: arch/bli-175507-analyst was there already
- 2026-12-17 10:13+00:00: arch/bli-175507-analyst: review findings fixed
- 2026-12-17 10:13+00:00: started by the board: arch/bli-175507-analysis-reviewer was there already
- 2026-12-17 10:13+00:00: arch/bli-175507-analysis-reviewer: re-review passed: week from the second rename, removal put to the human with the fallback-contact cost, 175505 told via coord-code. Review: docs/reviews/2026-12-17-175507-analysis-review.md
- 2026-12-17 10:14+00:00: started by the board: arch/bli-175507-designer
- 2026-12-17 10:14+00:00: arch/bli-175507-designer: design written: docs/designs/2026-12-17-175507-drop-lead-mail-aliases-design.md (cogency pass done; tagged by-hand, mama tag dropped; removal needs the human's Y/N at step 4)
- 2026-12-17 10:14+00:00: arch/bli-175507-designer: design written; by-hand; removal needs the human's Y/N at step 4
- 2026-12-17 10:14+00:00: started by the board: arch/bli-175507-design-reviewer
- 2026-12-17 10:16+00:00: arch/bli-175507-design-reviewer: design sent back: tell 175505 now about the alias log line (none told yet), name step 3's owner for the week, keep 093844's LEADS and fixtures in the sweep. Review: docs/reviews/2026-12-17-175507-design-review.md; review: fixes asked
- 2026-12-17 10:16+00:00: arch/bli-175507-design-reviewer: design sent back: B1 175505 not told of the alias log line, B2 no owner for the week, B3 sweep would strip 093844's LEADS and fixtures
- 2026-12-17 10:17+00:00: started by the board: arch/bli-175507-designer was there already
- 2026-12-17 10:17+00:00: arch/bli-175507-designer: review fixes done: 175505 told, owner for the week, kept list, four lines, route
- 2026-12-17 10:17+00:00: started by the board: arch/bli-175507-design-reviewer was there already
- 2026-12-17 10:18+00:00: arch/bli-175507-design-reviewer: re-review passed on 102f935b6: every finding fixed. Review: docs/reviews/2026-12-17-175507-design-review.md; review: passed
- 2026-12-17 10:18+00:00: arch/bli-175507-design-reviewer: re-review passed on 102f935b6: 175505 told of the log line, coord-code owns the week, 093844's kept names left alone
- 2026-12-17 10:18+00:00: coord-code (18:19): by-hand. Start only after 175504 to 175506 have merged and mama is installed. coord-code owns the week's watch (one reminder for the end date) and routes the step 4 question to the human via lead-arch. A stall flag during the watch week is expected.
- 2026-12-22 00:33+00:00: the human 00:24 UTC (flow-lead): lowered to low from the medium review

- Split: the harness part is arch item 175507
