---
created: 2026-11-29 01:48:14+00:00
status: doing
priority: medium
tags: [enh, ux, code-todo]
---

# Path forms and environment variables: one consistent set ($(microspace), $(microagent), $(microagent-config), aliases) (ways-of-working part)

- **This item:** the part of arch item 014814 whose files moved to fx-agentic-wow
- **How it was split** (005139 list): Same design as 014313: moved skills, rules and roles name `$/`, `MS` and `MICA_AGENT_TMP`
- **The original text follows unchanged;** the harness part stays in arch

## Description

The human and arch/macrolead, 2026-11-29 09:39 to 01:48 UTC. Agreed shape; not yet designed or started.

**Path forms** (primary, then the allowed aliases):

| Primary                 | Aliases             | Means                                               |
| ----------------------- | ------------------- | --------------------------------------------------- |
| `/`                     |                     | filesystem root                                     |
| `$(user)/`              | `~/`, `$(home)/`    | the user's home directory                           |
| `$(user-config)/`       |                     | `$(user)/.config/fx-agents/`                        |
| `$(user-state)/`        |                     | `$(user)/.local/state/fx-agents/`                   |
| `$(user-cache)/`        |                     | `$(user)/.cache/fx-agents/`                         |
| `$(macrospace)/`        |                     | the macrospace root                                 |
| `$(macrospace-config)/` |                     | `$(macrospace)/.macrospace/`                        |
| `$(microspace)/`        | `$/` (until 013924) | the microspace root                                 |
| `$(microspace-config)/` |                     | `$(microspace)/.microspace/`                        |
| `$(microagent)/`        |                     | the folder the agent's package sits in (its "home") |
| `$(microagent-config)/` |                     | the agent's `<name>.agent/` package                 |
| `$(microagent-tmp)/`    | `$(tmp)/`           | the agent's temp dir, `$(microspace)/tmp/<stamp>/`  |
| `$(microagent-id)`      |                     | the agent's id (stamp and slug); a part of a path   |

