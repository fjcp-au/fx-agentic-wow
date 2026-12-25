# 175811 analysis: a running declared process can say it is unhealthy


- **Covers:** what exists, the way a process reports, the alert route, each repo's change, and the checkable outcome
- **Leaves to others:** the design (file format, exact wording, test code)
- **Source:** [175807 analysis](2026-12-17-224400-175807-declared-process-failed-alert.md) (the alert route this item reuses); [175800 design](../designs/z_archive/2026-12-17-222522-175800-board-loop-stops-at-limit-design.md), "The alert, filed as its own item"
- **Checked against main:** maha `87745fc3`; the other repos as in the 175807 analysis


## Outcome

- A declared process that is running can report "unhealthy", with a reason
- maha shows it in the process list and writes one audit entry
- The entry reaches the human by the route 175807 builds: one macOS banner and one push, repeated at most hourly while it stays unhealthy
- Reporting "healthy" again clears it, and a process that never reports is unchanged
- A stopped process's file is ignored, and a `process-start` clears an old `unhealthy`
- It is written once, for every declared process


## What exists

- **A process has these states:** `running`, `restarting`, `failed`, `elsewhere`, `stopped` (a client's `process-stop`) and `unknown` (`ProcessState`, maha's own, `macroharness-wire/src/processes.rs:19`; only maha sends it and only scki reads it)
- **Only an exit moves it off `running`:** five exits in 10 minutes make it `failed` (`declared.rs`)
- **A process hears from maha only the env var** `FX_MACROHARNESS_PROCESS` (`declared.rs:41`)
- **A process can't call maha:** there is no channel from a declared process back to the hub
- **Its log** is appended to `$(user-state)/macroharness/processes/<macrospace key>/<microspace>-<name>.log`; maha doesn't read it


## Options for the report

- **A: the process exits non-zero when unhealthy**
  - needs no change, and the restart backoff already ends in `failed`, which 175807 alerts
  - rejected as the answer: a loop that is sick but must keep its state or its lock can't exit, and the exit loses the reason
- **B: a health file the process writes, maha reads (recommended)**
  - maha gives the path in a second env var, `FX_MACROHARNESS_HEALTH`
  - the file holds `ok` or `unhealthy` and a one-line reason
  - maha checks it on its existing process tick, with no new channel and no new socket
  - a hung pass is not this item's job: 175800's loop already kills a pass over its `--timeout` and counts it toward five failures in a row
- **B2: a marker line in the process's own output** (e.g. `health: unhealthy <reason>`), which maha reads from the log it already appends
  - no second env var and no new write path, so the sandbox question goes away
  - rejected for now: maha must read the log's tail on every tick and parse free text, and the log rotates; a file is one small read with a clear last value
  - the design may still pick it if the sandbox question has no clean answer for B
- **C: a command the process runs (`fx-macroharness health ...`)**
  - needs a new maha entry point and a way to reach the hub from a sandbox
  - rejected: more surface for the same result


## What changes, by repo

- **maha:**
  - the env var and the health file's folder, beside the process's log
  - a new state `unhealthy` in `ProcessState`, shown after `running`; back to `running` on `ok`
  - audit entry `process-unhealthy` (with `name`, `detail`) on the change, and `process-healthy` on recovery
  - the 175807 predicate, push text and hour gate also take `process-unhealthy`, writing the same `notification` `alerted` `process` entry
  - a stopped process's file is ignored, and `process-start` clears an old `unhealthy`
  - `docs/protocol.md`, `docs/technical-design.md` and the declared-process design list the state
- **mitp:** nothing, because 175807's `is_notable` keys on the `alerted` `process` entry, not on the state; the `mitp` tag comes off
  - a spec line and fixture are needed only if the design adds a field to tell unhealthy from failed
- **scki:** decodes the state; an old scki keeps it as `.unknown(wire)` (`DeclaredProcesses.swift:27`), so rollout is safe in any order
- **macs:** the Services row draws two cogs in the state's colour (`AppModel+DeclaredProcesses.swift:13`), so `unhealthy` needs a colour; the banner comes from 175807's route
- **arch:** the board loop's script writes the file: `ok` after a pass, `unhealthy` with a reason after five failures in a row; its own mail to coord-code is then dropped (175800's "Until then")
- **Marked `crossing`:** three repos besides arch, and a wire type
- **Order:** after 175807 is built (this item reuses its route); then maha and scki, then macs; the arch part also waits for 175800 to merge (`_board-loop.py` is not in arch's tree yet), or moves to 175800 as a follow-up


## Questions for the design

- **Where a sandboxed process writes the file:** the candidate runner may write only `.macrospace/candidates/`; the file's folder must be writable to it, or the host side reports for it
- **The hour gate:** 175807's gate learns a process "ran steady" somehow (its review m1); the same answer must cover `unhealthy` so a flapping report doesn't alert every flap
- **Whether `unhealthy` counts as `running` for the "elsewhere" lock logic:** the second harness shows `elsewhere` and must not read the file


## Done when, checkable

- maha: a process writing `unhealthy` shows state `unhealthy` on the wire, and one `process-unhealthy` entry is written
- maha: writing `ok` again returns it to `running` and writes `process-healthy`
- maha: with no file, nothing changes; a stopped process's file is ignored
- maha: a process that exits is still handled as today, whatever its file says
- 175807's route: the entry pushes once with text naming the process and reason, and repeats at most hourly
- scki: decodes `unhealthy`, and an older scki shows `unknown` without failing
- macs: the Services cogs have an `unhealthy` colour, and one banner posts per entry
- arch: the board loop reports `unhealthy` after five failed passes in a row and `ok` after a good one
