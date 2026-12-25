---
created: 2026-12-06 06:20:46+00:00
status: doing
priority: medium
tags: [imp, crossing, by-hand, code-todo]
---

# Agents hit too many sha mismatches on file edits; find why and cut them down (ways-of-working part)

- **This item:** the part of arch item 062046 whose files moved to fx-agentic-wow
- **How it was split** (005139 list): harness Rust stays; the queue scripts and stage-move moved
- **The original text follows unchanged;** the harness part stays in arch

## Problem

- The human, 2026-12-06 06:20+00:00: "Still getting a lot of these SHA mismatches ... look into that and try to within reason eliminate them"
- Each mismatch is a wasted tool call and a re-read, and the human sees the errors in the transcript
- **Two seen in arch/leadarch at 14:19 and 14:20:**
  - **stale sha after a script:** the agent read a backlog item, then `pbl-tools priority`, `pbl-tools tags` and `docs/plan.py` rewrote it from `run-shell`, then the agent edited it with the sha from its read
  - **a made-up sha:** the agent passed a dummy sha to a fresh `pbl-tools new` file, to learn the real one, instead of reading it first (against the tool policy)


## Wanted

- An investigation: from the audit trail and the toolbox logs, how often mismatches happen, in which agents, and the causes, ranked
- Fixes for the main causes, within reason, keeping the check's purpose (never overwrite a change the agent hasn't seen)
- Possible directions, for the investigator to weigh, not decided:
  - the scripts that rewrite a file (`pbl-tools`, arch's `plan.py` and `backlog.py`) print the new sha, so the agent can chain on
  - the tool descriptions and the tool policy say plainly to re-read after any shell command that touched the file
  - `write-file` creating a file the agent made moments ago through a script
- Follow the [design philosophy](../design-philosophy.md): the tools smooth the agent's way; the check stays only as far as it protects work


## The human's words

- 2026-12-06 06:20:38+00:00: "Still getting a lot of these SHA mismatches. Can we put that as a medium priority next item? Please look into that and try to within reason eliminate them."


## Plan

- 2026-12-06 06:20+00:00: filed by arch/leadarch from the human's word: medium, next wave; an investigation first
- 2026-12-06 06:21+00:00: investigation started with arch/investigator (medium); findings to docs/z_archive/2026-12-06-sha-mismatches-investigation.md
- The human, 14:25: not to start yet (next wave); arch/investigator stopped and told to end, no findings kept
- arch/reviewer-2: investigation written, docs/z_archive/2026-12-06-sha-mismatches-investigation.md: 690 of 10,547 edits (6.5%), 76% in arch/leadarch; 65% guessed shas (the error prints the current sha), 25% stale after the agent's own script or formatter; proposes edit-file without a sha, write-file's error without the current sha, scripts printing the new sha; two decisions for the human. Author's cogency pass: docs/reviews/2026-12-06-sha-mismatches-cogency.md; needs a design and a cogency review by another agent
- Design and cogency review by arch/reviewer: docs/reviews/2026-12-06-sha-mismatches-review.md (D1: mitp frontmatter and miha editor path missing; D2: misk AGENTS.md and facility-coverage; D3: install while agents are paused); review: fixes asked
- arch/reviewer-2: the investigation revised for arch/reviewer's findings (docs/reviews/2026-12-06-sha-mismatches-review.md): mitp and miha steps added, misk's AGENTS.md and facility-coverage lines, install in one batch with the agents paused, the nits; sent back for re-review
- Re-review by arch/reviewer: docs/reviews/2026-12-06-sha-mismatches-review.md (D1 to D3 and N1 to N5 fixed, sha fb1eff49eb42); review: passed
- 2026-12-06 11:24+00:00: gate: passed (take the defaults, the human 19:15): edit-file drops its sha; write-file's error stops printing the sha; the pbl-tools part (outside this macrospace) waits on the human's word on who changes it
- 2026-12-06 11:27+00:00: leadarch: held for the human: dropping edit-file's sha check removes the guard against overwriting another agent's edit; leadarch recommends keeping it (asked the human 11:27 UTC)
- 2026-12-06 11:44+00:00: gate: for the human (re-check 19:39, leadarch holds it): keep edit-file's sha check (leadarch's advice), or drop it as the investigation says?
- 2026-12-17 10:30+00:00: 2026-12-17 10:45+00:00: the human, 10:45 UTC (asked by lead-arch): Y, edit-file keeps its sha check. The rest of the design goes ahead: scripts print the new sha, and errors stop inviting guessed shas. The pbl-tools part still waits on his word on who changes it
- 2026-12-17 10:31+00:00: started by the board: arch/bli-062046-arch-reviewer
- 2026-12-17 10:32+00:00: arch review by arch/bli-062046-arch-reviewer: docs/reviews/2026-12-17-062046-arch-review.md (A1: the design still drops edit-file's sha, against the human's Y; A2: one home for the sha error in mitp; A3: repo tags miss arch, miha, mitp; A4: queues.py new, priority, pause print the sha; A5: misk steps stale; A6: pause step; A7: old counts); review: fixes asked
- 2026-12-17 10:32+00:00: arch/bli-062046-arch-reviewer: arch review: fixes asked; design still drops edit-file's sha against the human's Y; see docs/reviews/2026-12-17-062046-arch-review.md
- 2026-12-17 10:33+00:00: started by the board: arch/bli-062046-designer
- 2026-12-17 10:34+00:00: 2026-12-17 10:36+00:00: the human, 10:33 UTC, on dropping the sha check: "a really bad idea"; "I'm dead against ... deleting things irrevocably unless there's a really good reason", and a silent overwrite is "the worst kind of deleting something because you don't know that you've done it"; the designers "shouldn't have even suggested it". Back to design-todo (on his word): the design (docs/z_archive/2026-12-06-sha-mismatches-investigation.md) must drop every step that removes or weakens a sha check (lines 33-34, 99, 101, 105, 107) and cut the mismatches at their cause only. New macrospace rule: 'Never lose work, least of all without knowing'
- 2026-12-17 10:34+00:00: started by the board: arch/bli-062046-designer was there already
- 2026-12-17 10:37+00:00: arch/bli-062046-designer: design written, docs/designs/2026-12-17-183633-062046-fewer-sha-mismatches-design.md (replaces the investigation's fixes; A1-A7 answered: edit-file keeps its sha, both errors stop printing it, one guard in mitp, queues.py and stage-move print the sha, pbl-tools left alone, no pause; counts redone for 10-17 Dec); tagged arch miha mitp by-hand; author's cogency pass done
- 2026-12-17 10:37+00:00: arch/bli-062046-designer: design revised for the arch review: docs/designs/2026-12-17-183633-062046-fewer-sha-mismatches-design.md; sha check kept, errors stop printing it
- 2026-12-17 10:38+00:00: started by the board: arch/bli-062046-design-reviewer
- 2026-12-17 10:40+00:00: arch/bli-062046-design-reviewer: design review: docs/reviews/2026-12-17-062046-design-review.md (B1: the editor path loops with unsaved edits once the sha leaves the error; B2: edit-file description clashes with 032742's trim; N1-N3, C1-C2); review: fixes asked
- 2026-12-17 10:41+00:00: arch/bli-062046-design-reviewer: design review: fixes asked (B1 editor path loops with unsaved edits; B2 clash with 032742's edit-file trim); docs/reviews/2026-12-17-062046-design-review.md
- 2026-12-17 10:41+00:00: started by the board: arch/bli-062046-designer was there already
- 2026-12-17 10:42+00:00: arch/bli-062046-designer: design revised for the design review (B1 editor hint via Reread::Editor, B2 expected_sha texts only, after 032742's mitp child 175708; N1-N3, C1-C2)
- 2026-12-17 10:42+00:00: arch/bli-062046-designer: design revised for the design review: B1 editor-view hint (Reread::Editor), B2 expected_sha texts only, after 032742's mitp child; N1-N3, C1-C2 (35fbb1d79)
- 2026-12-17 10:43+00:00: started by the board: arch/bli-062046-design-reviewer was there already
- 2026-12-17 10:43+00:00: arch/bli-062046-design-reviewer: design re-review of 35fbb1d79: docs/reviews/2026-12-17-062046-design-review.md (B1, B2, N1-N3, C1 fixed; C2 nit: the human's Y is dated 18:30 by the stamp, 18:45 in the line's text); review: passed
- 2026-12-17 10:44+00:00: arch/bli-062046-design-reviewer: design re-review passed (35fbb1d79): editor-view hint and expected_sha-only texts fix B1, B2; crossing, so on to review-arch
- 2026-12-17 10:44+00:00: started by the board: arch/bli-062046-arch-reviewer was there already
- 2026-12-17 10:47+00:00: arch re-review by arch/bli-062046-arch-reviewer of docs/designs/2026-12-17-183633-062046-fewer-sha-mismatches-design.md (35fbb1d79): docs/reviews/2026-12-17-062046-arch-review.md, "Re-review" (A1-A7 fixed; nits N1 misk receipt through open_nofollow, N2 when mito's error text goes live); review: passed
- 2026-12-17 10:45+00:00: arch/bli-062046-arch-reviewer: arch re-review passed: A1-A7 fixed; nits N1 (misk receipt via open_nofollow), N2 (when mito's error text goes live) for the engineers

- Split: the harness part is arch item 062046
