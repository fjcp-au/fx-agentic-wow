# fx-agentic-wow: instructions for its agents


## What this repo is

- The ways of working of the fx-agents suite, released on GitHub and installed by Homebrew
- Public: nothing private goes in it; `scripts/scan.py` runs before every push
- Its own backlog and its own board, in this macrospace (`wow/wow-lead` leads it)


## Rules

- **Fresh history:** the first commit is a root commit; fx-agents-wow's history stays private
- **Copies:** each copied file is recorded in `release/copied-from.toml`; edit the source, then carry the change in
- **Private details:** names, places, devices and accounts live in the git-ignored `.microspace/scan-private.local.txt`
- **Reports to the human:** by `ask-human`; to `arch/tech-lead`, by the `bridge` script
- **No `packages` key** in any config until the first release is reviewed and installed
