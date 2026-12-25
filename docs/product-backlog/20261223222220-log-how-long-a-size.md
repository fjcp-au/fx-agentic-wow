---
created: 2026-12-23 22:22:20+00:00
status: todo
priority: low
tags: [imp, misk, code-todo, parent-070617]
---

# Log how long a size 2 claim waits for its second slot (misk)


## Plan

- Parent: [070617](20261222070617-log-how-long-a-size.md)
- Siblings: [222219](20261223222219-log-how-long-a-size.md) (arch)
- The parent's design gives the merge order. Mail arch/coord-code before merging, or before a step that needs a sibling's code, if a sibling must merge first.
- Code reviewer: read the siblings' branches where the children meet (a wire type, a copied file, a call across repos), and raise a mismatch with arch/coord-code.