**Environment variables:** one per form, `MICA_X_Y` for `$(x-y)` (the prefix itself is 014313's): `MICA_USER`, `MICA_USER_CONFIG`, `MICA_USER_STATE`, `MICA_USER_CACHE`, `MICA_MACROSPACE`, `MICA_MACROSPACE_CONFIG`, `MICA_MICROSPACE` (was `MICA_MICROSPACE_ROOT`; `MS` until 013924), `MICA_MICROSPACE_CONFIG` (was `MICA_MICROSPACE_DOTDIR`), `MICA_MICROAGENT` (was `MICA_HOME`), `MICA_MICROAGENT_CONFIG` (new), `MICA_MICROAGENT_TMP` (was `MICA_AGENT_TMP`), `MICA_MICROAGENT_ID` (was `MICA_AGENT`); the old names stay as aliases for a release or two

- **`MICA_TRANSFER_DIR` becomes test-only** (the human, 09:48): nothing outside miha's tests sets it (no config on this machine either); the transfer folder is always `$(microspace-config)/transfer/`
- **Why `$(microagent-config)/`:** a sandbox rule can name the agent's own package, for the package protection that 085050's registry design tried to do with a registry (the human dislikes central registries)
- **Agree with 052737** (our own environment variables) before building, so the names change once
- **Later, separately:** 013924 (phase out `$/`), 014313 (a suite prefix instead of `MICA_`)


## The human's words

- 2026-11-29 01:39+00:00: "therefore should have dollar sign brackets agent and dollar sign brackets agent config. So the agent would probably be the directory that the agent is in and the agent config would be the dot agent package and directory, if that makes sense.Then the environment variables. So Yeah, we probably need to clean up the environment variables so that the environment variables are similarly similarly you know reflect what we've just said in terms of the dollar sign bracket variables."
- 2026-11-29 01:42+00:00: "And an allowed alias for $rackets user would also be tilde slash.An allowed alias for microspace would be $ for the time being.And an allowed alias for microagent-tmp would be TMP.Can you re-give me re-show me the table of path forms and environment variables please with those changes made?"
- 2026-11-29 11:55+00:00: "Just checking that the environment variables for things like the paths, they will stay, right? The dollar sign bracket items in the config files and their corresponding environment variables will stay. We're not talking about those when we talk about replacing our own environment variables, right? Or dropping environment variables."


## Merged in: [[20261129013924-phase-out-dollar-slash]], with its children 112356, 112358 and 112359

- **Merged:** 2026-12-22, on the human's yes to the medium-priority review (`docs/analyses/2026-12-22-medium-priority-review.md`)
- **Its problem:** `$/` is confusing beside `$(microspace)/` (the human, 2026-11-29 01:39+00:00: "I feel like we can phase out that dollar sign slash notation. It's just getting confusing")
- **What it asked for:** once this item has added `$(microspace)/` beside `$/`, make `$(microspace)/` the one form: the system prompt, the docs, the skills, the turn context's `[cwd: ...]`, the tools' path display and the shipped config move to it; `$/` keeps working for old config and mail, with a warning, then goes; the shell's `MS` goes with it
- **Its design:** the same as this item's, `docs/z_archive/2026-12-02-path-forms-and-env-design.md`: `$/` goes at its remove stage; the human took D1 to D8's defaults on 2026-12-06 11:15+00:00, with the old names stopping on his word
- **Its children:** 112356 (miha), 112358 (mito) and 112359 (misk) had no text of their own; mitp's (112357) was archived; 112358 was waiting on mitp's release
- **What is left, and is this item's step:** the remove stage, after the add stage, on the human's word: each repo's part goes to this item's own child for that repo (112402 miha, 112404 mito, 112406 misk)


## Plan

- The human agreed (01:54 UTC): $(microagent-tmp)/ stays at $(microspace)/tmp/<id>/; an agent's tools read all of their own package and write nothing in it; per-agent config overrides deferred to 015408
- Design (with 013924 and 014313), by arch/designer-43: [path forms and environment variables]($/docs/z_archive/2026-12-02-path-forms-and-env-design.md); FX_AGENTS_ prefix, three stages (add, switch, remove); author's cogency pass done, awaiting review
- 2026-12-02 04:56+00:00: design and cogency reviews by arch/designer-44: passes with fixes; D7's config rewrite should move to the switch stage, by commit (every repo's config.toml is git-tracked); scki and mics missing; the scopes must open $(microspace)/ links first. Findings: [design review]($/docs/z_archive/2026-12-02-path-forms-and-env-design-review.md), [cogency]($/docs/z_archive/2026-12-02-path-forms-and-env-cogency-recommendations.md)
- 2026-12-02 05:01+00:00: path forms design revised on arch/designer-44's design and cogency reviews (docs/z_archive/2026-12-02-path-forms-and-env-design-review.md, docs/z_archive/2026-12-02-path-forms-and-env-cogency-recommendations.md): configs move by commit at the switch stage (step all-1), scki and mics added, the scopes open $(name)/ links before miha-2 and misk-1; arch/designer-43
- 2026-12-02 05:05+00:00: arch/reviewer: re-check of the path forms design at sha 829d69cff14a: one fix to go (P-1: all-1's config and script edits are read-only to agents, so one script with one approval; P-2: $(microspace)/ already expands, so the config half needn't wait); mail 20261202050532 to arch/designer-43
- 2026-12-02 05:08+00:00: path forms design revised on arch/reviewer's re-check (20261202050532-arch-arch): D7 is now one script run by arch (step arch-1) with the human's one approval, as no agent can edit .microspace/config.toml; the forms list fixed; fallback contact arch/leadarch (arch/designer-43)
- 2026-12-02 05:09+00:00: arch/reviewer re-check: P-1 fixed (one script at arch-1, one approval); design passes
- 2026-12-02 05:22+00:00 (arch/designer-37): this item's design is in the day's cross-design check, docs/z_archive/2026-12-02-design-conflicts.md, with leadarch's call on each clash (order, merged steps, who changes what).
- Analysis by arch/analyst-2 (with 013924, 014313): docs/analyses/014814-path-forms-and-env.md (outcomes clear; MICA_MICROAGENT_CONFIG shipped since the design; needs-human D1 to D8 and timing; then code, add stage)
- 2026-12-06 10:27+00:00: analysis reviewed by arch/reviewer-5: docs/reviews/2026-12-06-path-forms-and-env-analysis-review.md; matches the design; two small fixes, no re-check; review: passed
- 2026-12-06 11:05+00:00: gate: analysis passed: clear, and matches the human's words; the path forms design passed review on 2 Dec, so to the design gate (D1 to D8 and the timing question), still flagged
- 2026-12-06 11:08+00:00: gate: for the human: path forms design: take D1 to D8's defaults (FX_AGENTS_ prefix; $/, $(home)/ and MS go; old names stop on your word), and start the add stage now?
- 2026-12-06 11:19+00:00: the human (11:15 UTC): take D1 to D8's defaults and start the add stage now; 'we can always come back to that later'
- Child (miha): [112402](20261206112402-path-forms-and-environment-variables.md)
- Child (mitp): [112403](20261206112403-path-forms-and-environment-variables.md)
- Child (mito): [112404](20261206112404-path-forms-and-environment-variables.md)
- Child (maha): [112405](20261206112405-path-forms-and-environment-variables.md)
- Child (misk): [112406](20261206112406-path-forms-and-environment-variables.md)
- 2026-12-06 15:12+00:00: parent re-synced to its least advanced child (150350)
- 2026-12-22 00:47+00:00: Merged in 112356, 112358, 112359, 013924: medium-priority review (docs/analyses/2026-12-22-medium-priority-review.md), the human's yes 2026-12-22 00:23+00:00; what each adds is in this item's Merged in section
- Child (arch): [064425](20261222064425-path-forms-and-environment-variables.md)

- Split: the harness part is arch item 014814
