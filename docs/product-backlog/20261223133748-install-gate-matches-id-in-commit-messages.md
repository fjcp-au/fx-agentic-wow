---
created: 2026-12-23 13:37:48+00:00
status: todo
priority: top
tags: [arch, misk, bug, app-neither]
---

# The install gate matches other items' branches by the id in commit messages, so an unrelated branch can hold a release


## Plan

- 2026-12-23 13:37+00:00: Suggested priority: top, because it stalls immediate items. The human's word sets it. Found by coord-release: 094507 (mitp, v8.58.0) is held at publish-done by 094508's branch feat/model-output-scki and 094504's branch feat/094504-thinking-delta, whose commits only name 094507. --merged BRANCH doesn't help. Fix: the gate matches only branches named for the item, or only the item's own commits.
- 2026-12-23 15:30+00:00: priority top (no-priority review, the human 01:37): an unrelated branch holds releases at the install gate, stalling immediate items (094507 now)
