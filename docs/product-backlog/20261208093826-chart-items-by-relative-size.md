---
created: 2026-12-08 09:38:26+00:00
status: doing
priority: low
tags: [enh, ui, arch, code-todo, process]
---

# The chart should show each item's rough size, or big items should be broken into roughly equal small ones that move on their own


## The human's words

The human, 2026-12-08 09:38+00:00:

> consider sizing things on this chart relative to each other. So, you know, not all changes are changes, right? Like one backlog item could be huge or could be tiny. And maybe we can do some kind of relative complexity, relative size estimate of these things just very roughly and then size them on the chart. Or maybe we can take each big thing and we can try to break it down into roughly equal size small things and then progress those small things independently.


## The problem

- **Every item counts as one on the chart:** a one-line fix and a 25-file rework (153923) take the same space, so the chart doesn't show how much work is where


## The options to weigh

- **A rough relative size per item:** estimated once, for example at analysis, with the chart drawing each item at its size
- **Big items broken into roughly equal small items:** each moves through the stages on its own, so one item is about one unit of work
- **Or both**


## Notes

- `queues.py size ID small|full` exists, but it picks the lighter path, not a size
- 093539 (the pipeline review) may touch the same ground


## Plan

- 2026-12-08 10:14+00:00: analyst-3 started
- 2026-12-08 10:14+00:00: analyst-3 started
- 2026-12-08 10:15+00:00: analysis written
- 2026-12-08 10:16+00:00: to reviewer-9
- 2026-12-08 10:17+00:00: reviewer-9 reviewing
- 2026-12-08 10:17+00:00: analysis review (reviewer-9): docs/reviews/2026-12-07-093826-analysis-review.md; review: fixes asked
- 2026-12-08 10:17+00:00: analysis review: fixes asked
- 2026-12-08 10:17+00:00: revising per review
- 2026-12-08 10:18+00:00: revised per review
- 2026-12-08 10:19+00:00: re-check
- 2026-12-08 10:19+00:00: analysis re-check (reviewer-9): docs/reviews/2026-12-07-093826-analysis-review.md; review: passed
- 2026-12-08 10:29+00:00: gate: defaults taken, the human may overrule: option C (weighted chart from a size-s/m/l/xl tag; split only xl items, by hand); Q1 weights s 1, m 3, l 8, xl 20; Q2 limits keep counting items; Q3 no split command; Q4 leadarch sets the tag from the analyst's suggestion, untagged counts as m; Q5 backfill open items only. Security: none; docs/queues.py is arch's own sandboxed tool, not a curated script, so no approval needed. Priority medium unchanged.
- 2026-12-08 10:29+00:00: gate: passed; matches the human's 17:38 words (both of his options, as C); not small
- 2026-12-08 10:29+00:00: designer-10 briefed
- 2026-12-08 10:30+00:00: arch/designer-10: design written: docs/designs/2026-12-07-093826-chart-item-size-design.md
- 2026-12-08 10:30+00:00: reviewer-8 briefed
- 2026-12-08 10:31+00:00: review started
- 2026-12-08 10:31+00:00: design review (reviewer-8): docs/reviews/2026-12-08-093826-design-review.md; review: fixes asked
- 2026-12-08 10:32+00:00: fixes F1-F6, C1-C4 by designer-10
- 2026-12-08 10:35+00:00: revised 8dbb1d84f
- 2026-12-08 10:35+00:00: re-check reviewer-8
- 2026-12-08 10:36+00:00: design re-check (reviewer-8): docs/reviews/2026-12-08-093826-design-review.md; review: passed
- 2026-12-08 10:37+00:00: re-check passed
- 2026-12-08 10:38+00:00: gate: design fits the human's 17:38 ask; defaults D1-D6 would pass. Escalated for one point, a script change. Question for the human: may the engineer update _queues.py, the copy stage-move and queue-controls run, so their charts use the sizes too?
- 2026-12-08 10:50+00:00: the human 18:50, on the gate's question (may the engineer update `_queues.py`, the copy stage-move and queue-controls run): "if you're only talking about that in the context of everything that happens before it goes to coding, yeah, that's fine. Yeah, go right ahead." So yes, for when it is coded; it stays medium, held before code by code's threshold (top); the human never agreed to build it yet (18:46)
- 2026-12-08 10:59+00:00: the human 18:57 and 18:59, a starting point for sizing: one unit per repo an item works in
  - his words: "an item that does work in one repo gets one unit on the charts, and an item that does work in five repos gets five units. It's probably not the craziest ballpark estimation of size"
  - his reason: "One repo means one set of code review, build and test. Two repos means two streams ... it's the number of streams, rather than the size of each stream in terms of lines of code, that heavily impacts the elapsed time"
  - leadarch's notes: free and always true (the repos are in the tags); it misses depth (153923 is one repo but the largest job); today a parent and its per-repo children are both counted, so count the parts or the repos, not both
  - the hypothesis can be tested from `moves.jsonl` (stage times), `slots.jsonl` (build waits) and git (lines changed): elapsed time against repo count and against lines
- 2026-12-08 11:02+00:00: the human 19:02, the hypothesis refined: weight each repo by its build and test time (thinking ahead only: don't implement yet)
  - his words: "we could size items by the size of their repos, where the size of a repo corresponds to the relative amount of time it takes to do a build and test of that repo"
  - his example: "a big repo might take 10 minutes, and a small repo might take one minute, for a build and test cycle. An item that requires a change to the big repo would be size 10, and an item that requires a change to the small repo might be size one"
  - so an item's size is the sum of the weights of the repos it changes
  - why rough is enough: "estimates always kind of suck ... the estimates are nearly always wrong. Anything that can be done quickly and easily to get a rough impression of relative size is almost as good as anything much more significant in terms of effort. You still get 80% of the way there very quickly."
  - the hypothesis under it: elapsed time follows the number of review, build and test streams (one per repo) and how long each repo's build and test takes, far more than the lines of code written
  - a repo's weight could be read from facts: `slots.jsonl` holds every build slot's held time per repo (`build-queue report` gives the median per repo)
  - "This is all just hypotheses ... Don't implement the backlog item yet. This is all just thinking ahead of time."
- 2026-12-17 06:16+00:00: arch/bli-054930-designer: 054930 moves the picture classes (Entry, Snapshot, Board, Chart and the rest) from docs/queues.py to docs/queue_pictures.py, and goes first unless this item is in code-doing by then; after it merges, this item's Chart edits go in queue_pictures.py. See docs/designs/2026-12-17-054930-move-pictures-design.md, When
- 2026-12-22 00:32+00:00: the human 00:24 UTC (flow-lead): lowered to low from the medium review
