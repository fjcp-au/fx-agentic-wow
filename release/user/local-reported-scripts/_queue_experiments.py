"""
Experiments (164901): each change to the way of working is tried small, and the tool runs its check and says kept or stepped back.
The record is one line of JSON per experiment, in docs/queues/experiments.jsonl, read and written here only.
A measure comes from the moves log: released and send-backs per day, and how long items wait in a stage's todo.
"""

import json
import os
import statistics
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field, replace
from datetime    import datetime, timedelta
from pathlib     import Path
from typing      import Self

import _backlog      as backlog
import _queue_stalls as queue_stalls

BASELINE_DAYS: int   = 7
TOLERANCE:     float = 0.05
QUALITY:       str   = "sendbacks"
LOWER_BETTER:  tuple[str, ...] = ("sendbacks", "wait:")
MEASURES_HELP: str   = "released (closed per day, higher is better), sendbacks (backward moves per day), wait:STAGE (median hours an item waits in that stage's todo)"
KEPT, STEPPED, PENDING = "kept", "stepped back", "pending"


class ExperimentError(Exception):
    pass


@dataclass(frozen=True)
class Event:
    time:   datetime
    item:   str
    source: str
    target: str
    back:   bool = False


def lower_is_better(measure: str) -> bool:
    return measure.startswith(LOWER_BETTER)


def check_measure(measure: str) -> None:
    if measure not in ("released", QUALITY) and not (measure.startswith("wait:") and measure[5:]):
        raise ExperimentError(f"a measure is one of: {MEASURES_HELP}; not {measure}")


def value(measure: str, events: Iterable[Event], since: datetime, until: datetime) -> float | None:
    """
    None when the window has no data to measure.
    """
    days = (until - since).total_seconds() / 86400
    if days <= 0:
        return None
    events = sorted(events, key=lambda each: each.time)
    if not any(since <= each.time < until for each in events):
        return None
    if measure == "released":
        return sum(1 for each in events if each.target == "closed" and since <= each.time < until) / days
    if measure == QUALITY:
        return sum(1 for each in events if each.back and since <= each.time < until) / days
    stage    = measure[5:]
    arrived: dict[str, datetime] = {}
    waits:   list[float]         = []
    for each in events:
        if (span := queue_stalls.span_of(each.target)) and span[0] == stage:
            if span[1] == "todo":
                arrived[each.item] = each.time
            elif each.item in arrived:
                began = arrived.pop(each.item)
                if since <= each.time < until:
                    waits.append((each.time - began).total_seconds() / 3600)
    return statistics.median(waits) if waits else None


def released_since(events: Iterable[Event], start: datetime, now: datetime) -> int:
    return sum(1 for each in events if each.target == "closed" and start <= each.time <= now)


@dataclass(frozen=True)
class Experiment:
    item:      str
    measure:   str
    direction: str
    by:        float
    within:    int
    start:     datetime
    baseline:  dict[str, float | None]
    guards:    tuple[str, ...] = ()
    result:    str             = ""
    checked:   str             = ""
    note:      str             = ""

    def to_json(self) -> str:
        return json.dumps({"item": self.item, "measure": self.measure, "direction": self.direction, "by": self.by, "within": self.within, "start": self.start.isoformat(), "baseline": self.baseline, "guards": list(self.guards), "result": self.result, "checked": self.checked, "note": self.note})

    @classmethod
    def from_json(cls, line: str) -> Self:
        data = json.loads(line)
        return cls(data["item"], data["measure"], data["direction"], data["by"], data["within"], datetime.fromisoformat(data["start"]), data["baseline"], tuple(data["guards"]), data.get("result", ""), data.get("checked", ""), data.get("note", ""))

    @property
    def measures(self) -> tuple[str, ...]:
        return (self.measure, *self.guards)


