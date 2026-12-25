# 175807 design: a declared process that fails alerts the human


- **Author:** `arch/bli-175807-designer`
- **Fallback contact:** `arch/lead-arch`, if the author is unresponsive
- **Don't edit this design yourself:** ask the author, or the fallback contact, by macromail
- **Backlog item:** [175807](../product-backlog/20261217175807-a-declared-process-that-fails.md)
- **Analysis:** [175807 analysis](../analyses/2026-12-17-224400-175807-declared-process-failed-alert.md) (passed review); this design follows its route, a failed process handled like a crash
- **Checked against main:** mitp `0211a77`, maha `87745fc3`, scki `f5ba6ae`, macs `75ea07e`


## Overview

- **When a declared process goes `failed`,** maha pushes it to the phones and writes a `notification` `alerted` entry with `what` `process`, as it does for a crash
- **FXMacroscope posts a banner** for every `alerted` entry (all but `what` `alert`, already bannered from its own entry), so the Mac shows what the phone got: a failed process, and from now on a crash, a script run and a web read too
- **While it stays failed,** it is pushed again at most once an hour ("still failing"), until it runs steady
- **One code path for every declared process:** the predicate and the gate are in maha's surfacing; nothing is per process
- **Harness side:** maha decides what is pushed and when; the apps only show it


## Decisions for the human

