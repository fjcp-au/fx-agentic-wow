"""
112554: when the `board` command draws: when a writer asked, a file changed, the heat moved, or the floor passed.
Each pass is a new process, so the state lives in docs/queues/board-draw.json and the requests in docs/queues/board-requests/ (both git-ignored).
"""

import json
import os
import time
import tomllib
from collections.abc import Callable
from dataclasses     import asdict, dataclass, field
from pathlib         import Path

SECTION:      str             = "board"
KEYS:         tuple[str, ...] = ("floor", "heat-every")
STATE_FILE:   str             = "board-draw.json"
BOARD_FILE:   str             = "backlog-board.html"
REQUESTS_DIR: str             = "board-requests"


class BoardError(Exception): ...


def request(out: Path) -> Path:
    """
    A writer's last step: ask the board loop for a redraw; one file per request, so none is lost
    """
    folder = out / REQUESTS_DIR
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{time.time_ns()}-{os.getpid()}"
    path.write_text("", encoding="utf-8")
    return path


@dataclass(frozen=True)
class Settings:
    floor:      float
    heat_every: float

    @classmethod
    def read(cls, controls: Path) -> "Settings":
        # no default in code: a missing or bad key stops the command, naming the key and the file
        data = tomllib.loads(controls.read_text(encoding="utf-8")) if controls.exists() else {}
        each = data.get(SECTION, {})
        for key in KEYS:
            value = each.get(key)
            if type(value) not in (int, float) or value <= 0:
                raise BoardError(f"{controls}: [{SECTION}] {key} is a number of seconds above zero, not {value!r}")
        return cls(*(float(each[key]) for key in KEYS))


@dataclass
class State:
    seen:       float        = 0.0
    changed:    bool         = False
    drawn:      float | None = None
    heat:       int | None   = None
    heat_at:    float | None = None
    heat_moved: bool         = False

    @classmethod
    def load(cls, path: Path) -> "State":
        try:
            return cls(**json.loads(path.read_text(encoding="utf-8")))
        except (OSError, ValueError, TypeError):
            return cls()  # no or damaged state: the first pass draws

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        temp = path.with_name(f"{path.name}.{os.getpid()}.tmp")  # unique, so a hand-run pass beside the loop cannot lose the other's file
        temp.write_text(json.dumps(asdict(self)), encoding="utf-8")
        os.replace(temp, path)


def newest(files: list[Path], folder: Path) -> float:
    """
    The newest file time over the backlog folder, its items, and the control and build files: the safety net for writers that queue no request
    """
    every = [folder, *folder.glob("*.md"), *files]
    return max((path.stat().st_mtime for path in every if path.exists()), default=0.0)


@dataclass
class Gate:
    """
    One pass: `look` takes in what was asked and changed and says whether to draw; `drawn` records a draw that finished
    """
    path:     Path
    settings: Settings
    state:    State
    requests: Path
    board:    Path
    waiting:  list[Path] = field(default_factory=list)
    level:    int | None = None

    @classmethod
    def at(cls, out: Path, controls: Path) -> "Gate":
        path = out / STATE_FILE
        return cls(path, Settings.read(controls), State.load(path), out / REQUESTS_DIR, out / BOARD_FILE)

    def look(self, now: float, latest: float, read_heat: Callable[[], int | None]) -> bool:
        state, cfg = self.state, self.settings
        self.waiting = sorted(self.requests.glob("*")) if self.requests.is_dir() else []  # only these are cleared after the draw: a later one waits for the next pass
        if latest > state.seen:
            state.seen, state.changed = latest, True  # a file time, so an edit made during a draw is seen by the next pass
        if state.heat_at is None or now - state.heat_at >= cfg.heat_every:
            level = read_heat()
            if state.heat_at is not None and level != state.heat:  # a move stays a reason until a draw finishes
                state.heat_moved = True
            state.heat_at, state.heat = now, level
        reason     = bool(self.waiting) or state.changed or state.heat_moved or state.drawn is None or not self.board.exists() or now - state.drawn >= cfg.floor
        self.level = state.heat
        state.save(self.path)  # a pass that does not draw still keeps what it saw
        return reason

    def drawn(self, began: float) -> None:
        """
        Record a finished draw; `drawn` is the draw's start, so the floor is not skipped
        """
        state = self.state
        state.drawn, state.changed, state.heat_moved = began, False, False
        state.save(self.path)
        for each in self.waiting:
            each.unlink(missing_ok=True)
