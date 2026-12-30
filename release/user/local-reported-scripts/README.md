# Local reported scripts

- Scripts for this machine only, not part of any fx-microskills release.
- They install into `~/.config/fx-agents/reported-scripts.local/`, a folder no agent's sandbox can write.
- Files starting with `_` are helpers, not tools.
- The queue code lives here once, as misk's reviewed copy of arch's own (`fx-agents-arch/scripts/`).
- A change to the queue code is the human's: he copies the files in.


## The tools

- **`stage-move`** (agents): moves the caller's own backlog item one step along its stage, or sends it back from a review or test stage.
  - Arguments: `item` (6-digit id), `stage` (`STAGE-STATE`), `note` (one line).
  - The caller's microspace code must be in the item's tags.
  - Only `Queues.from_paths(...).move(...)` is reached.
- **`queues`** (coordinators): `command` and `args` (a JSON array of words, as arch's queue command line takes them).
  - Commands: `show`, `next`, `move`, `close` (only with `--merged`), `needs-human`, `priority`, `pause` (an item paused in a doing moves to its own stage's to do in the same step, 053123), `note`, `split`, `check`, `board`, `snapshot`, `fill`, `dial`, `experiment`, `tested ITEM COMMIT TREE` (full 40-character ids; build test records the commit and tree whose gate passed), `release-check ITEM COMMIT TREE` (build release checks that the tree it tags passed; another tree sends the item back to build-test-todo); `dial STAGE N|none` turns a stage's limit only inside the bounds the human set in `queues.toml` `[bounds.limit]` and refuses with none set; `experiment start ITEM --measure M --direction up|down --by F --within N [--guard M]`, `experiment check [ITEM]` and `experiment list`; `fill` runs the board's fill pass (074112), `fill retry` ends an outage that is fixed, `fill STAGE off` is the coordinator's stop (on is queue-controls only).
  - A call that changes the backlog or the controls runs one fill pass before it returns (050335); `stage-move` and `queue-controls` do the same, and all three have a 360 s timeout.
  - `_arch.fill_on_change()` sets `_queues.FILL_ON_CHANGE` in each tool's `main`; the watcher never sets it, since a pass in the sandbox can't read the Keychain.
  - Any other command is refused: no `entrance`, `limit` (the dial is the one bounded exception), `drop`, `migrate` or `watch`; `close` and `move` take `--merged BRANCH` with `--note`, and `close` is refused without `--merged` (122604).
  - A word in `args` that starts with `-` is refused, except `--note`, `--clear` and the five options of `experiment start` (`--measure`, `--direction`, `--by`, `--within`, `--guard`): no path option gets through.
- **`queue-controls`** (the human's word only): `command` (`entrance`, `limit`, `notify`, `advance`, `pull`, `fill`, `active` or `min-free-gib`), `queue`, `value`.
  - `min-free-gib heavy N|none` is refused unless `queues.toml` has a `[heavy]` table added by hand (124758).
  - The build queue's disk floor is set with `build-queue set --key min-free-gib`.
- **`sweep`** is not a command of the `queues` tool, and this copy refuses it since 052127 (see `DRAWS` under "The code"); arch's own `scripts/queues.py` sweeps.
- Nothing checks who calls `queues` or `queue-controls`: the instructions do.


## The code

- `_queues.py`, `_queue_check.py`, `_queue_stalls.py`, `_queue_measures.py`, `_queue_retire.py`, `_queue_fill.py`, `_queue_start.py`, `_queue_board.py` and `_queue_experiments.py` are one copy for the board and for the coordinators (`scripts/sync-board.py` writes the board's from it): arch's code with the no-follow hardening grafted in. They came from `fx-agents-arch/docs/` on arch main at `9fbe3b7cd` (054153: the whole set resynced; it holds 164901's bounds, `dial` and `experiment`,, 044055 fill fix, and the 050335 and 050840 fill changes; rebased onto misk main 0f6027c)
  - **094844 (060245):** `_queues.py`, `test_queues.py` and `test_queue_stalls.py` also carry arch's 094843 change, `60dbd90c3` to `cc6e66d4b` (merged on arch main at `cc6e66d4b`), applied as a patch with arch's `docs/` names mapped to the `_` files
  - it adds `REPO_COORDINATORS`, `Queues.coordinator`, the `LAPSED` notice state, `RENEW_QUIET` and the "ready again" notice: a macs item's code notices go to arch/coord-macs, and a lapsed or voided todo notice is told again when the item may start
  - `_queue_check.py` also holds 145823's waiting-claim line, ported by hand from arch commit `daf3a7448` (094830; re-pin once it is on arch main).
  - Misk's own changes to them are the list under "Changes from arch's files" below.
  - `_queue_experiments.py` reads its record through `read_nofollow` and writes it through `write_nofollow` (a temp file made `O_EXCL`).
- **022345 (091055):** `_queue_commit.py` is arch's `queue_commit.py` (arch main `848137b05`), imported in a `try` by `_queues.py`; `_queues.py` and `_backlog.py` carry arch's `acf8af411` to `848137b05`: the queue tool commits each asked change alone and named, and the retire run commits stage moves in a batch
- 045015: a child's move or close leaves a parent tagged `pause` or `needs-human` where it is (`hold_reason`, guards in `_sync_parent` and `_close_parent`, no move line in `_queue_check._parent_line`); a stand-in hand copy of arch's `fix/045015-held-parent` until the resync from arch main at merge, which then names its commit here
- 045916: `split` and `move` refuse a closed or dropped item, and the board shows no stage for one; a stand-in hand copy of arch's lines until the resync from arch main at merge, which then names its commit here
- 092515 (a wait on another item's release): `_queues.py`, `_queue_check.py` and their tests carry arch's 030636 commits `27f4cd7a6` to `3ab745596` (`96230aa5c` review fixes with `is_resting`, `df642beef`, `3ab745596`), applied as a patch with the `docs/` names mapped to the `_` files; `queues.py` adds `wait-on` to `COMMANDS` and its description
  - New: tag `waits-on-<ID>`, `is_waiting`, `waits_on`, `wait_on`, `clear_waits`, `rest_held` (was `rest_paused`)
  - `is_held` includes a wait, so `ready()` and fill skip a waiting item
- 133028: `tested` and `release-check` in `_queues.py` and its tests are arch's 164849 code (`4926a4f51`, same text as `563590b05`) and 133027's `55bf249df` test, as on arch main `466fe89bb` and checked against it, applied as a patch with the `docs/` names mapped to the `_` files; `queues.py` adds both to `COMMANDS` and its description
- 092443: tag writes go through `backlog.change_tags` (a fresh read under the item lock, then add and drop), and `set_with_pbl` handles status and priority only, judging "unchanged" on a fresh read; a hand port of arch's 022745 (`7092d6d40` to `9b0292b99`; the waits-on writes of 092515 use `change_tags` too); the resync from arch main replaces it
- **`DRAWS` (052127):** this copy has no `product-backlog` folder beside it, so `DRAWS` is false.
  - `move` and the other writes of items work.
  - `board`, `build-chart` and `snapshot` draw nothing and say so.
  - `sweep` is refused: arch's `scripts/queues.py` sweeps, from coord-code's reminder.
  - `queues.py` does not offer `sweep`; the refusal in `_queues.py` is for any other caller.
  - The tests set `DRAWS` true (the `drawing_copy` fixture) and one test checks that it is false here.
- **175835 (fill mails coord-code once when a by-hand item reaches a free place):** `_queue_fill.py` and `tests/queue_code/test_queue_fill.py` carry arch's 175834, `076dec373` and `b7f1feaa9` (on arch main at `ba18b7454`), applied as a patch (arch's `docs/` names mapped to the `_` files)
  - No file open was added, so the no-follow opens stand.
  - The rest of the copy is unchanged: a full resync's scripts no longer match arch main, and 175834 touches only these two files.
  - The board runs the installed copy, so the fix is live only after the install (see "Installing the copy").
- **015503 (a sweep's locked time):** `_queues.py` and its tests carry the 053814 design (`_find` matches ids before it resolves paths; `clear_waits` and `rest_held` reload only the items that are due; `sweep_writes` records each step's time in `took`; the `held` log line adds a wall-clock figure); a hand port until arch's 015502 merges, then the resync from arch main replaces it
- **175817 (the chart as an HTML page):** `_queues.py` and its tests carry arch's `f06294589` (branch `feat/175816-chart-html`, not yet on arch main; re-pin once it is): `Chart.to_html` and one more write in `draw`; the `check_files` line in `_arch.py` that refuses `backlog-queues.html` as a link is misk's own, and a test checks it guards every file a redraw writes.
- **034639 (a send-back's mark):** `_queues.py` writes `docs/queues/sent-back/ID` (the time and the stage it went to) when a move, stage-move or forced move sends an item to an earlier stage, and on a drop or close; a fill or sweep bounce and the release check's refusal write none; `_queue_archive.py` removes the mark with the archived item. `build-queue.py`'s `sent-back` command and sweep read it; written with `write_nofollow`, so the no-follow writes stand.
- **053826 (the board splits a several-repo item at code):** `_queue_fill.py`, `_queues.py`, `_backlog.py` and their two tests carry arch's `e45986c35`, `2c06c3c57` and `79e11af81`, applied as a patch (arch's `docs/` names mapped to the `_` files); no file open was added, so the no-follow opens stand.
  - New: `by-hand` tag, `is_by_hand`, `divide`, the sibling lines `split` writes, and `unfiled_repos` counting `arch`.
  - `divide` catches both `QueueError` and `BacklogError`.
  - `tests/queue_code/test_queue_fill.py` imports `_backlog as backlog`.
- **145821 (no move skips a closed stage):** `_queues.py` and `test_queues.py` carry arch's 094828, merged at `4f48e76af`, applied by hand (the diff, with `docs/` names mapped to the `_` files).
  - New: `Moves.entered_doing`, `Queues._closed_skip`, and the `Refused` raised in `_move` before the install gate.
- **142346 (an item with nobody on it):** `_queue_fill.py`, `_queue_stalls.py`, `_queue_start.py`, `_queues.py` and their tests carry arch's 112945 (arch main `83a60bf7b`, range `c93f5d58d^` to `83a60bf7b`), merged by hand with `git merge-file` and the `_` imports.
  - **Skipped on purpose (103504 step 1, not yet in this copy):** `MailBudget`, `run_board`, the `[stalls]` settings and `stall_setting`, and the budget argument of `flag_agents`, `flag_stalls` and `flag_settings`; plain `send_mail` is called where arch calls `budget.send`.
  - The next resync must bring 103504 in with them; `flag_settings` is hooked into `run_sweep`, which this copy refuses.
  - `Controls.other` keeps every section the code doesn't know (`[fill]`, `[stalls]`) through a rewrite.
  - `sandboxed()` stays out of `_queue_start.py`, as before.
  - Release stages and `switch-over-done` are never checked; `--force` does not pass a closed stage.
  - Arch's chart changes in that merge are not copied: they belong to other items.
- **`build_state.` names:** every `build_state.` name in `_queues.py`, `_queue_check.py` and `_build_chart.py` is in the hand-kept `_build_state.py` (checked at `9fbe3b7cd`).
  - Names: `BuildControls.from_path`, `BuildControls.from_pool` (with `min_free_gib`), `BuildState.from_paths`, `Claim`, `DEFAULT_LIMIT`, `PRIORITIES`, `read_heat`.
  - Check again after each resync: a missing name breaks the copy.
- `_backlog.py` equals arch's `docs/backlog.py` (unchanged between `f2e30dd31` and arch `82d705f3e`) (054812: the regression stage and run-fix; 165242: a stamp past second 59; 031430: the human-review stage in `QUEUE_STAGES`), plus misk's own changes (`write_nofollow`, the `pbl-tools` path check, the index and page writes).
- `_queue_work.py`, `_build_state.py` and `_build_chart.py` stay at the older arch copy (`c26b84132`; 105957, 095811, 102750, 054810, 110047).
  - `min_free_gib` in `_build_state.py` is a hand change on top of that older copy and 221421's resync (below): `BuildControls.min_free_gib`, read as `build-queue.py` reads `min-free-gib` (124758); a test covers it.
  - `cooling` in `_build_state.py` is a hand change too (175650): `BuildControls.cooling`, read as `build-queue.py` reads `cooling`; `cap` allows 1 slot at moderate heat with cooling on and 0 with it off; the guard test runs both values.
  - `tmp/resync.py` would drop it: put it back after each run.
- `tmp/resync.py`, `resync2.py` to `resync5.py` and `resync_tests.py` in the main checkout redo the copy and most of its changes; after them, re-apply by hand `write_nofollow` in `_backlog._free_stamp`, `test_misk_s_copy_never_draws_or_sweeps` in `test_queues.py` (in place of `test_arch_s_own_copy_draws`), `import _queue_check` in `test_queue_gate.py`, `_build_state.py` (restore it) and `test_build_chart.py` (restore it).
  - from 103536 on, arch's sources are in `fx-agents-arch/scripts/` and their tests in `tests/`; the resync scripts read `scripts/`. Commits before it (the pins above) have them in `docs/`.
  - 054153: `resync.py` also needs a `Controls.to_path` sub that keeps `*held` (the bounds) through `write_nofollow`, and subs for the local `import queue_experiments` and `import queue_work` in `_queues.py`; set `DEST` in every resync script; afterwards `rg -n '^\s*import (queue_|backlog|build_)' local-reported-scripts/` must find nothing, and `_queue_experiments.py` is copied by hand (its `read_nofollow`/`write_nofollow` changes).
- `_build_state.py` reads the heat with `notifyutil`, the claims file and the build controls: it only reads.
- `_build_state.py` is then resynced by hand with `build-queue.py` v1.80.1 (221421): the `before:` order (no `unlocks`), the 60 s reservation and the suffix id match, and the disk floor `min-free-gib` (124758: `BuildControls.min_free_gib`, which `_queues.py` reads); a guard test compares them.
- Changes from arch's files:
  - import lines point at the `_` names
  - the file `split` makes must be a regular file directly in the backlog
  - `_arch.point_queues` aims the copy at the arch repo (`ROOT`, `CONFIG`, `REPOS`), for `stage-move` as for `queues`: its mail is sent from the arch repo, not the config folder (093539)
  - every write goes through `_backlog.write_nofollow`: `O_NOFOLLOW`, regular files only, and temp files created `O_EXCL`; this includes the measures cache and the stall log
  - `_queue_fill.py` (074112) opens everything with no-follow too: its state file, pass lock, an item's Plan and a repo's `info/exclude` go through `_backlog.read_nofollow`, `open_nofollow` (which adds `O_NONBLOCK`, so a planted FIFO is refused, never waited on) and `write_nofollow`
  - `_queue_fill.Fill.run` writes its `fill.again` marker with `write_nofollow` (050335)
  - `_queue_start.port_of` reads `share-port.local` with `read_nofollow` and does not echo a bad file's content (changed from arch's file; `tmp/resync5.py` does it)
  - the lock file and the waits log still use a plain `open("a")` (older, not changed here)
- `_arch.py` holds what the scripts share: the fixed `PATH`, the data paths and the link checks.
- Tests: `tests/queue_code/` (arch's, ported) and `tests/test_stage_move.py`, `tests/test_queue_scripts.py`.
- Coverage is 100% for the three scripts; the `_` files are omitted.


## Installing the copy

- The human approves first, through coord-release.
- Nobody else installs, and no agent installs on its own.
- **Order:** merge the items' code into `main`, tag and publish the release, then copy.
- **Target:** `~/.config/fx-agents/reported-scripts.local/`.
- **Copy:** every `_*.py` here, plus `stage-move.py`, `queues.py` and `queue-controls.py`, as plain files from `main` at the release tag.
- **First check:** `diff` each installed file against the repo copy; they must be equal.
- **Then:** a real `stage-move` of an item writes a line to `moves.jsonl`; it draws nothing, since arch's sweep draws the board and the chart.
- **Then:** `queues check` reads the same data and shows no new fault.


## Why it is safe to run unsandboxed

- It runs under `python3 -I`: no environment or user site, and no current-directory modules.
- The script puts only its own folder on `sys.path`; that folder is not writable from any sandbox.
- `PATH` is fixed to `~/.local/bin:/usr/bin:/bin` for `pbl-tools`.
- The data path (the `[queues] home` folder, `docs`, `product-backlog`, `docs/queues`, `.macrospace/queues`) must hold no link.
- Before any write, the item, the controls, `moves.jsonl`, the board, the chart and the snapshots must be regular files, not links, and the item must sit directly in the backlog.
- The writes themselves refuse a link, so a link planted after the check is not followed.
- `pbl-tools` writes the item itself: the check comes first, and the race window is the one inside `pbl-tools`.
- The macrospace is found from `MICA_MICROSPACE_ROOT` upward.


## The watcher

- `watch` is not a tool: it needs no host rights, since it writes only arch's output files.
- Run it sandboxed, as a child of FXMacroscope: `run-shell` with `name` `queues-watch`, command `python3 ~/.config/fx-agents/reported-scripts.local/_queues.py watch --backlog ... --controls ... --out ... --builds ... --repos ...` with the paths of the arch repo.
- It runs from the installed copy, so it needs read access to that folder.
- 020830: `_queue_archive.py` (a byte copy of arch's `queue_archive.py`), and arch's 020829 changes to `_queues.py`, `_queue_retire.py`, `_backlog.py` and their tests, from arch commit `768ec90fe` (branch `feat/020829-archive-on-close`); `queues.py` adds `archive-closed` and `restore` to `COMMANDS`
- 093436 (090533): `_red_alert.py` is a byte copy of arch's `scripts/_red_alert.py` (arch branch `feat/093437-red-alert`), and `safe-scripts/_red_alert.py` is a second copy for `build-queue.py`; `_queue_fill.py` runs no pass while a Red Alert is on; a test checks the two copies match
- 093436: arch's 093437 also adds the Red Alert log call (`AUDIT` and the `red_alert_log` import and try) to `run_sweep` in `queues.py`; misk's `_queues.py` has `run_sweep` but never runs it, so that change is not ported, by design
