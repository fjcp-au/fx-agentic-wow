"""
Run long test commands, from a repo's root, with their full output in a log
under its tmp/, and summarise the log: the nextest totals, every failure with its first lines
(failures with the same output shown once), the coverage totals, and where
the full log is.
"""

import os
import re
import subprocess

from dataclasses import dataclass, field
from itertools   import chain
from pathlib     import Path
from typing      import Self

from _qos        import under_prefix


type Line     = str
type ExitCode = int
type Percent  = float

EXCERPT_LINES   = 5
EXCERPTED_TESTS = 10
ERROR_LINES     = 8
TAIL_LINES      = 10
LINE_WIDTH      = 200
REPORT_BUDGET   = 8000
LOG_DIR         = "tmp"

# a test run gains nothing from cargo's incremental cache, which is a large share of a repo's build cache; every command
# the log runs gets the same value, since a changed one rebuilds what the last build left
CARGO_ENV = {"CARGO_INCREMENTAL": "0"}

# nextest's status lines (`FAIL [   0.017s] (2/4) probe tests::fails`), its
# per-test output headers (`stderr ───`) and its totals (`Summary [ ... ]`);
# after the totals it lists each failure again, which is the part read here,
# since `immediate-final` prints the output twice
STATUS  = re.compile(r"^\s*(?P<status>[A-Z][A-Z0-9 -]*?) \[[^\]]*\] (?:\([^)]*\) )?(?P<name>\S+ \S+)\s*$")
SECTION = re.compile(r"^\s*(?P<stream>stdout|stderr) ─+\s*$")
SUMMARY = re.compile(r"^\s*Summary \[")
ERROR   = re.compile(r"^error(\[\w+\])?: ")
POINTER = re.compile(r"^\s*--> ")
NOISE   = re.compile(r"^(note: run with `RUST_BACKTRACE=1`.*|running \d+ tests?|failures:)$")
THREAD  = re.compile(r"^thread '[^']*'(?: \(\d+\))? (?=panicked at )")
CUT     = "... the report is cut short here: every failure is listed after the log's `Summary` line"

# cargo llvm-cov --summary-only: a metric's percentage is two columns after
# its count (`Lines  Missed Lines  Cover`, `Functions  Missed Functions  Executed`)
METRICS = ("Lines", "Functions", "Regions")


@dataclass
class Failure:
    status:  str
    name:    str
    excerpt: list[Line]

    @property
    def binary(self) -> str:
        return self.name.split(" ", 1)[0]

    @property
    def test(self) -> str:
        test = self.name.split(" ", 1)[1]
        return test if self.status == "FAIL" else f"{test} ({self.status})"

    @property
    def leaf(self) -> str:
        return self.name.split(" ", 1)[1].rsplit("::", 1)[-1]

    # the excerpt with the test's own name masked, so failures differing only
    # by it (a golden file named after its scenario) count as the same output
    @property
    def key(self) -> tuple[str, ...]:
        name = re.compile(rf"\b{re.escape(self.leaf)}\b")
        return (self.status, *(name.sub("<TEST>", line) for line in self.excerpt))

    def to_lines(self) -> list[Line]:
        return [f"{self.status} {self.name}", *(f"    {_clip(line)}" for line in self.excerpt)]


@dataclass
class Group:
    first:  Failure
    others: list[Failure]

    @property
    def members(self) -> list[Failure]:
        return [self.first, *self.others]

    def to_lines(self) -> list[Line]:
        if not self.others:
            return self.first.to_lines()
        return [*self.first.to_lines(), f"  and {len(self.others)} more with the same output:",
                *(f"  {line}" for line in _by_binary(self.others))]


@dataclass
class Coverage:
    metric:  str
    percent: Percent
    missed:  int
    total:   int

    def to_line(self) -> Line:
        return f"{self.metric.lower()} {self.percent:.2f}% ({self.missed} of {self.total} missed)"


@dataclass
class Run:
    code: ExitCode
    text: str

    @property
    def ok(self) -> bool:
        return self.code == 0

    @property
    def lines(self) -> list[Line]:
        return self.text.splitlines()

    def failures(self) -> list[Failure]:
        lines = self.lines
        if (summary := next((i for i in reversed(range(len(lines))) if SUMMARY.match(lines[i])), None)) is None:
            return []
        # nextest indents all it lists; what follows (`error: test run
        # failed`, llvm-cov's table, stray stderr) is not a failure's output
        listed = lines[summary + 1:]
        tail   = listed[:next((i for i, line in enumerate(listed) if line and not line[0].isspace()), len(listed))]
        starts = [i for i, line in enumerate(tail) if STATUS.match(line)]
        ends   = [*starts[1:], len(tail)]
        return [_failure(tail[start], tail[start + 1:end]) for start, end in zip(starts, ends)]

    def nextest_summary(self) -> Line | None:
        return next((line.strip() for line in reversed(self.lines) if SUMMARY.match(line)), None)

    def coverage(self) -> list[Coverage]:
        lines   = self.lines
        headers = [line for line in lines if line.startswith("Filename")]
        totals  = [line for line in lines if line.startswith("TOTAL")]
        if not headers or not totals:
            return []
        names  = re.split(r"\s{2,}", headers[-1].strip())
        values = totals[-1].split()
        if len(names) != len(values):
            return []
        return [_coverage(metric, values[names.index(metric):]) for metric in METRICS if metric in names]

    def coverage_line(self) -> Line | None:
        if covered := self.coverage():
            return "coverage: " + ", ".join(each.to_line() for each in covered)
        return None

    def line_coverage(self) -> Percent | None:
        return next((each.percent for each in self.coverage() if each.metric == "Lines"), None)

    def errors(self) -> list[Line]:
        lines  = self.lines
        picked = chain.from_iterable(
            [line, *(lines[i + 1:i + 2] if i + 1 < len(lines) and POINTER.match(lines[i + 1]) else [])]
            for i, line in enumerate(lines) if ERROR.match(line)
        )
        return [_clip(line) for line in picked][:ERROR_LINES]

    def tail(self) -> list[Line]:
        return [_clip(line) for line in self.lines if line.strip()][-TAIL_LINES:]

    def report(self) -> list[Line]:
        if failures := self.failures():
            groups      = _grouped(failures)
            shown, rest = groups[:EXCERPTED_TESTS], list(chain.from_iterable(g.members for g in groups[EXCERPTED_TESTS:]))
            lines = [f"{len(failures)} failed:", *chain.from_iterable(g.to_lines() for g in shown)]
            if rest:
                lines += [f"and {len(rest)} more, by name (their output is in the log):", *_by_binary(rest)]
            return _within_budget(lines)
        return self.errors() or self.tail()


