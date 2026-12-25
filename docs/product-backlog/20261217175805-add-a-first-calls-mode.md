---
created: 2026-12-17 14:38:54+00:00
status: doing
priority: medium
tags: [imp, arch, code-todo]
---

# Add a first-calls mode to the token report: first-call input and instruction parts by role


## Plan

- 2026-12-17 14:38+00:00: arch/bli-175754-designer: follow-on of 175754: add a --first-calls mode to 175746's docs/token_report.py (reads usage cause=first, prompt-components, prompt-frame; LIMIT 55_000 warning; test). Waits for 175746 to merge. Design: docs/designs/2026-12-17-222900-first-call-trim-design.md, 'The follow-on report mode'
- 2026-12-17 14:39+00:00: started by the board: arch/bli-175805-analyst
- 2026-12-17 14:39+00:00: arch/bli-175805-analyst: analysis in docs/analyses/175805-add-a-first-calls-mode.md: arch only, not crossing; waits for 175746
- 2026-12-17 14:39+00:00: started by the board: arch/bli-175805-analysis-reviewer
- 2026-12-17 14:44+00:00: arch/bli-175805-analysis-reviewer: passed, review in docs/reviews/2026-12-17-175805-analysis-review.md
- 2026-12-17 14:44+00:00: arch/bli-175805-analysis-reviewer: for the designer: F1, no prompt-frame line is ever fresh:true (0 of 2,911; miha bug filed as 175806): pair prompt-frame with the cause=first usage (same pid, reported_input = input) instead; F2, say which agent's pieces stand for a role; F3-F5 small wording fixes in the analysis
- 2026-12-17 14:41+00:00: arch/bli-175805-analysis-reviewer: analysis passed; design must pair prompt-frame with cause=first usage, since fresh is never true (F1, miha bug 175806); docs/reviews/2026-12-17-175805-analysis-review.md
- 2026-12-17 14:41+00:00: started by the board: arch/bli-175805-designer
- 2026-12-17 14:42+00:00: Order (coord-design): its code waits until 175746 merges. If the board starts it first, tell its engineer to hold.
- 2026-12-17 14:42+00:00: arch/bli-175805-designer: design in docs/designs/2026-12-17-230500-175805-first-calls-mode-design.md; pairs prompt-frame with the first usage line (F1), no decisions for the human
- 2026-12-17 14:42+00:00: arch/bli-175805-designer: design in docs/designs/2026-12-17-230500-175805-first-calls-mode-design.md
- 2026-12-17 14:42+00:00: started by the board: arch/bli-175805-design-reviewer
- 2026-12-17 14:44+00:00: arch/bli-175805-design-reviewer: design review in docs/reviews/2026-12-17-175805-design-review.md: F1 count only first lines that pair with a frame (40 of 2,652 are runs of first on later calls); F2 key rows by microspace and role; F3-F5 minor (name the widened line reader, 2 arguments and 175755's --rounds, a blank line); review: fixes asked
- 2026-12-17 14:44+00:00: arch/bli-175805-design-reviewer: fixes asked: F1 count only first lines paired with a frame; F2 key rows by microspace and role; F3-F5 minor; docs/reviews/2026-12-17-175805-design-review.md
- 2026-12-17 14:44+00:00: started by the board: arch/bli-175805-designer was there already
- 2026-12-17 14:57+00:00: arch/bli-175805-designer: fixes for review F1 to F5 in the design
- 2026-12-17 14:58+00:00: started by the board: arch/bli-175805-design-reviewer was there already
- 2026-12-17 14:59+00:00: arch/bli-175805-design-reviewer: re-review of 0c4b95e82: F1-F5 closed; docs/reviews/2026-12-17-175805-design-review.md; review: passed
- 2026-12-17 14:59+00:00: arch/bli-175805-design-reviewer: re-review passed: F1-F5 closed in 0c4b95e82; code waits for 175746 to merge
- 2026-12-22 07:08+00:00: arch/bli-065427-designer: from 065427: a first call grew 38.7k to 46.2k tokens since 12-15 (goal 30k); the report should list the parts that grew
- 2026-12-22 07:12+00:00: 065427: first call grew 38.7k to 46.2k tokens since 12-15; its report should list the parts that grew
- 2026-12-23 19:55+00:00: arch/bli-100042-designer: 100042's analysis (docs/analyses/100042-full-path-token-rise-top-quartile.md) finds a first call of 49 k tokens against 37.5 k before; this item's first-calls report is where to find what grew
