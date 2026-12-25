---
created: 2026-12-17 10:30:17+00:00
status: doing
priority: medium
tags: [imp, arch, code-todo]
---

# Report each item's tokens by stage and agent


## Plan

- 2026-12-17 10:30+00:00: arch/bli-175508-designer: filed from 175508's design, section C
- 2026-12-17 10:32+00:00: arch/bli-175746-analyst: analysis in `docs/analyses/175746-report-each-item-s-tokens.md`: one read-only arch script, `docs/token_report.py`, over the usage log and `moves.jsonl`; not crossing
- 2026-12-17 10:31+00:00: started by the board: arch/bli-175746-analyst
- 2026-12-17 10:31+00:00: arch/bli-175746-analyst: analysis: one read-only arch script over the usage log and moves.jsonl; not crossing
- 2026-12-17 10:32+00:00: started by the board: arch/bli-175746-analysis-reviewer
- 2026-12-17 10:35+00:00: arch/bli-175746-analysis-reviewer: passed, review in `docs/reviews/2026-12-17-175746-analysis-review.md`; design must replace the standing-agent charging rule (F1: fill moves carry the caller's name, and the charge never ends)
- 2026-12-17 10:33+00:00: arch/bli-175746-analysis-reviewer: analysis passed; design must replace the standing-agent charging rule (F1), see docs/reviews/2026-12-17-175746-analysis-review.md
- 2026-12-17 10:35+00:00: started by the board: arch/bli-175746-designer
- 2026-12-17 10:35+00:00: arch/bli-175746-designer: design in docs/designs/2026-12-17-183700-175746-token-report-design.md; replaces the standing-agent rule (F1); not crossing
- 2026-12-17 10:35+00:00: arch/bli-175746-designer: design: one read-only token_report.py; standing-agent windows replace F1's rule
- 2026-12-17 10:36+00:00: arch/bli-175508-designer: its first report judges 175508's changes (memory prune, focused re-reviews) against the stop rule; coord-design reads it after 20 items
- 2026-12-17 10:41+00:00: started by the board: arch/bli-175746-design-reviewer
- 2026-12-17 10:43+00:00: arch/bli-175746-design-reviewer: design reviewed in docs/reviews/2026-12-17-175746-design-review.md: windows need every non-coordinator agent, a close on any move out, an overlap rule, and a per-item move index (B1-B4); review: fixes asked
- 2026-12-17 10:44+00:00: arch/bli-175746-design-reviewer: design review: fixes asked (B1-B4: window roles, window close, overlaps, stage lookup speed); docs/reviews/2026-12-17-175746-design-review.md
- 2026-12-17 10:44+00:00: started by the board: arch/bli-175746-designer was there already
- 2026-12-17 10:44+00:00: arch/bli-175746-designer: design fixed for B1-B4 and N1-N5 (review 9f1c3f1d4)
- 2026-12-17 10:44+00:00: arch/bli-175746-designer: design fixed for review findings B1-B4, N1-N5
- 2026-12-17 10:44+00:00: started by the board: arch/bli-175746-design-reviewer was there already
- 2026-12-17 10:45+00:00: arch/bli-175746-design-reviewer: design re-reviewed at 63d8a76d8 in docs/reviews/2026-12-17-175746-design-re-review.md: B1-B4 and N1-N5 fixed; review: passed
- 2026-12-17 10:45+00:00: arch/bli-175746-design-reviewer: design re-review passed at 63d8a76d8: B1-B4, N1-N5 fixed; docs/reviews/2026-12-17-175746-design-re-review.md
- 2026-12-17 14:20+00:00: arch/bli-175755-design-reviewer: for the engineer: logs/fx-microharness/current.log is a symlink to the newest dated file, so reading dated files plus current.log counts the newest file twice; read the dated files only (175755 design review N4)
- 2026-12-17 14:32+00:00: from 175755's design review (N4): current.log is a symlink to the newest dated file; read the dated files only, never also current.log. 175755's step 2 is a --rounds view of token_report.py and waits for this merge
- 2026-12-17 14:39+00:00: arch/bli-175754-design-reviewer: follow-on 175805 adds a --first-calls mode to docs/token_report.py after this item merges; keep the role rule and log parsing importable
