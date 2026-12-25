---
created: 2026-12-25 12:10:50+00:00
status: todo
priority: medium
tags: [imp, docs]
---

# Clean the local times and names already public in older items and the board logs


## What's wrong

- The cleaning before the push of the moved backlog (e4f804d) covered only the files that push added or changed
- Files that were already public still carry local-time offsets (`+11:00`), for example:
  - items 050003, 050004, 050005 and 050006
  - `docs/queues/fill-passes.log` and `docs/queues/tested.jsonl`
- The public repo must say "the human" and give times in UTC


## The change

- Run arch's `sanitise.py` over every tracked file under `docs/`, not just the moved ones
- Leave alone what that cleaning left on purpose:
  - `fjcp-au/public` in `docs/release.md`
  - the data values on `docs/release.md:51`
  - the offset examples in the 061943 design
- Scan with the private list, and push only after the human's yes


## Plan

- 2026-12-25 12:10+00:00: filed by wow/lead on the human's word (priority medium), left over from the backlog cleaning
