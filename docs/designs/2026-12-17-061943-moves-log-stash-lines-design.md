# 061943 design: retract and restore lines in moves.jsonl

- **Author:** `arch/bli-061943-designer`
- **Fallback contact:** `arch/lead-arch`, if the author is unresponsive
- **Don't edit this design yourself:** ask the author, or the fallback contact, by macromail
- **Backlog item:** [061943](../product-backlog/20261217061943-moves-log-stash-lines.md)
- **Analysis:** [061943-moves-log-stash-lines.md](../analyses/061943-moves-log-stash-lines.md) (its lists of wrong and missing lines are the source for the data step)
- **Revised:** 2026-12-17 06:50+00:00, for [the design review](../reviews/2026-12-17-061943-design-review.md)'s B1, B2 and N1-N5


## Overview

- **The problem:** the 14:08-14:11 stash loss left wrong lines in `docs/queues/moves.jsonl`, lacks two real ones, and put 26 lines out of time order
  - the board, the measures and the independence check (`doers`) read those lines as real
- **The fix:** correct the log by appending, never by editing past lines
  - a **retract** line withdraws one earlier line
  - a **restored** line is a missing move written with its true time
  - the one reader of the log, `Moves._parse`, drops retracted lines and the retract lines, and puts each item's moves in time order
- **Same idea as the conversation record:** miha's segments already withdraw an entry with a `retract` entry, and readers drop both (mitp `docs/segment-format.md`, "`retract`")
  - this design reuses that name and rule, so the suite keeps one idea of "take back a line in an append-only log"
- **The writer:** a new `queues.py amend FILE` appends a reviewed file of corrections in one lock hold, after checking every line
- **The data:** 36 retracts and 2 restores, from the analysis, run once after the arch code merges
- **Two repos:** arch (the code, the data, the docs) and misk (its copy of `Moves`, which `stage-move` runs)


## Decisions for the human

- **None:** this is queue bookkeeping, with nothing reserved for the human (no priority, threshold, limit or way of working changes)
- **Taken here, for the record:**
  - the line is named `retract`, not the analysis's `void`, to match the conversation record ("alike things are built alike")
  - the corrections go in as one file, not one command per line: one lock hold, all or nothing, and the code review can check the file against the analysis
  - the data is appended once arch main honours it, without waiting for misk's install: older readers ignore a retract line (below), so nothing gets worse meanwhile
- **Way of working, not harness:** "never edit a past line" stays an instruction (`docs/backlog-queues.md`)
  - the file stays writable by arch agents, as now


## Detail for the engineers


### Size

- **Repos:** arch, misk
- **Builds:** no arch build (pytest only); one misk release, then coord-release installs the queue copy on the human's OK (misk `local-reported-scripts/README.md`, "Installing the copy")
- **arch files:** `docs/queues.py`, `docs/build_report.py`, `docs/test_queues.py`, `docs/test_build_report.py`, `docs/backlog-queues.md`, new `docs/queues/amends/061943.jsonl`
- **misk files:** `local-reported-scripts/_queues.py`, `tests/queue_code/test_queues.py`, `local-reported-scripts/README.md`


### The lines

- **Retract line:** `by` `retract`, empty `from` and `to`, and `of` naming the withdrawn line by its `time` and `to`
  - the line's own `item` is the withdrawn line's item
  - `{"time": "<now>", "item": "20261213164832", "from": "", "to": "", "who": "<caller>", "by": "retract", "of": {"time": "2026-12-17T06:09:37+00:00", "to": "code-doing"}, "reason": "061943: stash loss, sweep from a stale tag"}`
  - `time`, `item` and `to` pick one line for all 36 (checked in the analysis review)
- **Restored line:** an ordinary move line with its true `time`, `who` and `by`, and a `reason` starting `restored (061943):`
- **Why empty `from` and `to`:** a reader that doesn't know retracts sees a move that `stays` (`from` equals `to`) and has no stage
  - `waits`, the stall check and `queue_check` skip `stays` moves
  - `doers`, `backs`, the notices and `closed_at` match no empty stage
  - `Fill.key` (`queue_fill.py`) sees a newer last move, which only resets an item's fill tries


