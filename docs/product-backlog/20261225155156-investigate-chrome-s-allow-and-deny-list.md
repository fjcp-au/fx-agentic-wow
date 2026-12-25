---
created: 2026-11-20 21:27:44+00:00
status: doing
priority: medium
tags: [imp, needs-human, review-design-done, crossing]
---

# Investigate Chrome's allow and deny lists of hosts (ways-of-working part)

- **This item:** the part of arch item 212744 whose files moved to fx-agentic-wow
- **How it was split** (005139 list): the `chrome-driving` skill moved; the code, defaults and arch docs stayed
- **The original text follows unchanged;** the harness part stays in arch

- **The human, 2026-11-21:** "investigate the chrome allow/deny list of hosts"
- **What's there:** the read pass by host (exact lowercase hostname, no subdomain matching), the deny rules (which win even over an allowed host), the held cross-host navigation, and the shipped default deny list (misk's part), which the live test of 21 Nov did not exercise: it used explicit env values
- **To find out:** what the lists hold now and where each is set (shipped defaults, user, microspace, env); how they combine and which wins; whether exact-host matching is right for real sites (subdomains, `www.`, sign-in redirects through other hosts); what the default deny list should hold; how the human sees and edits them
- **Output:** a short report with a proposal for the human to decide; then the changes
- **Related:** Chrome driving `20261119221949`; typed `[toolbox.chrome]` `20261120083902`
- **Status:** filed only, not on the Now list, not started


## The human's words

- 2026-11-20 21:27:18+00:00: "push on with miha's chrome, and can you add a top prio BLI to investigate the chrome allow/deny list of hosts"


## Plan

- Investigation and tentative design in progress by mito/investigator: mito's tmp/2026-11-29-chrome-lists-design.md, to be copied to arch's docs/; check docs/plans/2026-11-29-reviews-and-investigations.md before starting another (macrolead)
- ri-inv-1 written: docs/z_archive/2026-11-29-chrome-lists-design.md (mito/investigator; allow only skips a new chrome-open, never the prompt; word it truthfully, mitp holds the deny list, miha refuses denied opens before the prompt); designer-15 reviewing (macrolead)
- docs/z_archive/2026-11-29-chrome-lists-design.md revised by mito/investigator after designer-15's design and cogency reviews; designer-15 re-checked: passes, ready for the human
- The human (02:05 UTC): to uber, after a tight rewrite of its design (bullets, short sentences; his verdict: far too much prose); now stays on until the rewrite is done
- chrome-lists design rewritten tight (arch/designer-3): 123 to 125 lines, 2321 to 1561 words
- arch/designer: strict style pass on [the Chrome lists design](../z_archive/2026-11-29-chrome-lists-design.md) (bullets, short cells, code locations to 'For the builders'); not committed
- Design style pass done by arch/designer; now off, uber on, back to todo, as the human asked (03:07 UTC)
- 07:23 UTC (the human): status waiting, on the human's read of the design
- 2026-12-06 09:59+00:00: analysis: docs/analyses/20261120212744-chrome-allow-deny-lists.md (analyst-3)
- 2026-12-06 10:03+00:00: analysis reviewed by arch/reviewer-3: docs/reviews/2026-12-06-chrome-allow-deny-lists-analysis-review.md; review: fixes asked
- 2026-12-06 10:07+00:00: analysis re-checked by arch/reviewer-3: docs/reviews/2026-12-06-chrome-allow-deny-lists-analysis-review.md; review: passed
- 2026-12-06 11:04+00:00: gate: passed analysis: clear, matches the human's ask (21 Nov); the Chrome lists design exists and passed review, so on to the design gate; its decisions B3, D2, F1 are the human's there
- 2026-12-06 11:25+00:00: gate: for the human (re-gated; still yours: it sets what the signed-in Chrome may reach): B3 (no) and D2 (later) taken; F1, deny the sign-in hosts, stops Microsoft sign-in everywhere, work sites too: yes or no?

- Split: the harness part is arch item 212744
