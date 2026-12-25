---
created: 2026-12-23 19:59:17+00:00
status: todo
priority: medium
tags: [imp, arch, code-todo, parent-070615, waits-on-195917]
---

# Waiting build-queue run claims lapse before they get a slot (36 a week) (arch)


## Plan

- Parent: [070615](20261222070615-waiting-build-queue-run-claims.md)
- Siblings: [195917](20261223195917-waiting-build-queue-run-claims.md) (misk), [195919](20261223195919-waiting-build-queue-run-claims.md) (isos)
- The parent's design gives the merge order. Mail arch/coord-code before merging, or before a step that needs a sibling's code, if a sibling must merge first.
- Code reviewer: read the siblings' branches where the children meet (a wire type, a copied file, a call across repos), and raise a mismatch with arch/coord-code.
- 2026-12-23 20:02+00:00: coord-design: waits on 195917 (misk part first); the arch skill text describes the new behaviour
