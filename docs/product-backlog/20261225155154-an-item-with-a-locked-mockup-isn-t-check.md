---
created: 2026-12-23 03:53:41+00:00
status: doing
priority: high
tags: [imp, code-todo, wow, app-both]
---

# An item with a locked mockup isn't checked against it: add a side-by-side screenshot comparison to its test stage (ways-of-working part)

- **This item:** the part of arch item 035341 whose files moved to fx-agentic-wow
- **How it was split** (005139 list): stage rules and roles moved; macs scene tool stays
- **The original text follows, less the macs bullet;** the harness part stays in arch

## The human's words

- 2026-12-23 02:04+00:00 (via Flow Lead), on 113518's transcript: "a very close look at what shipped versus the designs"
- 2026-12-23 02:05+00:00: "pretty poor implementation of the visuals ... compared to the very nice design mock-up"


## What's wrong

- 113518 shipped as macs v1.324.3 without matching its locked mockup: cursor, failed-call tint, colours, outlines and spacing
- No stage compared the built app with the mockup: see [020349's analysis](../analyses/z_archive/2026-12-23-020349-analysis.md), "Why nothing caught it"


## The change

- **Test stage:** any item whose design names a locked mockup gets screenshots of the running app beside each mockup section, which the test reviewer judges section by section
- **Design:** the design lists the mockup values it relies on (colours, sizes, spacing, cursor), so code review and tests have something to check
- **No pass without a look:** "not checked on screen" is a test fail, never a note for the human
- **No carry-over:** the human's "no review" for a mockup doesn't carry over to building it
- **arch:** stage rules, and the design and test-reviewer roles

Suggested priority: high, because the next item built from a mockup would repeat it.


## Plan

- 2026-12-23 03:53+00:00: filed by tech-lead from 020349's analyst (arch/bli-020349-analyst)
- 2026-12-23 15:24+00:00: priority high (no-priority review, the human 01:37): the human found 113518's visuals poor against its locked mockup; the next mockup item would repeat it
- 2026-12-23 16:05+00:00: analysis written: [035341 analysis](../analyses/2026-12-24-035341-analysis.md); arch roles first, macs scene tool as a later item after 020349 merges; not crossing
- 2026-12-23 15:55+00:00: arch/bli-035341-analyst: board's move did not land; starting analysis already written
- 2026-12-23 15:56+00:00: arch/bli-035341-analyst: analysis written: arch roles first, macs scene tool later; not crossing
- 2026-12-23 16:37+00:00: arch/bli-035341-analysis-reviewer: fail: small-item path skips the check; no home for "no carry-over"; wow-design is wow's (add wow tag). See docs/reviews/2026-12-24-035341-analysis-review.md
- 2026-12-23 17:06+00:00: started by the board: arch/bli-035341-analyst was there already
- 2026-12-23 17:07+00:00: arch/bli-035341-analyst: review findings fixed: small-item rule, no-carry-over home, wow tag, branches, interim tool, app-both
- 2026-12-23 17:54+00:00: started by the board: arch/bli-035341-analysis-reviewer was there already
- 2026-12-23 18:17+00:00: fill: nobody on it: bli-035341-analysis-reviewer has had no session for 22 minutes
- 2026-12-23 18:20+00:00: started by the board: arch/bli-035341-analysis-reviewer was there already
- 2026-12-23 18:21+00:00: arch/bli-035341-analysis-reviewer: re-review pass: six findings fixed; design to set the mockup trigger from the item, not its own design. See docs/reviews/2026-12-24-035341-analysis-review.md
- 2026-12-23 18:25+00:00: arch/bli-035341-designer: design started
- 2026-12-23 18:25+00:00: design written: docs/designs/2026-12-24-035341-locked-mockup-check-design.md
- 2026-12-23 18:25+00:00: arch/bli-035341-designer: design written, cogency pass done
- 2026-12-23 18:32+00:00: arch/bli-035341-design-reviewer: fail: engineer, code-reviewer and design-reviewer duties have no home; shot paths differ from 020349; mockup crop, tag list home, macs item filer. See docs/reviews/2026-12-24-035341-design-review.md; review: fixes asked
- 2026-12-23 18:32+00:00: arch/bli-035341-design-reviewer: review-design fail: 7 findings (2 blocking: engineer/code-reviewer and design-reviewer rules have no home); see docs/reviews/2026-12-24-035341-design-review.md
- 2026-12-23 18:35+00:00: started by the board: arch/bli-035341-design-reviewer
- 2026-12-23 18:50+00:00: designer: review findings 1-7 fixed in the design, see docs/reviews/2026-12-24-035341-design-review.md
- 2026-12-23 18:51+00:00: arch/bli-035341-designer: review findings 1-7 fixed
- 2026-12-23 18:52+00:00: arch/bli-035341-design-reviewer: re-review pass: findings 1-7 fixed in d0c84c21b. See docs/reviews/2026-12-24-035341-design-review.md; review: passed
- 2026-12-23 18:53+00:00: arch/bli-035341-design-reviewer: re-review of d0c84c21b
- 2026-12-23 18:53+00:00: arch/bli-035341-design-reviewer: design re-review passed: findings 1-7 fixed in d0c84c21b; not crossing; no Y/N for the human

- Split: the harness part is arch item 035341
