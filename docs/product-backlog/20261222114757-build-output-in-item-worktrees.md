---
created: 2026-12-22 11:47:56+00:00
status: doing
priority: top
tags: [bug, misk, parent-111323, build-test-todo]
---

# Build output in item worktrees fills the disk below the build floor, so every build stops (misk)


## Plan

- Parent: [111323](20261222111323-build-output-in-item-worktrees.md)
- Siblings: [114755](z_archive/20261222114755-build-output-in-item-worktrees.md) (arch), [114756](20261222114756-build-output-in-item-worktrees.md) (miha)
- The parent's design gives the merge order. Mail arch/coord-code before merging, or before a step that needs a sibling's code, if a sibling must merge first.
- Code reviewer: read the siblings' branches where the children meet (a wire type, a copied file, a call across repos), and raise a mismatch with arch/coord-code.
- 2026-12-22 11:49+00:00: started by the board: misk/bli-114757-engineer
- 2026-12-22 11:55+00:00: misk/bli-114757-engineer: code on fix/114757-build-output-worktrees (785aa5e), untested; keys added to build-queue.toml
- 2026-12-22 11:56+00:00: started by the board: misk/2026-12-22-225604+1100
- 2026-12-22 11:59+00:00: misk/bli-114757-code-reviewer: review-code: code matches the design; sent back for docs: build-queue.toml keys in fx-agents-config skill, 114757 hand changes in local-reported-scripts/README.md, one nit. Cross-repo gap raised with coord-code
- 2026-12-22 11:59+00:00: started by the board: misk/bli-114757-engineer was there already
- 2026-12-22 12:00+00:00: misk/bli-114757-engineer: review fixes committed (667ee81), docs only
- 2026-12-22 12:00+00:00: misk/bli-114757-code-reviewer: review-code: re-review of 667ee81 (doc fixes)
- 2026-12-22 12:01+00:00: misk/bli-114757-code-reviewer: review-code: passed at 667ee81; every finding closed. Open with arch/coord-code: arch's copy of the queue code (sweep warning, build_state, queue_retire) lacks 114757
- 2026-12-22 13:44+00:00: misk/bli-114757-engineer: build-test: compile check
- 2026-12-22 13:44+00:00: misk/bli-114757-engineer: py_compile of all changed Python files clean
- 2026-12-22 13:45+00:00: started by the board: arch/bli-114757-tester
- 2026-12-22 13:46+00:00: arch/bli-114757-tester: tests/test_build_queue.py fails to collect: new tests inserted at line 1327 between @pytest.mark.parametrize(key,value) and test_set_refuses_a_bad_key_or_value; move the decorator back (line 1326)
- 2026-12-22 13:46+00:00: started by the board: misk/bli-114757-engineer was there already
- 2026-12-23 00:27+00:00: held under the human's 2026-12-23 hold; nobody on it
- 2026-12-23 09:03+00:00: started by the board: misk/bli-114757-engineer was there already
- 2026-12-23 09:04+00:00: misk/bli-114757-engineer: fixed the test collection error (decorator back on its test), 7f0c86d, untested
- 2026-12-23 09:05+00:00: started by the board: misk/bli-114757-code-reviewer was there already
- 2026-12-23 09:06+00:00: misk/bli-114757-code-reviewer: review-code: focused re-review of 7f0c86d: parametrize decorator back on test_set_refuses_a_bad_key_or_value; nothing else changed since the 667ee81 pass
- 2026-12-23 18:00+00:00: misk/bli-114757-engineer: build-test: compile check
- 2026-12-23 18:02+00:00: misk/bli-114757-engineer: py_compile of changed Python and test files clean at 7f0c86d
- 2026-12-23 18:09+00:00: arch/bli-114757-tester: test: starting full suite at 7f0c86d
- 2026-12-23 20:23+00:00: arch/bli-114757-tester: test at 7f0c86d, host run: 9 fail in test_queue_retire (7), test_queue_watch (1), test_queues (1); main passes all of them. Retire sweep says "left alone ... before publish" and cleans 0.0 GB
- 2026-12-23 20:26+00:00: started by the board: misk/bli-114757-engineer was there already
- 2026-12-23 20:29+00:00: misk/bli-114757-engineer: rebased on main 8aeb8ed; fixed the 9 host failures (981a5b4), untested
- 2026-12-23 20:34+00:00: started by the board: misk/bli-114757-code-reviewer was there already
- 2026-12-23 20:35+00:00: misk/bli-114757-code-reviewer: review-code: focused re-review of 981a5b4 and the rebase on 8aeb8ed: sweep lines split one per line, tests fit the new rules; rebase clean. Passed