### `Move` and `Moves._parse` (`docs/queues.py`)

- **`Move`:** a field `of: tuple[str, str] | None = None` (time, to)
  - `from_json` reads `of`, `to_json` writes it only when set, as `reason` is written now
- **`Moves._parse`:** after reading the lines, before the index
  - for each retract line, in file order, drop the first earlier line of its item with that `time` and `to` that is neither a retract nor already dropped
  - a retract that matches nothing is ignored
  - drop every retract line too
  - then sort the list by `datetime.fromisoformat(move.time)`, a stable sort, so lines of the same second keep file order
  - never compare times as strings: some lines carry `+11:00`, others `+08:00`
  - every line on the log carries an offset (checked by the design review), so no naive time meets an aware one
- **One place:** `read()`, `of()`, `backs`, `waits`, `closed_at`, `doers`, the stalls, the measures, the experiments, `due_moves` and fill all reach the log through `_parse`, so all honour it
- **Time order** also fixes the 26 lines out of order, for every reader that walks `reversed(self.moves.of(...))` (the notices and the install gate)
- **Cost:** one parse per change of the file, as now (111341); the sort adds a few milliseconds on 23,600 lines


### `queues.py amend FILE`

- **Input:** a JSON lines file, each line either
  - a retract: `{"item": ID, "of": {"time": T, "to": TO}, "reason": TEXT}`
  - a restore: a full move line (`time`, `item`, `from`, `to`, `who`, `by`, `reason`)
- **Checks, all before any write, under `queues.lock`** (`@locked`, like every other write):
  - every `item` is a backlog item's full id
  - every retract's `of` matches exactly one line `_parse` keeps
  - every restore's `time` carries an offset, is in the past, and no line in the log equals it
  - a failed check refuses the whole file and names the line
  - so a second run refuses, and nothing is applied twice
- **Reads its input** with a plain read in arch, and through `backlog.read_nofollow` in misk's copy, like every other open there
- **Write:** all lines through `Moves.append`, in file order
  - retract lines get `time` now, `who` from `MICA_AGENT`, `by` `retract`
  - restore lines are written as given
- **Output:** one line per appended line, then a count
- **Only arch offers it:** misk's `queues` tool keeps its allow list, so agents can't run `amend` through it (misk `local-reported-scripts/README.md`, "The tools")


### `build_report.py`

- **`main`** reads the moves through `queues.Moves(MOVES).read()`, mapped to `{"time", "item", "to"}` dicts, in place of `read_jsonl(MOVES)`
- **`build_report()` and `stage_at`** stay as they are, and so do their tests


### The data file (`docs/queues/amends/061943.jsonl`)

- **Retracts:** the 36 lines of the analysis's "Wrong lines", one each, by `time`, `item` (the 14-digit id) and `to`, with a short `reason` per group
- **Restores:** 053359, both at `2026-12-17T06:11:56+00:00`, `who` `2026-12-17-135232+0800-bli-053359-design-reviewer`
  - `review-design-doing > review-design-done`, `by` `stage-move`
  - `review-design-done > review-arch-todo`, `by` `advance`
- **Lost bogus lines need nothing:** the 14:11:19 lines the item names are in neither the log nor any stash
- **The file stays** in git as the record of what was amended and why; each appended line's `reason` names 061943


### Docs

