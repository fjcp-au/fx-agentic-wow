---
created: 2026-12-16 06:17:02+00:00
status: doing
priority: medium
tags: [imp, crossing, code-todo]
---

# isos release-ipa and publish-iphone book no slot themselves (ways-of-working part)

- **This item:** the part of arch item 061702 whose files moved to fx-agentic-wow
- **How it was split** (005139 list): isos scripts are a harness repo; the doc lines moved
- **The original text follows unchanged;** the harness part stays in arch

From 055005's review (coord-analysis, 2026-12-16 06:11+00:00): the isos scripts `release-ipa` and `publish-iphone` run builds but book no build-queue slot themselves. Today only the agent's own slot booking covers them, so a run without one goes unseen by the build queue.

## Plan

- Analyse: confirm which isos scripts build, and how `xcode-test` books its slot (`build-queue run`, or claim with the script's pid).
- The fix is `build-queue` text in those isos scripts. An isos script change needs the human's approval at the sandbox prompt.
- 2026-12-16 06:18+00:00: arch/bli-061702-analyst: analysis started
- 2026-12-16 06:20+00:00: arch/bli-061702-analyst: analysis written, crossing; Y/N for the human on the isos script change
- 2026-12-16 06:24+00:00: arch/bli-061702-analysis-reviewer: send-back: run minutes wrong, -E -s and helper edge cases missing, install path wrong, 053323/055008 overlap not analysed; see docs/reviews/2026-12-16-061702-analysis-review.md
- 2026-12-16 06:25+00:00: The change section should read: re-run the scripts under build-queue run (as xcode-test does), not book a slot with their own pid. See the analysis.
- 2026-12-16 06:25+00:00: arch/bli-061702-analyst: fixing review findings
- 2026-12-16 06:26+00:00: arch/bli-061702-analyst: analysis revised after review findings 1 to 14
- 2026-12-16 06:28+00:00: Analysis passed review (6d5a3ec47). Nits for the designer: line 76 joins the publish-iphone bullet and the Front matter bullet; publish-iphone's tailnet_host() check (publish-iphone.py:43) should run before the wait for a slot.
- 2026-12-16 06:34+00:00: 2026-12-16 06:32+00:00: the human Y (ask-human): release-ipa and publish-iphone book their own slot through build-queue run, with new item and priority arguments
- 2026-12-16 06:36+00:00: arch/bli-061702-designer: design written, docs/designs/2026-12-16-061702-isos-release-scripts-own-slot-design.md; author's cogency and layering pass done; Decision 1 (isos script change, default yes); stage-move start refused (review-design todo at its limit)
- 2026-12-16 06:43+00:00: arch/bli-061702-design-reviewer: send-back: the human's 14:32 yes asked again; late-slot refusal needs the hand-claim way out; name the follow-up for the copied queue code; see docs/reviews/2026-12-16-061702-design-review.md; review: fixes asked
- 2026-12-16 07:00+00:00: arch/bli-061702-designer: design revised after review: the human's 14:32 yes recorded, no decision left; late-slot refusal names the hand-claim way out; helper is its own _queued_run.py, follow-up for xcode-test named; nits fixed; item's The change section updated
- 2026-12-16 07:01+00:00: arch/bli-061702-designer: arch/bli-061702-designer: fixing design review findings
- 2026-12-16 07:18+00:00: arch/bli-061702-design-reviewer: re-review of 5ddecd374: findings 1 to 3 and nits fixed; see docs/reviews/2026-12-16-061702-design-review.md; review: passed
- 2026-12-16 07:25+00:00: arch/bli-061702-arch-reviewer: arch review: fixes asked; a missing priority must leave the item's own to misk; from_argv ignores other flags; docs/reviews/2026-12-16-061702-arch-review.md
- 2026-12-16 07:42+00:00: arch/bli-061702-designer: revising after the arch review
- 2026-12-16 07:52+00:00: arch/bli-061702-design-reviewer: re-review of b7c3315e8 after the arch review: findings 1 and 2 and the nit fixed; one nit for the engineer (allow_abbrev=False); see docs/reviews/2026-12-16-061702-design-review.md; review: passed
- 2026-12-16 07:54+00:00: design re-review passed; arch fixes hold, no second arch review
- Child (arch): [175731](20261217175731-isos-release-ipa-and-publish.md)
- Child (isos): [175732](20261217175732-isos-release-ipa-and-publish.md)

## The change

- `release-ipa` and `publish-iphone` re-run themselves inside `build-queue run` with a heavy slot, as `xcode-test` does, through a shared helper `_queued_run.py`; both take `item` and `priority` (design: docs/designs/2026-12-16-061702-isos-release-scripts-own-slot-design.md).

## The human's words

- 2026-12-16 06:32+00:00 (ask-human): Y to release-ipa and publish-iphone booking their own slot through build-queue run, with new item and priority arguments.
- Priority medium: the human left it out.

- Split: the harness part is arch item 061702
