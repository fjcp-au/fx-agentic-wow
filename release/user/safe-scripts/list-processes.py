# ---
# description: list running processes on the host that match a filter (read-only `ps -axww -o pid,ppid,pgid,stat,etime,command`; the sandbox blocks /bin/ps). the filter is required, a case-insensitive regex on the command line; the listing is the matches plus the descendants of every match, so a quit app's orphaned children show up. a pattern that matches the empty string (such as `.*` or `^`) is refused, so there is no listing of everything by accident; but the filter narrows the listing, it doesn't keep secrets (`.` still matches every command line), and command lines can carry them. never signals or changes anything.
#
# args:
#   - name:        filter
#     description: "case-insensitive regex matched against each process's command line (e.g. 'macroscope|fx-micro|ssh'); required and not empty"
#     required:    true
#
# when:        you need to see which processes are running, such as the orphans of a quit app
# timeout:     30
# stdout:      a header, one line per matching process (pid, ppid, pgid, state, elapsed time, command) and a count of matches against all processes
# ---

"""
Read-only, filtered process listing for diagnosing processes that outlive an app
"""

from __future__ import annotations

import re
import sys

from argparse import ArgumentParser, ArgumentTypeError

from _processes import PID, Process, clip


PS_COLUMNS = ("pgid", "stat", "etime")
CLIP       = 160
HEADER     = f"{'PID':>7} {'PPID':>7} {'PGID':>7} {'STAT':<5} {'ELAPSED':>11}  COMMAND"


def main() -> int:
    args      = _create_arg_parser().parse_args()
    processes = Process.all(PS_COLUMNS)
    shown     = select(processes, args.filter, exclude=Process.own(processes))

    print(HEADER)

    for process in shown:
        print(to_line(process))

    print(f"({len(shown)} of {len(processes)} processes)")
    return 0


def select(processes: list[Process], pattern: re.Pattern[str], exclude: set[PID]) -> list[Process]:
    """
    The processes matching the pattern, plus all their descendants
    """
    candidates = [p for p in processes if p.pid not in exclude]
    matched    = {p.pid for p in candidates if pattern.search(p.command)}

    while children := {p.pid for p in candidates if p.ppid in matched} - matched:
        matched |= children

    return [p for p in candidates if p.pid in matched]


def to_line(process: Process) -> str:
    pgid, stat, elapsed = process.fields
    return f"{process.pid:>7} {process.ppid:>7} {pgid:>7} {stat:<5} {elapsed:>11}  {clip(process.command, CLIP)}"


def _pattern(raw: str) -> re.Pattern[str]:
    if not raw.strip():
        raise ArgumentTypeError("the filter must not be empty: name what to look for")

    try:
        pattern = re.compile(raw, re.IGNORECASE)
    except re.error as error:
        raise ArgumentTypeError(f"not a regular expression: {error}") from None

    if pattern.search(""):
        raise ArgumentTypeError("the filter matches the empty string, so it would list every process: name what to look for")

    return pattern


def _create_arg_parser() -> ArgumentParser:
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--filter", required=True, type=_pattern, help="case-insensitive regex on the command line")
    return parser


if __name__ == "__main__":
    sys.exit(main())
