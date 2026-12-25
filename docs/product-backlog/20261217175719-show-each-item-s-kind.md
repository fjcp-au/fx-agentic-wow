---
created: 2026-12-17 10:23:47+00:00
status: doing
priority: high
tags: [imp, no-build, misk, test-todo, parent-145822]
---

# Show each item's kind (BUG, ENH, IMP, JOB) in new file names and before each title on the chart and board (misk)


## Plan

- Parent: [145822](20261215145822-kind-in-file-names-and-chart.md)
- Siblings: [175718](20261217175718-show-each-item-s-kind.md) (arch)
- The parent's design gives the merge order. Mail arch/coord-code before merging, or before a step that needs a sibling's code, if a sibling must merge first.
- Code reviewer: read the siblings' branches where the children meet (a wire type, a copied file, a call across repos), and raise a mismatch with arch/coord-code.
- 2026-12-17 21:54+00:00: started by the board: misk/bli-175719-engineer
- 2026-12-17 21:56+00:00: misk/bli-175719-engineer: resync of arch 284fbbb31 on feat/175719-kind-in-names (d1f4898), untested
- 2026-12-17 21:57+00:00: started by the board: misk/bli-175719-code-reviewer
- 2026-12-17 21:57+00:00: misk/bli-175719-code-reviewer: faithful copy of arch 284fbbb31, but misses arch 4b36d6d28 (--tags split by commas); resync it with its test; re-review, focused
- 2026-12-17 21:59+00:00: started by the board: misk/bli-175719-engineer was there already
- 2026-12-17 21:59+00:00: misk/bli-175719-engineer: fixed the review finding: comma-separated --tags (arch 4b36d6d28), c6092f1, untested
- 2026-12-17 21:59+00:00: misk/bli-175719-code-reviewer: re-review, focused, of c6092f1
- 2026-12-17 22:00+00:00: misk/bli-175719-code-reviewer: c6092f1 closes the finding: matches arch 4b36d6d28 line for line, test and README pin added; whole branch matches arch 175718's tip
- 2026-12-18 21:11+00:00: Python only, no build; to the tester
