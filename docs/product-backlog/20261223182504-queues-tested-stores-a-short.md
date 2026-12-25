---
created: 2026-12-23 18:25:04+00:00
status: doing
priority: top
tags: [bug, arch, parent-120920, build-release-todo]
---

# queues tested stores a short commit or tree id as typed, so the release check never matches it and the item bounces back to test (arch)


## Plan

- Parent: [120920](20261222120920-queues-tested-keeps-short-ids.md)
- Siblings: [182505](z_archive/20261223182505-queues-tested-stores-a-short.md) (misk)
- The parent's design gives the merge order. Mail arch/coord-code before merging, or before a step that needs a sibling's code, if a sibling must merge first.
- Code reviewer: read the siblings' branches where the children meet (a wire type, a copied file, a call across repos), and raise a mismatch with arch/coord-code.
- 2026-12-23 18:32+00:00: arch/bli-182504-engineer: board said doing but item was still in code-todo; starting so pass can run
- 2026-12-23 18:34+00:00: arch/bli-182504-engineer: done, untested: full_id check in tested and release_check, tests, docs; fix/182504-full-ids 60a842616
- 2026-12-23 18:42+00:00: arch/bli-182504-code-reviewer: review-code pass at 60a842616: full_id as designed, both calls check before any read or move, tests cover short, non-hex, 41-char and uppercase ids. Small, left for the next agent in this item, no new round: `.microspace/roles/publisher/AGENTS.md:45` says `release-check ID COMMIT TREE` with no "full 40-character" (edit on main, since worktree `.microspace/*.md` is not writable). Sibling 182505's message wording differs from arch's (raised with misk/bli-182505-engineer, copy arch/coord-code); re-review, focused, not needed for arch
- 2026-12-23 18:37+00:00: arch/bli-182504-code-reviewer: board said doing but item was still in review-code-todo; starting so pass can run
- 2026-12-23 18:41+00:00: arch/bli-182504-code-reviewer: review-code pass at 60a842616: full_id as designed, checks before any read or move, tests cover short, non-hex and uppercase ids; one small doc line left in Plan
- 2026-12-23 18:52+00:00: arch/bli-182504-engineer: build-test started, slot granted
- 2026-12-23 18:53+00:00: arch/bli-182504-engineer: nothing to compile (Python); targeted tests pass (7)
- 2026-12-23 19:27+00:00: arch/bli-182504-tester: board said doing but item was still in test-todo; starting so pass can run
- 2026-12-23 19:28+00:00: arch/bli-182504-tester: test pass at 60a842616: queues tests 605 pass; other tests' 34 failures match main's (sandbox); new tests fail on old code, pass on fix
- 2026-12-23 19:30+00:00: arch/test-reviewer-1: test review started
- 2026-12-23 19:31+00:00: arch/test-reviewer-1: review-test pass at 60a842616: queues tests 605 pass, failures match main; tests cover every design case (full, short commit/tree, non-hex, 41-char, uppercase, no write, no send-back); publisher doc line fixed
- 2026-12-23 19:31+00:00: passed through human-review, regression (off)
