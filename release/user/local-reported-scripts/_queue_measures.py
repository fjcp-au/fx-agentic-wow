"""
The flow's measures (124403): released per hour, latency, steadiness, send-backs and the human's questions per release, by week.
Before the moves log began, the item files' git history gives the stage moves, the flags and the closes.
"""

import json
import re
import statistics
import subprocess
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass
from datetime    import datetime, timedelta
from pathlib     import Path
from typing      import Self

import _backlog as backlog

type Parse = Callable[[str], tuple[str, str] | None]

STAGE_TAG:  re.Pattern[str] = re.compile(r"^[a-z]+(?:-[a-z]+)*-(?:todo|doing|done)$")
ITEM_FILE:  re.Pattern[str] = re.compile(r"^diff --git a/docs/product-backlog/(?:z_archive/)?(\d{14})-[^ ]*\.md ")
QUESTION:   str             = "needs-human"
HOLDING:    tuple[str, ...] = (QUESTION, backlog.PAUSE)


def stage_of(tags: Iterable[str]) -> str:
    return next((tag for tag in tags if STAGE_TAG.fullmatch(tag)), "")


@dataclass(frozen=True)
class Change:
    time:       datetime
    item:       str
    old_tags:   tuple[str, ...] | None
    new_tags:   tuple[str, ...] | None
    old_status: str = ""
    new_status: str = ""

    def to_json(self) -> dict[str, object]:
        return {"time": self.time.isoformat(), "item": self.item, "old": self.old_tags, "new": self.new_tags, "old_status": self.old_status, "new_status": self.new_status}

    @classmethod
    def from_json(cls, data: dict[str, object]) -> Self:
        old, new = data["old"], data["new"]
        return cls(datetime.fromisoformat(str(data["time"])), str(data["item"]), None if old is None else tuple(old), None if new is None else tuple(new),  # type: ignore[arg-type]
                   str(data["old_status"]), str(data["new_status"]))


def parse_tags(line: str) -> tuple[str, ...]:
    return tuple(tag.strip() for tag in line.split("[", 1)[-1].rsplit("]", 1)[0].split(",") if tag.strip())


def changes_from_patch(text: str) -> list[Change]:
    """
    Reads `git log --reverse --no-renames -U0 --format=@@%cI -p` of the item files: one change per item per commit.
    A file moved to the archive shows as a deletion and an addition, whose tags and status match, so it changes nothing.
    """
    found:   list[Change]                            = []
    time:    datetime | None                         = None
    pending: dict[str, dict[str, object]]            = {}
    item = ""

    def flush() -> None:
        for each, seen in pending.items():
            old, new = seen.get("old"), seen.get("new")
            if time is not None and (old is not None or new is not None):
                found.append(Change(time, each, old, new, str(seen.get("old_status", "")), str(seen.get("new_status", ""))))  # type: ignore[arg-type]
        pending.clear()

    for line in text.splitlines():
        if line.startswith("@@") and not line.startswith("@@ "):
            flush()
            time = datetime.fromisoformat(line[2:].strip())
        elif match := ITEM_FILE.match(line):
            item = match.group(1)
            pending.setdefault(item, {})
        elif item and line.startswith(("-tags:", "+tags:")):
            pending[item]["old" if line[0] == "-" else "new"] = parse_tags(line)
        elif item and line.startswith(("-status:", "+status:")):
            pending[item]["old_status" if line[0] == "-" else "new_status"] = line.split(":", 1)[1].strip()
    flush()
    return [change for change in found if change.old_tags != change.new_tags or change.old_status != change.new_status]


def changes_from_git(repo: Path, revisions: str) -> list[Change]:
    command = ["git", "-C", str(repo), "log", "--reverse", "--no-renames", "-U0", "--format=@@%cI", "-G^(tags|status):", revisions, "-p", "--", "docs/product-backlog"]
    return changes_from_patch(subprocess.run(command, capture_output=True, text=True, check=True).stdout)


@dataclass(frozen=True)
class Step:
    time:   datetime
    source: str
    target: str


