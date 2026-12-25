---
created: 2026-12-25 02:21:35+00:00
status: todo
priority: none
tags: [bug, wow, app-neither]
---

# backlog loader crashes with FileNotFoundError when an item file moves mid-read


## Plan

- 2026-12-25 02:21+00:00: Suggested priority: low. ItemCache.load in the fx-agentic-wow package's backlog.py (line 374) raised FileNotFoundError: an item file (20261225122600-...) disappeared between the directory listing and the read, probably moved by another agent. Any queues.py command can fail this way, which wakes the agents whose checks run it; a rerun a second later was clean. Fix: skip a file that disappears mid-load. Found by arch/test-reviewer-3.
