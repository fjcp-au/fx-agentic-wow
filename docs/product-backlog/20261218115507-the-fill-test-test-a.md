---
created: 2026-12-18 11:55:07+00:00
status: doing
priority: low
tags: [bug, misk, code-todo]
---

# The fill test test_a_pass_starts_up_to_the_free_places_and_moves_the_items fails in some full runs and passes alone


## Plan

- 2026-12-18 11:55+00:00: Found by misk/bli-054830-engineer in build-test: fails in two of four full runs of tests/queue_code, passes alone. Not tied to 054830. Suggested priority: none until it fails again on main.
- 2026-12-23 15:50+00:00: Analysis in `docs/analyses/115507-fill-test-flaky-order.md`: the cause is that fill starts agents on a thread pool, so the test's list of two starts is in no fixed order. Reproduced. Fix is test-only: compare the names sorted, in misk's and arch's copies.
- 2026-12-23 15:06+00:00: started by the board: arch/bli-115507-investigator was there already
- 2026-12-23 16:07+00:00: arch/bli-115507-investigator: Cause: fill starts agents on a thread pool, so the test's two-start order is random; test-only fix. See docs/analyses/115507-fill-test-flaky-order.md
- 2026-12-23 18:20+00:00: analysis review pass (68e0af675): only misk tests/queue_code/test_queue_fill.py:117 needs the sort; arch copy fixed by 093437
- 2026-12-23 18:22+00:00: forced: small test-only fix in misk, analysis enough: design skipped
