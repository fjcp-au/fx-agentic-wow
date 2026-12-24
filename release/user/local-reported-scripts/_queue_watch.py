"""
The watcher behind queues.py watch: redraws on change, runs the check every five minutes.
"""

import os
import sys
import time
from collections.abc import Callable
from dataclasses     import dataclass, field
from pathlib         import Path

import _backlog as backlog
import _build_state as build_state
import _queue_check as queue_check
import _queues as queues

type Seconds = float

POLL:        Seconds = 5
QUIET_AFTER: Seconds = 2
MIN_GAP:     Seconds = 10
MAX_WAIT:    Seconds = 30
CHECK_EVERY: Seconds = 300
HEAT_EVERY:  Seconds = 60
CODE:        tuple[Path, ...] = tuple(Path(__file__).parent / name for name in ("_queues.py", "_queue_check.py", "_queue_watch.py", "_build_state.py", "_build_chart.py"))


def reexec() -> None:
    os.execv(sys.executable, [sys.executable, *sys.argv])


@dataclass
class Watcher:
    paths:   queues.Paths
    repos:   Path
    seen:    float         = 0.0
    changed: Seconds | None = None
    first:   Seconds | None = None
    drawn:   Seconds | None = None
    checked: Seconds | None = None
    problems: list[str]    = field(default_factory=list)
    code:     tuple[Path, ...] = CODE
    restart:  Callable[[], None] = reexec
    loaded:   float        = field(default_factory=time.time)
    cache:    backlog.ItemCache = field(default_factory=backlog.ItemCache, repr=False)
    moves:    queues.Moves | None = field(default=None, repr=False)
    read_heat: Callable[[], int | None] = build_state.read_heat
    heat:      int | None = None
    heat_at:   Seconds | None = None

    def run(self, sleep: Callable[[Seconds], None] = time.sleep, clock: Callable[[], Seconds] = time.monotonic) -> None:
        while True:
            self.safely(clock())
            sleep(POLL)

    def safely(self, now: Seconds) -> None:
        try:
            self.tick(now)
        except Exception as error:  # the loop must outlive any one failure
            self.problems.append(str(error))
            print(f"queues.py watch: {error}", file=sys.stderr)

    def tick(self, now: Seconds) -> None:
        queue_check.repos_under.cache_clear()  # 180426: the watcher outlives every pass, so each reads git afresh
        if self.changed_code():
            self.restart_if_sound()
        newest = self.newest()
        if newest > self.seen:
            self.seen, self.changed = newest, now
            self.first = now if self.first is None else self.first
        due = self.checked is None or now - self.checked >= CHECK_EVERY
        heat_changed = self.heat_moved(now)
        if due or heat_changed or self.redraw_due(now):
            self.changed = self.first = None
            self.drawn   = now
            self.load().draw(self.heat)
        if due:
            self.checked = now
            self.write_check()

    def heat_moved(self, now: Seconds) -> bool:
        if self.heat_at is not None and now - self.heat_at < HEAT_EVERY:
            return False
        first, level = self.heat_at is None, self.read_heat()
        self.heat_at = now
        moved, self.heat = level != self.heat, level
        return moved and not first

    def load(self) -> queues.Queues:
        # the watcher outlives every redraw, so it keeps the parsed items and reparses only what changed (113447)
        self.moves = self.moves or queues.Moves(self.paths.moves)
        return queues.Queues.from_paths(self.paths, self.cache, self.moves)

    def redraw_due(self, now: Seconds) -> bool:
        # the comms agents edit items every few seconds, so a redraw waits for a quiet spell, but never more than MAX_WAIT, and never runs twice within MIN_GAP (111341)
        if self.changed is None or self.first is None:
            return False
        settled = now - self.changed >= QUIET_AFTER or now - self.first >= MAX_WAIT
        return settled and (self.drawn is None or now - self.drawn >= MIN_GAP)

    def restart_if_sound(self) -> None:
        if broken := self.broken_code():
            self.loaded = time.time()  # wait for the next save rather than retry the broken one
            self.problems.append(broken)
            print(f"queues.py watch: not restarting: {broken}", file=sys.stderr)
        else:
            self.restart()

    def broken_code(self) -> str | None:
        for path in self.code:
            try:
                compile(path.read_text(encoding="utf-8"), str(path), "exec")
            except (SyntaxError, ValueError, OSError) as error:
                return f"{path.name}: {error}"
        return None

    def changed_code(self) -> bool:
        return any(path.stat().st_mtime > self.loaded for path in self.code if path.exists())

    def write_check(self) -> None:
        lines = queue_check.Check.from_queues(self.load(), self.repos, queues.ROOT.parent, queues.INSTALLED).lines()
        queues.write_atomically(self.paths.out / queues.CHECK_FILE, "".join(f"{line}\n" for line in lines))

    def newest(self) -> float:
        files = [self.paths.backlog, *self.paths.backlog.glob("*.md"), self.paths.controls, self.paths.builds, *([self.paths.build_controls] if self.paths.build_controls else [])]
        return max((path.stat().st_mtime for path in files if path.exists()), default=0.0)
