---
name:        ship
description: "Use when the human says \"ship\", \"ship it\", \"release\" or \"cut a release\", or when arch sends \"test and release\": verify, bump the version, commit, tag, push, publish and install a repo's release, with the shared scripts."
---


# Ship

The one release procedure for every repo. It covers the steps every repo shares. The repo's own facts sit in its `.microspace/` files and its `AGENTS.md`, as listed under "What the repo supplies".

- **Counterpart:** `get-latest` pulls what a ship pushed
- **Heavy runs:** the macrospace `AGENTS.md` says when builds and full test runs may start; "test and release" from arch is the go for these steps (the tests run in the test stage, never in a build stage)


## When to ship

- **On the human's word, or arch's "test and release":** otherwise suggest a ship after a series of finished changes, and wait for a yes
- **Docs-only changes** fold into the release commit without asking; never stash them aside


## Git and the sandbox

- **`$/.git/` is read-only in the sandbox:** read-only git (`status`, `log`, `diff`, `describe`) is sandboxed `run-shell`
- **Every git write is a safe script:** `git-commit`, `git-tag`, `git-push`, and for `get-latest` `git-pull-ff`, `git-stash-push` and `git-stash-pop`
- **The gate is `release-gate`** (an unsafe script, configured by the repo's `.microspace/release-gate.toml`):
  - the plain call runs the `inside` profile in the sandbox, with no prompt
  - with `unsandboxed: true` it runs the `outside` profile, behind the human's y/N
- **A release installs what it published,** with `install-release`; `install-binaries` is for development builds only
- **No CI:** every gate runs on this laptop


## Procedure

- **0. Check the tree:** `git status --short` lists only the changes being shipped, and `git status --ignored --short` lists nothing stray under `transfer/` (the commit names these paths)
- **1. Lint:** the repo's lint, sandboxed, with warnings as errors (Rust: `cargo clippy --workspace --all-targets`)
- **2. Bump the version:**
  - pick it with semver from `git describe --tags --abbrev=0` and `git log <tag>..HEAD --oneline`
  - set it in the repo's one source of the version, then build once so the lock file picks it up
  - bump before the gate, so the gate sees the final state
- **3. Commit the release:**
  - steps 0 to 3 are done before the test stage, and step 4 runs in it, so the tested commit is the one released
  - `git-commit` with `paths` (the paths to commit; never `all = true`) and `message = "<version>: <what it is>"`
  - the bump, docs-only changes and regenerated goldens all go in this commit, before the gate
  - nothing is committed after the gate: a later commit changes the tree, and `release-check` refuses it
- **4. Gate (test stage, by the tester, on the release commit; build-test only compiles):** `release-gate`, with a `mode`:
  - **`quick` (the default, every daytime release):** plain nextest on the packages changed since the last `v*` tag and their dependents, no coverage; a `filter` narrows it to the targeted tests; with nothing changed and no filter it runs nothing and says so
  - **`full`:** the whole suite under instrumentation with the coverage floor, only when arch sends the regression run
  - **`unsandboxed: true`:** only when the change touches what the `outside` tests cover, and for the full run
  - **A repo's own checks** (a feature-off test, a golden to regenerate) are in its `AGENTS.md`
  - regenerate goldens before step 3, and only run the checks here
  - **Last act of the gate:** the `queues` tool with command `tested` and args `ID COMMIT TREE` records the passed commit and its tree, both as full 40-character ids (a short one is refused), with the tree from `git rev-parse <commit>^{tree}`
- **Build release stage:** a publisher shipping a backlog item works steps 5 to 7, up to and including the `tar -tzf` check, in the item's `build-release` stage
  - `stage-move` with `start` before step 5, and `pass` once the assets are packed and checked, before `publish-release`
  - hold a hand claim of the build queue for the run, as for any heavy run
  - when the item is already at `publish-todo`, the stage is off: skip these two moves
  - **No tests run in build-release:** no `release-gate`, no suite, no test command
- **5. Check and tag (build release):**
  - **First act:** the `queues` tool with command `release-check` and args `ID COMMIT TREE` (the full 40-character commit and tree), before the tag
  - **On a refusal, stop:** the item has already moved back, to be tested again
  - never run tests here to make up for it
  - `git-tag` with `version = "X.Y.Z"` and `message = "vX.Y.Z: <what it is>"`; it adds the `v`
- **6. Push:** `git-push`, with no arguments
- **7. Publish:**
  - the release binaries are built in build-release, never in publish (the build queue refuses a claim from publish): a publisher that finds no assets sends the item back to build-release with `stage-move fail`
  - the build there is from the tagged tree, sandboxed (`--locked`, and `--offline` where the repo's `AGENTS.md` says so)
  - stage them in a fresh `tmp/stage/X.Y.Z/` and pack `tmp/release/X.Y.Z/<crate>-X.Y.Z-aarch64-apple-darwin.tar.gz` with `COPYFILE_DISABLE=1 tar --no-mac-metadata -czf ... -C tmp/stage/X.Y.Z .`
  - `tar -tzf` lists only `./` and the repo's files, with no `._*` entries
  - `publish-release` with `item = "ID"` (the release's backlog item, which must be at `publish-doing`; the tool refuses otherwise, naming the publish threshold), `version = "X.Y.Z"` and `assets = "tmp/release/X.Y.Z"`
  - check `shasum -a 256 -c SHA256SUMS` in `tmp/release/X.Y.Z/`
  - check `gh release view vX.Y.Z` lists the assets, as `run-shell` with `unsandboxed: true`, since `gh` can't read its config in the sandbox
  - then `stage-move` with `pass` for the publish stage (012720)
  - an item reaches `install-todo` only once its code is merged and tagged
  - the publish pass must be logged too
  - the queue refuses the move otherwise
- **8. Install:** `install-release` with `item = "ID"` and `version = "X.Y.Z"`, once the item is at `install-doing`
  - **The item must be at `install-doing`:** the tool refuses otherwise, naming the install threshold
  - **On a refusal** stop and report it; never route around it
  - **A refused move into install** (unmerged branch, untagged commit, no publish pass) is reported the same way
  - **`--force --note`** is a coordinator's way past the gate: `stage-move` never offers it, and it is never used here
  - **`item = "none"`** only for the human's own install request, with no item
  - **It waits** for vX.Y.Z to be the latest release, then installs exactly what was published
- **9. Remind the human:** a running session keeps the old binary until it restarts


## An item with nothing to compile (tag `no-build`)

- **Its path:** review-code, test, regression, publish (142039)
  - it passes no build-test and no build-release
  - it holds no build claim
- **Steps 0 to 3 are the engineer's, in code:** the engineer makes the release commit (lint, bump with `uv lock`, commit) as its last commit, in its own worktree
  - the tester can't: it starts in arch, which can't write misk's checkout
  - the code review then sees the release commit, and the tester tests it once and records the tree (step 4)
- **Publish does only:** `release-check` (step 5), tag, push (step 6), pack with `tar` and `publish-release` (step 7), with no claim
  - `stage-move` with `start` in publish before step 5
  - `pass` once `publish-release` is done and checked (step 7), as for any publish
- **A pack failure** is redone in publish
  - only a changed tree or a code fault sends the item back, to `test-todo`
- **If another release took the version first,** the publisher redoes the bump commit, since the engineer has retired by publish
  - the tree changes, so `release-check` sends the item back to `test-todo`
- **Never `no-build`:** a repo that ships compiled binaries; its binaries are built in build-release


## What the repo supplies

- **The version's one source** (e.g. `[workspace.package] version` in `Cargo.toml`)
- **The binaries to pack,** and any file beside them (a `microspace.toml`, a symlink such as `fx-sleep`)
- **Checks that must fail or pass before publishing** (e.g. `cargo tree ... -i ureq-unix` must fail)
- **Steps of its own:** a golden to regenerate after the bump, a feature-off test
- **Facts for the scripts:** `.microspace/release-gate.toml` and `.microspace/install-binaries.toml`
- **Where it says so:** the repo's `AGENTS.md`, or a `docs/` page it names


## If a commit is needed after the tag

- **Prefer folding it in before step 3 (the release commit)**
- **Otherwise cut the next patch version** through the whole procedure
- **Never move the tag:** tagged commits are never rewritten (user `AGENTS.md`, "Work on branches")
