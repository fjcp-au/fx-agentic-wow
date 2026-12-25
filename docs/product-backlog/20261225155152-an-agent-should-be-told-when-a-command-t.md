---
created: 2026-12-22 09:23:35+00:00
status: doing
priority: high
tags: [enh, crossing, code-todo, app-neither]
---

# An agent should be told when a command that outlived its run-shell timeout ends (ways-of-working part)

- **This item:** the part of arch item 092335 whose files moved to fx-agentic-wow
- **How it was split** (005139 list): harness code stays; the parallel-work skill and the role lines (decision 1) moved
- **The original text follows unchanged;** the harness part stays in arch

## Plan

- 2026-12-22 09:23+00:00: Filed from wow/flow-lead mail 092325, on the human's word (20:22). run-shell's text: at the timeout the command is not killed; the agent gets the output so far and shell-wait later. Nothing tells the agent when it ends, so agents wait long or poll. Wanted: a harness line when a timed-out command ends (new turn if idle, note after next tool result if busy) with shell, exit code and output tail. Then short timeout plus carry on is the pattern; parallel-work skill and run-shell text say so. Related: 080322. Repos: miha, misk (mitb toolbox shells, not in the repo tag list). Priority: the human said top or high, not yet picked; left at none for him to set.
- 2026-12-22 09:24+00:00: the human 20:24 (to flow-lead): "top priority for that one about the getting notified when commands finish, background tasks finish". Set to top; waits while stages admit immediate only.
- 2026-12-22 09:24+00:00: the human 20:24 (to flow-lead), changed: "Actually no, sorry, sorry, high priority please." Set to high.
- 2026-12-22 09:48+00:00: arch/bli-092335-analyst: starting analysis
- 2026-12-22 09:50+00:00: arch/bli-092335-analyst: analysis at docs/analyses/2026-12-22-092335-told-when-timed-out-command-ends.md; crossing
- 2026-12-22 09:52+00:00: arch/bli-080322-designer: sibling 080322 (per-call shells, docs/designs/2026-12-22-080322-per-call-shells-design.md) also rewrites miha tools/shells.rs RUN_SHELL and TIMEOUT_ARG; the second to merge rebases. 080322 keeps shell names as handles, so the end notice can name the shell.
- 2026-12-22 09:54+00:00: started by the board: arch/bli-092335-analysis-reviewer was there already
- 2026-12-22 09:55+00:00: arch/bli-092335-analysis-reviewer: fixes asked for: does the note collect the command; never lost (notes of one kind replace); turn ending as command ends; agents with no maha link; done-when. docs/reviews/2026-12-22-092335-...-analysis-review.md
- 2026-12-22 09:55+00:00: started by the board: arch/bli-092335-analyst was there already
- 2026-12-22 09:56+00:00: arch/bli-092335-analyst: analysis fixed after review: collects command, one note each, turn-end race, no-link, done-when, tail
- 2026-12-22 09:57+00:00: arch/bli-092335-analysis-reviewer: re-review of the fixed analysis (2cf4cb7a9)
- 2026-12-22 09:58+00:00: arch/bli-092335-analysis-reviewer: passes: all six fixes closed. For the designer: collect the command only when its frame goes up a live link, else it stays for shell-wait (no link, or a dead one, must not lose the output). See the review's Re-review.
- 2026-12-22 09:59+00:00: arch/bli-092335-designer: designer started
- 2026-12-22 10:06+00:00: design written: docs/designs/2026-12-22-092335-told-when-timed-out-command-ends-design.md (one the human decision, the arch AGENTS.md lines; it does not hold the item)
- 2026-12-22 10:06+00:00: arch/bli-092335-designer: design written (23bf3d737): end notice over toolbox-to-miha channel, maha wakes idle agents; one the human decision that does not hold the item
- 2026-12-22 10:07+00:00: arch/bli-092335-design-reviewer: design review started
- 2026-12-22 10:11+00:00: arch/bli-092335-design-reviewer: design review: fixes asked: output in a data block, not harness words; 032742 RUN_SHELL cap overlap; keep 143614 guard in decision 1; still-queued form; switch and cwd. docs/reviews/2026-12-22-092335-told-when-timed-out-command-ends-design-review.md; review: fixes asked
- 2026-12-22 10:11+00:00: started by the board: arch/bli-092335-designer was there already
- 2026-12-22 10:13+00:00: 080322's design (per-call shells) counts the command_ended line as collecting a command, and meets this item in mito holder.rs, queue.rs, shell_run.rs, mitp shell_link.rs, agent-shells.md and miha RUN_SHELL/TIMEOUT_ARG; each releases its own additive mitp minor, the second rebases and takes the next.
- 2026-12-22 10:14+00:00: arch/bli-092335-designer: design fixed after review (7435d3372): output in a command-output data block with a turn cap, 032742 and 080322 order, guard kept, queued form, switch, cwd
- 2026-12-22 10:15+00:00: started by the board: arch/bli-092335-design-reviewer was there already
- 2026-12-22 10:16+00:00: arch/bli-092335-design-reviewer: re-review (7435d3372): 1-5 closed; fixes asked: skill change not gated on decision 1 (the human's 20:22 word); decision 2's no must say output is lost. See review's Re-review; review: fixes asked
- 2026-12-22 10:16+00:00: started by the board: arch/bli-092335-designer was there already
- 2026-12-22 10:17+00:00: arch/bli-092335-designer: re-review fixes (c4638cfef): skill changes either way, decision 1 asks only the role lines; decision 2's no says output is lost; safe header words
- 2026-12-22 10:17+00:00: started by the board: arch/bli-092335-design-reviewer was there already
- 2026-12-22 10:18+00:00: arch/bli-092335-design-reviewer: second re-review (d52706ede): all findings closed; two the human decisions, neither holds the item; crossing, on to review-arch. docs/reviews/2026-12-22-092335-told-when-timed-out-command-ends-design-review.md; review: passed
- 2026-12-22 10:18+00:00: started by the board: arch/bli-092335-arch-reviewer
- 2026-12-22 10:23+00:00: arch/bli-092335-arch-reviewer: review-arch passes (bc506db42): layering and cross-repo wire agree. For the engineers: maha line_source shell arm; mito hook before reopen; mitp constant for command-ended, cap = DIRECT_OUTPUT_CAP; 2 line refs. See docs/reviews/2026-12-22-092335-...-arch-review.md
- 2026-12-22 10:25+00:00: tech-lead: decision 2 (past the 32 KiB cap, an ended command's note waits for the next turn) taken as a strong recommendation: a no loses output, against the human's 'never lose work'; the human told after. Decision 1 (role lines to 'carry on, you'll be told') changes a way of working, so it is the human's: asked when code opens to high (code is immediate only now)

- Split: the harness part is arch item 092335
