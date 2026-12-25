---
created: 2026-12-23 22:15:38+00:00
status: todo
priority: low
tags: [enh, misk, code-todo, parent-105439, waits-on-221538]
---

# No test fails when build-queue's list of package folders drifts from arch's package_path (misk)


## Plan

- Parent: [105439](20261221105439-no-test-fails-when-build.md)
- Siblings: [221538](20261223221538-no-test-fails-when-build.md) (arch)
- The parent's design gives the merge order. Mail arch/coord-code before merging, or before a step that needs a sibling's code, if a sibling must merge first.
- Code reviewer: read the siblings' branches where the children meet (a wire type, a copied file, a call across repos), and raise a mismatch with arch/coord-code.
