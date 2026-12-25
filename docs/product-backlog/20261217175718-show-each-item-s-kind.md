---
created: 2026-12-17 10:23:47+00:00
status: doing
priority: high
tags: [imp, no-build, arch, test-todo, parent-145822]
---

# Show each item's kind (BUG, ENH, IMP, JOB) in new file names and before each title on the chart and board (arch)


## Plan

- Parent: [145822](20261215145822-kind-in-file-names-and-chart.md)
- Siblings: [175719](20261217175719-show-each-item-s-kind.md) (misk)
- The parent's design gives the merge order. Mail arch/coord-code before merging, or before a step that needs a sibling's code, if a sibling must merge first.
- Code reviewer: read the siblings' branches where the children meet (a wire type, a copied file, a call across repos), and raise a mismatch with arch/coord-code.
- 2026-12-17 21:53+00:00: started by the board: arch/bli-175718-engineer
- 2026-12-17 21:55+00:00: arch/bli-175718-engineer: code written, untested, on feat/175718-kind-in-names (284fbbb31)
- 2026-12-17 21:55+00:00: started by the board: arch/bli-175718-code-reviewer
- 2026-12-17 21:56+00:00: arch/bli-175718-code-reviewer: code review: 2 fixes (comma-separated --tags loses the kind; role-reference.md bullet missing); see docs/reviews/2026-12-18-175718-code-review.md
- 2026-12-17 21:57+00:00: started by the board: arch/bli-175718-engineer was there already
- 2026-12-17 21:57+00:00: arch/bli-175718-engineer: F1 and F2 fixed (4b36d6d28 on branch, 74b883317 on main); F3 skipped
- 2026-12-17 21:58+00:00: arch/bli-175718-code-reviewer: code re-review, focused: 4b36d6d28 and 74b883317 against F1 and F2
- 2026-12-17 21:58+00:00: arch/bli-175718-code-reviewer: code review passed on focused re-review (4b36d6d28, 74b883317); F1 and F2 closed, optional F3 left
- 2026-12-18 21:11+00:00: Python only, no build; to the tester
