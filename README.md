# fx-agentic-wow

The ways of working of the fx-agents suite: the roles, rules, skills and scripts agents follow, packaged for Homebrew.


## What is in it

- **`release/user/`:** what every agent of a user loads: general roles, rules, skills, and the git, build and release scripts
- **`release/macrospace/`:** what a macrospace loads: its instructions, roles, rules and skills
- **`release/board/`:** what the microspace that runs a board loads: the stage roles and skills, and the queue code
- **`release/docs/`:** the ways of working, the agent roles and the backlog queues, in prose
- **`bin/`:** `build-queue` and `fx-queues`, for scripts outside the toolbox
- **`release/copied-from.toml`:** where each file was copied from, and at which commit


## Install

```sh
brew install fjcp-au/public/fx-agentic-wow
brew upgrade fx-agentic-wow   # to update
```

- Lands in `/opt/homebrew/opt/fx-agentic-wow/share/fx-agentic-wow/`
- Needs the fx-agents harness to load it: it reads the folder through a `packages` key in its config


## Release

- `gh workflow run release -f version=X.Y.Z`
- Needs a passed `suite-tests` status on the commit: the tests marked `suite` run on the author's laptop first
- See [docs/release.md](docs/release.md)


## Test

```sh
uv run scripts/scan.py --public . --public-only
uv run pytest --ignore=tests/suite
```

- **`tests/suite/`:** needs the private fx-agents suite, so readers can read these tests but not run them
- **The scan:** `scripts/scan.py` keeps private details out of the repo; the pre-push hook runs it with a private list too


## Licence

MIT, see [LICENSE](LICENSE).
