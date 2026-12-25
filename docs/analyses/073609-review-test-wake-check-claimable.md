# 073609: the review-test wake check and what a reviewer can claim

- **Author:** `arch/bli-073609-analyst`
- **Backlog item:** [073609](../product-backlog/20261222073609-review-test-wake-check-counts-only-claimable.md)
- **Verdict:** already fixed by 225911 on 2026-12-22; close it, with one small leftover


## What the item says

- **Claim:** the wake check counts every item at review-test-todo, but `stage-move next review-test-doing` claims only items tagged `arch` alone
- **Evidence:** five wakes of test-reviewer-2 (015749, 145024, 020830 twice, 051143), each ending "nothing to claim"
- **Wanted:** the check counts only what `next` would claim


## What is true now

- **The five wakes are real,** but all fall between 17:09 and 18:21 on 2026-12-22, in test-reviewer-2's segment `2026-12-22T034354Z.jsonl`
  - their prompt was "pull it with `stage-move next review-test-doing`"
  - `next` claims only `sole_repo(item) == code` (`queues.py:2322`), so it answered "nothing to claim"
- **225911 was done on purpose** (commit `324bbaf3a`, design `z_archive/2026-12-22-225911-test-reviewer-wake-design.md`):
  - arch is the only pool, so every repo's item at review-test is the pool's work
  - the check counts all items `next --all` lists, and prints `top ID`
  - the prompt now says `stage-move ID start`, which an arch caller may use on any item
  - the design chose not to change `next`, since that changes claim rules for every stage
- **The item's fix would undo that:** counting only arch-alone items brings back the 225911 fault, where scki, isos, miha and misk items wait for a hand brief
- **Reminders now:**
  - test-reviewer-1 and -2: prompt says `stage-move ID start`, never `next`
  - test-reviewer-3: its second reminder says `ITEM start`; its first (`rm-2026-12-15T125124Z`) still says "take the head with `stage-move next review-test-doing`"
  - test-reviewer-3 last ran its reminders on 2026-12-23 03:09, so it may be idle or stopped


## What still wastes a wake

- **Not the repo filter,** but two other causes, neither in this item:
  - **all three members wake for one item,** and a second taker is refused: 162623
  - **the doer exclusion:** `claim` skips an item whose stage the caller did (`doers`, `queues.py:2322`), and the check cannot know which member wakes
- **A repo filter in the check** would not fix either


## Recommendation

- **Close 073609 as already done** by 225911; nothing to build
- **Leftover (an agent file, arch's to change):** edit test-reviewer-3's first reminder prompt to `stage-move ID start`, never `next`; the file is git-ignored, so there is no commit
- **The residual waste** belongs to 162623
- **No design needed;** not `crossing`
