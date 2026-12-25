# 061943 analysis: wrong and missing moves.jsonl lines from the 14:08-14:11 stash loss

- **Written:** 2026-12-17 06:32 +00:00, arch/bli-061943-investigator (revised after the analysis review, F1-F7 and N1-N9)
- **Answer:** 36 lines are wrong, 2 real lines are missing, and no real line is lost from the file itself
- **Fix proposed:** a `queues` command appends void lines under the lock, and `Moves` honours them; no hand edit of past lines
- **Crossing:** arch and misk (the installed copy of the queue scripts runs `stage-move`)
- **Source:**
  - `docs/queues/moves.jsonl` (23,575 lines at 14:33)
  - the stashes `tmp2` to `tmp12` (`stash@{0}` to `stash@{9}`)
  - the audit log's `stage-move` and `queues` calls from 14:08 to 14:14
  - each item's last line before 14:04


## What the file holds now

- **No real line was lost from the file:** every line in any stash is also in the file (exact text, all 10 stashes)
- **The file is out of time order:** lines 23368-23393 (14:09:28-14:10:47) sit before lines 23394-23444 (14:04:30-14:09:15)
  - the stash pops appended the newest stash's lines first
  - `Moves.of` keeps file order
  - so `reversed(self.moves.of(...))` readers (`queues.py:1531`, `:1544`) take file order, not time order
- **The loss was in the item tags, not the log:** the board and agents moved items from stale tags and logged those moves as real
- **The item's "164859 and 164832 at 14:11:19 under the 010618 reviewer's name":** in neither the log nor any stash
  - they were probably sweep lines lost with a stash
  - the audit log shows no call at that time
- **Lines are named below by time, item and move,** because the file is live and line numbers can shift


## Wrong lines (36)

- **Ten bogus `sweep` starts of two items already in build release:** `code-todo > code-doing` for 164832 and 164859
  - 164832: 14:09:37, 14:09:46, 14:09:52, 14:10:24, 14:10:35
  - 164859: 14:09:39, 14:09:46, 14:09:52, 14:10:24, 14:10:34
  - real stage: `build-release-doing` since 14:07:43 (164859) and 14:08:01 (164832), done at 14:13:11-14:13:16
  - `who` is coord-code, coord-design and `bli-050335-code-reviewer`: whichever agent's call ran the sweep
  - `sweep` is not `fill`, so `doers` (`queues.py:1618-1622`) names all three as code doers of both items
- **Ten bogus `fill` starts of five items that were past their review:** two lines each
  - 010618, 112024 and 043051 `review-analysis-todo > review-analysis-doing`: 14:09:54, 14:09:56, 14:09:57 and 14:10:40, 14:10:29, 14:10:47
    - real stage: `review-analysis-done` (12:52:40, 12:38:46, 12:50:27)
  - 034409 and 041921 `review-design-todo > review-design-doing`: 14:09:44, 14:09:47 and 14:10:38, 14:10:42
    - real stage: `code-todo` (since 12:28:04 and 12:46:00)
  - the board started a second analysis reviewer for each of the three analysis items (agent stamps 140936, 140937, 140938)
  - the second line of each pair repeats the first from the same stale tag
  - `by` is `fill`, so `doers` already skips them, and the measures count them
- **Three repeat passes of those reviewers:** `review-analysis-doing > review-analysis-done` at 14:13:00 (112024), 14:13:09 (010618) and 14:13:22 (043051)
  - once the fills are voided, each is a pass out of a doing the log never entered
  - the real passes are at 12:38:46, 12:52:40 and 12:50:27: kept
- **Six later lines of 034409 and 041921:** all voided, so each log reads `code-todo` from 12:28:04 and 12:46:00
  - 041921: 14:16:53 force `review-design-doing > review-design-todo`
  - 041921: 14:19:13 force `review-design-todo > review-design-doing`
  - 041921: 14:20:18 force `review-design-doing > code-todo`
  - 034409: 14:17:05 force `review-design-doing > review-design-todo`
  - 034409: 14:17:31 a third `fill` start of `review-design-doing`
  - 034409: 14:18:59 force `review-design-doing > code-todo`
  - the forces were coord-design's repairs from stale tags
  - the two items were never out of `code-todo`, so each force's end state (`code-todo`) is the true state
- **One repeat start of 053702:** `review-design-todo > review-design-doing` at 14:10:45
  - the 14:09:28 line is real (the tag was `review-design-todo` since 14:08:15)
  - the second finds it already in doing
- **Two review-arch lines of 050335:** `review-arch-doing > review-arch-done` (14:09:33) and `review-arch-done > code-todo` (14:09:34)
  - real stage: `review-code-doing` since 14:09:15
  - the reviewer's pass at 14:09:42 (audit, `ok`) acted on a stale review-arch tag
  - coord-code's 14:12:40 and 14:12:42 lines (`review-code-doing > review-code-done > build-test-todo`) are the real record: kept
- **Two switch-over lines of 031430:** `switch-over-todo > switch-over-doing` (14:09:43) and `switch-over-doing > switch-over-done` (14:13:23)
  - the item was closed at 13:03:55 (`moves.jsonl` 22827)
  - the stash put its old `switch-over-todo` tag back, and lead-arch closed it again at 14:14 by a status edit (Plan, 14:14)
  - the 14:13:23 pass returned an error yet wrote its line
  - voiding both leaves the 13:03:55 close as its last move, which is right
