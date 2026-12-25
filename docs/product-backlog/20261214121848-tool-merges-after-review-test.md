---
created: 2026-12-14 12:18:47+00:00
status: todo
priority: low
tags: [enh, arch, misk, code-todo]
---

# The build tool should merge a branch once review test passes, not the engineer


## Plan

- From the move audit, "In place, but done differently": [2026-12-14-wow-move-audit.md](../audits/2026-12-14-wow-move-audit.md) (c3c0d1535); today engineers merge with a guard (coding `AGENTS.md`, 124411)
- 2026-12-22 00:33+00:00: the human 00:24 UTC (flow-lead): lowered to low from the medium review


## The change

- **The tool merges** a branch into main once its review test passes; the engineer no longer does
- **Done when:** a branch whose review test passes is merged by the tool, with no engineer step, as wow's design says


## The human's words

- 2026-12-14 20:05 to 12:08 UTC, via wow/lead, "Y" to "Should lead-arch file each of these as an item at normal priority, to bring them in line with the design? (Y/N)"
