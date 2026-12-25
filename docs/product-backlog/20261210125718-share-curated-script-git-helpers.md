---
created: 2026-12-10 12:57:18+00:00
status: doing
priority: medium
tags: [imp, misk, code-todo]
---

# Share the git helpers of the curated scripts instead of copying them


## The human's words

- 2026-12-10 12:57+00:00: "Tidying the shared Git helpers, medium priority"


## The change

- **Keep the curated scripts' shared git helpers in one place,** instead of a copy in each script (misk's `safe-scripts/`, `reported-scripts/` and `unsafe-scripts/`)
- A tidy-up, not a language move: the scripts stay Python
- **Source:** the 124704 analysis, "Keep shared script helpers in one place" ([analysis](../analyses/z_archive/124704-rust-swift-or-python.md))


## Notes

- 2026-12-10 12:57+00:00: filed by leadarch from 124704's proposals, medium on the human's word


## Plan

- 2026-12-11 03:53+00:00: arch/bli-125718-analyst: analysis started
- 2026-12-11 03:54+00:00: arch/bli-125718-analyst: analysis written: docs/analyses/125718-share-curated-script-git-helpers.md; recommend option B, medium
- 2026-12-11 03:57+00:00: gate: passed to code; option B with the review's correction: move _git_env, _admin_dir and _enter (an exact copy) into _git.py and import them in git-in-worktree.py; git-rebase.py's one-line git wrapper may go; publish-release.py and local-reported-scripts/ stay as they are. The three scripts' tests run in a build slot before release. The changed curated scripts install with the human's approval at his next restart. Side note for the human: publish-release.py runs git without stripping the caller's GIT_* variables (outside this item; a candidate item). Analyst recommends medium, same as now
- 2026-12-11 03:57+00:00: gate: passed; misk; install waits on the human's approval of the script change
