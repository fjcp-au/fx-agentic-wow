---
created: 2026-12-07 03:25:04+00:00
status: doing
priority: medium
tags: [imp, crossing, needs-human, review-arch-done]
---

# The draft roles table in agent-roles.md should be finished with the human and made the rule (ways-of-working part)

- **This item:** the part of arch item 032504 whose files moved to fx-agentic-wow
- **How it was split** (005139 list): the role docs moved; arch .microspace/AGENTS.md stays
- **The original text follows unchanged;** the harness part stays in arch

- **What:** the human and leadarch go through the draft roles table in [agent-roles.md](../agent-roles.md) row by row, until the human says it is the rule
- **Who:** the human and leadarch together; no other agent works on it
- **Paused:** it moves only when the human and leadarch work on it together
- **One AI per stage (the human, 2026-12-09 22:13):** a role for each stage, and no engineer role:
  - analyst, analysis reviewer, designer, design reviewer, coder, code reviewer, builder, tester, test reviewer, publisher, installer
  - publisher and installer stay two roles, not one releaser, because the queues often stop between publish and install
  - the coder never builds or runs tests: building happens only in the build stage
  - switch over has no role named yet


## Open questions

- **Switch over:** which role does it (the human named none on 12-09)
- **Writing code row (superseded by the coder of 12-09, for the human to confirm):** `<repo>/engineer` as the lead, which merges and releases, plus `<repo>/engineer-ID` per backlog item, renamed as it moves between items and keeping its worktree; renaming waits on 121341 (Approve for 5 Minutes shows as unanswered) and 051041 (approval click lost)
- **A multi-repo item's ID:** the repo code as a suffix, such as `114029-maha`, instead of a fresh child ID from `queues.py split`
- **Column name:** "Agent names" or "Agent name"
- **Title and opening bullet:** these still say "functions, roles, levels and models"
- **Note (2):** whether to keep or drop the researcher
- **Researcher's level:** "(every item, as needed)", "(as needed)", or no brackets
- **The analysis reviewer and gate rows:** whether "Architecture (every item)" stays
- **Coordinators:** whether `arch/coord-STAGE` is right, and whether its footnote is needed
- **The cross-reference section:** its note on the fx-agents-start design and code reviewer split is stale


## When the human says it is the rule

- update `.microspace/AGENTS.md`: the tiers, the standing agents table (adding `<repo>/designer` and `<repo>/tester`), and the routing
- mail the coordinators the new routing
- ask fx-microskills to update the fx-agents-start skill's roles table
- add a MEMORY.md entry


## The human's words

- 2026-12-07 03:24+00:00: "Can you make closing off this table a top [priority] item for you and me, but it's paused because we've got to work on it together."
- 2026-12-09 14:11+00:00, on moving builds out of coding: "So it literally is write code, review code, and keep cycling there until the review's like, yep, looks good to me and then o then and only then do we actually do a build and test?"
- 2026-12-09 14:13+00:00: "Doesn't make a lot of sense to have code reviewers send back stuff that's been test run. I think we just want the engineers to stop building. Maybe we like I say, maybe we do have a tester role. And maybe we actually don't have engineers anymore. Maybe we have coder review code. Maybe we even have a builder. Tester. So maybe it is one AI per stage. Analyst. Analysis reviewer, designer, design reviewer, coder, code reviewer, builder, tester, test reviewer, Potentially also a publisher installer. But probably we could actually call that a releaser, which does the publish and the install material. Although actually, no, because we often stop up so publisher, publisher and installer. Probably publisher and installer."


## Plan

