---
created: 2026-12-22 07:36:09+00:00
status: doing
priority: medium
tags: [imp, arch, code-todo, app-neither]
---

# The review-test wake check wakes arch test reviewers for items they can't claim


## Plan

- 2026-12-22 07:36+00:00: Filed for arch/coord-code (2026-12-22 07:36+00:00). What happens: review-test-wake-check counts every item in review-test-todo, but stage-move next review-test-doing claims only items tagged arch alone. Today it woke test-reviewer-2 five times for misk, isos and miha items (015749, 145024, 020830 twice, 051143); each wake cost a model call and claimed nothing. Fix wanted: the check counts only the items next could claim, with the same filter. Suggested priority: medium, because each wasted wake is a model call. Related, not a duplicate: 20261221225911 (the test reviewer sits idle).
- 2026-12-23 14:58+00:00: analysed by arch/bli-073609-analyst: [analysis](../analyses/073609-review-test-wake-check-claimable.md). Already fixed by 225911 (check counts every item on purpose; the prompt now uses `stage-move ID start`); the five wakes used the old `next` prompt. Recommend close. Leftover: test-reviewer-3's first reminder still says `next`.
- 2026-12-23 14:51+00:00: arch/bli-073609-analyst: board's move to doing is missing; starting analysis
- 2026-12-23 14:53+00:00: arch/bli-073609-analyst: analysis done: already fixed by 225911; recommend close; see docs/analyses/073609-review-test-wake-check-claimable.md
- 2026-12-23 15:25+00:00: arch/bli-073609-analysis-reviewer: Reviewing the analysis (recommends closing as fixed by 225911)
- 2026-12-23 15:28+00:00: arch/bli-073609-analysis-reviewer: Analysis passes: already fixed by 225911 (verified on main ab448efef); close, plus leftovers in docs/reviews/2026-12-24-073609-analysis-review.md
- 2026-12-23 16:39+00:00: arch/bli-073609-designer: design done: [design](../designs/2026-12-24-033900-review-test-wake-check-description-design.md). No behavior change (225911 already fixed it); only the tool description and its test line change. Dropped misk tag.
- 2026-12-23 16:39+00:00: arch/bli-073609-designer: Board's move to doing is missing; starting so pass can follow (design already written)
- 2026-12-23 16:42+00:00: arch/bli-073609-designer: Design done: no behavior change (225911 fixed it); only the tool description and its test line change
- 2026-12-23 17:19+00:00: arch/bli-073609-design-reviewer: design reviewed, findings in [review](../reviews/2026-12-24-073609-design-review.md); review: fixes asked
- 2026-12-23 17:19+00:00: arch/bli-073609-design-reviewer: Design review: fixes asked (install step: owner, command, the human's approval, every agent's tool list changes); see docs/reviews/2026-12-24-073609-design-review.md
- 2026-12-23 17:21+00:00: arch/bli-073609-designer: Fixing design review findings F1-F5
- 2026-12-23 17:23+00:00: arch/bli-073609-designer: Design revised for review findings F1-F5
- 2026-12-23 17:27+00:00: started by the board: arch/bli-073609-design-reviewer was there already
- 2026-12-23 17:29+00:00: arch/bli-073609-design-reviewer: re-review: F1, F2, F4, F5 fixed; F6 (coord-code can't change another agent's reminder), F7 (install has no trigger once the item closes) block; see docs/reviews/2026-12-24-073609-design-review.md; review: fixes asked
- 2026-12-23 17:29+00:00: arch/bli-073609-design-reviewer: Re-review: fixes asked: F6 coord-code can't change test-reviewer-3's reminder; F7 install has no trigger once the item closes; see docs/reviews/2026-12-24-073609-design-review.md
- 2026-12-23 17:38+00:00: started by the board: arch/bli-073609-designer was there already
- 2026-12-23 17:46+00:00: arch/bli-073609-designer: design revised again (F6-F8): install is job item 174546; reminder owner is test-reviewer-3
- 2026-12-23 17:46+00:00: arch/bli-073609-designer: Design revised for re-review F6-F8
- 2026-12-23 19:44+00:00: started by the board: arch/bli-073609-design-reviewer was there already
- 2026-12-23 19:45+00:00: arch/bli-073609-design-reviewer: second re-review: F6-F8 fixed at a61009d24; see docs/reviews/2026-12-24-073609-design-review.md; review: passed
- 2026-12-23 19:45+00:00: arch/bli-073609-design-reviewer: Design review passed (second re-review, a61009d24): F6-F8 fixed; install is job 174546
- 2026-12-24 03:12+00:00: Suggested priority: low, because it costs tokens and blocks nothing. review-test-wake-check (every 2 minutes) wakes arch test reviewers for macs-only items (202904 at 11:49, 020349 at 14:11). stage-move next review-test-doing then says nothing to claim, so each wake is wasted. It should count only what next would claim for that reviewer's repo tag. Source: arch/test-reviewer-3. Its next output also lists 20 arch engineer worktrees with only deletions (a cut-off removal), which keep their items from archiving; check that in the same item.
- 2026-12-24 03:12+00:00: Correction: a note meant for a new item (20261224031236, same subject) was added here by mistake. Nothing else changed on this item. Possible duplicate: see 031236.
