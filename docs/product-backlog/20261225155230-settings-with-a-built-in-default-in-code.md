---
created: 2026-12-22 07:21:27+00:00
status: todo
priority: medium
tags: [imp, all, app-neither]
---

# Settings with a built-in default in code should come from config, and be an error when missing (ways-of-working part)

- **This item:** the part of arch item 072127 whose files moved to fx-agentic-wow
- **How it was split** (005139 list): `build-queue.py` moved; harness repos' settings stay
- **The original text follows unchanged;** the harness part stays in arch

## What

- Find the settings across the suite's repos that the code fills in with a built-in default or fallback when config doesn't give them (071843's large-tier effort default is one)
- For each: the shipped config file states the value, and the code treats a missing value it must know as an error that stops the start, saying which setting and which file
- The analysis lists them per repo, so each repo's part can be a child item


## Why

- The human's principle, now in the macrospace `AGENTS.md`, "A setting goes in an existing config file that fits"
- A silent fallback hides what the system really runs with (071843: the large tier's effort was set in config, but the code had its own default)


## The human's words

- 2026-12-22 07:21+00:00 (to Flow Lead, on 071843): "I would also prefer that we don't have, you know, defaults and fallbacks like that built into the code and they have to be specified in the config file. And if something that we must know is not specified in the config file, then that's an error."
- 2026-12-22 07:22+00:00 (to Flow Lead): "no no no that is a general rule. If it's not understood to be a general rule, then it should absolutely become a general rule. That's a directive from me. And that has been the case for a long, long time. We don't build config settings, defaults, etc. into the code. We make them explicit in the shipped config file and we require them to be set if they are needed to operate then we require them to be set in the config file and if they're not set in the config file then that is an error and we can't start until that's addressed."

Suggested priority: medium, because nothing is broken today; new code is held to the rule by review meanwhile


## Plan

- 2026-12-22 07:22+00:00: tech-lead: filed from the human's 18:21 principle; the rule went into the macrospace `AGENTS.md` at once, so reviewers flag new built-in defaults
- 2026-12-22 09:15+00:00: tech-lead: one instance found by 090533's analysis: misk safe-scripts/build-queue.py:242 falls back to DEFAULT_LIMIT (2) when the queue file has no limit; the sweep covers it
- 2026-12-22 10:38+00:00: tech-lead: the human, 21:18: built-in timing and limit values are fine in development tools (those that build and test the suite), not in production code; the sweep covers production code only, so the build-queue.py:242 default noted earlier is out of scope unless the human says otherwise
- 2026-12-23 14:49+00:00: priority medium (no-priority review, the human 01:37): the human's no-built-in-defaults directive; nothing broken today and review holds new code to it

- Split: the harness part is arch item 072127
