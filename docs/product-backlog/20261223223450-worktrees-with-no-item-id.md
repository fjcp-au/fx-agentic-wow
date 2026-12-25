---
created: 2026-12-23 22:34:49+00:00
status: todo
priority: low
tags: [bug, misk, code-todo, parent-112518, waits-on-111323]
---

# Worktrees with no item id (engineer-N, pub-*) are never removed (misk)


## Plan

- Parent: [112518](20261222112518-worktrees-with-no-item-id.md)
- Siblings: [223449](20261223223449-worktrees-with-no-item-id.md) (arch)
- The parent's design gives the merge order. Mail arch/coord-code before merging, or before a step that needs a sibling's code, if a sibling must merge first.
- Code reviewer: read the siblings' branches where the children meet (a wire type, a copied file, a call across repos), and raise a mismatch with arch/coord-code.
