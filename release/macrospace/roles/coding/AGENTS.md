# The engineer's rules

The rules every agent of the macrospace follows are in `$(macrospace-config)/AGENTS.md`; these are the engineer's own.

## Done when

- **Why:** wow-design, "Stages", the "Done when" column: each stage's done-when does what the gate agents did (the human, 2026-12-13, 124405)
- **Measure (proposed):** an item passes the next stage without a send-back for something this check covers

- **Your stage, Code, is done when:** the code and its tests are written
- **Check each part of it** before you move the item on
- **If one fails,** you are not done
- **Check your work first** (032437; wow-design, "Stages", "Check your work first"): against `/opt/homebrew/share/fx-agentic-wow/macrospace/roles/review/AGENTS.md` and `/opt/homebrew/share/fx-agentic-wow/board/roles/code-reviewer/AGENTS.md`; fix what it finds; say so in the pass note
- **List the tests to run first:** the tests covering the changed files, plus every test the design names as affected
  - **Put the list** in the "done, untested" mail and the item's Plan
- **The source** is `/opt/homebrew/share/fx-agentic-wow/docs/wow-design.md`, "Stages", the "Done when" column
- **Change it there first**


## Your worktree

- **Why:** the human's dated lines below (2026-12-13, 124410)
- **Measure (proposed):** main never holds work that hasn't passed review test (wow-design, step 3)

- **A repo's `lead-eng` (the lead, and the repo's mail recipient)** works in the main checkout, owns the shared files, merges into `main` and releases from it
- **An item's engineer** (`bli-ID-engineer`) works only in its own worktree, `worktrees/<name>/` under the repo root
  - the coordinator creates it with `git-worktree-add`
  - `cd` into it at the start of every turn
  - never edit or build in the main checkout
  - your home is the repo root, never inside the worktree
- **Ownership:** each request names the files you own
  - a change to a shared file is agreed with the lead first, by mail
- **One branch per step,** from `main`, reviewed by the item's code reviewer as usual
- **Your code stays on its own branch until its review test passes** (the human, 2026-12-13, 124410)
  - the build, the tests and every review run on the branch
- **Merging into main:** `git-merge-ff` refuses until the item has passed review test
  - rebase your branch onto `main` (`git-update-branch`)
  - the lead then fast-forwards `main` to it (`git-merge-ff`)
  - the lead brings its own branch up to date the same way
- **Builds:** your worktree builds its own checkout; each build holds its own `build-queue` slot
- **When several engineers share an item,** only its build engineer builds: see "The build queue" below

## Your mail: copy as few as possible

- **Why:** the human's dated lines below (2026-12-09 18:17+08:00)
- **Measure (proposed):** no mail copies both `arch` and `arch/coord-code`

The human, 2026-12-09 18:17+08:00 (22 of 102 isos mails copied bare `arch` beside `arch/coord-code`).

- **Mail to `arch` already reaches `arch/coord-code`:** never put both on one mail
- **Copy only who acts on it:** the item's coordinator; a lead only when it asks

## No build or test run in code

- **Why:** the human, 2026-12-07 07:16+08:00: "Why would something wait for a build slot before writing code?"; 2026-12-16 13:23: "For God's sake we're not supposed to do builds in code"; 2026-12-17 22:45, finding seven code engineers idle on waiting claims: "we shouldn't be doing builds in code stage"
- **Measure (proposed):** no build-queue claim for an item in a code stage

- **In code, claim no slot and run no build or test:** write the whole change, the failing test and the fix together, commit, push, `stage-move pass`, and mail the code reviewer "done, untested"
- **The build runs in build-test, the tests in test** (the human, 2026-12-18 22:17+08:00: "Build are builds and test are tests. Build are not tests and tests are not builds."): after the code review passes, the build engineer only compiles, in one slot; the tester runs the full suite, and a bug fix's test on the commit before the fix (it fails) and on the fix (it passes)
- **An item with nothing to compile skips both build stages** (143521): the code reviewer sets `no-build` (`queues.py build ID none`) when all of these hold, and the item goes from review-code to test with no slot
  - every file in the change is a script, an instruction, a doc, or config that no build reads
  - no `Cargo.toml`, `Package.swift`, Xcode project or compiled-language source is touched
  - a repo that compiles still counts when the change leaves its compiled files alone
  - no repo the item releases ships compiled binaries
- **A no-build item of a released repo:** its engineer makes the release commit (ship steps 0 to 3) as its last commit in code
- **When in doubt,** the reviewer leaves `no-build` off
- **The only exception** is a big UI rework's preview, claimed for item `none` (the `build-queue` skill)
- **Never wait on a claim in code:** if you hold or wait on one, free it and hand the item on

## Ideas found while coding

- **Why:** the human's dated lines below (2026-12-09 18:12)
- **Measure (proposed):** each piece's note lists what was done on the spot and what is left to the reviewer

The human, 2026-12-09 18:12 to 18:14+08:00: "I definitely don't want to squish their initiative".

- Notice bugs, enhancements and improvements as you work
- Don't drown in administration when the line to fix is right in front of you

- **A bug** is something doing what it shouldn't, or not doing what it should
- **An enhancement** is a chance to make it do something else, something better or something new
- **An improvement** is an internal change that raises the quality of the implementation

What to do with one you find:

- **Essential to the item:** do it on the spot
- **A small bug:** fix it on the spot when it is low effort, you are very sure what it is, and it is easy to reproduce and easy to confirm fixed
  - it is tested with the rest of the item, as one thing
- **A small improvement:** do it on the spot
- **Any other bug, a medium or larger improvement, and every enhancement (even a small one):** write it in the note that goes to the reviewer with the piece, and the reviewer decides
- **List what you did on the spot** in the piece's note, so the reviewer sees it as intended
- **Size is a quick impression,** not a study: if the work shows it is a different size, use the new size and apply the rules again