def begin(item: str, measure: str, direction: str, by: float, within: int, guards: Sequence[str], events: Sequence[Event], now: datetime) -> Experiment:
    for each in (measure, *guards):
        check_measure(each)
    if direction not in ("up", "down"):
        raise ExperimentError(f"a direction is up or down, not {direction}")
    if direction == "down" and not lower_is_better(measure) or direction == "up" and lower_is_better(measure):
        raise ExperimentError(f"{measure} is better {'lower' if lower_is_better(measure) else 'higher'}: its direction is {'down' if lower_is_better(measure) else 'up'}")
    if not 0 < by or within < 1:
        raise ExperimentError("the expected move (--by) must be above 0, and --within at least 1 item")
    guards   = tuple(dict.fromkeys([*guards, *([QUALITY] if measure != QUALITY else [])]))
    since    = now - timedelta(days=BASELINE_DAYS)
    baseline = {each: value(each, events, since, now) for each in (measure, *guards)}
    if baseline[measure] is None:
        raise ExperimentError(f"no baseline: {measure} has no data in the {BASELINE_DAYS} days before now")
    return Experiment(item, measure, direction, by, within, now, baseline, guards)


def judge(experiment: Experiment, events: Sequence[Event], now: datetime) -> Experiment:
    """
    Pending until `within` items have been released since the start; then kept only when the measure moved by the expected amount and no guard got worse by more than TOLERANCE.
    """
    if experiment.result in (KEPT, STEPPED):
        return experiment
    if released_since(events, experiment.start, now) < experiment.within:
        return replace(experiment, result=PENDING, checked=now.isoformat(), note=f"{released_since(events, experiment.start, now)} of {experiment.within} items released since the start")
    now_values = {each: value(each, events, experiment.start, now) for each in experiment.measures}
    problems: list[str] = []
    target, base = now_values[experiment.measure], experiment.baseline[experiment.measure]
    if base is None or target is None:
        problems.append(f"{experiment.measure} has no data to compare")
    elif experiment.direction == "down" and target > base * (1 - experiment.by) or experiment.direction == "up" and target < base * (1 + experiment.by):
        problems.append(f"{experiment.measure} went {base:.2f} to {target:.2f}, short of {experiment.direction} {experiment.by:.0%}")
    for guard in experiment.guards:
        before, after = experiment.baseline[guard], now_values[guard]
        if before is None or after is None:
            continue
        if lower_is_better(guard) and after > before * (1 + TOLERANCE) or not lower_is_better(guard) and after < before * (1 - TOLERANCE):
            problems.append(f"{guard} got worse, {before:.2f} to {after:.2f}")
    return replace(experiment, result=STEPPED if problems else KEPT, checked=now.isoformat(), note="; ".join(problems) or f"{experiment.measure} went {base:.2f} to {target:.2f}")


@dataclass
class Record:
    path: Path
    each: list[Experiment] = field(default_factory=list)

    @classmethod
    def read(cls, path: Path) -> Self:
        try:
            text = backlog.read_nofollow(path)
        except FileNotFoundError:
            text = ""
        return cls(path, [Experiment.from_json(line) for line in text.splitlines() if line])

    def write(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        # whole to a temp file, then moved over: a cut-off write never leaves half a record
        temp = self.path.with_name(f".{self.path.name}.{os.getpid()}.tmp")
        temp.unlink(missing_ok=True)
        backlog.write_nofollow(temp, "".join(each.to_json() + "\n" for each in self.each), exclusive=True)
        temp.replace(self.path)

    def add(self, experiment: Experiment) -> None:
        if any(each.item == experiment.item and each.result not in (KEPT, STEPPED) for each in self.each):
            raise ExperimentError(f"{experiment.item} already has an experiment running")
        self.each.append(experiment)
        self.write()

    def check(self, events: Sequence[Event], now: datetime, item: str | None = None) -> list[Experiment]:
        chosen = [index for index, each in enumerate(self.each) if (item is None or each.item == item) and each.result not in (KEPT, STEPPED)]
        if item is not None and not any(each.item == item for each in self.each):
            raise ExperimentError(f"{item} has no experiment")
        for index in chosen:
            self.each[index] = judge(self.each[index], events, now)
        if chosen:
            self.write()
        return [self.each[index] for index in chosen] or [each for each in self.each if each.item == item]


def describe(experiment: Experiment) -> str:
    return f"{experiment.item} · {experiment.measure} {experiment.direction} {experiment.by:.0%} within {experiment.within} items · guards {', '.join(experiment.guards) or 'none'} · {experiment.result or 'running'}{(' · ' + experiment.note) if experiment.note else ''}"
