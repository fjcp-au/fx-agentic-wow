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


## Requests from arch: done here, end to end

- **Why:** the human, 2026-12-30 15:22+11:00: arch no longer reviews or tests fx-agentic-wow's work
- **A request from Flow Lead (arch)** is done wholly in fx-agentic-wow:
  - **code** it on a branch, with an engineer of this microspace
  - **review** it with a reviewer of this microspace
  - **test** it: this repo's GitHub tests (the privacy scan and pytest), read here; a change with no code needs no laptop suite (041038)
  - **release** it, then report which agents the install affects and the cache cost, and install only on the human's yes
  - **report back to Flow Lead** in one message: the item id, the commit, the review result, the GitHub run link with green or red, and the version released and installed
- **Until there is a mail route** between the macrospaces, the human carries requests and reports both ways
