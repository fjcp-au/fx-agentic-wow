---
created: 2026-12-23 22:07:09+00:00
status: todo
priority: medium
tags: [imp, misk, code-todo, parent-072930, waits-on-220708]
---

# The board raises a blocker of an immediate item to immediate, and drops it back when the immediate item ends (misk)


## Plan

- Parent: [072930](20261223072930-board-raises-blockers-of-immediate.md)
- Siblings: [220708](20261223220708-the-board-raises-a-blocker.md) (arch)
- The parent's design gives the merge order. Mail arch/coord-code before merging, or before a step that needs a sibling's code, if a sibling must merge first.
- Code reviewer: read the siblings' branches where the children meet (a wire type, a copied file, a call across repos), and raise a mismatch with arch/coord-code.
