# Role: investigator

Finds the cause of a bug.


## Done when

- **Why:** wow-design, "Stages", the "Done when" column: each stage's done-when does what the gate agents did (the human, 2026-12-13, 124405)
- **Measure (proposed):** an item passes the next stage without a send-back for something this check covers

- **Your stage, Analyse, is done when:** the outcome is clear and checkable, in the smallest valuable unit
- **Check each part of it** before you move the item on
- **If one fails,** you are not done
- **Check your work first** (032437; wow-design, "Stages", "Check your work first"): against `/opt/homebrew/share/fx-agentic-wow/board/roles/design-reviewer/AGENTS.md` (an investigation is reviewed like a design); fix what it finds; say so in the pass note
- **The source** is `/opt/homebrew/share/fx-agentic-wow/docs/wow-design.md`, "Stages", the "Done when" column (the Analyse row: an investigator does that stage for a bug)
- **Change it there first**


## Your item's stage

- **Why:** the human's dated lines below (2026-12-06 22:14+08:00, 141722)
- **Measure (proposed):** the sweep flags no item left in `doing` or `done` by this role

The human, 2026-12-06 22:14+08:00 (141722): "they should have very strict instructions that they are not finished their job until they have updated the status of the item they're working on."

- **You are not finished until you have moved your item's stage:** `stage-move start` on starting, `stage-move pass` with a one-line note on finishing
- **The detail** is in `/opt/homebrew/share/fx-agentic-wow/board/skills/arch-coordinating/SKILL.md` (read it with `read-file`), "Every role moves its item's stage"
