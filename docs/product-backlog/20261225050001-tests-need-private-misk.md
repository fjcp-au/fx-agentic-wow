---
created: 2026-12-24 18:00:00+00:00
status: done
priority: immediate
tags: [bug, wow]
---

# The suite tests import private misk code


## What

- `tests/suite/conftest.py` imports `_sandbox` (and friends) from `~/Development/fx-agents/fx-microskills`, so a public user's test run fails, and the sandboxed run fails here too.
- Priority: immediate; blocks 094500 (immediate). Fix only the minimum. Fix before the next release of fx-agentic-wow.
- Found by the 133152 rehearsal's tester

## Test

- A public user's run of the repo's tests passes without the private suite where the tests don't need it


## Plan

- 2026-12-24 21:08+00:00: wow/bli-050001-test-reviewer: review test started
- 2026-12-24 21:08+00:00: wow/bli-050001-test-reviewer: Test line has evidence: public 160 passed/1 skipped, misk present 3825 passed, hidden 2498 passed 0 failed; commit and tree match branch
- 2026-12-25 02:28+00:00: the human 2026-12-25 02:10+00:00: yes, wow/lead closes it (no regression run; 050007's history check run by wow/lead). Evidence: reviewer ran public, misk-present and misk-hidden setups, all passed; the 0.1.4 clean-clone gate passed (3731 passed, 4 skipped).
- 2026-12-25 10:29+00:00: flow-lead: closed on the human's yes (10:28 UTC)
