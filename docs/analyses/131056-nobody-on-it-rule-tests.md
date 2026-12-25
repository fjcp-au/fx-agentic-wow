# Analysis: tests for the board's nobody-on-it rule (131056)

Covers the four tests 112945's code review (R3) found missing.
Test-only change in arch: no design, config or wire change, so not `crossing`.


## Outcome

- **Four new tests pass** and each fails if its rule is broken:
  - worked parent at code-done
  - second "nobody on it" with the stage full, then room
  - standing agent with two items, no session
  - held build claim on a doing item
- **One small code fix** in `nobody()`, found by test 3: one wake mail per standing agent per pass, a flag still written for each item
- **The fix touches misk's copy** (`_queue_fill.py`): add the `misk` tag; the live board needs the resync

## Where the code and tests are

- **Rule:** `scripts/queue_fill.py`, `nobody()` (about line 411) and `queue_stalls.judge`, `nobody_moves`, `nobody_minutes`
- **Existing tests:** `tests/test_queue_fill.py`, "112945: an item with nobody on it" (about line 1478), helpers `doing_designs`, `Listing`, `flags`, `moves_to`, `on`
- **Worked-parent unit test:** `tests/test_queues.py:1576` (only `is_container`)

## The four tests

- **1. Worked parent at code-done** (the 080246 stall)
  - **Setup:** parent in `code-done` with a child, `queue_retire.item_agents` monkeypatched to list `bli-ID-engineer` for the parent (as `test_queues.py:1576` does), `code` stage `advance` on
  - **Act:** run the advance settle (`Queues._advanced`), then a fill pass with the review-code stage on
  - **Assert:** the parent moves to `review-code-todo` (by `advance`), and the next pick starts `bli-ID-code-reviewer`
  - **Place:** `tests/test_queue_fill.py` (needs the board and `board.started`)
- **2. Second "nobody on it" with the stage full**
  - **Setup:** `doing_designs`, then `on(board.paths, "design", limit="1")` (it defaults to 2); the item holding the only place has a live agent in the `Listing`, or it is put back too and frees the place; a prior `BY_FILL` "nobody on it" move in the stage (as the existing numbered-agent test does)
  - **Act:** a pass with another item holding the only place, then free the place and pass again
  - **Assert:** pass one starts nothing; pass two starts `bli-ID-designer-2`
- **3. Standing agent, two items, no session**
  - **Setup:** two `install-doing` items (standing stage, coordinator package from `queue_retire.package_path`, as the existing standing test does), presence `GONE`
  - **Assert:** one wake mail to the coordinator, `act-per-pass` counts it once (`woken` is keyed by agent), nothing held back in the log
  - **Design:** one wake mail per agent, counted once ([112945 design](../designs/z_archive/2026-12-22-112945-board-finds-items-with-nobody-on-them-design.md), line 131)
  - **Today's code sends two:** a standing item has `back` false, so a WAKE verdict goes to `tell`, and `owed` is checked against `known`, keyed per item
  - **Fix (in this item):** in `nobody()`, mail once per agent per pass for a standing agent's WAKE verdicts; still write the flag for each item
  - **The test fails on today's code** and passes with the fix
- **4. Held build claim on a doing item**
  - **Setup:** item in `build-test-doing` (or `code-doing`), no session, `board.paths.builds` has a `waiting` claim for it (as `test_021024_a_held_claim_keeps_the_record` does)
  - **Assert:** no move, no mail, no flag: `nobody()` skips items where `fresh.building(item)` is true

## Edge cases and risks

- **Test 1:** give `bli-ID-engineer` to the `Listing`, live, so the parent counts as worked and its engineer isn't judged gone; `Stops` already patches `item_agents` from its names, so no second patch
- **Sandbox:** run with `TMPDIR=$MICA_AGENT_TMP`; arch tests that make an `*.agent` fail sandboxed (memory), and `Listing` creates packages, so these run at the test stage, not by the engineer sandboxed

## Size

- About 80 lines of tests in one file; one engineer, one commit
