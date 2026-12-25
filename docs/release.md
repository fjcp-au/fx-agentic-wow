# Releasing the ways of working

- Covers how `fx-agentic-wow` is tested, released and installed
- The content's own rules are in [wow-design.md](../release/docs/wow-design.md)


## What is released

- **A tarball** `fx-agentic-wow-X.Y.Z.tar.gz`, built by `scripts/build-release.py`:
  - `VERSION` at the top
  - the content of `release/`, laid out as it lands
  - `bin/`, from the repo's `bin/`, with the executable bit
- **Left out:** hidden files, links, and each role's `MEMORY.md` (agents write it live)
- **Same content, same bytes**


## Tests

- **On GitHub (`test.yml`):** the public scan and `pytest --ignore=tests/suite`, on Linux, for each push that changes code
- **On the laptop:** the tests marked `suite` (`tests/suite/`) need misk and the harness
  - `scripts/suite-tests.py` runs them, then posts a `suite-tests` status on the pushed commit (release-gate is a Rust gate and cannot run this repo's tests)
  - the release workflow refuses a commit without a passed `suite-tests` ("Test before release")


## Releasing

- **Start:** `gh workflow run release -f version=X.Y.Z`
- **The workflow:** checks the version and `suite-tests`, runs the scan and tests, bumps `pyproject.toml`, tags `vX.Y.Z`, builds the tarball, publishes the GitHub release, writes `Formula/fx-agentic-wow.rb` in `fjcp-au/homebrew-public`
- **Secret:** `TAP_DEPLOY_KEY`, an SSH key that may push to the tap alone
- **Install:** `brew install fjcp-au/public/fx-agentic-wow`; later `brew upgrade fx-agentic-wow`
- **The first release** is reviewed before it is installed


## Drift

- The live files stay in fx-agents until the switch-over, and keep changing
- `release/copied-from.toml` records each file's source and the commit copied at
- `scripts/check-drift.py` is still the old check, against the old layout; it is to be rewritten to read that record


## Worktrees in a macrospace

- A worktree holds a copy of the microspace, with its `[mail]` address, so `fx-macromail init` refuses ("the address is already used")
- The macrospace's `config.toml` must exclude the folder that holds the worktrees (`worktrees` in `exclude`)
- fx-agents' own macrospace config already does; the switch-over (094500, step 4) keeps that line


## The human, not a name

- Every copy swaps the owner's first name for "the human" ("the human's" for the possessive), capitalised at the start of a sentence
- Left as they are, because the harness writes and reads them: the data values `felix` and `FELIX`, the key `waiting-on-felix`, and the skill folder `showing-felix-things`
- Every copy also has each pointer to a private place rewritten to the package's own copy (`POINTERS` in `scripts/humanise.py`)
- `tests/test_package_pointers.py` fails on a pointer to a place the package doesn't ship
- `The human` (capital) is on the private scan list, so a later copy can't bring it back; the licence's copyright line is allowed
- The drift check expects this difference
