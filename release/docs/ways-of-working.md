# Ways of working: how arch's work flows

- **Covers:** the rules for how an item moves through the stages, stated once. Stalls are in [stalls.md](logs/stalls.md).
- **Leaves to others:** each role's own checklist (its role file), the build queue's slot rules (the `build-queue` skill), the regression run (the `arch-coordinating` skill).
- **Design:** [021117 design](designs/z_archive/2026-12-09-021117-kanban-scrum-ways-of-working-design.md).
- **The idea:** Kanban: stage queues, one flow per item, priority order, pull, limits. No sprints, estimates or sprint goal.
- **Other files link to a section here by name** and never repeat its rule.
- **A rule is deleted when its cause is fixed.**


## Rules, owners and where each is enforced

- **Why (inferred):**
  - a rule with no owner or no enforcement drifts, the file says "a rule is deleted when its cause is fixed"
- **Measure (proposed):** every row names an owner and a side, and no row outlives its cause

| Rule                                                                                  | Owner                    | Side                                    |
| ------------------------------------------------------------------------------------- | ------------------------ | --------------------------------------- |
| Every open item is in exactly one stage queue                                         | the stage's coordinator  | way of working                          |
| An agent moves its own item to `doing` and `done`                                     | the agent doing the work | `stage-move` refuses other moves        |
| An item moves on between stages by the coordinator, the `advance` switch or the sweep | the stage's coordinator  | `stage-move` refuses a move on          |
| Entrance and limit of a queue                                                         | The human                    | `queues.py` and `queues.toml`           |
| Build test, test and build release share the build queue's limit                      | `arch/coord-code`        | `build-queue`, `build-queue.toml`       |
| Priority is the human's; `immediate` heads every queue                                    | The human                    | way of working                          |
| Mail about an immediate item is never `low`                                           | the sender               | way of working                          |
| Pull: a free agent claims the top item of its stage                                   | the agent                | `stage-move` (`PULL_BY`), `queues.toml` |


## Stages

- **Why:**
  - The human, 2026-12-06 13:33+08:00: an item may move to any stage, back or skipping, nothing locks it, except past a start the queue would refuse (084707)
- **Measure (proposed):** every open item has exactly one stage tag (`queues.py check`)

- **The stages, in order:** analyse, review analysis, design, review design, review arch (only items marked `crossing`), code, review code, build test, test, review test, human review (switched off for now), regression, build release, publish, install, switch over.
  - **build test** is the build and its tests; **build release** is the ship skill's gate and pack steps, run by the publisher (235155).
- **An item has one stage tag:** `<stem>-todo`, `<stem>-doing` or `<stem>-done`.
- **`todo`:** waiting to start; it starts when it heads the queue and the queue's entrance lets it in.
- **`doing`:** an agent holds the item and is active on it.
- **`done`:** the stage is finished and the item has not moved on. A `done` that holds an item for the human carries `needs-human`.
- **Held:** `needs-human` holds an item where it is, and `pause` holds it in its stage's `todo`; neither counts toward a limit.
- **Paused rests in to do:** pausing an item in a `doing` moves it to its own stage's `todo`, so a paused item never holds a doing place.
- **Waiting on the human steps aside:** other items move past it, and it heads its queue again when the flag comes off; a question about it is asked again only if still needed.
- **Any order:** an item may go back or skip a stage, but not past a start the queue would refuse.
- **A review that asks for changes** sends the item back to the previous stage's `todo`.
- **Switch over** closes the item as it goes live, while advance on switch-over is on (off, it waits there); a fault the human finds in use becomes a new item.
- **An item with nothing left of its own** is closed by the coordinator, with a note on where each part went.


## Who moves an item

- **Why:** the human, 2026-12-06 22:14+08:00 (141722): an agent is not finished until it has moved its item's stage
- **Measure (proposed):** the sweep flags no item sitting in a `doing` or `done` its agent could have moved

- **The agent doing the work:** `stage-move`, with `start` and `pass`, and a send-back from a review, build test, test or build release.
- **The stage's coordinator:** `queues.py move`, on to the next stage, and every hold.
- **The other ways on:** the `advance` switch moves a `done` item on by itself, and the sweep sets a stage from facts.
- **tech-lead:** only to an item's first stage, and on the human's word.
- **Every role** moves its own item before it counts as finished: `stage-move start` on starting, `stage-move pass` with a one-line note.
- **Detail:** the `arch-coordinating` skill, "Every role moves its item's stage".


## Order and pace

- **Why:**
  - The human, 2026-12-06 23:21+08:00: push everything through, a pipeline never batched, priority orders every queue, and finish first
