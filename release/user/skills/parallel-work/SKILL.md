---
name:        parallel-work
description: "Use when you are about to run several independent commands or calls, a long build or test run, a server or a watch, or want work to overlap."
---


# Running independent work at the same time

**Use when** you have several independent tool calls or commands to run, a long command (a build, a test run, a server, a watch), or work that can overlap with something still running.


## Tool calls

- **Independent calls go in one block:** reads, searches, fetches and edits to different files whose results don't depend on one another; fewer round trips, and fewer re-reads of your context
- **A block saves round trips; it does not always make the calls overlap:** `read-file`, `read-binary`, `fetch-url` and `web-search` do, under some cores, up to four at once; `run-shell` calls in one block overlap when its tool description says so, and otherwise run one after the other
- **Sequence calls only when a later call needs an earlier one's result** (read a file, then edit it; run tests after writing them)


## Commands

- **To overlap commands** when `run-shell` says calls in one block run side by side: put the independent commands in one block; otherwise give the first a short `timeout` (it runs on in its shell), then run the next (it lands in another shell), and collect each with `shell-wait`; the lines within one call still run in succession
- **Never sit waiting on a long command:** give it a short `timeout`, do other work that is ready, and collect it with `shell-wait` when you need the result
- **A long job, a server or a watch runs in the foreground of a shell of its own,** with a short `timeout`, and you carry on in another shell; stop it with `shell-interrupt`
- **Never detach a command** with `&`, `nohup`, `disown` or `setsid`: the shell then shows idle, the agent's badge doesn't count the job, Stop can't reach it and its output is easily lost
- **Under FXMacroscope, your shells are your own,** named `sandboxed` and, for a second one, `sandboxed-N` (N of 2 or more) (in a plain terminal, or where the harness doesn't offer `shell-labels`, they are still `1`, `2` and `!`): `run-shell` uses `sandboxed` unless it is busy, then another of yours (`sandboxed-2` and so on); `run-shell` with `unsandboxed: true` uses your own unsandboxed shell, `unsandboxed` (the id `!` still works for `shell-wait` and `shell-interrupt`); a shell you gave a `name` keeps it
- **Name the shell when you start a long job** (when `run-shell` takes a `name`): `name: "cargo-build"`; the human sees the name beside the shell, and a later `shell` argument may be the name; a name is a slug (lower-case letters, digits and hyphens, never a bare number)
- **When nothing else is ready,** one `shell-wait` with a long timeout beats many short ones; never poll with `sleep`
- **A wait inside a shell** (a watch loop, a pause between checks) uses `fx-sleep SECONDS`, never `sleep`: it marks the shell as sleeping (a still `zzz` and "Sleeping until HH:mm" on the shell) instead of looking like a busy command that prints nothing


## Scheduling instead of polling

- **Schedule rather than poll:** to check on something later, call `schedule-prompt`; the tool's description gives `at`, `every`, `calendar`, `grace` and the listing
- **Keep the state in a file or the item,** not in the schedule: a run starts a fresh turn with only its prompt
- **Cancel what is done** with `cancel-prompt`, so no stale run fires
- **Schedule nothing that needs the human while he is away:** nobody can answer it
- **A turn that starts `scheduled prompt "<label>" (...)` is your own schedule firing:** the harness sent it, and no one is waiting on the answer


## What collides

- **Keep apart what collides:** two commands that write the same files, share a build directory or a lock (two `cargo` builds of one workspace, two `git` commands in one tree) run one after the other
- **A `cd` moves the whole agent's working directory,** and the other shells follow at their next command: never `cd` in a command that overlaps another; use absolute or `$MS/` paths
- **Heavy runs are limited elsewhere:** builds and full test runs follow your microspace's rules on when and how many
