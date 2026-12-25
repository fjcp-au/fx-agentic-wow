---
created: 2026-12-24 21:10:00+00:00
status: done
priority: immediate
tags: [release, wow]
---

# Cut 0.1.3 without wow-design.md (and its quotes) anywhere in the pushed history


## What

- Blocks 094500 (immediate). Only the minimum.
- `release/docs/wow-design.md` holds the human's quoted words; the design says he approves each quote before anything public carries it. Tech-lead (2026-12-25 04:59): cut 0.1.3 without it; keep it for a later release.
- Commit 6c4c452 (unpushed) adds that file and also the package-pointer fixes the tests need. Pushing main as it is would put the file in public history for good.
- Wanted: a branch `release-0.1.3` (from origin/main, v0.1.2) whose history never contains `release/docs/wow-design.md`, carrying all the work on main since v0.1.2 (pointer fixes, dreamer drop, 133152, 050001) with the pointers to wow-design.md removed or reworded to point at nothing, and a pointer test that passes.
- Main keeps 6c4c452 as it is, unpushed, for the later release.

## Test

- `git log --all --oneline -- release/docs/wow-design.md` on the branch shows nothing
- The pointer test and the rest of the suite pass on the branch
- `scripts/scan.py` passes on it


## Plan

- 2026-12-25 02:28+00:00: the human 2026-12-25 02:10+00:00: yes, wow/lead closes it (no regression run; 050007's history check run by wow/lead). Evidence: for every remote ref and tag (origin/main, v0.1.0 to v0.1.4), git log -- release/docs/wow-design.md shows 0 commits; only local-only 492f0b6 and f05ba14 touch it; 0.1.4 scan clean.
- 2026-12-25 10:29+00:00: flow-lead: closed on the human's yes (10:28 UTC)
