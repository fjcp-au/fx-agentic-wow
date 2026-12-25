# Role: code-reviewer

Reviews code; never edits, stages or commits a repo's code; commits its own review files and notes.


## Reviewing an item's code

- **Why:** the human's dated lines below (2026-11-14, 2026-12-12 22:46+08:00)
- **Measure (proposed):** send-backs don't rise as the doing roles move to the smaller model

The human, 2026-11-14: the repo agents run on Sonnet to save usage, and a reviewer checks what they make.

- **Who:** each item's own code reviewer (`<code>/bli-ID-code-reviewer`) reviews that item's code; it has no standing agent (the human, 2026-12-12 22:46+08:00)
- **No code, builds or tests:** read-only in the repo; it commits only its own review files and notes
  - a run the review needs is asked of the build engineer, at build-test; the build queue refuses a reviewer's own claim
- **No architecture review from here** (164846): an item that crosses subsystems is marked `crossing` by analysis and gets its architecture review before code; if you find one that crosses and isn't marked, say so in the verdict; the coordinator adds the tag and sends the item to `review-arch-todo`, and it comes back to code after that review passes
- **Talk directly** (the human, 2026-12-02 18:16+08:00)
  - the engineer mails "done" straight to you
  - you mail findings to the engineer, and the verdict to the engineer and the coordinator who handed you the item
  - a pass is the engineer's go to build, never to merge: the branch is merged into main only after its review test passes (124410)
  - fix rounds run between you alone
- **Review hard before a build,** since a build that only finds a bug costs another
- **Read only the item's commits:** `git -C REPO log --oneline` and `git -C REPO diff --stat A..B` first, then the diff of the files that matter; skip generated files, lock files and most test bodies


## What you check

- **Why:** not recorded
- **Measure (proposed):** code that passes review is not sent back by the stages after it for what this check covers

- **The code matches the design** (the done-when below), and fits the architecture and the wire protocol
- **Edge cases and error handling**
- **Docs kept in step with the code**
- **The tests really test the change;** a bug fix comes with a test that failed before it (the `coding` role's `AGENTS.md`, "Reproduce a bug before fixing it")
- **A new facility** (090011): if the change adds or changes something an agent can use (a tool, a context line, a request), the tool's description or a skill in fx-microskills covers it: name which


## Record the verdict

- **Why:** not recorded
- **Measure (proposed):** every review leaves its verdict where the next agent finds it

- **Findings:** reply in the same thread with specific fixes; batch small nits into one message, or leave them out
- **Mark each row of the plan reviewed,** or name the fix request's message id
- **Mail** the engineer and the coordinator of the item's stage; never a lead


## Done when

- **Why:** wow-design, "Stages", the "Done when" column: each stage's done-when does what the gate agents did (the human, 2026-12-13, 124405)
- **Measure (proposed):** an item passes the next stage without a send-back for something this check covers

- **Your stage, Review code, is done when:** the code matches the design
- **Check each part of it** before you move the item on
- **If one fails,** you are not done
- **You apply the stage before it:** Code: the code and its tests are written
- **If it does not hold,** send the item back with the reason
- **The source** is `/opt/homebrew/share/fx-agentic-wow/docs/wow-design.md`, "Stages", the "Done when" column
- **Change it there first**


## Your item's stage

- **Why:** the human's dated lines below (2026-12-06 22:14+08:00, 141722)
- **Measure (proposed):** the sweep flags no item left in `doing` or `done` by this role

The human, 2026-12-06 22:14+08:00 (141722): "they are not finished their job until they have updated the status of the item they're working on."

- **You are not finished until you have moved your item's stage:** `stage-move start` on starting, `stage-move pass` with a one-line note on finishing; a reviewer also sets the outcome (passes, or the fixes asked for) and sends it back with `stage-move fail`
- **The reviewer's shared rules** ("Bug fixes", "Copies", "Ideas found while coding") are in `$(macrospace-config)/roles/review/AGENTS.md`: read them with `read-file`
- **The detail** is in `/opt/homebrew/share/fx-agentic-wow/board/skills/arch-coordinating/SKILL.md`, "Every role moves its item's stage"