- **`docs/backlog-queues.md`, "Every move is logged and redrawn":** its stale redraw clause goes
  - it says each move "then redraws the board and the chart", and `stage-move` too
  - since 052127 only the sweep draws (`arch-coordinating/SKILL.md`, the board's drawing): say that instead
- **The same bullet gains sub-bullets:**
  - `moves.jsonl` is append-only: a past line is never edited or deleted
  - its keys: `time`, `item`, `from`, `to`, `who`, `by`, `reason`, and `of` on a retract
  - a retract withdraws one earlier line, and readers drop both
  - a restored line is a lost move, written later with its true time
  - corrections go in with `queues.py amend FILE`, from a file under `docs/queues/amends/`
- **misk README, "The code":** the provenance line names the arch commit that brings retracts


### Tests

- **arch `test_queues.py`:**
  - `Move` round trip with and without `of`
  - `_parse` drops a retracted line and its retract from `read()` and `of()`; a retract with no match is ignored
  - a `+11:00` line written later in the file sorts before a `+08:00` line that is later in time
  - `doers` no longer names the agent of a retracted `sweep` start; `waits` and `closed_at` ignore a retracted line
  - `amend` appends retracts and restores; refuses a retract matching no line, or two; refuses a restore in the future or already present; a rerun refuses and writes nothing
- **arch `test_queues.py`, existing tests the sort breaks:** they append moves timed `"t"` and read them back, and `fromisoformat("t")` raises
  - `test_an_item_put_back_from_doing_to_todo_in_one_queue_waits_below_the_gate_again`
  - `test_an_item_bounced_back_from_review_code_waits_below_the_gate_234719`
  - `test_queues_next_skips_a_sent_back_item_below_the_gate_234719`
  - give each move a real ISO time with an offset, rising in file order
  - the `Move("t", ...)` calls in the `is_back` test, and the `"time": "t"` line near the end of the file, never reach `_parse`: leave them
- **Fixed future and past times keep their meaning:** `test_queue_check.py`'s `send_back` and its 2099 arrival and push tests, `test_queue_gate.py`'s `published`, and `test_closed_time_comes_from_the_moves_log` compare times, so the sort changes nothing for them (read, not run)
- **arch `test_build_report.py`:** `main` over a log with a retracted line doesn't use it
- **misk `tests/queue_code/test_queues.py`:** the same `Move`, `_parse` and `amend` tests, ported, and the same three `"t"` tests given real times
- **Running them:** arch with `uv run pytest` on the queue test files, misk with `uv run pytest --no-cov FILES` (misk's coverage floor fails any partial run)


### Steps

- **Split by hand:** tag the item `by-hand` at the design pass; coord-code splits it into an arch child and a misk child, and tags the misk child `by-hand` until the arch child merges (`split` copies no tag)
- **1. arch child (engineer):** the code, tests, docs and data file on one branch; the code review checks the data file line by line against the analysis
- **2. arch child, after the merge into main:** from the main checkout, `uv run docs/queues.py amend docs/queues/amends/061943.jsonl`
  - then commit `docs/queues/moves.jsonl`, and run `uv run docs/queues.py waits` to see it parse
  - **who:** the arch child's engineer, right after its branch is on main and before the child enters publish, where the engineer is retired
  - if `arch/lead-eng` merged the branch, the engineer still runs it
  - coord-code adds a Plan line saying so to the arch child when it splits the item
- **3. misk child (engineer), after step 1 merges:** port arch's `_queues.py` hunks (`Move`, `Moves._parse`, `amend` and its CLI line), the tests and the README line
  - `amend`'s input read goes through `backlog.read_nofollow`, so the port keeps misk's hand-kept opens
  - if 034405's copier has merged by then, use its `resync` and `mark` instead of a hand port
- **4. misk release and install:** the usual release; coord-release installs the copy on the human's OK


### Order and overlap

- **034410 and 041921** move parts of `Queues` out of `queues.py`, but neither moves `Move` or `Moves`: no clash beyond a rebase
- **065301 and 055005** edit `build_report.py`'s report, not its `main`: a rebase at most
- **061434** fixes the stashes that caused this; this item doesn't wait for it


### Done when

- arch main's readers honour the retracts, the amend has run, and the installed misk copy is the released one with `of` support
- until the install, misk's copy still counts the retracted lines, behind both `stage-move` and the `queues` tool (`check`, `fill`)
- the one effect of that which matters is `doers`
- the three agents it would wrongly refuse can't meet 164832 or 164859 again unless those are sent back to code review
