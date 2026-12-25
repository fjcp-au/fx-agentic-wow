---
created: 2026-12-24 18:00:00+00:00
status: done
priority: immediate
tags: [bug, wow]
---

# release/user has no safe-scripts or unsafe-scripts folders


## What

- `tests/suite/conftest.py` puts `release/user/safe-scripts` and `unsafe-scripts` on its path, but the package ships neither folder.
- Priority: immediate; blocks 094500 (immediate). Fix only the minimum. Fix before the next release of fx-agentic-wow, with the item above.
- Found by the 133152 rehearsal's tester

## Test

- A public user's run of the repo's tests passes without the private suite where the tests don't need it


## Plan

- 2026-12-24 21:08+00:00: wow/bli-050001-test-reviewer: review test started
- 2026-12-24 21:08+00:00: wow/bli-050001-test-reviewer: Test line has evidence: public 160 passed/1 skipped, script folders present in fresh clone; commit and tree match branch
- 2026-12-25 02:28+00:00: the human 2026-12-25 02:10+00:00: yes, wow/lead closes it (no regression run; 050007's history check run by wow/lead). Evidence: the script folders ship; the 0.1.4 gate passed; the new helper test fails on a missing helper.
- 2026-12-25 10:29+00:00: flow-lead: closed on the human's yes (10:28 UTC)
