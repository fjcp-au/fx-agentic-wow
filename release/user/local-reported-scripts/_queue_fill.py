"""
The board fills a free place in a stage itself (074112): one pass of `queues.py fill` starts the next item's agent and moves the item to doing.
The pass is quiet unless a mail fails; its state (tries, pending starts, outages) is `docs/queues/fill.json`.
"""

import fcntl
import json
import os
import re
import subprocess
import threading
import time
from collections.abc    import Callable, Iterable
from concurrent.futures import ThreadPoolExecutor
from dataclasses        import dataclass, field, replace
from datetime           import datetime, timedelta
from pathlib            import Path
from typing             import Any, Self

import _backlog as backlog
import _queue_retire as queue_retire
import _queue_start as queue_start
import _queue_stalls as queue_stalls
import _queues as queues
import _red_alert

type Queue = str
type Run   = Callable[..., subprocess.CompletedProcess[str]]

STATE_FILE      = "fill.json"
AGAIN           = "fill.again"  # 050335: a caller who finds a pass running leaves this, and the holder runs once more
PASS_LOCK       = "fill.pass"
TRIES           = 3
BY_HAND_EVERY   = timedelta(minutes=50)  # 113414: a by-hand item is mentioned again this often while a place is free; 50 minutes wakes coord-code with 10 left of its cache
LOG_FILE        = "fill-passes.log"  # 113414
LOG_KEEP        = 2000
LOG_REPEAT      = timedelta(minutes=15)
DEADLINE        = 90.0  # s after the process starts (`queues.STARTED`): no new pass and no new start begins after it; the installed `queues` timeout (360) is this + 200 + 5 + 30 + a margin
WORKERS         = 8
MAIL_TIMEOUT    = 15.0
GIT_TIMEOUT     = 60
KEYCHAIN_EVERY  = timedelta(hours=1)
STOPS_EVERY     = timedelta(minutes=5)  # 082129: how often a pass asks maha which item agents stopped themselves
REPO_STAGES     = ("code", "review-code", "build-test")
WORKTREE_STAGES = ("code", "build-test")
NO_MAP          = "no-map"
CONNECTION      = "connection"
NOT_OFFERED     = "not-offered"
MICROSPACE      = ("microspace-full", "unknown-microspace")
SHARED          = (queue_start.NO_TOKEN, queue_start.NO_PORT, queue_start.NO_STREAM, NOT_OFFERED)
TAKEN           = "name-taken"
FLOW_LEAD       = "wow/flow-lead"  # 112945: told when the human stopped an agent, and when a standing stage's coordinator has nobody on its item
WAKE, FELIX, OTHER, RED_ALERT, GONE = "wake", "felix", "other", "red-alert", "gone"  # queue_stalls.judge's causes
NOBODY_LEVELS   = {WAKE: "nobody-wake", FELIX: "nobody-felix", OTHER: "nobody-stop"}
NOBODY_TOLD     = "nobody-told"
RESTART_AFTER   = 2  # 112945: the second "nobody on it" move in a stage starts a numbered agent
BOARD           = "started by the board"


@dataclass(frozen=True)
class Starts:
    """
    The agent a stage starts: its name's ending, its role, where it lives (arch, or the item's repo) and its tier ("" leaves the role's own).
    The sweep finds a coordinator-started agent by the package of the agent that moved the item in, in any microspace.
    A standing entry starts no one: the stage's coordinator is briefed (`queues.RECIPIENTS`); `copy` also mails that coordinator the brief of a start, where it has a step of its own (build release).
    """
    suffix:     str
    role:       str
    microspace: str
    tier:       str
    line:       str
    standing:   bool = False
    copy:       bool = False


STARTS: dict[Queue, Starts] = {
    "analyse":         Starts("analyst",           "analyst",           "arch", "medium", "Analyse the item: write the analysis under docs/analyses/ and name it in the Plan."),
    "review-analysis": Starts("analysis-reviewer", "analysis-reviewer", "arch", "",       "Review the analysis the Plan names (written by {doer}); write the review under docs/reviews/."),
    "design":          Starts("designer",          "designer",          "arch", "medium", "Design the item: write the design under docs/designs/ and name it in the Plan."),
    "review-design":   Starts("design-reviewer",   "design-reviewer",   "arch", "large",  "Review the design the Plan names (written by {doer}) with the arch-reviewing-designs skill; write the review under docs/reviews/."),
    "review-arch":     Starts("arch-reviewer",     "review",            "arch", "",       "Review the design for layering and cross-repo agreement (written by {doer}); write the review under docs/reviews/."),
    "code":            Starts("engineer",          "coding",            "repo", "",       "You are the item's engineer and its build engineer: work only in your worktree {worktree}, and mail your first piece to {coordinator} when it is committed."),
    "review-code":     Starts("code-reviewer",     "review",            "repo", "",       "Review the engineer's code ({doer}, worktree {worktree}); mail findings to the engineer directly."),
    "build-test":      Starts("engineer",          "coding",            "repo", "",       "You are the item's build engineer: work in {worktree}, claim a build slot with `build-queue`, run the build and the tests there, free the slot, then pass or fail the item."),
    "test":            Starts("tester",            "tester",            "arch", "medium", "Test the built item (engineer: {doer}): review the build's results and try the behavior where you can; run the full suite, and for a bug fix its test on the commit before the fix (it fails) and on the fix (it passes); on a pass, run `queues tested ID COMMIT TREE` so build release releases only that tree (164849); you build nothing and take no build slot (the test stage needs none)."),
    "review-test":     Starts("test-reviewer",     "test-reviewer",     "arch", "",       "Review the test (tester: {doer}): read the item, the diff and its tests before you pass, and name in the pass note what you checked."),
    "build-release":   Starts("publisher",         "publisher",         "arch", "",       "You are the item's publisher: build its release as your role and arch-coordinating's \"The publisher\" say.", copy=True),
    "publish":         Starts("publisher",         "publisher",         "arch", "",       "You are the item's publisher: publish its release with `publish-release`, then pass publish with `stage-move`."),
    "install":         Starts("", "", "arch", "", "Install the release of each item in the run, as your role says. Move a failed one back with `queues.py move ID install-todo --force --note WHY`. Then run `queues.py batch install pass`.", standing=True),
    "regression":      Starts("", "", "arch", "", "Run it as arch-coordinating's \"The regression run\" says, then `queues.py batch regression pass`.", standing=True),
    "switch-over":     Starts("", "", "arch", "", "Switch the item over as arch-coordinating's `role-reference.md`, \"Switch over, small items, items in several repos\", says. Then move it to switch-over-done.", standing=True),
    "human-review":    Starts("", "", "arch", "", "Ask the human, through arch/tech-lead, to review the item. Move it on when he has.", standing=True),
}
DOERS: dict[Queue, tuple[str, ...]] = {
    "review-analysis": ("analyst", "investigator"), "review-design": ("designer",), "review-arch": ("designer",),
    "review-code": ("engineer",), "test": ("engineer",), "review-test": ("tester",),
}
STANDING_BRIEF = """\
{what} ({priority})

The board has moved {what} to {stage}-doing: never run `stage-move start`.

- {line}
- See `queues.py show {stage}`.
"""
WAITING_BRIEF = """\
{id} {title} ({priority})

The board has started you for {stage}. The item stays in {stage}-todo until you hold a build slot.

- Claim a slot with `build-queue`, then end your turn: mail wakes you with "go" when it is granted.
- On go, run `stage-move start {id}`; if the item is already in {stage}-doing (the board moved it), go on.
- {line}
- The item: {path}; read its Plan first. If the Plan says to move a pin, do it first, then build.
- Read your role's instructions ({role}) and follow them.
- Finish with `stage-move pass {id}` (or `stage-move fail {id}` to send it back), then mail "{id} {stage}: ready" to {coordinator}.
"""
WAIT_LINE = "If you are waiting, name the wait (`queues wait-on {id}` for another item, `queues needs-human {id}` for the human) and end the turn; if you wait on another agent's answer, mail it and the coordinator now, then end the turn; else carry on."
NOBODY_BRIEF = "- You had no session for {minutes} minutes. " + WAIT_LINE + "\n"
BRIEF = """\
{id} {title} ({priority})

The board has started you for {stage}, and has already moved the item to {stage}-doing: never run `stage-move start`.

- {line}
- The item: {path}; read its Plan first.
- Read your role's instructions ({role}) and follow them.
- Finish with `stage-move pass {id}` (or `stage-move fail {id}` to send it back), then mail "{id} {stage}: ready" to {coordinator}.
"""


