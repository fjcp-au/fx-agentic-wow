---
created: 2026-11-24 02:02:32+00:00
status: doing
priority: low
tags: [imp, all, needs-human, review-design-done, crossing]
---

# Define the security boundary clearly: the sandbox and the harness enforce it, instructions never do (ways-of-working part)

- **This item:** the part of arch item 020232 whose files moved to fx-agentic-wow
- **How it was split** (005139 list): the macrospace `AGENTS.md` moved; the new doc is arch's
- **The original text follows unchanged;** the harness part stays in arch

## Idea

The human, 2026-11-24 02:02+00:00:

- **Where the boundary is:** the security boundary is the sandbox and the harness. Instructions (`AGENTS.md`, `MEMORY.md`, rules, skills, prompts) are never part of it: they guide an agent, but nothing depends on an agent obeying them.
- **Two zones:**
  - **the green zone**, which AIs may edit freely: anything whose change can't widen what an agent can reach. Instructions and memory at every level, docs, the repo's code inside the sandbox.
  - **the protected zone**, which AIs never edit: whatever decides what the sandbox allows or what runs outside it. The `[toolbox]` rules, the curated scripts and their tiers, the harness's binaries and settings, `secrets/`, the audit log.
- **The test for a path:** if an AI could change it, could the change get code run, or a file reached, outside the sandbox without the human's approval? If yes, the path is protected.


## To do

- Write the concept down in the architecture docs: the two zones, the test, and which paths fall in each.
- Check the suite against it, and list where it fails today:
  - the reported scripts that run repo code (S6 of 20261120220019);
  - writable `[toolbox]` config;
  - the planted links (20261124013341, 20261124015958);
  - the curated-script directories.
- Use it as the rule when deciding a new allow or a new script tier.


## Plan

- 2026-11-24 02:03+00:00: filed (priority not named)
- 2026-11-24 06:18+00:00: the human: two kinds of rule: ways of working (instructions; AIs are trusted to follow them; AI code review is one, for quality) and security (enforced only by deterministic code in the harness and sandbox). Find the term he used earlier for the second
- 2026-12-15 10:54+00:00: arch/bli-020232-analyst: starting analysis
- 2026-12-15 10:55+00:00: arch/bli-020232-analyst: analysis: docs/analyses/020232-security-boundary-concept.md; one Y/N for the human on repo source
- 2026-12-15 10:55+00:00: arch/bli-020232-analysis-reviewer: review of the security boundary analysis started
- 2026-12-15 10:57+00:00: arch/bli-020232-analysis-reviewer: sent back: worktree gap stale (only miha's line now), 115933 not linked; concept.md link, S6 decided, semicolons; docs/reviews/2026-12-15-020232-analysis-review.md
- 2026-12-15 10:57+00:00: arch/bli-020232-analyst: fixing review findings
- 2026-12-15 10:58+00:00: arch/bli-020232-analyst: review findings fixed
- 2026-12-15 10:59+00:00: analysis passed (19c100d53)
- 2026-12-15 11:04+00:00: arch/bli-020232-designer: design started
- 2026-12-15 11:05+00:00: arch/bli-020232-designer: design: docs/designs/2026-12-15-190800-020232-security-boundary-concept-design.md; one Y/N for the human (repo source green), default Y; own cogency pass done
- 2026-12-15 11:06+00:00: arch/bli-020232-design-reviewer: arch/bli-020232-design-reviewer: design review started (9c1ca4fcc)
- 2026-12-15 11:08+00:00: arch/bli-020232-design-reviewer: sent back: build files writable in worktrees (decision wrong), xcode-test etc. also reach host, enforce column, .git row; docs/reviews/2026-12-15-020232-design-review.md; review: fixes asked
- 2026-12-15 11:09+00:00: arch/bli-020232-designer: fixing design review findings
- 2026-12-15 11:10+00:00: arch/bli-020232-designer: design fixed after review (all 7 findings); own cogency pass redone
- 2026-12-15 11:11+00:00: arch/bli-020232-design-reviewer: re-review of fbfda737d: 1-7 fixed; small fixes R1-R3 in docs/reviews/2026-12-15-020232-design-review.md; start refused at doing limit; review: fixes asked
- 2026-12-15 11:12+00:00: arch/bli-020232-design-reviewer: arch/bli-020232-design-reviewer: second re-review (d932a9a25)
- 2026-12-15 11:12+00:00: arch/bli-020232-design-reviewer: review passed (d932a9a25); docs/reviews/2026-12-15-020232-design-review.md; the human's Y/N on repo source still open; review: passed
- 2026-12-15 11:13+00:00: design passed; held for the human: record repo source and build files as green, routes to the host as one known gap (Y/N, default Y)
- 2026-12-15 11:49+00:00: held for the human: kept in the done stage until he answers

- Split: the harness part is arch item 020232
