---
created: 2026-12-23 17:54:30+00:00
status: doing
priority: medium
tags: [imp, arch, app-neither, needs-human, review-design-done]
---

# The items over 34 M tokens re-enter stages 11.5 times each: read the worst three to see what an earlier check would catch


## Plan

- 2026-12-24: filed by 100042 design. Analysis: docs/analyses/100042-full-path-token-rise-top-quartile.md. The 16 items over 34 M tokens re-enter a stage 11.5 times each, against 5.2 for the others. Read 064538, 035346 and 053826.
- 2026-12-24 03:32+00:00: started by the board: arch/bli-175430-analyst
- 2026-12-24 03:46+00:00: analysis written: docs/analyses/175430-crossing-items-are-sent-back.md. Five kinds of send-back, four checkable by the author; no decision needed for design.
- 2026-12-24 03:33+00:00: arch/bli-175430-analyst: analysis written: five kinds of send-back, four checkable by the author
- 2026-12-24 03:34+00:00: started by the board: arch/bli-175430-analysis-reviewer
- 2026-12-24 03:35+00:00: arch/bli-175430-analysis-reviewer: fixes asked: kind 1's only example (064538 r1) is the mid-stage the human answer; code-stage send-backs left out; pauses counted as send-backs. docs/reviews/2026-12-24-143456-175430-analysis-review.md
- 2026-12-24 03:35+00:00: started by the board: arch/bli-175430-analyst was there already
- 2026-12-24 03:37+00:00: arch/bli-175430-analyst: fixed review findings: kind 1 dropped, code stage added, pauses separated
- 2026-12-24 03:38+00:00: started by the board: arch/bli-175430-analysis-reviewer was there already
- 2026-12-24 03:39+00:00: arch/bli-175430-analysis-reviewer: re-review, focused (the fix touched only the findings' lines): passes, all four findings closed. For the designer, fix in the same pass: the analysis's "Written" stamp (14:50) is ahead of its commit; kind 3 has no candidate check; 035346 arch review A1 is counted both as a send-back and as not one
- 2026-12-24 03:39+00:00: arch/bli-175430-analysis-reviewer: re-review passes: all four findings closed; three small fixes left as a Plan line for the designer
- 2026-12-24 03:40+00:00: arch/bli-175430-designer: design written: docs/designs/2026-12-24-144100-175430-author-checks-before-handing-on-design.md (author checklist in one skill, engineer list in its role, no clippy run before review; one decision for the human, holds the item). Cogency pass done by author
- 2026-12-24 03:41+00:00: forced: design written (designer's pass refused: item was still in todo); one Y/N for the human noted in the design: author checklists in analyst, designer, engineer roles (recommend yes)
- 2026-12-24 03:42+00:00: started by the board: arch/bli-175430-designer
- 2026-12-24 03:45+00:00: sweep: its agent is gone (no package bli-175430-design-reviewer)
- 2026-12-24 03:50+00:00: started by the board: arch/bli-175430-design-reviewer
- 2026-12-24 03:50+00:00: arch/bli-175430-design-reviewer: fixes asked: engineer list goes in the coding role (no engineer carries arch's engineer role); drop copies of coding role lines; skill description; analysis stamp and A1; measure. docs/reviews/2026-12-24-145030-175430-design-review.md; review: fixes asked
- 2026-12-24 03:50+00:00: arch/bli-175430-design-reviewer: fixes asked: engineer list must go in the macrospace coding role, plus 4 small; docs/reviews/2026-12-24-145030-175430-design-review.md
- 2026-12-24 03:52+00:00: arch/bli-175430-designer: fixing design review findings
- 2026-12-24 03:53+00:00: arch/bli-175430-designer: design fixed for review findings D1 to D5 (coding role, no restated lines, skill description, analysis stamp and A1, measure); same design file
- 2026-12-24 03:53+00:00: arch/bli-175430-designer: design fixed for review findings D1 to D5; one decision for the human
- 2026-12-24 03:54+00:00: started by the board: arch/bli-175430-design-reviewer was there already
- 2026-12-24 03:55+00:00: arch/bli-175430-design-reviewer: re-review, focused on f17a5f0e4: D1 to D5 all closed; needs-human set for the human's Y/N (author checklists in the analyst, designer and coding roles, recommend yes). docs/reviews/2026-12-24-145030-175430-design-review.md; review: passed
- 2026-12-24 03:55+00:00: arch/bli-175430-design-reviewer: re-review passes: D1 to D5 closed; needs-human set for the human's Y/N on the author checklists
- 2026-12-24 03:57+00:00: tech-lead: the human question (author checklists in the analyst, designer and engineer roles; Recommendation: yes) held until code opens for medium; code is immediate-only since the human's 08:12 word, so the answer can't move it yet
