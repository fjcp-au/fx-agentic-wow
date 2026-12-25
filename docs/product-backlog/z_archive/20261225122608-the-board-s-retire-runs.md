---
created: 2026-12-25 04:14:51+00:00
status: done
priority: immediate
tags: [bug, arch, app-neither]
---

# The board's retire runs git-worktree-remove.py from arch's old path, so finished items' worktrees are never removed


## The problem

- **What happens:** when an item closes, `queues.py close` (and the retire run) tries to remove its worktrees. Every removal is refused: `can't open file '.../fx-agents-arch/.microspace/reported-scripts/git-worktree-remove.py': [Errno 2] No such file or directory`.
- **Why:** 063609 (70a0e271b) moved `git-worktree-remove.py` out of arch's `.microspace/reported-scripts/` into the fx-agentic-wow package, but the queues code still runs it from the old path.
- **Effect:** finished items stay unarchived, with their worktrees and agents left behind. Today that's 063609, 121240, 122024, 122601, 064427, 063612 and 085205.


## The change

- The queues code (fx-agentic-wow package, wow/lead's) finds `git-worktree-remove.py` where it now lives, without a hard-coded path into arch.
- **Done when:** `queues.py retire` removes those worktrees and archives the items.


## The human's words

- 2026-12-25 03:21+00:00: "so only things related to moving the wows to a separate macrospace should proceed, and all of those should proceed"; "all such things should be immediate priority"


## Plan

- 2026-12-25 04:16+00:00 tech-lead: filed immediate under the human's 14:21 word, because the move (063609) caused it. The fix is in the fx-agentic-wow package, so it goes to wow/lead over the bridge.
- 2026-12-25 04:15+00:00: started by the board: arch/bli-122608-engineer
- 2026-12-25 04:45+00:00: fill: its agent is gone (no package bli-122608-engineer)
- 2026-12-25 04:46+00:00: started by the board: arch/bli-122608-engineer
