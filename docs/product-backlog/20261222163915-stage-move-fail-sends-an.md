---
created: 2026-12-22 16:39:15+00:00
status: todo
priority: top
tags: [bug, arch, misk, app-neither]
---

# stage-move fail sends an item back from any stage, even one the caller isn't reviewing

- Suggested priority: top, because it is a bug in the queue tools that undid finished work
- Found in 113518's test review, reported by test-reviewer-1 through Flow Lead (2026-12-22 16:24+00:00)


## Problem

- `stage-move fail` from an arch caller sends an item back from whatever stage it is in, even a stage the caller isn't reviewing
- At 16:22:59 UTC, test-reviewer-1's fail pulled 113518 from build-release-doing back to code-todo, though 113518 had already left review test


## Outcome wanted

- `stage-move fail` refuses unless the item is in the stage the caller's role reviews (its review stage's doing), naming the stage it is in
- Reproduce first: a fail on an item in a later stage, in a test


## The human's words

- None yet


## Plan

- 2026-12-22 16:40+00:00: filed by Tech Lead
