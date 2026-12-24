# Our micro SDLC: the backlog's stage queues

- **Covers:** the stages an item goes through, who handles each, and where the human checks; a short overview
- **Leaves to others:**
  - the rules: [role reference, "Stage queues"](../board/skills/arch-coordinating/role-reference.md) and the [arch-coordinating skill](../board/skills/arch-coordinating/SKILL.md) ("The stages, and the usual next one", "Comms by stage")
  - the first design, [designs/2026-12-06-stage-queues-design.md](designs/2026-12-06-stage-queues-design.md): superseded where this page differs


## The stages

- **Why (inferred):** one queue per stage so every open item is in exactly one place, as ways-of-working sets out
- **Measure (proposed):** no open item without a stage tag, and none in two queues

- **A queue per stage, every open item in exactly one:** analyse, review analysis, design, review design, review arch (only items marked `crossing`), code, review code, build test, test, review test, human review (switched off for now), regression, build release, publish, install, switch over
- **Review test** ([094735](product-backlog/z_archive/20261206094735-review-test-stage.md)): the repo's reviewer checks the test results before anything is published
- **Human review** ([031430](product-backlog/z_archive/20261217031430-human-review-stage.md)): the human's own review stage, last in Make, switched off for now
- **Each queue has `todo`, `doing` and `done`:** an item moves on its own, back or skipping where that makes sense, never past a start that would be refused, and never past a closed stage before publish
- **Priority orders each queue:** `immediate` heads every one, and ties go by size, then age (see [ways-of-working.md](ways-of-working.md), "Order and pace")
- **An item in several repos:** one parent through design, then a child per repo from code
- **The human's names for the levels** (2026-12-06 18:33+08:00):
  - **macro stage:** analysis, design, coding & testing, releasing
  - **micro stage:** each stage above, analyse to switch over
  - **nano stage:** to do, doing, done
- **The macro stages:**
  - analysis: analyse, review analysis
  - design: design, review design
  - coding & testing: code, review code, build test, test, review test, human review
  - releasing: build release, publish, install, switch over
  - the chart draws a thick line between them, and labels each with its name alone, with no counts (175812)


## The entrances

- **Why:** the human's dated lines below (2026-12-06 17:39+08:00)
- **Measure (proposed):** no entrance differs from `queues.toml`, and an agent never changes one

The human, 2026-12-06 17:39+08:00: kept in `docs/queues/queues.toml`, and his alone to change.

The usual settings; `queues.toml` has the live ones.

| Stages                     | Open for           |
| -------------------------- | ------------------ |
| analyse to review design   | `medium` and above |
| code                       | `high` and above   |
| review code to switch over | fully open         |

