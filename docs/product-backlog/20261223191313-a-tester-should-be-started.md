---
created: 2026-12-23 19:13:13+00:00
status: todo
priority: medium
tags: [enh, misk, code-todo, parent-165838, waits-on-191312]
---

# A tester should be started in the item's own repo, as code, review code and build test are (misk)


## Plan

- Parent: [165838](20261218165838-a-tester-should-be-started.md)
- Siblings: [191312](20261223191312-a-tester-should-be-started.md) (arch)
- The parent's design gives the merge order. Mail arch/coord-code before merging, or before a step that needs a sibling's code, if a sibling must merge first.
- Code reviewer: read the siblings' branches where the children meet (a wire type, a copied file, a call across repos), and raise a mismatch with arch/coord-code.
- 2026-12-23 19:19+00:00: coord-design: misk part of 165838; waits on 191312 (arch part) to be installed, per the human's wait-on rule (not by-hand)
