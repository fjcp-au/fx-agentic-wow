---
created: 2026-11-17 12:49:10+00:00
status: doing
priority: low
tags: [enh, all, code-todo]
---

# Rename the suite: Pixie Playground, with pixies, not agents (ways-of-working part)

- **This item:** the part of arch item 124910 whose files moved to fx-agentic-wow
- **How it was split** (005139 list): mostly harness repos; fx-agentic-wow's README and any moved skill that quotes a UI string are edits on the moved side
- **The original text follows unchanged;** the harness part stays in arch

## What

- The human, 2026-11-17: a radically different name for everything: the suite becomes **Pixie Playground**, and its agents become **pixies**
- Touches every repo's names: programs, apps, bundle ids, crates, config and state directories, docs, the `fx-agents` macrospace itself
- Fits the microagent idea (`[[20261117095248-arch-miha-macs-maha-isos]]`), which already renames sessions and convos to agents; do the two together if both go ahead
- Related: `## Restructuring 4: planned names` in `_index.md`


## Open questions

- How far the rename reaches: product names only, or code, paths and wire names too (the latter is a breaking change for every program)
- New names for the rest of the vocabulary (microspace, macrospace, macromail, the scopes)
- Migrating the human's existing config, state and conversations, without manual steps


## Plan

- 2026-12-15 10:20+00:00: arch/bli-124910-analyst: starting analysis
- 2026-12-15 10:20+00:00: arch/bli-124910-analyst: Analysis written: recommend display-name rename first, defer paths and wire names; 2 Y/N for the human
- 2026-12-15 10:21+00:00: arch/bli-124910-analysis-reviewer: review of the analysis at 961681d78 started
- 2026-12-15 10:23+00:00: arch/bli-124910-analysis-reviewer: sent back: precedent wrong (data folder renamed 3 times before), no keep-or-drop question, 101249 ordering unargued; findings mailed to arch/coord-analysis
- 2026-12-15 10:23+00:00: analysis review sent it back
- 2026-12-15 10:23+00:00: arch/bli-124910-analyst: fixing review findings
- 2026-12-15 10:24+00:00: arch/bli-124910-analyst: Review findings fixed: precedents, go-ahead question, 101249 order, repos, counts
- 2026-12-15 10:24+00:00: arch/bli-124910-analysis-reviewer: re-review of the analysis at 8b77677d5 started
- 2026-12-15 10:25+00:00: arch/bli-124910-analysis-reviewer: passed at 8b77677d5: precedents corrected, go-ahead question added, 101249 folded into B/C; not crossing for A; 3 Y/N for the human
- 2026-12-15 10:25+00:00: analysis passed review; to design
- 2026-12-15 10:26+00:00: arch/bli-124910-designer: designing
- 2026-12-15 10:26+00:00: arch/bli-124910-designer: Design written: docs/designs/2026-12-15-190500-124910-rename-suite-pixie-playground-design.md (display names only; 6 decisions with defaults)
- 2026-12-15 10:27+00:00: design ready
- 2026-12-15 10:27+00:00: arch/bli-124910-design-reviewer: reviewing the design (display names only)
- 2026-12-15 10:28+00:00: arch/bli-124910-design-reviewer: sent back: iOS name contradicts decision 6, no rule for text AI and the human both read, size not counted, arch files unnamed; findings mailed to arch/bli-124910-designer; review: fixes asked
- 2026-12-15 10:28+00:00: arch/bli-124910-designer: fixing design review findings
- 2026-12-15 10:29+00:00: arch/bli-124910-designer: Review fixes made: iOS name, shared-text rule, counted size, README only, quoted-string search
- 2026-12-15 10:30+00:00: arch/bli-124910-design-reviewer: re-review passed at d5e8ac0e2: all six findings fixed; small nits to the designer; review: passed

- Split: the harness part is arch item 124910
