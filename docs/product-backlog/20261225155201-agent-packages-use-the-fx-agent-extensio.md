---
created: 2026-12-01 01:56:48+00:00
status: doing
priority: medium
tags: [imp, all, code-todo]
---

# Agent packages use the .fx-agent extension, not .agent (ways-of-working part)

- **This item:** the part of arch item 015648 whose files moved to fx-agentic-wow
- **How it was split** (005139 list): Harness readers stay; the skills, `copy-from-downloads.py` and the queue retire code moved
- **The original text follows unchanged;** the harness part stays in arch

## What the human asked

- The human, 2026-12-01 01:56+00:00: change the agent package's extension from `.agent` to `.fx-agent`
- Priority and queue: medium, `next` (the human's words)


## Scope

- **The package folder:** `<slug>.agent/` becomes `<slug>.fx-agent/`, wherever it lives (an agent's home folder, beside a file agent's file, `z_archive/`)
- **The harness (miha)** writes and finds the new name
- **The readers:** every program that looks for `*.agent/`, mainly maha, macs, scki, isos, mitp's docs, mics, mito and mama
- **The git-ignore line:** `**/*.agent/conversation/` becomes `**/*.fx-agent/conversation/` in every repo and microspace
- **The sandbox rule** that no tool may write under `*.agent/` moves to the new name
- **Docs and the system prompt** (misk, miha): every mention of `.agent`
- **Migration:** existing packages are renamed automatically, at the first launch of the new harness, with no manual steps; nothing may lose its conversation
- **Back compatibility:** decide whether readers accept both names for a while, so an older app still finds the agents


## Plan

- 2026-12-01: filed; queued `next`; not started
- 2026-12-02 04:59+00:00: first design written, with the author's cogency pass: [2026-12-02-fx-agent-extension-design.md](../z_archive/2026-12-02-fx-agent-extension-design.md); not yet reviewed (arch/designer-37)
- Design and cogency review by arch/reviewer-2 (2026-12-02): fixes asked of arch/designer-37 by mail (readers first in two releases; test-suffix mapping; lock held across the rename; .gitignore line first; missed readers; D2 wording)
- 2026-12-02 05:09+00:00: arch/designer-37 revised the design for arch/reviewer-2's review (mail 20261202050347): readers first, in two releases; the test suffixes mapped for both names, and why; the rename holds the package's flock; the .gitignore line before the first rename; the readers checked and listed; D2's alternative replaced. Re-check asked of arch/reviewer-2
- arch/reviewer-2 second review of the design (sha c40961ea6e67): first-round findings taken; four small fixes asked (lock race on open, miha's own package, mitp-2 in the afters, test-suffix rule); findings in tmp/2026-12-01-200711+0800/015648-r2-findings.md
- 2026-12-02 05:10+00:00: design revised for arch/reviewer-2's second round (mail 20261202051010): MICA checks its path after locking and retries an empty Busy; miha renames before locking its own package; the second release's afters name mitp-2; the test suffixes fixed (arch/designer-37)
- arch/reviewer-2 third check (sha bbaaeec29381): the four fixes are in; passes the design and cogency reviews
- 2026-12-02 05:13+00:00: design passes arch/reviewer-2's design and cogency reviews (mail 20261202051308) (arch/designer-37)
- 2026-12-02 05:22+00:00 (arch/designer-37): this item's design is in the day's cross-design check, docs/z_archive/2026-12-02-design-conflicts.md, with leadarch's call on each clash (order, merged steps, who changes what).
- Analysis: [015648-fx-agent-extension.md](../analyses/015648-fx-agent-extension.md) (arch/analyst); design stands; asks the human why, and whether two releases are worth it
- 2026-12-06 10:27+00:00: analysis review (arch/reviewer-3): docs/reviews/2026-12-06-fx-agent-extension-analysis-review.md; Finder already shows .agent as a package, and D1 keeps the clash; review: fixes asked
- 2026-12-06 10:37+00:00: analysis re-check (arch/reviewer-3), sha a73c2ef9a5a0: fixes in (arch/analyst-3); review: passed
- 2026-12-06 11:25+00:00: gate: passed (take the defaults, the human 19:15): the human asked for the rename; D1 old .agent names read for good, D2 each repo's engineer commits its renamed agent.json in its next commit; the human may overrule
- 2026-12-06 11:42+00:00: leadarch: needs per-repo steps before code; waits below design's entrance (high, the human 19:39)
- 2026-12-06 15:51+00:00: design started
- 2026-12-06 15:52+00:00: design: docs/designs/2026-12-06-015648-fx-agent-extension-design.md updates the passed 2026-12-02 design (macs-3 added; steps per repo); awaiting review
- 2026-12-06 15:52+00:00: design done; to reviewer
- 2026-12-06 15:53+00:00: reviewer-7: design and cogency review of docs/designs/2026-12-06-015648-fx-agent-extension-design.md: macs-3 right; the split misses repos with only repo-1, repo-1's special lines and two changed Afters to state; docs/reviews/2026-12-06-015648-design-review.md; review: fixes asked
- 2026-12-06 15:54+00:00: review asked fixes F1-F3; back to designer
- 2026-12-06 15:54+00:00: design revised after review-7 (F1-F3); re-check asked
- 2026-12-06 15:54+00:00: reviewer-7: re-check of docs/designs/2026-12-06-015648-fx-agent-extension-design.md: F1-F3 and nit fixed; passes design and cogency reviews; docs/reviews/2026-12-06-015648-design-review.md; review: passed
- 2026-12-06 15:54+00:00: revised; re-check
- 2026-12-06 15:55+00:00: re-check passes (reviewer-7)
- 2026-12-06 15:55+00:00: gate: passed the update; the human asked for the rename; earlier defaults stand (D1 old .agent names read for good, D2 engineers commit renamed agent.json); designer's defaults taken: macs-3 (type.plist drops 'agent') waits for the rename release to be installed and relaunched; the sandbox deny on packages carries over to the new name, no new unsandboxed behaviour; split per repo at code

- Split: the harness part is arch item 015648