@dataclass(frozen=True)
class Life:
    item:    str
    steps:   tuple[Step, ...]
    closed:  datetime | None
    holds:   tuple[tuple[datetime, datetime], ...]
    asks:    tuple[datetime, ...]

    @property
    def began(self) -> datetime | None:
        return self.steps[0].time if self.steps else None

    def latency(self) -> float | None:
        # a released item's seconds from its first move to its close, with the time it waited on the human or was paused left out
        if self.closed is None or self.began is None:
            return None
        held = sum((min(end, self.closed) - max(start, self.began)).total_seconds() for start, end in self.holds if end > self.began and start < self.closed)
        return max((self.closed - self.began).total_seconds() - held, 0.0)

    def backs(self, order: Sequence[str], parse: Parse) -> list[Step]:
        found = []
        for step in self.steps:
            before, after = parse(step.source), parse(step.target)
            if before and after and order.index(after[0]) < order.index(before[0]):
                found.append(step)
        return found


@dataclass(frozen=True)
class Flow:
    lives:  tuple[Life, ...]
    # when stage tags and needs-human were first seen: weeks before them have no send-backs or questions to count, which is not zero
    staged: datetime | None = None
    asked:  datetime | None = None

    @classmethod
    def from_sources(cls, changes: Iterable[Change], moves: Iterable[tuple[datetime, str, str, str]], cutoff: datetime | None) -> Self:
        """
        Moves are (time, item, from, to).
        Stage moves and closes come from the git changes before the cutoff and from the moves log after it; flags always come from the changes.
        A parent closes when its children do, so it is no release of its own and is left out.
        """
        changes = list(changes)
        moves   = list(moves)
        parents = {tag.removeprefix("parent-") for change in changes for tag in change.new_tags or () if tag.startswith("parent-")}
        staged  = min([change.time for change in changes if stage_of(change.new_tags or ())] + [time for time, *_ in moves if cutoff is None or time >= cutoff], default=None)
        asked   = min((change.time for change in changes if QUESTION in (change.new_tags or ())), default=None)
        steps:   dict[str, list[Step]]      = {}
        closed:  dict[str, datetime]        = {}
        marks:   dict[str, list[tuple[datetime, bool]]] = {}
        asks:    dict[str, list[datetime]]  = {}
        for change in sorted(changes, key=lambda each: each.time):
            old, new = change.old_tags or (), change.new_tags or ()
            if cutoff is None or change.time < cutoff:
                if change.old_tags is None and change.new_tags is not None:
                    steps.setdefault(change.item, []).append(Step(change.time, "", "filed"))
                if (before := stage_of(old)) != (after := stage_of(new)) and after:
                    steps.setdefault(change.item, []).append(Step(change.time, before, after))
                if change.new_status == "done" and change.old_status != "done":
                    closed.setdefault(change.item, change.time)
            if change.new_tags is not None:
                held = any(tag in change.new_tags for tag in HOLDING)
                if held != any(tag in old for tag in HOLDING):
                    marks.setdefault(change.item, []).append((change.time, held))
                if QUESTION in change.new_tags and QUESTION not in old:
                    asks.setdefault(change.item, []).append(change.time)
        for time, item, source, target in sorted(moves):
            if cutoff is not None and time < cutoff:
                continue
            if target == "closed":
                closed.setdefault(item, time)
            elif target != "dropped" and source != target:
                steps.setdefault(item, []).append(Step(time, source, target))
        lives = tuple(Life(item, tuple(steps.get(item, ())), closed.get(item), cls._holds(marks.get(item, ()), closed.get(item)), tuple(asks.get(item, ())))
                      for item in sorted({*steps, *closed, *asks}) if item[-6:] not in parents)
        return cls(lives, staged, asked)

    @staticmethod
    def _holds(marks: Iterable[tuple[datetime, bool]], closed: datetime | None) -> tuple[tuple[datetime, datetime], ...]:
        spans, since = [], None
        for time, held in marks:
            if held and since is None:
                since = time
            elif not held and since is not None:
                spans.append((since, time))
                since = None
        if since is not None:
            spans.append((since, closed or since))
        return tuple(spans)


