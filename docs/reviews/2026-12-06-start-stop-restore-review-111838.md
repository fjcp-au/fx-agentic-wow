# Review of the start, stop and restore design, for 111838

- **Reviewer:** `arch/designer-3`, 2026-12-06 09:56+00:00
- **Design:** [2026-12-04-agent-start-stop-restore-design.md](../z_archive/2026-12-04-agent-start-stop-restore-design.md), sha ab884b9d2557, by `arch/designer-2`
- **Item:** [111838](../product-backlog/20261204111838-held-terminology-rollout.md), the Held terminology throughout the system
- **Checked against:** [design-philosophy.md](../design-philosophy.md), [layering-principles.md](../layering-principles.md), the item's text, and the Plans of 101150 and 123420
- **Verdict:** fixes asked: this design isn't a design for 111838


## Design review

- **What the design is:** the design for 101150 (the human's start lifts an AI's stop) and 123420 (reopening restores every agent)
  - it passed both reviews on 2026-12-04, and both items shipped and closed on 2026-12-05 (maha 1.194.0, macs 1.266.0)
- **Why it is tied to 111838:** the human grouped them on 2026-12-04 14:58+00:00 as "the Held discussion"
  - and 101150's Plan says its warning "uses today's terms, and follows 111838 (Held) once that's talked through"


### Findings

- **F1: nothing in it answers 111838:**
  - 111838 asks whether, and how, to roll out Held everywhere: the tools, the buttons and menus, the wire's `stopped` and `agent_ending: stopped`, the docs and skills
  - the design never says "Held"; it uses "stop" throughout
  - **Fix:** 111838 needs its own design, after the human's talk-through (it is flagged to talk through first); this one can't be stretched to cover it
- **F2: this design adds names that a Held design must cover:** a short list for that design's author
  - the warning's words: "stopped it at 08:11. Starting it lifts that stop."
  - the wire field `lift_stop` on `restart-agent`, `unpause` and `start`
  - the note to the stopper: "lifting your stop of 00:11 UTC"
  - mitp's `docs/agent-stop.md`, "Lifted by"
  - the Edge case "its row reads Stopped either way", which Held renames


## Cogency review

- **Branches:** Content and Comprehension (technical design); Convincing doesn't apply, as its decisions were made and shipped
- **Reader:** an engineer or designer working on 111838
- **First check (bullets, short sentences):** passes
- **Content, Complete:** fails for 111838 (F1)
- **Content, Correct:** stale in two places
  - "the now wave 2 plan": waves ended on 2026-12-06
  - the Steps read as still to do, though every one shipped
  - **Fix:** a status line under the header saying it shipped, and in which versions; leave the rest as the record
- **Comprehension:** clear and well ordered for its own items; nothing needs changing there
