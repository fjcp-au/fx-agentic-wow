---
created: 2026-12-06 02:20:42+00:00
status: doing
priority: medium
tags: [imp, all, code-todo]
---

# Each repo, then the whole suite, should get an elegance review against the design philosophy (ways-of-working part)

- **This item:** the part of arch item 022042 whose files moved to fx-agentic-wow
- **How it was split** (005139 list): The sweeps are in harness repos; the coding role, `arch-reviewing-designs` skill and documents rule moved
- **The original text follows unchanged;** the harness part stays in arch

## The human's words

- 2026-12-06 02:20:39+00:00: "Also next wave medium priority is kind of an elegance review of each individual repo and then the overall suite."


## Merged in: [[20261206105216-harness-minimal-review]]

- **Merged:** 2026-12-22, on the human's yes to the medium-priority review (`docs/analyses/2026-12-22-medium-priority-review.md`)
- **Its problem:** the harness should hold only what must be in it: adopt the Flask approach, where the core gives just what's needed and most things are built on it, outside it
- **The human's words:** 2026-12-06 10:51+00:00: "something should only be in the harness if you can demonstrate why it should be in the harness"; for example, "making the PACER its own process or its own you know configurable tool kit"
- **What it asked for:**
  - review the whole suite (miha, maha, macs and the rest) for parts that could move out of the harnesses
  - for each part: where it lives now, why it might need to be there, and where it could go instead (see 082810, restart each part of the harness)
  - a short list of candidates, ranked by gain and risk, each to become an item of its own
  - an investigation first, no code
- **What is left, and is this item's step:** the test "stays in the harness only if we can show why" is one rule of this review, applied to miha and maha


## Plan

- 2026-12-06 02:20+00:00: filed at the human's word, medium priority, next wave. Review each repo against docs/design-philosophy.md (concepts that could be merged, revised or removed; features an existing one could do), then the suite as a whole. The findings become backlog items. (arch/leadarch)
- 2026-12-06 03:31+00:00 (the human): the focus shifts from growing the harness to simplifying it, and growing reach outside it (agents, memory, skills, rules, external tools); tools outside the harness as far as makes sense. Recorded in docs/design-philosophy.md, 'Where the suite grows now'. Remind the human of this when the next wave is planned (arch/leadarch)
- elegance review by arch/designer, cogency pass done, philosophy and layering checked, not yet reviewed: [2026-12-06-elegance-review.md](../z_archive/2026-12-06-elegance-review.md)
- design and cogency review by arch/reviewer-2: [review](../reviews/2026-12-06-elegance-review-review.md); the emergency fold and MamaProtocol's size are wrong, the editor-tools merge needs read-file to see the editor, and the state model must follow the menus redesign; review: fixes asked
- revised by arch/designer for arch/reviewer-2's findings (D1-D8, C1-C7, docs/reviews/2026-12-06-elegance-review-review.md): ranked by concepts, emergency row dropped, file-agent and MacromailSession claims corrected, two decisions added; re-review asked
- re-review by arch/reviewer-2 (sha 2ab0a206bf9a): [review](../reviews/2026-12-06-elegance-review-review.md); every finding addressed, two small nits left with the author; review: passed
- re-reviewed by arch/reviewer-2 (sha 2ab0a206bf9a), two nits fixed after: review: passed
- 2026-12-06 11:24+00:00: gate: passed (take the defaults, the human 19:15): the elegance review's defaults taken, incl. archive becomes a delete after 30 days, safe mode runs the known-good copy, --start-window dropped after a week with no 5-hour window; the human may overrule
- 2026-12-06 11:42+00:00: leadarch: the review's ranked list needs an item per change, designed; waits below design's entrance (high, the human 19:39)
- 2026-12-06 15:51+00:00: design started
- 2026-12-06 15:52+00:00: design: how the review becomes items (sweeps per repo, designed concept changes, two security items for the human, two ways of working): docs/designs/2026-12-06-022042-elegance-items-design.md (arch/designer-3); cogency pass done, philosophy and layering checked, not yet reviewed
- 2026-12-06 15:52+00:00: design done; to reviewer
- 2026-12-06 15:55+00:00: reviewer: design review docs/reviews/2026-12-06-022042-design-review.md; security items are the human's (ok); render-web-page and the prompt template unfiled, the Session rename unfiled, D1's hold timing: review: fixes asked
- 2026-12-06 15:55+00:00: review asked fixes F1-F3; back to designer-3
- 2026-12-06 15:55+00:00: design revised for arch/reviewer's F1 to F3, N1 to N3; re-review asked; review: fixes asked
- 2026-12-06 15:56+00:00: design ready; to reviewer
- 2026-12-06 15:56+00:00: reviewer: design re-review passed; nits N4 to N6 for the filer in docs/reviews/2026-12-06-022042-design-review.md: review: passed
- 2026-12-06 15:56+00:00: re-check passes (reviewer)
- 2026-12-06 15:57+00:00: gate: passed; matches the human's 10:20:39 ask; D1 taken: the two sandbox findings ([toolbox.links], the frozen policy for viewer, editor and shell processes) each become an item designed and flagged needs-human at its own design gate, so the human decides them there; D2 the review's defaults as taken at 19:24 stand; the work at this stage is filing the items the design lists; nits N4 to N6 to whoever files them
- 2026-12-22 00:47+00:00: Merged in 105216: medium-priority review (docs/analyses/2026-12-22-medium-priority-review.md), the human's yes 2026-12-22 00:23+00:00; what each adds is in this item's Merged in section

- Split: the harness part is arch item 022042
