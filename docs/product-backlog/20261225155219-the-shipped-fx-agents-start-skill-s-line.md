---
created: 2026-12-16 07:13:21+00:00
status: doing
priority: medium
tags: [imp, code-todo]
---

# The shipped fx-agents-start skill's line 208 gives a stale start role (ways-of-working part)

- **This item:** the part of arch item 071323 whose files moved to fx-agentic-wow
- **How it was split** (005139 list): line 67 is in misk's kept part; lines 155 and 211 (130-242) and the coordinator file moved
- **The original text follows unchanged;** the harness part stays in arch

From 061703's design (coord-design, 2026-12-16 07:10+00:00): the shipped `fx-agents-start` skill (misk) still has a stale line 208, following on from 162040 (done), which fixed its tier table.

## Plan

- Analyse: read `fx-agents-start` SKILL.md lines 67, 150 and 208 against 061703's start roles (analysis reviewers start as `analysis-reviewer`).
- Fix the stale line in misk's skill source; it ships with misk's next release.
- 2026-12-16 07:31+00:00: analysis done (8e775a991), moved by hand: analyst could not start
- 2026-12-16 07:35+00:00: arch/bli-071323-analysis-reviewer: sent back (36e25c4b4): skill is misk's not scki's; stale role text beyond 208-210 (67, 176-178, 224-230); 071322 overlap missing
- 2026-12-16 07:38+00:00: arch/bli-071323-analyst: fixing review findings
- 2026-12-16 07:39+00:00: arch/bli-071323-analyst: analysis round 2: review findings F1-F6 fixed
- 2026-12-16 07:51+00:00: analysis passed re-review (96864b290); misk skill; tags imp arch misk. Designer to carry: D1 :155 whipcracker retired; D2 :206/:211 role with no folder is refused (researcher :218); D3 :151-152 name vs role for code reviewers; D4 row :222 engineer vs coding. Misk change after 061703 and 071322; coordinator :187 goes after 061703 merges
- 2026-12-16 07:52+00:00: Designer also: skill line 67's end says a transient agent is almost never coding, but every per-item engineer runs coding (061703 design :65-66); the change list rewrites only the examples
- 2026-12-16 08:46+00:00: arch/bli-071323-designer: designing the fx-agents-start skill fixes
- 2026-12-16 08:55+00:00: design written: docs/designs/2026-12-16-071323-start-skill-stale-roles-design.md (no decisions for the human); not yet reviewed
- 2026-12-16 08:47+00:00: arch/bli-071323-designer: design written, no decisions for the human
- 2026-12-16 23:35+00:00: forced: arch/bli-071323-design-reviewer: forced start past full code todo (281/4), per the human 07:33 'follow the limits, get them through'; cogency review
- 2026-12-16 23:37+00:00: arch/bli-071323-design-reviewer: cogency review: fixes asked, 6 findings (skill :206/:211 no-folder roles are refused; publisher standing; :188, :157; line 76; line 67 text) docs/reviews/2026-12-17-071323-design-cogency-review.md
- 2026-12-16 23:37+00:00: arch/bli-071323-design-reviewer: cogency review of the design, findings in docs/reviews/2026-12-17-071323-design-cogency-review.md; review: fixes asked
- 2026-12-16 23:50+00:00: arch/bli-071323-designer: fixing cogency review findings
- 2026-12-16 23:51+00:00: arch/bli-071323-designer: cogency review's six findings fixed
- 2026-12-16 23:54+00:00: arch/bli-071323-design-reviewer: re-review (design review and cogency) of 77d30192c
- 2026-12-16 23:55+00:00: arch/bli-071323-design-reviewer: re-review passed (design and cogency) at 77d30192c; 2 edits for the engineer in docs/reviews/2026-12-17-071323-design-cogency-review.md; misk after 061703 and 071322
- 2026-12-16 23:55+00:00: arch/bli-071323-design-reviewer: design review and cogency re-review of 77d30192c, findings in docs/reviews/2026-12-17-071323-design-cogency-review.md (engineer: line 213 researcher tier); review: passed
- 2026-12-17 05:06+00:00: coord-design 13:08: 032504's design will take in this item's misk edits (arch review A1, docs/reviews/2026-12-17-032504-arch-review.md). Do not start it; coord-code closes it as covered once 032504's misk child merges. If the human says no to 032504, it goes ahead as designed.
- Child (arch): [175737](20261217175737-the-shipped-fx-agents-start.md)
- Child (misk): [175738](20261217175738-the-shipped-fx-agents-start.md)

## The change

- The shipped skill gives the same start roles as the coordinator instructions.

## The human's words

- None yet. Priority medium: the human left it out.

- Split: the harness part is arch item 071323
