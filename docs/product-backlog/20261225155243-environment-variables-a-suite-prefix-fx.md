---
created: 2026-11-29 01:43:13+00:00
status: doing
priority: low
tags: [enh, ux, all, code-todo]
---

# Environment variables: a suite prefix (FX_AGENTS_ or similar) instead of MICA_ (ways-of-working part)

- **This item:** the part of arch item 014313 whose files moved to fx-agentic-wow
- **How it was split** (005139 list): Harness code stays; misk-1 edits moved skills, rules and scripts, and arch-2 moved roles
- **The original text follows unchanged;** the harness part stays in arch

## Description

The human, 2026-11-29 01:43+00:00: not urgent, for later.

- The variables the suite sets (`MICA_MICROSPACE`, `MICA_MICROAGENT`, and the rest of the path-forms clean-up's set) are the suite's, not MICA's alone, so they take a suite-wide prefix, likely `FX_AGENTS_`
- The old `MICA_` names stay as aliases for a release or two
- Best done with, or after, the path-forms clean-up and 052737 (our own environment variables), so the names change once


## The human's words

- 2026-11-29 01:43+00:00: "As an aside, can you make a medium priority UX enhancement to change the use of MICA, MICA, for example, as a prefix in these environment variables to probably FX agents or something like that? It's not at all urgent, it's a do-labor thing, but just note it down please."


## Plan

- Design (with 014814 and 013924), by arch/designer-43: [path forms and environment variables]($/docs/z_archive/2026-12-02-path-forms-and-env-design.md); FX_AGENTS_ for the path and identity set only; author's cogency pass done, awaiting review
- 2026-12-02 04:56+00:00: design and cogency reviews by arch/designer-44: passes with fixes; D7's config rewrite should move to the switch stage, by commit (every repo's config.toml is git-tracked); scki and mics missing; the scopes must open $(microspace)/ links first. Findings: [design review]($/docs/z_archive/2026-12-02-path-forms-and-env-design-review.md), [cogency]($/docs/z_archive/2026-12-02-path-forms-and-env-cogency-recommendations.md)
- 2026-12-02 05:01+00:00: path forms design revised on arch/designer-44's design and cogency reviews (docs/z_archive/2026-12-02-path-forms-and-env-design-review.md, docs/z_archive/2026-12-02-path-forms-and-env-cogency-recommendations.md): configs move by commit at the switch stage (step all-1), scki and mics added, the scopes open $(name)/ links before miha-2 and misk-1; arch/designer-43
- 2026-12-02 05:05+00:00: arch/reviewer: re-check of the path forms design at sha 829d69cff14a: one fix to go (P-1: all-1's config and script edits are read-only to agents, so one script with one approval; P-2: $(microspace)/ already expands, so the config half needn't wait); mail 20261202050532 to arch/designer-43
- 2026-12-02 05:08+00:00: path forms design revised on arch/reviewer's re-check (20261202050532-arch-arch): D7 is now one script run by arch (step arch-1) with the human's one approval, as no agent can edit .microspace/config.toml; the forms list fixed; fallback contact arch/leadarch (arch/designer-43)
- 2026-12-02 05:09+00:00: arch/reviewer re-check of the path forms design: passes
- 2026-12-02 05:22+00:00 (arch/designer-37): this item's design is in the day's cross-design check, docs/z_archive/2026-12-02-design-conflicts.md, with leadarch's call on each clash (order, merged steps, who changes what).
- Analysis by arch/analyst-2 (with 014814, 013924): docs/analyses/014814-path-forms-and-env.md
- 2026-12-06 10:27+00:00: analysis reviewed by arch/reviewer-5: docs/reviews/2026-12-06-path-forms-and-env-analysis-review.md; matches the design; two small fixes, no re-check; review: passed
- 2026-12-06 11:05+00:00: gate: analysis passed: clear, and matches the human's words; the path forms design passed review on 2 Dec, so to the design gate (D1 to D8 and the timing question), still flagged
- 2026-12-06 11:08+00:00: gate: for the human: path forms design: take D1 to D8's defaults (FX_AGENTS_ prefix; $/, $(home)/ and MS go; old names stop on your word), and start the add stage now?
- 2026-12-06 11:19+00:00: the human (11:15 UTC): take D1 to D8's defaults and start the add stage now; 'we can always come back to that later'
- Child (miha): [112360](20261206112360-environment-variables-a-suite-prefix.md)
- Child (mitp): [112361](z_archive/20261206112361-environment-variables-a-suite-prefix.md)
- Child (mito): [112362](20261206112362-environment-variables-a-suite-prefix.md)
- Child (maha): [112363](20261206112363-environment-variables-a-suite-prefix.md)
- Child (misk): [112364](20261206112364-environment-variables-a-suite-prefix.md)
- Child (macs): [112365](20261206112365-environment-variables-a-suite-prefix.md)
- Child (isos): [112366](20261206112366-environment-variables-a-suite-prefix.md)
- Child (scki): [112367](20261206112367-environment-variables-a-suite-prefix.md)
- Child (micl): [112368](20261206112368-environment-variables-a-suite-prefix.md)
- Child (milo): [112369](z_archive/20261206112369-environment-variables-a-suite-prefix.md)
- Child (mipy): [112370](z_archive/20261206112370-environment-variables-a-suite-prefix.md)
- Child (mics): [112371](z_archive/20261206112371-environment-variables-a-suite-prefix.md)
- Child (nmcp): [112372](z_archive/20261206112372-environment-variables-a-suite-prefix.md)
- Child (navi): [112400](z_archive/20261206112400-environment-variables-a-suite-prefix.md)
- Child (mama): [112401](z_archive/20261206112401-environment-variables-a-suite-prefix.md)
- 2026-12-06 15:12+00:00: parent re-synced to its least advanced child (150350)
- 2026-12-22 00:32+00:00: the human 00:24 UTC (flow-lead): lowered to low from the medium review

- Split: the harness part is arch item 014313
