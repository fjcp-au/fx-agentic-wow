---
created: 2026-12-17 19:28:07+00:00
status: doing
priority: high
tags: [bug, crossing, arch, misk, needs-human, review-analysis-done]
---

# pbl-tools takes no edit lock, so its writes can overwrite each other's and the queue tools' changes

## Where it came from

- Split out of 175829 (a tag lost to a concurrent write) by its designer, 2026-12-18, as lead-arch asked (19:24 UTC)
- 175829 fixes the queue tools' side; this is the rest of its Done when: no item write overwrites another's change unseen


## Problem

- `pbl-tools` reads the whole backlog, changes the item, then replaces the item file and `_index.md`, with no lock
- So two direct `pbl-tools` edits, or one and a queue-tool write, can each lose the other's change, silently
- The human, 2026-12-17 10:33+00:00: a silent overwrite is "the worst kind of deleting something" (macrospace `AGENTS.md`, "Never lose work")


## Waits on the human

- **Should fx-pbl-tools take the queue tools' item edit lock for each edit?** Recommendation: yes
- It changes fx-pbl-tools, which no agent edits without his word


## Done when

- Every `pbl-tools` write holds the same lock as arch's `item_lock`, from its read to its save
- arch hands its held lock down to `pbl-tools`, so the queue tools' re-read and write stay one step
- The contract and the order (arch first) are in [175829's design, "Step 2"](../designs/z_archive/2026-12-18-175829-tag-lost-concurrent-write-design.md)
- Two threads, one direct `pbl-tools tags --add` and one `queues.py needs-human`, repeated: no run loses a tag


## Plan

- 2026-12-17 19:28+00:00: filed by arch/bli-175829-designer; analysis is 175829's ([analysis](../analyses/z_archive/175829-tag-lost-concurrent-write.md)); the contract is in [175829's design, "Step 2"](../designs/z_archive/2026-12-18-175829-tag-lost-concurrent-write-design.md); held for the human's yes
- 2026-12-17 19:32+00:00: arch/bli-175829-design-reviewer: 175829's Step 2 is a sketch; this item's design owns the contract and must cover S1-S4 of [175829's design review](../reviews/z_archive/2026-12-18-175829-design-review.md): misk's copy installed before the fx-pbl-tools release, file_with_pbl's hand-down, a bounded lock wait in pbl-tools, PBL_TOOLS_LOCK_FD in one home
- 2026-12-18 00:43+00:00: 2026-12-18 00:47+00:00, lead-arch: needs-human waits on the human's OK for an agent to change fx-pbl-tools so it takes item-edits.lock (fx-pbl-tools is outside the macrospace, and no agent edits it without his OK; the human's question from 175829). Asked now, recommending yes.
- 2026-12-18 00:44+00:00: the human, 2026-12-18 00:49+00:00, asked whether an agent may change fx-pbl-tools to take item-edits.lock: 'No, but let's bundle up a whole bunch of PBL tool changes and then I will take it to PBL Tools, the engineer there, and make it together with them.' So this waits, flagged, for the pbl-tools list (see the new item for it); the human takes the list to fx-pbl-tools himself.
- 2026-12-18 05:14+00:00: the human 13:14: paused, as is anything that changes fx-pbl-tools ("anything to do with FXPBL tools making changes to that we should pause those")
- 2026-12-18 05:29+00:00: the human (13:29): paused item in design-todo back to review-analysis-done
- 2026-12-22 01:27+00:00: the human answer (flow-lead) 12:27: lower top to high, and unpause ("y high but not paused"); his 2026-12-18 00:49+00:00 word stands: no agent changes fx-pbl-tools without his OK, so the needs-human flag stays until he gives it
- 2026-12-26 03:55+00:00: wow/lead: the human's yes to moving the pbl half to fx-pbl-tools' own backlog: its 035251 (every write takes the edit lock, and can run under a caller's); this item keeps only the board's half, handing its held lock down, which waits on that
