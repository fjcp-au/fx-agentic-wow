---
created: 2026-12-17 10:23:37+00:00
status: todo
priority: low
tags: [imp, arch, code-todo, parent-015327]
---

# The build queue should warn when a second agent claims for the same item (arch)


## Plan

- Parent: [015327](20261213015327-the-build-queue-should-warn.md)
- Siblings: [175702](20261217175702-the-build-queue-should-warn.md) (misk)
- The parent's design gives the merge order. Mail arch/coord-code before merging, or before a step that needs a sibling's code, if a sibling must merge first.
- Code reviewer: read the siblings' branches where the children meet (a wire type, a copied file, a call across repos), and raise a mismatch with arch/coord-code.
