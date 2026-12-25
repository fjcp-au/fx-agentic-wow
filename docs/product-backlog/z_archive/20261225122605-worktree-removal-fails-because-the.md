---
created: 2026-12-25 03:25:54+00:00
status: done
priority: immediate
tags: [bug, arch, app-neither]
---

# worktree removal fails because the retire step calls git-worktree-remove.py, which 063609 deleted


## Plan

- 2026-12-25 03:25+00:00: Suggested priority: immediate, because the human said the wow move work is all immediate (14:21). Problem: the retire step after stage-move still calls arch .microspace/reported-scripts/git-worktree-remove.py. 063609 deleted it (commit 70a0e271b), so every worktree removal fails with 'No such file or directory'. Failed so far: fx-microprotocol/worktrees/bli-064216-engineer and fx-scopekit/worktrees/bli-063612-engineer. It keeps 8 items open: 063610, 063612, 063613, 064216, 121240, 122024, 122601, 122602. Same kind of fault as 122024. Found by the 085205 analysis reviewer. No existing item covers it (105751 is about cut-off removals, a different fault).
- 2026-12-25 03:28+00:00: Also reported by arch/coord-code (bug, 03:28 UTC): queue_retire.py in the fx-agentic-wow package still names the removed script. Fix options: point the retire step at the script's new home, or ship the script in the package. Eight finished worktrees are kept, so no work is lost. Suggested priority: high, because worktrees pile up. Duplicate of this item; not filed again.
