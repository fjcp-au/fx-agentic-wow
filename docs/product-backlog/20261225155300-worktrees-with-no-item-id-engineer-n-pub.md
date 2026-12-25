---
created: 2026-12-23 22:34:49+00:00
status: todo
priority: low
tags: [bug, code-todo, parent-112518, waits-on-111323]
---

# Worktrees with no item id (engineer-N, pub-*) are never removed (arch) (ways-of-working part)

- **This item:** the part of arch item 223449 whose files moved to fx-agentic-wow
- **How it was split** (005139 list): the retire code moved (merged copy); the config line goes in arch's own `docs/queues/queues.toml`, which stayed
- **The original text follows unchanged;** the harness part stays in arch

## Plan

- Parent: [112518](20261222112518-worktrees-with-no-item-id.md)
- Siblings: [223450](20261223223450-worktrees-with-no-item-id.md) (misk)
- The parent's design gives the merge order. Mail arch/coord-code before merging, or before a step that needs a sibling's code, if a sibling must merge first.
- Code reviewer: read the siblings' branches where the children meet (a wire type, a copied file, a call across repos), and raise a mismatch with arch/coord-code.

- Split: the harness part is arch item 223449
