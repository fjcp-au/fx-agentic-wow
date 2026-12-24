---
created: 2026-12-25 05:30:00+11:00
status: todo
priority: none
tags: [bug, test-todo, wow]
---


# `uv run pytest tests` stops at collection


## What

- Run from the repo root, `uv run pytest tests` fails before any test: "Defining 'pytest_plugins' in a non-top-level conftest is no longer supported" (`tests/suite/conftest.py`)
- `uv run pytest tests/suite` and `uv run pytest tests --ignore=tests/suite` both run
- Fix: move `pytest_plugins` to a top-level `conftest.py`, or document the two-command run
- Suggested priority: low
- Found by the 050001 tester

## Test

- `uv run pytest tests` collects and runs both the public and the suite tests
