---
created: 2026-12-18 09:25:45+00:00
status: doing
priority: high
tags: [enh, misk, parent-003959, build-test-todo, waits-on-050944]
---

# Backlog items should have two levels: the item, which has value on its own, and its tasks, which deliver it (misk)


## Plan

- Parent: [003959](20261218003959-two-level-items.md)
- Siblings: [050944](20261218050944-backlog-items-should-have-two.md) (arch)
- The parent's design gives the merge order. Mail arch/coord-code before merging, or before a step that needs a sibling's code, if a sibling must merge first.
- Code reviewer: read the siblings' branches where the children meet (a wire type, a copied file, a call across repos), and raise a mismatch with arch/coord-code.
- 2026-12-18 09:25+00:00: the human 17:27: code now against arch 050944's pushed branch (feat/050944-two-level-items); after code review hold by-hand in build-test-todo until 050944 merges.
- 2026-12-18 09:30+00:00: started by the board: misk/bli-092545-engineer
- 2026-12-18 09:31+00:00: misk/bli-092545-engineer: code done, untested: hand-merge of arch 050944 (feat/050944-two-level-items 9be0339a6) into misk's queue copies; branch feat/092545-two-level-items d2881a3
- 2026-12-18 09:31+00:00: started by the board: misk/bli-092545-code-reviewer
- 2026-12-18 09:33+00:00: misk/bli-092545-code-reviewer: review-code passed: d2881a3 matches arch 050944 (2928490e5..9be0339a6) line for line in code and tests; README and fx-agents-start done; hold by-hand until 050944 merges, then check its commits on arch main still match
