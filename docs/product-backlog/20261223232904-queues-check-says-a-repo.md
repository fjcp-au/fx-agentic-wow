---
created: 2026-12-23 23:29:04+00:00
status: todo
priority: medium
tags: [bug, misk, code-todo, parent-065322, waits-on-232903]
---

# queues check says a repo has no child yet when its archived part is done (misk)


## Plan

- Parent: [065322](20261222065322-queues-check-counts-archived-parts.md)
- Siblings: [232903](20261223232903-queues-check-says-a-repo.md) (arch)
- The parent's design gives the merge order. Mail arch/coord-code before merging, or before a step that needs a sibling's code, if a sibling must merge first.
- Code reviewer: read the siblings' branches where the children meet (a wire type, a copied file, a call across repos), and raise a mismatch with arch/coord-code.
