---
created: 2026-12-17 10:22:26+00:00
status: todo
priority: medium
tags: [enh, misk, code-todo, parent-175503, by-hand]
---

# The board should move an item with nothing to release past publish and install by itself (misk)


## Plan

- Parent: [175503](20261217175503-board-skips-publish-nothing-to-release.md)
- Siblings: [175513](20261217175513-the-board-should-move-an.md) (arch)
- The parent's design gives the merge order. Mail arch/coord-code before merging, or before a step that needs a sibling's code, if a sibling must merge first.
- Code reviewer: read the siblings' branches where the children meet (a wire type, a copied file, a call across repos), and raise a mismatch with arch/coord-code.
- 2026-12-17 10:22+00:00: by-hand. Misk child: a plain resync of the queue code, after 175513 (arch) merges into main. Order among the queued Queues-split resyncs. Notes (arch review docs/reviews/2026-12-17-175503-arch-review.md): N1 docs/ways-of-working.md:35 holds a fourth stage list; N3 if build-release fill is ever switched on, it must skip a no-release item.
