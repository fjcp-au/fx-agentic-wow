---
created: 2026-12-24 05:44:08+00:00
status: todo
priority: none
tags: [bug, arch, maha, app-neither, analyse-todo]
---

# The board starts a repo item's publisher in arch, where it cannot build that repo's release


## Plan

- 2026-12-24 05:44+00:00: Suggested priority: high (the human's call for the real priority). What: for 050103 (maha), the board started arch/bli-050103-publisher at 16:29 for build-release. From arch, the sandbox refuses writes in fx-macroharness: a touch in its tmp/ failed with 'Operation not permitted'. The asset build needs tmp/release/<version>/ there, and publish-release reads assets relative to the microspace root. coord-release told it to stand down at 16:30, so the item sat at build-release-doing with nobody on it. Asked: the board starts a repo item's publisher in that repo's microspace; or the publisher hands over to that repo, and the Plan says who has it. Seen on 050103 (immediate, part of 094500). Not the minimum needed to unblock it (coord-release is starting a maha publisher), so not immediate. Source: wow/flow-lead mail 20261224054357.
- 2026-12-24 05:44+00:00: placed by wow/flow-lead: filed with no stage; priority none (the human's call), suggested high
