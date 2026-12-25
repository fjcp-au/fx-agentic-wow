---
created: 2026-12-17 10:23:37+00:00
status: todo
priority: low
tags: [imp, code-todo, parent-015327]
---

# The build queue should warn when a second agent claims for the same item (misk) (ways-of-working part)

- **This item:** the part of arch item 175702 whose files moved to fx-agentic-wow
- **How it was split** (005139 list): misk child of 015327; script and test moved; misk root `README.md` stays
- **The original text follows unchanged;** the harness part stays in arch

## Plan

- Parent: [015327](20261213015327-the-build-queue-should-warn.md)
- Siblings: [175701](20261217175701-the-build-queue-should-warn.md) (arch)
- The parent's design gives the merge order. Mail arch/coord-code before merging, or before a step that needs a sibling's code, if a sibling must merge first.
- Code reviewer: read the siblings' branches where the children meet (a wire type, a copied file, a call across repos), and raise a mismatch with arch/coord-code.

- Split: the harness part is arch item 175702