def bundle_note(address: str, leader: str) -> str:
    """
    The note of a member's move to doing; `queue_stalls.bundle_leader` reads it back.
    """
    return f"{BOARD}: {address} (bundle of {leader})"


BUNDLE_BRIEF = """

This item leads a bundle: one build for it and the items below, all waiting with it in {stage}-todo.
- Build only the members that are in `{stage}-doing` once the claim is granted (it names them all, and the sweep moves each); the `coding` role's "The build queue" says how to merge the branches and handle a failure.
- Move each member by its own result with `stage-move`.
- Members:
{members}
"""


@dataclass(frozen=True)
class Record:
    """
    What the board remembers of one item: valid only while the item stays in the stage it was last moved to (`key` is that move's time).
    """
    stage:   Queue
    key:     str
    pending: bool = False
    tries:   int  = 0
    refused: str  = ""
    mailed:  bool = False
    held:    str  = ""  # 175834, 113414: when coord-code was last told a by-hand item reached a free place
    members: tuple[str, ...] = ()  # 011247: a bundle leader's other items (full ids), kept so a retry never starts them twice
    started: str  = ""  # 054829: when a heavy stage's agent was started to wait for a slot: the item stays in todo, and takes a place; 021024: the record expires after the stage's act-after

    @classmethod
    def from_json(cls, data: dict[str, Any]) -> Self:
        return cls(str(data["stage"]), str(data["key"]), data.get("pending") is True, int(data.get("tries", 0)), str(data.get("refused", "")), data.get("mailed") is True, cls.told_at(data.get("held")), tuple(str(each) for each in data.get("members", ())), cls.told_at(data.get("started")))

    @staticmethod
    def told_at(value: object) -> str:
        # an old `true` reads as told now, so an install sends no burst
        return datetime.now().astimezone().isoformat(timespec="seconds") if value is True else value if isinstance(value, str) else ""

    def to_json(self) -> dict[str, Any]:
        return {"stage": self.stage, "key": self.key, "pending": self.pending, "tries": self.tries, "refused": self.refused, "mailed": self.mailed, "held": self.held, **({"members": list(self.members)} if self.members else {}), **({"started": self.started} if self.started else {})}


@dataclass(frozen=True)
class Outage:
    """
    A cause every start shares: when it began, whom it was mailed to, and when it was last checked.
    """
    kind:    str
    since:   str
    checked: str
    mailed:  tuple[str, ...] = ()

    @classmethod
    def from_json(cls, data: dict[str, Any]) -> Self:
        return cls(str(data["kind"]), str(data["since"]), str(data["checked"]), tuple(str(each) for each in data.get("mailed", [])))

    def to_json(self) -> dict[str, Any]:
        return {"kind": self.kind, "since": self.since, "checked": self.checked, "mailed": list(self.mailed)}


@dataclass
class State:
    items:  dict[str, Record]  = field(default_factory=dict)
    outage: Outage | None      = None
    spells: dict[str, str]     = field(default_factory=dict)  # microspace code to when its refusal began
    stops_read: str            = ""  # 082129: when the last try to read maha's stop marks began

    @classmethod
    def from_path(cls, path: Path) -> Self:
        try:
            data = json.loads(backlog.read_nofollow(path))
            return cls({ident: Record.from_json(each) for ident, each in data["items"].items()}, Outage.from_json(data["outage"]) if data.get("outage") else None, {str(code): str(since) for code, since in data.get("spells", {}).items()}, str(data.get("stops_read", "")))
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            return cls()

    def to_path(self, path: Path) -> None:
        text = json.dumps({"items": {ident: record.to_json() for ident, record in self.items.items()}, "outage": self.outage.to_json() if self.outage else None, "spells": self.spells, "stops_read": self.stops_read}, indent=1) + "\n"
        path.parent.mkdir(parents=True, exist_ok=True)
        queues.write_atomically(path, text)


@dataclass(frozen=True)
class Pick:
    item:    backlog.Item
    stage:   Queue
    carried: bool  # an earlier pass left its start pending: the agent may exist already
    members: tuple[backlog.Item, ...] = ()  # 011247: the other items of a bundle; this item leads it and its engineer builds them all


@dataclass(frozen=True)
class Job:
    pick:       Pick
    name:       str
    role:       str
    tier:       str
    microspace: str
    task:       str
    repo:       Path | None  # the repo to add the engineer's worktree to, when the stage needs one
    replaces:   str = ""     # 082129: the stopped agent this job's numbered name takes over from


@dataclass(frozen=True)
class Outcome:
    """
    What one start came to: started, taken, timeout, microspace, item, shared or skipped (not begun).
    """
    job:    Job
    kind:   str
    text:   str = ""
    reason: str = ""


