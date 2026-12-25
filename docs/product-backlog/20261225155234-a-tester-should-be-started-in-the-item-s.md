---
created: 2026-12-23 19:13:12+00:00
status: todo
priority: medium
tags: [enh, code-todo, parent-165838]
---

# A tester should be started in the item's own repo, as code, review code and build test are (arch) (ways-of-working part)

- **This item:** the part of arch item 191312 whose files moved to fx-agentic-wow
- **How it was split** (005139 list): all moved except the arch config allow lines for the role path (design 165838, "Size")
- **The original text follows unchanged;** the harness part stays in arch

## Plan

- Parent: [165838](20261218165838-a-tester-should-be-started.md)
- Siblings: [191313](20261223191313-a-tester-should-be-started.md) (misk)
- The parent's design gives the merge order. Mail arch/coord-code before merging, or before a step that needs a sibling's code, if a sibling must merge first.
- Code reviewer: read the siblings' branches where the children meet (a wire type, a copied file, a call across repos), and raise a mismatch with arch/coord-code.

- Split: the harness part is arch item 191312
