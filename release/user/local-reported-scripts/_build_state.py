"""
The one reader of the build queue's state: the claims in builds.json and the controls in build-queue.toml.
Its rules are copied from fx-microskills' build-queue.py (a guard test compares them); the heat is passed in.
"""
import json
import os
import re
import subprocess
import tomllib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Self

PRIORITIES:   tuple[str, ...] = ("immediate", "top", "high", "medium", "low", "none")
HEAT_NAMES:   tuple[str, ...] = ("nominal", "moderate", "heavy", "trapping", "sleeping")
HEAT_KEY:     str             = "com.apple.system.thermalpressurelevel"
HEAT_TIMEOUT: int             = 5
DEFAULT_LIMIT: int            = 2
RESERVE_SECONDS: int          = 60
BACKFILL_SECONDS: int         = 900
RELEASE_FIRST: int            = 28


def read_heat() -> int | None:
    """
    macOS's thermal pressure level, 0 (nominal) to 4 (sleeping); None when it cannot be read
    """
    try:
        result = subprocess.run(["notifyutil", "-g", HEAT_KEY], capture_output=True, text=True, timeout=HEAT_TIMEOUT)
    except (OSError, subprocess.TimeoutExpired):
        return None
    found = re.search(r"(\d+)\s*$", result.stdout) if result.returncode == 0 else None
    return int(found[1]) if found else None


@dataclass(frozen=True)
class Claim:
    item:     str
    state:    str
    items:    tuple[str, ...] = ()
    address:  str             = ""
    size:     int             = 1
    priority: str             = "none"
    time:     float           = 0.0
    since:    float           = 0.0
    minutes:  int             = 30
    pid:      int | None      = None
    stage:    int             = 0
    before:   tuple[str, ...] = ()
    agent:    str             = ""

    @property
    def named(self) -> tuple[str, ...]:
        return (self.item, *self.items)

    @property
    def code(self) -> str:
        return self.address.split("/")[0]

    @classmethod
    def from_json(cls, data: dict) -> Self:
        return cls(
            str(data.get("item", "")), str(data.get("state", "held")), tuple(str(each) for each in data.get("items", [])),
            str(data.get("address", "")), int(data.get("size", 1)), str(data.get("priority", "none")), float(data.get("time", 0)),
            float(data.get("since", 0)), int(data.get("minutes", 30)), data.get("pid"), int(data.get("stage", 0)),
            tuple(str(each) for each in data.get("before", [])), str(data.get("agent", "")),
        )

    @property
    def is_release(self) -> bool:
        """
        Copied from build-queue.py: the claim's furthest item is at build release or later
        """
        return self.stage >= RELEASE_FIRST

    @property
    def rank(self) -> tuple[int, int, int, float]:
        """
        Copied from build-queue.py, after what goes first: a release claim, then the higher priority, then the furthest stage, then the older claim; an unknown priority ranks last (build-queue.py raises on one, a copy that only draws must not)
        """
        return (0 if self.is_release else 1), PRIORITIES.index(self.priority) if self.priority in PRIORITIES else len(PRIORITIES), -self.stage, self.time

    def goes_before(self, other: "Claim") -> bool:
        """
        Copied from build-queue.py: whether an item of this claim names an item of the other claim in its before list; a 6-digit id matches the full id that ends with it
        """
        return any(named.endswith(mine) or mine.endswith(named) for named in self.before for mine in other.items or (other.item,))

    def passable(self, now: float) -> bool:
        """
        Copied from build-queue.py: size-1 claims may go past this blocked claim, unless it is immediate, a release claim, or has waited the backfill bound
        """
        return self.priority != "immediate" and not self.is_release and now - self.time <= BACKFILL_SECONDS

    def is_gone(self, now: float) -> bool:
        """
        A held claim whose process is dead; with no process known it is never gone here
        (the queue's tick decides its lapse)
        """
        if self.state != "held":
            return False
        if self.pid is not None:
            return not _alive(self.pid)
        return False


def _alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


@dataclass(frozen=True)
class Reservation:
    """
    The slot of a freed immediate claim, kept for its agent until a time
    """
    agent: str
    size:  int
    until: float

    @classmethod
    def from_json(cls, data: dict) -> Self:
        claim = data.get("claim", {})
        return cls(str(claim.get("agent", "")), int(claim.get("size", 1)), float(data.get("until", 0)))


@dataclass(frozen=True)
class BuildControls:
    limit:    int | None = DEFAULT_LIMIT
    entrance: str | None = None
    enforce:  bool       = False
    min_free_gib: float | None = None
    cooling:  bool       = False

    @classmethod
    def from_pool(cls, open_for: str, limit: int | None, enforce: bool, min_free_gib: float | None = None, cooling: bool = False) -> Self:
        """
        The heavy pool's controls: open-for lets in a priority and above, where the entrance holds back its priority and below
        """
        entrance = "immediate" if open_for == "ubermax" else None if open_for not in PRIORITIES else PRIORITIES[PRIORITIES.index(open_for) + 1] if open_for != PRIORITIES[-1] else None
        return cls(limit, entrance, enforce, min_free_gib, cooling)

    @classmethod
    def from_path(cls, path: Path) -> Self:
        try:
            data = tomllib.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
        except (tomllib.TOMLDecodeError, OSError):
            data = {}
        limit = data.get("limit", DEFAULT_LIMIT)
        gate  = data.get("entrance", "open")
        floor = data.get("min-free-gib", "none")
        return cls(
            None if limit == "none" else limit if isinstance(limit, int) and not isinstance(limit, bool) and limit >= 0 else DEFAULT_LIMIT,
            gate if gate in PRIORITIES else None,
            data.get("enforce", False) is True,
            None if isinstance(floor, bool) or not isinstance(floor, (int, float)) or floor < 0 else floor,
            data.get("cooling", False) is True,
        )


