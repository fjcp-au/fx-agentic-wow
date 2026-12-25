---
created: 2026-11-29 14:13:23+00:00
status: doing
priority: low
tags: [imp, miha, macs, maha, isos, code-todo]
---

# Consider splitting the largest repos into modules, each with its own engineer


## The human's words

- The human, 2026-11-29 14:13+00:00: consider restructuring the largest repos into multiple modules or subsystems, so that each module can have its own agent
- Isolate them by instructions, not by harness enforcement
- They can work in parallel on independent modules, and send changes to each other when they want a change in someone else's module
- "Don't do that for now": a potential improvement, which will probably need some logical restructuring
- Verbatim, 2026-11-29 14:13+00:00: "can you can you note a I guess a high priority enhancement to consider restructuring the largest repos. This will be a hyperoid improvement scheduled for Uber. To consider restructur restructuring the largest repos so that they're you know broken up into multiple modules or sub-subsystems or something like that so that we can then give each of those modules a an agent, and we can just use instructions to kind of isolate isolate them by instructions rather than by you know harness enforcement and they can potentially work in parallel on independent modules talking sending changes to each other if they if they want to make changes to someone else's module. But don't do that for now. That's just a potential improvement, which might probably require some logical restructuring."


## The idea

- Each of the largest repos (macs, isos, maha, miha) is split into modules with clear boundaries (Swift packages or targets, Rust crates)
- Each module has an owning engineer
- A change to another engineer's module goes to its owner by macromail
- The owners work in parallel, in their own git worktrees (see "Several engineers in one repo" in the macrospace `AGENTS.md`)
- It's a way of working, not something the harness enforces


## Open questions for the design

- Which repos, and where do the module boundaries fall?
- How much restructuring does each need first?
- Build cost: does a module split cut Swift and Rust build times, or add to them?
- What did the macs worktree trial of 2026-11-29 teach?


## Plan

- 2026-11-29: filed by arch/macrolead at the human's request; queued `uber`, priority high; not to be started until the human says
- Started overnight on a second Claude account on the human's 14:41 UTC word (extra work, was tagged uber): investigation by arch/designer-26
- design: [2026-11-30-split-largest-repos-design.md](../z_archive/2026-11-30-split-largest-repos-design.md) (arch/designer-26, 17:03 UTC): recommends no module split; ownership by folder in worktrees instead; files four fixes for the macs trial's clashes. Author's cogency pass done: [findings](../z_archive/2026-11-30-split-largest-repos-cogency-recommendations.md). Awaits the design and cogency reviews
- design and cogency reviews by arch/reviewer: [findings](../reviews/2026-11-30-split-largest-repos-review.md): passes with fixes; recommendation holds; fix 3 should target git-in-worktree's push (follow-up of 143743), fix 1 mostly done by misk 6cafec0
- arch/reviewer's findings (docs/reviews/2026-11-30-split-largest-repos-review.md) D1 to D4 and C1 to C5 fixed in the study by arch/designer-26 (17:09 UTC): the push fix is a follow-up of 143743 for git-in-worktree; the feedback-log fix is partly done (misk 6cafec0); Hub about 60 fields; per-repo sections under a narrow table; two decisions
- Design and cogency reviews pass (arch/reviewer); waiting on the human's decisions in the design (macrolead)
- both reviews pass (arch/reviewer, 17:10 UTC); the push fix reworded by arch/designer-26 (17:11 UTC) to sit in 143932's misk-2, since that design retires git-in-worktree and closes 143743
- The human (23:43 UTC): moved from now to next, now off; the study and its review stay as they are. To pick up: two decisions open in the study's 'Decisions for the human': (1) split the repos into modules now? (recommended no: weeks per repo, little build gain; use worktree engineers who own folders by instructions); (2) fix the worktree clashes the macs trial found? (recommended yes: the study's 'The fixes to file', to be filed and queued)
- 2026-12-06 10:01+00:00: analysis: docs/analyses/20261129141323-splitting-the-largest-repos.md (analyst-3)
- 2026-12-06 10:08+00:00: analysis review: docs/reviews/2026-12-06-splitting-largest-repos-analysis-review.md; review: fixes asked (arch/reviewer)
- 2026-12-06 10:12+00:00: analysis re-review: fixes checked; review: passed (arch/reviewer)
- 2026-12-06 11:03+00:00: gate: for the human: the study says don't split the repos into modules now, and file the worktree-clash fixes as items: agree to both?
- 2026-12-06 11:18+00:00: the human (11:15 UTC): agrees: no module split now, and file the worktree-clash fixes; 'let's not forget it ... keep that as a low priority item' (priority low on his word)
- 2026-12-06 23:50+00:00: designer-12 briefed by coord-design (07:52)
- 2026-12-06 23:51+00:00: design written by designer-12 (docs/designs/2026-12-07-141323-splitting-largest-repos-design.md)
- 2026-12-06 23:51+00:00: reviewer-9 briefed by coord-design (07:53)
- 2026-12-06 23:52+00:00: design review and cogency review by arch/reviewer-9: docs/reviews/2026-12-07-141323-design-review.md (F1 wrong target file for the idle-branch rule, F2 the human's branch job has no step, F3 no stage for the placeholder); back to design; review: fixes asked
- 2026-12-06 23:53+00:00: review asked fixes (F1-F6); back to designer-12
- 2026-12-06 23:53+00:00: fixes F1-F6 done; re-check by reviewer-9
- 2026-12-06 23:55+00:00: re-check (arch/reviewer-9): F1-F6 fixed but for F7 (the AGENTS.md edit is given to leadarch, which does no item itself) and F8 (Rollout says skill edit); review: fixes asked
- 2026-12-06 23:57+00:00: re-check asked F7/F8; back to designer-12
- 2026-12-06 23:58+00:00: design fixed F7,F8; re-check by reviewer-9
- 2026-12-06 23:59+00:00: reviewer-9 re-check 2 (975954bed): F7, F8 and N4 fixed; one optional nit (N5); review: passed
- 2026-12-07 00:01+00:00: design review passed (re-check 2)
- 2026-12-07 00:03+00:00: gate: passed; matches the human's 19:15 answers (no module split now, file the worktree-clash fixes, keep a low placeholder); defaults taken: D1 file misk's git-in-worktree retirement, D2 the -rebased copy's deletion becomes a job item for the human (deleted only on his OK, after its branch merges); no security change
