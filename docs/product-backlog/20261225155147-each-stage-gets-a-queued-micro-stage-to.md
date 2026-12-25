---
created: 2026-12-23 00:16:09+00:00
status: doing
priority: top
tags: [enh, code-todo, app-neither]
---

# Each stage gets a queued micro-stage: to do, queued, doing, done; the threshold gates to do → queued, and a send-back returns to queued (ways-of-working part)

- **This item:** the part of arch item 001609 whose files moved to fx-agentic-wow
- **How it was split** (005139 list): mostly moved; arch AGENTS.md stage-tag line, notes and wow-design.md stayed; children 090124-5 done
- **The original text follows unchanged;** the harness part stays in arch

The human, 2026-12-23 00:15+00:00 (dictated): "split the stages, the micro stages we've currently got to do, doing, done ... to do, queued, doing, done. And so the thresholds apply to the to-do stage. Things can move into to-do, but then sit there under the threshold and then able to move forward. Once they pass the threshold, then they sit in queued, then they're actually doing, and then they're done. But if they have to go back after doing, if they have to go back for another turn, they go straight back to queued, they don't go back to to do again. This reflects the way we actually currently behave that once something has gone through doing, even if it's below the threshold for to do, it still sits above that threshold in to do."

What it means:

- Each stage: to do → queued → doing → done.
- The stage's threshold applies only at to do → queued; items below it wait in to do.
- Queued items have passed the threshold and wait for a free place (the limit, fill and pull work from queued).
- A send-back or another round (review findings, a failed test) goes to queued, never back to to do, so it isn't re-blocked by the threshold.
- An item returns to to do only in an odd case (the design names which, e.g. The human lowers its priority or pauses it).
- The chart shows the new micro-stage.
- Today's behaviour this makes visible: an item that has been through doing sits in to do above its threshold.

Repos: arch (queues code, chart, fill, check, stall sweep, docs); misk's copy of the queue code; FXMacroscope or FXIsoscope if they show the micro-stages.

Filed by Micah (arch/lead-assistant) for wow/flow-lead.


## Plan

- 2026-12-23 00:54+00:00: started by the board: arch/bli-001609-analyst was there already
- 2026-12-23 00:59+00:00: arch/coord-analysis: coord-analysis: analysis committed at abb616a80; lock refused the analyst's pass
- 2026-12-23 01:07+00:00: started by the board: arch/bli-001609-analysis-reviewer
- 2026-12-23 01:13+00:00: arch/bli-001609-analysis-reviewer: analysis passes at bc610f1ea: misk scripts named, candidate join and send-back go via queued; see docs/reviews/2026-12-23-001609-analysis-review.md
- 2026-12-23 01:39+00:00: started by the board: arch/bli-001609-designer
- 2026-12-23 01:56+00:00: design written: docs/designs/2026-12-23-001609-queued-micro-stage-design.md (author's cogency pass done)
- 2026-12-23 02:27+00:00: forced: design ready 9bb16a604
- 2026-12-23 02:29+00:00: started by the board: arch/bli-001609-design-reviewer
- 2026-12-23 02:30+00:00: arch/bli-001609-design-reviewer: design at 9bb16a604 sent back: demotion pass undoes send-backs, promotion hooked to redrawn (off in misk after 112554), enterable loses _entrance; see docs/reviews/2026-12-23-001609-design-review.md; review: fixes asked
- 2026-12-23 02:32+00:00: arch/bli-001609-design-reviewer: design sent back: demotion pass undoes send-backs; promotion hooked to redrawn; enterable loses _entrance; see docs/reviews/2026-12-23-001609-design-review.md
- 2026-12-23 02:34+00:00: arch/bli-001609-designer: design fixes after review
- 2026-12-23 03:01+00:00: forced: design fixes ready 2427fee47
- 2026-12-23 03:16+00:00: started by the board: arch/bli-001609-design-reviewer was there already
- 2026-12-23 03:17+00:00: arch/bli-001609-design-reviewer: re-review, focused (diff touches only the named lines): design at 2427fee47 passes, all findings closed; engineer: the forward move (line 19) and promotion both call StageControl.admits, so the line keeps one home; see docs/reviews/2026-12-23-001609-design-review.md; review: passed
- 2026-12-23 03:17+00:00: arch/bli-001609-design-reviewer: design re-review at 2427fee47 passes, all findings closed; see docs/reviews/2026-12-23-001609-design-review.md
- Child (arch): [090124](20261223090124-each-stage-gets-a-queued.md)
- Child (misk): [090125](20261223090125-each-stage-gets-a-queued.md)

- Split: the harness part is arch item 001609