@dataclass(frozen=True)
class BuildState:
    claims:   tuple[Claim, ...]
    controls: BuildControls
    heat:     int | None = None
    reserved: tuple[Reservation, ...] = ()

    @classmethod
    def from_paths(cls, builds: Path, controls: Path, heat: int | None = None, pool: BuildControls | None = None) -> Self:
        found: list[Claim] = []
        kept:  list[Reservation] = []
        if builds.exists():
            try:
                data  = json.loads(builds.read_text(encoding="utf-8"))
            except (json.JSONDecodeError, OSError):
                data = {}
            found = [Claim.from_json(each) for each in (data.get("claims", []) if isinstance(data, dict) else data)]
            kept  = [Reservation.from_json(each) for each in (data.get("reserved", []) if isinstance(data, dict) else [])]
        return cls(tuple(found), pool or BuildControls.from_path(controls), heat, tuple(kept))

    @property
    def cap(self) -> int | None:
        """
        Copied from build-queue.py: no reading or nominal means no cap, moderate 1 with cooling on and 0 with it off, heavy and above 0
        """
        match self.heat:
            case None | 0: return None
            case 1:        return 1 if self.controls.cooling else 0
            case _:        return 0

    @property
    def heat_name(self) -> str:
        return "no reading" if self.heat is None else HEAT_NAMES[min(self.heat, len(HEAT_NAMES) - 1)]

    @property
    def effective(self) -> int | None:
        """
        The limit in force: the human's limit, held down by the heat's cap
        """
        limit, cap = self.controls.limit, self.cap
        if cap is None:
            return limit
        return cap if limit is None else min(limit, cap)

    @property
    def ordered(self) -> list[Claim]:
        """
        Copied from build-queue.py: the claims in rank order, except that a claim waits for the claims that go before it, through chains; the link orders those claims only; a cycle falls back to rank
        """
        pending = sorted(self.claims, key=lambda each: each.rank)
        result: list[Claim] = []
        while pending:
            pick    = next((each for each in pending if not any(other is not each and other.goes_before(each) for other in pending)), pending[0])
            pending = [each for each in pending if each is not pick]
            result.append(pick)
        return result

    @property
    def running(self) -> list[Claim]:
        return [claim for claim in self.ordered if claim.state != "waiting"]

    @property
    def waiting(self) -> list[Claim]:
        return [claim for claim in self.ordered if claim.state == "waiting"]

    @property
    def in_use(self) -> int:
        return sum(claim.size for claim in self.running)

    def at_entrance(self, claim: Claim) -> bool:
        """
        Copied from build-queue.py: the claim's priority is at or above the entrance's index
        """
        entrance = self.controls.entrance
        return entrance is not None and claim.priority in PRIORITIES and PRIORITIES.index(claim.priority) >= PRIORITIES.index(entrance)

    def held_back(self, claim: Claim, now: float | None = None) -> int:
        """
        Copied from build-queue.py: the slots reserved for other agents' immediate claims, which every claim below immediate leaves free; a reservation past its time (when now is given) is gone
        """
        if claim.priority == "immediate":
            return 0
        return sum(each.size for each in self.reserved if each.agent != claim.agent and (now is None or each.until > now))

    def fits(self, claim: Claim, limit: int | None, in_use: int | None = None, now: float | None = None) -> bool:
        """
        Copied from build-queue.py: a heavy claim runs alone under a limit of 1, and nothing fits under 0; the slots reserved for other agents count as used
        """
        used = self.in_use if in_use is None else in_use
        return limit is None or (limit > 0 and used + self.held_back(claim, now) + min(claim.size, limit) <= limit)

    def would_grant(self, limit: int | None, now: float) -> list[Claim]:
        """
        Copied from build-queue.py's grant(): in rank order, skip claims not waiting or at the entrance; the first that doesn't fit holds back those behind it, unless it is passable, when any later claim that fits goes ahead
        """
        granted: list[Claim] = []
        used    = self.in_use
        blocked: Claim | None = None
        for claim in self.waiting:
            if self.at_entrance(claim):
                continue
            if not self.fits(claim, limit, used, now):
                blocked = blocked or claim
                continue
            if blocked is not None and not blocked.passable(now):
                break
            granted.append(claim)
            used += claim.size
        return granted

    def held_by_heat(self, now: float) -> list[Claim]:
        """
        The claims the grant takes at the human's limit but not at the limit in force
        """
        granted = self.would_grant(self.effective, now)
        return [claim for claim in self.would_grant(self.controls.limit, now) if claim not in granted]

    def holds_back(self, now: float) -> Claim | None:
        """
        The first waiting claim not at the entrance that doesn't fit the limit in force, when a slot is free and a claim behind it would fit and it is not passable
        """
        limit = self.effective
        if limit is not None and self.in_use >= limit:
            return None
        waiting = [claim for claim in self.waiting if not self.at_entrance(claim)]
        for position, claim in enumerate(waiting):
            if not self.fits(claim, limit, now=now):
                behind = waiting[position + 1:]
                return claim if not claim.passable(now) and any(self.fits(each, limit, now=now) for each in behind) else None
        return None