- 2026-12-07 03:25+00:00: filed by leadarch at top, paused, at `review-analysis-done` (a talk with the human)
- 2026-12-09 14:14+00:00: leadarch: the human's one-AI-per-stage roles added (22:13), on his word
- 2026-12-09 14:15+00:00: the human keeps it top, paused, at review-analysis-done ("We'll come back to it tomorrow")
- 2026-12-17 04:30+00:00: about 04:2x UTC the human (via wow-lead, dictated): "Yes, but I would say analyze all the things we're currently operating to have always we can update the table accordingly. Note if it's everything that is currently in the table that is dropped, so don't drop it or it does anything dropped, move off to the side and note down hey this has been dropped. And then come to me with a completed proposal." Reading: unpaused; analyse the roles we actually run now and update the table to match; never delete a row no longer in use, move it to a side section marked dropped; then bring him one finished proposal, not a row-by-row session. Back to analyse-todo.
- 2026-12-17 04:32+00:00: arch/bli-032504-analyst: analysis started
- 2026-12-17 04:34+00:00: arch/bli-032504-analyst: analysis at docs/analyses/032504-close-off-agent-roles-table.md: proposed table, dropped section, one Y/N for the human
- 2026-12-17 04:35+00:00: arch/bli-032504-analysis-reviewer: analysis review started
- 2026-12-17 04:38+00:00: arch/bli-032504-analysis-reviewer: sent back: arch/watcher and arch/publisher don't run; decision not in the human's template; path after yes and crossing; see docs/reviews/2026-12-17-032504-analysis-review.md
- 2026-12-17 04:39+00:00: arch/bli-032504-analyst: fixing review findings
- 2026-12-17 04:40+00:00: arch/bli-032504-analyst: review findings fixed in the analysis
- 2026-12-17 04:40+00:00: arch/bli-032504-analysis-reviewer: re-review of the analysis fixes at b6432a935
- 2026-12-17 04:42+00:00: arch/bli-032504-analysis-reviewer: re-review: 14 of 16 fixed; next step (review arch is after review design), changed-rows list, item adoption step, macrorole names; see docs/reviews/2026-12-17-032504-analysis-review.md
- 2026-12-17 04:43+00:00: arch/bli-032504-analyst: fixing second review findings
- 2026-12-17 04:44+00:00: arch/bli-032504-analyst: second review fixes A to D done
- 2026-12-17 04:49+00:00: arch/bli-032504-analysis-reviewer: re-review of the analysis after fixes A to D (3a98e9ca0)
- 2026-12-17 04:50+00:00: arch/bli-032504-analysis-reviewer: re-review 2: A to D fixed, line references hold on main; passes to design; see docs/reviews/2026-12-17-032504-analysis-review.md
- 2026-12-17 04:51+00:00: started by the board: arch/bli-032504-designer
- 2026-12-17 04:54+00:00: arch/bli-032504-designer: design at docs/designs/2026-12-17-032504-agent-roles-table-design.md: the roles table, Not roles yet, Planned (watcher) and Dropped sections, the instruction edits in arch and misk, one Y/N for the human after review arch; it replaces this item's 'When the human says it is the rule' list
- 2026-12-17 04:54+00:00: arch/bli-032504-designer: design at docs/designs/2026-12-17-032504-agent-roles-table-design.md; one Y/N for the human after review arch
- 2026-12-17 04:55+00:00: arch/bli-032504-design-reviewer: design review started
- 2026-12-17 04:55+00:00: forced: the human 07:33: in doing while its agent works; coord-code did no work on it
- 2026-12-17 04:58+00:00: arch/bli-032504-design-reviewer: sent back: regression-runner stopped; no needs-human hold or arch/misk split for code; investigator is per bug item; misk keeps researcher; see docs/reviews/2026-12-17-032504-design-review.md
- 2026-12-17 04:58+00:00: arch/bli-032504-design-reviewer: design review of cdd17b7b0 at docs/reviews/2026-12-17-032504-design-review.md: B1-B4, D1-D2, N1-N6; crossing confirmed (arch, misk); review: fixes asked
- 2026-12-17 04:58+00:00: started by the board: arch/bli-032504-designer was there already
- 2026-12-17 05:00+00:00: Design revised for the design review (B1-B4, D1-D2, N1-N6): docs/designs/2026-12-17-032504-agent-roles-table-design.md. Hold for the human at review-arch-done, split into arch and misk at code.
- 2026-12-17 05:01+00:00: arch/bli-032504-designer: Design revised for the review (B1-B4, D1-D2, N1-N6), commit 028941755. Hold for the human at review-arch-done, split into arch and misk at code.
- 2026-12-17 05:01+00:00: arch/bli-032504-design-reviewer: re-review of design 028941755
- 2026-12-17 05:02+00:00: arch/bli-032504-design-reviewer: design re-review at 028941755 passes; engineer applies R1-R4 in docs/reviews/2026-12-17-032504-design-review.md; review: passed
- 2026-12-17 05:02+00:00: arch/bli-032504-design-reviewer: design re-review at 028941755 passes; engineer applies R1-R4 (docs/reviews/2026-12-17-032504-design-review.md)
- 2026-12-17 05:03+00:00: arch/bli-032504-arch-reviewer: arch review started
- 2026-12-17 05:03+00:00: Held for the human's yes: needs-human set while review-arch is doing, so a pass stops at review-arch-done
- 2026-12-17 05:05+00:00: arch/bli-032504-arch-reviewer: arch review: sent back: 071323 rewrites the same misk rows (researcher, reviewer) and 061703/015909 the same coordinator lines; see docs/reviews/2026-12-17-032504-arch-review.md
- 2026-12-17 05:05+00:00: arch/bli-032504-arch-reviewer: arch review of 028941755 at docs/reviews/2026-12-17-032504-arch-review.md: A1 (fold in 071323's misk edits, coord-code closes 071323), A2 (leave coordinator :186 and :188 to 061703 and 015909), N1-N3; review: fixes asked
- 2026-12-17 05:07+00:00: started by the board: arch/bli-032504-designer was there already
- 2026-12-17 07:19+00:00: Design revised for the arch review (A1, A2, N1, N3): takes in 071323's misk edits (coord-code closes 071323 once the misk child merges), leaves the coordinator design/review lines to 061703 and 015909.
- 2026-12-17 07:19+00:00: arch/bli-032504-designer: Design revised for the arch review (A1, A2, N1, N3), commit 955d39407: takes in 071323's misk edits, leaves coordinator design/review lines to 061703 and 015909.
- 2026-12-17 07:19+00:00: started by the board: arch/bli-032504-design-reviewer was there already
- 2026-12-17 07:21+00:00: arch/bli-032504-design-reviewer: re-review passed: A1, A2, N1, N3 fixed; engineer notes R1-R3 in docs/reviews/2026-12-17-032504-design-re-review.md; needs-human must be set before review-arch passes
- 2026-12-17 07:21+00:00: arch/bli-032504-design-reviewer: design re-review of 955d39407 (A1, A2, N1, N3 fixed; R1-R3 for the engineers) in docs/reviews/2026-12-17-032504-design-re-review.md; review: passed
- 2026-12-17 07:23+00:00: started by the board: arch/bli-032504-arch-reviewer was there already
- 2026-12-17 07:50+00:00: Paused on the human's word, 07:44 UTC via wow-lead (account switch; review items held).
- 2026-12-17 09:36+00:00: arch/bli-032504-arch-reviewer: arch re-review of 955d39407 (A1, A2, N1, N3 fixed; notes on 024210 line shifts and the review row vs queue_fill.py:64) in docs/reviews/2026-12-17-032504-arch-re-review.md; review: passed
- 2026-12-17 09:36+00:00: arch/bli-032504-arch-reviewer: arch re-review passed: A1, A2, N1, N3 fixed; notes in docs/reviews/2026-12-17-032504-arch-re-review.md; holds on needs-human for the human's yes
- 2026-12-17 09:40+00:00: the human, 09:40 UTC (via wow-lead), asked whether the roles table should become the rule: "i think let's make that wait on me for a manual review". Stays at review-arch-done with needs-human until he has read docs/designs/2026-12-17-032504-agent-roles-table-design.md himself; no answer either way yet.

- Split: the harness part is arch item 032504
