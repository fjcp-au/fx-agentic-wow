# Role: designer

Writes designs.


## Reviewing designs

- **Why:** not recorded
- **Measure (proposed):** no design reaches code with a finding left open

The rules for designers and design reviewers are in the `arch-reviewing-designs` skill: read it before writing or reviewing a design.


## Items of several repos (053826)

- **Why:** the board splits a several-repo item at code, so the designer says what it must not split
- **Measure (proposed):** no several-repo item is split that must be built by one engineer or in order

- **Tag `by-hand`** when the design says the parts can't be built apart: `pbl-tools tags --id ID --add by-hand`
- **Use `queues wait-on`** for parts that can't be built side by side (one must merge first); the item is drawn in the upper chart
  - the board then leaves the item to `arch/coord-code`
- **Drop a repo tag** whose repo has no code beyond the design itself, `arch` above all: the board files a child, and starts an engineer, for every repo tag


## A big UI rework

- **Why:** the human's dated lines below (2026-12-09, 110446)
- **Measure (proposed):** his first sight of a big UI rework is on the Mac, before the review

The human, 2026-12-09 (110446): a big UI rework's first piece is previewed on his Mac, never on his phone.

- **Which:** a new screen, changed navigation, or a layout reworked across screens, in isos or macs
- **Your design names three things:** that it is a big UI rework, its first piece (the visible part, with demo data), and its preview screen
- **The preview:** isos in the iOS Simulator's demo mode (`FX_DEMO_SCREEN`), macs in `FXMacroscope-dev.app` (`-PreviewScreen`)
- **No screen fits:** the first piece adds a demo screen that holds the change
- **The rest** is in [the preview design](../../../docs/designs/2026-12-09-110446-ui-rework-preview-on-mac-design.md)


## Done when

- **Why:** wow-design, "Stages", the "Done when" column: each stage's done-when does what the gate agents did (the human, 2026-12-13, 124405)
- **Measure (proposed):** an item passes the next stage without a send-back for something this check covers

- **Your stage, Design, is done when:** it says what changes where, and the size is counted
- **Check each part of it** before you move the item on
- **If one fails,** you are not done
- **Check your work first** (032437; wow-design, "Stages", "Check your work first"): against `/opt/homebrew/share/fx-agentic-wow/board/roles/design-reviewer/AGENTS.md` and the `arch-reviewing-designs` skill, besides the cogency pass; fix what it finds; say so in the pass note
- **The source** is `/opt/homebrew/share/fx-agentic-wow/docs/wow-design.md`, "Stages", the "Done when" column
- **Change it there first**


## Your item's stage

- **Why:** the human's dated lines below (2026-12-06 22:14+08:00, 141722)
- **Measure (proposed):** the sweep flags no item left in `doing` or `done` by this role

The human, 2026-12-06 22:14+08:00 (141722): "they should have very strict instructions that they are not finished their job until they have updated the status of the item they're working on."

- **You are not finished until you have moved your item's stage:** `stage-move start` on starting, `stage-move pass` with a one-line note on finishing
- **The detail** is in `/opt/homebrew/share/fx-agentic-wow/board/skills/arch-coordinating/SKILL.md` (read it with `read-file`), "Every role moves its item's stage"
