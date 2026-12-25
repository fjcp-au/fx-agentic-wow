---
created: 2026-12-23 17:45:46+00:00
status: todo
priority: low
tags: [arch, job, app-neither]
---

# Install the review-test wake check's new description by hand

Copy `scripts/tools/review-test-wake-check/review-test-wake-check.py` (merged by 073609) to `~/.config/fx-agents/reported-scripts.local/` with one unsandboxed `cp`; the human approves the call.
It changes every agent's prompt, so do it only when every agent is paused or with the next user-level tool change.
Design: [073609](../designs/2026-12-24-033900-review-test-wake-check-description-design.md), "The install".
Suggested priority: low, because only the tool text is stale.
