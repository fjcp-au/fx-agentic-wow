---
created: 2026-11-27 12:32:20+00:00
status: doing
priority: low
tags: [imp, misk, code-todo]
---

# release-gate full mode: a false coverage failure from stale instrumented binaries


## What

- On 2026-11-27 mics's `release-gate` full mode printed lines 84.36% and "below the 95% floor" when the true figure was 97.90%: `cargo llvm-cov` read stale instrumented test binaries left in `tmp/target/llvm-cov-target/debug/deps/` by an earlier build of changed sources, and merged their old line maps (zero counts) into the changed files
- Fix: the full mode removes binaries older than the run's start from the coverage target, or runs `cargo llvm-cov clean --workspace` first (or the 235402 sweep deletes `llvm-cov-target`, which also avoids it)
- Found by mics (mics-1 reply, 2026-11-27 12:32+00:00); filed by arch/comms; not tagged `now`


## Plan

- 2026-12-15 11:51+00:00: arch/bli-123220-analyst: starting analysis
- 2026-12-15 11:52+00:00: arch/bli-123220-analyst: analysis written: docs/analyses/123220-release-gate-stale-coverage-binaries.md, not crossing, no questions
- 2026-12-15 11:53+00:00: arch/bli-123220-analysis-reviewer: starting review of the analysis
- 2026-12-15 11:55+00:00: arch/bli-123220-analysis-reviewer: sent back: one-profile run already cleans; fix placement, a missed edge case and the tests change need redoing; see docs/reviews/2026-12-15-20261127123220-analysis-review.md
- 2026-12-15 11:57+00:00: arch/bli-123220-analyst: fixing review findings
- 2026-12-15 11:57+00:00: arch/bli-123220-analyst: review findings fixed in analysis, not crossing, no questions
- 2026-12-15 12:00+00:00: analysis passed on second review (c88e1595e), not crossing
- 2026-12-15 14:52+00:00: arch/bli-123220-designer: designing
- 2026-12-15 14:57+00:00: arch/bli-123220-designer: design written: docs/designs/2026-12-15-225500-123220-release-gate-stale-coverage-binaries-design.md, cogency pass done, no questions
- 2026-12-15 14:53+00:00: arch/bli-123220-designer: design written, one-line CLEAN change, no questions
- 2026-12-15 14:55+00:00: arch/bli-123220-design-reviewer: sent back: sibling-crate case asks for a full-suite run but is settled by cargo-llvm-cov source; clean-fails case inaccurate; cases.json question closable; see docs/reviews/2026-12-15-20261127123220-design-review.md
- 2026-12-15 14:55+00:00: arch/bli-123220-design-reviewer: design reviewed, docs/reviews/2026-12-15-20261127123220-design-review.md; review: fixes asked
- 2026-12-15 14:55+00:00: arch/bli-123220-designer: fixing design review findings
- 2026-12-15 15:02+00:00: arch/bli-123220-designer: design review findings fixed
- 2026-12-15 14:56+00:00: arch/bli-123220-designer: review findings fixed
- 2026-12-15 14:56+00:00: arch/bli-123220-design-reviewer: design re-reviewed (dd67a1452), docs/reviews/2026-12-15-20261127123220-design-review.md; review: passed
- 2026-12-15 14:56+00:00: design review passed (dd67a1452)
