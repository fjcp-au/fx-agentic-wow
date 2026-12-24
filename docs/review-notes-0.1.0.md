# Review notes for 0.1.0

- Answers tech-lead's two questions on the queue merge (094500, step 2)


## Tests not run against the board copy

- **How it was run:** the suite's queue tests, rewritten to the board's module names, run against the copy `scripts/sync-board.py` writes
- **Not run:** four tests plus one file; each reads a file by its installed `_` name, which the board copy doesn't have
- **`test_queue_check`, three tests:** `test_an_installed_copy_with_arch_s_stage_list_is_not_flagged`, `test_an_installed_copy_without_the_build_stage_is_flagged_by_check`, `test_queues_py_check_passes_the_installed_folder_to_the_check`
  - they build an installed folder and read `_backlog.py` and `_queues.py` from it
  - the board has `backlog.py` and `queues.py`, and its `DRIFT_WATCHED` names those
- **`test_queue_start`, one test:** `test_run_as_a_script_exits_with_main` runs `_queue_start.py` by its path
- **`test_backlog.py`, the whole file:** it loads `_backlog.py` by path
- **Covered instead:** the installed (`_`) copy runs all of them, and passes


## The red alert log step

- **Arch's tests:** an autouse fixture sets `queues.AUDIT` and `queues.RED_ALERT_LOG`, and some tests check the log the sweep writes
- **The shipped copy:** has no such step, so there are no `AUDIT` or `RED_ALERT_LOG` constants and the sweep writes no `red-alerts.md`
  - it needs `red_alert_log`, which reads arch's private audit trail
  - a failed log never stopped arch's sweep, so no other behaviour changes
- **The raw arch tests:** fail on the missing constants, on purpose
- **Their other failures:** the wording ("the human", not the owner's first name)
