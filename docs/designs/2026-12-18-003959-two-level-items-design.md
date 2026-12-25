# Items, their tasks, and clusters of items

- **Author:** `arch/bli-003959-designer`
- **Fallback contact:** `arch/tech-lead`, if the author is unresponsive
- **Don't edit this design yourself:** ask the author, or the fallback contact, by macromail
- **Backlog item:** [003959](../product-backlog/20261218003959-two-level-items.md)
- **Analysis:** [2026-12-18-003959-two-level-items.md](../analyses/2026-12-18-003959-two-level-items.md), with its [review](../reviews/2026-12-18-003959-analysis-review.md)
- **Earlier reviews:** [design review](../reviews/2026-12-18-003959-design-review.md) and [arch review](../reviews/2026-12-18-003959-arch-review.md) of the first version, at `cc204b357`
- **Checked against:** arch `main` at 10f86916e, wow `main` at 9c7f6f5 (2026-12-18)


## Overview

- **The human's model** (2026-12-18 02:06+00:00, in the item's Plan):
  - an **item** has value on its own
  - a **task** has no value alone: it is part of one item, done with that item's other tasks
  - a **cluster** groups items, related or not, that make sense to code, test and build together
- **Already built:** a parent and its children, tagged `parent-<ID>`, are both tasks and clusters today, with nothing to tell them apart
  - a child filed by `queues split` (one repo's part) is a task
  - the move's steps (124356 to 124358, 164829 to 164832) are clusters: each of their children has value of its own
- **What changes:**
  - **one new tag, `cluster`,** on a cluster's head
  - every other parent is an item, and its children are its tasks
  - **the count:** `queues measures` counts each item released once, never a task or a cluster
    - today it counts each child and leaves every parent out (`queue_measures.py:138-142`)
  - **the board:** a parent is drawn once, as its group's head, and left out of the column count
    - its mark says `tasks:` or `items:`
  - **two guards:** `split` refuses a cluster, and a cluster's repo tags never hold it open
  - **the words:** wow-design and arch's docs say item, task and cluster
    - "to-dos" is an agent's own list
- **What stays:** the `parent-<ID>` tag, the code's names, and how a parent moves
  - an item with tasks and a cluster each sit at their least advanced child's stage and close with their last child, as today
  - a cluster's item may itself have tasks: cluster, then item, then tasks
- **Size:** 3 repos, no compiled build
  - arch: `backlog.py`, `queue_measures.py`, `queues.py`, their tests, `backlog-queues.md`, `role-reference.md`, `arch-coordinating/SKILL.md`, and the `cluster` tag on 7 items
  - misk: the same code, its tests, its README and `fx-agents-start/SKILL.md`
  - wow: about 12 lines of `docs/wow-design.md`, by `wow/wow-lead`
- **Tags:**
  - `by-hand` stays: arch merges before misk
  - `crossing` stays: it changes wow's way of working and misk's tools


## Decisions for the human

- **None open:** his 10:06 answer settles the model, so nothing here waits for him
- **Taken with no question** (strong, and they follow from his words):
  - **mark the cluster, not the task:** one tag on 7 heads, against a `task` tag on more than 500 children
    - `split` stays as it is in both copies, and no migration has to guess which children `split` filed
    - the cluster is the concept he named, so the tag names it
  - **a cluster is no release:** its items are, each once
  - **"task" and "cluster" are the words** in the docs and on the board
    - the stored `parent-<ID>` tag and the code keep "parent" and "child"
  - **the past weeks are recounted** under the new rule from the cached history (`measures-baseline.json`), so a before-and-after comparison stays like with like
  - **review test and regression still run per task**
  - **no cluster scheduling:** building a cluster's items together stays his 2026-12-11 idea (wow-design `:587`)
    - this design only names clusters and counts them right


## Detail for the engineers


### Which parents are clusters

- **The 7 heads to tag `cluster`:** 124356, 124357, 124358, 164829, 164830, 164831, 164832 (all closed)
  - each child of theirs states an outcome of its own (e.g. 164844, "Every stage should have a limit on its items in progress")
- **Every other parent is an item with tasks,** hand-filed children included:
  - 073538's 091521 and 072443 ("part of 073538")
  - 074754's 084957 and 085236
  - 083017's 133725 and 133726
  - 121627's 050152 and 050153 (both open)
  - 164848's 064538
- **How:** `pbl-tools tags --id ID --add cluster` from `docs/product-backlog`, one per head, by arch's engineer as its first step
  - the tag is unranked, like `parent-<ID>`, so `order_tags` and misk's `_backlog.py:100` copy are untouched
  - the old measure and board ignore it, so it can land before either merge
- **Filing a cluster from now on:** tag its head `cluster` and each item `parent-<ID>`
- **A part with value alone** is never a task


### wow: `docs/wow-design.md` (by `wow/wow-lead`)

- **Who edits:** arch's engineer mails these lines to `wow/wow-lead`, which owns the file, as its first step, with the item's id (015909's precedent)
- **"Items", `:59-65`:**
  - `:60` becomes `- It is the smallest valuable unit: no part of it has value on its own`
  - `:61-62` become:
    - `- An item may have tasks: parts with no value alone, each part of that one item`
    - `- Today an item has a task per repo it touches`
    - `- Items may form a cluster: items, related or not, that make sense to code, test and build together`
    - `- Each item in a cluster keeps its own value`
    - `- Tasks share their item's priority, and are released in dependency order`
    - `- An item with tasks, and a cluster, have no stage of their own: each sits at its least advanced part's stage, and closes with its last`
  - `:65` becomes `- To-dos are the working agent's own list, never items or tasks`
  - a new line: `- Value is counted per item: the measures count each item released once, never its tasks or its cluster`
  - `:63-64` and `:66-68` stay
- **`:244`** becomes `- Each step is a cluster, and its items are the smallest valuable units`
- **"5. Work items", `:580-587`,** stays as his words, with a line under `:587`:
  - `- **2026-12-18 (003959):** "task" now means a part of one item with no value alone, and to-dos are an agent's own list`
  - `- **2026-12-18 (003959):** a cluster is a parent tagged \`cluster\``
- **"Decisions":** a dated entry for his 10:06 answer, quoting the Plan line
- **Unchanged:** principle 7 (`:21`) and the Analyse "done when" (`:88`): "the smallest valuable unit" now means an item, exactly, so the role files that copy `:88` stay too
- **Checks of the move:** add to 164844's and 164829's rows that the released figures are counted per item from 003959, so compare weeks within the new table


### arch: `docs/backlog.py`

- **`CLUSTER: Tag = "cluster"`,** beside `BY_HAND`: the tag's one home
- **Not ranked** in `order_tags`: it sorts with `parent-<ID>` in the rest


### arch: `docs/queue_measures.py`

- **Imports `backlog`** for `backlog.CLUSTER`, as misk's copy already imports `_backlog`
- **`Life`** gains two fields:
  - `task: bool`: its parent is not a cluster
  - `split: datetime | None`: for an item with tasks, when it was split, else `None`
- **`Flow.from_sources`:**
  - `clusters`: the ids ever tagged `cluster` in any change
  - each child's parent comes from its `parent-<ID>` tag, as today's `parents` set does
  - leaves out a cluster's own life, as today's parents are left out
  - keeps every other life, tasks included, setting `task` and `split`
  - `split` is the item's own step to `split` in the moves log (`queues.py:2128`), or, before the log began, its first task's first step
  - the docstring's last line becomes: "An item is released once: its tasks are no release of their own, and a cluster is none"
- **`Life.backs`** skips steps from `split` on
  - after the split, an item's moves only follow its least advanced task, so counting them would count a task's send-back twice
- **`weeks`:**
  - `out` (released, latency, spread) takes only lives that are not tasks
  - send-backs and questions count every kept life, tasks included
  - an item's own questions now count too: today an item with tasks is dropped whole
- **The shared-id caveat stays:** items are matched by the 6-digit id, as today


### arch: tests, `docs/test_queue_measures.py`

- **Replace** `test_a_parent_is_no_release_of_its_own` with `test_an_item_with_tasks_is_one_release`:
  - an item, two tasks closed at hours 2 and 3, the item closed at hour 3
  - released is 1
  - its latency runs from the item's own first move to hour 3
- **New:**
  - `test_a_clusters_items_each_release`: with a head tagged `cluster` and two items closed, released is 2, and the head is no life
  - `test_a_cluster_item_with_tasks_is_one_release`: with a cluster, an item and two tasks, released is 1
  - `test_a_tasks_send_back_counts_once`: with a task sent back after the split and its item following it back, the week shows 1 send-back
  - `test_an_items_send_back_before_its_split_counts`: a design send-back on the item before the split shows as 1
  - `test_an_items_question_counts`: `needs-human` on an item before its split shows as 1 question


### arch: `docs/queues.py`

- **`split`** refuses a head tagged `cluster`: "a cluster holds items, not tasks: file each item with `queues.py new`"
- **`unfiled_repos`** returns nothing for a cluster: its repo tags say where its items are, never work still to file
  - so a cluster closes with its last item, as an item closes with its last task
- **The board:**
  - **column count** (`Board.from_snapshot`, `:2593`): leave out entries with `parts`, as `_state_summary` (`:2570`) and `show` (`:1189`) already do
  - **chips** (`Board._chips`, `:2621`): skip an entry that heads a group in the same list, since it is drawn as that group's head
    - an item whose tasks are all elsewhere is still drawn on its own
  - **panel mark** (`Entry.from_item`, `:2405`): `parent: ...` becomes `tasks: ...`, or `items: ...` for a cluster
- **Tests** (`docs/test_queues.py`):
  - `:1824` expects `tasks: 000041 code todo, ...`
  - new: a cluster's mark reads `items: ...`
  - new: a cell with an item and its two tasks counts 2 and draws the item's chip once
  - new: `split` refuses a cluster
  - new: a cluster whose head has a repo tag none of its items has closes with its last item


### arch: docs

- **`docs/backlog-queues.md`:**
  - `:19` becomes `- **An item in several repos:** one item through design, then a task per repo from code (a child item, tagged parent-<ID>)`
  - a line after it: `- **A cluster:** items grouped to code, test and build together, its head tagged cluster and its items parent-<ID>`
  - `:55` becomes two bullets:
    - `- **released** is an item closed as done, counted once (dropped items, tasks and clusters are left out)`
    - `- **questions** is the number of times needs-human was set`
- **`role-reference.md`:**
  - `:42` and "An item in several repos" (`:188-200`): "task" for "child", and "item" for "parent", keeping command and tag names
  - add two lines, linking to wow-design "Items":
    - "Split into tasks only parts with no value alone: a part with value alone is its own item"
    - "Items that make sense to code, test and build together may form a cluster, its head tagged `cluster`"
- **`arch-coordinating/SKILL.md` `:334` and `:343`:** "task" for "child", as above (arch review finding 3)


### misk: its copy of the queue scripts

- **After arch's part merges:** coord-code runs `queues split 003959 misk`
- **`_backlog.py`** takes `CLUSTER` by the copier's `resync`
- **Hand-merge** the measure and `queues.py` changes into `local-reported-scripts/_queue_measures.py` and `_queues.py`, keeping misk's own lines (`write_nofollow`)
  - `resync` skips both, since they are hand-kept
- **Copy the tests** into `tests/queue_code/test_queue_measures.py` and `test_queues.py` (`:1813`), then `mark` each file
- **`local-reported-scripts/README.md`:** a line for 003959 naming the arch commits hand-merged, as 094844 and 145821 have (design review finding 5)
- **`skills/fx-agents-start/SKILL.md:154`:** "task" for "child" (arch review finding 3)
- **No name crosses** between the merges: until misk's copy has them, the installed tools ignore the `cluster` tag, so `stage-move` keeps working


### Steps and their order

- **1. arch, split first** (`queues split 003959 arch`, since the item is `by-hand`):
  - the engineer mails `wow/wow-lead` the wow-design lines
  - tags the 7 cluster heads
  - then makes the code, tests and docs changes above
  - the code reviewer checks that wow `main` has the lines before passing
- **2. misk,** split once step 1 has merged into arch `main`
- **Rollout runs itself:**
  - the installed `queues` tool runs misk's copy, so the new count and board show once misk's part is installed (arch review finding 2)
  - then the board redraws `measures.txt` at the next move, by the new rule, from the cached history
  - nothing else to migrate: the 7 tags are step 1's


### Layering and philosophy

- **Layering:** every change is in the queue scripts and the docs, which the toolbox runs
  - no harness, wire or app reads the count or the mark
- **Philosophy:** it revises the parent mechanism rather than adding one
  - one tag names a concept the human already has, and the `parent-<ID>` tag keeps one job: which group a child is in
  - no guard removed, no config file or setting added
