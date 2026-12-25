---
created: 2026-10-26 20:48:44+00:00
status: doing
priority: low
tags: [imp, all, review-analysis-done, needs-human]
---

# Reconcile the secondary laptop's config, rules, skills and AGENTS.md files with the primary laptop's (ways-of-working part)

- **This item:** the part of arch item 204844 whose files moved to fx-agentic-wow
- **How it was split** (005139 list): shared rules and skills moved to fx-agentic-wow; machine config and microspace files stayed
- **The original text follows unchanged;** the harness part stays in arch

Moved from fx-microharness's backlog (commit `17bd788`).

#enhancement #human

From fx-microharness here on the primary laptop, fx-microharness on the secondary laptop, and fx-macro-agent --- into one reconciled set. fx-macro-agent has had some good clean-up recently, so treat it as the leading source; do not lose its improvements when folding the others in. Expand the sweep to the skills and rules too (~/.config/fx-microharness/rules/ and skills/ on each machine, plus the microspace-level ones): reconcile across machines and across micro vs macro, and move anything machine- or microspace-independent up to global


## Merged in: Consolidate AGENTS.md rules across projects ([[20261026204030-consolidate-agents-md-rules-across]])

Moved from fx-macroscope's backlog (commit `1f6744a`).

- Review the per-project `$$/AGENTS.md` files together
- Promote universal rules to the user level; keep project files project-specific
- The human (2026-11-07): still worth doing, medium (the secondary laptop and fx-macro-agent)


## Top priority (the human, 2026-11-10)

- The human raised it to top: reconcile the secondary laptop's config, rules, skills, etc. with the primary laptop's
- **What to compare on each machine** (the config dotdir is now `~/.config/fx-microagent/`):
  - `config.toml`: providers, `[toolbox]` rules, including the credential denies added on the primary laptop on 2026-11-10;
  - `AGENTS.md` and `rules/`;
  - `skills/` and the curated scripts (`safe-scripts/`, `unsafe-scripts/`);
  - each microspace's `$$/AGENTS.md`.
- **Never copied:** `secrets/`; and machine-specific values (paths, providers only one machine has, such as the secondary laptop's Portkey) are kept per machine
- **The aim:** what's the same on both machines lives in one shared place (fx-microskills, now installed from its releases on the secondary laptop); each machine's `config.toml` keeps only what is truly its own
- **How:** the secondary laptop has no source checkouts, so its AI gathers its files and reports the differences (the human carries them over, or they come by a repo), and arch reconciles them here; first update the secondary laptop with `fx-agents-install --all` ([[20261110074206-work-devices-setup]])


## The human's words

- 2026-11-10 07:46:19+00:00: "is a top priority? Can you put reconciling the secondary laptops config rules skills, et cetera?"
- 2026-11-11 11:10:08+00:00 (excerpt): "first of all do those top items except for reconciling the secondary laptops config"
- 2026-11-15 22:40:35+00:00 (excerpt): "don't worry about MISC don't worry about the secondary laptop for now"


## Merged in: [[20261123224120-work-laptop-old-skills]]

- **Merged:** 2026-12-22, on the human's yes to the medium-priority review (`docs/analyses/2026-12-22-medium-priority-review.md`)
- **Its problem:** a job for the human: once misk 1.20.0 (the fx-rea-ai skills, item 220953) is installed on the secondary laptop, check that its old fx-rea-ai-skills copies, and the `skills.local/` and `rules.local/` symlinks to them, are gone; he thinks they may already be
- **What is left, and is this item's step:** that check, on the same visit to the secondary laptop as the reconcile


## Plan

- 07:31 UTC (the human): status waiting, on the human
- 2026-12-06 10:07+00:00: analysis: docs/analyses/20261026204844-reconcile-work-laptop-config.md (analyst-3)
- 2026-12-06 10:12+00:00: analysis reviewed by arch/reviewer-3: docs/reviews/2026-12-06-reconcile-work-laptop-config-analysis-review.md; review: fixes asked
- 2026-12-06 10:19+00:00: analysis re-checked by arch/reviewer-3: docs/reviews/2026-12-06-reconcile-work-laptop-config-analysis-review.md; review: passed
- 2026-12-06 11:05+00:00: gate: for the human: still wanted, as a one-time compare (option A); and can an agent reach the secondary laptop now? yes or no, and reachable or not
- 2026-12-22 00:34+00:00: the human 00:24 UTC (flow-lead): lowered to low from the medium review
- 2026-12-22 00:47+00:00: Merged in 224120: medium-priority review (docs/analyses/2026-12-22-medium-priority-review.md), the human's yes 2026-12-22 00:23+00:00; what each adds is in this item's Merged in section

- Split: the harness part is arch item 204844