@dataclass
class Log:
    path: Path
    root: Path
    env:  dict[str, str] = field(default_factory=dict)

    @classmethod
    def from_name(cls, name: str, root: Path, env: dict[str, str] | None = None) -> Self:
        path = (root / LOG_DIR / f"{name}.log").resolve()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return cls(path, root, env or {})

    def run(self, command: list[str], extra_env: dict[str, str] | None = None) -> Run:
        extra   = extra_env or {}
        command = under_prefix(command)
        shown = " ".join([*(f"{key}={value}" for key, value in extra.items()), *command])
        start = self.path.stat().st_size
        with self.path.open("a", encoding="utf-8") as log:
            log.write(f"$ {shown}\n")
            log.flush()
            code = subprocess.run(command, stdout=log, stderr=subprocess.STDOUT, env=os.environ | CARGO_ENV | self.env | extra, cwd=self.root).returncode
        return Run(code, self.path.read_bytes()[start:].decode("utf-8", errors="replace"))

    def read(self, command: list[str]) -> tuple[ExitCode, str]:
        """
        Run a command whose standard output is wanted as data; the command, its output and its errors all go to the log too
        """
        command = under_prefix(command)

        with self.path.open("a", encoding="utf-8") as log:
            log.write(f"$ {' '.join(command)}\n")
            log.flush()
            done = subprocess.run(command, stdout=subprocess.PIPE, stderr=log, text=True, encoding="utf-8", errors="replace", env=os.environ | CARGO_ENV | self.env, cwd=self.root)
            log.write(done.stdout)
        return done.returncode, done.stdout

    def note(self, line: Line) -> None:
        with self.path.open("a", encoding="utf-8") as log:
            log.write(f"{line}\n")

    def footer(self) -> Line:
        return f"full log: {self.path} (read-file or grep it)"

    def show(self, *lines: Line | None) -> None:
        print("\n".join([line for line in lines if line] + [self.footer()]))


def _failure(status_line: Line, block: list[Line]) -> Failure:
    match = STATUS.match(status_line)
    assert match
    return Failure(match["status"].strip(), match["name"], _excerpt(block))


def _excerpt(block: list[Line]) -> list[Line]:
    body = [line.removeprefix("    ") for line in block if not ERROR.match(line)]
    if (stderr := next((i for i, line in enumerate(body) if (m := SECTION.match(line)) and m["stream"] == "stderr"), None)) is not None:
        after = body[stderr + 1:]
        if (panic := next((i for i, line in enumerate(after) if "panicked at" in line), None)) is not None:
            return _meaningful(after[panic:])[:EXCERPT_LINES]
    return _meaningful(body)[-EXCERPT_LINES:]


def _meaningful(lines: list[Line]) -> list[Line]:
    return [THREAD.sub("", line) for line in lines if line.strip() and not SECTION.match(line) and not NOISE.match(line)]


def _grouped(failures: list[Failure]) -> list[Group]:
    groups: dict[tuple[str, ...], Group] = {}
    for failure in failures:
        if (group := groups.get(failure.key)) is None:
            groups[failure.key] = Group(failure, [])
        else:
            group.others.append(failure)
    return list(groups.values())


def _by_binary(failures: list[Failure]) -> list[Line]:
    binaries: dict[str, list[str]] = {}
    for failure in failures:
        binaries.setdefault(failure.binary, []).append(failure.test)
    return [f"  {binary}: {', '.join(tests)}" for binary, tests in binaries.items()]


def _within_budget(lines: list[Line]) -> list[Line]:
    # names are never clipped one by one, so a long list is cut whole, at a name
    if len(text := "\n".join(lines)) <= REPORT_BUDGET:
        return lines
    cut = text[:REPORT_BUDGET]
    return [*cut[:max(cut.rfind("\n"), cut.rfind(", "))].splitlines(), CUT]


def _coverage(metric: str, values: list[str]) -> Coverage:
    total, missed, percent = values[0], values[1], values[2]
    return Coverage(metric, float(percent.rstrip("%")) if percent.endswith("%") else 100.0, int(missed), int(total))


def _clip(line: Line) -> Line:
    return line if len(line) <= LINE_WIDTH else line[:LINE_WIDTH - 1] + "…"
