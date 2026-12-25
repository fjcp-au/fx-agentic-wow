---
created: 2026-12-16 02:26:59+00:00
status: doing
priority: high
tags: [imp, crossing, code-todo, wow]
---

# Nothing checks who calls queue-controls (ways-of-working part)

- **This item:** the part of arch item 022701 whose files moved to fx-agentic-wow
- **How it was split** (005139 list): queue code moved; `queues.toml` move is arch's
- **The original text follows unchanged;** the harness part stays in arch

Split from 145821 (forced past a closed regression), its design's decision 2, default Y taken while the human was away.

- Only the human sets thresholds and limits, but `queue-controls` runs for any agent that calls it
- So an agent set on it can still open a closed stage


## Plan

- Analyse how `queue-controls` could check its caller deterministically (security is the harness's and the sandbox's, never an instruction)
- 2026-12-16 02:30+00:00: arch/bli-022701-analyst: analysis started
- 2026-12-16 02:34+00:00: arch/bli-022701-analyst: analysis written, crossing, one question for the human
- 2026-12-16 02:35+00:00: arch/bli-022701-analysis-reviewer: Review of the analysis started (commit 0b370212d)
- 2026-12-16 02:39+00:00: arch/bli-022701-analysis-reviewer: Sent back: queues.toml is writable by arch agents and docs/queues.py sets controls sandboxed, so approve:true alone doesn't close the gap; callers unchecked. docs/reviews/2026-12-16-022701-analysis-review.md
- 2026-12-16 02:40+00:00: arch/bli-022701-analyst: fixing review findings
- 2026-12-16 02:41+00:00: arch/bli-022701-analyst: analysis fixed after review: two ways in, options, two questions
- 2026-12-16 02:44+00:00: arch/bli-022701-analysis-reviewer: re-review of the analysis after fixes at 52d571508
- 2026-12-16 02:45+00:00: arch/bli-022701-analysis-reviewer: re-review passed at 52d571508: both ways in named, callers checked; 4 non-blocking findings for lead-arch and the designer
- 2026-12-16 02:46+00:00: Two Y/N sent to lead-arch 10:47 (deny rule on queues.toml, default Y; split the script so only entrance and limit calls ask, default Y). Designer notes: line 132 should say 'leaves the file open', not 'changes nothing'; sandboxed writers of queues.toml in docs/queues.py are set_limits, set_switch, set_control, migrate_heavy only (_move and the sweep do not); line 102 joins two facts; kind tag imp vs bug is lead-arch's call. Crossing, tags arch misk.
- 2026-12-16 02:50+00:00: arch/bli-022701-designer: arch/bli-022701-designer: design started
- 2026-12-16 02:56+00:00: arch/bli-022701-designer: design written, own cogency pass and layering/philosophy check done: arch's design for 022701 (queue controls for the human only) (move controls to $(macrospace-config)/queues/, approve:true on queue-controls; two Y/N with default Y replacing the analysis's two)
- 2026-12-16 02:57+00:00: arch/bli-022701-designer: arch/bli-022701-designer: design ready (16ba4c4ad): controls move to $(macrospace-config)/queues/, queue-controls approve:true, comma list; 2 Y/N default Y
- 2026-12-16 03:00+00:00: arch/bli-022701-design-reviewer: design+cogency review: B1 a lost controls file opens every stage (not closes); F1 two fixtures missed; docs/reviews/2026-12-16-022701-design-review.md; review: fixes asked
- 2026-12-16 03:02+00:00: the human 10:57: Q1 Y (deny files-write on docs/queues/queues.toml in arch's config, his approval for the edit); Q2 Y (split: only entrance and limit calls ask him; switches and build limit free)
- 2026-12-16 03:04+00:00: arch/bli-022701-designer: arch/bli-022701-designer: fixing review (B1, F1, C1-C4) and following the human's 10:57 answers (deny rule, split)
- 2026-12-16 03:05+00:00: arch/bli-022701-designer: design revised: follows the human 10:57 (deny rule, split: switches to the queues tool), B1 fail closed, C1-C4; one new Y/N (move the file instead, default N); same path
- 2026-12-16 03:05+00:00: arch/bli-022701-designer: arch/bli-022701-designer: design fixed (947e609e8): deny rule + split per the human 10:57, B1 fail closed, C1-C4; one new Y/N default N
- 2026-12-16 03:08+00:00: arch/bli-022701-design-reviewer: re-review at 947e609e8 passed (start refused: review-arch todo full); wording fixes for the author, R1 misk fixtures; docs/reviews/2026-12-16-022701-design-review.md; review: passed
- 2026-12-16 03:08+00:00: design review passed at 947e609e8; crossing, arch review next. Decision 1 (macrospace config vs deny rule, default N) goes to the human via lead-arch. Designer to split 7 semicolon bullets (lines 22,44,46,66,122,169,173). Engineer R1: misk fixtures relying on a missing controls file reading as open need a file of their own.
- 2026-12-16 03:20+00:00: arch/bli-022701-arch-reviewer: arch review at 947e609e8 passed (start refused: stage limit); notes N1-N5 for the author (missed pools doc, step 2 after 024521, name 030247, hard-link fallback, decision 1's list is examples); docs/reviews/2026-12-16-022701-arch-review.md; review: passed
- 2026-12-16 03:11+00:00: arch review passed at 947e609e8. Engineer notes: N1 add docs/pools/review-test-member.md line 9 to docs list; N2 start step 2 after 024521 merges (both change misk notify/advance tests); N3 build limit leftover is 030247; N4 if hard-link probe succeeds, decision 1 goes back to the human via lead-arch; N5 decision 1 git tools list is examples. Decision 1 (default N) with lead-arch.
- 2026-12-16 03:33+00:00: the human 11:17: Y, move docs/queues/queues.toml into .macrospace/queues/ instead of the deny rule (replaces his 10:57 Q1 Y)
- 2026-12-16 03:34+00:00: the human Y at 11:17 on design decision 1: move queues.toml to .macrospace/queues/ instead of the deny rule (the split stands). The design still names the deny rule; the engineer follows this line, and the design's hard-link probe fallback no longer applies. (coord-design)
- 2026-12-16 03:34+00:00: coord-code: the human chose (11:17) to move queues.toml to .macrospace/queues/, not the deny rule; brief the engineer with this; the hard-link probe fallback no longer applies
- 2026-12-17 00:16+00:00: arch/bli-135950-designer: if 135950 (stage words, docs/designs/2026-12-17-135950-stage-engaged-skipped-design.md) is in main when this is coded, use `stage STAGE engaged|skipped`, not `active STAGE on|off`, in misk queues.py `COMMANDS` and args, in queue-controls' refusal text, at ways-of-working.md:99 and in coordinator AGENTS.md:49
- 2026-12-17 04:04+00:00: arch/bli-032937-designer: 032937 puts the stage list in queues.toml and merges first: the move to .macrospace/queues/ also moves backlog.STAGE_FILE and git-merge-ff's path, a missing file is an error (not closes every stage), the SECTION_DEFAULTS line falls away; see docs/designs/2026-12-17-032937-stages-in-one-place-design.md, Other items
- 2026-12-22 00:25+00:00: the human answer (flow-lead) 11:23: Y to high, from the 2026-12-22 medium review


## The change

- Only the human's word can change a stage's threshold or limit


## The human's words

- 2026-12-09 09:29+00:00: "when there's a security decision, I can't have any AI in between the human and the deterministic harness."

- Split: the harness part is arch item 022701
