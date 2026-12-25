# 175811 design: a running declared process can say it is unhealthy


- **Author:** `arch/bli-175811-designer`
- **Fallback contact:** `arch/lead-arch`, if the author is unresponsive
- **Don't edit this design yourself:** ask the author, or the fallback contact, by macromail
- **Backlog item:** [175811](../product-backlog/20261217175811-a-declared-process-that-is.md)
- **Analysis:** [175811 analysis](../analyses/2026-12-17-225800-175811-declared-process-unhealthy.md) (passed review)
- **Builds on:** the [175807 design](2026-12-17-225200-175807-declared-process-failed-alert-design.md) (the alert route), and the [175800 design](z_archive/2026-12-17-222522-175800-board-loop-stops-at-limit-design.md) (the board loop)
- **Checked against main:** maha `7db9da07`, scki `f5ba6ae`, macs `75ea07e`; arch branch `feat/175800-board-loop` for `_board-loop.py`


## Overview

- **A declared process says it is unhealthy by printing one line:** `fx-macroharness-health: unhealthy <reason>`, and `fx-macroharness-health: ok` when it is well again
- **maha reads it from the process's log,** which it already writes, every 15 s while the process runs
- **The row says `unhealthy`,** a new state
- **The audit trail gets `process-unhealthy`** with the reason, and `process-healthy` on recovery
- **The human hears of it by 175807's route:** one push and one Mac banner, then "still unhealthy" at most hourly while it lasts
- **A process that prints nothing is unchanged**
- **A stopped process is never read,** and a restarted one starts `running`
- **The board loop prints the line** after five failed passes in a row, beside its own mail to coord-code
- **Harness side:** maha decides the state and what is pushed; a script only prints, and the apps only show


## Decisions for the human

- **None:** nothing here needs his answer
- **Taken with no question** (each follows the passed analysis or a past decision):
  - **a line in the log, not a health file** (the analysis's option B2, which it left open for this case):
    - a health file beside the log, in maha's state folder, can't be written from the sandbox (the board sweep runs there) without a new sandbox rule
    - a health file in the microspace can be written by every agent, so maha would read a path agents control
    - a printed line needs no new path, env var, file or rule, and works the same on the host and in the sandbox
    - maha reads only the bytes added since its last look; nothing rotates the log
  - **one "already alerted" flag for failed and unhealthy:** the 175807 flag, so a process that fails, then turns unhealthy, isn't pushed as new each time (the human's "Alike things are built alike", 2026-12-17 13:10)
  - **`unhealthy` draws like `failed`** on the Mac (dark red, "Unhealthy"): both need the human
  - **no reason on the wire row:** the reason is in the push, the audit row and the log, which a click on the row opens
  - **the board loop's streak mail to coord-code stays:** coord-code can act on it, and it still reaches someone while a maha that reads the line isn't installed


## Detail for the engineers


### The line

- **Form:** a line of the process's stdout or stderr that starts with `fx-macroharness-health: `, then a word:
  - `ok`
  - `unhealthy`, then a space and the reason (the rest of the line)
