---
created: 2026-12-05 13:44:50+00:00
status: doing
priority: low
tags: [imp, code-todo]
---

# The agents' local state should be copied nightly to a place Time Machine backs up (ways-of-working part)

- **This item:** the part of arch item 134451 whose files moved to fx-agentic-wow
- **How it was split** (005139 list): The script, service and report stay in arch; the watcher role folder moved
- **The original text follows unchanged;** the harness part stays in arch

## What the human said

- 2026-12-05 13:44+00:00: log it as its own item (option (b) of the 21:35 choice in [222117](z_archive/20261121222117-backup-exclusions.md))


## What should change

- Each night, copy what lives under `~/Development` but not in git to a folder Time Machine still backs up: each `.microspace/` and `.macrospace/` (agent histories, macromail, the `.local` files)
- So that [134450](20261205134450-tm-exclude-development.md), leaving all of `~/Development` out of Time Machine, loses nothing
- **To decide:** where it runs (a child of FXMacroscope, never a new LaunchAgent without the human's OK), and whether the `secrets` folders are copied


## Plan

- 2026-12-05 13:44+00:00: filed by arch/leadarch, high, later (the human)
- The human, 14:21: high to low before the move to stage queues, so it doesn't start ahead of next-wave items
- 2026-12-16 03:52+00:00: arch/bli-134451-analyst: starting analysis
- 2026-12-16 03:54+00:00: arch/bli-134451-analyst: analysis written; one question for the human on copying the secrets folders; arch only, not crossing
- 2026-12-16 03:55+00:00: arch/bli-134451-analysis-reviewer: analysis review started
- 2026-12-16 03:58+00:00: arch/bli-134451-analysis-reviewer: sent back: macromail mostly in git; Time Machine idle since 2026-11-22; disk is encrypted so plain Y; workers design not weighed (docs/reviews/2026-12-16-134451-analysis-review.md)
- 2026-12-16 03:59+00:00: arch/bli-134451-analyst: fixing review findings
- 2026-12-16 04:00+00:00: arch/bli-134451-analyst: review findings fixed; secrets decided Y; no question left
- 2026-12-16 04:02+00:00: arch/bli-134451-analysis-reviewer: re-review of bb3b7fbf0 started
- 2026-12-16 04:02+00:00: arch/bli-134451-analysis-reviewer: B1-B4 fixed; sent back for B5 (rsync note names Homebrew's 3.5.1 as macOS's; /usr/bin/rsync is openrsync) and F4-F7; see docs/reviews/2026-12-16-134451-analysis-review.md
- 2026-12-16 04:03+00:00: arch/bli-134451-analyst: fixing second review findings
- 2026-12-16 04:03+00:00: arch/bli-134451-analyst: second review findings fixed (rsync, disks, untracked mail)
- 2026-12-16 04:04+00:00: arch/bli-134451-analysis-reviewer: re-review of fc4faea4a started
- 2026-12-16 04:05+00:00: arch/bli-134451-analysis-reviewer: passed: B5 and F4-F7 fixed; line 132 garbled by the F7 merge, a note for the designer; see docs/reviews/2026-12-16-134451-analysis-review.md
- 2026-12-16 04:15+00:00: arch/bli-134451-designer: design written, docs/designs/2026-12-16-134451-nightly-copy-local-state-design.md; two decisions for the human with defaults (declared process needs his services.toml write; folder name); not yet reviewed
- 2026-12-16 04:05+00:00: arch/bli-134451-designer: design started
- 2026-12-16 04:06+00:00: arch/bli-134451-designer: design written; two decisions for the human with defaults
- 2026-12-16 04:10+00:00: arch/bli-134451-design-reviewer: sent back: worktrees engineer packages missed; exclude list != not-in-git.py; decisions 1-2 not the human's; see docs/reviews/2026-12-16-134451-design-review.md; review: fixes asked
- 2026-12-16 04:11+00:00: Secrets decision is the human's (security): lead-arch asked him 2026-12-16 12:11. Until he answers, design the copy WITHOUT .macrospace/secrets/, as one switch. The analysis's recorded Y does not stand.
- 2026-12-16 04:12+00:00: 2026-12-16 04:12+00:00: the human Y (ask-human, put by lead-arch): copy the secrets folders too; security decision, so his, not the 11:45 rule's. Told: Time Machine idle since 2026-11-22 05:55
- 2026-12-16 04:12+00:00: arch/bli-134451-designer: design fixes after review
- 2026-12-16 04:12+00:00: arch/bli-134451-designer: design fixed after review; one decision for the human (secrets, default no)
- 2026-12-16 04:14+00:00: arch/bli-134451-design-reviewer: re-review of f8fa0f85b: all fixed but R1, the arch/watcher check S3 relies on doesn't exist and isn't in Files; see docs/reviews/2026-12-16-134451-design-review.md; review: fixes asked
- 2026-12-16 04:29+00:00: arch/bli-134451-designer: fix R1
- 2026-12-16 04:30+00:00: arch/bli-134451-designer: R1 fixed: watcher rule listed in Files
- 2026-12-16 04:30+00:00: arch/bli-134451-design-reviewer: 07cd5efbf passed; correct the watcher log name to fx-agents-arch-nightly-state-copy.log (C1, no re-review); start refused, code todo full; see docs/reviews/2026-12-16-134451-design-review.md; review: passed

- Split: the harness part is arch item 134451