@dataclass(frozen=True)
class Week:
    start:     datetime
    hours:     float
    released:  int
    median:    float | None
    p90:       float | None
    steadiness: float | None
    backs:     int | None
    asks:      int | None
    source:    str

    @property
    def per_hour(self) -> float:
        return self.released / self.hours if self.hours else 0.0

    @property
    def asks_each(self) -> float | None:
        return self.asks / self.released if self.released and self.asks is not None else None


def week_start(time: datetime) -> datetime:
    local = time.astimezone()
    return (local - timedelta(days=local.weekday())).replace(hour=0, minute=0, second=0, microsecond=0)


def weeks(flow: Flow, order: Sequence[str], parse: Parse, now: datetime, cutoff: datetime | None) -> list[Week]:
    starts = sorted({week_start(time) for life in flow.lives for time in [*(step.time for step in life.steps), *([life.closed] if life.closed else []), *life.asks]})
    rows: list[Week] = []
    for start in starts:
        end    = start + timedelta(days=7)
        hours  = (min(now, end) - start).total_seconds() / 3600
        out    = [life for life in flow.lives if life.closed and start <= life.closed.astimezone() < end]
        lats   = sorted(latency for life in out if (latency := life.latency()) is not None)
        days   = [day for day in range(7) if start + timedelta(days=day) < now]  # a day still to come is no day without releases
        daily  = [sum(1 for life in out if (start + timedelta(days=day)) <= life.closed.astimezone() < (start + timedelta(days=day + 1))) for day in days]  # type: ignore[union-attr]
        backs  = sum(1 for life in flow.lives for step in life.backs(order, parse) if start <= step.time.astimezone() < end) if flow.staged and end > flow.staged else None
        asks   = sum(1 for life in flow.lives for time in life.asks if start <= time.astimezone() < end) if flow.asked and end > flow.asked else None
        mean   = statistics.fmean(daily) if daily else 0
        rows.append(Week(start, hours, len(out), statistics.median(lats) if lats else None, lats[min(len(lats) - 1, -(-9 * len(lats) // 10) - 1)] if lats else None,
                         statistics.pstdev(daily) / mean if mean else None, backs, asks, "git" if cutoff is None or start + timedelta(days=7) <= cutoff else "log"))
    return rows


def report(rows: Sequence[Week]) -> str:
    def hours(seconds: float | None) -> str:
        return "-" if seconds is None else f"{seconds / 3600:.1f}"

    lines = [f"{'week of':<11}{'released':>9}{'per hour':>10}{'median h':>10}{'p90 h':>8}{'spread':>8}{'back':>6}{'asks/rel':>10}  from"]
    for row in rows:
        spread = "-" if row.steadiness is None else f"{row.steadiness:.2f}"
        asks   = "-" if row.asks_each is None else f"{row.asks_each:.1f}"
        lines.append(f"{row.start:%Y-%m-%d}  {row.released:>9}{row.per_hour:>10.3f}{hours(row.median):>10}{hours(row.p90):>8}{spread:>8}{'-' if row.backs is None else row.backs:>6}{asks:>10}  {row.source}")
    return "\n".join(lines) if rows else "no moves recorded yet"


def history(cache: Path, repo: Path, write: Callable[[Path, str], None]) -> list[Change]:
    """
    Every change to the item files, read from git once and kept with the commit it was read at; a draw reads only the commits since.
    """
    git    = ["git", "-C", str(repo)]
    pinned = subprocess.run([*git, "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
    head: str | None = None
    kept: list[Change] = []
    try:
        data = json.loads(cache.read_text(encoding="utf-8"))
        head, kept = str(data["head"]), [Change.from_json(each) for each in data["changes"]]
    except (OSError, ValueError, KeyError, TypeError):
        head, kept = None, []
    if head == pinned:
        return kept
    if head is not None and subprocess.run([*git, "merge-base", "--is-ancestor", head, pinned], capture_output=True).returncode == 0:
        changes = [*kept, *changes_from_git(repo, f"{head}..{pinned}")]
    else:
        changes = changes_from_git(repo, pinned)
    cache.parent.mkdir(parents=True, exist_ok=True)
    write(cache, json.dumps({"head": pinned, "changes": [each.to_json() for each in changes]}))
    return changes
