---
created: 2026-12-22 00:54:16+00:00
status: doing
priority: high
tags: [imp, code-todo, app-neither]
---

# Slugs and titles say the state we want to get to, not the problem or the cause (ways-of-working part)

- **This item:** the part of arch item 005416 whose files moved to fx-agentic-wow
- **How it was split** (005139 list): roles, skill and queue code moved; arch `.microspace/AGENTS.md`, the rename script and arch docs stayed
- **The original text follows unchanged;** the harness part stays in arch

## Plan

- 2026-12-22 00:54+00:00: the human decided this way-of-working change at 11:53, 2026-12-22 (relayed by wow/flow-lead; recorded in fx-agents-wow docs/wow-design.md, Items and Decisions). The human's words: "We should in general focus on what is the outcome we want, and then succinctly describe that outcome." "We're saying the state we want to get to. Backlog chart fills window sounds like the state we're at, which is not correct." "Only use names like that if they're names that you and I have discussed and agreed." Rule: a slug and a title say the state we want to get to, as an instruction, in a few words (backlog-chart-fill-window is wrong; get-tmp-sweep-working and same-clock-code-in-every-repo are right). Never the problem (wall-instant-copies-drift) or the cause (immediate-only-thresholds). Slugs are written on purpose, never the title's first words cut off. Repo codes and shorthand like tmp are fine. Never a term the human hasn't agreed to; use a program's own name (fx-macroharness). Each part of a bigger item gets its own slug naming that part. Scope: (1) the rule text in role-reference.md, Backlog filing and stage queue rules, plus the analyst's and filer's instructions; the analysis reviewer treats a breaking slug or title as a finding. (2) The filing tool takes a slug given on purpose, not one made from the title. (3) Rename only groups of open items sharing one slug: the move-the-queues-class-s siblings (041921, 043217, 045352, 050942, 052125, 052907, 053702) and the environment-variables-a-suite-prefix children; every other item keeps its name; update links to renamed files. Priority none: the human's to set.
- 2026-12-22 01:52+00:00: the human answer (flow-lead) 12:47: Y to docs/analyses/2026-12-22-no-priority-review.md
- 2026-12-22 08:06+00:00: started by the board: arch/bli-005416-analyst
- 2026-12-22 08:15+00:00: analysis: docs/analyses/005416-slugs-and-titles-say-the-state-we-want.md. Finding: the seven move-the-queues siblings are all dropped (recommend leave); the environment-variables children are open; the path-forms group (112402 to 112406, 064425) also shares one slug (recommend rename too). The tool already has --slug; make it required and give split children their own.
- 2026-12-22 08:07+00:00: arch/bli-005416-analyst: analysis written; two open questions (dropped siblings, path-forms group)
- 2026-12-22 08:09+00:00: started by the board: arch/bli-005416-analysis-reviewer was there already
- 2026-12-22 08:10+00:00: arch/bli-005416-analysis-reviewer: sent back: the human's yes renames every group of open items sharing a slug (71 today), not just the two examples; see docs/reviews/2026-12-22-005416-slugs-and-titles-analysis-review.md
- 2026-12-22 08:11+00:00: started by the board: arch/bli-005416-analyst was there already
- 2026-12-22 08:12+00:00: arch/bli-005416-analyst: analysis revised after review: renames cover every shared-slug group of open items
- 2026-12-22 08:13+00:00: started by the board: arch/bli-005416-analysis-reviewer was there already
- 2026-12-22 08:14+00:00: for the designer: re-review, full read (Changes rewritten): passed with small findings a-c in docs/reviews/2026-12-22-005416-slugs-and-titles-analysis-review.md (source time 11:53 not 12:47; the board pause is Flow Lead's; renaming items whose branch merged); fix them in the design
- 2026-12-22 08:14+00:00: arch/bli-005416-analysis-reviewer: re-review passes: every earlier finding closed; small findings a-c left for the designer (see review file)
- 2026-12-22 08:16+00:00: Designer notes from the analysis review: the source time is 11:53, not 12:47; pausing the board is Flow Lead's call; say whether an item whose branch has merged still gets renamed.
- 2026-12-22 09:47+00:00: arch/bli-005416-designer: designing
- 2026-12-22 09:49+00:00: arch/bli-005416-designer: design: docs/designs/2026-12-22-005416-slugs-and-titles-design.md (2 decisions with defaults; analysis findings a-c handled)
- 2026-12-22 09:50+00:00: arch/bli-005416-designer: design written and cogency-checked: docs/designs/2026-12-22-005416-slugs-and-titles-design.md
- 2026-12-22 09:53+00:00: started by the board: arch/bli-005416-design-reviewer was there already
- 2026-12-22 09:55+00:00: arch/bli-005416-design-reviewer: design review: sent back, findings 1-8 in docs/reviews/2026-12-22-005416-slugs-and-titles-design-review.md (misk copy is a second merge; take queues.lock, drop the pause; link scope; filing lines; duplicate slugs); review: fixes asked
- 2026-12-22 09:55+00:00: arch/bli-005416-design-reviewer: design review: fixes asked (8 findings), see docs/reviews/2026-12-22-005416-slugs-and-titles-design-review.md
- 2026-12-22 09:56+00:00: started by the board: arch/bli-005416-designer was there already
- 2026-12-22 10:28+00:00: arch/bli-005416-designer: design revised for review findings 1-8 (two merges; queue lock replaces the pause and decision 2; one child-slug form; scoped link rewrite)
- 2026-12-22 10:28+00:00: arch/bli-005416-designer: design revised after review findings 1-8 (f802971e8)
- 2026-12-22 10:29+00:00: arch/bli-005416-design-reviewer: design re-review of f802971e8
- 2026-12-22 10:30+00:00: arch/bli-005416-design-reviewer: design re-review of f802971e8: passed, findings 1-8 closed; small findings a-c for the engineer in docs/reviews/2026-12-22-005416-slugs-and-titles-design-review.md; decision 1 (titles too) is a default yes; review: passed
- 2026-12-22 10:30+00:00: arch/bli-005416-design-reviewer: design re-review passed (f802971e8); small findings a-c for the engineer in the review file; decision 1 is a default yes
- 2026-12-22 10:33+00:00: Decision 1 (titles are renamed too): default yes taken by coord-design; fits the human's rule that a title says the state we want; holds nothing.

- Split: the harness part is arch item 005416
