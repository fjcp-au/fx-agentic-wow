---
created: 2026-12-30 15:10:38+11:00
status: todo
priority: none
tags: [enh]
---

# A release that changes no code needs no laptop suite run


## Where it came from

- 1.0.1 (032437) changed six markdown files and no code
- The release workflow still refused it without a passed `suite-tests` status, so the laptop suite started: thousands of tests of the board, the build queue and the git scripts, over 10 minutes
- The human, 2026-12-30 15:08+11:00: "Don't do more tests. If you just change some markdown, like what on earth? Get the release out."
- The status was posted as skipped on his word, and 1.0.1 went out


## The change

- `suite-tests` (or the release workflow) looks at what changed since the last tag
- No change under the code the suite covers (`release/**/*.py`, `bin/`, `tests/suite/`): no suite run, and the status says so
- A code change: the suite runs only the tests covering the changed files, as "Test before release" allows for a proven limited run
