---
created: 2026-12-17 09:48:35+00:00
status: todo
priority: medium
tags: [enh, code-todo, parent-032937]
---

# The stages should be defined in one place, which every copy reads (arch, misk) (misk) (ways-of-working part)

- **This item:** the part of arch item 094857 whose files moved to fx-agentic-wow
- **How it was split** (005139 list): misk child of 032937; scripts and tests moved; misk root `README.md` and `docs/technical-design.md` stay
- **The original text follows unchanged;** the harness part stays in arch

## Plan

- Parent: [032937](20261217032937-stages-in-one-place.md)
- Siblings: [094856](20261217094856-the-stages-should-be-defined.md) (arch)
- The parent's design gives the merge order. Mail arch/coord-code before merging, or before a step that needs a sibling's code, if a sibling must merge first.
- Code reviewer: read the siblings' branches where the children meet (a wire type, a copied file, a call across repos), and raise a mismatch with arch/coord-code.

- Split: the harness part is arch item 094857
