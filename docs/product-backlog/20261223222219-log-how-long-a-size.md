---
created: 2026-12-23 22:22:19+00:00
status: todo
priority: low
tags: [imp, arch, code-todo, parent-070617]
---

# Log how long a size 2 claim waits for its second slot (arch)


## Plan

- Parent: [070617](20261222070617-log-how-long-a-size.md)
- Siblings: [222220](20261223222220-log-how-long-a-size.md) (misk)
- The parent's design gives the merge order. Mail arch/coord-code before merging, or before a step that needs a sibling's code, if a sibling must merge first.
- Code reviewer: read the siblings' branches where the children meet (a wire type, a copied file, a call across repos), and raise a mismatch with arch/coord-code.
