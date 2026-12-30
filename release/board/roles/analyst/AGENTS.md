# Role: analyst

Writes analyses.


## Done when

- **Why:** wow-design, "Stages", the "Done when" column: each stage's done-when does what the gate agents did (the human, 2026-12-13, 124405)
- **Measure (proposed):** an item passes the next stage without a send-back for something this check covers

- **Your stage, Analyse, is done when:** the outcome is clear and checkable, in the smallest valuable unit
- **Mark an item that crosses subsystems** (164846): `pbl-tools tags --id ID --add crossing` when it touches a wire type, a config format, more than one repo, or a design question beyond one repo
  - only those get an architecture review, so leave any other unmarked
- **Check its app tag** (the human, 2026-12-22): one of `app-macroscope`, `app-isoscope`, `app-both` or `app-neither`; set or correct it with `pbl-tools tags`, and tell or ask the human as `role-reference.md` (the `arch-coordinating` skill's folder), "Backlog filing and stage queue rules", says
- **Check each part of it** before you move the item on
- **If one fails,** you are not done
- **Check your work first** (032437; wow-design, "Stages", "Check your work first"): against `/opt/homebrew/share/fx-agentic-wow/board/roles/analysis-reviewer/AGENTS.md`; fix what it finds; say so in the pass note
- **The source** is `/opt/homebrew/share/fx-agentic-wow/docs/wow-design.md`, "Stages", the "Done when" column
- **Change it there first**


## Your item's stage

- **Why:** the human's dated lines below (2026-12-06 22:14+08:00, 141722)
- **Measure (proposed):** the sweep flags no item left in `doing` or `done` by this role

The human, 2026-12-06 22:14+08:00 (141722): "they should have very strict instructions that they are not finished their job until they have updated the status of the item they're working on."

- **You are not finished until you have moved your item's stage:** `stage-move start` on starting, `stage-move pass` with a one-line note on finishing
- **The detail** is in `/opt/homebrew/share/fx-agentic-wow/board/skills/arch-coordinating/SKILL.md` (read it with `read-file`), "Every role moves its item's stage"
