# ---
# description: "quiet wake check for a review-test pool member: prints one line, `review-test: N waiting, top ID`, when an item of the member's repo CODE can be claimed at review-test now; prints nothing when none can; exits non-zero with the reason when queues.py fails. Read-only: runs `queues.py next review-test --all` and `queues.py show review-test` and reads item files in docs/product-backlog/"
#
# args:
#   - name: code
#     description: "the member's repo code, e.g. arch"
#     required: true
#
# when:    a review-test pool member's reminder-set runs it every 2 minutes, with no model call
# timeout: 60
# stdout:  "nothing, or one line: review-test: N waiting, top ID"
# ---
"""
Wake check for a review-test pool member: is an item it can claim waiting?

Counts every item `next` would offer at review-test, whatever its repo tags, while the stage's
doing count is under its limit. CODE names the pool and is not a filter: arch is the only pool.
Changes nothing.
"""

from __future__ import annotations

import os
import re
import subprocess
import sys

from pathlib import Path


STAGE   = "review-test"
ROOT    = Path(os.environ.get("WAKE_CHECK_ROOT") or Path.home() / "Development/fx-agents/fx-agents-arch")
ID_LINE = re.compile(r"^(\d{6})\s")
HEAD    = re.compile(r"(\d+) doing / (no limit|limit (\d+)( \(limits off\))?)")
TIMEOUT = 25


class QueuesFailed(Exception):
    pass


def main(argv: list[str] | None = None) -> int:
    code = code_from(sys.argv[1:] if argv is None else argv)
    if code is None:
        print("usage: review-test-wake-check CODE | --code CODE", file=sys.stderr)
        return 2
    try:
        ready = waiting()
    except QueuesFailed as error:
        print(error, file=sys.stderr)
        return 1
    if ready:
        print(f"{STAGE}: {len(ready)} waiting, top {ready[0]}")
    return 0


def code_from(args: list[str]) -> str | None:
    """
    The repo code, as run-reported-script sends it (`--code CODE` or `--code=CODE`) or typed (`CODE`).
    """
    if len(args) == 2 and args[0] == "--code":
        return args[1]
    if len(args) == 1 and args[0].startswith("--code="):
        return args[0].split("=", 1)[1]
    if len(args) == 1 and not args[0].startswith("-"):
        return args[0]
    return None


def waiting() -> list[str]:
    if at_limit(queues("show", STAGE)):
        return []
    return [found[1] for line in queues("next", STAGE, "--all").splitlines() if (found := ID_LINE.match(line))]


def queues(*args: str) -> str:
    try:
        done = subprocess.run(["uv", "run", "scripts/queues.py", *args], cwd=ROOT, capture_output=True, text=True, timeout=TIMEOUT)
    except (OSError, subprocess.TimeoutExpired) as error:
        raise QueuesFailed(f"queues.py {' '.join(args)} did not run ({type(error).__name__}: {error})")
    if done.returncode != 0:
        raise QueuesFailed(f"queues.py {' '.join(args)} failed ({done.returncode}): {(done.stderr or done.stdout).strip()}")
    return done.stdout


def at_limit(shown: str) -> bool:
    found = HEAD.search(shown)
    if not found:
        raise QueuesFailed(f"queues.py show {STAGE}: no doing count in its first line: {shown.splitlines()[:1]}")
    return found[3] is not None and found[4] is None and int(found[1]) >= int(found[3])


if __name__ == "__main__":
    sys.exit(main())