- **Below the entrance,** an item waits in the stage's `todo`
- **No limits** on `doing` at present
- **The real time in each stage** (105957): `queues.py waits ID` prints, per stage, the todo, doing and done time from the item's moves, and its real work: the first and last commit carrying the item's id (in every repo under the repos folder, as no map from an item's repo tag to a folder exists; a commit touching only `docs/product-backlog/` or `docs/queues/` is bookkeeping and is skipped) and its held build slots, placed in the stage the item stood in; `waits` alone is still the table of waits
- **The build queue,** beside the stages, limits builds and test runs alone (`queues.py show build-queue`; `show build-test` is the build test stage)
- **Every move is logged and redrawn** (124401): each moving command of `queues.py` (`move`, `start`, `pass`, `fail`, `claim`, `push`, `close`, `drop`, `split`) appends who, when, from and to to `moves.jsonl`, then redraws the board and the chart; `stage-move` and any other caller of those writes redraws too
- **A closed or dropped item refuses `split` and every move** (094900): it carries no stage tag, and the board shows none
  - to reopen one, set its status (`pbl-tools status --id ID --set doing`), then move it
- **The flow's measures** (124403): `queues.py measures` prints, by week, items released, per hour, median and 90th percentile latency (time held on the human or paused left out), spread of daily releases, send-backs and the human's questions per release
  - **released** is closed as done (dropped items and parents are left out); **questions** is the number of times `needs-human` was set
  - a week shows `-` for a figure it has no data for (e.g. latency before stage tags began)
  - the weeks before `moves.jsonl` began come from the item files' git history, kept in `docs/queues/measures-baseline.json`, with the commit it was read at, so a redraw reads only the commits since (015328)
  - the board shows the same table, redone when a move is logged and at least every ten minutes (`measures.txt`)
- **Experiments and the dial** (164901): [experiments.md](logs/experiments.md)
- **Build test is a stage** (230826, renamed from build in 235155), between review code and test: an item waits there for a slot, so `build-test-todo` takes the waiting mark
- **Regression is a stage** (054812), between human review and build release
  - it ships closed: items gather at `regression-todo` until the human opens its threshold
  - it runs as one batch: `queues.py batch regression start` takes every admitted item, `pass` ends the run and clears `run-fix`
  - a `run-fix` item joins a run under way
  - held items are never taken into a run
  - a small item goes to it straight from test
  - `coord-release` owns it, and `fail` is refused: a failure is a new bug
- **Build release is a stage** (235155), between regression and publish
  - the publisher runs the ship skill's gate and pack steps there under a hand claim
  - `coord-release` owns it, and a failed release build goes back to code
  - the stage is off (`active = false` in `queues.toml`) until the publisher's role file and the ship skill carry the steps
  - until then, items pass straight on to publish
  - build test, test and build release share the build queue's limit
  - publish does not, as it only publishes and updates the tap


## Where the human comes in

- **Why:**
  - The human, 2026-12-13 (124405): the gates retire, each stage's "Done when" does their job
- **Measure (proposed):** his questions per item released fall, and no item waits on him to move on (wow-design, step 2)

- **`done` means waiting on the human:** every other finished item moves straight on to the next stage's `todo`
- **No gates** (124405): each stage's "Done when" does what the gate agents did; an item at a `done` moves on
- **The human's words:** each item quotes him verbatim, so reviewers can check the work against what he said
- **An item already understood** skips analysis: a clear one goes straight on; a job for him or a talk with him goes to `review-analysis-done`, flagged `needs-human`
- **Switch over:** FXMacroscope waits for his relaunch, and FXIsoscope for his yes to the phone install; the command-line programs switch over at install


## Who handles each stage

- **Why:** the human's dated lines below (2026-12-06 18:03+08:00)
- **Measure (proposed):** no stage's items are mis-tagged or unmoved because two coordinators handled them

The human, 2026-12-06 18:03+08:00: a coordinator by stage (named comms agents until 111340).

- **`arch/coord-analysis`:** analyse, review analysis
- **`arch/coord-design`:** design, review design
- **`arch/coord-code`:** code, review code, build test, test, review test, human review
- **`arch/coord-macs`,** while it runs: `arch/coord-code`'s stages, for macs items only
- **`arch/coord-release`:** build release, publish, install, switch over
- **The hand-over is the move:** an item moved into another coordinator's stages becomes that coordinator's; it finds the item in its queue, with no mail (114029)


## Where to see it

- **The chart page,** [backlog-queues.html](queues/backlog-queues.html): the chart below, inline, scaled to fill the window; click a chunk of a bar for its items (175816)
- **The chart,** [backlog-queues.svg](queues/backlog-queues.svg) and its PNG are the agents' copies: two charts, one above the other: active items above, paused and waiting items (cross-hatched) below ([175509](product-backlog/z_archive/20261217175509-board-chart-split-held-items.md)); how many items each queue holds; on the upper chart each column shows its entrance and limit in words above it, and the lower chart shows neither (175812, [234958](product-backlog/z_archive/20261206234958-chart-entrance-words.md))
  - on the upper chart the doing column also draws a bar at its limit, so a free place shows as space under it ([052047](product-backlog/z_archive/20261217052047-chart-limit-bar-on-doing.md))
- **Each chart also has a PNG beside it** ([065612](product-backlog/z_archive/20261207065612-queues-chart-png.md)): `queues.py` renders it with `image-tools convert`, so an agent can look at the chart with `read-binary`; without `image-tools` only the SVG is drawn
- **The build chart,** [build-queue.svg](queues/build-queue.svg) ([124712](product-backlog/z_archive/20261206124712-build-queue-chart.md)): the build slots, the running builds, and the waiting ones in grant order, with the limit in force and the Mac's heat
  - drawn by `build_chart.py` from `build_state.py`, the one reader of `builds.json` and `build-queue.toml`; `queues.py build-chart` redraws it alone
  - every redraw writes it; the watcher also redraws it when `build-queue.toml` changes, and when the heat changes (checked every minute)
  - its [design](designs/z_archive/2026-12-06-124712-build-chart-design.md) says what each mark means
- **The build-queue rule numbers** (heavy-claim pass, hand-claim lapse, immediate-claim yield) in the docs match misk's `build-queue.py`: `tests/test_build_queue_rules.py` fails when one differs, or when a doc's build-queue section holds a time figure no rule owns ([034407](product-backlog/z_archive/20261217034407-build-queue-docs-agree.md))
- **Build release runs no tests** (164849): the suite runs in test
  - `queues.py tested ID COMMIT TREE` is run by the tester on a pass, with the full 40-character commit and tree (182504); it records the commit and tree that passed test, in `queues/tested.jsonl`
  - `queues.py release-check ID COMMIT TREE` is run by build release before it tags, with the full 40-character ids (a short id is refused and sends nothing back): another tree than the last recorded sends the item back to build-test-todo, and exits with an error
  - the release build itself stays in build release, under its claim
- **The board,** [backlog-board.html](queues/backlog-board.html): each item in progress, in its stage's column
- **A JSON snapshot behind both** ([102340](product-backlog/z_archive/20261206102340-queues-json-snapshot.md)): [backlog-queues.json](queues/backlog-queues.json)
  - it holds each stage's items by state, their priority, and why a held one is held: waiting on the human, paused, below the gate, waiting for a build, waiting for a test run, building
  - only an item at a build stage (code, review-code, build-test, test, review-test, build-release) takes the building and waiting marks ([224624](product-backlog/z_archive/20261206224624-chart-builds-on-finished-items.md))
  - it also flags an item in the wrong column: held in a to do, held in a doing, or done and not waiting on the human; `queues.py check` says where to move it
  - `queues.py` writes it first on every redraw; the chart and the board draw from it alone
  - agents read it, or `uv run scripts/queues.py snapshot` for a summary, so they see what the human sees


## An item's settings

- **Why:** the human's dated lines below (2026-11-29)
- **Measure (proposed):** an item file has no field beyond priority and status

The human, 2026-11-29: priority and status are the only fields, and everything else is a tag.

- **A paused item rests in its own stage's to do** (053123): `queues pause ID` sets the tag and moves an item out of a doing in one step; the sweep moves one paused by hand; a paused item is refused a start unless forced
- **A waiting item rests in to do too** (030636)
  - `queues wait-on ID TARGET` adds `waits-on-<TARGET>`
  - fill and `ready()` skip it, as a paused one, until TARGET is installed (`install-done` or later), closed or dropped
  - the sweep then clears the mark and writes a Plan line, which tells the build engineer to move the pin to the release before building (113414)
  - `wait-on ID --clear [TARGET]` lifts it by hand
  - a waiting item is drawn in the upper chart, never as held (113414; the human, 2026-12-18 13:33+08:00)
- **A by-hand item at a free place** (175813, 113414): fill starts nothing for it, and mails coord-code every 50 minutes while a place is free, one mail per pass listing every item due; the idle count leaves it out, and `queues next` marks it; see [the design](designs/z_archive/2026-12-17-175813-fill-keeps-place-for-by-hand-design.md)
- **A change fills the board** (050335): a change made through `stage-move`, `queue-controls` or the `queues` tool runs one fill pass at once; see [the design](designs/z_archive/2026-12-17-050335-fill-on-every-change-design.md)

| Setting  | Answers                               | Values                                                | Kept as |
| -------- | ------------------------------------- | ----------------------------------------------------- | ------- |
| Priority | how important?                        | `immediate`, `top`, `high`, `medium`, `low`, `none`   | field   |
| Status   | how far along?                        | `todo`; `doing`; `done`; `dropped`                    | field   |
| Stage    | where is it up to?                    | `<stem>-todo`, `-doing` or `-done`, one per open item | tag     |
| Pause    | held where it is?                     | `pause`                                               | tag     |
| Needs    | waiting on the human?                     | `needs-human`                                         | tag     |
| Waits on | held until another item is installed? | `waits-on-<ID>`                                       | tag     |
| Kind     | what sort of work?                    | `bug`, `enh`, `imp`, `job`, plus `ux`, `ui`           | tags    |
| Repos    | which programs?                       | the macromail codes, or `all`                         | tags    |
