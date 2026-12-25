---
created: 2026-12-22 12:09:20+00:00
status: doing
priority: top
tags: [bug, arch, misk, app-neither, build-release-todo]
---

# queues tested stores a short commit or tree id as typed, so the release check never matches it and the item bounces back to test


## Plan

- 2026-12-22 12:09+00:00: Filed from arch/coord-code mail 120911. queues tested stores a short commit or tree id as typed. release_check (scripts/queues.py:2362) compares trees as exact strings, so the release check never matches and the item bounces back to test. 115156 got 4493e09a6; 114756 bounced the same way until its tester used the full commit hash. 092138 and 114756 also reached release with nothing recorded. Fix idea: tested resolves commit and tree to full ids with git rev-parse, or refuses an id that is not 40 characters. The tester could leave the tree out, since it follows from the commit. Suggested priority: top, because it sends items back through test and review-test; the human sets it.
- 2026-12-23 15:05+00:00: priority top (no-priority review, the human 01:37): short ids make the release check never match, bouncing items back through test and review-test; small fix
- 2026-12-23 15:18+00:00: started by the board: arch/bli-120920-investigator
- 2026-12-23 15:25+00:00: analysis in docs/analyses/120920-queues-tested-keeps-short-ids.md: compare trees by prefix (7+ hex) in release_check and refuse non-hex ids in tested; no git lookup, the repo is not known to queues
- 2026-12-23 15:19+00:00: arch/bli-120920-investigator: analysis docs/analyses/120920-queues-tested-keeps-short-ids.md: prefix compare in release_check, validate hex ids
- 2026-12-23 15:45+00:00: arch/bli-120920-analysis-reviewer: analysis review started
- 2026-12-23 15:48+00:00: arch/bli-120920-analysis-reviewer: send back: fix covers only arch scripts/queues.py, but the queues tool runs misk's _queues.py; see docs/reviews/2026-12-24-120920-analysis-review.md
- 2026-12-23 16:04+00:00: arch/bli-120920-investigator: fixing the analysis after review
- 2026-12-23 16:06+00:00: arch/bli-120920-investigator: analysis fixed: misk part, publisher side, full-id-only chosen over prefix
- 2026-12-23 16:15+00:00: arch/bli-120920-analysis-reviewer: re-review started
- 2026-12-23 16:18+00:00: arch/bli-120920-analysis-reviewer: re-review pass with notes: refuse bad input before the send-back; misk resync may need a hand merge; see docs/reviews/2026-12-24-120920-analysis-review.md
- 2026-12-23 16:47+00:00: arch/bli-120920-designer: design docs/designs/2026-12-24-034700-120920-queues-tested-full-ids-design.md: full 40-hex ids only in tested and release-check, refuse before send-back; arch part, then misk hand merge; cogency pass done
- 2026-12-23 16:47+00:00: arch/bli-120920-designer: design started (board had not moved it)
- 2026-12-23 16:48+00:00: arch/bli-120920-designer: design: full 40-hex ids only in tested and release-check; arch then misk
- 2026-12-23 16:50+00:00: started by the board: arch/bli-120920-designer
- 2026-12-23 16:52+00:00: fill: its agent is gone (no package bli-120920-design-reviewer)
- 2026-12-23 17:01+00:00: arch/bli-120920-design-reviewer: review: fixes asked: existing fake-id tests (3 files), ship SKILL.md:58, split via wait-on; see docs/reviews/2026-12-24-120920-design-review.md
- 2026-12-23 17:03+00:00: started by the board: arch/bli-120920-design-reviewer
- 2026-12-23 17:03+00:00: arch/bli-120920-designer: design fixed after review: tests counted, ship skill line, wait-on split
- 2026-12-23 17:11+00:00: started by the board: arch/bli-120920-design-reviewer was there already
- 2026-12-23 18:10+00:00: fill: nobody on it: bli-120920-design-reviewer has had no session for 58 minutes
- 2026-12-23 18:21+00:00: started by the board: arch/bli-120920-design-reviewer was there already
- 2026-12-23 18:23+00:00: arch/bli-120920-design-reviewer: re-review of 3f660d298: all 3 findings fixed; see docs/reviews/2026-12-24-120920-design-review.md; review: passed
- Child (arch): [182504](20261223182504-queues-tested-stores-a-short.md)
- Child (misk): [182505](z_archive/20261223182505-queues-tested-stores-a-short.md)
