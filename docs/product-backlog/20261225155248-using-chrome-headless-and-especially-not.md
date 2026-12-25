---
created: 2026-12-10 16:16:11+00:00
status: doing
priority: low
tags: [enh, ux, pause, review-analysis-done]
---

# Using Chrome, headless and especially not headless, should need far fewer approvals from the human (ways-of-working part)

- **This item:** the part of arch item 161611 whose files moved to fx-agentic-wow
- **How it was split** (005139 list): the chrome-driving skill moved; the miha and mito code stays
- **The original text follows unchanged;** the harness part stays in arch

## The human's words

- 2026-12-10 16:16+00:00: "can you file a [high priority] improvement to reduce the number of approvals by me that are required when using Chrome headless, and especially non-headless?"


## The problem

- The Chrome tools (`chrome-open`, `chrome-act`, `chrome-read`, `chrome-screenshot`, `chrome-tabs`, `chrome-close`) and `render-web-page` always run outside the sandbox, and ask the human y/N on many calls.
- Driving a page in the signed-in Chrome takes many calls, so the human approves again and again.


## The change

- Cut the approvals the human must give, headless and above all in the signed-in (not headless) Chrome.
- Keep security in the harness: whatever replaces a y/N must be enforced in code (for example an approval that covers a site or a task, or reads that need none), never by an instruction.
- The repo tag `mito` (where the Chrome tools live) is a first guess; the analysis adds miha, macs or isos if the approvals change there.


## Plan

- Analyse, then the usual stages.
- 2026-12-11 03:53+00:00: arch/bli-161611-analyst: analysis started
- 2026-12-11 03:54+00:00: arch/bli-161611-analyst: analysis at docs/analyses/161611-fewer-chrome-approvals.md; recommends high
- 2026-12-11 03:56+00:00: gate: held for the human: it changes the approval gate (always his). Question: do A, B and C now (the read pass survives closing one tab; approve reads on a host at chrome-open; a per-host pass for render-web-page)? Defaults: yes to A, B, C; D, a new shipped config key [toolbox.chrome] read that skips the prompt for reads on public sites he names (default list: Wikipedia, docs.rs, GitHub public pages, developer.chrome.com), with render-web-page following it; E, link clicks unprompted: no, until D has run a week; G, phone approvals for Chrome: its own item. For the design: the review's notes F1 to F4 (recount per approval, link the 2026-11-29 lists design, query strings under C, the tab pass rule). Tags to become arch miha mitp mito misk (macs isos if B needs a button). Analyst recommends high, same as now
- 2026-12-11 04:07+00:00: the human 2026-12-11 12:06: 'With the whole using Chrome should use fewer approvals thing I'd be okay to put all that on hold for the time being.' Paused; A, B and C not decided.
- 2026-12-22 00:33+00:00: the human 00:24 UTC (flow-lead): lowered to low from the medium review

- Split: the harness part is arch item 161611