- **Any other word is ignored,** so a later word can be added
- **The reason:** trimmed, control characters dropped, cut at 200 characters; empty reads "no reason given"
- **Only the last such line** in what maha reads counts
- **Not a security signal:** a process could print anything; the line only drives a row and an alert, as the process's exit does today
- **Others' text must not start a line:** a process that writes out text it didn't make (a command's output, titles, Plan text) keeps it from starting a line, by a stamp or an indent on every line, so that text can't forge a health line
- **The one home** of the prefix is protocol.md's "Health" bullet
  - maha's `const` (`HEALTH_PREFIX` in `declared.rs`, beside `ENV`) has a test that finds it in protocol.md (`include_str!`)
  - `_board-loop.py`'s Python constant has a test that pins the literal and names protocol.md as its home: it can't read the file, since a worktree doesn't sit beside maha's checkout


### maha: the supervisor (`macroharness-sessions/src/declared.rs`)

- **`Entry` gains:**
  - `read_at: u64`, the log offset read up to; at each spawn, the log's length when `spawn` opens it, before the child starts, so the child's first lines fall after it
  - `health_at: Option<Instant>`, the next look: spawn plus `HEALTH_EVERY` (15 s, a `const`), and none while there is no pid or the entry is `halted`
  - `healthy_since: Option<Instant>`: set at spawn and on `ok`; none while unhealthy
  - `reason: Option<String>`, the latest reason while unhealthy
  - `noted_at: Option<Instant>`, when `unhealthy` was last recorded
- **The wait in `serve`** takes `health_at` too, beside `due` and `kill_at`
- **`tick`** does each due look (`look`), then sets `health_at` again
- **`look`:** open the log, read from `read_at` to the end, at most 64 KiB (more: read the last 64 KiB and drop its first partial line)
  - only whole lines count: `read_at` moves to just after the last `\n`
  - a log shorter than `read_at` (cut by hand) reads from 0
  - a log that won't open is skipped until the next look, with no record
- **What a look does:**

| State now   | Last line         | Then                                                                                               |
| ----------- | ----------------- | -------------------------------------------------------------------------------------------------- |
| `running`   | `unhealthy`       | `unhealthy`; record `unhealthy` with `detail` the reason and `again` (below); rows                 |
| `unhealthy` | `unhealthy`       | keep the new reason; then as the next row                                                          |
| `unhealthy` | `ok`              | `running`; record `healthy`; `healthy_since` now; rows                                             |
| `unhealthy` | `unhealthy`, none | record `unhealthy` again, `again` true, when `noted_at` is `retry_failed` (10 minutes) old or more |
| `running`   | `ok`, none        | nothing                                                                                            |

- **The repeat every 10 minutes** matches a failed process, which is retried and recorded every 10 minutes, so 175807's hour gate treats both alike
- **The "already alerted" flag** is 175807's `failing` (its design, "How maha knows 'still failing'"), widened:
  - set when it writes `failed` or `unhealthy`
  - cleared at each exit when the run was healthy for `steady` (10 minutes), from `healthy_since` up to the exit: this is 175807's clear "at an exit after a steady run", read as "steady and healthy"
  - cleared before an `unhealthy` is written when the process has been healthy for `steady`, from `healthy_since` up to now
  - the backoff's own `ran_steady` (`:518-521`) is unchanged
  - cleared on a hand `process-start`, as 175807 says
  - `again` on the record is the flag's value before it is set
- **An exit while unhealthy** goes as today (`restarting` or `failed`); the next spawn starts `running` with the health fields fresh, the flag kept
- **A stop:** a `halted` entry is never looked at; `stopped` stays as today
- **`elsewhere`:** the second harness has no pid, so it never looks
- **A harness restart:** a fresh supervisor reads from the log's end, so old lines are never read
- **`Record`'s event list** (`:140-141`) and the module comment (`:24-25`) gain `unhealthy` and `healthy`


### maha: the wire, surfacing and docs

- **`ProcessState`** (`macroharness-wire/src/processes.rs:19`) gains `Unhealthy`, "it runs, and said it is unhealthy", after `Running`
- **The audit entries** need no change in `hub/processes.rs`: `audit_record` already writes `process-<event>` with `detail`, and 175807 adds `again`
- **Surfacing:** 175807's predicate (`is_process_failed`, beside `is_crash` at `macroharness-sessions/src/audit.rs:147`) also takes `process-unhealthy`, renamed `is_process_down`
  - the hour gate, the minute gather, the `alerted` `what` `process` and the Mac banner are 175807's, unchanged
- **The push text** (175807's `process_text`), per held entry:
  - "board-sweep (fx-agents-arch) unhealthy: 5 passes failed since 22:10"; with `again`, "still unhealthy: ..."
  - a gathered push groups by phrase and leaves the reasons out: "board-sweep (fx-agents-arch) unhealthy; install-page (apps/isos) failed"
- **`process-healthy` is not pushed,** as no recovery is today
- **Docs:**
  - `docs/protocol.md` "Declared processes", a bullet "Health" for the line and the look (`:2336`)
  - the same section's audit list (`:2344`), `process-unhealthy` (with `detail`, `again`) and `process-healthy`
  - its state list (`:2348`), `unhealthy`
  - `docs/technical-design.md`: the process gate's bullet (175807's) names `unhealthy`


### scki

- **`HarnessProcessState`** (`Sources/MacroHarness/DeclaredProcesses.swift:11-29`) gains `.unhealthy`, read from `"unhealthy"`
- **`stopped` is missing there too** (maha sends it since 064538): [081633](../product-backlog/20261217081633-scki-should-decode-a-stopped.md) is in code-todo on the same switch
  - whichever merges second rebases
- **Tests:** `DeclaredProcessesTests.swift` decodes `unhealthy`
- **Release:** minor


### macs

- **`processNavState`** (`App/AppModel+DeclaredProcesses.swift:68-75`): `.unhealthy` is `NavState("Unhealthy", .waitingOnYou)`, as `.failed`
- **The doc comment** (`:13-14`) adds Unhealthy to the colours
- **Pin** the new scki
- **Tests:** `DeclaredProcessesTests.swift`, the state row for `unhealthy`
- **The banner** is 175807's work: nothing more here


### arch: the board loop (`.microspace/safe-scripts/_board-loop.py`)

- **On the failed pass that makes the streak** (`failures == STREAK`) and each failed pass after: print `fx-macroharness-health: unhealthy N passes failed since HH:MM` with a plain `print(..., flush=True)`, not `log()`, whose time stamp would hide the prefix
- **On the first good pass after a streak:** print `fx-macroharness-health: ok`
- **`log()` stamps every line** of the text it writes, not only the first, so a pass's output never starts a line
- **The streak mail** (`:123-124`) and the per-pass mail stay
- **Tests:** the lines at the streak, after it, and on recovery; no line before the streak; a pass whose output holds the prefix on a later line never puts it at a line start; the prefix text pinned
- **Docs:** the script's docstring (`:11`); arch's [declared-process design](2026-12-02-app-owned-processes-design.md) `:102` lists the states: it points to protocol.md's state list instead, the one home


### Order, size and rollout

- **Tag `by-hand`:**
  - maha follows 175807's maha merge (it widens that code)
  - macs follows scki's merge and release (the pin)
  - arch follows 175800's merge (`_board-loop.py` is only on `feat/175800-board-loop`)
  - scki can go at once
- **Rollout runs itself, in any order:**
  - an older maha leaves the line in the log as text
  - an older scki reads `unhealthy` as `.unknown("unhealthy")` (`DeclaredProcesses.swift:27`), so an older macs shows the row as unknown
  - a script that prints nothing is never `unhealthy`
- **Counted:** 4 repos (maha, scki, macs, arch) and 3 builds (1 cargo, 2 Swift)
  - arch has no build, only its Python tests
- **Modules:**
  - maha: `macroharness-wire` (`processes.rs`), `macroharness-sessions` (`declared.rs`, `audit.rs`), `macroharness-core` (`hub/surfacing.rs`)
  - scki: `MacroHarness/DeclaredProcesses.swift`
  - macs: `App/AppModel+DeclaredProcesses.swift`
  - arch: `_board-loop.py` and its test
- **mitp and mito change nothing:** mitp's `is_notable` keys on 175807's `alerted` entry, not the state; the line needs no sandbox rule
- **Philosophy and layering:** one new state and one printed line; no new channel, file, env var or setting; the layering gap "the macro harness runs suite services" is left as it is


### Done when, checkable

- **maha:** a process printing `unhealthy` shows `unhealthy` on the wire within 15 s, and one `process-unhealthy` with the reason is written
- **maha:** printing `ok` returns it to `running` and writes `process-healthy`
- **maha:** while it stays unhealthy, `process-unhealthy` with `again` true is written every 10 minutes, and 175807's gate pushes it at most hourly as "still unhealthy"
- **maha:** unhealthy again within 10 minutes of recovery has `again` true; after 10 healthy minutes, false
- **maha:** a process that prints nothing, a stopped one and an `elsewhere` one are unchanged
- **maha:** an exit is handled as today, whatever was printed
- **maha:** a first `unhealthy` pushes once, naming the process, its folder and the reason
- **scki:** decodes `unhealthy`; an older scki reads it as unknown
- **macs:** the Services row draws an unhealthy process dark red, "Unhealthy"
- **arch:** the board loop prints `unhealthy` at the fifth failed pass in a row and `ok` after the next good one, and still sends its streak mail
- **arch:** a pass's output can't put the prefix at a line start


### Left to others

- **A hung process** that prints nothing: not this item; 175800's loop kills a pass over its `--timeout` and counts it
- **Stop and Start on an unhealthy row:** [081634](../product-backlog/20261217081634-macs-should-show-a-stop.md) shows them; it should treat `unhealthy` as running
- **175807 still in review:** this design widens its flag and predicate; if its review changes them, this design follows (a Plan line on 175807 says so)
