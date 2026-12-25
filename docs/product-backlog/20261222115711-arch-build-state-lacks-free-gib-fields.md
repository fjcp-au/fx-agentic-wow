---
created: 2026-12-22 11:57:11+00:00
status: doing
priority: high
tags: [imp, arch, design-todo, app-neither, waits-on-114757]
---

# arch's build_state.py, queues.py disk_lines and queue_retire.py lack the misk 114757 changes; the sizes file lives in disk-biggest.json


## Plan

- 2026-12-22 11:57+00:00: Filed from arch/coord-code mail 115659. Misk's 114757 (commit 785aa5e) adds warn_free_gib and clear_free_gib to BuildControls in misk's _build_state.py, plus _level and from_path. That file is a byte copy of arch's scripts/build_state.py, so arch's needs the same change. Both keys are already in .macrospace/queues/build-queue.toml; a missing key stops the sweep. The coordinator doc line for 114755 (change 5 of 114757) is also still arch's. Suggested priority: top, because the two copies must stay byte-equal; the human sets it.
- 2026-12-22 11:59+00:00: Scope widened on arch/coord-code mail 115938: arch's scripts/queues.py sweep produces the low-disk warning agents see, and it still says 'run sweep-rust-caches'. Misk's 114757 changes disk_lines and adds _disk_advice.py (misk reviewer's finding), but that code never runs in production until arch's copy gets the same change. Covers arch's scripts/build_state.py fields, arch's scripts/queues.py disk_lines, and the coordinator doc line (114757 change 5).
- 2026-12-22 12:00+00:00: Scope widened again on arch/coord-code mail 115951: arch's scripts/queue_retire.py keeps the old engineer check, so the next resync from arch would drop misk's 114757 change. Change it the way misk's 114757 (785aa5e) did. Also, design 111323 says the sizes file lives at .macrospace/queues/disk-biggest.json, not retire-sweep.json; match that. Tags unchanged: arch, imp, app-neither (misk is involved in the change, not an item for misk).
- 2026-12-23 15:03+00:00: priority high (no-priority review, the human 01:37): arch and misk byte copies have drifted, so arch's production sweep gives stale disk advice and a resync would undo misk's 114757
- 2026-12-23 15:14+00:00: analysis: docs/analyses/115711-arch-copy-lacks-114757.md. Port the 114757 diff (not a file copy); the two toml keys are missing from build-queue.toml and need the human to add them first
- 2026-12-23 15:13+00:00: arch/bli-115711-analyst: starting analysis; the board's move to doing is not in the item's tags
- 2026-12-23 15:14+00:00: arch/bli-115711-analyst: analysis done: port the 114757 diff; the two toml keys are missing and the human must add them first
- 2026-12-23 15:43+00:00: arch/bli-115711-analysis-reviewer: analysis review started
- 2026-12-23 15:49+00:00: arch/bli-115711-analysis-reviewer: send back: installed build-queue set drops hand-added warn/clear keys until misk 114757 installs; fix order; see docs/reviews/2026-12-24-115711-analysis-review.md
- 2026-12-23 16:07+00:00: arch/bli-115711-analyst: fixing the analysis after the review send-back
- 2026-12-23 16:11+00:00: arch/bli-115711-analyst: analysis fixed: waits on 114757 (build-queue set drops the keys), Flow Lead asks the human, facts named
- 2026-12-23 17:36+00:00: started by the board: arch/bli-115711-analysis-reviewer was there already
- 2026-12-23 18:43+00:00: fill: nobody on it: bli-115711-analysis-reviewer has had no session for 66 minutes
- 2026-12-23 18:46+00:00: started by the board: arch/bli-115711-analysis-reviewer was there already
- 2026-12-23 18:53+00:00: fill: nobody on it: bli-115711-analysis-reviewer has had no session for 6 minutes
- 2026-12-23 18:55+00:00: analysis review pass (7b382deb6); waits on 114757 per the analysis
- 2026-12-23 18:58+00:00: started by the board: arch/bli-115711-analysis-reviewer-2
