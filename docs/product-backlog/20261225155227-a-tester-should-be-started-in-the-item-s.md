---
created: 2026-12-18 16:58:38+00:00
status: doing
priority: medium
tags: [enh, crossing, code-todo, app-neither]
---

# A tester should be started in the item's own repo, as code, review code and build test are (ways-of-working part)

- **This item:** the part of arch item 165838 whose files moved to fx-agentic-wow
- **How it was split** (005139 list): arch `.microspace/config.toml` sandbox lines stay; the fill code, tester role and skill move (arch's tests of the moved queue code went with it (ruling 1))
- **The original text follows unchanged;** the harness part stays in arch

## Plan

- 2026-12-18 16:58+00:00: Found by the 165213 analysis review: the tester runs in arch, so it needs approval to run a repo's reported test script (queue_fill.py:76-79 starts code, review code and build test in the item's repo, not test). Start the tester in the repo, so its own swift-test or xcode-test is a tool. Changes arch fill and misk's installed copy (crossing). See docs/analyses/z_archive/165213-cross-repo-test-scripts.md and docs/reviews/2026-12-19-165213-analysis-review.md. Suggested priority: medium, because 165213's wrappers cover the stall until then.
- 2026-12-22 01:52+00:00: the human answer (flow-lead) 12:47: Y to docs/analyses/2026-12-22-no-priority-review.md
- 2026-12-22 01:55+00:00: the human Y 12:47 to docs/analyses/2026-12-22-no-priority-review.md
- 2026-12-23 14:50+00:00: analysis written: docs/analyses/165838-tester-in-item-repo.md (test to "repo" and REPO_STAGES; move tester role to macrospace roles; misk copy; tests)
- 2026-12-23 14:41+00:00: arch/coord-analysis: board start never landed; analysis already written
- 2026-12-23 14:44+00:00: arch/bli-165838-analyst: Analysis: docs/analyses/165838-tester-in-item-repo.md
- 2026-12-23 15:21+00:00: arch/bli-165838-analysis-reviewer: analysis review started
- 2026-12-23 15:24+00:00: arch/bli-165838-analysis-reviewer: send back: several-repo/by-hand change unstated, repo-test and role lines 15/41 uncovered, docs missing, test claim wrong; docs/reviews/2026-12-24-165838-analysis-review.md
- 2026-12-23 15:41+00:00: started by the board: arch/bli-165838-analyst was there already
- 2026-12-23 16:16+00:00: arch/bli-165838-analyst: Analysis fixed after review: docs/analyses/165838-tester-in-item-repo.md
- 2026-12-23 16:35+00:00: started by the board: arch/bli-165838-analysis-reviewer was there already
- 2026-12-23 16:44+00:00: fill: nobody on it: bli-165838-analysis-reviewer has had no session for 8 minutes
- 2026-12-23 17:28+00:00: analysis re-review passed (docs/reviews/2026-12-24-165838-analysis-review.md)
- 2026-12-23 17:36+00:00: arch/bli-165838-designer: design written: docs/designs/2026-12-24-165838-tester-in-item-repo-design.md (test joins the repo stages; tester role to macrospace roles; doer fallback; misk copy; split at code, misk child by-hand, wait-on at code; author's cogency pass done)
- 2026-12-23 17:37+00:00: arch/bli-165838-designer: board's design-doing move never landed (moves.jsonl ends at design-todo 04:28); design already written
- 2026-12-23 17:39+00:00: arch/bli-165838-designer: design: docs/designs/2026-12-24-165838-tester-in-item-repo-design.md; no question for the human; split at code, misk child by-hand, set wait-on at code
- 2026-12-23 18:38+00:00: arch/bli-165838-design-reviewer: design review: fixes asked (tester must pass checkout=engineer's worktree; doer_home with no sole repo); docs/reviews/2026-12-24-165838-design-review.md; review: fixes asked
- 2026-12-23 18:42+00:00: arch/bli-165838-designer: fixing the design review's two findings (test checkout argument, doer_home with no sole repo)
- 2026-12-23 18:45+00:00: arch/bli-165838-designer: both review findings fixed: role names root/worktree per test script; doer_home gives arch with no sole repo, tested
- 2026-12-23 19:00+00:00: started by the board: arch/bli-165838-design-reviewer was there already
- 2026-12-23 19:03+00:00: arch/bli-165838-design-reviewer: design re-review passed (93a5c42a6); docs/reviews/2026-12-24-165838-design-review.md; review: passed
- 2026-12-23 19:06+00:00: arch/bli-165838-arch-reviewer: architecture review started
- 2026-12-23 19:10+00:00: arch/bli-165838-arch-reviewer: for the arch engineer (arch review findings 1 and 2, no new round): keep the repo-test line in the tester role, scoped to a tester whose home is arch with a macs or isos item, until misk's copy is installed; and the 'neither script' line says a Rust repo's tester runs cargo nextest from inside the worktree, never release-gate (it tests the repo root). docs/reviews/2026-12-24-165838-arch-review.md
- 2026-12-23 19:10+00:00: arch/bli-165838-arch-reviewer: arch review passed; two small findings as Plan lines for the engineer; docs/reviews/2026-12-24-165838-arch-review.md
- Child (arch): [191312](20261223191312-a-tester-should-be-started.md)
- Child (misk): [191313](20261223191313-a-tester-should-be-started.md)

- Split: the harness part is arch item 165838
