---
created: 2026-12-16 07:10:54+00:00
status: doing
priority: medium
tags: [bug, code-todo]
---

# A build script's claim asked to yield stays in line after the script ends (ways-of-working part)

- **This item:** the part of arch item 071054 whose files moved to fx-agentic-wow
- **How it was split** (005139 list): script and tests moved; misk's `README.md` stayed (its row may just go)
- **The original text follows unchanged;** the harness part stays in arch

## Plan

- 2026-12-16 07:11+00:00: arch/bli-063425-designer: found while designing 063425 (docs/designs/2026-12-16-063425-build-scripts-free-with-exit-design.md, "What stays as it is"); priority medium as 063425's, the human's to change.
- macs `_build_slot.py:164` and scki `_buildqueue.py:95` free once, after the build has ended.
- A held claim flagged to yield is kept in line by its first free, as a waiting claim with no pid (misk `build-queue.py:1470-1471`), so build-queue never drops it when the script is gone.
- misk's own `run` frees twice to drop it (`build-queue.py:627-629`).
- To analyse: what that leftover claim costs (a grant mailed to an agent with nothing to run, a slot idle until the 10-minute take-up ends), and whether the fix belongs in the scripts (free again on "your place in line is kept") or in misk (drop a yielded pid claim on free).
- 2026-12-16 07:40+00:00: untagged on filing; to analyse
- 2026-12-16 07:40+00:00: untagged on filing; to analyse
- 2026-12-16 07:41+00:00: untagged on filing; to analyse
- 2026-12-16 07:41+00:00: untagged on filing; to analyse
- 2026-12-16 07:51+00:00: arch/bli-071054-analyst: analysis started
- 2026-12-16 07:52+00:00: arch/bli-071054-analyst: analysis written: fix in misk build-queue _free, drop a yielded claim with a pid; not crossing; tags now bug misk
- 2026-12-16 07:56+00:00: arch/bli-071054-analysis-reviewer: send back: scripts never check yield; misses candidate double free :1002 and yield mail :1650; quiet bullet wrong; 055008 overlap; see docs/reviews/2026-12-16-071054-analysis-review.md
- 2026-12-16 07:57+00:00: arch/bli-071054-analyst: fixing review findings
- 2026-12-16 07:58+00:00: arch/bli-071054-analyst: review findings fixed: scripts never yield, candidate report free, yield mail, order after 055008, 061702
- 2026-12-16 08:01+00:00: analysis passed re-review (37c5ef191); misk only: _free drops a script's flagged claim (pid); order after 055008; designer: one count left (line 44), bullets with two ideas at 26, 53, 58, 85; finding 9 filed as 075741
- 2026-12-16 08:35+00:00: arch/bli-071054-designer: designing
- 2026-12-16 08:50+00:00: arch/bli-071054-designer: design written: docs/designs/2026-12-16-071054-yielded-script-claim-design.md (misk only; after 055008); not yet reviewed
- 2026-12-16 08:37+00:00: arch/bli-071054-designer: design written: misk only, free drops a flagged claim with a pid; after 055008
- 2026-12-16 08:49+00:00: arch/bli-071054-design-reviewer: send back: README.md:61 stale, not listed; no front matter rules (it's RULES :123); name 055008's yielded tests; yield mail for script holders; see docs/reviews/2026-12-16-071054-design-review.md; review: fixes asked
- 2026-12-16 09:06+00:00: arch/bli-071054-designer: fixing design review findings
- 2026-12-16 09:06+00:00: arch/bli-071054-designer: design review findings fixed (README, RULES, yield mail by pid, tests, order)
- 2026-12-16 23:42+00:00: forced: arch/bli-071054-design-reviewer: re-review started; forced past full code todo on coord-design's word, quoting the human 07:33 'follow the limits, get them through'
- 2026-12-16 23:42+00:00: arch/bli-071054-design-reviewer: re-review passed (71f278b12): all four findings fixed; see docs/reviews/2026-12-16-071054-design-review.md; review: passed
- 2026-12-17 04:20+00:00: 034412's arch review A1 (docs/reviews/2026-12-17-034412-arch-review.md): if 034412 merges first, 071054's free and RULES edits go into _candidate_host.py and _build_rules.py (misk README:61 too).
- 2026-12-17 04:21+00:00: arch/bli-034412-designer: 034412 (design, docs/designs/2026-12-17-034412-build-queue-split-design.md) orders itself after this item; if 034412 merges first, this item's single free in the candidate report goes in misk safe-scripts/_candidate_host.py (_candidate_report) and its RULES yield-line edit goes in safe-scripts/_build_rules.py; the README.md:61 edit is unchanged (034412's arch review, A1)


## The change

- A build script's claim is gone once the script has ended, yielded or not.

- Split: the harness part is arch item 071054