- **Measure (proposed):** items released per hour rise above the baseline, and no item sits idle in a `todo` or `done` an agent can move

- **Priority orders every queue:** the item's own, carried from queue to queue
  - within a priority, small items go before full ones (175655)
  - a full item that has waited over 24 hours at a stage's todo goes ahead of the small ones
  - then the older
- **One order:** every queue sorts the same way.
- **Finish first:** a worker free at two stages takes the later one.
- **A pipeline, never batched:** each item moves on its own; none waits for another; an item publishes as soon as it passes test.
- **Push everything through as fast as it can go:** never leave an item idle in a `todo` or a `done` an agent can move.
- **Fix everything known before a build.**
- **Pulling workers** pull as fast as they can too (150150).


## Pull

- **Why:** wow-design "Getting there", step 6 (the move the human started 2026-12-13 20:18+08:00, "let's do it", 164832): a free agent takes work itself, so no coordinator relays it
- **Measure (proposed):** per role, time in stage and tokens per item fall, and send-backs don't rise

- **Today:** `code-doing` and `review-code-doing` pull (`stage-move --item next`).
- **Next, one stage at a time:** test, then review test, then publish, then design and analyse.
- **Each stage needs two things:** `pull = true` in `docs/queues/queues.toml` and its entry in `PULL_BY` in `stage-move`; the second is the human's to approve.
- **Each waits a day without a stall** before the next.
- **No free agent:** the coordinator starts one.


## Limits

- **Why:**
  - The human, 2026-12-06 17:39+08:00: entrances and limits are his alone
  - wow-design "Getting there", step 4 (the move the human started 2026-12-13 20:18+08:00, "let's do it", 164832): every stage gets a limit
- **Measure (proposed):** items released per hour rise above the baseline, and faults found in use don't

- **Each stage's entrance and limit** live in `docs/queues/queues.toml`, set by the human.
- **`open-for`** is a priority and above, or `ubermax`, shown as closed; items below it wait in the stage's `todo`.
- **The limit on `doing`** is none, `0` (nothing starts), or N items.
  - It caps only the stage's own doing: its todo may pile up (the human, 2026-12-17 07:21+08:00, 232238).
- **A stage is on or off** (`queues.py active STAGE on|off`; `queue-controls` once misk's copy is installed); a section without `active` is on.
- **When a stage is off,** the items in its `todo` and `done` pass on at once to the next stage that is on, and an item that would reach it passes straight through; its `doing` items finish, then pass on.
- **A send-back** to an off stage goes on to the stage that one sends back to, and is refused where nothing is further back; `start` and `next` refuse at an off stage.
- **`switch-over` can't be switched off,** and `heavy` is not a stage.
- **No stage is switched off** until misk's scripts, with the same code, are installed (054810).
- **Build test, test and build release** share the build queue's limit; the slot rules are in the `build-queue` skill.


## The hourly check

- **Why:** the hourly-check section of the arch-coordinating skill and "Why 50, not 60" below give the human's dated words
- **Measure (proposed):**
  - a quiet check wakes no agent and costs no model call
  - no stall goes unflagged

- **Each coordinator** runs `queues.py check --quiet` on its own reminder, every 50 minutes; it wakes the agent only when it prints a line.
- **Why 50, not 60:** the wake-up then finds 10 minutes of prompt cache left (the human, 2026-12-10 19:23+08:00, 112326).
- **On a line,** act for your stages: start what may start, chase a `doing` without its agent or build claim, fix a wrong tag.
- **Every stage keeps moving:** each check starts the items at the head of each `todo` past the entrance, not only chases `doing`.
- **Steps and duties:** the `arch-coordinating` skill, "The hourly check".


## Small items and night mode

- **Why (inferred):**
  - The human, 2026-12-06 21:41+08:00 (135628): a small, clear, low-risk item takes a simpler path, night mode follows the same token concern as the hourly check
- **Measure (proposed):**
  - small items spend fewer stage-minutes than others
  - no overnight reminder runs more often than every 50 minutes

- **Small items, and items in several repos:** `role-reference.md`, "Switch over, small items, items in several repos".
- **Night mode:** no reminder that costs tokens runs more often than every 50 minutes; the rules for unattended runs are in the skill, "Overnight and other unattended runs".


## Stalls

- **Why:** wow-design "Getting there", step 1 (the move the human started 2026-12-13 20:18+08:00, "let's do it", 164832) ("Stalls nobody noticed")
- **Measure (proposed):** the human finds no stall the sweep missed

- **Stalls:** flagged by the sweep and logged in [stall-log.md](logs/stall-log.md); the rules are in [stalls.md](logs/stalls.md).
