---
created: 2026-11-23 21:54:41+00:00
status: doing
priority: medium
tags: [job, all, needs-human, review-analysis-done]
---

# A human review of the whole suite's configuration (ways-of-working part)

- **This item:** the part of arch item 215441 whose files moved to fx-agentic-wow
- **How it was split** (005139 list): the roles' config files moved; the level configs and sandbox rules stayed
- **The original text follows unchanged;** the harness part stays in arch

The human, 2026-11-23 21:54+00:00: split from [[20261107022604-human-code-review]]. A human review of the whole suite's configuration: every config file at each level (user, macrospace, microspace, the shipped defaults), the sandbox rules, the curated script tiers, the AGENTS.md and rules files, and how they layer.

- Related: `220019` (review the sandbox rules and the script tiers), misk's `review/config` branch (`213656`, a config survey from 2026-11-19)
- **Grouped with this review** (the human, 2026-12-11 04:00+00:00: "we've got items around reviewing the configuration in general, so let's just group them together"):
  - [081824](20261207081824-shipped-defaults-allow-roles-and-local-folders.md): agents may write roles/ and the .local folders; on hold, since its plan opens roles/ with only a deny on each role's config.toml, against the 2026-12-09 rule
  - [115933](20261209115933-worktree-sandbox-protection.md): files protected in a microspace root are editable in its worktrees
  - [142353](z_archive/20261209142353-every-config-file-should-be.md): every config file named for what it configures
  - [040729](20261121040729-deterministic-vs-instructions.md): what must be enforced deterministically, and what left to instructions


## The human's words

- 2026-11-23 21:54:25+00:00 (excerpt): "Can you split 2604 into two? One is human code review of the whole suite's configuration, and then the other one is a proper human code review of the whole suite."


## Plan

- 07:22 UTC (the human): status waiting, on the human
- 2026-12-06 10:25+00:00: the human, 10:24 UTC: understood, no analysis needed; held at analyse done until he moves it on
- 2026-12-06 11:05+00:00: gate: for the human: a job for you (a human review of the suite's configuration): start it now, or leave it parked?
- 2026-12-23 15:09+00:00: the human (02:03, to flow-lead): the config review is not finished; keep this open with him (stays needs-human)

- Split: the harness part is arch item 215441
