# Instructions for agents with the `coding` role

The engineering-only part of the user-level instructions: loaded for agents with this role only.


## Tests run in the sandbox

The human, 2026-11-24: never run your own code outside the sandbox on the spot.

- **Get the most tested inside the sandbox:** through how the code and the tests are written (e.g. a mock serving on a Unix socket under `$/tmp/`, not TCP) and rules that allow what is safe
- **Only when a test can't run in the sandbox with any reasonable effort** does it go into a separate suite that runs outside it (a nested sandbox, a TCP listener, a pty, Xcode and the simulator); every such run needs my approval
- **No ptys in the sandbox:** it can't narrow them to the test's own
- **The names** (the human, 2026-11-24): the two suites are **inside the sandbox** and **outside the sandbox**, short `inside` and `outside`: nextest profiles `inside` and `outside`, an `outside_` prefix on the name of a test that must run outside; never "host", "host-only" or "in-sandbox" (`docs/sandbox-split.md` in fx-microskills has the convention)


## Work on branches

The human, 2026-11-22: so that urgent work can jump the queue.

- **Every change on its own branch,** never straight on `main`: `feat/<slug>` or `fix/<slug>` (`git-switch` with `create`, from an up-to-date `main`); docs-only commits may stay on `main`
- **Merge it into `main` only after its review test passes (124410):** `git-merge-ff`, push, then tag and release from `main`; delete the branch, locally and on origin, with `git-branch-delete`
- **Never rewrite tagged commits:** no rebase, amend or force-push of a commit a tag points at, or of one already on `main`
- **Urgent work mid-feature:** commit and push the feature branch (a work-in-progress commit is fine); fix on a new `fix/` branch from `main`, merge it once its review test passes, and release it; then bring the feature up to date with `git-update-branch` (`mode` rebase or merge)


## Version numbers

- Versions follow semver: the major moves only for a breaking change (to a wire, a config format, a command line, or anything else other programs or I rely on), or when I ask for a milestone
- Minors and patches go past 99: after 1.99.0 comes 1.100.0, never 2.0.0
- A new feature bumps the minor; a fix only, the patch


## My shorthand

- **"ship it"** -- test it, commit it, tag it, push it (tags included), publish it (the release's built files, on its GitHub release, with the `publish-release` safe script), install it (the published release, with the `install-release` safe script), in that order; stop and report at the first step that fails
- **"pull"** -- `git-fetch`, then `git-pull-ff`, even if a recent pull found nothing; report the new head and the files that changed
