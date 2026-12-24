# ---
# description: rank the processes on the host by live %CPU or by memory, highest first (read-only, `/bin/ps -axww` read twice, 1 second apart; %CPU is the CPU time each process used in between; the sandbox blocks /bin/ps). shows pid, ppid, %CPU, memory (resident), elapsed time and the process name only, never its arguments, which can carry secrets; at most 30 lines (default 15). an optional filter, a case-insensitive regex on the process name, narrows the ranking. for a process's full command line use list-processes. never signals or changes anything.
#
# args:
#   - name:        by
#     description: "what to rank by: cpu (the default) or memory"
#     required:    false
#   - name:        count
#     description: "how many processes to show, 1 to 30 (default 15)"
#     required:    false
#   - name:        filter
#     description: "case-insensitive regex matched against each process's name (e.g. 'swift-build|cargo'); not empty, and not matching the empty string"
#     required:    false
#
# when:        you need to see what is using the CPU right now, such as which build or test run is heavy
# timeout:     30
# stdout:      a header, one line per process (pid, ppid, %CPU, memory, elapsed time, name) and a count of those shown against all processes
# ---

"""
Read-only live CPU or memory ranking of the host's processes, by name only, for finding what is heavy right now
"""

from __future__ import annotations

import re
import sys
import time

from argparse import ArgumentParser, ArgumentTypeError
from pathlib  import PurePosixPath

from _processes import Process, clip


type Seconds = float
type Percent = float
type KiB     = int

PS_COLUMNS    = ("time", "etime", "rss")
NAME_COLUMN   = "comm"
RANKINGS      = ("cpu", "memory")
CLIP          = 100
DEFAULT_COUNT = 15
MAX_COUNT     = 30
GAP           = 1
HEADER        = f"{'PID':>7} {'PPID':>7} {'%CPU':>6} {'MEM':>8} {'ELAPSED':>11}  NAME"


def main() -> int:
    args          = _create_arg_parser().parse_args()
    first, second = read_twice()
    shown         = rank(first, second, args.filter, args.by)[:args.count]

    print(HEADER)

    for process, rate in shown:
        print(to_line(process, rate))

    print(f"({len(shown)} of {len(second[0])} processes)")
    return 0


def read_twice() -> tuple[tuple[list[Process], Seconds], tuple[list[Process], Seconds]]:
    """
    Two reads of every process, each with the monotonic time it was taken
    """
    first = Process.all(PS_COLUMNS, NAME_COLUMN)
    t1    = time.monotonic()

    time.sleep(GAP)

    second = Process.all(PS_COLUMNS, NAME_COLUMN)
    t2     = time.monotonic()
    return (first, t1), (second, t2)


def rank(first: tuple[list[Process], Seconds], second: tuple[list[Process], Seconds], pattern: re.Pattern[str] | None, by: str = "cpu") -> list[tuple[Process, Percent]]:
    """
    The processes in both reads (not this script, nor its `ps`) with the CPU they used between the reads, busiest first, or the biggest first when ranked by memory
    """
    (before, t1), (after, t2) = first, second
    excluded = Process.own(before) | Process.own(after)
    earlier  = {p.pid: seconds for p in before if p.pid not in excluded and (seconds := cpu_seconds(p.fields[0])) is not None}
    gap      = max(t2 - t1, 1e-9)
    rates    = [
        (p, max(seconds - earlier[p.pid], 0.0) / gap * 100)
        for p in after
        if p.pid in earlier and p.pid not in excluded and (seconds := cpu_seconds(p.fields[0])) is not None
        and (pattern is None or pattern.search(name(p)))
    ]

    if by == "memory":
        return sorted(rates, key=lambda item: (-memory(item[0]), item[0].pid))

    return sorted(rates, key=lambda item: (-item[1], item[0].pid))


def name(process: Process) -> str:
    return PurePosixPath(process.command).name or process.command


def memory(process: Process) -> KiB:
    return int(process.fields[2]) if process.fields[2].isdigit() else 0


def to_size(kib: KiB) -> str:
    """
    Resident memory as Activity Monitor shows it: MB, or GB from 1 GB
    """
    return f"{kib / 1048576:.1f} GB" if kib >= 1048576 else f"{kib / 1024:.0f} MB"


def cpu_seconds(text: str) -> Seconds | None:
    """
    `ps` CPU time, `[[dd-]hh:]mm:ss.ss`, in seconds; None when it is not in that shape
    """
    match = re.fullmatch(r"(?:(?:(\d+)-)?(?:(\d+):))?(\d+):(\d+(?:\.\d+)?)", text)

    if not match:
        return None

    days, hours, minutes, seconds = match.groups()
    return int(days or 0) * 86400 + int(hours or 0) * 3600 + int(minutes) * 60 + float(seconds)


def to_line(process: Process, rate: Percent) -> str:
    return f"{process.pid:>7} {process.ppid:>7} {rate:>6.1f} {to_size(memory(process)):>8} {process.fields[1]:>11}  {clip(name(process), CLIP)}"


def _count(raw: str) -> int:
    try:
        count = int(raw)
    except ValueError:
        raise ArgumentTypeError(f"not a whole number: {raw}") from None

    if not 1 <= count <= MAX_COUNT:
        raise ArgumentTypeError(f"the count must be from 1 to {MAX_COUNT}")

    return count


def _pattern(raw: str) -> re.Pattern[str]:
    if not raw.strip():
        raise ArgumentTypeError("the filter must not be empty: name what to look for")

    try:
        pattern = re.compile(raw, re.IGNORECASE)
    except re.error as error:
        raise ArgumentTypeError(f"not a regular expression: {error}") from None

    if pattern.search(""):
        raise ArgumentTypeError("the filter matches the empty string, so it would match every process: name what to look for")

    return pattern


def _create_arg_parser() -> ArgumentParser:
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--by", choices=RANKINGS, default="cpu", help="rank by cpu (default) or memory")
    parser.add_argument("--count", type=_count, default=DEFAULT_COUNT, help=f"processes to show, 1 to {MAX_COUNT}")
    parser.add_argument("--filter", type=_pattern, default=None, help="case-insensitive regex on the process name")
    return parser


if __name__ == "__main__":
    sys.exit(main())
