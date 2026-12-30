---
name: build-queue
description: "Use before any build, test run, release gate or build-queue claim, and when a claim is waiting or the Mac is held back: the slot rules (sizes, claiming and freeing, grant order, waiting, the heat and watt holds). The `build-queue` tool is the claim; this skill is the rules."
---

# The build queue: the slot rules

- **Why:** the human's dated lines below (2026-12-06 13:32+08:00, 2026-12-11 12:03+08:00, 2026-12-18 14:29+08:00)
- **Measure (proposed):**
  - no build or test run outside the build queue
  - the slot rules are stated once, here

The human, 2026-12-06 13:32+08:00: every build and test run holds a slot of the `build-queue` tool.

The human, 2026-12-18 14:29+08:00 (035346): the rules go in a skill of their own, with one-line pointers from the roles and the macrospace `AGENTS.md`.

- **Covers:** the slot rules, for every agent that builds, tests or releases
- **Leaves to others:** the build engineer's own steps and bundling (the `coding` role's `AGENTS.md`, "The build queue"), and the limit's settings (the `arch-coordinating` skill)


## The exception: a big UI rework's preview build

- **The preview** (the human, 2026-12-09, 110446): in the code stage, before the review, with a build slot claimed for item `none` (the build queue refuses an item outside build-test, test and build-release; item `none` is not refused)
- **Only** for a design that names the item a big UI rework, and only its first piece, to show the human on his Mac
- **The slot is freed** when the preview launches; the open preview holds none


## An item with nothing to compile claims no slot

- **A `no-build` item** (143521) passes review-code to test and regression to publish, so it never reaches build-test or build-release and claims no slot
  - at test its suite runs about a minute, so the tester runs it with no slot (141914)
- **A test run claims a slot** (the human, 2026-12-18 22:18+08:00, 141914): the tester claims for the run, from `test-doing`, and frees it after
  - the stage itself holds none
  - **Temporary:** this starts once 160655 (misk's script) is installed
  - until then a test run holds no slot
- **The code reviewer sets the tag:** `queues.py build ID none`


## Every build and test run holds a slot

- **Heavy build scripts that claim for themselves:** pass the item's id (their `item` argument, or `none`; a preview passes `none`) and its priority (`priority`); they hold their own slot
  - isos `xcode-test` is one: it books its slot through `build-queue`'s `run` command
  - no agent types `build-queue run` in `run-shell`
- **No run starts without a slot** (164847), even a quick check
- **Claims are granted:** release claims first, then priority, then stage, then the claim that delivers more items, then first come first served (045455, 080246)
  - the stage counts by its name, so todo, doing and done of one stage tie, and a later stage still goes first
  - a batch of items delivers more than a single, so it goes first within the same priority and stage (the human, 2026-12-22 18:46+11:00)
  - size only sets how many slots a claim takes
  - a light claim that fits may pass a heavy one that has waited under 15 minutes, except an immediate claim, a release claim or a batch of items
- **Every other build or test run, cargo and the release gate included, claims by hand:** `claim ITEM --size 1|2 --run LABEL [--priority P]` (the request's item; the priority defaults to the item's own)
  - LABEL is a short name of the command, such as `cargo nextest`
  - size 1 for any test run: Swift, cargo nextest, the release gate's suite, a full suite or a filtered one (the human, 2026-12-22 18:19+11:00)
  - size 2 for a build: a Swift build, an app build, a release build
  - `free` as soon as it ends, pass or fail, with `--exit` and the run's exit code (leave `--exit` out if the `build-queue` tool does not offer it yet)
  - **the `free` is the next tool call after the run's result,** pass or fail, before you read or fix a failure (065428: hand claims nobody freed held about a quarter of the week's slot time)
  - when the run outlives the `run-shell` timeout, free when `shell-wait` returns its end
  - a waiting claim, once granted, is held for you at once and you are mailed "go"
  - claim again when you start, to renew it
  - a forgotten hand claim lapses after 60 awake minutes (time the Mac sleeps does not count)


## Waiting

- **When a claim is waiting,** and everything is written, end your turn: mail wakes you when your slot is free
- **Held back by the Mac** (121140, 124139): an answer that says the Mac is hot (thermal pressure) or near its power budget (watts) is a wait like any other
  - end your turn: mail wakes you when the Mac cools or the load falls and your slot is free
  - the first build is always granted at any watts, so the budget slows builds and never stops them
- **One limit for build test, test and build release** (233224): the slots are the build queue's (`build-queue.toml`); publish is not in it
  - an item enters `doing` only when its claim is granted (054829)
  - **Your turn:** the board starts you with the item in `todo`; claim a slot, end your turn, and on "go" run `stage-move start ID` (refused until the claim is granted); if the item is already in `doing`, go on
  - **A waiting claim keeps its place:** the item stays in `todo` and counts against the stage limit
  - **A claim made before a send-back counts for nothing:** free it on the send-back and claim again
    - a test tool cancels its run on a send-back and frees its slot (034639: `build-queue sent-back` says `yes`)
    - a hand run asks `build-queue` with `command` `sent-back` and `since` its claim's time, and stops on `yes`
    - the sweep frees a claim nobody freed, once every item of it has been sent back for `sent-back-grace` seconds (`build-queue.toml`)
  - **The sweep** moves a granted item to `doing`, and an item in `doing` that held no slot for an hour back to `todo`
- **An immediate claim asks the holders below it to yield** (once misk-2 is installed): a script finishes its current run and starts no other; a hand claim asked to yield frees as soon as its run ends


## What stays held

- **Hold the rest:** no release gate, version bump, tag, release or install until `arch` sends "test and release"
  - that release runs the targeted tests only, and a `release-gate` in its `quick` mode (no coverage)
- **The full suite runs only in the regression run:** the `regression` stage's, started when the human opens its threshold; the one exception is below
- **After a red run, rerun the failing tests and the targeted tests of what the fix changed** (the human, 2026-12-17 12:22+08:00; item 043051): never the whole suite, which waits for the regression run
  - the targeted tests are the repo's own rule (isos `:57` and `:62-63`, macs `:54`, misk `swift-rules.md:15`); no test of touched code is dropped
  - the one exception is a repo's own rule that sets a single whole-suite run in its build stage, as isos's does (104545)
  - a break in code the fix doesn't touch is caught by the regression run