@dataclass
class Fill:
    queues:  "queues.Queues"
    retry:   bool                        = False
    root:    Path | None                 = None
    start:   Callable[..., tuple[str, str]] | None = None
    mail:    Callable[..., bool] | None  = None
    token:   Callable[[], str] | None    = None
    port:    Callable[[Path], int] | None = None
    spaces:  Callable[[Path], dict[str, Path]] | None = None
    git:     Run | None                  = None
    clock:   Callable[[], float]         = time.monotonic
    deadline: float | None               = None  # 050335: on `clock`'s scale; None is `queues.STARTED + DEADLINE`, the whole process's bound
    now:     Callable[[], datetime]      = lambda: datetime.now().astimezone()
    later:   threading.local             = field(default_factory=threading.local, repr=False)
    stops:   Callable[[int, str, str, str], set[Path]] | None = None  # 082129: (port, token, location, code) to the packages that stopped themselves
    reads:   Callable[[int, str, str, str], dict[Path, queue_start.Presence]] | None = None  # 112945: the same arguments, to every listed package's presence
    presence: dict[Path, queue_start.Presence] = field(default_factory=dict, repr=False)
    cached:  "str | queue_start.Refused | None" = field(default=None, repr=False)  # the pass's one Keychain read, or its failure
    stopped: set[Path]                   = field(default_factory=set, repr=False)
    read:    set[Path]                   = field(default_factory=set, repr=False)  # the microspace homes whose stop marks the pass has read
    report:  list[str]                   = field(default_factory=list, repr=False)  # 113414: one entry per stage with fill on, for the pass log
    rehand:  set[str]                    = field(default_factory=set, repr=False)  # 021024: expired started records whose agent's stop marks were read this pass
    limits:  list[tuple[backlog.Item, Queue]] = field(default_factory=list, repr=False)  # 021024: items handed on TRIES times, owed one mail

    @classmethod
    def from_queues(cls, queues: "queues.Queues", retry: bool = False) -> Self:
        return cls(queues, retry)

    @property
    def base(self) -> Path:
        return self.root or self.queues.paths.backlog.parents[1]

    def microspaces(self) -> dict[str, Path]:
        return self.spaces(self.base) if self.spaces else self.queues.microspaces()  # 190029: the pass shares its queues' one lookup

    @property
    def path(self) -> Path:
        return self.queues.paths.out / STATE_FILE

    @property
    def limit(self) -> float:
        return queues.STARTED + DEADLINE if self.deadline is None else self.deadline

    def run(self) -> str:
        """
        One pass, alone: a second run while one holds the pass lock leaves a marker and says so, and the holder runs once more after its release (050335).
        """
        if _red_alert.on():  # 090533: nothing starts while a Red Alert is on, and no outage is written
            return "a Red Alert is on: no fill pass runs\n"
        if self.token is None and queue_start.sandboxed():  # 053633: before the lock and any write, so no outage is recorded for the host's passes
            raise queues.QueueError("a fill pass can't read the Keychain in the sandbox: use the `queues` tool, `fill`, which runs on the host")
        self.path.parent.mkdir(parents=True, exist_ok=True)
        marker = self.path.with_name(AGAIN)
        out    = ""
        backlog.write_nofollow(marker, "")  # changed from arch's file: no-follow, as for the pass lock
        if self.clock() > self.limit:
            return out  # past the process deadline: leave the marker for the next caller
        was, queues.FILLING = queues.FILLING, True
        try:
            with os.fdopen(backlog.open_nofollow(self.path.with_name(PASS_LOCK), os.O_WRONLY | os.O_CREAT | os.O_APPEND), "a", encoding="utf-8") as handle:
                while True:
                    try:
                        fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    except OSError:
                        return out + "a pass is running\n"
                    marker.unlink(missing_ok=True)
                    try:
                        out += self.one_pass()
                    finally:
                        fcntl.flock(handle, fcntl.LOCK_UN)
                    if not marker.exists() or self.clock() > self.limit:
                        return out
                    self.queues, self.retry = self.queues.reloaded(), False
        finally:
            queues.FILLING = was

    def one_pass(self) -> str:
        """
        The answer is the mails that failed to send and the splits that failed.
        """
        lines: list[str] = []
        self.cached, self.stopped, self.read, self.report, self.rehand, self.limits, self.presence = None, set(), set(), [], set(), [], {}
        self.divide(lines)
        self.replace_stopped()
        state, picks, notices = self.pick()
        self.tell_by_hand(notices, lines)
        self.tell_limits(lines)
        self.write_log(state)
        if picks or (self.retry and state.outage):
            self.execute(state, picks, lines)
        self.save(state)
        return "".join(f"{line}\n" for line in lines)

    def save(self, state: State) -> None:
        with self.queues.lock():
            state.to_path(self.path)

    # 053826: the split

    def divide(self, lines: list[str]) -> None:
        """
        Splits each ready item of several repos at code into one child per repo, so the pick starts the children; a failed split is a line naming its retry.
        """
        fresh = self.queues.reloaded()
        if not fresh.controls.queues["code"].fill or "code" in fresh.off:
            return
        for item in fresh.ready("code"):
            repos = [tag for tag in item.tags if tag in backlog.REPOS]
            if fresh.building(item) or queues.is_by_hand(item) or len(repos) < 2 or "all" in repos:
                continue
            latest = self.queues.reloaded()
            if item.full_id not in {each.full_id for each in latest.ready("code")}:
                continue
            try:
                latest.split(item.full_id, repos)
            except (queues.QueueError, backlog.BacklogError) as error:
                lines.append(f"{item.id}: not split ({error}); retry with queues.py split {item.id} {' '.join(repos)}, or start it by hand or tag it by-hand")

    # 082129: an agent that stopped itself is gone

    def replace_stopped(self) -> None:
        """
        Asks maha which item agents in doing stopped themselves, and puts their items back in todo, where the pick starts a numbered agent for each.
        Skipped in an outage, and within STOPS_EVERY of the last try; a failed Keychain read is kept for the pass, so the pass reads it once.
        """
        state = State.from_path(self.path)
        now   = self.now()
        if state.outage or (state.stops_read and now - datetime.fromisoformat(state.stops_read) < STOPS_EVERY):
            return
        fresh  = self.queues.reloaded()
        everyone = queue_stalls.workers(fresh, now)
        judged = [each for each in everyone if not each.standing and fresh.controls.queues[each.queue].fill and each.queue not in fresh.off and self.fillable(fresh, each.item, each.queue)]
        lapsed = [(item, stage) for stage in queues.HEAVY_STAGES for item, _ in self.lapsed(fresh, state, stage)]
        if not everyone and not lapsed:
            return
        state.stops_read = now.isoformat(timespec="seconds")
        try:
            port         = (self.port or queue_start.port_of)(self.base)
            self.cached  = (self.token or queue_start.keychain_token)()
        except queue_start.Refused as error:
            self.cached = error
            self.save(state)
            return
        spaces = self.microspaces()
        homes  = {item.full_id: home for item, stage in lapsed if (home := self.home(Pick(item, stage, False), spaces)) is not None}
        self.read_stops(port, self.cached, spaces, {each.space for each in everyone} | set(homes.values()))
        if isinstance(self.cached, queue_start.Refused):  # a stale token: the outage is raised, so the board stops asking and one alert is sent
            self.shared(state, [], self.cached.reason, str(self.cached), [])
            self.save(state)
            return
        self.rehand = {ident for ident, home in homes.items() if home in self.read}
        keep = {each.item.full_id for each in judged}
        due = [fact for fact in queue_stalls.gone_workers(fresh, now, self.is_stopped) if fact[0] in keep]
        if due:
            self.queues.apply_facts(due, by=queues.BY_FILL)
        self.nobody(fresh, everyone, spaces, now, {fact[0] for fact in due})
        self.save(state)

    def is_stopped(self, package: Path) -> bool:
        return package.resolve() in self.stopped

    # 112945: an item with nobody on it

    def nobody(self, fresh: "queues.Queues", everyone: list[queue_stalls.Worker], spaces: dict[str, Path], now: datetime, moved: set[str]) -> None:
        """
        Judges each doing item whose microspace was read: where nobody is on it, acts after the stage's `act-after` minutes and tells the coordinator after `tell-after`, once for each stay (stall-flags.jsonl).
        Acts: a fill stage's item goes back to todo, so the pick briefs the agent again (the second time, a numbered one); otherwise the agent, Flow Lead (the human's stop) or the coordinator is mailed.
        At most `act-per-pass` agents are woken or restarted in a pass, the highest priority and longest waiting first; the rest wait for the next pass, and the pass log says how many.
        """
        verdicts = [verdict for each in everyone if each.item.full_id not in moved and each.space in self.read and not fresh.building(each.item) and (verdict := queue_stalls.judge(each, self.presence, now))]
        if not verdicts:
            return
        path   = fresh.paths.out / queues.STALLS_FILE
        known  = {tuple(row[key] for key in ("item", "at", "since", "level")) for line in path.read_text(encoding="utf-8").splitlines() if line and (row := json.loads(line))} if path.exists() else set()
        cap    = fresh.controls.act_per_pass()
        woken: set[str] = set()
        held   = 0
        done   = {"moved": 0, "mailed": 0}
        lines: list[str] = []
        for verdict in sorted(verdicts, key=lambda each: (queues.rank(each.worker.item.priority), -each.spent)):
            each, item, queue = verdict.worker, verdict.worker.item, verdict.worker.queue
            if verdict.cause == RED_ALERT:
                self.report.append(f"{item.id} {queue}: stopped for a red alert, left alone")
                continue
            minutes = int(verdict.spent // 60)
            at      = f"{queue}-doing"
            names   = ", ".join(verdict.names)
            agent   = queues.RECIPIENTS[queue] if each.standing else f"{next((code for code, home in spaces.items() if home == each.space), 'arch')}/{self.newest(each, verdict)}"
            coordinator = fresh.coordinator(item, queue)
            back    = not each.standing and fresh.controls.queues[queue].fill and queue not in fresh.off and self.fillable(fresh, item, queue)
            stay    = self.stay(verdict)
            acts    = verdict.spent >= fresh.controls.act_after(queue) * 60
            told    = verdict.spent >= fresh.controls.tell_after(queue) * 60
            gone    = False
            if verdict.cause == GONE and back:
                continue  # the gone-worker rule's, with fill on
            owed    = verdict.cause != GONE and acts and (back and verdict.cause == WAKE or (item.full_id, at, stay, NOBODY_LEVELS[verdict.cause]) not in known)
            if owed and verdict.cause == WAKE and agent not in woken and len(woken) >= cap:
                owed  = False
                held += 1
            if owed:
                woken |= {agent} if verdict.cause == WAKE else set()
                if back and verdict.cause == WAKE:
                    self.queues.apply_facts([(item.full_id, at, f"{queue}-todo", f"{queue_stalls.NOBODY} {names} has had no session for {minutes} minutes")], by=queues.BY_FILL)
                    done["moved"] += 1
                    gone = True
                else:
                    to = {WAKE: agent, FELIX: FLOW_LEAD, OTHER: FLOW_LEAD if each.standing else coordinator}[verdict.cause]
                    self.tell(fresh, path, known, verdict, NOBODY_LEVELS[verdict.cause], to, lines, done)
            if told and not gone and verdict.cause != OTHER and (item.full_id, at, stay, NOBODY_TOLD) not in known:
                self.tell(fresh, path, known, verdict, NOBODY_TOLD, FLOW_LEAD if each.standing else coordinator, lines, done)
        if done["moved"] or done["mailed"] or held:
            self.report.append(f"nobody on it: {done['moved']} put back, {done['mailed']} mailed" + (f", {held} held back (act-per-pass {cap})" if held else ""))
        self.report.extend(lines)  # a failed mail is not recorded, so the next pass sends it again

    def tell(self, fresh: "queues.Queues", path: Path, known: set[tuple[str, ...]], verdict: queue_stalls.Verdict, level: str, to: str, lines: list[str], done: dict[str, int]) -> None:
        """
        One mail about an item nobody is on, recorded in stall-flags.jsonl only when it went.
        """
        item, queue = verdict.worker.item, verdict.worker.queue
        what = {WAKE: "no session is running it", FELIX: "the human stopped it", OTHER: "another agent stopped it", GONE: "its agent stopped itself or is gone"}[verdict.cause]
        text = f"{item.id} {item.title} has been in {queue}-doing for {int(verdict.spent // 60)} minutes and nobody is on it: {what} ({', '.join(verdict.names)})."
        text += {
            NOBODY_LEVELS[WAKE]:  " " + WAIT_LINE.format(id=item.id),
            NOBODY_LEVELS[FELIX]: " Ask whether the human means it to stay stopped; if not, carry on.",
            NOBODY_LEVELS[OTHER]: " See who stopped it and whether it should carry on.",
            NOBODY_TOLD:          " Nobody has picked it up: wake the agent, replace it, or say what holds it.",
        }[level]
        if self.say(lines, to, f"{item.id} nobody is on it in {queue}-doing", text):
            queues.Queues._append_flag(path, {"item": item.full_id, "at": f"{queue}-doing", "since": self.stay(verdict), "level": level, "to": to, "sent": self.now().isoformat(timespec="seconds")})
            known.add((item.full_id, f"{queue}-doing", self.stay(verdict), level))
            done["mailed"] += 1

    @staticmethod
    def stay(verdict: queue_stalls.Verdict) -> str:
        """
        The flags' `since`: when the item came into doing, so each mail goes once for the stay, however often the agent has a turn.
        """
        return verdict.worker.arrived.isoformat(timespec="seconds") if verdict.worker.arrived else verdict.since

    @staticmethod
    def newest(each: queue_stalls.Worker, verdict: queue_stalls.Verdict) -> str:
        """
        The item's own agent with the highest number, else the mover.
        """
        number = lambda name: int(found[1]) if (found := re.search(r"-(\d+)$", name)) else 1
        return max(each.packages, key=number) if each.packages else max(verdict.names, key=number, default="")

    def macrospace(self) -> Path:
        return next((folder for folder in (self.base.resolve(), *self.base.resolve().parents) if (folder / ".macrospace").is_dir()), self.base.resolve().parent)

    def read_stops(self, port: int, token: str, spaces: dict[str, Path], homes: Iterable[Path]) -> None:
        """
        One `conversations` read for each microspace home; a failed read leaves nothing stopped, and a refused stream (a stale token) is kept like a failed token read.
        """
        macrospace = self.macrospace()
        for home in set(homes):
            code     = next((each for each, root in spaces.items() if root == home and home != self.base), "arch")
            location = os.path.relpath(home.resolve(), macrospace)
            try:
                if self.reads is not None:
                    found = self.reads(port, token, location, code)
                elif self.stops is not None:
                    found = {path: queue_start.Presence(stopped_by="self", self_stop=True) for path in self.stops(port, token, location, code)}  # 082129's seam: only the stops are known
                else:
                    with queue_start.Client(port, token) as client:
                        found = queue_start.agent_presence(client, macrospace, location, code)
                self.presence |= found
                self.stopped  |= {path for path, each in found.items() if each.self_stop}
            except queue_start.Refused as error:
                if error.reason == queue_start.NO_STREAM:
                    self.cached = error
                    return
            except OSError:
                pass
            self.read.add(home)

    # the pick

    def pick(self) -> tuple[State, list[Pick], list[tuple[backlog.Item, Queue]]]:
        notices: list[tuple[backlog.Item, Queue]] = []
        with self.queues.lock():
            fresh = self.queues.reloaded()
            state = State.from_path(self.path)
            picks = self.choose(fresh, state, notices)
            state.to_path(self.path)
        return state, picks, notices

    def tell_by_hand(self, notices: list[tuple[backlog.Item, Queue]], lines: list[str]) -> None:
        """
        175834, 113414: sent after the lock is released, one mail per coordinator per pass, listing every item due (id, stage, minutes by-hand).
        """
        now = self.now()
        for address in dict.fromkeys(queues.RECIPIENTS[stage] for _, stage in notices):
            due   = [(item, stage) for item, stage in notices if queues.RECIPIENTS[stage] == address]
            rows  = "\n".join(f"- {item.id} {item.title}: {stage}-todo, by-hand for {int((now - self.queues.moves.arrived(item, stage)).total_seconds() // 60)} minutes" for item, stage in due)
            first = due[0][0]
            text  = (f"A place was free when fill ran, and these items are ready and tagged by-hand:\n\n{rows}\n\n"
                     "Fill never starts a by-hand item, so any place it found went to the next item that can start, if there is one. "
                     f"If a wait is over, start the item by hand with `stage-move start ID` (e.g. {first.id}); the stage's limit still applies, so a full stage needs a place freed first. "
                     "If the item waits on another item, give it `queues wait-on ID TARGET` and drop `by-hand`: the wait then lifts itself. "
                     f"If it still waits for other reasons, nothing to do: this mail repeats every {int(BY_HAND_EVERY.total_seconds() // 60)} minutes while a place is free.")
            self.say(lines, address, f"{first.id}{f' and {len(due) - 1} more' if len(due) > 1 else ''}: by-hand items have a free place", text)

    def write_log(self, state: State) -> None:
        """
        113414: one line per pass in fill-passes.log; a line equal to the last (apart from the time) is written only when that one is over 15 minutes old; the file keeps its last LOG_KEEP lines.
        """
        path  = self.queues.paths.out / LOG_FILE
        now   = self.now()
        body  = f"{'retry' if self.retry else 'pass'} " + (" | ".join(self.report) or "no stage fills") + (f" outage={state.outage.kind}" if state.outage else "")  # the outage is known after the pick, so it is on the pass's line, not each item's reason
        lines = path.read_text(encoding="utf-8").splitlines() if path.exists() else []
        if lines:
            at, _, last = lines[-1].partition(" ")
            try:
                recent = now - datetime.fromisoformat(at) <= LOG_REPEAT
            except ValueError:
                recent = False  # an unparsable last line reads as old
            if last == body and recent:
                return
        path.write_text("\n".join([*lines, f"{now.isoformat(timespec='seconds')} {body}"][-LOG_KEEP:]) + "\n", encoding="utf-8")

    def why_skipped(self, fresh: "queues.Queues", item: backlog.Item, stage: Queue, record: Record) -> str:
        if fresh.building(item):
            return "claim"
        if not self.fillable(fresh, item, stage):
            return "by-hand" if queues.is_by_hand(item) else "several repos" if stage in REPO_STAGES and not queues.sole_repo(item) else "install refused"
        return "tries used" if record.tries >= TRIES else f"started {int(self.age(record).total_seconds() // 60)}m ago" if record.started else "no place"

    def choose(self, fresh: "queues.Queues", state: State, notices: list[tuple[backlog.Item, Queue]] | None = None) -> list[Pick]:
        """
        For each stage with fill on, the pending starts first, then as many new ones as it has free places (all of them with no limit), in the board's order; marks each pending in `state`.
        A batch stage gets one pick, standing for its run, and none while a run is in doing.
        """
        picks: list[Pick] = []
        kept:  dict[str, Record] = {}
        for stage in queues.STAGES:
            control = fresh.controls.queues[stage]
            if not control.fill or stage in fresh.off or (control.batch and fresh.doing(stage)):
                continue
            for item, record in self.lapsed(fresh, state, stage):
                if item.full_id in self.rehand:
                    state.items[item.full_id] = self.rehanded(record, item, stage)
            candidates = [(item, self.record(state, fresh, item, stage)) for item in fresh.ready(stage) if not fresh.building(item) and self.fillable(fresh, item, stage)]
            candidates = [(item, record) for item, record in candidates if record.tries < TRIES and not record.started]
            started    = {ident for ident, record in state.items.items() if record.started and record.stage == stage and self.alive(fresh, ident, record)}
            waiting    = [pair for pair in candidates if pair[1].pending]
            named      = {member for _, record in waiting for member in record.members}
            fresh_ones = [pair for pair in candidates if not pair[1].pending and pair[0].full_id not in named]
            held_by    = sum(each.full_id in named for each in fresh.ready(stage))
            free       = len(fresh_ones) if control.cap is None else control.cap - fresh.places_taken(stage, started=started) - len(waiting) - held_by
            chosen     = [(item, record, self.members_of(fresh, stage, record)) for item, record in waiting]
            chosen    += self.bundles(fresh, control, fresh_ones, None if control.cap is None else max(free, 0)) if control.bundle > 1 and not control.batch else [(item, record, ()) for item, record in fresh_ones[:max(free, 0)]]
            if stage in REPO_STAGES:
                self.note_by_hand(fresh, state, stage, None if control.cap is None else free, kept, notices)
            taken = chosen[:1] if control.batch else chosen
            skipped = [f"{each.id}:{self.why_skipped(fresh, each, stage, self.record(state, fresh, each, stage))}" for each in fresh.ready(stage) if each.full_id not in {pick.full_id for pick, _, _ in taken}]
            self.report.append(f"{stage} free={'any' if control.cap is None else free} started=[{','.join(pick.id for pick, _, _ in taken)}] skipped=[{','.join(skipped)}]")
            for item, record, members in taken:
                picks.append(Pick(item, stage, record.pending, members))
                kept[item.full_id] = replace(record, pending=True, members=tuple(each.full_id for each in members))
        # a record lives only while its item waits in the stage it was made for
        for ident, record in state.items.items():
            if ident not in kept and self.alive(fresh, ident, record):
                kept[ident] = record
        state.items = kept
        return picks

    def lapsed(self, fresh: "queues.Queues", state: State, stage: Queue) -> list[tuple[backlog.Item, Record]]:
        """
        021024: a heavy stage's ready items with no claim whose started record is older than the stage's act-after (queues.toml): the agent did nothing in that time.
        """
        control = fresh.controls.queues[stage]
        if stage not in queues.HEAVY_STAGES or not control.fill or stage in fresh.off:
            return []
        found = [(item, self.record(state, fresh, item, stage)) for item in fresh.ready(stage) if not fresh.building(item) and self.fillable(fresh, item, stage)]
        return [(item, record) for item, record in found if record.started and self.age(record) > timedelta(minutes=fresh.controls.act_after(stage))]

    def age(self, record: Record) -> timedelta:
        return self.now() - datetime.fromisoformat(record.started)

    def rehanded(self, record: Record, item: backlog.Item, stage: Queue) -> Record:
        """
        The expired record, written back at once so an item with no free place never burns a try on every pass; the last try owes the coordinator one mail.
        """
        tries = record.tries + 1
        owed  = tries >= TRIES and not record.mailed
        if owed:
            self.limits.append((item, stage))
        return replace(record, started="", pending=False, tries=tries, mailed=record.mailed or owed)

    def tell_limits(self, lines: list[str]) -> None:
        for item, stage in self.limits:
            self.say(lines, queues.RECIPIENTS[stage], f"{item.id} {stage}: the board handed it on {TRIES} times, no claim", f"{item.title}\n\nThe board handed {item.id} to its agent {TRIES} times at {stage}, and no claim followed. It leaves the item alone until it moves.")

    @staticmethod
    def members_of(fresh: "queues.Queues", stage: Queue, record: Record) -> tuple[backlog.Item, ...]:
        """
        A carried leader's members that still wait in the stage's todo.
        """
        return tuple(item for item in fresh.ready(stage) if item.full_id in record.members)

    def bundles(self, fresh: "queues.Queues", control: "queues.Control", ones: list[tuple[backlog.Item, Record]], places: int | None) -> list[tuple[backlog.Item, Record, tuple[backlog.Item, ...]]]:
        """
        011247: walks the fresh items in queue order; an untagged one takes a place alone, a `bundle`-tagged one leads the tagged items of its repo, up to the size and the places left.
        A group short of the size waits for company until its oldest item has waited `bundle-wait` minutes, but never while any later item outside the group takes a place (A1).
        """
        picked:  list[tuple[backlog.Item, Record, tuple[backlog.Item, ...]]] = []
        used:    set[str] = set()
        for position, (item, record) in enumerate(ones):
            if (places is not None and places <= 0) or item.full_id in used:
                continue
            if backlog.BUNDLE not in item.tags:
                picked.append((item, record, ()))
                places = places if places is None else places - 1
                continue
            repo  = queues.sole_repo(item)
            size  = control.bundle if places is None else min(control.bundle, places)
            group = [pair for pair in ones if backlog.BUNDLE in pair[0].tags and queues.sole_repo(pair[0]) == repo and pair[0].full_id not in used][:size]
            used.update(each.full_id for each, _ in group)
            more  = places is None or places > len(group)
            later = any(each.full_id not in used for each, _ in ones[position + 1:])
            if len(group) >= control.bundle or not more or self.waited(group, control) or later:
                picked.append((item, record, tuple(each for each, _ in group[1:])))
                places = places if places is None else places - len(group)
        return picked

    def waited(self, group: list[tuple[backlog.Item, Record]], control: "queues.Control") -> bool:
        oldest = min((record.key for _, record in group if record.key), default="")
        return bool(oldest) and (self.now() - datetime.fromisoformat(oldest)).total_seconds() >= control.bundle_wait * 60

    def note_by_hand(self, fresh: "queues.Queues", state: State, stage: Queue, places: int | None, kept: dict[str, Record], notices: list[tuple[backlog.Item, Queue]] | None) -> None:
        """
        Walks the ready items in order: a start-able one takes a place; a by-hand one that finds a place left, and has not been told, is a notice.
        """
        for item in fresh.ready(stage):
            record = self.record(state, fresh, item, stage)
            if record.pending or record.started:
                continue
            if not fresh.building(item) and record.tries < TRIES and self.fillable(fresh, item, stage):
                places = places if places is None else places - 1
            elif queues.is_by_hand(item) and not fresh.building(item) and record.tries < TRIES and (places is None or places > 0) and not self.told(record):
                kept[item.full_id] = replace(record, held=self.now().isoformat(timespec="seconds"))
                if notices is not None:
                    notices.append((item, stage))

    def told(self, record: Record) -> bool:
        return bool(record.held) and self.now() - datetime.fromisoformat(record.held) < BY_HAND_EVERY

    def record(self, state: State, fresh: "queues.Queues", item: backlog.Item, stage: Queue) -> Record:
        key   = self.key(fresh, item)
        found = state.items.get(item.full_id)
        return found if found and found.stage == stage and found.key == key else Record(stage, key)

    @staticmethod
    def key(fresh: "queues.Queues", item: backlog.Item) -> str:
        moves = fresh.moves.of(item.full_id)
        return moves[-1].time if moves else ""

    def alive(self, fresh: "queues.Queues", ident: str, record: Record) -> bool:
        item = next((each for each in fresh.items if each.full_id == ident), None)
        return item is not None and queues.stage_of(item.tags) == (record.stage, "todo") and self.key(fresh, item) == record.key

    @staticmethod
    def fillable(fresh: "queues.Queues", item: backlog.Item, stage: Queue) -> bool:
        if stage == "install" and fresh.install_refusal(item):
            return False
        # 053826: an item of several repos is split at code first; one marked by-hand stays in todo for coord-code
        return stage not in REPO_STAGES or (bool(queues.sole_repo(item)) and not queues.is_by_hand(item))

    # the pass

    def execute(self, state: State, picks: list[Pick], lines: list[str]) -> None:
        # a standing pick needs no port, token or map: it is handed over first, and never reaches the outage or the spells
        for pick in (each for each in picks if STARTS[each.stage].standing):
            if self.clock() <= self.limit:
                self.hand_over(state, pick, lines)
        picks = [pick for pick in picks if not STARTS[pick.stage].standing]
        if picks or (self.retry and state.outage):
            self.start_agents(state, picks, lines)

    def hand_over(self, state: State, pick: Pick, lines: list[str]) -> None:
        """
        Move a standing pick's item (or the stage's run) to doing, and brief the stage's coordinator; a failed move is one mail to it.
        """
        item, stage = pick.item, pick.stage
        address     = queues.RECIPIENTS[stage]
        note        = f"{BOARD}: briefed {address}"
        batch       = self.queues.controls.queues[stage].batch
        try:
            if batch:
                self.queues.batch(stage, "start", note=note)
            else:
                self.queues.start(item.full_id, note, by=queues.BY_FILL)
        except queues.QueueError as error:
            why = f"the board could not move {item.id} to {stage}-doing: {error}"
            self.say(lines, address, f"{item.id} {stage}: fill could not move the item", why)
        else:
            now = next((each for each in self.queues.reloaded().items if each.full_id == item.full_id), None)
            if now is not None and queues.stage_of(now.tags) == (stage, "doing"):
                what = "the run" if batch else f"{item.id} {item.title}"
                task = STANDING_BRIEF.format(what=what, priority=item.priority, stage=stage, line=STARTS[stage].line)
                self.say(lines, address, f"{stage}: the board has moved {what} to {stage}-doing", task)
            else:
                self.say(lines, address, f"{item.id} {stage}: fill could not move the item", f"the board could not move {item.id} to {stage}-doing: nothing was started")
        state.items.pop(item.full_id, None)

    def start_agents(self, state: State, picks: list[Pick], lines: list[str]) -> None:
        got = self.resources(state, picks, lines)
        if got is None:
            return
        port, token, spaces = got
        if self.retry and not picks:
            self.end_outage(state, lines)
            return
        if homes := {home for pick in picks if (home := self.home(pick, spaces)) is not None and home not in self.read and self.holder(pick, home)}:
            self.read_stops(port, token, spaces, homes)
        outcomes = self.attempt([self.job(pick, spaces) for pick in picks], port, token, self.limit, state, lines)
        if first := next((outcome for outcome in outcomes if outcome.kind == "shared"), None):
            self.shared(state, picks, first.reason, first.text, lines)
        elif any(outcome.kind != "skipped" for outcome in outcomes):
            self.end_outage(state, lines)
        self.close_spells(state, outcomes, lines)

    def resources(self, state: State, picks: list[Pick], lines: list[str]) -> tuple[int, str, dict[str, Path]] | None:
        """
        The share port, the token and the microspace map, each read once; None when one is missing (a failure every start shares, so no try is counted).
        """
        try:
            port = (self.port or queue_start.port_of)(self.base)
            if (outage := state.outage) and outage.kind == queue_start.NO_TOKEN and not self.retry and self.now() - datetime.fromisoformat(outage.checked) < KEYCHAIN_EVERY:
                raise queue_start.Refused("the Keychain read failed within the hour", queue_start.NO_TOKEN)
            if isinstance(self.cached, queue_start.Refused):
                raise self.cached
            token = self.cached if isinstance(self.cached, str) else (self.token or queue_start.keychain_token)()
        except queue_start.Refused as error:
            self.shared(state, picks, error.reason, str(error), lines, keep_checked=error.reason == queue_start.NO_TOKEN and bool(state.outage) and not self.retry)
            return None
        spaces: dict[str, Path] = {}
        if any(pick.stage in REPO_STAGES for pick in picks):
            spaces = self.microspaces()
            if not spaces:
                self.shared(state, picks, NO_MAP, "the microspace map is empty (fx-macromail addresses failed), so no repo's microspace is known", lines)
                return None
        return port, token, spaces

    def job(self, pick: Pick, spaces: dict[str, Path]) -> Job:
        spec       = STARTS[pick.stage]
        item       = pick.item
        code       = queues.sole_repo(item) if spec.microspace == "repo" else spec.microspace
        suffix, role = spec.suffix, spec.role
        if pick.stage == "analyse" and "bug" in item.tags:
            suffix, role = "investigator", "investigator"
        tier = "large" if pick.stage == "design" and queues.is_crossing(item) else spec.tier
        name = f"bli-{item.id}-{suffix}"
        repo = spaces.get(code)
        replaces = ""
        if (home := self.home(pick, spaces)) is not None and (holder := self.holder(pick, home, suffix)):
            if self.is_stopped(self.package_of(home, holder)) or queue_stalls.nobody_moves(self.queues, item.full_id, pick.stage) >= RESTART_AFTER:
                name, replaces = f"{name}-{self.number(holder, name) + 1}", holder
            else:
                name = holder
        engineer = f"bli-{item.id}-engineer"
        worktree = str(repo / "worktrees" / engineer) if repo else ""
        coordinator = queues.RECIPIENTS[pick.stage]
        line = spec.line.format(doer=self.doer(item, pick.stage, code), worktree=worktree, coordinator=coordinator)
        task = (WAITING_BRIEF if pick.stage in queues.HEAVY_STAGES else BRIEF).format(id=item.id, title=item.title, priority=item.priority, stage=pick.stage, line=line, path=item.path, role=role, coordinator=coordinator)
        if minutes := queue_stalls.nobody_minutes(self.queues, item.full_id, pick.stage):
            task += NOBODY_BRIEF.format(minutes=minutes, id=item.id)
        if pick.members:
            task += BUNDLE_BRIEF.format(stage=pick.stage, members="\n".join(f"  - {each.id} {each.title} ({each.path})" for each in pick.members))
        return Job(pick, name, role, tier, code, task, repo if pick.stage in WORKTREE_STAGES else None, replaces)

    def home(self, pick: Pick, spaces: dict[str, Path]) -> Path | None:
        spec = STARTS[pick.stage]
        return spaces.get(queues.sole_repo(pick.item) or "") if spec.microspace == "repo" else self.base

    def holder(self, pick: Pick, home: Path, suffix: str = "") -> str:
        """
        The highest numbered package of the job's own name in its microspace (a plain name counts as 1), or "".
        """
        spec  = STARTS[pick.stage]
        suffix = suffix or ("investigator" if pick.stage == "analyse" and "bug" in pick.item.tags else spec.suffix)
        base  = f"bli-{pick.item.id}-{suffix}"
        names = [name for name in queue_retire.item_agents(pick.item.id, home, [suffix]) if re.fullmatch(rf"{re.escape(base)}(?:-\d+)?", name)]
        return max(names, key=lambda each: self.number(each, base), default="")

    @staticmethod
    def number(name: str, base: str) -> int:
        return int(found[1]) if (found := re.search(r"-(\d+)$", name.removeprefix(base))) else 1

    @staticmethod
    def package_of(home: Path, name: str) -> Path:
        return queue_retire.package_path(home, name)

    @staticmethod
    def doer(item: backlog.Item, stage: Queue, code: str) -> str:
        """
        The address of the agent whose work the stage reviews: the last one the item's Plan names, else the one its name gives.
        """
        roles = DOERS.get(stage, ())
        try:
            text = backlog.read_nofollow(item.path)
        except OSError:
            text = ""
        found = [match[0] for match in re.finditer(rf"[a-z]+/bli-{item.id}-(?:{'|'.join(map(re.escape, roles))})(?:-\d+)?\b", text)] if roles else []
        return found[-1] if found else f"{code}/bli-{item.id}-{roles[0]}" if roles else ""

    def attempt(self, jobs: list[Job], port: int, token: str, deadline: float, state: State, lines: list[str]) -> list[Outcome]:
        """
        Start each job's agent in its own thread, and settle it there (its move and mails), so the tails overlap; none begins after the deadline, after a failure every start shares, or in a microspace that refused one.
        """
        stop    = threading.Event()
        refused = set[str]()
        guard   = threading.Lock()
        tail    = threading.Lock()

        def one(job: Job) -> Outcome:
            with guard:
                skip = stop.is_set() or self.clock() > deadline or job.microspace in refused
            if skip:
                with tail:
                    self.settle(state, Outcome(job, "skipped"), lines)
                return Outcome(job, "skipped")
            outcome = self.begin(job, port, token, deadline)
            with guard:
                if outcome.kind == "shared":
                    stop.set()
                elif outcome.kind == "microspace":
                    refused.add(job.microspace)
            with tail:  # the move and the state only; the mails go after, so they overlap
                self.later.queue = []
                self.settle(state, outcome, lines)
                owed, self.later.queue = self.later.queue, None
            for mail in owed:
                self.say(lines, *mail)
            return outcome

        if not jobs:
            return []
        with ThreadPoolExecutor(max_workers=min(len(jobs), WORKERS)) as pool:
            return list(pool.map(one, jobs))

    def begin(self, job: Job, port: int, token: str, deadline: float) -> Outcome:
        # 044055: the board's start skips the caller check, so judge the agent it starts here, before starting it
        if job.name in self.queues.doers(job.pick.item, job.pick.stage):
            return Outcome(job, "item", f"{job.name} did the work {job.pick.item.id} is reviewed on, so it may not review it")
        if job.repo is not None and (why := self.worktree(job.repo, f"bli-{job.pick.item.id}-engineer")):
            return Outcome(job, "item", f"can't add the worktree: {why}")
        if self.clock() > deadline:  # the worktree step can take long; the item stays in todo, with no try
            return Outcome(job, "skipped")
        try:
            address, _ = (self.start or queue_start.start)(job.name, job.role, job.tier, job.microspace, job.task, port, token)
        except queue_start.Refused as error:
            return self.refused(job, error)
        except TimeoutError as error:
            return Outcome(job, "timeout", str(error))
        except OSError as error:
            return Outcome(job, "shared", f"can't reach maha: {error}", CONNECTION)
        except Exception as error:  # a start must never end the pass for the others
            return Outcome(job, "item", f"{type(error).__name__}: {error}")
        return Outcome(job, "started", address)

    @staticmethod
    def refused(job: Job, error: queue_start.Refused) -> Outcome:
        match error.reason:
            case queue_start.TIMED_OUT:  return Outcome(job, "timeout", str(error))
            case "name-taken":           return Outcome(job, "taken", str(error), error.reason)
            case reason if reason in SHARED: return Outcome(job, "shared", str(error), reason)
            case reason if reason in MICROSPACE: return Outcome(job, "microspace", str(error), reason)
            case _:                      return Outcome(job, "item", str(error), error.reason)

    def worktree(self, repo: Path, name: str) -> str:
        """
        Add the engineer's worktree from main when it is not there; "" when it is, else why not.
        """
        if (repo / "worktrees" / name).exists():
            return ""
        try:
            self.ignore(repo)
            done = self.run_git(["git", "-C", str(repo), "worktree", "add", "--detach", f"worktrees/{name}", "main"])
        except (OSError, subprocess.TimeoutExpired) as error:
            return str(error)
        return "" if done.returncode == 0 else " ".join((done.stderr or done.stdout or f"exit {done.returncode}").split())[:300]

    def ignore(self, repo: Path) -> None:
        """
        Like `git-worktree-add`: most repos do not list worktrees/ in .gitignore, so add it to the repo's own exclude file, or a careless `git add` takes the worktree in.
        """
        if self.run_git(["git", "-C", str(repo), "check-ignore", "-q", "worktrees/probe"]).returncode == 0:
            return
        where   = self.run_git(["git", "-C", str(repo), "rev-parse", "--git-path", "info/exclude"]).stdout.strip()
        exclude = repo / where
        exclude.parent.mkdir(parents=True, exist_ok=True)
        try:
            before = backlog.read_nofollow(exclude)
        except FileNotFoundError:
            before = ""
        backlog.write_nofollow(exclude, before + ("\n" if before and not before.endswith("\n") else "") + "/worktrees/\n")

    def run_git(self, argv: list[str]) -> subprocess.CompletedProcess[str]:
        return (self.git or subprocess.run)(argv, capture_output=True, text=True, timeout=GIT_TIMEOUT, env=queue_retire.tool_env())

    # what each start came to

    def settle(self, state: State, outcome: Outcome, lines: list[str]) -> None:
        job, item = outcome.job, outcome.job.pick.item
        record    = state.items.get(item.full_id) or Record(job.pick.stage, "")
        match outcome.kind:
            case "started":
                address = f"{job.microspace}/{job.name}" if "/" not in outcome.text else outcome.text
                if self.moved(state, outcome, address, True, lines):
                    self.moved_members(job, address, lines)
                    if job.replaces:
                        self.stand_down(lines, f"{job.microspace}/{job.replaces}", item, job.pick.stage, f"{address} has this item now")
                    if STARTS[job.pick.stage].copy:
                        self.copy(job, lines)
            case "taken":
                address = f"{job.microspace}/{job.name}"
                if self.moved(state, outcome, address, False, lines):
                    self.moved_members(job, address, lines)
                    self.brief(job, address, lines, job.pick.carried)
                    if job.pick.carried and STARTS[job.pick.stage].copy:  # the start timed out, so its copy was never sent
                        self.copy(job, lines)
            case "timeout":
                state.items[item.full_id] = replace(record, pending=True)
            case "item":
                self.failed(state, record, outcome, lines)
            case _:
                state.items[item.full_id] = replace(record, pending=job.pick.carried)

    def moved(self, state: State, outcome: Outcome, address: str, new: bool, lines: list[str]) -> bool:
        job, item = outcome.job, outcome.job.pick.item
        moved     = True
        if job.pick.stage in queues.HEAVY_STAGES:
            # 054829: the item stays in todo until its claim is granted; the record keeps the agent from being started again and holds its place
            if record := state.items.get(item.full_id):
                state.items[item.full_id] = replace(record, pending=False, started=self.now().isoformat(timespec="seconds"), mailed=False, refused="")
            state.spells.pop(job.microspace, None)
            return True
        try:
            self.queues.start(item.full_id, f"{BOARD}: {address}" if new else f"{BOARD}: {address} was there already", by=queues.BY_FILL)
        except queues.QueueError as error:
            moved = False
            why = f"the board started {address} for {item.id} at {job.pick.stage}, but could not move the item to doing: {error}"
            if new:
                self.stand_down(lines, address, item, job.pick.stage, why)
            self.say(lines, queues.RECIPIENTS[job.pick.stage], f"{item.id} {job.pick.stage}: fill could not move the item", why)
        state.items.pop(item.full_id, None)
        state.spells.pop(job.microspace, None)
        return moved

    def moved_members(self, job: Job, address: str, lines: list[str]) -> None:
        """
        011247: after the leader's move, each member goes to doing too; a refusal is one mail to the coordinator, never a stand-down (that would stop the whole bundle's builder).
        """
        leader = job.pick.item
        for member in () if job.pick.stage in queues.HEAVY_STAGES else job.pick.members:  # 054829: a heavy stage's members follow the leader's claim, never a start
            try:
                self.queues.start(member.full_id, bundle_note(address, leader.id), by=queues.BY_FILL)
            except queues.QueueError as error:
                self.say(lines, queues.RECIPIENTS[job.pick.stage], f"{member.id} {job.pick.stage}: fill could not move a bundle member", f"the board started {address} for the bundle led by {leader.id}, but could not move {member.id} to doing: {error}")

    def stand_down(self, lines: list[str], address: str, item: backlog.Item, stage: Queue, why: str) -> None:
        self.say(lines, address, f"{item.id} {stage}: stand down", f"{why}\n\nStop: do none of this item's work, and end your session.")

    def copy(self, job: Job, lines: list[str]) -> None:
        # build release: the coordinator's cue to mail the engineer "test and release" and the tag
        item = job.pick.item
        self.say(lines, queues.RECIPIENTS[job.pick.stage], f"{item.id} {job.pick.stage}: the board has started {job.microspace}/{job.name}", job.task)

    def brief(self, job: Job, address: str, lines: list[str], carried: bool) -> None:
        # an agent already there: wake it with the brief, copied to the coordinator; 070741: a brief to a returning agent says new round, a carried one (started moments ago) says carry on
        item  = job.pick.item
        stage = job.pick.stage
        heavy = stage in queues.HEAVY_STAGES
        where = "told it to wait for a slot in todo" if heavy else "moved it to doing"
        what  = f"told you to wait for a slot in {stage}-todo" if heavy else f"moved {item.id} to {stage}-doing"
        if carried:
            opening, subject = f"The board has {what}; if you are already on it, carry on.", f"{item.id} {stage}: the board has {where}"
        else:
            opening, subject = f"New round: the board {what} at {self.now().isoformat(timespec='seconds')}. Any verdict you gave this item earlier is out of date. Do this stage's work again from the item's current state.", f"{item.id} {stage}: new round, the board has {where}"
        self.say(lines, address, subject, f"{opening}\n\n{job.task}", cc=(queues.RECIPIENTS[stage],))

    def failed(self, state: State, record: Record, outcome: Outcome, lines: list[str]) -> None:
        job, item = outcome.job, outcome.job.pick.item
        tries     = record.tries + 1
        if not record.mailed:
            left = f"The board tries again, up to {TRIES} times in all, then leaves the item alone until it moves." if tries < TRIES else "That was its last try: the board leaves the item alone until it moves."
            self.say(lines, queues.RECIPIENTS[job.pick.stage], f"{item.id} {job.pick.stage}: fill could not start its agent", f"{item.title}\n\nThe board could not start {job.microspace}/{job.name}: {outcome.text}\n\n{left}", urgent=True)
        state.items[item.full_id] = replace(record, pending=False, tries=tries, refused=outcome.text, mailed=True)

    # outages and spells

    def shared(self, state: State, picks: list[Pick], kind: str, text: str, lines: list[str], keep_checked: bool = False) -> None:
        """
        A cause every start shares: no try counts, the pass ends; one urgent mail per outage to each coordinator with a place to fill.
        """
        now    = self.now().isoformat(timespec="seconds")
        before = state.outage
        outage = Outage(kind, before.since if before else now, before.checked if keep_checked and before else now, before.mailed if before else ())
        owed   = sorted({queues.RECIPIENTS[pick.stage] for pick in picks} - set(outage.mailed))
        sent   = [address for address in owed if self.say(lines, address, f"fill: the board can't start agents ({kind})", f"{text}\n\nThe board starts nothing until this is fixed, and counts no try against any item. Once it is, run `queues.py fill retry`; the next passes check again.", urgent=True)]
        state.outage = replace(outage, mailed=(*outage.mailed, *sent))
        for pick in picks:
            record = state.items.get(pick.item.full_id)
            if record and not pick.carried:
                state.items[pick.item.full_id] = replace(record, pending=False)

    def end_outage(self, state: State, lines: list[str]) -> None:
        if (outage := state.outage) is None:
            return
        for address in outage.mailed:
            self.say(lines, address, "fill works again", f"The cause of the outage that began {outage.since} ({outage.kind}) is gone: the board starts agents again.")
        state.outage = None

    def close_spells(self, state: State, outcomes: Iterable[Outcome], lines: list[str]) -> None:
        for outcome in outcomes:
            if outcome.kind != "microspace":
                continue
            code = outcome.job.microspace
            if code not in state.spells:
                state.spells[code] = self.now().isoformat(timespec="seconds")
                owed = sorted({queues.RECIPIENTS[each.job.pick.stage] for each in outcomes if each.job.microspace == code})
                for address in owed:
                    self.say(lines, address, f"fill: {code} refuses starts", f"{code} refused a start ({outcome.text}); the board skips it and counts no try. It starts there again once the cause is gone.")

    def say(self, lines: list[str], address: str, subject: str, body: str, urgent: bool = False, cc: tuple[str, ...] = ()) -> bool:
        if (queue := getattr(self.later, "queue", None)) is not None:  # inside a settle: held until its lock is released
            queue.append((address, subject, body, urgent, cc))
            return True
        sent = (self.mail or queues.send_mail)(address, subject, body, urgent=urgent, cc=cc, timeout=MAIL_TIMEOUT)
        if not sent:
            lines.append(f"mail to {address} failed ({subject}); the board's fill state is in {STATE_FILE}")
        return sent
