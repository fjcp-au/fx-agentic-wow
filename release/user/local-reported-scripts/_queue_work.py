"""
The per-item view of queues.py waits ID (105957, 091343 D2): each stage's time from the item's moves, and its real work in that stage.
The real work is the first and last of the item's commits (every repo under the repos folder, the message carrying its 6-digit id) and held build slots (slots.jsonl).
A stage move lags the work, so the work is placed by the stage the item stood in when it happened.
"""

import json
import re
import subprocess
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from datetime    import datetime
from pathlib     import Path

type Parse = Callable[[str], tuple[str, str] | None]

STATES: tuple[str, ...] = ("todo", "doing", "done")
SHOWN:  str             = "%m-%d %H:%M"
# a commit that touches only these is the queue's own bookkeeping (filing, verdicts, send-backs, notes): it follows a move, so it is no work
BOOKKEEPING: tuple[str, ...] = ("docs/product-backlog/", "docs/queues/")


@dataclass(frozen=True)
class Activity:
    start: datetime
    end:   datetime
    kind:  str


@dataclass(frozen=True)
class Segment:
    stage: str
    state: str
    start: datetime
    end:   datetime | None


def segments(moves: Iterable[tuple[datetime, str, str]], parse: Parse) -> list[Segment]:
    # a segment runs from a move into a stage's state to the next move; a move that changes nothing, or into no stage, ends the one before
    found: list[Segment] = []
    for at, source, target in sorted(moves, key=lambda move: move[0]):
        if source == target:
            continue
        if found and found[-1].end is None:
            found[-1] = Segment(found[-1].stage, found[-1].state, found[-1].start, at)
        if (parsed := parse(target)) is not None:
            found.append(Segment(parsed[0], parsed[1], at, None))
    return found


def commits(repos: Path, item_id: str) -> list[Activity]:
    # --all also finds a rebased or cherry-picked copy of a commit, which then counts twice; a commit with no files is counted
    own   = re.compile(rf"(?<!\d){re.escape(item_id)}(?!\d)")
    found: list[Activity] = []
    for folder in sorted(repos.iterdir()) if repos.is_dir() else []:
        if not (folder / ".git").exists():
            continue
        done = subprocess.run(["git", "-C", str(folder), "log", "--all", f"--grep={item_id}", "--name-only", "--format=%x01%ct%x02%B%x03"], capture_output=True, text=True, check=False)
        for block in done.stdout.split("\x01")[1:] if done.returncode == 0 else []:
            stamp, _, rest = block.partition("\x02")
            message, _, names = rest.partition("\x03")
            files = [name for name in names.splitlines() if name]
            if own.search(message) and not (files and all(name.startswith(BOOKKEEPING) for name in files)):
                at = datetime.fromtimestamp(int(stamp)).astimezone()
                found.append(Activity(at, at, "commit"))
    return found


def held_slots(slots: Path, item_id: str) -> list[Activity]:
    found: list[Activity] = []
    for line in slots.read_text(encoding="utf-8").splitlines() if slots.exists() else []:
        try:
            data = json.loads(line)
        except json.JSONDecodeError:
            continue
        named = [part.strip()[-6:] for part in str(data.get("item", "")).split(",")]
        if data.get("event") in ("free", "lapse") and item_id in named and isinstance(data.get("held"), (int, float)):
            end = datetime.fromisoformat(data["ts"])
            found.append(Activity(end.fromtimestamp(end.timestamp() - data["held"], end.tzinfo), end, "slot"))
    return found


@dataclass
class Row:
    stage:   str
    seconds: dict[str, float]      = field(default_factory=lambda: dict.fromkeys(STATES, 0.0))
    work:    list[Activity]        = field(default_factory=list)

    def line(self) -> str:
        times = "".join(f"{self.seconds[state] / 60:>8.1f} m" for state in STATES)
        if not self.work:
            return f"{self.stage:<16}{times}   no commit or build slot found"
        first = min(each.start for each in self.work)
        last  = max(each.end for each in self.work)
        count = sum(1 for each in self.work if each.kind == "commit")
        held  = sum((each.end - each.start).total_seconds() for each in self.work if each.kind == "slot") / 60
        return f"{self.stage:<16}{times}   {first.strftime(SHOWN)} to {last.strftime(SHOWN)} ({(last - first).total_seconds() / 60:.0f} m): {count} commit{'' if count == 1 else 's'}, {held:.0f} m held"


def report(title: str, moves: Iterable[tuple[datetime, str, str]], parse: Parse, work: Iterable[Activity], now: datetime) -> str:
    stands = segments(moves, parse)
    if not stands:
        return f"{title}\nno stage moves logged for it"
    rows: dict[str, Row] = {}
    for each in stands:
        row = rows.setdefault(each.stage, Row(each.stage))
        row.seconds[each.state] += ((each.end or now) - each.start).total_seconds()
    for activity in sorted(work, key=lambda each: each.start):
        # before the first move, the first stage; after the last, the last
        inside = next((each for each in reversed(stands) if each.start <= activity.start), stands[0])
        rows[inside.stage].work.append(activity)
    head = f"{'stage':<16}{'todo':>10}{'doing':>10}{'done':>10}   real work"
    return "\n".join([title, head, *(row.line() for row in rows.values())])
