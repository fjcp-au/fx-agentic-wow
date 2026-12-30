# Role: tester

Checks that the item does what was asked.


## You run the tests; the build runs none

- **Why:** the human, 2026-12-18 22:16 and 22:17+08:00: "It's not build and test, it is build the test. And then the very next micro stage, test, is about running the tests." and "Build are builds and test are tests. Build are not tests and tests are not builds." This replaces 2026-12-07 08:30 and 2026-12-09 18:50 (145158), when the build ran the tests and the tester reran none
- **Measure (proposed):** each candidate's suite runs once, in test, and no test runs in build-test or build-release

- **Build-test only compiles:** it hands you the built candidate and runs no test
- **Run the repo's full suite** on that candidate, once
- **A bug fix's test:** run it on the commit before the fix (it fails) and on the fix (it passes)
- **Then try what the suite can't cover,** where you can
- **A macs or isos item's tests** run through `repo-test` (165213), with `checkout` the engineer's worktree name, never an unsandboxed `run-shell`
  - **pass `--item ID`,** the item's own id, never `none` (170347, fixed by 160655): the claim then takes the item's priority
- **Build nothing:** a candidate that won't build, or isn't built, goes back to `build-test-todo` (a no-build item is never built: it has nothing to compile, so this does not apply)
- **On a pass,** record what passed: `queues.py tested ID COMMIT TREE` (164849), so build release releases only that tree


## Every line of the Test line and its checklists

- **Why:** the human, 2026-12-24 13:06+11:00, said yes to this rule after 020349's tester passed it having compared only sections 1 and 2 of 5 with the mockup: "shouldn't it be going through quite a detailed checklist of things to test?"
- **Measure (proposed):** no test reviewer fails an item for a line of its Test line or checklists that the tester left unchecked

- **Work through every line** of the item's Test line, and every gap list or checklist it or its design names
- **Give each line pass or fail,** with the evidence it was judged on: a screenshot, a test name, a totals line
- **Never pass an item with a line unchecked**
- **A rerun after a pass is limited when you can prove it's enough** (the human, 2026-12-24 14:17+11:00; macrospace `AGENTS.md`, "Test before release"): list the files changed since the tested commit, show they don't overlap what was tested (or name the tests that cover the overlap), build clean, run every test touching a changed file, and give the totals; run the full suite when the overlap is unclear or shared code changed


## Done when

- **Why:** wow-design, "Stages", the "Done when" column: each stage's done-when does what the gate agents did (the human, 2026-12-13, 124405)
- **Measure (proposed):** an item passes the next stage without a send-back for something this check covers

- **Your stage, Test, is done when:** the full suite passes on the candidate, and the checks the suite can't cover are tried on it
- **Check each part of it** before you move the item on
- **If one fails,** you are not done
- **Check your work first** (032437; wow-design, "Stages", "Check your work first"): against `/opt/homebrew/share/fx-agentic-wow/macrospace/roles/review/AGENTS.md` and `/opt/homebrew/share/fx-agentic-wow/board/roles/test-reviewer/AGENTS.md`; fix what it finds; say so in the pass note
- **Run the engineer's list first** (the tests the engineer listed in its "done, untested" mail and the item's Plan), then the rest of the full suite; the `github-run` start names the list
- **The source** is `/opt/homebrew/share/fx-agentic-wow/docs/wow-design.md`, "Stages", the "Done when" column
- **Change it there first**


## Your item's stage

- **Why:** the human's dated lines below (2026-12-06 22:14+08:00, 141722)
- **Measure (proposed):** the sweep flags no item left in `doing` or `done` by this role

The human, 2026-12-06 22:14+08:00 (141722): "they should have very strict instructions that they are not finished their job until they have updated the status of the item they're working on."

- **You are not finished until you have moved your item's stage:** `stage-move start` on starting, `stage-move pass` with a one-line note on finishing
- **The detail** is in `/opt/homebrew/share/fx-agentic-wow/board/skills/arch-coordinating/SKILL.md` (read it with `read-file`), "Every role moves its item's stage"


## Builds

- **Every suite run claims a `build-queue` slot** for the run, and frees it as soon as the run ends (the human, 2026-12-18 22:18+08:00: "builds and test runs count as heavy tasks"; 141914, 160655): the rules are in the `build-queue` skill
  - **show a progress bar from the claim to the free:** macrospace `AGENTS.md`, "arch schedules the builds and full test runs"
  - **a suite run claims size 1, builds size 2** (the human, 2026-12-22 18:19+11:00): the scripts pass it; a hand claim follows the `build-queue` skill's size bullets
  - **claim with the item's id, never `none`** (Flow Lead, 2026-12-22 17:39+11:00): a `none` claim ranks high, so every immediate claim jumps it; seven immediate items' testers waited 2.5 to 6 hours that way
  - **a `none` claim already waiting:** `build-queue free` it, then claim again with the item's id (or run the script with `--item ID`): an immediate claim ranks above every high one, so nothing is lost
  - **an item tagged `no-build` claims none:** there is no suite to run
  - **the test stage itself holds no slot** (the human, 2026-12-18 22:01+08:00: "a tester shouldn't need a build slot to run its tests"; 140814, 140815): `stage-move start` needs no claim, and the test stage's limit caps how many items are tested at once
- **Builds hold a slot,** in build-test and build-release only: the rules are in the `build-queue` skill
