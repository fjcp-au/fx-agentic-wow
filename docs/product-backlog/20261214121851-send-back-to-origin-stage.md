---
created: 2026-12-14 12:18:48+00:00
status: todo
priority: medium
tags: [enh, arch, misk, code-todo]
---

# A send-back should go to the stage where the fault began, not only the previous stage


## Plan

- From the move audit, "In place, but done differently": [2026-12-14-wow-move-audit.md](../audits/2026-12-14-wow-move-audit.md) (c3c0d1535); `docs/ways-of-working.md` sends back only to the previous stage


## The change

- **A send-back** goes to the stage where the fault began (e.g. a design fault found in test goes to design), not only the previous stage
- **Done when:** the tools and the ways of working let a reviewer send an item back to the stage the fault began in


## The human's words

- 2026-12-14 20:05 to 12:08 UTC, via wow/lead, "Y" to "Should lead-arch file each of these as an item at normal priority, to bring them in line with the design? (Y/N)"
