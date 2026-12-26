---
created: 2026-12-15 14:58:22+00:00
status: doing
priority: high
tags: [imp, crossing, arch, misk, test-todo]
---

# Show each item's kind (BUG, ENH, IMP, JOB) in new file names and before each title on the chart and board


## Plan

- 2026-12-15 14:58+00:00: filed by lead-arch on the human's 22:57 Y (through wow-lead). Priority medium until the human sets it.
- pbl-tools writes new items, so its `new` command (fx-pbl-tools) needs the human's OK to change; no agent edits fx-pbl-tools without it. arch's `docs/queues.py` draws the chart and the board, and misk's copy follows.
- Find everything else that matches item file names (`rg` for the `\d{14}-` pattern in arch, misk and the scripts) before design.
- 2026-12-15 15:00+00:00: the human ~23:00 (ask-human via wow-lead): priority high
- 2026-12-15 16:36+00:00: arch/bli-145822-analyst: analysis started
- 2026-12-15 16:38+00:00: arch/bli-145822-analyst: analysis written, crossing, three Y/N defaults Y
- 2026-12-15 16:42+00:00: arch/bli-145822-analysis-reviewer: analysis review: fixes asked, see docs/reviews/2026-12-16-145822-analysis-review.md
- 2026-12-15 16:43+00:00: arch/bli-145822-analyst: fixing review findings
- 2026-12-15 16:44+00:00: arch/bli-145822-analyst: analysis revised after 13 review findings
- 2026-12-15 16:47+00:00: arch/bli-145822-analysis-reviewer: re-review: 4 small fixes (time, counts, 2 check lines, kind shown twice); see docs/reviews/2026-12-16-145822-analysis-review.md
- 2026-12-15 16:48+00:00: arch/bli-145822-analyst: fixing four small findings
- 2026-12-15 16:50+00:00: arch/bli-145822-analyst: four small fixes after re-review
- 2026-12-15 16:52+00:00: arch/bli-145822-analysis-reviewer: analysis re-review started (third round)
- 2026-12-15 16:52+00:00: arch/bli-145822-analysis-reviewer: analysis passed on third review (87cc2c602); one nit for design; see docs/reviews/2026-12-16-145822-analysis-review.md
- 2026-12-15 16:53+00:00: designer note: analysis line 39 says a new item shows BUG-slug once, but under the stated rule it shows BUG slug
- 2026-12-15 23:52+00:00: arch/bli-145822-designer: design written (stage-move start refused: review-design todo at its limit), docs/designs/2026-12-16-073311-145822-kind-in-file-names-and-chart-design.md; resolves the line-39 nit (`id KIND slug`); two night-mode decisions taken at default Y
- 2026-12-16 01:33+00:00: design written (258053dd6); stage-move refused, review-design full
- 2026-12-16 01:38+00:00: arch/bli-145822-design-reviewer: design review and cogency review: 5 design and 5 cogency findings (Entry.label already exists; snapshot field vs misk copy in the gap; resync carries other items); see docs/reviews/2026-12-16-145822-design-review.md; review: fixes asked
- 2026-12-16 01:55+00:00: arch/bli-145822-designer: design revised for all 10 findings (kind_title, not Entry.label; from_json drops unknown keys; the misk resync carries 145042, 142613 and 150005, and joins 163644's if not shipped)
- 2026-12-16 01:50+00:00: arch/bli-145822-design-reviewer: re-review of the design at acdb5cd93: all 10 findings fixed (stage-move start refused, review-arch full); see docs/reviews/2026-12-16-145822-design-review.md; review: passed
- 2026-12-16 01:50+00:00: design review passed (acdb5cd93); crossing, next arch review
- 2026-12-16 02:05+00:00: arch/bli-145822-arch-reviewer: arch review: fixes asked (1 major: whichever misk resync first takes 145822's arch merge must carry `_backlog.py` and README line 28, which 163644's file list lacks; 2 minor: resyncs one at a time, name misk tests and tools); stage-move start refused, code full; see docs/reviews/2026-12-16-145822-arch-review.md
- 2026-12-16 02:00+00:00: arch/bli-145822-designer: design's rollout revised for the arch review's 3 findings (any misk resync taking 145822's merge carries _backlog.py and README line 28; resyncs one at a time; misk tests and the three tools named); arch/coord-code told the rule for 163644
- 2026-12-16 01:55+00:00: arch review fixes done (6d6f7efbd); passes without further review
- Child (arch): [175718](20261217175718-show-each-item-s-kind.md)
- Child (misk): [175719](20261217175719-show-each-item-s-kind.md)
- 2026-12-26 03:55+00:00: wow/lead: the file-name half moved to fx-pbl-tools' own backlog as its 035254, on the human's yes; the kind before each title on the board and chart stays here


## The change

- A new item's file name starts with its kind, in capitals, after the id, e.g. `20261215142613-BUG-one-install-moves-only-one-item.md`.
- The chart and the board put the kind before each title: "BUG: ...", "ENH: ...", "IMP: ...", "JOB: ...".
- The first tag (bug, enh, imp, job) stays the one source, and the file name and the chart follow it.
- Existing items keep their file names, so links keep working, but the chart and board show their kind too.


## The human's words

- 2026-12-15 14:53+00:00, to wow/wow-lead: "we write bugs as we describe ... what's wrong and we write enhancements as we describe what we want. And so it's not always obvious from looking at an item whether we're describing something bad or something good ... maybe we should prefix the slugs with B U G or ENH or IMP."
- 2026-12-15 14:57+00:00, to wow/wow-lead, to the proposal above: "Y"
