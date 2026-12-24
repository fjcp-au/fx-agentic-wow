"""
The sandboxed half of a candidate run: merge main and the waiting branches in the repo's clone, run its suite once, and find the branch that fails it
"""

from __future__ import annotations

import os
import signal
import subprocess
import time

from collections.abc import Callable
from dataclasses     import dataclass, field
from pathlib         import Path
from typing          import TextIO

from _candidate import Merged, Waiting, checkout_of, merge_branches


type Halt = Callable[[], bool]

CHECK_SECONDS = 5
BEAT_SECONDS  = 30
KILL_SECONDS  = 10
OUTPUT_LINES  = 20
SUITE_LOG     = "suite.log"


class CheckoutBroken(Exception): ...


class Halted(Exception): ...


@dataclass
class Outcome:
    """
    What one run did: how it ended, which branches merged and which conflicted, the failing item, and the last lines of the suite's output
    """
    result: str            = "stopped"
    merged: Merged | None  = None
    failed: Waiting | None = None
    output: str            = ""


@dataclass
class Suite:
    """
    One repo's suite runs: each one in its own process group, watched every few seconds for a stop or the deadline, and killed (TERM, then KILL) when either comes
    """
    command: list[str]
    root:    Path
    halt:    Halt
    beat:    Callable[[], None]
    output:  str = field(default="")

    def run(self) -> int:
        """
        The suite's exit code; raises Halted when it was stopped, so the run ends as stopped
        """
        log = checkout_of(self.root).parent / SUITE_LOG

        try:
            with log.open("w", encoding="utf-8") as sink:
                return self._watched(sink)
        finally:
            self.output = "\n".join(log.read_text(encoding="utf-8", errors="replace").splitlines()[-OUTPUT_LINES:])

    def _watched(self, sink: TextIO) -> int:
        try:
            child = subprocess.Popen(self.command, cwd=checkout_of(self.root), stdout=sink, stderr=subprocess.STDOUT, start_new_session=True)
        except FileNotFoundError:
            sink.write(f"{self.command[0]}: command not found\n")
            return 127

        beaten = time.time()

        while True:
            try:
                return child.wait(timeout=CHECK_SECONDS)
            except subprocess.TimeoutExpired:
                pass

            if time.time() - beaten >= BEAT_SECONDS:
                beaten = time.time()
                self.beat()

            if self.halt():
                self._kill(child)
                raise Halted

    @staticmethod
    def _kill(child: subprocess.Popen) -> None:
        try:
            os.killpg(child.pid, signal.SIGTERM)
            child.wait(timeout=KILL_SECONDS)
        except subprocess.TimeoutExpired:
            try:
                os.killpg(child.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass

            child.wait()
        except ProcessLookupError:
            child.wait()


def run_request(root: Path, entries: list[Waiting], suite: list[str], main: str, halt: Halt, beat: Callable[[], None]) -> Outcome:
    """
    Merge main and the entries in the repo's clone and run the suite once, isolating a failure by halving; `halt` says whether to stop (a stop file, or the deadline) and `beat` is called now and then while the suite runs
    """
    outcome = Outcome()
    runs    = Suite(suite, root, halt, beat)

    try:
        _build(root, entries, runs, main, outcome)
    except Halted:
        outcome.result = "stopped"
    except CheckoutBroken:
        outcome.result = "broken"
    except (subprocess.TimeoutExpired, OSError) as error:
        outcome.result = "broken"
        runs.output    = f"{type(error).__name__}: {error}"

    outcome.output = runs.output
    return outcome


def _build(root: Path, entries: list[Waiting], runs: Suite, main: str, outcome: Outcome) -> None:
    """
    Inside the sandbox: merge main and the branches, then run the suite once in the clone
    """
    outcome.merged = merged = merge_branches(root, entries, main, runs.beat)

    if merged.broken is not None:
        runs.output = merged.broken
        raise CheckoutBroken

    if entries and not merged.merged:
        outcome.result = "conflict"
        return

    code           = runs.run()
    outcome.result = "passed" if code == 0 else "failed"

    if code == 0:
        return

    if merged.merged:
        _isolate(root, merged, runs, main, outcome)
    else:
        _main_alone_failed(root, runs, main, outcome)


def _main_alone_failed(root: Path, runs: Suite, main: str, outcome: Outcome) -> None:
    """
    Main alone failed (no branches were asked for): run it once more; a second failure is main-failed, a pass is flaky
    """
    outcome.result = "flaky" if _suite_on(root, [], runs, main)[0] == 0 else "main-failed"


def _suite_on(root: Path, entries: list[Waiting], runs: Suite, main: str) -> tuple[int, Merged]:
    """
    One more suite run on main plus the entries (main alone for none); first the stop check, as heavy scripts do between phases
    """
    if runs.halt():
        raise Halted

    merged = merge_branches(root, entries, main, runs.beat)

    if merged.broken is not None:
        runs.output = merged.broken
        raise CheckoutBroken

    return runs.run(), merged


def _isolate(root: Path, first: Merged, runs: Suite, main: str, outcome: Outcome) -> None:
    """
    The suite failed: find the first prefix of the merged branches that fails (halving); its last branch is the failing item; then run the rest without it once, when there is a rest
    - landing on the first branch, main alone runs first: if it fails, no item is blamed (main-failed)
    - landing on the last branch with no failing prefix seen, all run once more: if that passes the failure was flaky, and no item is blamed or released
    - a failure that needs two branches together blames the later one: the earlier passed only in that order
    """
    branches  = first.merged
    low, high = 1, len(branches)

    while low < high:
        middle = (low + high) // 2

        if _suite_on(root, branches[:middle], runs, main)[0] == 0:
            low = middle + 1
        else:
            high = middle

    if low == 1 and _suite_on(root, [], runs, main)[0] != 0:
        outcome.result = "main-failed"
        return

    if high == len(branches) and _suite_on(root, branches, runs, main)[0] == 0:
        outcome.result = "flaky"
        return

    outcome.failed = failing = branches[low - 1]
    rest                     = [each for each in branches if each is not failing]

    if not rest:
        return

    rest_code, again = _suite_on(root, rest, runs, main)

    if rest_code != 0:
        return

    outcome.merged = Merged(again.merged, first.conflicts + again.conflicts, blockers=first.blockers | again.blockers)
    outcome.result = "passed"
