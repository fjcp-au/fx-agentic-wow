---
created: 2026-12-18 15:20:30+00:00
status: doing
priority: high
tags: [bug, misk, test-todo]
---

# misk's queue copy still sends a failed test review back to build-test, not test


## The problem

- **arch main sends a failed test review back to test** (`SEND_BACK["review-test"] = "test"`, 144420, commit 37b85653e)
- **misk main still says `"build-test"`:** 164849's misk part (133028, v1.93.59) didn't port it, and 143522 doesn't either
- **So a failed test review lands a stage early,** in build-test; 143521's no-build path walks it on, so it still works
- **Found by** test-reviewer-1 while passing 143522 (2026-12-18 15:20+00:00), relayed by wow/flow-lead


## Done when

- **misk's `SEND_BACK["review-test"]` is `"test"`,** as arch's is, with a test
- **The test reviewer role's stopgap line goes** (`.microspace/roles/test-reviewer/AGENTS.md`, "until ... is installed")


## Plan

- Clear and small, so it goes straight to code (no analysis or design)
- Not a blocker for tonight's misk install of 133028 and 143522 (Flow Lead, 23:20)
- Not blocking either: misk's `NO_BUILD_BACK` is typed in by hand where arch's is worked out; the values are the same
- Suggested priority: medium, because a send-back still works, one stage early
- 2026-12-18 16:03+00:00: started by the board: misk/2026-12-19-000307+0800
- 2026-12-18 16:03+00:00: misk/bli-152030-engineer: SEND_BACK["review-test"]="test" in _queues.py + guard test updated; branch fix/152030-send-back-test 24b126f; untested
- 2026-12-18 16:04+00:00: board's move hit a lock; moved by hand
- 2026-12-18 16:04+00:00: misk/bli-152030-code-reviewer: 3 findings on 24b126f: test_stage_move.py:137 still expects review-test to build-test; stage-move.py and README text say build-test; REVIEWED override differs from arch
- 2026-12-18 16:05+00:00: started by the board: misk/bli-152030-engineer was there already
- 2026-12-18 16:05+00:00: misk/bli-152030-engineer: review fixes on a165790 (stage-move test and text, REVIEWED override dropped); untested
- 2026-12-18 16:05+00:00: started by the board: misk/bli-152030-code-reviewer was there already
- 2026-12-18 16:06+00:00: misk/bli-152030-code-reviewer: re-review, focused (commit diff only, findings were 3 small lines): a165790 closes all 3. Left for the next stage's agent, no new round: stage-move.py line 2 now reads 'for an item tagged no-build, publish goes to test, from any other stage it is refused' as if a no-build review-test fail were refused; reword so the refusal reads as for a stage with no send-back
- 2026-12-18 16:06+00:00: misk/bli-152030-code-reviewer: re-review passes a165790: all 3 findings closed; one wording nit in stage-move.py line 2 left as a Plan line
- 2026-12-18 21:34+00:00: misk/bli-152030-engineer: build-test: compiling the changed Python files
- 2026-12-18 21:34+00:00: misk/bli-152030-engineer: build ok: changed Python files compile on a165790 (nothing else to build); tests run in test