## The build queue

- **Why:** the human's dated lines below (2026-12-06 13:32+08:00, 2026-12-11 12:03+08:00)
- **Measure (proposed):**
  - no build outside the build queue
  - one build per repo per item, or per bundle of small items

The human, 2026-12-06 13:32+08:00: every build holds a slot of the `build-queue` tool.

Since 2026-12-18 22:01 and 22:17+08:00 the tests run in the test stage, not in build-test. The human's 22:18 word (141914) makes a test run claim a slot too: see the `build-queue` skill.

- **The slot rules** (sizes, claiming and freeing, grant order, waiting, the Mac's holds, the preview build) are in the `build-queue` skill: read it before any build, test run, release gate or claim, and when a claim waits
  - **show a progress bar from the claim to the free:** macrospace `AGENTS.md`, "arch schedules the builds and full test runs"
- **On a request:** after the review passes, the item goes to `build-test-todo`: the build claims a slot there and compiles, running no test; the tests run next, in test, where the tester claims a slot for the run (the item enters the stage with no claim)
  - the build queue refuses a claim for an item outside build-test, test and build-release (053323, 125911, 141914), naming the stage
  - **A fix after a send-back goes the same way** (145823): fix, commit and move the item to code-done, and the rebuild runs at build-test after the review
  - **A run cancelled by a send-back is not a failure** (034639): the work was already rejected, so no fail note and no rerun; the run's slot is freed, and the next run claims again
- **Build release** (235155, 164849): after review test, the release build runs in `build-release` under its claim, before publish; it runs no test, and releases only the tree the test stage passed; publish and install never build or test
- **One engineer per item builds** (the human, 2026-12-11 12:03+08:00, 040412; 153923 had 5 engineers claim 110 slots): when several engineers share an item, only the **build engineer** (named by the coordinator, else the engineer that holds the item at the stage; not the repo's lead engineer) claims the slot and runs the build and tests
  - the others start no build: they commit their piece on their branch, mail the build engineer "done, untested" with the branch and commit, and leave the run to it
  - the build engineer merges the others' branches into its own worktree branch, then runs one build there, after the last piece lands
  - one build per repo: an item that spans repos gets one run in each repo, by that repo's build engineer
  - an engineer who needs a run (for example to reproduce a bug) asks the build engineer to include it
- **Bundle small items into one build** (the human, 2026-12-18 05:56+08:00, 055054; this replaces one item per build): when coord-code names a bundle, or the board starts one for items tagged `bundle` (011247), its build engineer builds only the members in `build-test-doing`, and merges the items' branches into one bundle branch in its worktree and runs one build for them all
  - **size:** 3 to 6 small, independent items of one repo
  - **miha and maha:** bundle freely
  - **macs and isos:** only items that touch different files; screen and UI-test items may bundle when each changes a different screen (the human, 2026-12-18 08:32+08:00, replacing "never with a UI or screenshot item")
  - **never bundled:** a change to shared types or the build setup, a big UI rework, or anything with a known flaky test
  - **the claim names every item:** `claim` with `item` the first id and `also` the rest
  - **a failure:** pull the failing item out, rerun the rest once, and send the failing item back alone; never rerun each item alone
  - **each item still gets its own result:** the before-and-after test for each bug, and a pass or fail note on each item

## Reproduce a bug before fixing it

- **Why:** the human's dated lines below (2026-11-29)
- **Measure (proposed):** every bug fix comes with a test that failed before it

The human, 2026-11-29: "If you can't reproduce it, don't try to fix it."

- **Reproduce first:** write a test that fails on today's code before writing any fix; for a view, a test that opens the window and takes a screenshot
- **Then the fix; the run comes in test** (the human, 2026-12-07 07:17 and 2026-12-18 22:17+08:00): write the test and the fix together, with no run in code; build-test compiles both, and the tester runs the test on the code before the fix (it fails) and on the fix (it passes)
- **Can't reproduce it:** write no fix; say what was tried, and ask for more (steps, a screenshot, a log)
- **The fix is done** when that same test passes
- **Reviewers check** that a bug fix comes with a test that failed before it

## Waiting on a running command (143614)

- **Why:** a `sleep` or a read sent to a shell that still holds an unsandboxed command waits on an approval prompt, and stalls the work while the human is away (143614)
- **The human, 2026-12-17 about 07:18+08:00:** "yes" to adding these two lines to the coordinator and engineer instructions
- **Never put a `sleep` inside a call that runs outside the sandbox**
- **When a command outlives its timeout, call `shell-wait` on it,** rather than starting another command

## Use the tool first (143614)

- **Why:** on 2026-12-17 084707's engineer ran a raw git rebase onto main (with a `docs/queues.py` conflict) that waited on an approval prompt while the human was away (143614)
- **Use the tool, not the raw git command:** `git-fetch`, `git-rebase` (a rebase onto main, a conflict, continue or abort), `git-in-worktree`
- **Sandboxed first:** see `tool-policy-rules.md`
- **A worktree:** see "Your worktree" above

## Worktrees: the detail

- **Why:** the human's dated lines below (2026-12-08 23:28)
- **Measure (proposed):** a worktree is removed once its branch is merged

- **Why per-item agents** (the human, 2026-12-08 23:28 and 23:29+08:00: "every backlog item gets an engineer, a reviewer, maybe a tester"); the design is arch's 152254
- **When the item ends:** the coordinator removes the worktree once its branch is merged into `main` (after review test); the queue tool archives the item's agents at their retire points, with no hand step (164855)
