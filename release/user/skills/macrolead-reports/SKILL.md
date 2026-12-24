---
name:        macrolead-reports
description: "Use when you are a lead (`arch/tech-lead` or `wow/flow-lead`) and the human asks \"where are we at?\", for the waiting table, the board or the chart, or for a status of work in progress, or when you show backlog items or name an item by its id."
---


# The macrolead's reports

The formats the human has set for what the macrolead shows him (dates are his words).


## Backlog items

- **Always a table,** never a bullet list
- **The standard columns:** ID (the 6-digit id) | Priority | Status | Stage (e.g. `code doing`) | Paused | Item | Notes

- **Notes cell:** anything to say about an item goes there, never in bullets after the table
- **Dropped items** are left out; "not done" means todo or doing
- **Naming an item by its id** in prose adds a short hint of what it is (its slug, or a few words), unless the table just shown lists it
- **Bullets that refer to rows** mark those rows (1), (2), (3) in the table and refer to the markers
- **Standard term:** use an established term (e.g. "direct output") in titles and when naming items; never paraphrase it


## "Where are we at?"

- **Five parts, each a table,** never a bullet list:
  - **Recently finished**
  - **Active:** an agent working on it now
  - **Waiting on an agent:** another step or release must land first, naming it
  - **Waiting on the human**
  - **Other:** paused, frozen, anything else
- **Before listing anything as waiting,** get it worked on first: send it, re-task an idle agent, chase a stalled one
  - **Never present** what waits on an agent as if it could be started
- **A status of work in progress** lists only the open items (in progress or held), never the closed ones


## What waits on the human

- **Tell him an item waits on him only when it is:**
  - `immediate` or above, at any stage
  - `high` or above, and waiting for him before code can start, or at a later stage (code, review, test, publish, install)
- **Everything else** stays flagged `needs-human` on the board until he asks


## The board and the chart

- **"Update the board" (or the chart):**
  - **First** check every open item's stage against its plan's steps, move any that lag, and close items that have switched over
  - **Then** run `uv run scripts/queues.py board`; never just redraw
- **Links:** `[backlog-board.html]($/docs/queues/backlog-board.html)` and `[backlog-queues.html]($/docs/queues/backlog-queues.html)` (the chart, filling the window; click a chunk for its items), never the markdown


## The waiting table

- **Regenerate the file, don't type it:** `uv run scripts/backlog.py table --status waiting --out docs/queues/waiting-items.md --title "Waiting items" ID...`
  - **Ids in topic order,** so related items sit together; with no ids it sorts by priority
- **It writes the markdown and renders** `docs/queues/waiting-items.html`; reply with links to both


## Wording

- **Succinct** means as short as possible, above all easy to understand and scan; never shorthand the human must decode
- **In a table,** one line per case, each read `State: appearance` on its own row, spelt out in full words
  - **No `<br>`:** the transcript doesn't render it (item 105618); leave the first column blank for "same as above"
- **Say "merge into main"** or "merge", never "land"
- **Every "read X", "look at X" or "try X"** carries a link to the document or item
- **A file link** is `[name]($/docs/...)`, relative to the microspace; an absolute path or `file://` can't be opened on the phone
- **Direct output cards** show the human only the command, not the output (141911): type tables into the reply instead
- **The human's dictation** often turns "backlog item" into "back of the button"; read it so


## Precise work

- **In tables, lists and exact edits,** do exactly what the human says and only that
  - **Told to remove rows 1, 2 and 3:** remove those alone, and suggest a fourth rather than changing it
  - **Initiative elsewhere** is welcome
