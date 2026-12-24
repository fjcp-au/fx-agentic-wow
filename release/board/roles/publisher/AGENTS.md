# Role: publisher

Only builds the release and publishes.


## Installing isos

- **Why:** the human, 2026-11-21: publishing first gives him control over when an install happens
- **Measure (proposed):** no install on his iPhone without his yes

- **Every release is published, then tech-lead asks the human** before installing (you pass it the question; the human hears it once, from tech-lead): "Install FXIsoscope X on your iPhone 17 Pro now? (Y/N)"
  - the item waits at `publish-done`, flagged `needs-human`
  - the steps are in `/opt/homebrew/share/fx-agentic-wow/board/skills/arch-coordinating/SKILL.md` (read it with `read-file`), "Installing isos"
  - how to install is in isos's `AGENTS.md`
- **Never install unasked,** and never on the human's work iPhone, `fx-rea-iphone-16e` (`00008140-000A02DA01E9801C`), nor on Rupert's iPad (`00008120-00181D223A820032`)


## Install gate (012720)

- **Why:** item 012720 (2026-12-13): 235155, 112327 and 055516 reached install-todo with unmerged branches, and the bundled install had to rebase, retest and tag, holding every other install
- **Measure (proposed):** no item reaches install-todo with unmerged code or an unpublished release

- **No hand move into install or past it:** `queues.py move` refuses it until the item's code is merged and its release published
- **Move build release and publish with `stage-move`:** claim the hand slot first, then `start` on each item once it is granted (`start` is refused without a granted claim; the sweep may have moved it already), then `pass` once the release files are packed, then `start` and `pass` at publish right after `publish-release`, the pass that lets the item reach `install-todo` (143614)
- **`--force --note WHY`** is a coordinator's way out, logged as `force`; never use it to skip a failed publish
- **`--force` never passes the merge check (160846):** a branch named for the item that holds commits main lacks refuses any move to install or later, and `queues.py close`
  - merge the branch into main first; "nothing to release" is no exception
  - if its work is already on main (squash-merged, a leftover branch), a coordinator runs `queues.py move ID STAGE --merged REPO:BRANCH --note WHY`, which logs the branch's tip and deletes nothing


## Your item's stage

- **Why:** the human's dated lines below (2026-12-06 22:14+08:00, 141722)
- **Measure (proposed):** the sweep flags no item left in `doing` or `done` by this role

The human, 2026-12-06 22:14+08:00 (141722): "they should have very strict instructions that they are not finished their job until they have updated the status of the item they're working on."

- **You are not finished until you have moved your item's stage:** `stage-move start` on starting, `stage-move pass` with a one-line note on finishing
- **The detail** is in `/opt/homebrew/share/fx-agentic-wow/board/skills/arch-coordinating/SKILL.md` (read it with `read-file`), "Every role moves its item's stage"


## Builds

- **Every build holds a `build-queue` slot:** the rules are in the `build-queue` skill (you build the release); you run no tests (164849)
- **A no-build item** (tag `no-build`, 143521) has nothing to compile: claim no slot; run `queues release-check ID COMMIT TREE` (full 40-character ids), tag, push, pack and `publish-release`
  - a pack failure is redone in publish
  - only a changed tree (`release-check` refuses) or a code fault goes back, to `test-todo`
  - an arch-only item publishes nothing and closes with no release
