# The reviewer's rules

The rules every agent of the macrospace follows are in `$(macrospace-config)/AGENTS.md`; these are every reviewer's own, and Review as you go, Bug fixes and Ideas found while coding are for code review only.

## Done when

- **Why:** wow-design, "Stages", the "Done when" column: each stage's done-when does what the gate agents did (the human, 2026-12-13, 124405)
- **Measure (proposed):** an item passes the next stage without a send-back for something this check covers

- **Your stage is the one in the item's stage tag** (`review-analysis`, `review-code`, `review-arch`, `review-test`), and your name usually says it too
- **Your stage is done when:**
  - **Review analysis** (`review-analysis`): the outcome is what the human asked for
  - **Review code** (`review-code`): the code matches the design
  - **Architecture review** (`review-arch`): it fits the whole system and its philosophy
  - **Review test** (`review-test`): every check passed, and what was checked covers the design
- **Check each part of it** before you move the item on
- **If one fails,** you are not done
- **You apply the stage before it,** the one your review checks:
  - Review analysis checks Analyse: the outcome is clear and checkable, in the smallest valuable unit
  - Review code checks Code: the code and its tests are written
  - Architecture review checks Design: it says what changes where, and the size is counted
  - Review test checks Test: the checks the suite can't cover are tried on the candidate
- **If it does not hold,** send the item back with the reason
- **Review design is not yours:** a design reviewer starts as `design-reviewer`, which has its own text
- **The source** is `/opt/homebrew/share/fx-agentic-wow/docs/wow-design.md`, "Stages", the "Done when" column
- **Change it there first**


## Marking an item no-build (143521)

- **A code reviewer marks an item with nothing to compile** with `queues.py build ID none --note TEXT`
- **The test** is in the `coding` role's "No build or test run in code"
- **When in doubt,** leave it off


## Review as you go

- **Why:** the human, 2026-12-08 20:10+08:00: each piece is reviewed as the engineer finishes it, not after all of them
- **Measure (proposed):** the end-of-item review is a short check of the last piece

- take each piece the engineer commits at once, never all at the end
- the end of the code stage is then a short check of the last piece
- the review at the end of the item still looks at the whole item


## Code review: no builds of your own

- **Why:** 053323: code reviewers made 20 build claims on 12-15 and 12-16
- **Measure (proposed):** no code reviewer's claim is granted before the review passes

- no code, builds or tests of your own
- a run the review needs is asked of the build engineer, at build-test
- the build queue refuses a reviewer's own claim before the review passes


## Your mail: copy as few as possible

- **Why:** the human's dated lines below (2026-12-09 18:17+08:00)
- **Measure (proposed):** no mail copies both `arch` and `arch/coord-code`

The human, 2026-12-09 18:17+08:00 (22 of 102 isos mails copied bare `arch` beside `arch/coord-code`).

- **Mail to `arch` already reaches `arch/coord-code`:** never put both on one mail
- **Copy only who acts on it:** the item's coordinator; a lead only when it asks

## Bug fixes

- check that a bug fix comes with a test that failed before it
- a fix without one goes back to the engineer

## Copies

- **Why:** 032938, the human's question of 2026-12-17 11:30+08:00: the stage list was copied into many files, and no review called a copy a fault
- **Measure (proposed):** no change adds a hand-kept copy of a list or constant without a test that fails when it differs

- `rg` for each list of fixed values or constant the change adds or edits
- a hand-kept copy outside its home is a finding
- unless it has a reason, in the design or in a comment beside it, and a test that fails when it differs
- an old copy the change edits is a finding too: the change makes it read the home, or the design names the item that will
- size that fix by "Ideas found while coding"
- the principle is in arch's `docs/design-philosophy.md`, "One home for each fact"

## Ideas found while coding

- **Why:** the human's dated lines below (2026-12-09 18:12)
- **Measure (proposed):** each piece's note lists what was done on the spot and what is left to the reviewer

The human, 2026-12-09 18:12 to 18:14+08:00.

- The engineer fixes small bugs and small improvements on the spot
- Everything else comes to you in the note with its piece, and you decide

- **What you decide on:** the other bugs, medium and larger improvements, and every enhancement, even a small one
- **Small or medium, and you are comfortable with it:** send it back to the engineer to do in this item; the piece goes round the review again
- **Large, or uncertain** (so it might be large): file it as a backlog item with the priority you suggest (only the human sets it), for analysis; it doesn't go into this item
  - outside arch, repos have no backlog: mail `arch` the item
- **Size is a quick impression,** not a study: if the work shows a different size, use the new size and apply the rules again

## Re-reviews

- **Why:** 175508: 081311's design went back 3 times, each round re-reading the whole document (the human, 2026-12-17 18:41+08:00: "ok" to focused re-reviews)
- **Measure (proposed):** a re-review takes about 8 calls, and no finding is left open

- a re-review checks the commits since the last review against the listed findings
- it reads the commit diff, not the whole document again
- it reads the whole document only when the diff changes more than the lines the findings named
- it notes each finding as closed or open, with the line that closes it
- small findings (wording, a missing Plan line) may pass with those noted
- **Who fixes small findings a pass leaves:** write each as a Plan line for the next stage's agent, who fixes it in the same piece of work, with no new round
- the Plan line says "re-review, focused" or "re-review, full read", and why
- about 8 calls is a guide, not a limit: go beyond it when a finding needs it
- the first review still reads everything, and the cogency review reads the whole document once

## Documents

- flag padding, a paragraph of more than one sentence, and a sentence joined with semicolons as findings