- **One force of 053826:** `design-doing > review-design-doing` at 14:09:49
  - real stage was `review-design-todo` (design passed at 14:08:11)
  - the 14:12:16 line repeats it from the same stale tag, and the reviewer ran from it: kept as the record
- **One force of 053359:** `review-design-doing > review-arch-todo` at 14:15:31
  - it is voided because the missing pass (below) is added at 14:11:56
  - with both, the force would be a second arrival at review-arch-todo, and `waits` would start the wait at 14:15:31


## Kept

- **053702 14:09:28 fill:** real
- **054930's 14:12:25 force and 14:14:03 lead-arch move:** both end in `design-doing`
  - the 14:14 `from` is a stale tag's
  - it is a repair, not a wrong move
- **053826 14:12:16:** real force from a stale tag, with the right `to`
- **053359 14:15:58 and later:** real
- **Everything from 14:04:30 to 14:09:15 (lines 23394-23444):** stash `tmp7` and the audit log agree with it


## Missing lines (2)

- **053359 `review-design-doing > review-design-done` and `review-design-done > review-arch-todo`, about 14:11:56**
  - the design reviewer's `pass` returned `ok` (audit 14:11:56)
  - no line is in any stash or in the file
  - the add uses `time` 14:11:56, `who` the reviewer's stamp and name, `by` `stage-move` and `advance`
- **No other `ok` `stage-move` from 14:08 to 14:14 lacks a line:** 37 `ok` calls checked, 19 `stage-move` and 18 `queues`
- **The `error` calls wrote nothing,** except 031430's 14:13:23 pass (voided above)
  - 054930's start (14:10:03), 043051's and 010618's passes and 164859's pass at 14:11:29 wrote nothing
- **The board's passes at 14:11:43, 14:12:28 and 14:13:29** left no line and started nobody
- **The "42 real lines" in the item:** they were missing from the file before the stashes were popped back, and are all in it now


## Who reads the log

- **`Moves._parse`** (`queues.py:847`) is the one reader for `doers`, `backs`, `waits`, the stall check, `due_moves` and the notices
- **`queue_measures` and `queue_stalls`** take `(time, item, source, target)` tuples from `Moves.read()` (`queues.py:1498`)
- **`build_report.py`** reads the raw file itself
  - `read_jsonl` (`:52`) is called on `MOVES` (`:136`)
  - `stage_at` (`:70-71`) takes the item's last move by time
- **misk's `local-reported-scripts/_queues.py`** is a copy of the same `Moves`
  - `stage-move` runs the installed copy in `~/.config/fx-agents/reported-scripts.local/`, not misk main
  - its independence check (`_queues.py:1708`) counts a void only after the copy is installed
- **Effects now:**
  - `doers` lists coord-code, coord-design and `bli-050335-code-reviewer` as code doers of 164832 and 164859
  - the measures count 33 extra starts and passes into doing and done
  - dwell times are wrong for 164832, 164859, 034409, 041921, 112024, 010618, 043051, 031430 and 053359
  - the build report puts 164832 and 164859 at 14:09-14:10 in `code`


## Fix

- **Void line:** `by` `void`, with a `voids` field naming the voided line, and a `reason`
  - example: `{"time": ..., "item": ..., "from": "", "to": "", "who": ..., "by": "void", "voids": "2026-12-17T06:09:37+00:00 20261213164832 code-doing", "reason": "stash loss 061943"}`
  - a void matches the first earlier line with that `time`, `item` and `to`
- **`Move`:** a `voids` field, read in `from_json` and written in `to_json` (`from_json` drops unknown keys today)
- **`Moves._parse`:** drop each voided line and the void line itself
  - drop them from `moves` (what `read()` returns) as well as from the index
  - one place, so `doers`, `backs`, `waits`, the stalls, `due_moves` and the measures all honour it
- **Order:** `_parse` sorts each item's list by parsed `time` (`datetime.fromisoformat`), never by string
  - lines carry one offset today, but a change of time zone writes another
  - this also repairs lines 23368-23393
- **The writer:** a `queues` command that appends under `queues.lock`, through `Moves.append`
  - `queues void TIME ITEM TO --reason TEXT` appends a void line
  - `queues restore TIME ITEM FROM TO WHO BY --reason TEXT` appends a missing move with its true time
  - no one-off script, no hand append: both would skip the lock
- **`build_report.py`:** read through `Moves`, or skip `by` `void` lines and the lines they name
- **Docs:** `docs/backlog-queues.md`, "Every move is logged and redrawn" (`:51`), gains:
  - `moves.jsonl` is append-only: past lines are never edited
  - the keys `time`, `item`, `from`, `to`, `who`, `by`, `reason` and `voids`
  - what a void line is, and how `restore` differs from a normal move
- **misk:** the same change in `local-reported-scripts/_queues.py`
  - misk's own copy of arch's queue tests (`tests/queue_code/`) gets the void test too
  - then coord-release installs the copy into `reported-scripts.local/` on the human's OK (misk README, "Installing the copy")
- **Tests:** a fixture log with a void line and an out-of-order different-offset line
  - `doers`, `waits`, `backs` and `measures` ignore the voided line


## Done when, checked

- **Nothing that reads `moves.jsonl` counts a wrong line:** the 36 voids and 2 restores are appended after arch main and the installed copy both read `by` `void`
- **Not before:** appending earlier would leave the installed copy counting the void lines as moves
- **Until then:** the wrong lines stay
  - the one real risk is a review refused by `doers` for the three agents above
  - a forced move clears it


## Open point for the human

- **None:** the fix is arch's own, follows "append-only", and changes queue code, not a rule
