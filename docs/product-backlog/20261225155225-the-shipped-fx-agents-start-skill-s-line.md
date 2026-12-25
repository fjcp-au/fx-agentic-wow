---
created: 2026-12-17 10:24:02+00:00
status: todo
priority: medium
tags: [imp, code-todo, parent-071323]
---

# The shipped fx-agents-start skill's line 208 gives a stale start role (misk) (ways-of-working part)

- **This item:** the part of arch item 175738 whose files moved to fx-agentic-wow
- **How it was split** (005139 list): lines 130-242 moved to agent-practice; line 67 stays in misk
- **The original text follows unchanged;** the harness part stays in arch

## Plan

- Parent: [071323](20261216071323-fx-agents-start-stale-line.md)
- Siblings: [175737](20261217175737-the-shipped-fx-agents-start.md) (arch)
- The parent's design gives the merge order. Mail arch/coord-code before merging, or before a step that needs a sibling's code, if a sibling must merge first.
- Code reviewer: read the siblings' branches where the children meet (a wire type, a copied file, a call across repos), and raise a mismatch with arch/coord-code.

- Split: the harness part is arch item 175738