- **None:** nothing here needs his answer
- **Taken with no question** (each follows the passed analysis, or a past decision):
  - a failed process is pushed like a crash, not counted as a security alert, so the security alert counts stay true
  - **every `alerted` entry is treated the same** (coord-design, 2026-12-17 14:58+00:00, on the human's rule "Alike things are built alike", 13:10): each one is notable, and the Mac banners each one but `what` `alert`, so crashes, script runs and web reads get a Mac banner too, as they already get a push
    - the cost: every `alerted` whose source entry is already notable moves the badge twice (a web read's `reported`, an `is_alert` entry and its `alerted` `alert`; a script run already did), and the Mac banners each push the phone gets
  - **this reverses "Phone and watch only, no Mac banner"** in the [reported-script notifications design](../z_archive/2026-11-27-reported-script-notifications-design.md) (2026-11-27, "Choices made for the human")
    - its only reason was cost: "a banner would need macs to hear the `alerted` entries"
    - this design pays that cost, so the alike rule decides it
    - what changes for the human: a Mac banner for a crash, a changed or opted-in script, and a web read, beside the phone push
  - the repeat is hourly: the retry runs every 10 minutes, so a push per retry would be six an hour all night
  - a lock that can't be opened ends in `failed` too, so it alerts like any other failure
  - a running process that is unhealthy (its loop failing, the process alive) is left to a new item, [175811](../product-backlog/20261217175811-a-declared-process-that-is.md)


## Detail for the engineers


### How maha knows "still failing" (review m1)

- **The supervisor knows, so it says so:** `declared.rs` gives each entry a flag `failing`
  - set when it writes `failed`
  - cleared at an exit after a steady run (`ran_steady`, `:518-521`), and on a hand `process-start`
- **The `failed` record carries it:** `Record` gains `again: bool`, true when `failing` was already set
  - `audit_record` (`hub/processes.rs:209-224`) writes `again` only when true, as `fence` is written
- **A fresh supervisor starts clear:** after a harness restart or a reload that re-declares the process, its next failure pushes as new
- **The lock-open failure** (`declared.rs:461-466`) writes `failed` after its `start-failed`, with `again` from the flag


### maha: surfacing

- **Predicate:** `is_process_failed` beside `is_crash` (`macroharness-sessions/src/audit.rs:147`): `harness`, `process-failed`
  - the keeper surfaces it (`:487-490`), and the module comment (`:47-50`) lists it
- **The hour gate:** `Surfacing` gains `still`, a map from the process (its folder relative to the root, and its name) to its last push
  - an entry with `again` true is dropped when its process was pushed less than `STILL_EVERY` (1 hour, a `const` beside `REFUSED_EVERY`) ago: no push, no `alerted`
  - any other entry goes on, and sets its process's time
  - each insert drops times older than the hour
  - the hour is an hour awake: `Instant` stops while the Mac sleeps
- **The minute gather:** past the hour gate, it goes through a `Gate` of its own (`Surfacing.processes`), as a crash does (`surfacing.rs:450-457`)
  - the first is pushed at once; the rest in the minute after are pushed together as it ends
  - `surfacing_tick` and `deadline` take the new gate
- **The push text,** `process_text`, built with `listed`:
  - one: "board-loop (fx-agents-arch) failed"; with `again`, "board-loop (fx-agents-arch) still failing"
  - gathered: "board-loop (fx-agents-arch) and install-page (apps/isos) failed"; "still failing" only when every one held has `again`
  - the folder is the entry's `microspace` with the root taken off (`is_ours` already checks it starts with the root)
- **The `alerted` entry:** `what` `process`
- **Every `alerted` gains `text`,** the push's own words (capped as the push is), whatever its `what`: `audit_alerted` takes the text, and `push_gathered` passes the gathered one
  - so macs banners with maha's words and builds none of its own (the apps hold no domain logic)
- **Every `alerted` gains `push`,** the seq the push names (its collapse id is `audit-<seq>`): `held[0]`'s for a gathered push, the entry's own `about` for a single one
  - so the `alerted` entries of one gathered push can be told apart from its first
- **The `what` values have no one list today (review m2):** mitp has `WHAT_SCRIPT` (`audit.rs:1101`) and `WHAT_WEB_READ` (`:1088`); maha writes `"alert"` and `"crash"` as literals (`surfacing.rs:403-457`)
  - maha uses mitp's new `WHAT_PROCESS`
  - turning the two literals into constants is left as it is: no reader outside maha compares them


### mitp

- **`WHAT_PROCESS`** = `"process"`, beside `WHAT_SCRIPT`
- **`is_notable`** (`audit.rs:1222`) takes every `notification` `alerted`, whatever its `what`
  - this is what lets macs see them: macs follows notable entries only (`AppModel+Audit.swift:294`)
  - the `harness` `process-failed` entry itself stays not notable, so the badge moves once per push, not every 10 minutes
- **`alerted` gains `text`** (the push's words) and `push` (the seq the push names), written by maha on every one
- **`is_alert` is unchanged**
- **`is_bannered_push`** (new, beside `is_alert`): a `notification` `alerted` whose `what` is not `alert` and whose `about` equals its `push`
  - the Mac banners these, one per push: the push's first entry only, so a gathered push is one banner
  - `what` `alert` is left out: its source entry is already bannered through `is_alert`
  - an `alerted` with no `push` (from before) is false
- **Spec (`docs/audit-log.md`):**
  - the `what` values in both places that list them, `:85` (which also lacks `web-read`) and `:93`: `alert`, `crash`, `script`, `web-read`, `process`
  - `text` and `push` in the `alerted` fields (`:85`)
  - the notable list (`:341`, `:350`: an `alerted` `web-read` is now notable)
  - what is pushed and bannered (`:368`, `:370`: "there is no banner" for a script no longer holds)
  - a fourth row in "Routine, notable and alerts" (`:359-363`): `audit::is_bannered_push(e)`, "it is bannered on the Mac as the push it records", used for a front end's banner, with no `audit-notified`
    - the section's opening "Three rules" becomes four, and the banner bullets (`:368-370`) point at the new rule
  - one row in "The `harness` entries" (`:115-128`): `process-*`, a declared process's lifecycle, with the events and fields in maha's `docs/protocol.md` ("Declared processes"), not copied here
- **`docs/reported-scripts.md`:** "No Mac banner" (`:63`, `:88`) becomes a banner through `is_bannered_push`
- **Tests:**
  - the `is_notable` table rows (`audit/tests.rs:664-670`; `crash` and `alert` now true)
  - a new fixture with `alerted` entries: a `process` with `text` and `push` equal to its `about`; a second of the same push with a different `about`; an `alert`; one with no `push` (fixtures are pinned, so a new file)
  - `is_bannered_push` over that fixture: true for the first only
- **Release:** minor, with `CHANGELOG.md`


### maha: the rest

- **Pin** the new mitp
- **Docs:**
  - `docs/protocol.md` "Alerts from the audit log" (`:1821-1836`): what is pushed, the text, how often, and `process` in the push's `what`
  - `:1180`: the `alerted` `what` list, which is stale (it says only `alert` or `crash`): list every `what`
  - `:2344`: `again` on `process-failed`, and `failed` after a lock-open `start-failed`
  - `docs/technical-design.md:572-574`: a bullet for the process gate
  - `hub/surfacing.rs`'s module comment (`:1-52`): the process case, `text` on every `alerted`, and `process` in the push's `what` list (`:40`)
- **No `audit-notified` for it:** `notified.rs:212` takes only an alert's `seq`, and the `alerted` entry already records the push


### scki

- **`isNotable`** (`AuditTrail.swift:128-155`) takes every `alerted`, as mitp does
  - it also lacks mitp's failed `harness` `chore` (`is_failed_chore`, since mitp 7.15.0): add it in the same change, since this design edits the copy
  - why a copy: scki is Swift and ports mitp's list by hand (mitp `audit.rs:1217` says so); its tests assert both cases
- **`isBanneredPush`:** the port of mitp's `is_bannered_push`, as `isNotable` and `isAlert` are
  - its tests take the same cases as mitp's fixture
- **`docs/functional-design.md:264`:** "There is no Mac banner" becomes the banner through `isBanneredPush`
- **Wording** (`:315-318`): `"process"` reads "Process alert"


### macs

- **The banner:** `watchForAlerts` (`AppModel+Audit.swift:302`) also takes `isBanneredPush` entries, through the same mark and `alertBanners.claim` (on the `alerted` entry's own `seq`), so each is bannered once
- **The words:** the title is scki's wording for its `what` ("Process alert", "Crash alert"); the body is its `text`, else the row's headline
- **The seq for `notifyAlert`** (`AttentionNotifier.swift:341-345`, identifier `alert:<seq>`) is the `about` seq, so a click opens the trail at the entry that caused it (the `process-failed` row)
- **No report:** it sends no `audit-notified` (see maha)
- **A gathered push is one banner,** as it is one push: only its first `alerted` passes `isBanneredPush`, and it carries the gathered text


### Order, size and rollout

- **Two chains, side by side:** mitp, then maha on the new pin; scki, then macs on the new pin
  - tagged `by-hand`: each second part waits for the first to merge and release
- **Items in code-todo on the same functions:**
  - [234757](../product-backlog/20261127234757-surface-a-planted-link-removal.md) adds a `harness` arm to mitp `is_notable` and `is_alert`, and a case to maha's `surfaced`
  - [002502](../product-backlog/20261217002502-scki-auditentry-isnotable-and-isalert.md) edits scki `isNotable` and `isAlert`
  - whichever merges second rebases onto the other; each mitp release is its own minor
  - the failed-chore case in scki rides here: 002502 is about the planted-link alert only
- **Counted:** 4 repos (mitp, maha, scki, macs); 4 builds (2 cargo, 2 Swift); modules: mitp `microprotocol-util`; maha `macroharness-sessions` (`audit.rs`, `declared.rs`) and `macroharness-core` (`hub/surfacing.rs`, `hub/processes.rs`); scki `MacroHarness/AuditTrail.swift`; macs `App/AppModel+Audit.swift`
- **isos** changes nothing: the push is an ordinary alert, and it never reads `what`
  - its badge comes from maha's `unseen`, so it counts the `alerted` entries once maha is on the new mitp
- **Rollout runs itself:** no migration
  - an old entry has no `again`, read as false
  - until macs ships, the phone gets the push and the Mac shows nothing new
  - an older scki reads the `alerted` `process` row as "Alert"
  - an `alerted` from before has no `text` or `push`, and is under the banner mark anyway


### Done when, checkable

- **maha:** a declared process failing in a test pushes once with "X (folder) failed", and writes `alerted` `process` about the `failed` entry
- **maha:** a second failure with no steady run inside the hour pushes nothing; one after the hour pushes "still failing"; one after a steady run pushes at once
- **maha:** the supervisor sets `again` only with no steady run since the last `failed`; a hand `process-start` clears it
- **maha:** a lock-open failure writes `failed`
- **maha:** every `alerted` it writes carries the push's `text` and `push`; in a gathered push, `push` is the first held entry's seq on each
- **mitp:** `is_notable` is true for every `alerted` and false for `harness` `process-failed`, over the new fixture
- **mitp:** `is_bannered_push` is true only for an `alerted` not `alert` whose `about` is its `push`, over the new fixture; the spec has its row and a `process-*` row
- **scki:** `isNotable` agrees with mitp for those cases and a failed chore; `isBanneredPush` agrees with mitp's cases; the row reads "Process alert"
- **macs:** an `alerted` of any `what` but `alert` whose `about` is its `push` posts one banner, once per `seq`, with its `text`, opening the `about` row; a gathered push of several entries posts one


### What this covers for the board loop (175800)

- **Covered:** a loop that crashes out five times in 10 minutes goes `failed`, and reaches the human
- **Not covered:** a loop that misses passes but keeps running never goes `failed` (175800 design, "it never exits for this"), so 175800's "done when" second line is not met here
  - 175800's own mail to coord-code meets it today; reaching the human is [175811](../product-backlog/20261217175811-a-declared-process-that-is.md)


### Left to others

- **A running but unhealthy process** reporting so: [175811](../product-backlog/20261217175811-a-declared-process-that-is.md), filed by this design
