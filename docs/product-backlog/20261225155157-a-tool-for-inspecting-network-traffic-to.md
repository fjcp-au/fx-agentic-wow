---
created: 2026-11-22 23:57:23+00:00
status: doing
priority: medium
tags: [enh, needs-human, review-design-done, crossing]
---

# A tool for inspecting network traffic, to understand API flows (ways-of-working part)

- **This item:** the part of arch item 235723 whose files moved to fx-agentic-wow
- **How it was split** (005139 list): the general unsafe-script tier and tool-practice rule now live in fx-agentic-wow; arch's line stays
- **The original text follows unchanged;** the harness part stays in arch

## Problem

- Understanding an API flow (what a program or service sends and gets back) means guessing from docs and logs

## Wanted

- A way to see the requests and responses as they happen, like Charles Proxy or Little Snitch, or built on a MITM library (e.g. mitmproxy)
- For understanding API flows: the suite's own programs and the services they call

## To do first

- Research the options (Charles, Proxyman, Little Snitch, mitmproxy and its Python API): what each shows, TLS interception, cost, fit with the sandbox's proxy
- Decide: adopt one, or build a thin tool on a MITM library; add repo tags then

## The human's words

- 2026-11-22 23:57:14+00:00: "top priority idea, tool for inspecting network traffic, like charles proxy or little snitch, or MITM library, to allow understanding API flows"


## Plan

- 2026-11-22 23:57+00:00: filed (the human): top priority idea, not now
- Design in progress by designer-15 (td-des-3, after 012340): docs/2026-11-29-<slug>-design.md; check docs/plans/2026-11-29-tentative-designs.md before starting another (macrolead)
- td-des-3 written: docs/z_archive/2026-11-29-network-inspection-design.md and docs/investigations/2026-11-29-network-inspectors.md (designer-15); designer-16 to review (macrolead)
- designer-16's review (mail 20261128205014): must-fix 1 (mitmdump port reachable through the enforcing proxy), 2 (never decrypt platform.claude.com or the API hosts), 4 (drop D3's opt-in CA); designer-15 revising, then designer-16 re-checks those
- Revised by designer-15 (must-fixes 1, 2, 4 and the rest); designer-16 asked to re-check 1, 2, 4
- designer-16 re-check (sha 449f707487e1): must-fixes 1, 2, 4 pass; ready for the human (one nit for mito-1 being applied)
- The human (02:05 UTC): to uber, after a tight rewrite of its design (bullets, short sentences; his verdict: far too much prose); now stays on until the rewrite is done
- network-inspection design rewritten tight (arch/designer-3): 89 to 110 lines, 1353 to 1141 words
- arch/designer: strict style pass on [the network inspection design](../z_archive/2026-11-29-network-inspection-design.md) (bullets, short cells, code locations to 'For the builders'); not committed
- Design style pass done by arch/designer; now off, uber on, back to todo, as the human asked (03:07 UTC)
- 07:22 UTC (the human): status waiting, on the human's read of the design (queue unchanged: he moves it to now once the design is read)
- 2026-12-06 09:59+00:00: analysis: docs/analyses/20261122235723-network-inspection.md (analyst-3)
- 2026-12-06 10:05+00:00: analysis reviewed by arch/reviewer-3: docs/reviews/2026-12-06-network-inspection-analysis-review.md; review: fixes asked
- 2026-12-06 10:07+00:00: analysis re-checked by arch/reviewer-3: docs/reviews/2026-12-06-network-inspection-analysis-review.md; review: passed
- 2026-12-06 11:04+00:00: gate: passed analysis: matches the human's ask (23 Nov: understand API flows); the network inspection design passed review, so on to the design gate; Q0 and D1 to D5 are the human's there
- 2026-12-06 11:25+00:00: gate: for the human (re-gated; still yours: new unsandboxed behaviour): approve a new unsandboxed-only tool, `inspect-traffic-unsandboxed`, on mitmproxy, with a fresh CA per run trusted only by the inspected command (the design's defaults)?

- Split: the harness part is arch item 235723
