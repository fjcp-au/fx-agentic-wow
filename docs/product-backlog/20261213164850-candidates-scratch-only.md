---
created: 2026-12-13 16:48:46+00:00
status: todo
priority: medium
tags: [enh, arch, code-todo]
---

# Candidates should run only in scratch spaces


## Plan

- Parent: [164830](z_archive/20261213164830-built-once-one-tool.md)
- Design: `the way-of-working design (not shipped yet)`, "Getting there", 5.4; questions go to wow/lead
- If it touches the same build scripts as 164847, it runs after it
- Closes only once wow/lead confirms its check has a result
- 2026-12-14 06:52+00:00: the human's words, 2026-12-14 06:51+00:00, to wow/lead, asked whether the switch ends once the four in progress are live and the trial pool works, the rest going to the backlog at normal priority ("that's like two days to migrate to a new way of working ... I'm amazed at how long that's taking"): "Y". Off immediate, to medium; no work until the backlog opens


## The change

- **Candidates run only in scratch spaces**
- **Check:** no candidate touches the human's own install or data
- **An experiment:** tried small, kept or stepped back; deletes the old rules it replaces, in this item


## The human's words

- 2026-12-13 12:18+00:00, to wow/lead, starting the move: "So yeah okay let's do it. I'm in your hands"
- 2026-12-13 16:45+00:00, to wow/lead: "don't do any coding, I just want to do the swap over to the new ways of working ... coding that is required for [the] swap is fine, but don't do any backlog"
- 2026-12-13 16:47+00:00, to wow/lead, asked to send steps 4 to 7 now, at `immediate`, side by side where they don't touch the same code: "Y"
