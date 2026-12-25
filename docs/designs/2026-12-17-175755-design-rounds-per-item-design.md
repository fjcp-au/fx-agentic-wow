# Design 175755: count design rounds per item

- **Author:** `arch/bli-175755-designer`
- **Fallback contact:** `arch/lead-arch`, if the author is unresponsive
- **Don't edit this design yourself:** ask the author, or the fallback contact, by macromail
- **Backlog item:** [175755](../product-backlog/20261217175755-design-rounds-per-item-are.md)
- **Analysis:** [175755-design-rounds-per-item](../analyses/175755-design-rounds-per-item.md) and [its review](../reviews/2026-12-17-175755-analysis-review.md) (F1 to F5)
- **Design review:** [first review](../reviews/2026-12-17-175755-design-review.md) (B1 to B3, N1 to N5); this version answers it
- **Parent:** 190138's design (in arch's archive), cut 2, line 67 to 69
- **Builds on:** [175746's token report](2026-12-17-183700-175746-token-report-design.md)


## Overview

- **The idea:** a design round is one pass of the designer; the report counts rounds per item and the tokens each round spent
- **No new command:** a pure function module `docs/queue_rounds.py` decides where each round starts, and `docs/token_report.py` (175746) gets a `--rounds` view that uses it
- **This follows 190138's line 69:** no new `queues.py rounds`; the analysis proposed one and the parent design replaced it
- **One round definition,** used for the counts and for cutting tokens into rounds
- **Built on `Move.is_back`** for send-backs, shown as a separate count by kind
- **Two commits:**
  - first, `queue_rounds.py` and its tests; it needs nothing from 175746
  - second, the `--rounds` view in `token_report.py`, after 175746 merges
- **Not crossing:** one repo, no wire type, no config, no new command


## Decisions for the human

- None: nothing here is reserved for him
- **Taken with no question:**
  - `measures` is not extended (see "Why not `measures`")
  - `rounds` is not added to the `queues` tool or to misk's copy


## Detail for the engineers


### The round definition

- **A round starts** at a move into `design-doing` (not a `stays` move) when either:
  - it is the item's first move into `design-doing`, or
  - since the last round began, the item has stood in a later stage: a state of `review-design`, `review-arch`, or any stage after (`code` and on)
- **A restart with no later stage between** (a stop, a push) is the same round
- **Items that reached review before any design pass** (57 items, e.g. 20261128105717) get round 1 at their first design pass, never a round for the earlier review
- **A redesign from code or later** is a new round by this rule; its row marks it `late`, so it shows apart from a reviewer's send-back
- **Items counted:** those with at least one round; an item that skipped design has no rows
  - the mean takes in only those items
  - how many skipped is 175757's count, not this one's
- **The period** is by the item's first round start, with `--since` and `--until` as `token_report.py` has them


### Send-backs, by kind

- **A send-back** is a move with `Move.is_back` true and not `stays`, whose source stage is `review-design`, `review-arch` or later, and whose target stage is `design`
  - this includes the moves that go straight from a review stage to `design-doing`
- **Kinds,** from the source state, never from a name:
  - `verdict`: source `-doing`: the reviewer failed the item
  - `moved`: source `-todo` or `-done`: a coordinator, the board or the human moved it back (the old gate agents' `review-design-done` moves are here)
- **Reviewer column:** `review-design`, `review-arch` or `later` (code and on)
- **Send-backs are a count beside the rounds,** never added to them: a round count and a send-back count may differ (a restart is a round of its own only with a later stage between)


### Split parents

- **A parent's own moves** count up to its split: the first move of its first child
  - children are found by their `Parent:` line, as `split` writes it
  - the parent's later moves are a child's moves carried to it, so they are ignored; no round is counted twice
- **A child** is counted on its own moves, like any item
- **Test:** a parent that designed before the split, with one child that has a design pass of its own


### Step 1: `queue_rounds.py`

- **Pure functions** over `list[Move]` (from `Moves.read()`) and the parents' split times:
  - `round_starts(moves)`: the times a round began, per item
  - `send_backs(moves)`: the send-back moves, by kind and reviewer
  - `round_at(starts, time)`: the round a call at `time` falls in; before the first start, round 1
- **`Move` and `stage_of`** come from `queues`, imported as `queue_measures` does
- **Tests:** `docs/test_queue_rounds.py`, as every other `queue_*.py` has a `test_queue_*.py`; cases:
  - a verdict from review-design, one from review-arch, a straight review-to-`design-doing` move, a `-todo` source and a `-done` source
  - a `stays` move, skipped
  - an item at review before any design pass (round 1 only)
  - a restart with no later stage, one round
  - a redesign from code, marked `late`
  - a parent and its child
  - an item that skipped design
- **No `queues.py` edit,** no `READ_ONLY` entry, no `backlog-queues.md` line: the doc is `token_report.py`'s own (`docs/token-report.md`), where step 2 adds the `--rounds` section


### Step 2: the `--rounds` view

- **Waits for 175746's merge;** it is a view of `token_report.py`, so it reuses that script's:
  - log reader, which reads the dated files only, never `current.log` (a symlink to the newest file, so a glob reads it twice; a Plan line tells 175746's engineer)
  - repeats filter (`drop_repeats`)
  - `bli-ID-ROLE` name parsing, with the `-N` and priority suffixes dropped
  - attribution of calls to items, standing agents' windows included (marked "estimated")
- **What it adds:** a call is also cut into a round, by `round_at` with the item's round starts
- **Output,** with `--rounds`:
  - per item, one line per round: round number, start time, `late` mark, the design agents' calls, cache reads, cache writes, other input, output (the same columns as the report)
  - per item: rounds, send-backs by kind and reviewer
  - a total: items, mean rounds, items with more than one, the mean tokens of round 1 against later rounds
- **Standing reviewers:** the old `reviewer-N` agents serve many items, so their calls are by window and marked "estimated", as in 175746; no extra rule
- **The log's reach:** the header names the first log file's date; an item whose design began before it prints "tokens unknown" for those rounds, and still shows its counts
- **Tests:** added to `test_token_report.py`: a call cut into round 1 and round 2, a call before the first start, an item before the log
- **Order:** 175755 is high and 175746 is medium; the engineer commits step 1, then step 2 after 175746 merges; the coordinator may move 175746 up if it holds step 2 too long


### Why not `measures`

- **190138 asked** for `measures` first, "if it fits"
- **It doesn't, for the per-item part:** `measures` is one row per week for the whole flow; rounds and their tokens are rows per item
- **The weekly send-back count is already there** (`queue_measures.Life.backs`, all stages); a design-only weekly column would be a second send-back definition, which analysis finding F2 rules out
- **So rounds sit in the token report,** and use `Move.is_back` as `measures` does


### Rollout and reach

- **No migration, no shipped script:** read-only, on files that exist
- **Reached as** `uv run docs/token_report.py --rounds` in arch; misk's copy is untouched


### Size

- **Repos:** 1 (arch)
- **Files:** 1 new module, 1 new test file, edits to `token_report.py`, `test_token_report.py` and `docs/token-report.md`
- **Commits:** 2
- **Builds:** none beyond arch's `uv run pytest`
- **Not `by-hand`, not `crossing`, not a big UI rework**


### Design philosophy and layering

- **Design philosophy:** adds a view and a pure module, no new command or concept; reuses `Move.is_back` and 175746's reader ([design philosophy](../design-philosophy.md), "One home for each fact")
- **Layering:** all in arch's queue scripts, which own `moves.jsonl` ([layering principles](../layering-principles.md)); no gap touched
- **Guards:** nothing is written; no check, lock or sha is touched
