# Review-test wake check: no behavior change, fix its description

- **Author:** `arch/bli-073609-designer`
- **Fallback contact:** `arch/tech-lead`, if the author is unresponsive
- **Don't edit this design yourself:** ask the author, or the fallback contact, by macromail
- **Backlog item:** [073609](../product-backlog/20261222073609-review-test-wake-check-counts-only-claimable.md)

- Covers 073609 only
- The [analysis](../analyses/073609-review-test-wake-check-claimable.md) and its [review](../reviews/2026-12-24-073609-analysis-review.md) found the item's wanted fix already done by 225911


## Overview

- **No filter is added:** the wake check keeps counting every item `next` offers at review-test, whatever its repo tags
- **Why:** arch is the only pool, and 225911 chose this on purpose; the item's filter would undo it
- **The five wasted wakes** came from an old reminder prompt that said `next`; the prompt now says `stage-move ID start`
- **What is left:** the tool's description still says the old thing, and agents read it as the tool's text
- **The change:** one description line in the script, the same line in its test, and one reminder
- **Size:** one file, one test line, one reminder, one repo (arch); not crossing; no `by-hand`, no `wait-on`
- **The `misk` tag is dropped:** misk has no code to change


## Decisions for the human

- **None to ask now**
- **The install** (below) needs his approval at install time, as every copy under `~/.config/fx-agents/` does


## Detail for the engineers


### The code change

- **File:** `scripts/tools/review-test-wake-check/review-test-wake-check.py`, front matter line 2 (`description`)
- **Edit:** replace "when an item of the member's repo CODE can be claimed at review-test now" with "when an item can be claimed at review-test now (every repo's item counts; CODE names the pool and is not a filter)"
- **Same edit in the test:** `FRONT_MATTER` at `tests/test_review_test_wake_check.py:28` holds the same line and must match
- **No behavior change, no new setting, no guard dropped**
- **The code part merges now**, with the test run once


### The install

- **Why it is not routine:** the script is not in misk's manifest, so no tool installs it; it is copied by hand to `~/.config/fx-agents/reported-scripts.local/review-test-wake-check.py`
- **Owner:** job item [174546](../product-backlog/20261223174546-install-the-review-test-wake.md), filed with this design; `arch/coord-release` does the copy with one unsandboxed `cp`, and the human approves the call
- **The cost:** a script there is a tool for every agent in every microspace, so the new description changes every agent's prompt
  - each agent that starts or restarts afterwards writes its whole cache afresh
- **When:** only when every agent is paused, or together with the next change to the user-level tools ("Keep the prompt cache warm" in the macrospace `AGENTS.md`)
- **Until then** the installed copy keeps the old description; nothing breaks, since only the text differs
- **073609 goes on through its stages** to the end as normal; the install is not part of it
- **174546 closes** when the copy is done


### The reminder

- **What:** test-reviewer-3's first reminder (`rm-2026-12-15T125124Z`) says `stage-move next review-test-doing`
- **Owner:** `arch/test-reviewer-3`, which alone can change its own reminders: it cancels `rm-2026-12-15T125124Z` and sets it again with `stage-move ID start`
- **Request:** `arch/coord-code` mails it, before 073609 closes
- **Why:** an agent that follows it makes the wasted call again
