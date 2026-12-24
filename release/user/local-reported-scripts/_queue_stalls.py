"""
Stalls (124402): how long each stage's todo and doing usually last, learned from the moves log, and when an item is well over it.
Doing keeps learned times: a stage with too few past moves flags nothing.
081311: a hand-off (an item in todo that may start, with nobody on it) uses fixed spans, and a doing item whose agent is gone goes back to its todo.
"""

import re
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from datetime    import datetime
from pathlib     import Path
from typing      import Any, Self

SAMPLES: int            = 10
FIRST:   float          = 2.0
LEAD:    float          = 4.0
GRACE:        float = 120.0   # a start made less than this long ago is never judged gone
SPAN:    re.Pattern[str] = re.compile(r"^(?P<queue>[a-z]+(?:-[a-z]+)*)-(?P<state>todo|doing)$")


def handoff_level(spent: float, act_after: int, tell_after: int) -> int:
    # 112945: the spans are the stage's `act-after` and `tell-after` (whole minutes) in queues.toml
    return 2 if spent > tell_after * 60 else 1 if spent > act_after * 60 else 0


def span_of(tag: str) -> tuple[str, str] | None:
    return (found["queue"], found["state"]) if (found := SPAN.match(tag)) else None


@dataclass(frozen=True)
class Usual:
    spans: dict[tuple[str, str], tuple[float, ...]]

    @classmethod
    def from_moves(cls, moves: Iterable[tuple[datetime, str, str, str]]) -> Self:
        """
        Moves are (time, item, from, to).
        A span runs from a move into a stage's todo or doing to the item's next move; the one still open is left out.
        """
        by_item: dict[str, list[tuple[datetime, str]]] = {}
        for time, item, source, target in sorted(moves):
            if source != target:
                by_item.setdefault(item, []).append((time, target))
        spans: dict[tuple[str, str], list[float]] = {}
        for each in by_item.values():
            for (began, target), (ended, _) in zip(each, each[1:]):
                if key := span_of(target):
                    spans.setdefault(key, []).append((ended - began).total_seconds())
        return cls({key: tuple(sorted(seconds)) for key, seconds in spans.items()})

    def usual(self, queue: str, state: str) -> float | None:
        # the 90th percentile of the past spans: most items finish within it
        seconds = self.spans.get((queue, state), ())
        return seconds[min(len(seconds) - 1, -(-9 * len(seconds) // 10) - 1)] if len(seconds) >= SAMPLES else None

    def level(self, queue: str, state: str, spent: float) -> int:
        """
        0 within reach of the usual, 1 well over it (flag the worker), 2 far over it (flag the lead).
        """
        usual = self.usual(queue, state)
        if usual is None:
            return 0
        return 2 if spent > LEAD * usual else 1 if spent > FIRST * usual else 0


@dataclass(frozen=True)
class Stall:
    item:   str
    title:  str
    queue:  str
    state:  str
    since:  str
    spent:  float
    usual:  float
    level:  int

    @property
    def key(self) -> tuple[str, str, str, int]:
        return self.item, f"{self.queue}-{self.state}", self.since, self.level

    def describe(self) -> str:
        if self.state == "todo":
            return f"{self.item[8:]} {self.title}: in {self.queue}-todo for {minutes(self.spent)} with nobody on it"
        if self.state == "done":
            return f"{self.item[8:]} {self.title}: in {self.queue}-done for {minutes(self.spent)} and not moved on"
        return f"{self.item[8:]} {self.title}: in {self.queue}-{self.state} for {minutes(self.spent)}, usually within {minutes(self.usual)}"


def minutes(seconds: float) -> str:
    return f"{round(seconds / 60)} minutes" if seconds < 7200 else f"{seconds / 3600:.1f} hours"


def mover_of(moves: list[Any], target: str) -> Any | None:
    """
    The last real move (not a push) into `target`, or None.
    """
    return next((move for move in reversed(moves) if move.target == target and not move.stays), None)


def package_in(root: Path | None, who: str) -> Path | None:
    """
    The package of the agent a move's `who` (stamp and name) names, in the microspace `root`, or None.
    """
    import _queue_retire as queue_retire
    import _queues as arch
    name = arch.AGENT_NAME.match(who)
    return package if root is not None and name and (package := queue_retire.package_path(root, name[1])).is_dir() else None


def homes(root: Path, spaces: dict[str, Path]) -> list[tuple[str, Path]]:
    """
    Every microspace an agent may run in, arch first: the places to look for the package of whoever moved an item.
    """
    return [("arch", root), *((code, space) for code, space in spaces.items() if code != "arch")]


def mover_package(root: Path, spaces: dict[str, Path], who: str) -> tuple[str, Path] | None:
    """
    005157: the microspace code and package of the agent `who` names, in any microspace, or None.
    """
    return next(((code, package) for code, space in homes(root, spaces) if (package := package_in(space, who))), None)


def bundle_leader(item: Any, suffix: str) -> str:
    """
    The id of the bundle leader when the item's last "started by the board" line names that leader's `bli-LEADER-SUFFIX` agent and "(bundle of LEADER)", else "".
    """
    import _queue_fill as queue_fill
    try:
        lines = [line for line in item.path.read_text(encoding="utf-8").splitlines() if queue_fill.BOARD in line]
    except OSError:
        return ""
    found = re.search(rf"{re.escape(queue_fill.BOARD)}: (?:\S+/)?bli-(\d{{6}})-{re.escape(suffix)}\S* \(bundle of \1\)", lines[-1]) if lines else None
    return found[1] if found else ""


@dataclass(frozen=True)
class Worker:
    """
    082129: a doing item the gone-worker rule judges: its stage, microspace root, the packages found for it (name to path) and the mover's package.
    """
    item:     Any
    queue:    str
    space:    Path
    packages: dict[str, Path]
    mover:    Path | None
    arrived:  datetime | None = None  # 112945: when the item came into doing
    standing: bool = False  # 112945: a standing stage (install, regression, switch-over): its agent is the coordinator fill briefed; the gone-worker rule never moves it


def workers(queues: Any, now: datetime) -> list[Worker]:
    """
    The doing items of stages with a worker, with their agents' packages found; unknown (no microspace, no sole repo) is left out.
    """
    import _queue_fill as queue_fill
    import _queue_retire as queue_retire
    import _queues as arch
    root   = queues.paths.backlog.parents[1]
    spaces: dict[str, Path] | None = None
    found:  list[Worker] = []
    for item in queues.items:
        stage = arch.stage_of(item.tags)
        if stage is None or stage[1] != "doing" or not (spec := queue_fill.STARTS.get(stage[0])):
            continue
        queue    = stage[0]
        standing = spec.standing or not spec.suffix
        if arch.is_held(item) or queues.is_container(item) or not queues.controls.queues[queue].active:
            continue
        into = mover_of(queues.moves.of(item.full_id), f"{queue}-doing")
        if into is None or (now - datetime.fromisoformat(into.time)).total_seconds() < GRACE:
            continue
        spaces = queue_retire.microspaces(root) if spaces is None else spaces
        if standing:
            recipient = arch.RECIPIENTS[queue].partition("/")[2]
            package   = queue_retire.package_path(root, recipient)
            mover     = (package_in(root, into.who) or (found_in[1] if (found_in := mover_package(root, spaces, into.who)) else None)) if into.by != arch.BY_FILL else None
            found.append(Worker(item, queue, root, {recipient: package} if package.is_dir() else {}, mover, datetime.fromisoformat(into.time), True))
            continue
        if spec.microspace == "repo":
            if not (code := arch.sole_repo(item)):
                continue
            if (space := spaces.get(code)) is None:
                continue
        else:
            space = root
        names    = queue_retire.item_agents(item.id, space, [spec.suffix, *(("investigator",) if queue == "analyse" else ())])
        packages = {name: queue_retire.package_path(space, name) for name in names}
        if not names and (leader := bundle_leader(item, spec.suffix)) and queue_retire.item_agents(leader, space, [spec.suffix]):
            continue  # 011247 (A2): a bundle member has no engineer of its own; the leader's builds it
        if into.by != arch.BY_FILL and not spaces:
            continue  # the microspaces are unknown: never gone
        mover = (package_in(space, into.who) or (found_in[1] if (found_in := mover_package(root, spaces, into.who)) else None)) if into.by != arch.BY_FILL else None
        found.append(Worker(item, queue, space, packages, mover, datetime.fromisoformat(into.time)))
    return found


NOBODY: str = "nobody on it:"  # 112945: the start of a fill move's reason when it puts an item back because nobody is on it


def nobody_moves(queues: Any, ident: str, queue: str) -> int:
    """
    112945: how many times fill has put the item back from this stage's doing because nobody was on it, since it last came into the stage from another stage.
    """
    import _queues as arch
    count = 0
    for move in reversed(queues.moves.of(ident)):
        if move.stays:
            continue
        if move.source == f"{queue}-doing" and move.target == f"{queue}-todo" and move.by == arch.BY_FILL and NOBODY in move.reason:
            count += 1
        elif move.target.startswith(f"{queue}-") and not move.source.startswith(f"{queue}-"):
            break
    return count


def nobody_minutes(queues: Any, ident: str, queue: str) -> int:
    """
    112945: the minutes the item's last move says its agent had no session (that move put it back from this stage's doing because nobody was on it), else 0.
    """
    moves = queues.moves.of(ident)
    last  = moves[-1] if moves else None
    found = re.search(r"for (\d+) minutes", last.reason) if last and last.source == f"{queue}-doing" and NOBODY in last.reason else None
    return int(found[1]) if found else 0


@dataclass(frozen=True)
class Verdict:
    """
    112945: nobody is on a doing item: its worker, why (`wake` no session and no stop, `felix` stopped by the human, `red-alert` a meant wait, `other` stopped by another agent), who, and for how long.
    """
    worker: Worker
    cause:  str
    names:  list[str]
    spent:  float
    since:  str


def judge(each: Worker, presence: dict[Path, Any], now: datetime) -> Verdict | None:
    """
    112945: None when someone is on the item (an agent with a session and no stop, or another MICA's) or no agent of it is listed; else why nobody is.
    Cause `gone`: the item has no agent package, or every listed agent stopped itself; fill on, the gone-worker rule moves such an item, and otherwise it is told at `tell-after`.
    """
    paths = list(dict.fromkeys(path.resolve() for path in (*each.packages.values(), *([each.mover] if each.mover else []))))
    known = [(path, presence[path]) for path in paths if path in presence]
    if any(there.live and not there.stopped for _, there in known) or (paths and not known):
        return None
    if not paths or all(there.self_stop for _, there in known):
        return Verdict(each, "gone", [path.name.removesuffix(".agent") for path in paths], max(0.0, (now - each.arrived).total_seconds()) if each.arrived else 0.0, each.arrived.isoformat(timespec="seconds") if each.arrived else now.isoformat(timespec="seconds"))
    others = [there for _, there in known if there.stopped and not there.self_stop]
    cause  = "red-alert" if any(there.stopped and there.stop_cause == "red-alert" for _, there in known) else "felix" if any(there.stopped_by == "felix" for there in others) else "other" if others else "wake"
    times  = [each.arrived] if each.arrived else []
    times += [datetime.fromtimestamp(there.last_active).astimezone() for _, there in known if there.last_active > 0]
    since = max(times, default=now)
    return Verdict(each, cause, [path.name.removesuffix(".agent") for path, _ in known], max(0.0, (now - since).total_seconds()), since.isoformat(timespec="seconds"))


def gone_workers(queues: Any, now: datetime, stopped: Callable[[Path], bool] | None = None) -> list[tuple[str, str, str, str]]:
    """
    081311: sweep moves, in `due_moves` shape, putting each doing item whose agent has no package any more back in its todo.
    082129: with `stopped` (fill's pass), an agent that stopped itself counts as gone too, when no live mover is left (a live `-2` keeps the item).
    """
    import _queue_fill as queue_fill
    stop = stopped or (lambda path: False)
    found: list[tuple[str, str, str, str]] = []
    for each in workers(queues, now):
        if each.standing:
            continue
        if any(not stop(path) for path in each.packages.values()) or (each.mover is not None and not stop(each.mover)):
            continue
        named = sorted(each.packages) or ([each.mover.name.removesuffix(".agent")] if each.mover else [])
        why   = f"its agent stopped itself ({', '.join(named)})" if named else f"its agent is gone (no package bli-{each.item.id}-{queue_fill.STARTS[each.queue].suffix})"
        found.append((each.item.full_id, f"{each.queue}-doing", f"{each.queue}-todo", why))
    return found
