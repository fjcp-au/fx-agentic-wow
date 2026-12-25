---
created: 2026-12-24 03:54:52+00:00
status: todo
priority: top
tags: [imp, arch, app-neither, analyse-todo]
---

# A threshold or priority change runs a whole housekeeping pass, so each takes minutes


## Plan

- 2026-12-24 03:54+00:00: the human (2026-12-24 14:53 and 14:54): 'Why does this take so insanely long to set the thresholds?' and 'set the damn thresholds without doing all the other crap. Then maybe run one housekeeping pass if you really want to.' What happens: every queue-controls entrance and queues priority call also runs the retire and archive housekeeping: it checks every leftover item worktree ('needs the coordinator: only deletions' for 20 of them); it tries to archive the closed items ('kept: ... still has an agent or a worktree'); it waits on the board's own pass ('a pass is running'); and it prints 'N items look behind'. The effect: setting 16 thresholds or 17 priorities takes many minutes. Calls made side by side queue behind each other on the lock. The human stopped it twice today. Wanted: a control or priority change does only that change and returns at once. Housekeeping runs on its own schedule, or by an explicit command. Suggested priority: top. The human asked for it in strong terms; priority is his call (Flow Lead will ask him). Source: wow/flow-lead mail 20261224035434.
- 2026-12-24 03:57+00:00: Dropped on Flow Lead's word (2026-12-24 14:57): the human said 'just comment it out of the script right now without raising a backlog item'. Closed, not deleted: the file stays in git history.
- 2026-12-24 04:01+00:00: Reopened on the human's word (2026-12-24 15:00): 'file items for everything please'; the earlier drop was a one-time thing. Suggested priority: top, from the original note; the human sets the priority.
- 2026-12-24 04:04+00:00: top on the human's word 15:02; onto the board
