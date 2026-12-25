---
created: 2026-12-13 03:27:42+00:00
status: doing
priority: low
tags: [imp, crossing, code-todo]
---

# Shorten the when lines of arch's and the user's scripts and the rest of the catalogue (ways-of-working part)

- **This item:** the part of arch item 032744 whose files moved to fx-agentic-wow
- **How it was split** (005139 list): many catalogue lines moved, mail, miha, macs and isos ones stay
- **The original text follows unchanged;** the harness part stays in arch

## Plan

- 2026-12-13 03:27+00:00: From the 032333 analysis (docs/analyses/z_archive/032333-tool-block-forecast-gap.md). Cut 5 saved about 0.1k of 0.7k: the catalogue is about 29 tokens a line and the when texts average 57 characters. Arch's own and the user's scripts, and most shipped lines, were left. Trim them while keeping each line distinct for tool search: a guess of 0.1k to 0.5k, size it first. Recommend low.
- 2026-12-13 03:27+00:00: filed from 032333
- 2026-12-16 05:05+00:00: arch/bli-032744-analyst: analysis started
- 2026-12-16 05:08+00:00: arch/bli-032744-analyst: analysis written: cap script when lines at 60, give miha tools their own when, mitp untouched; crossing arch miha misk
- 2026-12-16 05:14+00:00: arch/bli-032744-analysis-reviewer: sent back: mitp live when lines over cap vs 'leave mitp alone'; d1d447e claim wrong; repo microspace scripts missing; review c96eafbfd
- 2026-12-16 05:15+00:00: arch/bli-032744-analyst: fixing review findings
- 2026-12-16 05:16+00:00: arch/bli-032744-analyst: analysis fixed after review: mitp lines ride 032743 release, other repos' scripts a separate item
- 2026-12-16 05:17+00:00: analysis passed re-review (52b3d5c4b); crossing; moved by hand, design todo over its limit for stage-move
- 2026-12-16 05:55+00:00: arch/bli-032744-designer: design started
- 2026-12-16 06:01+00:00: arch/bli-032744-designer: design written: docs/designs/2026-12-16-032744-shorten-when-lines-design.md; every when <=60 in misk, arch, mitp, miha; rides the shared mitp release and pin move, no question of its own
- 2026-12-16 06:08+00:00: arch/bli-032744-design-reviewer: design review: miha cap tests miss harness-gated tools (B1); 053324 not named (B2); cogency C1-C4; docs/reviews/2026-12-16-032744-design-review.md; review: fixes asked
- 2026-12-16 06:24+00:00: arch/bli-032744-designer: fixing design review findings B1, B2, C1-C4
- 2026-12-16 06:27+00:00: arch/bli-032744-designer: design review findings fixed: B1 (slash test over TOOLS; unmarked_tools() split and fake-harness test with presence check), B2 (053324 named), C1-C4
- 2026-12-16 06:29+00:00: arch/bli-032744-design-reviewer: design re-review (fcc1fface): B1, B2, C1-C4 fixed; find_tools.txt also moves for agent-restart's field text (engineer note); docs/reviews/2026-12-16-032744-design-review.md; review: passed
- 2026-12-16 07:20+00:00: arch/bli-032744-arch-reviewer: arch review passed against main of mitp, miha, misk, arch; four engineer notes (loaded built-ins need lines for the new miha test, ask-human takes mitp's words; don't re-record protocol-session.jsonl); stage-move refused (code todo full); docs/reviews/2026-12-16-032744-arch-review.md; review: passed
- Child (arch): [175712](20261217175712-shorten-the-when-lines-of.md)
- Child (miha): [175713](20261217175713-shorten-the-when-lines-of.md)
- Child (mitp): [175714](20261217175714-shorten-the-when-lines-of.md)
- Child (misk): [175715](20261217175715-shorten-the-when-lines-of.md)

- Split: the harness part is arch item 032744
