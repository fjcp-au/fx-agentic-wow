---
created: 2026-12-17 09:48:35+00:00
status: todo
priority: medium
tags: [enh, code-todo, parent-032937]
---

# The stages should be defined in one place, which every copy reads (arch, misk) (arch) (ways-of-working part)

- **This item:** the part of arch item 094856 whose files moved to fx-agentic-wow
- **How it was split** (005139 list): arch child of 032937; code and docs moved; arch's `queues.toml` data and its own `AGENTS.md` stage list stay
- **The original text follows unchanged;** the harness part stays in arch

## Plan

- Parent: [032937](20261217032937-stages-in-one-place.md)
- Siblings: [094857](20261217094857-the-stages-should-be-defined.md) (misk)
- The parent's design gives the merge order. Mail arch/coord-code before merging, or before a step that needs a sibling's code, if a sibling must merge first.
- Code reviewer: read the siblings' branches where the children meet (a wire type, a copied file, a call across repos), and raise a mismatch with arch/coord-code.
- 2026-12-18 02:42+00:00: arch/bli-022055-designer: 022055 (immediate) edits code this item moves (is_held, column_breach, rest_paused, sweep_writes, _move, Snapshot and the board): 022055 merges first; rebase on it and carry its names (WAITING, WAITS_ON, is_waiting, waits_on, rest_held, clear_waits, wait-on, Queues.is_released); see docs/designs/z_archive/2026-12-18-022055-waits-on-item-rests-in-todo-design.md, Order with other items

- Split: the harness part is arch item 094856
