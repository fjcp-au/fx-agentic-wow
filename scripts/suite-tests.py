#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.14"
# dependencies = ["pytest"]
# ///
"""
Runs the tests marked `suite` (they need the private fx-agents suite) and posts a `suite-tests` status on HEAD

Usage: suite-tests.py [--no-post]   (the release workflow refuses a commit without a passed `suite-tests`)
"""
import argparse
import subprocess
import sys
from pathlib import Path

ROOT    = Path(__file__).resolve().parent.parent
CONTEXT = "suite-tests"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.strip().splitlines()[0])
    parser.add_argument("--no-post", action="store_true", help="run the tests but post no status")
    args = parser.parse_args()
    if dirty := git(["status", "--porcelain", "--untracked-files=no"]):
        print(f"ERROR: uncommitted changes, so the status would not describe the commit:\n{dirty}", file=sys.stderr)
        return 1
    passed = run_suite()
    if not args.no_post:
        post(git(["rev-parse", "HEAD"]).strip(), passed)
    return 0 if passed else 1


def run_suite() -> bool:
    return subprocess.run(["uv", "run", "pytest", "-q", "-m", "suite", "tests/suite"], cwd=ROOT).returncode == 0


def post(commit: str, passed: bool) -> None:
    state = "success" if passed else "failure"
    description = "tests/suite passed on the laptop" if passed else "tests/suite failed on the laptop"
    subprocess.run(
        ["gh", "api", "-X", "POST", f"repos/fjcp-au/fx-agentic-wow/statuses/{commit}",
         "-f", f"state={state}", "-f", f"context={CONTEXT}", "-f", f"description={description}"],
        cwd=ROOT, check=True, capture_output=True,
    )
    print(f"posted {CONTEXT} {state} on {commit[:9]}")


def git(args: list[str]) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout


if __name__ == "__main__":
    sys.exit(main())
