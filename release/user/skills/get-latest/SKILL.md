---
name:        get-latest
description: "Use when the human says \"update\", \"pull\", \"get the latest\" or \"update and install\", or at the start of a session when the repo may be behind origin/main: pull, check the pulled code, and install only when asked."
---


# Get the latest code

The pull side of `ship`, for every repo. The repo's own checks and its sibling checkouts are in its `AGENTS.md`.


## Procedure

- **1. Clean tree:** `git status --short` is empty, so a pull never blends uncommitted work with incoming changes
  - **Finished work** goes through `ship`
  - **A change that upstream also made:** `git-stash-push`, then `git-pull-ff`
  - **The stash** is then redundant: ask before dropping it, or `git-stash-pop` it when the upstream change differed
- **2. Pull:** `git-fetch`, then `git-pull-ff` (fast-forward only)
  - **Diverged histories:** stop and give the choice to the human; never make a merge commit
- **3. Lint:** the repo's lint, sandboxed (Rust: `cargo clippy --workspace --all-targets`)
- **4. Check the pulled code:**
  - **Inside:** `release-gate` in `quick` mode, with no prompt
  - **Outside:** `release-gate` with `unsandboxed: true`, behind the human's y/N, when the repo has `outside` tests
  - **The coverage floor** was met on `origin/main`, so this only checks the code passes here
  - **Skipped on the human's word:** say plainly the pulled code is built but untested
- **5. Install:** only after a pass, and only when the human asked ("update and install", or the update's point was to run the new version)
  - **A development build:** `install-binaries` with `item = "none"`, which runs on the host
  - **A published release:** `install-release` with `item = "none"` (the human's own request, no item), never a rebuild from its tag
  - **Updating alone never installs**
- **6. Remind the human:** a running session picks up the new version only after a restart


## Notes

- **Sibling checkouts:** a repo that reads `../fx-microprotocol/` or another checkout names them in its `AGENTS.md`
  - **On a build failure** about one, say that checkout needs updating; don't touch it from here
