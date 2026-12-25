# Review: splitting the largest repos, a study

- **Reviewed:** [the study](../z_archive/2026-11-30-split-largest-repos-design.md) (sha b6d6bd29b4df), by `arch/reviewer`, 2026-11-30
- **Backlog item:** [141323](../product-backlog/20261129141323-consider-splitting-the-largest-repos.md)
- **Author:** `arch/designer-26`


## Verdict

- **Passes with fixes.** The recommendation holds: no module split; extra engineers own folders by instructions.
- **Fixes checked, 2026-11-30:** the author applied D1 to D4 and C1 to C5; the study now passes.
- **One clash with 143932:** that design retires `git-in-worktree` and closes 143743, so fix 3 can't be a follow-up of 143743. It belongs in 143932's misk-2: a forced-with-lease push of a branch `git-rebase` rewrote. A clean rebase is already covered there, by `git-update-branch` with `push`.
- **One medium fix:** fix 3 names the wrong tool (D1).
- **Fix 1 is mostly done already** (D2).


## Claims checked against the repos

| Claim                                     | Found                                                                                                                  | Holds?           |
| ----------------------------------------- | ---------------------------------------------------------------------------------------------------------------------- | ---------------- |
| maha has 10 crates                        | 10 under `crates/`                                                                                                     | Yes              |
| maha `Hub`: about 23 fields               | `pub struct Hub` (`hub.rs:873`) has about 60 fields                                                                    | Understated (D3) |
| maha `Hub`: `impl` in 33 files            | 34 files                                                                                                               | Yes              |
| miha has 5 crates; core modules in cycles | `tools`, `cores`, `conversation` and `ui` each use all three others (e.g. `tools`→`cores` 18 uses, `cores`→`tools` 21) | Yes              |
| macs: 45 files extend `AppModel`          | 45 files with `extension AppModel`                                                                                     | Yes              |
| macs app target about 50k lines           | 49.6k in `Sources/fx-macroscope`                                                                                       | Yes              |
| macs `-rebased` branches pile up          | 4 on origin, 8 local, plus `engineer-2/idle`, `engineer-3/idle`, `lead/idle`                                           | Yes              |

- **So the central-part claim stands:** each repo hangs off one type or one cycle, and a real split starts with breaking it.


## Design review


### D1 (medium): fix 3 names the wrong tool

- **The study says:** `git-update-branch` should update the same branch on origin with force-with-lease.
- **It already does:** its `push` option pushes that branch with `--force-with-lease` (misk `reported-scripts/git-update-branch.py`, `_push`).
- **The worktree engineers use `git-in-worktree`:** its `push` "never forces" (item [143743](../product-backlog/z_archive/20261129143743-git-in-a-worktree-without.md)). After a rebase, a plain push is refused, hence the `-rebased` copies.
- **Fix:** the item is "`git-in-worktree` pushes a rebased branch to the same branch, with force-with-lease; never `main`".
- **Scope it under 143743** (tagged `now`, status `doing`), as its follow-up, not a new item for `git-update-branch`.
- **Also name the clean-up:** the existing `-rebased` branches need deleting, which waits for the human.


### D2 (low): fix 1 is mostly done

- **`git-in-worktree`'s rebase already keeps both sides of `docs/feedback-log.md`:** misk `6cafec0`, released in misk 1.52.0.
- **The trial's clash predates it.**
- **A committed `.gitattributes` line is still worth it:** it covers rebases outside that tool, such as `git-update-branch` in the main checkout.
- **Fix:** say so in the fix's line, so the human sees it is small and partly covered.


### D3 (low): `Hub` has about 60 fields, not 23

- **Fix:** correct the number. It strengthens the case against a split.


### D4 (low): fix 2 could stop the rewrite instead of undoing it

- **The study says:** macs's build tool puts `Package.resolved` back after a worktree build.
- **Better first:** find why a worktree build rewrites it. If SwiftPM's `--only-use-versions-from-resolved-file` flag stops the rewrite, nothing needs putting back.
- **Fix:** word the item as "worktree builds leave `Package.resolved` unchanged", and let macs choose how.


### D5: fix 4 is needed and well scoped

- **Already the practice in macs:** the `idle` branches exist. Writing it into worktree requests makes it reliable.
- **No prompt needed:** `git-in-worktree` has a `switch` op.
- **Where:** the `arch-coordinating` skill, with the worktree request wording. No repo change.


### Covered as the item asks

- **Boundaries, restructuring cost, build cost and the trial's lessons:** all answered.
- **Build cost is not measured,** and the study says why: it needs heavy runs, which wait for the human's OK.


## Cogency review

- **C1, the first check:** line 8 is a paragraph of two sentences. Make it bullets, or fold it into the Overview.
- **C2, comprehension:** the per-repo table is five wide columns with sentences in its cells. On one screen it is hard to read. Use a short section per repo, each with the same bold-led bullets.
- **C3, consistency:** the notes under that table mix bullets with and without full stops (lines 42–43).
- **C4, convincing:** the trial lessons are "from memory; it kept no notes". Good that it says so. The fixes rest on them, and the repo backs them (the `-rebased` branches, D2's misk commit), so cite that.
- **C5, the decisions table:** rows 1 and 2 are one decision (no split, so ownership by instructions). Merging them leaves the human two decisions.
