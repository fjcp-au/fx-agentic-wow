---
created: 2026-12-14 12:55:56+00:00
status: todo
priority: medium
tags: [imp, arch, code-todo]
---

# Small items should go through review test like every other item


## Plan

- Found by 121847's engineer ("Left for the human")
- **Seen:** `docs/queues.py` line 524: "a small item skips review test (135628)"
- **Against:** the wow design's step 3, and the human, 2026-12-11 15:05+00:00: "merge into main only after review test passes"; `git-merge-ff` already refuses an item that hasn't passed review test, so a small item that skips it can't merge
- **Docs to change with it:** the `arch-coordinating` skill's "Small items", and `role-reference.md` lines 155 to 159


## The change

- **Review test for all:** a small item goes through review test like every other item; `queues.py` stops skipping it
- **Docs:** the skill's "Small items" and `role-reference.md` say the same
- **Done when:** a small item leaving test goes to review-test, and the docs match


## The human's words

- 2026-12-14 12:48+00:00, via wow/lead, "y" to "Should small items go through review test like every other item? (Y/N)", and file it at normal priority
