#!/usr/bin/env -S uv run --script
"""
Stage queues for arch's backlog: every open item sits in one stage queue, each open for a priority and above, with a limit.
A stage starts an item when its doing is under its limit and its entrance admits the item (232238).
To be promoted into pbl-tools. pbl-tools stays the only writer of items (this calls it), except append_plan, which adds a line to an item's Plan section.
Usage: queues.py show [STAGE] | next STAGE [--all | --entrance] | needs-human [ID [--clear]] | priority ID P | pause [ID [--clear]] | wait-on [ID TARGET | ID --clear [TARGET]] | split ID REPO... | drop ID | move ID STAGE[-STATE] [--force] [--merged BRANCH]... [--note TEXT] | size ID small|full [--note TEXT] | close ID [--merged BRANCH]... [--note TEXT] | entrance QUEUE PRIORITY|ubermax | limit QUEUE none|N | limits on|off | board | snapshot | waits [--since TIME] [--until TIME] | migrate [--dry-run] | start ID | pass ID | fail ID | claim CODE/NAME | push ID [--note TEXT] | sweep | stalls | notify STAGE on|off | advance STAGE on|off | pull STAGE on|off | active STAGE on|off | fill STAGE on|off | fill [retry]
"""

import argparse
import fcntl
import functools
import hashlib
import html
import json
import math
import os
import re
import shutil
import subprocess
import sys
import time
import tomllib
from collections     import Counter
from collections.abc import Callable, Collection, Sequence
from dataclasses     import dataclass, field, replace
from datetime        import datetime, timedelta
from itertools       import accumulate
from pathlib         import Path
from typing          import ClassVar, Self, TYPE_CHECKING
from xml.sax.saxutils import escape

import _backlog as backlog
import _build_chart as build_chart
import _build_state as build_state
import _queue_archive as queue_archive
import _queue_board as queue_board
import _queue_retire as queue_retire

try:
    import _queue_commit as queue_commit
except ImportError:  # 022345: a half-installed copy must not break every stage-move (DRAW_AFTER_MOVE runs this file)
    queue_commit = None  # type: ignore[assignment]

if TYPE_CHECKING:
    import _queue_stalls as queue_stalls


type Count    = int
type Index    = int
type Pixels   = float
type Priority = str
type Queue    = str
type Tag      = str

STAGES:     tuple[Queue, ...]    = backlog.QUEUE_STAGES
QUEUES:     tuple[Queue, ...]    = STAGES
HEAVY:      str                  = "heavy"
LIMITS:     str                  = "limits"
BOUNDS:     str                  = "bounds"
STALLS_SECTION: str = "stalls"  # 103504: stall mail settings in queues.toml: mail-budget, mail-timeout (seconds)
FILL_SECTION: str   = "fill"    # 112945: fill's own settings in queues.toml: act-per-pass
SPAN_KEYS: tuple[str, ...] = ("act-after", "tell-after")  # 112945: whole minutes, in every stage section
EXPERIMENTS_FILE: str            = "experiments.jsonl"
HEAVY_STAGES: frozenset[Queue]   = frozenset({"build-test", "build-release"})
MACRO_STAGES: dict[str, tuple[Queue, ...]] = {
    "Understand":  ("analyse", "review-analysis"),
    "Design":      ("design", "review-design", "review-arch"),
    "Make":        ("code", "review-code", "build-test", "test", "review-test", "human-review"),
    "Release":     ("regression", "build-release", "publish", "install", "switch-over", "closed"),
}
# The human, 2026-12-11 20:14: closed is drawn as the last micro stage of Release, its columns always empty, so a closed item disappears
CLOSED:     Queue                = "closed"
MACRO_STARTS: frozenset[Queue] = frozenset(stages[0] for stages in MACRO_STAGES.values())
STATES:     tuple[str, ...]      = ("todo", "doing", "done")
CHECK_FILE: str                  = "check.txt"
SNAPSHOT_FILE: str               = "backlog-queues.json"
ON_FELIX:   str                  = "waiting on the human"
PAUSED:     str                  = "paused"
WAITING:    str                  = "waiting on another item"
BELOW:      str                  = "below the gate"
BUILDING:   str                  = "building"
BUILD_WAIT: str                  = "waiting for a build"
TEST_WAIT:  str                  = "waiting for a test run"
BUILD_STAGES: frozenset[Queue]   = frozenset({"code", "review-code", "build-test", "test", "review-test", "build-release"})
HELD_TODO:  str                  = "held in a to do"
HELD_DOING: str                  = "held in a doing"
FREE_DONE:  str                  = "done, not waiting on the human"
BREACHES:   tuple[str, ...]      = (HELD_TODO, HELD_DOING, FREE_DONE)
HELD_REASONS: tuple[str, ...]    = (ON_FELIX, PAUSED, WAITING)
FIRST_REASON: tuple[str, ...]    = (BUILDING, ON_FELIX, PAUSED, WAITING, BELOW, BUILD_WAIT, TEST_WAIT)
FREE_WORDS: dict[str, str]       = {"todo": "can start", "doing": "in hand", "done": "to move on"}
PRIORITIES: tuple[Priority, ...] = ("immediate", "top", "high", "medium", "low", "none")
UBERMAX:    str                  = "ubermax"
OLD_TO_NEW: dict[str, Queue]     = {"design": "design", "code": "code", "review": "review-code", "test": "test", "release": "publish"}
ROOT:       Path                 = Path(__file__).resolve().parent
CONFIG:     Path                 = ROOT.parent.parent / ".macrospace"
INSTALLED:  Path                 = Path.home() / ".config" / "fx-agents" / "reported-scripts.local"
REPOS:      Path                 = ROOT.parent.parent
SWEEP_FILE: str                  = "sweep.json"
BEAT_FILES: dict[str, str]       = {"sweep": SWEEP_FILE, "board": "board.json", "stalls": "stalls.json"}  # 103504: each loop row beats in its own file
BEAT_EFFECT: dict[str, str]      = {"sweep": "nothing has set stages from facts or written check.txt since then", "board": "nothing has redrawn the chart since then", "stalls": "no stall or agent notice has been sent since then"}
SWEEP_STALE: timedelta           = timedelta(minutes=2)
DISK_PATH:  str                  = "/System/Volumes/Data"
DISK_WARN_GIB: int               = 30
DISK_CLEAR_GIB: int              = 35
DISK_LOW:   str                  = "the disk is low: "
DISK_UNREAD: str                 = "the disk's free space can't be read"
LOOP_TOLD:  str                  = "arch/coord-code"
LOOP_LINE:  str                  = "the coordinator role's AGENTS.md, \"The board and the chart\""
READ_ONLY:  tuple[str, ...]      = ("show", "next", "waits", "measures", "check")
NO_REQUEST: tuple[str, ...]      = (*READ_ONLY, "board", "stalls", "sweep", "build-chart", "snapshot")  # 112554: these change no board data, or draw themselves
MEASURES_CACHE: str              = "measures-baseline.json"
MEASURES_FILE:  str              = "measures.txt"
MEASURES_FOR:   int              = 600
INSTALL_HELD_FILE: str           = "install-held.json"
INSTALL_HELD_FOR:  int           = 300
HOLD_LOGGED:    float            = 3.0
DRAWING:    list[str]            = []
DRAW_AFTER_MOVE: bool            = True
# 052127: only the copy beside the backlog it serves (arch's scripts/queues.py) draws and sweeps; misk's reported copy never does, so a fix waiting for its resync can't flip the chart. From __file__, not ROOT, and set once at import: misk's _arch.point_queues rebinds ROOT to arch's docs/
DRAWS: bool                      = (Path(__file__).resolve().parent / "product-backlog").is_dir()
NOT_DRAWN: str                   = "not drawn: only arch's scripts/queues.py draws the board and charts; its board loop redraws it"
RETIRE_AFTER_MOVE: bool          = True
RETIRE_FILE: str                 = "retire-sweep.json"
RETIRE_EVERY: timedelta          = timedelta(minutes=10)
DONE_FOR:   timedelta            = timedelta(days=1)
UNTRIED:    Tag                  = "untried"  # only to strip it from old items
LIVE:       str                  = "switch-over-done"
LAST_CHECKED: str                = "build-release"
FULLY_OPEN: str                  = "fully open"
BARRIER:    str                  = 'stroke="#8e8e93" stroke-width="2"'
PRIORITY_COLORS: dict[str, str]  = {"immediate": "#ffffff", "top": "#cc2929", "high": "#ffd60a", "medium": "#30d158", "low": "#0a84ff", "none": "#636366"}
LIGHT_FILLS:     frozenset[str]  = frozenset({"immediate", "high", "medium"})
PARENT:     str                  = "parent-"
CLAIM_GRANTED: str                  = "granted"
CLAIM_WAITING: str                  = "waiting"
WAITS_ON:   str                  = "waits-on-"
LOCK_FILE:  str                  = "queues.lock"
LOCK_WAIT:  float                = 5.0
WAIT_LOGGED: float               = 0.2
WAITS_FILE: str                  = "lock-waits.log"
COMMIT_NOW: frozenset[str]       = frozenset({"priority", "pause", "needs_human", "drop", "close", "split", "push"})  # 022345: each commits its own files at once
NO_CATCH_UP: frozenset[str]      = frozenset({"apply_facts", "sweep_writes", "rest_held", "clear_waits"})
MAIL_FAILURES: str               = "mail-failures.log"
NOTICES_FILE: str                = "notices.jsonl"
VOID:       str                  = "void"
LAPSED:     str                  = "lapsed"
RENEW_QUIET: timedelta           = timedelta(minutes=10)
BY_MOVE:    str                  = "move"
BY_STAGE_MOVE: str               = "stage-move"
BY_ADVANCE: str                  = "advance"
BY_SWEEP:   str                  = "sweep"
BY_SWITCH:  str                  = "switch"
BY_PUSH:    str                  = "push"
BY_FORCE:   str                  = "force"
BY_FILL:    str                  = "fill"
BY_BATCH:   str                  = "batch"
PUSHED:     str                  = "pushed"
STARVED_AFTER: timedelta         = timedelta(hours=24)  # 175655: a full item waiting this long in a stage goes ahead of small ones
MAIL_OWED:  str                  = "the notice is still owed"
FLAGS_FILE: str                  = "agent-flags.jsonl"
STALLS_FILE: str                 = "stall-flags.jsonl"
SETTING_MISSING: str             = "setting-missing"  # 112945: the `at` and level of a stall-flags line for a missing queues.toml key; SETTING_RESTORED ends the stay
SETTING_RESTORED: str            = "setting-restored"
AGENT_NAME                       = re.compile(r"^\d{4}-\d\d-\d\d-\d{6}[+-]\d{4}-(.+)$")
LEADS                            = frozenset({"lead-arch", "tech-lead", "wow-lead", "flow-lead"})  # 093844: old names stay, because moves.jsonl keeps them
NUMBERED_ROLE                    = re.compile(r"(?!bli-)[a-z]+-\d+")
SWITCHES:   tuple[str, ...]      = ("notify", "advance", "pull", "active", "fill")
# 054812: a stage with no section in queues.toml reads as these, not fully open: items gather at regression until the human opens it; human review (031430) reads as off, so misk's older queue-controls dropping its section leaves it off
SECTION_DEFAULTS: dict[Queue, dict[str, object]] = {"regression": {"open-for": "ubermax", "limit": "none", "notify": True, "advance": True, "batch": True},
                                               "install": {"open-for": "none", "limit": "none", "notify": True, "advance": True, "batch": True},
                                               "human-review": {"open-for": "none", "limit": "none", "notify": True, "advance": True, "active": False}}
PULL_WORK:  dict[Queue, str]     = {"code": "lead-eng", "review-code": "lead-eng", "review-test": "lead-eng"}
PULL_ROLES: dict[Queue, str]     = {"code": r"lead-eng", "review-code": r"lead-eng", "review-test": r"test-reviewer-\d+"}
POOL_STAGES: tuple[Queue, ...]   = ("review-test",)
NOT_WORK:   tuple[str, ...]      = (BY_FILL, BY_MOVE, BY_SWEEP, BY_FORCE)
SENDS_BACK: tuple[str, ...]      = (BY_MOVE, BY_STAGE_MOVE, BY_FORCE)  # 034639: a move back by one of these is a send-back, and marks the item; a fill or sweep bounce never does
# 175836: the roles whose work each stage is; a move by an item agent (bli-ID-ROLE) of another role is refused; a stage not listed has no item-agent role
STAGE_ROLES: dict[Queue, frozenset[str]] = {"analyse": frozenset({"analyst", "investigator"}), "review-analysis": frozenset({"analysis-reviewer"}), "design": frozenset({"designer"}),
                                            "review-design": frozenset({"design-reviewer"}), "review-arch": frozenset({"arch-reviewer"}), "code": frozenset({"engineer"}),
                                            "build-test": frozenset({"engineer"}), "review-code": frozenset({"code-reviewer"}), "test": frozenset({"tester"}),
                                            "review-test": frozenset({"test-reviewer"}), "build-release": frozenset({"publisher"}), "publish": frozenset({"publisher"})}
ITEM_ANY                         = re.compile(r"bli-(\d+)-([a-z]+(?:-[a-z]+)*?)(?:-?\d+)?")
ITEM_STAGES: dict[str, Queue]    = {role: stage for stage in ("code", "review-code") for role in STAGE_ROLES[stage]}  # 175836: the item agents that pull, read from the one table
SEND_BACK:  dict[Queue, Queue]   = {"review-analysis": "analyse", "review-design": "design", "review-arch": "design", "review-code": "code", "build-test": "code", "build-release": "code", "test": "code", "review-test": "test", "publish": "build-release"}
# 125911, 164849: the stage each review checks, read by doers(); a review-test failure goes back to test, and a changed tree is then rebuilt and tested again
REVIEWED:   dict[Queue, Queue]   = {stage: back for stage, back in SEND_BACK.items() if stage.startswith("review-")}
RECIPIENTS: dict[Queue, str]     = {
    "analyse": "arch/coord-analysis", "review-analysis": "arch/coord-analysis",
    "design": "arch/coord-design", "review-design": "arch/coord-design", "review-arch": "arch/coord-design",
    "code": "arch/coord-code", "review-code": "arch/coord-code", "build-test": "arch/coord-code", "test": "arch/coord-code", "review-test": "arch/coord-code", "human-review": "arch/coord-code",
    "regression": "arch/coord-release", "build-release": "arch/coord-release", "publish": "arch/coord-release", "install": "arch/coord-release", "switch-over": "arch/coord-release",
}
# 060245: a repo here has its own coordinator for the stages RECIPIENTS gives to the code coordinator
REPO_COORDINATORS: dict[str, str] = {"arch": RECIPIENTS["code"], "macs": "arch/coord-macs"}
COORDINATORS: frozenset[str]     = frozenset(RECIPIENTS.values()) | frozenset(REPO_COORDINATORS.values())
STARTED:    float                = time.monotonic()  # 180426: the sweep's `total` counts from import
BY_HAND_NEXT: str                = "  (by-hand: waits, fill will not start it)"  # 113414
PIN_NOTE:   str                  = "; move the pin to its release before building, rebuild if needed"  # 113414
FILL_ON_CHANGE: bool             = False  # 050335: set by misk's host tool scripts only, since a pass in the sandbox can't read the Keychain
FILLING:    bool                 = False  # inside a fill pass: its own writes run no pass
SETTLING:   bool                 = False  # inside a write's deliver and catch_up: their writes run no pass, the outer write's hook covers them
HELD: dict[Path, object]         = {}
HELD_SINCE: dict[Path, float]    = {}
ADVANCING: bool                  = False  # 150221: inside advance's close of an item at switch-over done: its retire lines that need a person are kept
DEFERRED: list[tuple["Queues", object, object, bool, bool]] = []  # 144956: retirements a move asked for under the lock, run once it is released
HELD_WALL:  dict[Path, float]    = {}
SIZES:      tuple[str, ...]      = ("small", "full")
BUILDS:     tuple[str, ...]      = ("none", "full")
NO_BUILD_SKIPS: dict[Queue, Queue] = {"review-code": "test", "regression": "publish"}
NO_BUILD_BACK:  dict[Queue, Queue] = {after: before for before, after in NO_BUILD_SKIPS.items()}
NO_BUILD_SEND_BACK: dict[Queue, Queue] = {"review-test": "test", "publish": "test"}
SEVERAL:    str                  = "several repos"
REPO_COLORS: dict[str, str]      = {
    "arch": "#64d2ff", "miha": "#bf5af2", "micl": "#e5a3ff", "milo": "#7d7aff", "mitp": "#66d4cf", "mito": "#a3e635",
    "nmcp": "#c9b48f", "mipy": "#fff176", "mics": "#e9b872", "scki": "#2fb8a8", "macs": "#ff375f", "maha": "#5e5ce6",
    "navi": "#8fbcbb", "isos": "#ffd60a", "mama": "#ac8e68", "misk": "#f472b6", "logo": "#94a3b8",
}
NEEDS:      str                  = "needs-human"
BUILD_CHART_FILE: str            = "build-queue.svg"
PNG_WIDTH: int                   = 2000
PNG_TIMEOUT: int                 = 30
RENDER_PNG: bool                 = True
HEAT_UNREAD: int                 = -1  # default for `heat`: read it from the Mac when drawing (None means it could not be read)
PRIORITY_LINE                    = re.compile(r"^priorities:\s*\[(.*)\]", re.MULTILINE)


class QueueError(Exception): ...


def full_id(value: str, what: str) -> str:
    # 182504: tested and release-check compare ids as exact strings, so a short or odd id never matches; refuse it where it is typed
    if not re.fullmatch(r"[0-9a-fA-F]{40}", value):
        raise QueueError(f"{what} {value!r} is not a full id: give the full 40-character id; the tree is git rev-parse <commit>^{{tree}}")
    return value.lower()


class Refused(QueueError):
    """
    012720, 145821: a refusal an automatic move skips instead of raising
    """


def append_plan(path: Path, text: str) -> None:
    with backlog.item_lock(path.parent):
        _append_plan(path, text)


def _append_plan(path: Path, text: str) -> None:
    lines = path.read_text(encoding="utf-8").rstrip("\n").split("\n")
    if "## Plan" not in lines:
        lines += ["", "", "## Plan"]
    start = lines.index("## Plan")
    end   = next((i for i in range(start + 1, len(lines)) if lines[i].startswith("## ")), len(lines))
    while end > start + 1 and lines[end - 1] == "":
        end -= 1
    lines.insert(end, f"- {text}")
    if lines[start + 1] != "":
        lines.insert(start + 1, "")
    backlog.write_nofollow(path, "\n".join(lines) + "\n")
    backlog.touch(path)


@dataclass(frozen=True)
class Paths:
    backlog:  Path
    controls: Path
    out:      Path
    builds:   Path
    build_controls: Path | None = None

    @classmethod
    def default(cls) -> Self:
        return cls(ROOT / "product-backlog", ROOT / "queues" / "queues.toml", ROOT / "queues", CONFIG / "queues" / "builds.json", CONFIG / "queues" / "build-queue.toml")

    @property
    def moves(self) -> Path:
        return self.out / "moves.jsonl"

    @property
    def tested(self) -> Path:
        return self.out / "tested.jsonl"


def new_item(queues: "Queues", args: argparse.Namespace) -> str:
    """
    095056: files the item and prints its path; 022345: the new file is committed alone, or queued for the retire run.
    """
    path = backlog.file_with_pbl(queues.paths.backlog, "--title", args.title, "--slug", args.slug, *(["--priority", args.priority] if args.priority else []), *(["--tags", args.tags] if args.tags else []))
    who  = os.environ.get("MICA_AGENT", "unknown")
    note = queue_commit.commit([path], f"queues new {path.name[8:14]}: {args.title} (by {who})", queues.paths.out) if queue_commit else ""
    if note:
        print(note, file=sys.stderr)  # the path stays alone on stdout
    return str(path)


def main(argv: Sequence[str], worktrees: bool = False) -> int:
    args = parser().parse_args(argv)
    try:
        paths = Paths(args.backlog, args.controls, args.out, args.builds, args.build_controls)
        gate  = queue_board.Gate.at(paths.out, paths.controls) if args.command == "board" else None
        if gate and not gate.look(time.time(), queue_board.newest([paths.controls, paths.builds, *([paths.build_controls] if paths.build_controls else [])], paths.backlog), build_state.read_heat):
            return 0  # 112554: no reason to draw, so no items are loaded and nothing prints
        queues = Queues.from_paths(paths)
        match args.command:
            case "show":     print(queues.show(args.stage))
            case "next":     print(queues.entrance_ids(args.stage) if args.entrance else queues.next(args.stage, args.all))
            case "needs-human": print(queues.needs_human(args.item, args.clear))
            case "priority": print(queues.priority(args.item, args.value))
            case "pause": print(queues.pause(args.item, args.clear))
            case "wait-on": print(queues.wait_on(args.item, args.target, args.clear))
            case "move":     print(queues.move(args.item, args.stage, args.note, args.force, args.merged))
            case "note":     print(queues.note(args.item, args.text))
            case "size":     print(queues.size(args.item, args.size, args.note))
            case "build":    print(queues.build(args.item, args.build, args.note))
            case "tested":   print(queues.tested(args.item, args.commit, args.tree))
            case "release-check": print(queues.release_check(args.item, args.commit, args.tree))
            case "close":    print(queues.close(args.item, args.note, args.merged))
            case "archive-closed": print(queues.archive_closed(), end="")
            case "restore":  print(queues.restore(args.item, args.status))
            case "split":    print(queues.split(args.item, args.repos))
            case "new":      print(new_item(queues, args))
            case "drop":     print(queues.drop(args.item))
            case "entrance": print(queues.set_control(args.queue, entrance=args.value))
            case "limit":    print(queues.set_control(args.queue, limit=args.value))
            case "min-free-gib": print(queues.set_floor(args.queue, args.value))
            case "dial":     print(queues.dial(args.queue, args.value))
            case "experiment": print(queues.experiment(args.word, args))
            case "board":    print(run_board(queues, gate), end="")
            case "build-chart": print(queues.draw_build_chart(build_state.read_heat()))
            case "snapshot": print(queues.snapshot())
            case "measures": print(queues.measures(ROOT.parent))
            case "waits":    print(queues.item_work(args.item, args.repos) if args.item else queues.moves.report_waits(args.since, args.until))
            case "migrate":  print(queues.migrate(args.dry_run))
            case "start":    print(queues.start(args.item, args.note))
            case "pass":     print(queues.finish(args.item, args.note))
            case "fail":     print(queues.send_back(args.item, args.note))
            case "sweep":    print(run_sweep(queues, args.repos, worktrees), end="")
            case "stalls":   print(run_stalls(queues), end="")
            case "retire":
                queues.retire_sweep(worktrees=True)  # 123311: silent, so the host reminder wakes coord-code only on a failure; the lines are in retire-sweep.json
                if queue_commit and (line := queue_commit.commit_batch(queues.paths.backlog.parents[1], queues.paths.out, queues.paths.moves)):  # 022345: a fault with an actor only
                    print(line)
            case "claim":    print(queues.claim(args.address, args.note))
            case "push":     print(queues.push(args.item, args.note))
            case "limits":   print(queues.set_limits(args.value))
            case "batch":    print(queues.batch(args.queue, args.word))
            case "notify" | "advance" | "pull" | "active": print(queues.set_switch(args.queue, args.command, args.value))
            case "fill":     print(run_fill(queues, args.words), end="")
            case "check":    print(run_check(queues, args.repos, args.quiet), end="" if args.quiet else "\n")
        bare = args.command == "next" and args.entrance  # 134816: ids only, for a script to parse
        if args.command not in ("check", "sweep", "retire", "board", "stalls") and not bare and not (args.command == "fill" and len(args.words) < 2):
            print(footer(queues.paths.out / CHECK_FILE), end="")
        if args.command not in NO_REQUEST:
            queue_board.request(paths.out)  # 112554: every writer's last step
        if args.command in READ_ONLY and not bare and (down := loops_down(queues.paths.out)):
            print(f"the {down[0]} loop is down since {down[1]}: {BEAT_EFFECT[down[0]]}")
    except (QueueError, backlog.BacklogError, queue_board.BoardError) as error:
        print(f"queues.py: {error}", file=sys.stderr)
        return 1
    return 0


def write_atomically(path: Path, text: str) -> None:
    # each program its own temp file, so two drawing at once never move each other's away
    temp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    temp.unlink(missing_ok=True)
    backlog.write_nofollow(temp, text, exclusive=True)
    temp.replace(path)


def writer_comment() -> str:
    # 233838: two programs once drew this file; the comment says which one drew it, and from which code
    return f"<!-- drawn by {Path(__file__).name} {hashlib.sha256(Path(__file__).read_bytes()).hexdigest()[:12]} -->\n"


def render_png(svg: Path) -> None:
    """
    Render a chart beside itself as a PNG so an agent can look at it; a missing or failing image-tools leaves the SVG alone.
    """
    tool = shutil.which("image-tools")
    if not RENDER_PNG or tool is None:
        return
    temp = svg.with_name(f".{svg.stem}.{os.getpid()}.tmp.png")
    png  = svg.with_suffix(".png")
    try:
        done     = subprocess.run([tool, "convert", "--input", str(svg), "--output", str(temp), "--width", str(PNG_WIDTH)], capture_output=True, text=True, check=False, timeout=PNG_TIMEOUT)
        rendered = done.returncode == 0 and temp.exists()
    except subprocess.TimeoutExpired:
        rendered = False
    if rendered:
        temp.replace(png)
    else:
        png.unlink(missing_ok=True)
    temp.unlink(missing_ok=True)


def run_check(queues: "Queues", repos: Path, quiet: bool = False) -> str:
    """
    074752: quiet prints nothing when all is well, so a scripted reminder wakes a coordinator only when there is a line
    """
    import _queue_check as queue_check
    check = queue_check.Check.from_queues(queues, repos, ROOT.parent, INSTALLED)
    lines = [*check.lines(quiet), *check.duty_lines() * quiet]
    return "".join(f"{line}\n" for line in lines) if quiet else "\n".join(lines) or "nothing looks behind"


def run_fill(queues: "Queues", words: Sequence[str]) -> str:
    """
    074112: `fill` runs one pass (prints only a problem), `fill retry` also ends an outage that is fixed, `fill STAGE on|off` is the switch
    """
    match list(words):
        case [] | ["retry"]:
            import _queue_fill as queue_fill
            return queue_fill.Fill.from_queues(queues, retry=bool(words)).run()
        case [stage, value]:
            return f"{queues.set_switch(stage, 'fill', value)}\n"
    raise QueueError("fill takes nothing, retry, or STAGE on|off")


def run_sweep(queues: "Queues", repos: Path, worktrees: bool = False) -> str:
    """
    093539: set the stages the facts prove, settle and deliver, write check.txt and the heartbeat; the answer is only the problems not printed before; 103504: it sends no stall or agent notice and draws nothing, the `stalls` and `board` loops do
    """
    if not DRAWS:
        raise QueueError("sweep runs only in arch's scripts/queues.py, from coord-code's sweep reminder")
    import _queue_check as queue_check
    import _queue_stalls as queue_stalls
    took: dict[str, float] = {}
    lap   = time.monotonic()
    def lapped(step: str, since: float) -> float:
        # 180426: how long each step took, written to sweep.json, so a slow sweep says where its time went
        now = time.monotonic()
        took[step] = round(now - since, 1)
        return now

    due   = queue_check.Check.from_queues(queues, repos, ROOT.parent, INSTALLED).due_moves()
    due  += queue_stalls.gone_workers(queues, datetime.now().astimezone())  # 081311: a doing item whose agent is gone goes back to its todo
    lap   = lapped("facts", lap)
    try:
        done    = queues.sweep_writes(due, took).splitlines()
        skipped = []
    except QueueError as error:
        # 061451: a lost lock wait skips only these writes; the chart, check.txt and the heartbeat still follow
        done, skipped = [], [f"the sweep skipped setting stages from facts: {error}"]
    lap   = lapped("writes", lap)
    # 123311: the sweep runs sandboxed and can't archive; the host's `retire` command does, from the queues tool
    after = queues.reloaded()
    if done:
        queue_board.request(after.paths.out)  # 112554: the sweep's own writes ask the `board` loop for a draw
    lines = queue_check.Check.from_queues(after, repos, ROOT.parent, INSTALLED).lines(quiet=True)
    write_atomically(after.paths.out / CHECK_FILE, "".join(f"{line}\n" for line in lines))
    lapped("check", lap)
    disk  = disk_lines(Heartbeat.from_path(after.paths.out / SWEEP_FILE))
    took["total"] = round(time.monotonic() - STARTED, 1)
    return Heartbeat.beat(after, repos, [*lines, *skipped, *disk, *refused_worktrees(after), *(line for line in done if line.endswith(MAIL_OWED))], took)


@dataclass
class MailBudget:
    """
    103504: the time all stall and flag mails of one pass may take; a send starts only if a whole `each` is left, so none is given scraps
    """
    left: float
    each: float

    def allows(self) -> bool:
        return self.left >= self.each

    def send(self, address: str, subject: str, body: str, **kwargs: object) -> bool:
        began = time.monotonic()
        try:
            return send_mail(address, subject, body, timeout=self.each, **kwargs)  # type: ignore[arg-type]
        finally:
            self.left -= time.monotonic() - began


@dataclass(frozen=True)
class Heartbeat:
    """
    093539: sweep.json, the sweep's last run: when, how many items are ready but idle, and the problems it has printed
    """
    time:     str             = ""
    idle:     int             = 0
    oldest:   int | None      = None
    problems: tuple[str, ...] = ()
    repos:    str             = ""
    told:     str             = ""
    took:     dict[str, float] = field(default_factory=dict, compare=False)

    @classmethod
    def from_path(cls, path: Path) -> Self:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return cls()
        took = data.get("took", {})
        return cls(str(data.get("time", "")), int(data.get("idle", 0)), data.get("oldest"), tuple(data.get("problems", ())), str(data.get("repos", "")), str(data.get("told", "")), took if isinstance(took, dict) else {})

    def to_json(self) -> str:
        return json.dumps({"time": self.time, "idle": self.idle, "oldest": self.oldest, "problems": list(self.problems), "repos": self.repos, "told": self.told, "took": self.took}, indent=1, ensure_ascii=False) + "\n"

    def down_since(self, now: datetime) -> str:
        # a loop that never ran is not down: there is nothing to warn of until it is started
        if not self.time or now - (at := datetime.fromisoformat(self.time)) <= SWEEP_STALE:
            return ""
        return f"{at:%H:%M}"

    @classmethod
    def light(cls, queues: "Queues", name: str, began: float) -> None:
        # 103504: the board and stalls rows beat in their own file, keeping the file's `told`
        file = queues.paths.out / name
        now  = datetime.now().astimezone()
        file.parent.mkdir(parents=True, exist_ok=True)
        write_atomically(file, replace(cls.from_path(file), time=now.isoformat(timespec="seconds"), took={"total": round(time.monotonic() - began, 1)}).to_json())

    @classmethod
    def beat(cls, queues: "Queues", repos: Path, problems: list[str], took: dict[str, float] | None = None) -> str:
        file       = queues.paths.out / SWEEP_FILE
        before     = cls.from_path(file)
        now        = datetime.now().astimezone()
        idle, aged = queues.idle(now)
        write_atomically(file, cls(now.isoformat(timespec="seconds"), idle, aged, tuple(problems), str(repos), took=took or {}).to_json())
        seen = {problem_key(line) for line in before.problems}
        return "".join(f"{line}\n" for line in problems if problem_key(line) not in seen)


def run_board(queues: "Queues", gate: queue_board.Gate) -> str:
    """
    103504: the chart from the data and nothing else; silent unless it fails, since the loop mails on any output
    112554: the draw is recorded only once it has finished, so a killed draw is tried again
    """
    began = time.monotonic()
    wall = time.time()
    if (drawn := queues.draw(gate.level)) == NOT_DRAWN:
        return f"{drawn}\n"
    gate.drawn(wall)
    Heartbeat.light(queues, BEAT_FILES["board"], began)
    return ""


def run_stalls(queues: "Queues") -> str:
    """
    103504: send the stall and agent notices within the mail budget; the answer is only the notices still owed
    """
    if not DRAWS:
        raise QueueError("stalls runs only in arch's scripts/queues.py, from the board loop")
    began    = time.monotonic()
    settings = queues.controls
    budget   = MailBudget(settings.stall_setting("mail-budget"), settings.stall_setting("mail-timeout"))
    lines    = queues.flag_settings(budget) + queues.flag_agents(budget) + queues.flag_stalls(datetime.now().astimezone(), budget)  # 112945: settings first, so a missing key is told even when the pass then stops on it
    Heartbeat.light(queues, BEAT_FILES["stalls"], began)
    return "".join(f"{line}\n" for line in lines)


def loops_down(out: Path) -> tuple[str, str] | None:
    """
    103504: the first of the three loops whose heartbeat is stale, with the time since
    """
    now = datetime.now().astimezone()
    return next(((name, since) for name, file in BEAT_FILES.items() if (since := Heartbeat.from_path(out / file).down_since(now))), None)


def refused_worktrees(queues: "Queues") -> list[str]:
    """
    124758: the worktrees the tool would not remove, from the last retire sweep, so each stays listed between sweeps
    """
    try:
        lines = json.loads((queues.paths.out / RETIRE_FILE).read_text(encoding="utf-8"))["lines"]
    except (OSError, ValueError, KeyError, TypeError):
        return []
    return [line for line in lines if isinstance(line, str) and queue_retire.COORDINATOR in line]


def disk_lines(before: Heartbeat) -> list[str]:
    """
    124758: the warning for a low disk: listed under 30 GiB free, and kept listed until free space is back over 35 GiB, so a build's swing doesn't print it again
    """
    try:
        free = shutil.disk_usage(DISK_PATH).free / 2**30
    except OSError:
        return [DISK_UNREAD]
    listed = any(line.startswith(DISK_LOW) for line in before.problems)
    if free < DISK_WARN_GIB or (listed and free < DISK_CLEAR_GIB):
        return [f"{DISK_LOW}{free:.0f} GiB free, under the {DISK_WARN_GIB} GiB warning: run sweep-rust-caches with days 1, and tell wow/flow-lead"]
    return []


def problem_key(line: str) -> str:
    # 161442: a rising age ("for 75 minutes", "is 31 minutes old") is the same problem, so it is printed once
    return re.sub(r"\b\d+ GiB free\b", "N GiB free", re.sub(r"\b\d+ build slots\b", "N build slots", re.sub(r"\b\d+ minutes\b", "N minutes", line)))


def footer(path: Path) -> str:
    count = len(path.read_text(encoding="utf-8").splitlines()) if path.exists() else 0
    return f"{count} items look behind: queues.py check\n" if count else ""


def parser() -> argparse.ArgumentParser:
    defaults = Paths.default()
    top      = argparse.ArgumentParser(prog="queues.py", description=__doc__)
    top.add_argument("--backlog", type=Path, default=defaults.backlog)
    top.add_argument("--controls", type=Path, default=defaults.controls, help="the macrospace's queues/queues.toml")
    top.add_argument("--out", type=Path, default=defaults.out, help="where moves.jsonl, backlog-board.html, backlog-queues.svg and backlog-queues.html go")
    top.add_argument("--builds", type=Path, default=defaults.builds, help="the build queue's claims file")
    top.add_argument("--build-controls", type=Path, default=defaults.build_controls, help="the build queue's build-queue.toml")
    top.add_argument("--repos", type=Path, default=REPOS, help="the folder that holds the repos, for check and sweep")
    sub = top.add_subparsers(dest="command", required=True)
    sub.add_parser("check", help='list the items that look behind their facts or sit in the wrong column (the arch-coordinating skill, "Done" means waiting on the human); changes nothing; --quiet prints nothing when all is well').add_argument("--quiet", action="store_true")
    sub.add_parser("show", help="each queue by priority, its doing against its limit, and its entrance").add_argument("stage", nargs="?", choices=QUEUES)
    flag = sub.add_parser("next", help="the items that may start now; --all lists every ready item, as claim sees them (the stage's limit still applies); --entrance prints only the ids the stage's entrance admits, by-hand ones left out, with no limit")
    flag.add_argument("stage", choices=STAGES)
    either = flag.add_mutually_exclusive_group()
    either.add_argument("--all", action="store_true")
    either.add_argument("--entrance", action="store_true")
    flag = sub.add_parser("needs-human", help="list the items that need the human, by stage then priority; with an ID, flag it; with --clear, unflag it")
    flag.add_argument("item", nargs="?")
    flag.add_argument("--clear", action="store_true")
    flag = sub.add_parser("priority", help="set an item's priority (only on the human's word)")
    flag.add_argument("item")
    flag.add_argument("value", choices=backlog.PRIORITIES)
    flag = sub.add_parser("wait-on", help="list the items waiting on another; wait-on ID TARGET holds ID until TARGET is installed; --clear lifts one or all")
    flag.add_argument("item", nargs="?")
    flag.add_argument("target", nargs="?")
    flag.add_argument("--clear", action="store_true")
    flag = sub.add_parser("pause", help="list the paused items; with an ID, pause it; with --clear, unpause it")
    flag.add_argument("item", nargs="?")
    flag.add_argument("--clear", action="store_true")
    move = sub.add_parser("move", help="move an open item to any stage, forward, back or skipping, never past a start that would be refused")
    move.add_argument("item")
    move.add_argument("stage", help="STAGE or STAGE-STATE, such as code-doing; todo when no state is given")
    move.add_argument("--note", default="", help="a dated line for the item's Plan, added after the move")
    move.add_argument("--force", action="store_true", help="012720: a coordinator's way past the install gate, with --note saying why; logged as force")
    move.add_argument("--merged", action="append", default=[], metavar="BRANCH", help="160846: a coordinator's way past the unmerged-branch check, for a branch whose work is on main; logged with the branch tip, needs --note, deletes nothing")
    size = sub.add_parser("size", help="mark an item small (the lighter path) or full, with a note for its Plan")
    size.add_argument("item")
    size.add_argument("size", choices=SIZES)
    size.add_argument("--note", default="", help="why, for the item's Plan: the size and this text")
    build = sub.add_parser("build", help="143521: mark an item with nothing to compile none (it skips build test and build release) or full, with a note for its Plan")
    build.add_argument("item")
    build.add_argument("build", choices=BUILDS)
    build.add_argument("--note", default="", help="why, for the item's Plan")
    tested = sub.add_parser("tested", help="164849: the tester records the commit and tree whose suite passed in test")
    tested.add_argument("item")
    tested.add_argument("commit")
    tested.add_argument("tree")
    check = sub.add_parser("release-check", help="164849: build release checks that the commit it tags has the tree that passed test; another tree sends the item back to build-test-todo")
    check.add_argument("item")
    check.add_argument("commit")
    check.add_argument("tree")
    note = sub.add_parser("note", help="add a dated line to an item's Plan")
    note.add_argument("item", help="the 6-digit id, the 14-digit id or the item's path")
    note.add_argument("text")
    cut = sub.add_parser("split", help="at code, file a child per repo of an open item; the parent stays at its least advanced child's stage")
    cut.add_argument("item")
    cut.add_argument("repos", nargs="+")
    new = sub.add_parser("new", help="file an item with a free 6-digit id (095056): use it, never pbl-tools new; prints the item's path")
    new.add_argument("--title", required=True)
    new.add_argument("--slug", default="-", help="the slug, or - to derive it from the title")
    new.add_argument("--priority")
    new.add_argument("--tags", help="tags separated by spaces or commas")
    sub.add_parser("drop", help="drop an item: status dropped, stage tag off").add_argument("item")
    close = sub.add_parser("close", help="close an item: status done, stage tag off (passing switch over does it)")
    close.add_argument("item")
    close.add_argument("--note", default="", help="160846: why, with --merged")
    close.add_argument("--merged", action="append", default=[], metavar="BRANCH", help="160846: as for move")
    gate = sub.add_parser("entrance", help="open a queue for a priority and above, or close it")
    gate.add_argument("queue", choices=(*QUEUES, HEAVY))
    gate.add_argument("value", help="the lowest priority let in (immediate, top, high, medium, low, none), or ubermax (shown as closed; closed is accepted)")
    cap = sub.add_parser("limit", help="the size units allowed in doing: none, 0 or N")
    cap.add_argument("queue", choices=(*QUEUES, HEAVY))
    cap.add_argument("value", help="none, 0 or N")
    turn = sub.add_parser("dial", help="164901: turn a stage's limit, only within the bounds the human set in queues.toml [bounds.limit]; with none set it turns nothing")
    turn.add_argument("queue", choices=QUEUES)
    turn.add_argument("value", help="none, 0 or N")
    trial = sub.add_parser("experiment", help="164901: a change tried small: `start ITEM` records its check, `check [ITEM]` runs it and says kept or stepped back, `list` shows them (docs/queues/experiments.jsonl)")
    trial.add_argument("word", choices=("start", "check", "list"))
    trial.add_argument("item", nargs="?")
    trial.add_argument("--measure", help="start: released, sendbacks or wait:STAGE")
    trial.add_argument("--direction", choices=("up", "down"), help="start: the way the measure should move")
    trial.add_argument("--by", type=float, help="start: the expected move, as a fraction (0.1 is 10 percent)")
    trial.add_argument("--within", type=int, help="start: items released after which the check runs")
    trial.add_argument("--guard", action="append", default=[], help="start: a measure that must not get worse (sendbacks always)")
    floor = sub.add_parser("min-free-gib", help="the disk floor of the build queue's heavy pool: under this many GiB free, no slot is granted (124758): a number or none")
    floor.add_argument("queue")
    floor.add_argument("value", help="a number of GiB, or none")
    mode = sub.add_parser("limits", help="on: each stage's limit on items in doing holds as well as the thresholds, so an item needs both to start; off (the default): the thresholds hold and the limits are ignored")
    mode.add_argument("value", choices=("on", "off"))
    sub.add_parser("build-chart", help="redraw the build queue chart alone, build-queue.svg")
    sub.add_parser("board", help="103504: write the JSON snapshot and redraw the board and the chart from it, nothing else; prints nothing unless it fails; the board loop row runs it")
    sub.add_parser("measures", help="released per hour, latency, spread, send-backs and the human's questions per release, by week; the weeks before moves.jsonl come from the item files' git history (124403)")
    sub.add_parser("snapshot", help="write the JSON snapshot and redraw, then print a short summary of it: what the human sees on the chart")
    waits = sub.add_parser("waits", help="how long items wait in each stage's todo before its doing, from moves.jsonl: median and p90, by stage")
    waits.add_argument("item", nargs="?", help="an item's 6-digit id: instead of the table, each stage's time and its real work, from the item's moves, commits and build slots (105957)")
    waits.add_argument("--since", type=datetime.fromisoformat, help="only waits that ended at or after this date-time, with its offset")
    waits.add_argument("--until", type=datetime.fromisoformat, help="only waits that ended before this date-time, with its offset")
    for word, text in ("start", "todo to doing at the item's own stage"), ("pass", "doing to done at the item's own stage"), ("fail", "doing back to the earlier todo its stage names (reviews, build test, test, build release)"):
        each = sub.add_parser(word, help=text)
        each.add_argument("item")
        each.add_argument("--note", default="", help="a dated line for the item's Plan")
    pick = sub.add_parser("claim", help="take the top item of the caller's own repo from the stage its role pulls (lead-eng: review-code, then code; bli-ID-engineer: code; bli-ID-code-reviewer: review-code; test-reviewer-N: review-test), to doing; needs pull on")
    pick.add_argument("address", help="the caller's address, CODE/NAME")
    pick.add_argument("--note", default="", help="a dated line for the item's Plan")
    push = sub.add_parser("push", help="the human's nudge: tell the item's stage owner again")
    push.add_argument("item", help="the 6-digit id, the 14-digit id or the item's path")
    push.add_argument("--note", default="", help="what the human said, for the item's Plan")
    sub.add_parser("archive-closed", help="020829: archive the docs and the backlog file of every closed or dropped item still live, and rewrite the links; once more moves nothing")
    back = sub.add_parser("restore", help="020829: reopen a wrongly closed item: its file and docs come back out of z_archive/ and its status is set to --status, before the sweep can archive it again")
    back.add_argument("item", help="the 6-digit id or the 14-digit id")
    back.add_argument("--status", required=True, help="the status to set, such as doing")
    sub.add_parser("retire", help="123311: archive the finished agents of every microspace and remove finished worktrees, at most every 10 minutes; needs the host (run it through the queues tool), and keeps the agents of items waiting on the human, paused or at switch-over")
    sub.add_parser("sweep", help="set the stages that facts prove (forward only), advance every unheld done whose stage has advance on, settle and deliver, and write check.txt and sweep.json (it sends no stall or agent notice and draws nothing: the stalls and board loops do); prints only a problem not printed before")
    sub.add_parser("stalls", help="103504: send the stall and agent notices within the [stalls] mail budget of queues.toml; prints only a notice still owed; the board-stalls loop row runs it")
    run = sub.add_parser("batch", help="a batch stage's run: start moves every item its threshold admits to doing in one write, pass moves every item in doing to done and clears run-fix")
    run.add_argument("queue", choices=STAGES)
    run.add_argument("word", choices=("start", "pass"))
    sub.add_parser("fill", help="074112: start the agent of each free place in a stage with fill on and move its item to doing (quiet unless something fails); `fill retry` also ends an outage that is fixed; `fill STAGE on|off` turns a stage's fill on or off (off when absent)").add_argument("words", nargs="*")
    for word in SWITCHES[:-1]:
        each = sub.add_parser(word, help=f"turn a stage's {word} on or off ({'on' if word == 'active' else 'off'} when absent)")
        each.add_argument("queue", choices=STAGES)
        each.add_argument("value", choices=("on", "off"))
    sub.add_parser("migrate", help="once, from the waves to the stage queues").add_argument("--dry-run", action="store_true")
    return top


def earliest(stages: Sequence[tuple[Queue, str]]) -> tuple[Queue, str] | None:
    return min(stages, key=lambda stage: (STAGES.index(stage[0]), STATES.index(stage[1])), default=None)


def threshold(word: str) -> str:
    return UBERMAX if word == "closed" else word


def rank(priority: Priority) -> int:
    return PRIORITIES.index(priority) if priority in PRIORITIES else len(PRIORITIES)


def parse_limit(value: object) -> int | None:
    match value:
        case None | "none": return None
        case int() if value >= 0: return value
        case str() if value.isdigit(): return int(value)
    raise QueueError(f"a limit is none, 0 or N, not {value}")


def item_role(name: str) -> tuple[str, str] | None:
    """
    175836: the item id and role of an item agent's name (a trailing number is dropped); None for coordinators, lead-eng, test-reviewer-N and the rest.
    """
    found = ITEM_ANY.fullmatch(name)
    return (found[1], found[2]) if found else None


def unknown_role(name: str) -> bool:
    """
    175836: true for an item agent whose role is in no stage's set (misk-publisher); it counts as no doer.
    """
    found = item_role(name)
    return found is not None and not any(found[1] in roles for roles in STAGE_ROLES.values())


def role_ok(name: str, queue: Queue) -> bool:
    """
    175836: true unless name is an item agent of a known role that does not work the stage; a role in no stage's set passes.
    """
    found = item_role(name)
    return found is None or queue not in STAGE_ROLES or found[1] in STAGE_ROLES[queue] or not any(found[1] in roles for roles in STAGE_ROLES.values())


def stage_of(tags: Sequence[Tag]) -> tuple[Queue, str] | None:
    for tag in tags:
        name, _, state = tag.rpartition("-")
        name = backlog.OLD_NAMES.get(name, name)
        if name in STAGES and state in STATES:
            return name, state
    return None


def parse_target(text: str) -> tuple[Queue, str]:
    name, _, state = text.rpartition("-")
    name = backlog.OLD_NAMES.get(name, name)
    if name in STAGES and state in STATES:
        return name, state
    if text in STAGES:
        return text, "todo"
    raise QueueError(f"unknown stage {text}: the stages are {', '.join(STAGES)}")


def sort_key(item: backlog.Item, starved: bool = False) -> tuple[int, int, str]:
    """
    The one order of every queue: highest priority first; within a priority a full item that has waited over STARVED_AFTER, then small items, then full ones; then the older (175655).
    Light items go first, so a heavy build can bundle several.
    """
    return rank(item.priority), 0 if starved and not is_small(item) else 1 if is_small(item) else 2, item.full_id


def is_paused(item: backlog.Item) -> bool:
    return backlog.PAUSE in item.tags


def waits_on(item: backlog.Item) -> tuple[str, ...]:
    # 030636: the 6-digit ids of the items this one waits on, from its waits-on-<ID> tags
    return tuple(tag.removeprefix(WAITS_ON) for tag in item.tags if tag.startswith(WAITS_ON))


def is_waiting(item: backlog.Item) -> bool:
    return bool(waits_on(item))


def is_flagged(item: backlog.Item) -> bool:
    return NEEDS in item.tags


def sole_repo(item: backlog.Item) -> str:
    repos = [tag for tag in item.tags if tag in backlog.REPOS]
    return repos[0] if len(repos) == 1 and repos[0] != "all" else ""


def is_waiting_on_felix(item: backlog.Item) -> bool:
    return is_flagged(item) and not is_paused(item)


def is_small(item: backlog.Item) -> bool:
    return backlog.SMALL in item.tags


def is_no_build(item: backlog.Item) -> bool:
    # 143521: nothing to compile, so it passes straight through build test and build release
    return backlog.NO_BUILD in item.tags


def sent_back_to(item: backlog.Item, queue: Queue) -> Queue | None:
    # SEND_BACK for this item: a no-build item never lands in a build stage, it goes to test
    return NO_BUILD_SEND_BACK[queue] if is_no_build(item) and queue in NO_BUILD_SEND_BACK else SEND_BACK.get(queue)


def is_resting(item: backlog.Item) -> bool:
    # 030636: paused or waiting on an item: held, and kept in its stage's to do
    return is_paused(item) or is_waiting(item)


def is_held(item: backlog.Item) -> bool:
    return is_flagged(item) or is_paused(item) or is_waiting(item)


def hold_reason(item: backlog.Item) -> str:
    return PAUSED if is_paused(item) else ON_FELIX


def is_crossing(item: backlog.Item) -> bool:
    return backlog.CROSSING in item.tags


def is_by_hand(item: backlog.Item) -> bool:
    return backlog.BY_HAND in item.tags


def following(item: backlog.Item, queue: Queue) -> Queue | None:
    # a small item skips review test and human review (135628, 031430); only an item analysis marked as crossing subsystems enters architecture review (164846)
    if queue == STAGES[-1]:
        return None
    if queue == "review-design" and not is_crossing(item):
        return "code"
    if is_no_build(item) and queue in NO_BUILD_SKIPS:
        return NO_BUILD_SKIPS[queue]
    return "regression" if queue == "test" and is_small(item) else STAGES[STAGES.index(queue) + 1]


def preceding(item: backlog.Item, queue: Queue) -> Queue:
    # mirrors following(): the stage an item came from, so a held one never lands in a stage it skips
    index = STAGES.index(queue)
    if not index:
        return STAGES[1]
    if queue == "code" and not is_crossing(item):
        return "review-design"
    if is_no_build(item) and queue in NO_BUILD_BACK:
        return NO_BUILD_BACK[queue]
    return "test" if queue == "regression" and is_small(item) else STAGES[index - 1]


def landing(item: backlog.Item, queue: Queue | None, off: frozenset[Queue]) -> Queue | None:
    while queue in off:
        queue = following(item, queue)
    return queue


def column_breach(item: backlog.Item, below: bool = False, off: frozenset[Queue] = frozenset(), parent: bool = False) -> tuple[str, str] | None:
    # The human, 2026-12-06 18:29: a to do holds only items an agent can start (below the gate aside), and a done only items waiting on the human;
    # 18:24: an item already understood skips analysis, so a held one at analyse goes to review-analysis done
    # 18:46: nor does a doing hold a held item: one waiting on the human has done its stage
    # 053123 (the human, 2026-12-17 13:31): a paused item rests in its own stage's to do, never in a doing; in an off stage's doing it stays until the stage is on
    if not item.is_open or parent or not (stage := stage_of(item.tags)):
        return None
    match stage[1]:
        case "todo" if is_waiting_on_felix(item) and not below:        return HELD_TODO, f"{preceding(item, stage[0])}-done"
        case "doing" if is_resting(item) and stage[0] in off:         return None
        case "doing" if is_resting(item):                             return HELD_DOING, f"{stage[0]}-todo"
        case "doing" if is_flagged(item):                             return HELD_DOING, f"{stage[0]}-done"
        case "done" if not is_held(item) and (target := landing(item, following(item, stage[0]), off)): return FREE_DONE, f"{target}-todo"
        case _:                                                        return None


def toml_value(value: object) -> str:
    match value:
        case bool(): return "true" if value else "false"
        case int():  return str(value)
    return json.dumps(value)


BUNDLE_MINIMUMS: dict[str, int] = {"bundle": 1, "bundle-wait": 0}  # 011247: the lowest each bundle setting may be


@dataclass(frozen=True)
class Control:
    open_for: str            = "none"
    limit:    int | None     = None
    extra:    dict[str, object] = field(default_factory=dict)
    limited:  bool           = False

    def admits(self, priority: Priority) -> bool:
        return self.open_for != UBERMAX and rank(priority) <= rank(self.open_for)

    @property
    def cap(self) -> int | None:
        # 164844: the limit on items in progress holds only with limits on; 115809: the threshold holds either way
        return self.limit if self.limited else None

    @property
    def notify(self) -> bool:
        return self.extra.get("notify") is True

    @property
    def advance(self) -> bool:
        return self.extra.get("advance") is True

    @property
    def batch(self) -> bool:
        return self.extra.get("batch") is True

    @property
    def bundle(self) -> int:
        return self.whole("bundle")

    @property
    def bundle_wait(self) -> int:
        return self.whole("bundle-wait")

    def whole(self, key: str) -> int:
        value = self.extra.get(key)
        return value if type(value) is int and value >= BUNDLE_MINIMUMS[key] else BUNDLE_MINIMUMS[key]

    @property
    def pull(self) -> bool:
        return self.extra.get("pull") is True

    @property
    def fill(self) -> bool:
        return self.extra.get("fill") is True

    @property
    def active(self) -> bool:
        return self.extra.get("active") is not False

    @property
    def gate(self) -> str | None:
        match self.open_for:
            case "none":      return None
            case "ubermax":   return "closed"
            case "immediate": return "open for immediate only"
            case _:           return f"open for {self.open_for} and above"

    @property
    def short_gate(self) -> str | None:
        match self.open_for:
            case "none":                  return None
            case "ubermax":               return "closed"
            case "immediate":             return self.open_for
            case _:                       return f"{self.open_for} +"

    @property
    def limit_words(self) -> str:
        # 164844: a limit set while limits are off is shown as ignored, since it does not hold
        return "no limit" if self.limit is None else f"limit {self.limit}" + " (limits off)" * (not self.limited)

    @property
    def board_note(self) -> str:
        return f"{self.gate or FULLY_OPEN} · {self.limit_words}"

    def describe(self) -> str:
        return f"{self.limit_words} · {self.gate or FULLY_OPEN}"

    def to_toml(self, name: Queue) -> str:
        pairs = {"open-for": self.open_for, "limit": "none" if self.limit is None else self.limit, **self.extra}
        return f"[{name}]\n" + "".join(f"{key} = {toml_value(value)}\n" for key, value in pairs.items())


@dataclass(frozen=True)
class Controls:
    queues: dict[Queue, Control]
    pool:   Control | None = None
    limits: bool           = False
    bounds: dict[Queue, tuple[int, int]] = field(default_factory=dict)
    stalls: dict[str, float] = field(default_factory=dict)
    path:   str            = field(default="queues.toml", compare=False)
    other:  dict[str, dict[str, object]] = field(default_factory=dict, compare=False)  # 112945: every top-level section this class doesn't know ([fill], later ones) survives a write

    def minutes(self, queue: Queue, key: str) -> int:
        """
        112945: a stage's `act-after` or `tell-after`, whole minutes; no default in code: a missing or bad one is an error naming the section, key and file.
        """
        value = self.queues[queue].extra.get(key) if queue in self.queues else None
        if type(value) is not int or value <= 0:
            raise QueueError(f"{self.path} [{queue}] {key}: {'missing' if value is None else f'{value!r} is not whole minutes above zero'}; set whole minutes")
        return value

    def act_after(self, queue: Queue) -> int:
        return self.minutes(queue, "act-after")

    def tell_after(self, queue: Queue) -> int:
        return self.minutes(queue, "tell-after")

    def act_per_pass(self) -> int:
        value = self.other.get(FILL_SECTION, {}).get("act-per-pass")
        if type(value) is not int or value <= 0:
            raise QueueError(f"{self.path} [{FILL_SECTION}] act-per-pass: {'missing' if value is None else f'{value!r} is not a whole number above zero'}; set a whole number")
        return value

    def missing_settings(self) -> list[tuple[str, str]]:
        """
        112945: (key, message) for each setting fill needs that queues.toml lacks or has wrong, in the file's order: what the stalls pass reports.
        """
        found: list[tuple[str, str]] = []
        checks = [(f"[{queue}] {key}", lambda q=queue, k=key: self.minutes(q, k)) for queue in QUEUES for key in SPAN_KEYS]
        for name, check in [*checks, (f"[{FILL_SECTION}] act-per-pass", self.act_per_pass)]:
            try:
                check()
            except QueueError as error:
                found.append((name, str(error)))
        return found

    def stall_setting(self, key: str) -> float:
        # 103504: no default in code: a missing or bad setting stops the sweep, naming the key and the file
        value = self.stalls.get(key)
        if type(value) not in (int, float) or value <= 0:
            raise QueueError(f"{self.path}: [{STALLS_SECTION}] {key} is a number of seconds above zero, not {value!r}")
        return value

    @classmethod
    def from_path(cls, path: Path) -> Self:
        data     = cls._read(path)
        if old := next((name for name, each in data.items() if "entrance" in each), None):
            raise QueueError(f"{path}: [{old}] says entrance; it is open-for now (a priority, or closed)")
        sections = {name: data.get(name, SECTION_DEFAULTS.get(name, {})) for name in QUEUES}
        for name, each in sections.items():
            for key, lowest in BUNDLE_MINIMUMS.items():
                if key in each and not (type(each[key]) is int and each[key] >= lowest):
                    raise QueueError(f"{path}: [{name}] {key} is a whole number of at least {lowest}, not {each[key]!r}")
        limits   = data.get(LIMITS, {}).get("on") is True
        bounds   = cls._bounds(data.get(BOUNDS, {}))
        return cls({
            name: Control(threshold(str(each.get("open-for", "none"))), parse_limit(each.get("limit")), {key: value for key, value in each.items() if key not in ("open-for", "limit")}, limits)
            for name, each in sections.items()
        }, cls._pool(data.get(HEAVY)), limits, bounds, dict(data.get(STALLS_SECTION, {})), str(path), {name: dict(each) for name, each in data.items() if name not in (*QUEUES, HEAVY, LIMITS, BOUNDS, STALLS_SECTION) and isinstance(each, dict)})

    @staticmethod
    def _bounds(section: dict[str, object]) -> dict[Queue, tuple[int, int]]:
        # 164901: the human's bounds on the dials the tool may turn; a stage with none can't be turned
        found: dict[Queue, tuple[int, int]] = {}
        limits = section.get("limit") or {}
        if not isinstance(limits, dict):
            raise QueueError(f"[{BOUNDS}.limit] is a table of stage = [lowest, highest] lines, not {limits}")
        for queue, pair in limits.items():
            if queue not in QUEUES or not (isinstance(pair, list) and len(pair) == 2 and all(isinstance(each, int) and not isinstance(each, bool) for each in pair) and 0 <= pair[0] <= pair[1]):
                raise QueueError(f"[{BOUNDS}.limit] {queue} is [lowest, highest] limit for a stage, not {pair}")
            found[queue] = (pair[0], pair[1])
        return found

    @staticmethod
    def _pool(each: dict[str, object] | None) -> Control | None:
        if each is None:
            return None
        return Control(threshold(str(each.get("open-for", "none"))), parse_limit(each.get("limit", build_state.DEFAULT_LIMIT)), {key: value for key, value in each.items() if key not in ("open-for", "limit")})

    @staticmethod
    def _read(path: Path) -> dict[str, dict[str, object]]:
        return tomllib.loads(path.read_text(encoding="utf-8")) if path.exists() else {}

    def to_path(self, path: Path) -> None:
        pool = [self.pool.to_toml(HEAVY)] if self.pool else []
        mode = [f"[{LIMITS}]\non = true\n"] if self.limits else []
        held = [f"[{BOUNDS}.limit]\n" + "".join(f"{queue} = [{low}, {high}]\n" for queue, (low, high) in self.bounds.items())] if self.bounds else []
        kept = [f"[{STALLS_SECTION}]\n" + "".join(f"{key} = {value}\n" for key, value in self.stalls.items())] if self.stalls else []  # 103504: the sweep's settings survive a rewrite
        more = [f"[{name}]\n" + "".join(f"{key} = {toml_value(value)}\n" for key, value in each.items()) for name, each in self.other.items()]  # 112945: every section not known survives
        backlog.write_nofollow(path, "\n".join([*(control.to_toml(name) for name, control in self.queues.items()), *pool, *mode, *held, *kept, *more]))

    def changed(self, queue: Queue, open_for: str | None, limit: str | None) -> Self:
        now = self.queues[queue]
        if open_for is not None and threshold(open_for) not in (UBERMAX, *PRIORITIES):
            raise QueueError(f"a queue's threshold is ubermax (closed) or one of {', '.join(PRIORITIES)}, not {open_for}")
        new = Control(now.open_for if open_for is None else threshold(open_for), now.limit if limit is None else parse_limit(limit), now.extra, now.limited)
        return replace(self, queues={**self.queues, queue: new})


@dataclass(frozen=True)
class Move:
    time:   str
    item:   str
    source: str
    target: str
    who:    str
    by:     str = ""
    reason: str = ""

    @classmethod
    def from_json(cls, line: str) -> Self:
        data = json.loads(line)
        return cls(data["time"], data["item"], data["from"], data["to"], data["who"], data.get("by", ""), data.get("reason", ""))

    def to_json(self) -> str:
        return json.dumps({"time": self.time, "item": self.item, "from": self.source, "to": self.target, "who": self.who, "by": self.by, **({"reason": self.reason} if self.reason else {})})

    @property
    def is_back(self) -> bool:
        before, after = (stage_of([tag]) for tag in (self.source, self.target))
        return before is not None and after is not None and STAGES.index(after[0]) < STAGES.index(before[0])

    @property
    def stays(self) -> bool:
        # a push logs a move to the item's own state: it owes a new notice, but it is no arrival and no work
        return self.source == self.target


@dataclass(frozen=True)
class Moves:
    path:   Path
    parsed: dict[str, object] = field(default_factory=dict, compare=False, repr=False)

    def read(self) -> list[Move]:
        return list(self._parse()[0])

    def _parse(self) -> tuple[list[Move], dict[str, list[Move]]]:
        # every item's card asks about its moves, so parse the log once per change of the file (111341)
        if not self.path.exists():
            return [], {}
        stat = self.path.stat()
        key  = (stat.st_mtime_ns, stat.st_size)
        if self.parsed.get("key") != key:
            moves: list[Move] = [Move.from_json(line) for line in self.path.read_text(encoding="utf-8").splitlines() if line]
            index: dict[str, list[Move]] = {}
            for move in moves:
                index.setdefault(move.item, []).append(move)
            self.parsed.update(key=key, moves=moves, index=index)
        return self.parsed["moves"], self.parsed["index"]  # type: ignore[return-value]

    def of(self, item: str) -> list[Move]:
        return list(self._parse()[1].get(item, []))

    def append(self, move: Move) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        backlog.write_nofollow(self.path, move.to_json() + "\n", append=True)

    def entered_doing(self, item: str, queue: str) -> bool:
        # 145821: an item that ran a stage once, then bounced back, is not held at it again
        return any(move.target == f"{queue}-doing" for move in self.of(item))

    def arrived(self, item: backlog.Item, queue: str, state: str = "todo") -> datetime:
        # when the item last arrived at this stage and state, else when its file last changed
        return max((datetime.fromisoformat(move.time) for move in self.of(item.full_id) if move.target == f"{queue}-{state}" and not move.stays), default=datetime.fromtimestamp(item.path.stat().st_mtime).astimezone())

    def starved(self, item: backlog.Item, queue: str, now: datetime) -> bool:
        # 175655: a full item that has waited over a day at a stage's todo goes ahead of small ones
        return now - self.arrived(item, queue) > STARVED_AFTER

    def backs(self, item: str) -> list[Move]:
        return [move for move in self.of(item) if move.is_back]

    def waits(self, since: datetime | None = None, until: datetime | None = None) -> dict[str, list[float]]:
        # a wait runs from an item's latest arrival at a stage's todo to its next move to that stage's doing
        waits: dict[str, list[float]] = {}
        for item, moves in self._parse()[1].items():
            arrived: dict[str, datetime] = {}
            for move in (each for each in moves if not each.stays):
                at = datetime.fromisoformat(move.time)
                if (stage := stage_of([move.target])) is not None and move.target.endswith("-todo"):
                    arrived[stage[0]] = at
                elif stage is not None and move.target.endswith("-doing") and stage_of([move.source]) == (stage[0], "todo") and stage[0] in arrived:
                    began = arrived.pop(stage[0])
                    if (since is None or at >= since) and (until is None or at < until):
                        waits.setdefault(stage[0], []).append((at - began).total_seconds())
        return waits

    def report_waits(self, since: datetime | None = None, until: datetime | None = None) -> str:
        lines = [f"{'stage':<16}{'waits':>6}{'median':>10}{'p90':>10}"]
        for queue, seconds in sorted(self.waits(since, until).items(), key=lambda pair: STAGES.index(pair[0])):
            ordered = sorted(seconds)
            median  = ordered[len(ordered) // 2] if len(ordered) % 2 else sum(ordered[len(ordered) // 2 - 1:len(ordered) // 2 + 1]) / 2
            p90     = ordered[min(len(ordered) - 1, math.ceil(0.9 * len(ordered)) - 1)]
            lines.append(f"{queue:<16}{len(ordered):>6}{median / 60:>8.1f} m{p90 / 60:>8.1f} m")
        return "\n".join(lines) if len(lines) > 1 else "no waits in that period"

    def closed_at(self) -> dict[str, datetime]:
        return {move.item: datetime.fromisoformat(move.time) for move in self.read() if move.target == "closed"}


@dataclass(frozen=True)
class Notice:
    item:  str
    at:    str
    moved: str
    sent:  str | None = None
    to:    str        = ""
    told:  str | None = None

    @classmethod
    def from_json(cls, line: str) -> Self:
        data = json.loads(line)
        return cls(data["item"], data["at"], data["moved"], data.get("sent"), data.get("to", ""), data.get("told"))

    def to_json(self) -> str:
        return json.dumps({"item": self.item, "at": self.at, "moved": self.moved, "sent": self.sent, "to": self.to, "told": self.told})

    @property
    def key(self) -> tuple[str, str, str, str]:
        return self.item, self.at, self.moved, self.to


@dataclass(frozen=True)
class Notices:
    path: Path

    def read(self) -> dict[tuple[str, str, str, str], Notice]:
        lines = self.path.read_text(encoding="utf-8").splitlines() if self.path.exists() else []
        return {notice.key: notice for line in lines if line for notice in [Notice.from_json(line)]}

    def owed(self) -> list[Notice]:
        return [notice for notice in self.read().values() if notice.sent is None]

    def write(self, notice: Notice) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        backlog.write_nofollow(self.path, notice.to_json() + "\n", append=True)


@dataclass(frozen=True)
class Lock:
    path: Path
    by:   str = ""

    def __enter__(self) -> Self:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        handle   = self.path.open("a", encoding="utf-8")
        started  = time.monotonic()
        deadline = started + LOCK_WAIT
        while True:
            try:
                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
                self._log_wait(time.monotonic() - started, "got")
                self._write_holder(handle)
                break
            except BlockingIOError:
                if time.monotonic() > deadline:
                    handle.close()
                    self._log_wait(time.monotonic() - started, "failed", holder=self._read_holder())
                    raise QueueError(f"another move holds {self.path} (waited {LOCK_WAIT:.0f} s): try again") from None
                time.sleep(0.02)
        HELD[self.path] = handle
        HELD_SINCE[self.path] = time.monotonic()
        HELD_WALL[self.path]  = time.time()
        return self

    @property
    def holder(self) -> str:
        return f"pid={os.getpid()} by={self.by or ' '.join(sys.argv[1:3])}"

    def _write_holder(self, handle: object) -> None:
        # 061451: the lock is the flock; this line only says who holds it, for the log of a failed wait
        try:
            handle.truncate(0)  # type: ignore[attr-defined]
            handle.write(f"{self.holder} since={datetime.now().astimezone().isoformat(timespec='seconds')}\n")  # type: ignore[attr-defined]
            handle.flush()  # type: ignore[attr-defined]
        except OSError:
            pass

    def _read_holder(self) -> str:
        try:
            return self.path.read_text(encoding="utf-8").strip()
        except OSError:
            return ""

    def _log_line(self, line: str) -> None:
        try:
            with (self.path.parent / WAITS_FILE).open("a", encoding="utf-8") as log:
                log.write(f"{datetime.now().astimezone().isoformat(timespec='seconds')} {line}\n")
        except OSError:
            pass

    def _log_wait(self, waited: float, outcome: str, holder: str = "") -> None:
        """
        095128: one line per wait over WAIT_LOGGED (and every failure), so the lock's real waits can be counted.
        """
        if waited < WAIT_LOGGED and outcome == "got":
            return
        self._log_line(f"{outcome} {waited:.2f}s pid={os.getpid()} {self.path.name}" + (f" holder={holder}" if holder else ""))

    def __exit__(self, *exc: object) -> None:
        held   = time.monotonic() - HELD_SINCE.pop(self.path, time.monotonic())
        wall   = time.time() - HELD_WALL.pop(self.path, time.time())  # 015502: a gap between the two is a Mac sleep
        handle = HELD.pop(self.path)
        if held > HOLD_LOGGED or wall > HOLD_LOGGED:
            self._log_line(f"held {held:.2f}s (wall {int(wall) // 60}m{int(wall) % 60:02d}s) {self.holder}")
        try:
            handle.truncate(0)  # type: ignore[attr-defined]  # 180426: a failed wait names a holder only while one holds the lock
        except OSError:
            pass
        fcntl.flock(handle, fcntl.LOCK_UN)  # type: ignore[arg-type]
        handle.close()  # type: ignore[attr-defined]


def send_mail(address: str, subject: str, body: str, low: bool = False, cc: Sequence[str] = (), timeout: float | None = None, urgent: bool = False) -> bool:
    text = f"---\nsubject: {subject}\n---\n{body}\n"
    # 102750: an installed script runs with a fixed PATH that lacks ~/.cargo/bin, so fx-macromail could not start fx-microharness to list the conversations and every notice failed
    path = os.pathsep.join([os.environ.get("PATH", ""), str(Path.home() / ".cargo" / "bin"), str(Path.home() / ".local" / "bin")])
    try:
        done = subprocess.run(["fx-macromail", "send", *(["--low"] if low else []), *(["--urgent"] if urgent else []), *(arg for each in cc for arg in ("--cc", each)), "--address", address], input=text, capture_output=True, text=True, check=False, cwd=ROOT.parent, env={**os.environ, "PATH": path}, timeout=timeout)
    except OSError as error:
        _log_mail_failure(address, subject, f"could not start fx-macromail: {error}")
        return False
    except subprocess.TimeoutExpired:
        _log_mail_failure(address, subject, f"no answer in {timeout} s")
        return False
    if done.returncode:
        _log_mail_failure(address, subject, f"exit {done.returncode}: {' '.join((done.stderr or done.stdout or '').split())[:300]}")
    return done.returncode == 0


def _log_mail_failure(address: str, subject: str, why: str) -> None:
    """
    103153: a notice that fails to send leaves the reason in one line of the log, so its cause need not be reproduced.
    """
    try:
        backlog.write_nofollow(ROOT / "queues" / MAIL_FAILURES, f"{datetime.now().astimezone().isoformat(timespec='seconds')} to {address} ({subject[:60]}): {why}\n", append=True)
    except OSError:
        pass


def locked(method: Callable[..., str]) -> Callable[..., str]:
    """
    Holds the one lock for a whole write, on a fresh read, then settles (advance, owed notices) and sends the notices once it is released.
    """
    @functools.wraps(method)
    def wrapper(self: "Queues", *args: object, **kwargs: object) -> str:
        global SETTLING
        path = self.paths.out / LOCK_FILE
        if path in HELD:
            return method(self, *args, **kwargs)
        collect = queue_commit is not None and method.__name__ in COMMIT_NOW and backlog.TOUCHED is None
        written: list[Path] = []
        glance  = None
        if collect:
            backlog.TOUCHED = []
        try:
            with Lock(path):
                fresh  = self.reloaded()
                before = signature(fresh)
                glance = glimpse(fresh, args)
                result = method(fresh, *args, **kwargs)
                if collect:
                    # the window closes before settle: what settle advances is not this command's change
                    written, backlog.TOUCHED = backlog.TOUCHED or [], None
                after  = fresh.reloaded()
                lines  = after.settle()
        except BaseException:
            DEFERRED.clear()  # 150221: a failed write retires nothing, and leaves nothing for the next write
            raise
        finally:
            if collect:
                backlog.TOUCHED = None
        if written:
            # 022345: git runs here, with no queue lock held
            lines += commit_own(self.paths.out, method.__name__, args, describe(glance, glimpse(after, args), result), written)
        while DEFERRED:
            # 144956: agents are retired here, with no queue lock held: each call may start fx-microharness
            owner, item, stage, finished, keep = DEFERRED.pop(0)
            retired = [line for line in owner._retire(item, stage, finished).split("\n") if line]
            if keep:
                queue_archive.add_problems(self.paths.out, queue_archive.problems(retired))
            lines += retired
        if queue_archive.owed(self.paths.out):
            # 020829: the archive moves run here, with no queue lock held
            lines += after.archive_pass(only_owed=True)
        nested = SETTLING
        settling = not FILLING  # a pass's worker threads share the flag: only a plain write sets it
        try:
            if settling:
                SETTLING = True
            lines += after.deliver()
            if method.__name__ not in NO_CATCH_UP:
                lines += after.catch_up()
        finally:
            if settling:
                SETTLING = nested
        if FILL_ON_CHANGE and not FILLING and not nested:
            lines += filled_after(after, before)
        return "\n".join([result, *lines]) if lines else result
    return wrapper


def glimpse(queues: "Queues", args: Sequence[object]) -> tuple[str, tuple[str, ...]] | None:
    """
    022345: the priority and tags of the item a command names, to say what the command changed.
    """
    try:
        item = queues._find(args[0]) if args and isinstance(args[0], str) else None
    except QueueError:
        return None
    return (item.priority, tuple(item.tags)) if item else None


def describe(before: tuple[str, tuple[str, ...]] | None, after: tuple[str, tuple[str, ...]] | None, result: str) -> str:
    if before and after and before[0] != after[0]:
        return f"{before[0]} → {after[0]}"
    if before and after and before[1] != after[1]:
        gone, came = [tag for tag in before[1] if tag not in after[1]], [tag for tag in after[1] if tag not in before[1]]
        return " ".join([*(f"-{tag}" for tag in gone), *(f"+{tag}" for tag in came)])
    first = result.splitlines()[0] if result else ""
    return first.split(": ", 1)[-1]


def commit_own(out: Path, name: str, args: Sequence[object], change: str, written: list[Path]) -> list[str]:
    """
    022345: a change a person asked for is committed alone, naming the command, the item, the change and who; a note says when it could not be.
    """
    if queue_commit is None:
        return []
    ident = args[0] if args and isinstance(args[0], str) else ""
    who   = os.environ.get("MICA_AGENT", "unknown")
    note  = queue_commit.commit(written, f"queues {name.replace('_', '-')} {ident}: {change} (by {who})".replace("  ", " "), out)
    return [note] if note else []


def signature(queues: "Queues") -> tuple[object, ...]:
    """
    050335: what a fill pass reads: each item's priority, tags and status, and the controls.
    """
    return (tuple((item.full_id, item.priority, tuple(item.tags), item.status) for item in queues.items), queues.controls)


def filled_after(after: "Queues", before: tuple[object, ...]) -> list[str]:
    """
    050335: one fill pass when the write changed something; a failed pass adds its line and never fails the write, which has happened.
    """
    try:
        now = after.reloaded()
        if signature(now) == before:
            return []
        import _queue_fill as queue_fill
        return queue_fill.Fill.from_queues(now).run().splitlines()
    except Exception as error:  # noqa: BLE001
        return [f"fill after the change failed: {error}"]


def redrawn(method: Callable[..., str]) -> Callable[..., str]:
    """
    124401: a write that moves items redraws the board and the chart once it is done, whoever calls it (queues.py, stage-move); a call inside another draws only once, at the outer one.
    """
    @functools.wraps(method)
    def wrapper(self: "Queues", *args: object, **kwargs: object) -> str:
        DRAWING.append(method.__name__)
        try:
            result = method(self, *args, **kwargs)
        finally:
            DRAWING.pop()
        if not DRAWING and DRAW_AFTER_MOVE:
            queue_board.request(self.paths.out)  # 112554: the board loop draws, within seconds, from the requests
        return result
    return wrapper


Claim = build_state.Claim


@dataclass(frozen=True)
class Queues:
    paths:    Paths
    items:    tuple[backlog.Item, ...]
    controls: Controls
    moves:    Moves
    cache:    backlog.ItemCache = field(default_factory=backlog.ItemCache, compare=False, repr=False)
    claimed:  tuple[Claim, ...] = field(default_factory=tuple, compare=False, repr=False)
    worked:   dict[str, bool] = field(default_factory=dict, compare=False, repr=False)  # 112945: is_container's answers, one per parent per pass
    spaces:   list[dict[str, Path]] = field(default_factory=list, compare=False, repr=False)  # 190029: one slot, the run's one microspace map, shared across reloads

    @classmethod
    def from_paths(cls, paths: Paths, cache: backlog.ItemCache | None = None, moves: Moves | None = None) -> Self:
        cache = backlog.ItemCache() if cache is None else cache
        items = backlog.Backlog.from_dir(paths.backlog, cache).items
        controls = Controls.from_path(paths.controls)
        return cls(paths, items, controls, moves or Moves(paths.moves), cache, cls._claimed(paths, controls))

    @staticmethod
    def _claimed(paths: Paths, controls: Controls) -> tuple[Claim, ...]:
        return tuple(Queues._build_state(paths, controls).claims)

    def reloaded(self) -> Self:
        return replace(type(self).from_paths(self.paths, self.cache, self.moves), worked=self.worked, spaces=self.spaces)  # 112945, 190029: asked once for a run, not at every reload

    def microspaces(self) -> dict[str, Path]:
        """
        Each microspace's mail code and root, looked up once per run (190029: each lookup takes about 1.3 s, often under queues.lock); an empty answer is kept too.
        """
        if not self.spaces:
            self.spaces.append(queue_retire.microspaces(self.paths.backlog.parents[1]))
        return self.spaces[0]

    def members(self, queue: Queue, state: str | None = None) -> list[backlog.Item]:
        found = [(item, stage_of(item.tags)) for item in self.items if item.is_open]
        now   = datetime.now().astimezone()
        return sorted((item for item, stage in found if stage and stage[0] == queue and state in (None, stage[1])), key=lambda item: sort_key(item, self.moves.starved(item, queue, now)))

    def doing(self, queue: Queue, excluding: str = "") -> Count:
        return sum(not is_held(item) and not self.is_container(item) and item.full_id != excluding for item in self.members(queue, "doing"))

    def places_taken(self, queue: Queue, excluding: str = "", started: Collection[str] = ()) -> Count:
        """
        054829: the places of a stage: its doing items, and in a heavy stage the todo items with an agent on them waiting for a slot (a claim, or fill's record that it started one).
        """
        waiting = sum(not is_held(item) and not self.is_container(item) and item.full_id != excluding and bool(self.claim_state(item) or item.full_id in started) for item in self.members(queue, "todo")) if queue in HEAVY_STAGES else 0
        return self.doing(queue, excluding) + waiting

    def arrived(self, item: backlog.Item, at: str) -> datetime | None:
        return max((datetime.fromisoformat(move.time) for move in self.moves.of(item.full_id) if move.target == at and not move.stays), default=None)

    def claim_names(self, item: backlog.Item) -> set[str]:
        parents = {tag.removeprefix(PARENT) for tag in item.tags if tag.startswith(PARENT)}
        return {item.id, item.full_id, *parents, *(each.full_id for each in self.items if each.id in parents)}

    def entered(self, item: backlog.Item) -> datetime | None:
        """
        054829: the latest entry into the item's stage from outside it (build test counts review-code-done as inside, as a claim may be made there); a send-back leaves the stage, so it resets.
        """
        stage = stage_of(item.tags)
        if not stage:
            return None
        inside = {f"{stage[0]}-{state}" for state in STATES} | ({"review-code-done"} if stage[0] == "build-test" else set())
        return max((datetime.fromisoformat(move.time) for move in self.moves.of(item.full_id) if move.target in inside and move.source not in inside and not move.stays), default=None)

    def claim_state(self, item: backlog.Item) -> str:
        """
        054829: CLAIM_GRANTED, CLAIM_WAITING or "" for the build claim of an item, made after it reached its stage as it is now (a claim kept from before a send-back counts for nothing).
        Split children claim under their parent's id, so the parent's ids count too.
        """
        names = self.claim_names(item)
        since = self.entered(item)
        found = {claim.state != "waiting" for claim in self.claimed if names & set(claim.named) and (since is None or claim.time > since.timestamp())}
        return CLAIM_GRANTED if True in found else CLAIM_WAITING if found else ""

    def below_gate(self) -> set[str]:
        return {item.full_id for queue in STAGES if self.controls.queues[queue].gate for item in self.split_at_gate(queue, self.members(queue, "todo"))[1]}

    def split_at_gate(self, queue: Queue, items: list[backlog.Item]) -> tuple[list[backlog.Item], list[backlog.Item]]:
        control = self.controls.queues[queue]
        above   = [item for item in items if control.admits(item.priority)]
        return above, [item for item in items if item not in above]

    def head(self, queue: Queue) -> str:
        todo = sum(not self.is_parent(item) for item in self.members(queue, "todo"))
        return f"{queue} · {todo} todo, {self.doing(queue)} doing / {self.controls.queues[queue].describe()}" + (" · off" if queue in self.off else "")

    def claims(self) -> list[Claim]:
        return list(self.build_state().claims)

    def build_state(self, heat: int | None = None) -> build_state.BuildState:
        return self._build_state(self.paths, self.controls, heat)

    @staticmethod
    def _build_state(paths: Paths, controls: Controls, heat: int | None = None) -> build_state.BuildState:
        pool = build_state.BuildControls.from_pool(controls.pool.open_for, controls.pool.limit, controls.pool.extra.get("enforce") is True, controls.pool.extra.get("min-free-gib"), controls.pool.extra.get("cooling") is True) if controls.pool else None
        return build_state.BuildState.from_paths(paths.builds, paths.build_controls or paths.builds.with_name("build-queue.toml"), heat, pool)

    def claim_item(self, claim: Claim) -> backlog.Item | None:
        return next((item for item in self.items if claim.item in (item.id, item.full_id)), None)

    def claim_repo(self, claim: Claim) -> str:
        found = self.claim_item(claim)
        return repo_of(found) if found else SEVERAL

    def may_start(self, item: backlog.Item, queue: Queue) -> str:
        control = self.controls.queues[queue]
        if not control.active:
            return self._off_refusal(queue)
        if control.batch and self.doing(queue, item.full_id):
            return "" if backlog.RUN_FIX in item.tags else f"a run is in doing at {queue}: nothing else starts until it ends"
        if why := self._entrance(item, queue):
            return why
        if control.cap is not None and self.places_taken(queue, item.full_id) >= control.cap:
            return f"{queue} has {self.places_taken(queue, item.full_id)} doing, at its {control.describe().split(' · ')[0]}, so {item.id} waits in todo"
        return ""

    def _entrance(self, item: backlog.Item, queue: Queue) -> str:
        # the threshold line of may_start (084707): a sent-back item faces it again (234719)
        control = self.controls.queues[queue]
        if control.admits(item.priority):
            return ""
        return f"the {queue} queue is {control.gate or FULLY_OPEN}, so {item.id} ({item.priority}) waits in todo"

    @staticmethod
    def _off_refusal(queue: Queue) -> str:
        return f"{queue} is off: nothing starts here"

    def show(self, only: Queue | None) -> str:
        lines = []
        for queue in () if only == HEAVY else (only,) if only else STAGES:
            lines.append(self.head(queue))
            lines += [f"  {state:5} {item.id} {item.priority:9} {item.title}{self._mark(item)}" for state in STATES for item in self.members(queue, state)]
            lines += ["  (empty)"] * (not self.members(queue))
        if only in (None, HEAVY):
            controls = self.build_state().controls
            lines.append(f"{HEAVY} · limit {'none' if controls.limit is None else controls.limit}, {'enforced' if controls.enforce else 'not enforced'}, entrance {controls.entrance or 'open'}")
            lines += [f"  claim {claim.item} {claim.state}" for claim in self.claims()]
        return "\n".join(lines)

    def _mark(self, item: backlog.Item) -> str:
        return "  ◆" * self.is_parent(item) + "  »" * is_small(item) + "  (waiting on the human)" * is_waiting_on_felix(item) + "  (paused)" * is_paused(item) + "".join(f"  (waiting on {target})" for target in waits_on(item))

    def _todo_candidates(self, queue: Queue) -> list[backlog.Item]:
        return [item for item in self.members(queue, "todo") if not is_held(item) and not self.is_container(item)]

    def ready(self, queue: Queue) -> list[backlog.Item]:
        return [item for item in self._todo_candidates(queue) if not self.may_start(item, queue)]

    def enterable(self, queue: Queue, with_by_hand: bool = False) -> list[backlog.Item]:
        # 134816: the one definition of "may enter this stage": queue on, entrance passing, not held or a parent; no cap, no run rule
        if queue in self.off or not self.controls.queues[queue].active:
            raise QueueError(self._off_refusal(queue))
        return [item for item in self._todo_candidates(queue) if not self._entrance(item, queue) and (with_by_hand or not is_by_hand(item))]

    def startable(self, queue: Queue) -> list[backlog.Item]:
        control = self.controls.queues[queue]
        room    = None if control.cap is None else max(control.cap - self.places_taken(queue), 0)
        return self.ready(queue) if room is None else self.ready(queue)[:room]

    def building(self, item: backlog.Item) -> bool:
        return bool(self.claim_state(item))

    def idle_ready(self, queue: Queue, with_by_hand: bool = False) -> list[backlog.Item]:
        # a held claim means someone is on the item, whatever its todo tag says; fill's started record is not read here: the gap before the agent claims is short, and fill never starts the item twice
        control = self.controls.queues[queue]
        ready   = [item for item in self.ready(queue) if not self.building(item) and (with_by_hand or not is_by_hand(item))]  # 113414: a by-hand item waits, it is not idle
        return ready if control.cap is None else ready[:max(control.cap - self.places_taken(queue), 0)]

    def entrance_ids(self, queue: Queue) -> str:
        """
        134816: bare ids that may enter the stage, in queue order, one per line; empty when none; a queue that is off raises.
        """
        return "\n".join(item.id for item in self.enterable(queue))

    def next(self, queue: Queue, every: bool = False) -> str:
        if queue in self.off:
            return self._off_refusal(queue)
        if every and queue in PULL_WORK and not self.controls.queues[queue].pull:
            return f"nothing may start in {queue}: pull is off"  # --all lists what a claim could take, and a claim needs pull on
        picked = self.ready(queue) if every else self.startable(queue)
        return "\n".join(f"{item.id} {item.priority} {item.title}{' »' * is_small(item)}{BY_HAND_NEXT * is_by_hand(item)}" for item in picked) or f"nothing may start in {queue}"

    @locked
    def priority(self, ident: str, value: str) -> str:
        """
        050335: the human's priority, set through the queue tools so the board fills at once.
        """
        if value not in backlog.PRIORITIES:
            raise QueueError(f"a priority is {', '.join(backlog.PRIORITIES)}")
        item = self._find(ident)
        if item.priority == value:
            return f"{item.id}: already {value}"
        backlog.set_with_pbl(self.paths.backlog, item, "priority", value)
        return f"{item.id}: priority {value}"

    @locked
    def pause(self, ident: str | None, clear: bool) -> str:
        if ident is None:
            held = [item for item in self.items if item.is_open and is_paused(item)]
            rows = [f"{'-'.join(stage_of(item.tags) or ('no stage',)):17} {item.id} {item.priority:9} {item.title}" for item in sorted(held, key=self._stage_order)]
            return "\n".join(rows) or "nothing is paused"
        item = self._find(ident)
        if (backlog.PAUSE in item.tags) == (not clear):
            return f"{item.id}: already {'paused' if not clear else 'clear'}" + self._rest_at_todo(item.full_id)
        backlog.change_tags(self.paths.backlog, item, add=[] if clear else [backlog.PAUSE], drop=lambda tag: clear and tag == backlog.PAUSE)
        return f"{item.id}: {'unpaused' if clear else 'paused'}" + self._rest_at_todo(item.full_id)

    @locked
    def wait_on(self, ident: str | None, target: str | None, clear: bool) -> str:
        # 030636: a tag waits-on-<ID> holds the item, like a pause, until the target is installed; the sweep clears it
        if ident is None:
            held = [item for item in self.items if item.is_open and is_waiting(item)]
            rows = [f"{'-'.join(stage_of(item.tags) or ('no stage',)):17} {item.id} {item.priority:9} {item.title} → {', '.join(waits_on(item))}" for item in sorted(held, key=self._stage_order)]
            return "\n".join(rows) or "nothing waits on another item"
        item = self._find(ident)
        if clear:
            gone = {f"{WAITS_ON}{target[-6:]}"} if target else {tag for tag in item.tags if tag.startswith(WAITS_ON)}
            if not gone & set(item.tags):
                return f"{item.id}: waits on nothing" if not target else f"{item.id}: does not wait on {target}"
            backlog.change_tags(self.paths.backlog, item, drop=lambda tag: tag in gone)
            return f"{item.id}: no longer waits"
        if target is None:
            raise QueueError("wait-on ID TARGET: name the item to wait on (or --clear)")
        if not item.is_open:
            raise QueueError(f"{item.id} is {item.status}: nothing to hold")
        if self.is_container(item):
            raise QueueError(f"{item.id} is a split parent: mark the child that waits")
        other = self._find(target)
        if other.id == item.id:
            raise QueueError(f"{item.id} cannot wait on itself")
        if self.is_released(other):
            raise QueueError(f"{other.id} is installed already: nothing to wait for")
        if self._waits_through(other, item.id, set()):
            raise QueueError(f"{other.id} waits, directly or through others, on {item.id}: that would be a cycle")
        tag = f"{WAITS_ON}{other.id}"
        if tag in item.tags:
            return f"{item.id}: already waits on {other.id}" + self._rest_at_todo(item.full_id)
        backlog.change_tags(self.paths.backlog, item, add=[tag])
        return f"{item.id}: waits on {other.id}" + self._rest_at_todo(item.full_id)

    def _waits_through(self, item: backlog.Item, ident: str, seen: set[str]) -> bool:
        if item.full_id in seen:
            return False
        seen.add(item.full_id)
        for target in waits_on(item):
            if target == ident or any(self._waits_through(each, ident, seen) for each in self.items if each.id == target):
                return True
        return False

    def is_released(self, item: backlog.Item) -> bool:
        # 030636: released means installed: closed or dropped, or at install-done or later
        stage = stage_of(item.tags)
        return not item.is_open or (stage is not None and (STAGES.index(stage[0]), STATES.index(stage[1])) >= (STAGES.index("install"), STATES.index("done")))

    def _rest_at_todo(self, ident: str) -> str:
        # 053123: a paused item never sits in a doing, so the pause and the move to the stage's to do are one step
        fresh = self.reloaded()
        item  = fresh._find(ident)
        stage = stage_of(item.tags)
        if not (is_resting(item) and item.is_open and stage and stage[1] == "doing") or fresh.is_container(item):
            return ""
        if stage[0] in fresh.off:
            return f"\n{item.id}: stage {stage[0]} is off; the sweep moves it to {stage[0]}-todo once the stage is on"
        return "\n" + fresh._move(ident, f"{stage[0]}-todo", BY_MOVE, "paused in doing" if is_paused(item) else "waiting in doing")

    @locked
    def needs_human(self, ident: str | None, clear: bool) -> str:
        if ident is None:
            return self._needing()
        item = self._find(ident)
        if (NEEDS in item.tags) == (not clear):
            return f"{item.id}: already {'flagged' if not clear else 'clear'}"
        backlog.change_tags(self.paths.backlog, item, add=[] if clear else [NEEDS], drop=lambda tag: clear and tag == NEEDS)
        return f"{item.id}: {'cleared' if clear else 'needs the human'}"

    def _needing(self) -> str:
        held  = [item for item in self.items if item.is_open and is_waiting_on_felix(item)]
        rows  = [f"{'-'.join(stage_of(item.tags) or ('no stage',)):17} {item.id} {item.priority:9} {item.title}" for item in sorted(held, key=self._stage_order)]
        return "\n".join(rows) or "nothing is waiting on the human"

    @staticmethod
    def _stage_order(item: backlog.Item) -> tuple[int, int, int, str]:
        stage = stage_of(item.tags)
        return (STAGES.index(stage[0]) if stage else len(STAGES), *sort_key(item))

    @redrawn
    @locked
    def move(self, ident: str, target: str, note: str = "", force: bool = False, merged: list[str] | None = None) -> str:
        if force and not note:
            raise QueueError("--force needs a --note saying why")
        return self._moved(ident, target, note, BY_FORCE if force else BY_MOVE, merged)

    def _merged_override(self, ident: str, note: str, names: list[str] | None) -> tuple[dict[str, str], str]:
        """
        160846: the tips --merged names, and the reason that logs them; none when no branch is named
        """
        if not names:
            return {}, ""
        if not note:
            raise QueueError("--merged needs a --note saying why")
        import _queue_check as queue_check
        try:
            tips = queue_check.merged_tips(self._find_open(ident), REPOS, names)
        except ValueError as error:
            raise QueueError(str(error)) from error
        return tips, "; ".join(f"merged {name}@{tip}" for name, tip in tips.items()) + f": {note}"

    def _moved(self, ident: str, target: str, note: str, by: str, merged: list[str] | None = None, bounce: bool = False) -> str:
        tips, reason = self._merged_override(ident, note, merged)
        if target == LIVE and (why := self.branch_refusal(self._find_open(ident), tips)):
            raise Refused(why)  # the close below would refuse after the move, leaving the item open at switch-over
        old  = stage_of(self._find_open(ident).tags)
        done = self._move(ident, target, by, reason or (note if by in (BY_FORCE, BY_FILL) else ""), tips)  # 112945: a fill move's reason is logged too, so a count never reads the Plan
        if by in SENDS_BACK and not bounce and old and (new := stage_of((item := self.reloaded()._find(ident)).tags)) and STAGES.index(new[0]) < STAGES.index(old[0]):
            self._mark_sent_back(item, f"{new[0]}-{new[1]}")
        done = f"{done}\n{self.note(ident, f'forced: {note}' if by == BY_FORCE else note)}" if note else done
        # 124409: an item closes when it goes live; 114629: only while advance on switch-over is on, else it waits there
        return f"{done}\n{self.reloaded().close(ident, note, merged)}" if target == LIVE and self.controls.queues["switch-over"].advance else done

    @redrawn
    @locked
    def start(self, ident: str, note: str = "", by: str = BY_STAGE_MOVE) -> str:
        queue = self._at(ident, "todo", "start")
        if queue in HEAVY_STAGES and self.claim_state(self._find(ident)) != CLAIM_GRANTED:
            raise QueueError(f"{self._find(ident).id} has no granted build claim at {queue}: claim a slot, and start when it is granted (go)")
        return self._moved(ident, f"{queue}-doing", note, by)

    @redrawn
    @locked
    def finish(self, ident: str, note: str = "", by: str = BY_STAGE_MOVE) -> str:
        queue = self._at(ident, "doing", "pass")
        return self._moved(ident, f"{queue}-done", note, by)

    @redrawn
    @locked
    def batch(self, queue: Queue, word: str, note: str = "") -> str:
        # 054812: a batch stage runs its items as one: start takes every item the threshold admits, pass ends the run
        if not self.controls.queues[queue].batch:
            raise QueueError(f"{queue} is not a batch stage")
        if word == "pass":
            return self._batch_pass(queue)
        if self.doing(queue):
            raise QueueError(f"a run is in doing at {queue}: pass it first")
        ready, held = self.ready(queue), []
        if queue == "install":
            # 142613: the gate is not part of ready, so drop a refused item first, never half way through the run
            refused = {item.full_id: self.install_refusal(item) for item in ready}
            held    = [f"{item.id} stays in install-todo: {refused[item.full_id]}" for item in ready if refused[item.full_id]]
            ready   = [item for item in ready if not refused[item.full_id]]
        moved = self._batch_moved([item.full_id for item in ready], f"{queue}-doing", "nothing to start", note=note)
        return "\n".join([moved, *held]) if held else moved

    def _batch_pass(self, queue: Queue) -> str:
        done = [item.full_id for item in self.members(queue, "doing") if not self.is_container(item)]
        return self._batch_moved(done, f"{queue}-done", "nothing in doing", clear=True)

    def _batch_moved(self, idents: list[str], target: str, empty: str, clear: bool = False, note: str = "") -> str:
        lines: list[str] = []
        for ident in idents:
            lines += self.reloaded()._move(ident, target, BY_BATCH).splitlines()
            if note:
                lines.append(self.reloaded().note(ident, note))
            if clear and backlog.RUN_FIX in (item := self.reloaded()._find(ident)).tags:
                backlog.change_tags(self.paths.backlog, item, drop=lambda tag: tag == backlog.RUN_FIX)
        return "\n".join(lines) or empty

    @redrawn
    @locked
    def send_back(self, ident: str, note: str = "", by: str = BY_STAGE_MOVE) -> str:
        queue = self._at(ident, "doing", "fail")
        if queue not in SEND_BACK:
            raise QueueError(f"{self._find(ident).id} is at {queue}, which has nothing to send back to: use pass")
        return self._moved(ident, f"{sent_back_to(self._find(ident), queue)}-todo", note, by)  # _move walks on past an off stage

    def _at(self, ident: str, state: str, word: str) -> Queue:
        item  = self._find(ident)
        stage = stage_of(item.tags)
        if stage is None or stage[1] != state:
            raise QueueError(f"{item.id} is at {'-'.join(stage) if stage else 'no stage'}, not at a {state}: {word} needs it there")
        return stage[0]

    @locked
    def sweep_writes(self, due: Sequence[tuple[str, str, str, str]], took: dict[str, float] | None = None) -> str:
        # 061451: one wait and one settle for the sweep's writes; the inner calls see the lock held and skip their own
        # 015502: each step's time goes into `took`
        took  = {} if took is None else took
        lines = []
        for name, step in (("apply_facts", lambda: self.apply_facts(due)), ("pass_over_off", self.pass_over_off), ("clear_waits", self.clear_waits), ("rest_held", self.rest_held)):
            since = time.monotonic()
            lines.append(step())
            took[name] = round(time.monotonic() - since, 1)
        return "\n".join(filter(None, lines))

    @locked
    def apply_facts(self, due: Sequence[tuple[str, str, str, str]], by: str = BY_SWEEP) -> str:
        # the facts were read outside the lock, so each move is made only if the item is still where they found it, and only as far as its stage admits
        lines: list[str] = []
        for ident, source, target, fact in due:
            fresh = self.reloaded()
            item  = fresh._find(ident)
            queue, state = parse_target(target)
            if "-".join(stage_of(item.tags) or ()) != source or is_held(item) or not fresh.controls.queues[queue].active or (state == "doing" and fresh.may_start(item, queue)):
                continue
            lines.append(fresh._moved(ident, target, f"{by}: {fact}", by))
        return "\n".join(lines)

    def catch_up(self) -> list[str]:
        # 093539: with the sweep loop down, a write sets the stages the facts prove itself, and tells coord-code once per outage
        import _queue_check as queue_check
        lines: list[str] = []
        now = datetime.now().astimezone()
        for name, beat_file in BEAT_FILES.items():
            file = self.paths.out / beat_file
            beat = Heartbeat.from_path(file)
            if not (since := beat.down_since(now)):
                continue
            if name == "sweep":
                try:
                    lines += filter(None, self.apply_facts(queue_check.Check.from_queues(self.reloaded(), Path(beat.repos or REPOS), ROOT.parent, INSTALLED).due_moves()).splitlines())
                except QueueError as error:
                    lines.append(f"the move went through; setting stages from facts is still owed ({error})")
            try:
                lines.append(self._tell_down(file, since, name))
            except QueueError as error:
                lines.append(f"the move went through; telling {LOOP_TOLD} the {name} loop is down is still owed ({error})")
        return lines

    @redrawn
    @locked
    def push(self, ident: str, note: str = "") -> str:
        # 093539: a move to the item's own state gives its notice a new key, so settle owes its owner a new mail
        item  = self._find(ident)
        stage = stage_of(item.tags) if item.is_open else None
        if stage is None:
            raise QueueError(f"{item.id} is closed or at no stage: push needs it in a stage")
        if is_held(item):
            raise QueueError(f"{item.id} is held ({', '.join(([ON_FELIX] if is_flagged(item) else []) + ([PAUSED] if is_paused(item) else []) + [f'waiting on {target}' for target in waits_on(item)])}): clear the hold, then push")
        at = "-".join(stage)
        self._log(item, at, at, BY_PUSH)
        why  = self.may_start(item, stage[0]) if stage[1] == "todo" else ""
        done = f"{item.id}: pushed at {at}" + (f"; it can't start yet: {why}" if why else "")
        return f"{done}\n{self.note(ident, f'pushed: {note}')}" if note else done

    def _tell_down(self, file: Path, since: str, name: str = "sweep") -> str:
        down = f"the {name} loop is down since {since}"
        with Lock(self.paths.out / LOCK_FILE):
            beat = Heartbeat.from_path(file)
            if beat.told == beat.time:
                return down
            write_atomically(file, replace(beat, told=beat.time).to_json())
        body = f"Its heartbeat, docs/queues/{file.name}, is from {since}: {BEAT_EFFECT[name]}.\n\nThe loop row `board-{name}` in .microspace/services.toml runs it; the command is in {LOOP_LINE}"
        if send_mail(LOOP_TOLD, down, body):
            return f"{down}: told {LOOP_TOLD}"
        with Lock(self.paths.out / LOCK_FILE):
            write_atomically(file, replace(Heartbeat.from_path(file), told="").to_json())
        return f"{down}: mail to {LOOP_TOLD} failed; the next write tries again"

    def idle_items(self, now: datetime) -> list[tuple[backlog.Item, Queue, int]]:
        # 102206: every item that may start now, its stage, and the minutes since it reached that todo
        ready = [(item, queue) for queue in STAGES for item in self.idle_ready(queue)]
        since = [self.moves.arrived(item, queue) for item, queue in ready]
        return [(item, queue, int((now - at).total_seconds() // 60)) for (item, queue), at in zip(ready, since)]

    def idle(self, now: datetime) -> tuple[int, int | None]:
        # 093539: ready but idle is every item that may start now, and the oldest's minutes since it reached its todo
        found = self.idle_items(now)
        return len(found), (max(minutes for _, _, minutes in found) if found else None)

    @redrawn
    @locked
    def set_limits(self, value: str) -> str:
        if value not in ("on", "off"):
            raise QueueError("limits are on or off")
        on = value == "on"
        replace(self.controls, limits=on, queues={name: replace(control, limited=on) for name, control in self.controls.queues.items()}).to_path(self.paths.controls)
        return f"limits {value}: " + ("each stage's limit holds as well as the thresholds" if on else "the thresholds hold and the limits are ignored")

    @redrawn
    @locked
    def set_switch(self, queue: Queue, switch: str, value: str) -> str:
        if switch not in SWITCHES or value not in ("on", "off") or queue not in STAGES:
            raise QueueError(f"a switch is {' or '.join(SWITCHES)}, on or off, for a stage")
        if switch == "active" and value == "off" and queue == STAGES[-1]:
            raise QueueError(f"{queue} is the last stage and cannot be switched off: an item would have nowhere to pass to")
        if switch == "pull" and queue not in PULL_WORK:
            raise QueueError(f"pull is for {', '.join(PULL_WORK)} only, not {queue}")
        control = self.controls.queues[queue]
        if value == "on" and switch == "fill":
            if control.pull:
                raise QueueError(f"{queue} has pull on: switch pull off first, since a claim could take an item fill has pending")
        if value == "on" and switch == "pull" and control.fill:
            raise QueueError(f"{queue} has fill on: switch fill off first")
        replace(self.controls, queues={**self.controls.queues, queue: replace(control, extra={**control.extra, switch: value == "on"})}).to_path(self.paths.controls)
        moved = self._passed_on(queue, BY_SWITCH) if switch == "active" and value == "off" else []
        return "\n".join([f"{queue} · {switch} {value}", *moved])

    @locked
    def clear_waits(self) -> str:
        # 030636: a wait ends when its target is released (installed, closed or dropped), or is gone
        lines: list[str] = []
        fresh = self.reloaded()
        for ident in [item.full_id for item in fresh.items if item.is_open and is_waiting(item) and fresh._gone_targets(item)]:  # 015502: only the items with something to clear are reloaded
            fresh = self.reloaded()
            item  = fresh._find(ident)
            gone = fresh._gone_targets(item)
            if gone:
                backlog.change_tags(fresh.paths.backlog, item, drop=lambda tag: tag.startswith(WAITS_ON) and tag.removeprefix(WAITS_ON) in gone)
                for target, why in gone.items():
                    fresh.note(ident, f"no longer waits on {target}: {why}{PIN_NOTE}")
                    lines.append(f"{item.id}: no longer waits on {target}: {why}")
        return "\n".join(lines)

    def _gone_targets(self, item: backlog.Item) -> dict[str, str]:
        gone: dict[str, str] = {}
        for target in waits_on(item):
            same = [each for each in self.items if each.id == target]
            if not same:
                gone[target] = "no such item"
            elif all(self.is_released(each) for each in same):
                gone[target] = "dropped" if all(each.status == "dropped" for each in same) else "closed" if all(not each.is_open for each in same) else "installed"
        return gone

    @locked
    def rest_held(self) -> str:
        # 053123: the backstop for a pause (or, 030636, a wait) set by hand: each held item still in a doing of an on stage goes to that stage's to do
        lines: list[str] = []
        fresh = self.reloaded()
        due   = [item.full_id for item in fresh.items if item.is_open and is_resting(item) and (breach := column_breach(item, off=fresh.off, parent=fresh.is_parent(item))) and breach[0] == HELD_DOING]  # 015502: only the items due are reloaded
        for ident in due:
            fresh = self.reloaded()
            item  = fresh._find(ident)
            if (breach := column_breach(item, off=fresh.off, parent=fresh.is_parent(item))) and breach[0] == HELD_DOING and is_resting(item):
                lines.append(fresh._move(ident, breach[1], BY_SWEEP, "paused in doing" if is_paused(item) else "waiting in doing"))
        return "\n".join(lines)

    @locked
    def pass_over_off(self) -> str:
        return "\n".join(line for queue in STAGES if queue in self.off for line in self._passed_on(queue, BY_SWEEP))

    def _passed_on(self, queue: Queue, by: str = BY_MOVE) -> list[str]:
        # 054810: what rests in a stage switched off passes on at once; a held item stays, and so does a doing
        waiting = [item.full_id for item in self.reloaded().items if item.is_open and stage_of(item.tags) in ((queue, "todo"), (queue, "done")) and not is_held(item)]
        return [line for ident in waiting if not (fresh := self.reloaded()).is_container(fresh._find(ident)) for line in fresh._passed(ident, f"{queue}-todo", by)]

    def _passed(self, ident: str, target: str, by: str) -> list[str]:
        try:
            return self._move(ident, target, by).splitlines()
        except Refused as refused:
            return [f"{self._find(ident).id}: stays: {refused}"]

    @property
    def off(self) -> frozenset[Queue]:
        return frozenset(name for name, control in self.controls.queues.items() if not control.active)

    def settle(self) -> list[str]:
        if not any(control.notify or control.advance or control.pull for control in self.controls.queues.values()):
            return []
        lines:  list[str] = []
        queues: Queues    = self
        while line := next((line for item in queues.items if (line := queues._advanced(item))), ""):
            lines.append(line)
            queues = queues.reloaded()
        queues.reloaded()._owe()
        return lines

    def _advanced(self, item: backlog.Item) -> str:
        stage = stage_of(item.tags) if item.is_open else None
        if stage is None or stage[1] != "done" or is_held(item) or self.is_container(item) or not self.controls.queues[stage[0]].advance:
            return ""
        if f"{stage[0]}-{stage[1]}" == LIVE:
            # 114629: advance turned on again closes what waited at switch-over done
            global ADVANCING
            ADVANCING = True
            try:
                report = self._finish(item.full_id, "done", "closed", BY_ADVANCE).splitlines()
                queue_archive.add_problems(self.paths.out, queue_archive.problems(report[1:]))  # only the first line is returned: the rest still reaches `queues check`
                return report[0]
            except (Refused, QueueError):
                return ""
            finally:
                ADVANCING = False
        if (queue := self._next_stage(item, stage[0])) is None:
            return ""
        try:
            return self._move(item.full_id, f"{queue}-todo", BY_ADVANCE).splitlines()[0]
        except Refused:
            return ""  # 012720: it waits, and check says why

    @staticmethod
    def _next_stage(item: backlog.Item, queue: Queue) -> Queue | None:
        return following(item, queue)

    def flagged_agents(self) -> list[tuple[str, backlog.Item, Queue]]:
        flagged: dict[str, tuple[backlog.Item, Queue]] = {}
        for item in self.items:
            stage = stage_of(item.tags)
            if stage is None or stage[1] != "doing" or item.status == "done":
                continue
            for move in self.moves.of(item.full_id):
                name = AGENT_NAME.match(move.who)
                if move.by == BY_STAGE_MOVE and name and NUMBERED_ROLE.fullmatch(name[1]):
                    flagged.setdefault(name[1], (item, stage[0]))
        return [(agent, item, queue) for agent, (item, queue) in flagged.items()]

    def flag_agents(self, budget: MailBudget | None = None) -> list[str]:
        path  = self.paths.out / FLAGS_FILE
        known = {json.loads(line)["agent"] for line in path.read_text(encoding="utf-8").splitlines() if line} if path.exists() else set()
        lines = []
        for agent, item, queue in self.flagged_agents():
            if agent in known:
                continue
            address = self.coordinator(item, queue)
            body    = f"{agent} is working item {item.id} ({item.title}) in {queue}-doing, tagged {', '.join(item.tags)}. Item agents are named bli-ID-ROLE: find it with list-agents and have it replaced."
            if budget and not budget.allows():
                break  # 103504: not sent for want of time, so not recorded and not owed: the next pass finds it again
            if not (budget.send(address, f"{item.id} agent {agent} has no bli- name", body, low=True) if budget else send_mail(address, f"{item.id} agent {agent} has no bli- name", body, low=True)):
                lines.append(f"{item.id}: mail to {address} failed; the flag for {agent} is still owed")
                continue
            backlog.write_nofollow(path, json.dumps({"agent": agent, "item": item.full_id, "to": address}) + "\n", append=True)
        return lines

    def stalls(self, now: datetime) -> list[tuple["queue_stalls.Stall", backlog.Item]]:
        # 124402: an item that may start or is being worked, well over the time its stage's todo or doing usually takes, learned from the log
        import _queue_stalls as queue_stalls
        usual = queue_stalls.Usual.from_moves((datetime.fromisoformat(move.time), move.item, move.source, move.target) for move in self.moves.read())
        found = []
        for queue in STAGES:
            if not self.controls.queues[queue].active:
                continue
            for state, items in ("todo", self.idle_ready(queue, with_by_hand=True)), ("doing", self.members(queue, "doing")), ("done", self.members(queue, "done")):
                for item in items:
                    if stage_of(item.tags) != (queue, state) or is_held(item) or self.is_container(item) or (state == "done" and f"{queue}-done" == LIVE):
                        continue
                    if (arrived := self.moves.arrived(item, queue, state)) is None:
                        continue
                    since = arrived.isoformat(timespec="seconds")
                    spent = (now - datetime.fromisoformat(since)).total_seconds()
                    tell  = self.controls.tell_after(queue)
                    if level := (queue_stalls.handoff_level(spent, self.controls.act_after(queue), tell) if state == "todo" else 2 * (spent > tell * 60) if state == "done" else usual.level(queue, state, spent)):  # 081311: a hand-off uses fixed spans; 112945: so does an item left in done, told to the coordinator only
                        found.append((queue_stalls.Stall(item.full_id, item.title, queue, state, since, spent, usual.usual(queue, state) or 0.0, level), item))
        return found

    def flag_stalls(self, now: datetime, budget: MailBudget | None = None) -> list[str]:
        # 124402: a stall goes first to the agent working the item, and once it is far over the usual, to the stage's coordinator, each once
        path  = self.paths.out / STALLS_FILE
        known = {tuple(json.loads(line)[key] for key in ("item", "at", "since", "level")) for line in path.read_text(encoding="utf-8").splitlines() if line} if path.exists() else set()
        lines = []
        for stall, item in self.stalls(now):
            if stall.key in known:
                continue
            address = self._first(item, stall) if stall.level == 1 else self.coordinator(item, stall.queue)
            body    = f"{stall.describe()}. {self._cause(item, stall) if stall.state == 'todo' else 'Nothing has moved it on (advance is off for the stage, or a move was refused): move it, or say what holds it.' if stall.state == 'done' else 'The usual is learned from the moves log.'} Move it on, or say what holds it (needs-human or pause if it waits on the human)."
            if budget and not budget.allows():
                break  # 103504: see flag_agents
            if not (budget.send(address, f"{item.id} stalled in {stall.queue}-{stall.state}", body) if budget else send_mail(address, f"{item.id} stalled in {stall.queue}-{stall.state}", body)):
                lines.append(f"{item.id}: mail to {address} failed; {MAIL_OWED}")
                continue
            backlog.write_nofollow(path, json.dumps({"item": stall.item, "at": f"{stall.queue}-{stall.state}", "since": stall.since, "level": stall.level, "to": address, "sent": now.isoformat(timespec="seconds")}) + "\n", append=True)
        return lines

    def flag_settings(self, budget: MailBudget | None = None) -> list[str]:
        """
        112945: while a setting fill needs is missing from queues.toml, `arch/coord-code` is mailed once, naming the key and the fix; a stay ends when the key is back, and a later drop is told again.
        The stall-flags line carries item (the key), at, since (when first found missing) and level, as flag_stalls reads them.
        """
        path   = self.paths.out / STALLS_FILE
        rows   = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line] if path.exists() else []
        last   = {row["item"]: row for row in rows if row.get("at") == SETTING_MISSING}
        missing = dict(self.controls.missing_settings())
        now    = datetime.now().astimezone().isoformat(timespec="seconds")
        lines: list[str] = []
        for key, row in last.items():
            if key not in missing and row["level"] == SETTING_MISSING:
                self._append_flag(path, {"item": key, "at": SETTING_MISSING, "since": row["since"], "level": SETTING_RESTORED, "sent": now})
        for key, message in missing.items():
            if key in last and last[key]["level"] == SETTING_MISSING:
                continue
            if budget and not budget.allows():
                break
            body = f"{message}\n\nRestore it from `git show HEAD:docs/queues/queues.toml` (a queue-controls write from an older copy of the scripts drops sections it does not know)."
            address = RECIPIENTS["code"]
            if not (budget.send(address, f"queues.toml {key} is missing", body) if budget else send_mail(address, f"queues.toml {key} is missing", body)):
                lines.append(f"{key}: mail to {address} failed; {MAIL_OWED}")
                continue
            self._append_flag(path, {"item": key, "at": SETTING_MISSING, "since": now, "level": SETTING_MISSING, "to": address, "sent": now})
        return lines

    @staticmethod
    def _append_flag(path: Path, row: dict[str, object]) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        backlog.write_nofollow(path, json.dumps(row) + "\n", append=True)

    def _first(self, item: backlog.Item, stall: "queue_stalls.Stall") -> str:
        # 081311: level 1 goes to the agent behind the wait: the worker for doing, the sender of the hand-off for todo, when its package is found; else the coordinator (a lead never)
        import _queue_fill as queue_fill
        import _queue_stalls as queue_stalls
        who   = next((move.who for move in reversed(self.moves.of(item.full_id)) if move.time == stall.since), "")
        name  = AGENT_NAME.match(who)
        root   = self.paths.backlog.parents[1]
        spaces = self.microspaces()
        homes  = queue_stalls.homes(root, spaces)
        if name and name[1] not in LEADS:
            if stall.state == "todo":
                if found := queue_stalls.mover_package(root, spaces, who):
                    return f"{found[0]}/{name[1]}"
            elif (spec := queue_fill.STARTS.get(stall.queue)) and spec.suffix:
                for each, home in homes:
                    live = queue_retire.item_agents(item.id, home, [spec.suffix, *(("investigator",) if stall.queue == "analyse" else ())])
                    if live:
                        return f"{each}/{name[1] if name[1] in live else max(live, key=lambda one: int(m[1]) if (m := re.search(r'-(\d+)$', one)) else 1)}"
                if found := queue_stalls.mover_package(root, spaces, who):
                    return f"{found[0]}/{name[1]}"
        return self.coordinator(item, stall.queue)

    def _cause(self, item: backlog.Item, stall: "queue_stalls.Stall") -> str:
        # 081311: why a hand-off waits, from what the sweep can read of the board's fill state
        import _queue_fill as queue_fill
        state  = queue_fill.State.from_path(self.paths.out / queue_fill.STATE_FILE)
        record = state.items.get(item.full_id)
        spec   = queue_fill.STARTS.get(stall.queue)
        code   = (sole_repo(item) if spec and spec.microspace == "repo" else "arch")
        if state.outage:
            return f"The board's fill has an outage ({state.outage.kind}): run `queues fill retry` with the `queues` tool."
        if record and record.refused and record.tries >= queue_fill.TRIES:
            return f"Fill gave up on it after {record.tries} tries ({record.refused}): mail the coordinator with this line."
        if code in state.spells:
            return f"{code} refuses starts (since {state.spells[code]}): mail the coordinator."
        if not self.controls.queues[stall.queue].fill:
            return "Fill is off for this stage and its coordinator was told when the item arrived: mail it once to say you still wait."
        return "Mail the coordinator."

    def _owe(self) -> None:
        notices = Notices(self.paths.out / NOTICES_FILE)
        known   = notices.read()
        now     = datetime.now().astimezone()
        current = self._current()
        keys    = {notice.key for notice in current}
        items   = {item.full_id: item for item in self.items}
        for notice in current:
            if (record := known.get(notice.key)) is None:
                notices.write(notice)
            elif self._renewable(record) and self._quiet(record, now):
                notices.write(replace(record, sent=None))
        for record in known.values():
            if record.key not in keys and self._lapses(record, items):
                notices.write(replace(record, sent=LAPSED, told=record.told or record.sent))

    @staticmethod
    def _renewable(record: Notice) -> bool:
        # 060245: lapsed, or voided before any mail went, for a todo
        return record.sent == LAPSED or (record.sent == VOID and record.at.endswith("-todo"))

    @staticmethod
    def _quiet(record: Notice, now: datetime) -> bool:
        return record.told is None or now - datetime.fromisoformat(record.told) >= RENEW_QUIET

    def _lapses(self, record: Notice, items: dict[str, backlog.Item]) -> bool:
        # 060245: a sent notice for a todo whose item still waits there from the same arrival, but may not start now
        if record.sent in (None, VOID, LAPSED) or not record.at.endswith("-todo"):
            return False
        item = items.get(record.item)
        if item is None or not item.is_open or stage_of(item.tags) != (record.at.rpartition("-")[0], "todo"):
            return False
        return next((move.time for move in reversed(self.moves.of(item.full_id)) if move.target == record.at), "") == record.moved

    def _current(self) -> list[Notice]:
        return [Notice(item.full_id, f"{queue}-{state}", next((move.time for move in reversed(self.moves.of(item.full_id)) if move.target == f"{queue}-{state}"), ""), None, to) for item, queue, state, to in self._notable()]

    def _notable(self) -> list[tuple[backlog.Item, Queue, str, str]]:
        ready = [(item, queue, "todo", to) for queue in STAGES for item in self.startable(queue) if stage_of(item.tags) == (queue, "todo") and (to := self._told(item, queue))]
        # 142613: the install gate holds an item at publish-done: coord-release hears why, once per arrival
        at_gate = [item for item in self.members("publish", "done") if not is_held(item) and not self.is_parent(item)]
        why     = self.held_at_install(at_gate)
        held    = [(item, "publish", "done", RECIPIENTS["publish"]) for item in at_gate if why[item.full_id]]
        return ready + held

    def held_at_install(self, items: Sequence[backlog.Item]) -> dict[str, str]:
        """
        061451: the install gate's git check costs 0.3 to 0.5 s an item, so each answer is kept for INSTALL_HELD_FOR s; a new move of the item or a switched-off publish redoes it
        """
        file = self.paths.out / INSTALL_HELD_FILE
        try:
            kept = json.loads(file.read_text(encoding="utf-8"))
            kept = kept if isinstance(kept, dict) else {}
        except (OSError, ValueError):
            kept = {}
        now = datetime.now().astimezone()
        out: dict[str, str] = {}
        new: dict[str, dict[str, str]] = {}
        for item in items:
            moves = self.moves.of(item.full_id)
            key   = f"{moves[-1].time if moves else ''} {'publish' in self.off}"
            entry = kept.get(item.full_id)
            try:
                fresh = isinstance(entry, dict) and entry["key"] == key and (now - datetime.fromisoformat(entry["at"])).total_seconds() < INSTALL_HELD_FOR and isinstance(entry["why"], str)
            except (KeyError, TypeError, ValueError):
                fresh = False
            if fresh:
                new[item.full_id] = entry
            else:
                new[item.full_id] = {"at": now.isoformat(timespec="seconds"), "key": key, "why": self.install_refusal(item)}
            out[item.full_id] = new[item.full_id]["why"]
        if new != kept:
            try:
                file.parent.mkdir(parents=True, exist_ok=True)
                write_atomically(file, json.dumps(new, indent=1, ensure_ascii=False) + "\n")
            except OSError:
                pass
        return out

    def _told(self, item: backlog.Item, queue: Queue) -> str:
        control = self.controls.queues[queue]
        if control.fill:
            return ""  # 074112: the board starts the agent itself, so no one is owed a notice
        if control.pull and queue in PULL_WORK and queue not in POOL_STAGES and (code := sole_repo(item)):
            return self.coordinator(item, queue) if code in REPO_COORDINATORS else f"{code}/{PULL_WORK[queue]}"
        return self.coordinator(item, queue) if control.notify else ""

    def coordinator(self, item: backlog.Item, queue: Queue) -> str:
        # 060245: the code coordinator's stages go to the repo's own coordinator when it has one
        address = RECIPIENTS[queue]
        return REPO_COORDINATORS.get(sole_repo(item), address) if address == RECIPIENTS["code"] else address

    @redrawn
    @locked
    def claim(self, address: str, note: str = "") -> str:
        code, _, name = address.partition("/")
        stages        = sorted((queue for queue, role in PULL_ROLES.items() if re.fullmatch(role, name)), key=STAGES.index, reverse=True)  # a worker free at two stages takes the later one
        own           = item_role(name)
        if own and own[1] in ITEM_STAGES:
            stages = [ITEM_STAGES[own[1]]]
        if not stages or code not in backlog.REPOS:
            raise QueueError(f"{address} can't claim: only CODE/lead-eng, CODE/bli-ID-engineer, CODE/bli-ID-code-reviewer and CODE/test-reviewer-N pull")
        refusals = []
        for stage in stages:
            if stage in self.off:
                refusals.append(self._off_refusal(stage))
            elif not self.controls.queues[stage].pull:
                refusals.append(f"pull is off for {stage}")
            elif item := next((each for each in self.startable(stage) if sole_repo(each) == code and (own is None or each.id == own[0]) and name not in self.doers(each, stage)), None):
                return self._take(item, stage, address, note)
        if len(refusals) == len(stages):
            raise QueueError("; ".join(refusals))
        return "nothing to claim"

    def doers(self, item: backlog.Item, queue: Queue) -> set[str]:
        # 044055: a fill move names the agent whose call ran the fill, not the one that did the work
        # 164854: a review never goes to the agent that did the stage it checks; moves.jsonl records who made each move
        checked = REVIEWED.get(queue)
        # 175833: a coordinator's hand moves are bookkeeping, and an agent that ended a review of this stage reviewed it, so neither did the work under review
        moves     = self.moves.of(item.full_id)
        names     = (AGENT_NAME.match(move.who) for move in moves if checked and move.by not in NOT_WORK and move.target in (f"{checked}-doing", f"{checked}-done"))
        # 175836: only a mover whose role fits the stage counts as its doer or reviewer
        reviewers = {name[1] for move in moves if checked and move.source == f"{queue}-doing" and (name := AGENT_NAME.match(move.who)) and role_ok(name[1], queue)}
        return {name[1] for name in names if name and role_ok(name[1], checked) and not unknown_role(name[1])} - reviewers

    def _take(self, item: backlog.Item, stage: Queue, address: str, note: str) -> str:
        return self._moved(item.full_id, f"{stage}-doing", f"claimed by {address}" + (f": {note}" if note else ""), BY_STAGE_MOVE)

    def deliver(self) -> list[str]:
        notices = Notices(self.paths.out / NOTICES_FILE)
        current = {notice.key for notice in self.reloaded()._current()}
        lines   = []
        for notice in notices.owed():
            try:
                if notice.key not in current and notice.sent is None:
                    self._void(notices, notice)
                elif line := self._deliver(notices, notice):
                    lines.append(line)
            except QueueError as error:
                # 095128: the move is already done; only this notice waits (it stays owed and catch-up sends it)
                lines.append(f"the move went through; the notice to {notice.to} is still owed ({error})")
        return lines

    def _void(self, notices: Notices, notice: Notice) -> None:
        with Lock(self.paths.out / LOCK_FILE):
            notices.write(replace(notice, sent=VOID))

    def _deliver(self, notices: Notices, notice: Notice) -> str:
        item = next((each for each in self.items if each.full_id == notice.item), None)
        if item is None:
            return ""
        with Lock(self.paths.out / LOCK_FILE):
            if notice.key not in {each.key for each in notices.owed()}:
                return ""
            stamp = datetime.now().astimezone().isoformat(timespec="seconds")
            notices.write(replace(notice, sent=stamp, told=stamp))
        queue, _, state = notice.at.rpartition("-")
        address         = notice.to
        again           = notice.told is not None
        subject, ask    = self._wording(queue, state, address, item, again)
        if not again and any(move.time == notice.moved and move.by == BY_PUSH for move in self.moves.of(item.full_id)):
            subject, ask = f"{subject} (the human pushed it)", f"the human pushed it. {ask}"
        if send_mail(address, f"{item.id} {subject}", f"{item.title} ({item.priority})\n\n{ask}"):
            return f"{item.id}: told {address} ({queue})"
        with Lock(self.paths.out / LOCK_FILE):
            notices.write(notice)
        return f"{item.id}: mail to {address} failed; the notice is still owed"

    def _wording(self, queue: Queue, state: str, address: str, item: backlog.Item, again: bool = False) -> tuple[str, str]:
        if (queue, state) == ("publish", "done"):
            return "publish-done: install gate holds it", f"{self.install_refusal(item)}\n\npass publish with `stage-move`, or move it with `--force` and a note"
        if address == RECIPIENTS[queue] and self.controls.queues[queue].batch:
            return f"{queue}: ready", f"run `queues.py batch {queue} start`"
        if address in COORDINATORS and again:
            return f"{queue}: ready again", "it may start now; if an agent already has it, that agent calls `stage-move start`; else brief one"
        if address in COORDINATORS:
            return f"{queue}: ready", "brief its agent; the agent calls `stage-move start`"
        return f"work waiting in {queue}{' again' if again else ''}", "claim it with stage-move --item next"

    def _landed(self, item: backlog.Item, queue: Queue, state: str, old: tuple[Queue, str] | None) -> tuple[Queue, str, list[Queue]]:
        """
        054810: where a move to an off stage really lands: on past it, or back past it when the item is ahead of it
        """
        off = self.off
        if queue not in off:
            return queue, state, []
        if state == "doing" or (state == "done" and old != (queue, "doing")):
            raise QueueError(f"{queue} is off: switch it on with queue-controls first")
        back   = state == "todo" and old is not None and STAGES.index(old[0]) > STAGES.index(queue)
        skipped: list[Queue] = []
        while queue in off:
            skipped.append(queue)
            if (queue := sent_back_to(item, queue) if back else following(item, queue)) is None:
                raise QueueError(f"{skipped[-1]} is off and has nothing further {'back' if back else 'on'}: switch it on with queue-controls first")
        return queue, "todo", skipped

    @staticmethod
    def _left_behind(item: backlog.Item, old: tuple[Queue, str] | None, queue: Queue, state: str) -> list[Queue]:
        # 084707: the stages a forward move passes without starting them, in order, up to build-release
        if f"{queue}-{state}" == LIVE or (old is not None and (STAGES.index(old[0]), STATES.index(old[1])) >= (STAGES.index(queue), STATES.index(state))):
            return []
        found: list[Queue] = []
        current: Queue | None = STAGES[0] if old is None else old[0]
        if (old is None and queue != STAGES[0]) or (old is not None and old[1] == "todo" and not (old[0] == queue and state == "doing")):
            found.append(STAGES[0] if old is None else old[0])
        while (current := following(item, current)) is not None and STAGES.index(current) < STAGES.index(queue):
            found.append(current)
        if state == "done" and old != (queue, "doing"):
            found.append(queue)
        return [stage for index, stage in enumerate(found) if found.index(stage) == index and STAGES.index(stage) <= STAGES.index(LAST_CHECKED)]

    def _closed_skip(self, item: backlog.Item, old: tuple[Queue, str] | None, queue: Queue, state: str) -> Queue | None:
        # 145821: the first closed stage, up to build-release, that a forward move leaves behind though the item never ran it
        for stage in self._left_behind(item, old, queue, state):
            control = self.controls.queues[stage]
            if control.active and control.open_for == UBERMAX and not self.moves.entered_doing(item.full_id, stage):
                return stage
        return None

    def _skip_refusal(self, item: backlog.Item, old: tuple[Queue, str] | None, queue: Queue, state: str) -> str:
        # 084707: a hand move may not leave a stage behind that start would refuse the item
        behind = self._left_behind(item, old, queue, state)
        refused: tuple[Queue, str] | None = None
        for stage in behind:
            if not self.controls.queues[stage].active:
                continue
            full = (old is not None and stage == old[0]) or (stage == queue and state == "done")
            why  = self.may_start(item, stage) if full else self._entrance(item, stage)
            if why:
                refused = (stage, why)
                break
        return f"{item.id} would skip the start at {refused[0]}, which refuses it now: {refused[1]}; it stays where it is until start allows it (084707)" if refused else ""

    def install_refusal(self, item: backlog.Item, merged: dict[str, str] | None = None) -> str:
        import _queue_check as queue_check
        return queue_check.install_refusal(self, item, REPOS, ROOT.parent, merged)

    def branch_refusal(self, item: backlog.Item, merged: dict[str, str] | None = None) -> str:
        import _queue_check as queue_check
        return queue_check.branch_refusal(self, item, REPOS, merged)

    def _move(self, ident: str, target: str, by: str = BY_MOVE, reason: str = "", merged: dict[str, str] | None = None) -> str:
        queue, state = parse_target(target)
        item         = self._find_open(ident)
        old          = stage_of(item.tags)
        queue, state, skipped = self._landed(item, queue, state, old)
        new          = f"{queue}-{state}"
        if old and f"{old[0]}-{old[1]}" == new:
            return f"{item.id}: already {new}"
        if (closed := self._closed_skip(item, old, queue, state)) is not None:
            raise Refused(f"{item.id} would skip {closed}, which is closed: only the human opens it (queue-controls entrance); move it to {closed}-todo to wait there")
        if by in (BY_MOVE, BY_FORCE) and item.priority != "immediate" and not self.is_parent(item) and (why := self._skip_refusal(item, old, queue, state)):
            raise QueueError(why)
        # 012720: any move from before install to install or later passes the gate, except install-doing to install-done
        past = STAGES.index(queue) >= STAGES.index("install") and (old is None or STAGES.index(old[0]) < STAGES.index("install") or new == "install-doing")
        # 160846: --force skips the install gate but never the unmerged-branch check
        if past and (why := (self.branch_refusal(item, merged) if by == BY_FORCE else self.install_refusal(item, merged))):
            raise Refused(why)
        if state == "doing" and by != BY_FORCE and is_paused(item):
            raise QueueError(f"{item.id} is paused: lift the pause first (queues.py pause {item.id} --clear)")
        if state == "doing" and by != BY_FORCE and is_waiting(item):
            raise QueueError(f"{item.id} waits on {', '.join(waits_on(item))}: it starts by itself once that is installed; to start it now, queues.py wait-on {item.id} --clear")
        if state == "doing" and by not in (BY_BATCH, BY_FORCE) and self.controls.queues[queue].batch and not (backlog.RUN_FIX in item.tags and self.doing(queue, item.full_id)):
            raise QueueError(f"{queue} moves as one run: use queues.py batch {queue} start (only a run-fix item joins a run in doing)")
        if state == "doing" and by != BY_BATCH and (why := self.may_start(item, queue)):
            raise QueueError(why)
        if state == "doing" and by not in (BY_FORCE, BY_FILL) and (name := AGENT_NAME.match(os.environ.get("MICA_AGENT", ""))) and name[1] in self.doers(item, queue):
            raise QueueError(f"{name[1]} did the work {item.id} is reviewed on, so it may not review it")
        # 175836: the stage is the item's current one, so a reviewer's send-back from review-X-todo still works
        if old and old[1] in ("todo", "doing") and by in (BY_MOVE, BY_STAGE_MOVE) and (who := AGENT_NAME.match(os.environ.get("MICA_AGENT", ""))) and not role_ok(who[1], old[0]):
            raise QueueError(f"{who[1]} may not move {item.id}: it is in {old[0]}-{old[1]}, which is the work of {' or '.join(sorted(STAGE_ROLES[old[0]]))}; mail your coordinator to move it")
        backlog.change_tags(self.paths.backlog, item, add=[new], drop=lambda tag: bool(stage_of([tag])) or tag == PUSHED)
        source = f"{old[0]}-{old[1]}" if old else ""
        if state != "todo" and item.status == "todo":
            backlog.set_with_pbl(self.paths.backlog, item, "status", "doing")
        self._log(item, source, new, by, reason)
        done = f"{item.id}: {source or 'no stage'} → {new}" + self._sync_parent(item, (queue, state), by) + self._retire(item, (queue, state))
        if skipped:
            done += f"\n{self.note(item.full_id, f'passed through {', '.join(skipped)} (off)')}"
        if new == "design-todo" and (passed := item.passed_designs):
            return f"{done}\nwarning: {item.id}'s Plan names a design that passed review ({', '.join(passed)}); it may belong at review-design-done"
        return done

    @locked
    def size(self, ident: str, size: str, note: str = "") -> str:
        if size not in SIZES:
            raise QueueError(f"a size is {' or '.join(SIZES)}")
        item = self._find(ident)
        if is_small(item) == (size == "small"):
            return f"{item.id}: already {size}"
        backlog.change_tags(self.paths.backlog, item, add=[backlog.SMALL] * (size == "small"), drop=lambda tag: size != "small" and tag == backlog.SMALL)
        if note:
            self.note(ident, f"{size}: {note}")
        return f"{item.id}: {size}"

    @locked
    def build(self, ident: str, build: str, note: str = "") -> str:
        """
        143521: the code reviewer marks an item with nothing to compile `none` (it skips build test and build release) or `full`.
        """
        if build not in BUILDS:
            raise QueueError(f"a build is {' or '.join(BUILDS)}")
        item = self._find(ident)
        if is_no_build(item) == (build == "none"):
            return f"{item.id}: already {'no build' if build == 'none' else 'full build'}"
        backlog.change_tags(self.paths.backlog, item, add=[backlog.NO_BUILD] * (build == "none"), drop=lambda tag: build != "none" and tag == backlog.NO_BUILD)
        if note:
            self.note(ident, f"build {build}: {note}")
        return f"{item.id}: build {build}"

    @locked
    def tested(self, ident: str, commit: str, tree: str) -> str:
        """
        164849: the suite runs in test; this records the commit and tree that passed, the last record of an item counting.
        """
        commit, tree = full_id(commit, "commit"), full_id(tree, "tree")
        item = self._find(ident)
        line = json.dumps({"item": item.full_id, "commit": commit, "tree": tree, "at": datetime.now().astimezone().isoformat(timespec="seconds"), "by": os.environ.get("MICA_AGENT", "unknown")})
        backlog.write_nofollow(self.paths.tested, line + "\n", append=True)
        return f"{item.id}: tested {commit[:9]} tree {tree[:9]}"

    @redrawn
    @locked
    def release_check(self, ident: str, commit: str, tree: str) -> str:
        """
        164849: build release runs no tests; it releases only the tree that passed test, else the item goes back to build-test-todo.
        """
        commit, tree = full_id(commit, "commit"), full_id(tree, "tree")
        item   = self._find(ident)
        found  = [json.loads(line) for line in self.paths.tested.read_text(encoding="utf-8").splitlines() if line] if self.paths.tested.exists() else []
        passed = [entry for entry in found if entry["item"] == item.full_id]
        if passed and passed[-1]["tree"] == tree:
            return f"{item.id}: {commit[:9]} has the tree that passed test"
        why = f"no passing tree recorded for {item.id}" if not passed else f"{commit[:9]} has tree {tree[:9]}, test passed tree {passed[-1]['tree'][:9]}"
        back = "test" if is_no_build(item) else "build-test"
        self._moved(ident, f"{back}-todo", f"release check refused: {why}", BY_MOVE, bounce=True)  # 034639: a bounce, not a send-back, so no mark
        raise QueueError(f"{item.id}: {why}; sent back to {back}-todo: run the gate there on the commit to release")

    @redrawn
    @locked
    def close(self, ident: str, note: str = "", merged: list[str] | None = None) -> str:
        tips, reason = self._merged_override(ident, note, merged)
        if (item := self._find(ident)).is_open and (why := self.branch_refusal(item, tips)):
            raise Refused(why)
        return self._finish(ident, "done", "closed", reason=reason)

    @redrawn
    @locked
    def drop(self, ident: str) -> str:
        return self._finish(ident, "dropped", "dropped")

    def _finish(self, ident: str, status: str, target: str, by: str = BY_MOVE, reason: str = "") -> str:
        item = self._find(ident)
        if not item.is_open:
            raise QueueError(f"{item.id} is already {item.status}")
        old  = stage_of(item.tags)
        # The human, 2026-12-11 20:46: a finished item carries no untried mark
        backlog.change_tags(self.paths.backlog, item, drop=lambda tag: bool(stage_of([tag])) or tag == UNTRIED)
        backlog.set_with_pbl(self.paths.backlog, item, "status", status)
        self._log(item, f"{old[0]}-{old[1]}" if old else "", target, by, reason)
        closed = self._close_parent(item, status)
        queue_archive.add_owed(self.paths.out, item.id)
        self._mark_sent_back(item, target)
        return f"{item.id}: {target}" + (closed or self._sync_parent(item, None)) + self._retire(item, None, finished=True)

    def _mark_sent_back(self, item: backlog.Item, target: str) -> None:
        """
        034639: the item's send-back mark, one line (the time with its offset, then where it went), read by build-queue's sent-back command and sweep; the next send-back overwrites it
        """
        folder = self.paths.out / queue_archive.SENT_BACK
        folder.mkdir(parents=True, exist_ok=True)
        backlog.write_nofollow(folder / item.id, f"{datetime.now().astimezone().isoformat(timespec='seconds')} {target}\n")

    def _retire(self, item: backlog.Item, stage: tuple[Queue, str] | None, finished: bool = False, spaces: dict[str, Path] | None = None) -> str:
        # 164855: the agents whose retire point the item has reached are archived by command, no model call; a refusal is a line, never a failure of the move
        if not RETIRE_AFTER_MOVE:
            return ""
        if spaces is None and self.paths.out / LOCK_FILE in HELD:
            DEFERRED.append((self, item, stage, finished, ADVANCING))
            return ""
        # 105853: an open item waiting on the human, paused or at switch-over keeps its agents; a closed item never counts as held
        if not finished and (is_held(item) or (stage is not None and stage[0] == "switch-over")):
            return ""
        root  = self.paths.backlog.parents[1]
        codes = [tag for tag in item.tags if tag in backlog.REPOS and tag != "arch"]
        try:
            roles = queue_retire.due_roles(STAGES, stage, finished)
            if roles == ():
                return ""
            lines = queue_retire.retire_item(item.id, codes, roles, root, (spaces if spaces is not None else self.microspaces()) if codes else None)
        except Exception as error:  # noqa: BLE001 - nothing here may fail or undo the move
            return f"\nretire: failed: {error}"
        return "".join(f"\n{line}" for line in lines)

    def archive_pass(self, worktrees: bool = False, only_owed: bool = False, repair: bool = False) -> list[str]:
        """
        020829: the docs and backlog file of each closed item are moved and their links rewritten, then committed; a problem is a line, never a failed close.
        """
        if not RETIRE_AFTER_MOVE:
            return []
        root, folder = self.paths.backlog.parents[1], self.paths.backlog

        def held(ident: str) -> bool:
            repos = [root, *self.microspaces().values()]
            return any(queue_retire.item_agents(ident, space) for space in dict.fromkeys(repos)) or bool(queue_retire.item_worktrees(ident, repos))

        lines: list[str] = []
        try:
            states  = queue_archive.item_states(folder)
            closed  = {token for token, done in states.items() if done and len(token) == 6}
            wanted  = closed & set(queue_archive.owed(self.paths.out))
            if wanted and not worktrees:  # the host sweep removes finished worktrees itself
                # worktrees go first, once the queue lock is released
                lines += [line for line in queue_retire.retire_worktrees(root, self.microspaces(), lambda ident: queue_retire.STATE_FINISHED if ident in wanted else None) if not line.startswith("left alone")]
            if worktrees:
                lines += queue_retire.retire_branches([root, *self.microspaces().values()], closed, host=True)
            moved, more = queue_archive.archive_closed(root, folder, self.paths.out, lambda: backlog.item_lock(folder), lambda stamp: backlog.archive_with_pbl(folder, stamp), held, only=set(queue_archive.owed(self.paths.out)) if only_owed else None, repair=repair)
            lines += more + self._commit_archive(moved)
        except Exception as error:  # noqa: BLE001 - nothing here may fail or undo the close
            lines = [f"archive: failed: {error}"]
        # what needs a person is kept for `queues check`: a full pass says it afresh, a close adds to it
        needing = queue_archive.problems(lines)
        if only_owed:
            # the closing agent is still active at a close: a held file is normal then, and the full sweep says it if it lasts
            queue_archive.add_problems(self.paths.out, [line for line in needing if queue_archive.STILL_HELD not in line])
        else:
            queue_archive.write_problems(self.paths.out, needing)
        return lines

    def _commit_archive(self, moved: list[Path]) -> list[str]:
        if not moved or queue_commit is None:
            return []
        folder = self.paths.backlog
        if any(path.parent in (folder, folder / queue_archive.ARCHIVE) for path in moved):
            moved = [*moved, folder / "_index.md"]  # pbl-tools archive rewrites the index when a file goes or comes back
        note = queue_commit.commit(moved, f"queues archive: {len(moved)} paths moved or relinked (by {os.environ.get('MICA_AGENT', 'unknown')})", self.paths.out)
        return [note] if note else []

    def archive_closed(self) -> str:
        lines = self.archive_pass(repair=True)
        return "".join(f"{line}\n" for line in lines) or "nothing to archive\n"

    def restore(self, ident: str, status: str) -> str:
        """
        020829: the archive in reverse for one wrongly closed item.
        """
        ident = ident[8:14] if len(ident) == 14 else ident
        if status in backlog.CLOSED:
            raise QueueError(f"--status {status} is a closed status: the sweep would archive {ident} again")
        root, folder = self.paths.backlog.parents[1], self.paths.backlog
        stamp = next((path.name[:14] for path in (folder / queue_archive.ARCHIVE).glob(f"????????{ident}-*.md")), None)
        if stamp is None:
            raise QueueError(f"no archived item {ident}")

        def reopen(_: str, value: str) -> None:
            backlog.set_with_pbl(folder, backlog.Item.from_path(next(folder.glob(f"????????{ident}-*.md"))), "status", value)

        moved, lines = queue_archive.restore(root, folder, self.paths.out, lambda: backlog.item_lock(folder), ident, status, lambda _: backlog.archive_with_pbl(folder, stamp, undo=True), reopen)
        lines += self._commit_archive(moved)
        return "\n".join([f"{ident}: restored, status {status}", *lines])

    def worktree_state(self, ident: str) -> str | None:
        # 124758: what retire_worktrees needs of an item: none or two of the id leave its worktree alone
        found = [item for item in self.items if item.id == ident]
        if len(found) != 1:
            return None
        if not found[0].is_open:
            return queue_retire.STATE_FINISHED
        stage = stage_of(found[0].tags)
        return queue_retire.STATE_PUBLISHED if stage and STAGES.index(stage[0]) >= STAGES.index("publish") else queue_retire.STATE_OPEN

    def retire_sweep(self, now: datetime | None = None, worktrees: bool = False) -> str:
        # 164855: agents still active at their item's move were refused then; try them again, at most every RETIRE_EVERY
        began = time.monotonic()
        now  = now or datetime.now().astimezone()
        file = self.paths.out / RETIRE_FILE
        try:
            last = datetime.fromisoformat(json.loads(file.read_text(encoding="utf-8"))["at"])
        except (OSError, ValueError, KeyError, TypeError):
            last = None
        if last is not None and now - last < RETIRE_EVERY:
            return ""
        since  = now - DONE_FOR
        logged = self.moves.closed_at()
        spaces = self.microspaces() if worktrees or any(tag in backlog.REPOS and tag != "arch" for item in self.items for tag in item.tags) else {}
        lines  = []
        for item in self.items:
            if item.is_open:
                lines.append(self._retire(item, stage_of(item.tags), spaces=spaces))
            elif self._closed_when(item, logged) >= since:
                lines.append(self._retire(item, None, finished=True, spaces=spaces))
        if worktrees:
            # the worktrees go first: an item's file stays in the backlog while one is left
            lines += [f"\n{line}" for line in queue_retire.retire_worktrees(self.paths.backlog.parents[1], spaces, self.worktree_state, started=began)]
        else:
            lines += [f"\n{line}" for line in (*refused_worktrees(self), "worktrees: left to the host sweep")]
        lines += [f"\n{line}" for line in self.archive_pass(worktrees)]
        report = [line for each in lines for line in each.splitlines() if line]
        # 123311: a run the sandbox stopped from archiving must not stamp, or it throttles the host's retire for RETIRE_EVERY
        if any(queue_retire.LEFT_TO_HOST in line for line in report):
            return "".join(lines)
        file.parent.mkdir(parents=True, exist_ok=True)
        write_atomically(file, json.dumps({"at": now.isoformat(timespec="seconds"), "lines": report}))
        return "".join(lines)

    def parent_of(self, item: backlog.Item) -> backlog.Item | None:
        wanted = next((tag.removeprefix(PARENT) for tag in item.tags if tag.startswith(PARENT)), None)
        return next((each for each in self.items if each.id == wanted), None) if wanted else None

    @functools.cached_property
    def children(self) -> dict[str, list[backlog.Item]]:
        # 180426: open children by parent id, built once per load (Queues is frozen, so it can't go stale)
        found: dict[str, list[backlog.Item]] = {}
        for each in self.items:
            if each.is_open:
                for tag in dict.fromkeys(each.tags):
                    if tag.startswith(PARENT):
                        found.setdefault(tag.removeprefix(PARENT), []).append(each)
        return found

    def children_of(self, parent: backlog.Item) -> list[backlog.Item]:
        return list(self.children.get(parent.id, ()))

    def is_parent(self, item: backlog.Item) -> bool:
        return bool(self.children_of(item))

    def is_container(self, item: backlog.Item) -> bool:
        """
        112945: a parent that only holds its children; one worked as an item of its own (080246: its own engineer and tester) is judged, advanced and picked like any item.
        Worked means a `bli-ID-SUFFIX` package exists for a stage from code on, in arch or a repo of the item.
        """
        if not self.is_parent(item):
            return False
        if item.full_id not in self.worked:
            import _queue_fill as queue_fill
            import _queue_retire as queue_retire
            root     = self.paths.backlog.parents[1]
            repos    = [tag for tag in item.tags if tag in backlog.REPOS and tag != "arch"]
            spaces   = self.microspaces() if repos else {}  # the address lookup is a subprocess: only an item with another repo's tag needs it
            suffixes = [spec.suffix for stage in STAGES[STAGES.index("code"):] if (spec := queue_fill.STARTS.get(stage)) and spec.suffix]
            homes    = [root, *(spaces[tag] for tag in item.tags if tag in spaces and tag in backlog.REPOS)]
            self.worked[item.full_id] = any(queue_retire.item_agents(item.id, home, suffixes) for home in homes)
        return not self.worked[item.full_id]

    def least_advanced(self, parent: backlog.Item, changed: dict[str, tuple[Queue, str] | None] | None = None) -> tuple[Queue, str] | None:
        changed = changed or {}
        stages  = [stage for each in self.children_of(parent) if (stage := changed[each.full_id] if each.full_id in changed else stage_of(each.tags))]
        if (own := stage_of(parent.tags)) and self.unfiled_repos(parent):
            stages.append(own)
        return earliest(stages)

    def unfiled_repos(self, parent: backlog.Item) -> list[str]:
        # 110047: a repo tag with no child, open or closed, is work still to file; `all` names no repo (053826: arch is split like any repo)
        filed = {tag for each in self.items if f"{PARENT}{parent.id}" in each.tags for tag in each.tags}
        return [tag for tag in parent.tags if tag in backlog.REPOS and tag != "all" and tag not in filed]

    def _sync_parent(self, child: backlog.Item, new: tuple[Queue, str] | None, by: str = BY_MOVE) -> str:
        parent = self.parent_of(child)
        if parent is None or not parent.is_open:
            return ""
        want, have = self.least_advanced(parent, {child.full_id: new}), stage_of(parent.tags)
        if want is None or want == have:
            return ""
        if is_held(parent):
            return f"\n{parent.id}: left at {'-'.join(have) if have else 'no stage'} ({hold_reason(parent)}), its least advanced child is at {'-'.join(want)}"
        backlog.change_tags(self.paths.backlog, parent, add=[f"{want[0]}-{want[1]}"], drop=lambda tag: bool(stage_of([tag])))
        if want[1] != "todo" and parent.status == "todo":
            backlog.set_with_pbl(self.paths.backlog, parent, "status", "doing")
        self._log(parent, f"{have[0]}-{have[1]}" if have else "", f"{want[0]}-{want[1]}", by)
        return f"\n{parent.id}: {have[0] + '-' + have[1] if have else 'no stage'} → {want[0]}-{want[1]} (its least advanced child)"

    def _close_parent(self, child: backlog.Item, final: str) -> str:
        parent = self.parent_of(child)
        if parent is None or not parent.is_open:
            return ""
        others = [each for each in self.items if each.full_id != child.full_id and f"{PARENT}{parent.id}" in each.tags]
        if any(each.is_open for each in others) or self.unfiled_repos(parent):
            return ""
        if is_held(parent):
            self.note(parent.id, f"children all closed, left open ({hold_reason(parent)}); close it with queues.py close {parent.id} once the hold lifts")
            return f"\n{parent.id}: left open ({hold_reason(parent)}), its children are all closed"
        again = self.reloaded()
        if final == "dropped" and all(each.status == "dropped" for each in others):
            return "\n" + again.drop(parent.id)
        return "\n" + again.close(parent.id)

    @redrawn
    @locked
    def split(self, ident: str, repos: Sequence[str]) -> str:
        parent = self._find_open(ident, ", or file a new item for the work")
        if bad := [repo for repo in repos if repo not in backlog.REPOS] or ([] if repos else ["(none)"]):
            raise QueueError(f"split needs repo tags from {', '.join(backlog.REPOS)}, not {' '.join(bad)}")
        kinds  = [tag for tag in parent.tags if tag in backlog.KINDS]
        lines  = []
        have   = {tag for each in self.items if f"{PARENT}{parent.id}" in each.tags for tag in each.tags if tag in backlog.REPOS}
        known  = [(tag, each.path) for each in self.items if f"{PARENT}{parent.id}" in each.tags for tag in each.tags if tag in backlog.REPOS]
        new:   list[tuple[str, Path]] = []
        for repo in repos:
            if repo in have:
                lines.append(f"{repo}: already has a child, skipped")
                continue
            tags  = " ".join(backlog.order_tags([*kinds, repo, f"{PARENT}{parent.id}", "code-todo"]))
            path  = self._file_child(f"{parent.title} ({repo})", parent.priority, tags)
            new.append((repo, path))
            append_plan(path, f"Parent: [{parent.id}]({os.path.relpath(parent.path, path.parent)})")
            append_plan(parent.path, f"Child ({repo}): [{path.name[8:14]}]({os.path.relpath(path, parent.path.parent)})")
            lines.append(f"{path.name[8:14]}: {repo}, code-todo")
        for _, path in new:
            self._tell_siblings(path, [pair for pair in [*known, *new] if pair[1] != path])
        made = len(repos) - len(have & set(repos))
        old  = stage_of(parent.tags)
        want = earliest([*(stage for each in self.children_of(parent) if (stage := stage_of(each.tags))), *[("code", "todo")] * bool(made)]) or old
        if want != old and want:
            backlog.change_tags(self.paths.backlog, parent, add=[f"{want[0]}-{want[1]}"], drop=lambda tag: bool(stage_of([tag])))
        if want[1] != "todo" and parent.status == "todo":
            backlog.set_with_pbl(self.paths.backlog, parent, "status", "doing")
        self._log(parent, f"{old[0]}-{old[1]}" if old else "", "split")
        return "\n".join([f"{parent.id}: split into {made} children, at {'-'.join(want) if want else 'no stage'} (its least advanced child's stage)", *lines]) + self._retire(parent, None, finished=True)

    @staticmethod
    def _tell_siblings(path: Path, siblings: list[tuple[str, Path]]) -> None:
        """
        053826: each new child's Plan names the other children, the merge-order rule and what its code reviewer checks; nothing is written for an only child
        """
        if not siblings:
            return
        links = ", ".join(f"[{each.name[8:14]}]({os.path.relpath(each, path.parent)}) ({repo})" for repo, each in siblings)
        append_plan(path, f"Siblings: {links}")
        append_plan(path, "The parent's design gives the merge order. Mail arch/coord-code before merging, or before a step that needs a sibling's code, if a sibling must merge first.")
        append_plan(path, "Code reviewer: read the siblings' branches where the children meet (a wire type, a copied file, a call across repos), and raise a mismatch with arch/coord-code.")

    def _file_child(self, title: str, priority: str, tags: str) -> Path:
        return backlog.file_with_pbl(self.paths.backlog, "--title", title, "--slug", "-", "--priority", priority, "--tags", tags)

    def lock(self) -> Lock:
        """
        074112: the queue lock, for a caller that reads and writes its own state file beside the queue (queue_fill); never nest it in a locked method
        """
        return Lock(self.paths.out / LOCK_FILE, "fill")

    def _log(self, item: backlog.Item, source: str, target: str, by: str = BY_MOVE, reason: str = "") -> None:
        self.moves.append(Move(datetime.now().astimezone().isoformat(timespec="seconds"), item.full_id, source, target, os.environ.get("MICA_AGENT", "unknown"), by, reason))

    @locked
    def set_control(self, queue: Queue, entrance: str | None = None, limit: str | None = None) -> str:
        if queue == HEAVY:
            raise QueueError("heavy is not a stage: the build queue is set with build-queue set (limit or enforce), on the human's word")
        controls = self.controls.changed(queue, entrance, limit)
        self.paths.controls.parent.mkdir(parents=True, exist_ok=True)
        controls.to_path(self.paths.controls)
        return f"{queue} · {controls.queues[queue].describe()}"

    @locked
    def dial(self, queue: Queue, value: str) -> str:
        """
        164901: the tool turns a stage's limit only within the human's bounds; with no bounds set it turns nothing.
        """
        if queue not in self.controls.bounds:
            raise QueueError(f"no bound is set for {queue}'s limit, so it is the human's to turn (queues.toml [{BOUNDS}.limit])")
        low, high = self.controls.bounds[queue]
        if (new := parse_limit(value)) is None or not low <= new <= high:
            raise QueueError(f"{queue}'s limit may be turned only within {low} to {high}, not {value}")
        return f"{self.set_control(queue, limit=value)} (bound {low} to {high})"

    @locked
    def experiment(self, word: str, args: argparse.Namespace) -> str:
        import _queue_experiments as experiments
        record = experiments.Record.read(self.paths.out / EXPERIMENTS_FILE)
        events = [experiments.Event(datetime.fromisoformat(move.time), move.item, move.source, move.target, move.is_back) for move in self.moves.read()]
        now    = datetime.now().astimezone()
        if word == "start" and None in (args.item, args.measure, args.direction, args.by, args.within):
            raise QueueError("start needs ITEM, --measure, --direction, --by and --within")
        try:
            match word:
                case "start": record.add(experiments.begin(args.item, args.measure, args.direction, args.by, args.within, args.guard, events, now)); return experiments.describe(record.each[-1])
                case "check": return "\n".join(experiments.describe(each) for each in record.check(events, now, args.item)) or "no experiment running"
                case _:       return "\n".join(experiments.describe(each) for each in record.each) or "no experiments"
        except experiments.ExperimentError as error:
            raise QueueError(str(error)) from error

    @locked
    def set_floor(self, queue: Queue, value: str) -> str:
        if queue != HEAVY or not self.controls.pool:
            raise QueueError(f"the disk floor is set with build-queue set --key min-free-gib, on the human's word: queues.py no longer writes it (not {queue})")
        try:
            floor = None if value == "none" else float(value)
        except ValueError:
            floor = -1.0
        if floor is not None and not 0 <= floor < float("inf"):
            raise QueueError(f"min-free-gib is a number of GiB, or none, not {value}")
        extra = {key: each for key, each in self.controls.pool.extra.items() if key != "min-free-gib"}
        pool  = replace(self.controls.pool, extra={**extra, **({} if floor is None else {"min-free-gib": int(floor) if floor == int(floor) else floor})})
        replace(self.controls, pool=pool).to_path(self.paths.controls)
        return f"{HEAVY} · min-free-gib {value}"

    def closed_lately(self) -> list[backlog.Item]:
        since  = datetime.now().astimezone() - DONE_FOR
        logged = self.moves.closed_at()
        return sorted((item for item in self.items if item.status == "done" and self._closed_when(item, logged) >= since), key=sort_key)

    @staticmethod
    def _closed_when(item: backlog.Item, logged: dict[str, datetime]) -> datetime:
        return logged.get(item.full_id) or datetime.fromtimestamp(item.path.stat().st_mtime).astimezone()

    def redraw(self, heat: int | None = HEAT_UNREAD) -> str:
        return self.reloaded().draw(heat)

    def draw_build_chart(self, heat: int | None = HEAT_UNREAD) -> str:
        if not DRAWS:
            return NOT_DRAWN
        if heat == HEAT_UNREAD:
            heat = build_state.read_heat()
        now   = datetime.now().astimezone()
        chart = build_chart.BuildChart.from_state(self.build_state(heat), now.strftime("%Y-%m-%d %H:%M%:z"), now.timestamp(), REPO_COLORS, PRIORITY_COLORS)
        self.paths.out.mkdir(parents=True, exist_ok=True)
        write_atomically(self.paths.out / BUILD_CHART_FILE, chart.to_svg())
        render_png(self.paths.out / BUILD_CHART_FILE)
        return f"wrote {self.paths.out / BUILD_CHART_FILE}"

    def draw(self, heat: int | None = HEAT_UNREAD) -> str:
        if not DRAWS:
            return NOT_DRAWN
        stamp = datetime.now().astimezone().strftime("%Y-%m-%d %H:%M%:z")
        file  = self.paths.out / SNAPSHOT_FILE
        self.paths.out.mkdir(parents=True, exist_ok=True)
        write_atomically(file, json.dumps(Snapshot.from_queues(self, stamp).to_json(), indent=1, ensure_ascii=False) + "\n")
        drawn = Snapshot.from_path(file)
        write_atomically(self.paths.out / "backlog-board.html", replace(Board.from_snapshot(drawn), measures=self.measures_text()).to_html())
        write_atomically(self.paths.out / "backlog-queues.svg", writer_comment() + Chart.from_snapshot(drawn).to_svg())
        write_atomically(self.paths.out / "backlog-queues.html", writer_comment() + Chart.from_snapshot(drawn).to_html())
        render_png(self.paths.out / "backlog-queues.svg")
        self.draw_build_chart(heat)
        return f"wrote {file}, then {self.paths.out / 'backlog-board.html'}, {self.paths.out / 'backlog-queues.svg'}, {self.paths.out / 'backlog-queues.html'} and {self.paths.out / BUILD_CHART_FILE}"

    def item_work(self, ident: str, repos: Path) -> str:
        import _queue_work as queue_work
        item  = self._find(ident)
        moves = [(datetime.fromisoformat(move.time), move.source, move.target) for move in self.moves.of(item.full_id)]
        work  = [*queue_work.commits(repos, item.id), *queue_work.held_slots(self.paths.builds.parent / "slots.jsonl", item.id)]
        return queue_work.report(f"{item.id} {item.title}", moves, lambda tag: stage_of([tag]), work, datetime.now().astimezone())

    def measures(self, repo: Path) -> str:
        import _queue_measures as queue_measures
        moves  = self.moves.read()
        now    = datetime.now().astimezone()
        cutoff = min((datetime.fromisoformat(move.time) for move in moves), default=now)
        flow   = queue_measures.Flow.from_sources(
            queue_measures.history(self.paths.out / MEASURES_CACHE, repo, write_atomically),
            [(datetime.fromisoformat(move.time), move.item, move.source, move.target) for move in moves],
            cutoff,
        )
        return queue_measures.report(queue_measures.weeks(flow, STAGES, lambda tag: stage_of([tag]), now, cutoff))

    def measures_text(self) -> str:
        # the figures are redone when a move was logged since, or after ten minutes: a flag changes no move, and git takes a couple of seconds
        file = self.paths.out / MEASURES_FILE
        if file.exists() and time.time() - file.stat().st_mtime < MEASURES_FOR and (not self.paths.moves.exists() or file.stat().st_mtime >= self.paths.moves.stat().st_mtime):
            return file.read_text(encoding="utf-8").rstrip("\n")
        try:
            text = self.measures(ROOT.parent)
        except (ImportError, OSError, ValueError, subprocess.CalledProcessError) as error:  # ImportError: a copy of the scripts without queue_measures still moves and draws
            return file.read_text(encoding="utf-8").rstrip("\n") if file.exists() else f"measures unavailable: {error}"
        write_atomically(file, text + "\n")
        return text

    def snapshot(self) -> str:
        if not DRAWS:
            return Snapshot.from_queues(self.reloaded(), datetime.now().astimezone().strftime("%Y-%m-%d %H:%M%:z")).summary("the live backlog (not drawn here: arch's sweep draws the snapshot)")
        self.redraw()
        file = self.paths.out / SNAPSHOT_FILE
        return Snapshot.from_path(file).summary(file)

    def migrate(self, dry_run: bool) -> str:
        notes: list[str] = []
        if "immediate" not in self._index_priorities():
            if not dry_run:
                raise QueueError("_index.md's priorities lack immediate: add it first, then migrate")
            notes.append("needs: _index.md's priorities lack immediate")
        for item in (item for item in self.items if item.is_open and (item.wave != "none" or not stage_of(item.tags) or item.status == "waiting")):
            queue, state, waits = (*stage_of(item.tags), False) if stage_of(item.tags) and item.wave == "none" else Migration.target(item)
            flagged      = waits or item.status == "waiting"
            immediate    = item.wave == "immediate"
            notes.append(f"{item.id}: {item.wave} → {queue}-{state}{', priority immediate' * immediate}{', needs-human' * flagged}")
            if item.wave in ("uber", "later") and item.priority in ("top", "high"):
                notes.append(f"  The human: {item.id} is {item.priority} in {item.wave}; it would now start ahead of next items")
            if not dry_run:
                if immediate:
                    backlog.set_with_pbl(self.paths.backlog, item, "priority", "immediate")
                backlog.change_tags(self.paths.backlog, item, add=[f"{queue}-{state}", *[NEEDS] * flagged], drop=lambda tag: tag in backlog.WAVES or bool(backlog.stage_parts(tag)) or bool(stage_of([tag])))
                if wanted := Migration.status_for(item.status, state):
                    backlog.set_with_pbl(self.paths.backlog, item, "status", wanted)
        notes.append("closed items keep their wave tags, as history")
        return "\n".join(notes)

    def _index_priorities(self) -> list[str]:
        index = self.paths.backlog / "_index.md"
        found = PRIORITY_LINE.search(index.read_text(encoding="utf-8")) if index.exists() else None
        return [name.strip() for name in found.group(1).split(",")] if found else []

    def _find(self, ident: str) -> backlog.Item:
        found = [item for item in self.items if item.matches(ident)]
        if not found:  # 015502: resolving a path costs about 76 ms an item, so it is the fallback
            target = Path(ident).resolve()
            found  = [item for item in self.items if item.path == target or item.path.resolve() == target]
        match found:
            case [one]: return one
            case []:    raise QueueError(f"no item {ident}")
            case many:  raise QueueError(f"{ident} matches more than one item: {', '.join(item.full_id for item in many)}; use the 14-digit id")

    def _find_open(self, ident: str, hint: str = "") -> backlog.Item:
        item = self._find(ident)
        if not item.is_open:
            raise QueueError(f"{item.id} is {item.status}: reopen it first (pbl-tools status --id {item.full_id} --set doing){hint}")
        return item

    def note(self, ident: str, text: str) -> str:
        """
        095128: a note takes the item's own lock, never the queue lock, so it waits for no move.
        """
        item  = self._find(ident)
        stamp = datetime.now().astimezone().strftime("%Y-%m-%d %H:%M%:z")
        append_plan(item.path, f"{stamp}: {text}")
        result = f"{item.id}: noted; {item.path.name} sha={hashlib.sha256(item.path.read_bytes()).hexdigest()[:12]}"
        # 022345: inside a held queue lock (push) the enclosing batch commits it; alone it commits at once
        if backlog.TOUCHED is None and self.paths.out / LOCK_FILE not in HELD:
            result = "\n".join([result, *commit_own(self.paths.out, "note", (ident,), "noted", [item.path])])
        return result


class Migration:
    OLD_ORDER: tuple[str, ...] = backlog.STAGES

    @staticmethod
    def status_for(status: str, state: str) -> str:
        """
        The status an item takes: waiting goes, and status follows the first doing.
        """
        match status, state:
            case "waiting", "todo": return "todo"
            case "waiting", _:      return "doing"
            case "todo", "todo":    return ""
            case "todo", _:         return "doing"
        return ""

    @classmethod
    def target(cls, item: backlog.Item) -> tuple[Queue, str, bool]:
        match item.wave:
            case "immediate" | "now": return cls._from_old_tags(item)
            case "next":              return cls._for_next(item)
        return "analyse", "todo", False

    @classmethod
    def _from_old_tags(cls, item: backlog.Item) -> tuple[Queue, str, bool]:
        found = {name: state for tag in item.tags if (parts := backlog.stage_parts(tag)) for name, state in [parts]}
        if not found:
            return "design", "todo", False
        for name in (name for name in cls.OLD_ORDER if name in found):
            if (state := found[name]) != "done":
                if name == "design" and item.designs and not all(item.review_of(design) == "passed" for design in item.designs):
                    return "review-design", "todo", False
                return OLD_TO_NEW[name], state, False
        return "publish", "done", True

    @staticmethod
    def _for_next(item: backlog.Item) -> tuple[Queue, str, bool]:
        if not item.designs:
            return "analyse", "todo", False
        if all(item.review_of(design) == "passed" for design in item.designs):
            return "review-design", "done", True
        return "review-design", "todo", False


@dataclass(frozen=True)
class Entry:
    id:       str
    full_id:  str
    title:    str
    priority: Priority
    status:   str
    repo:     str
    repos:    tuple[str, ...]
    stage:    Queue | None
    state:    str | None
    file:     str
    parent:   str | None              = None
    reasons:  tuple[str, ...]         = ()
    marks:    tuple[tuple[str, str], ...] = ()
    parts:    tuple[str, ...]         = ()

    @property
    def id_and_slug(self) -> str:
        return f"{self.id} {self.file.removesuffix('.md').split('-', 1)[-1]}"

    @classmethod
    def from_item(cls, item: backlog.Item, queues: Queues, reasons: tuple[str, ...], claims: list[Claim]) -> Self:
        stage  = stage_of(item.tags) if item.is_open else None
        parent = queues.parent_of(item)
        marks  = [("↩", f"back from {backs[-1].source.rsplit('-', 1)[0]} · round {len(backs) + 1}")] if (backs := queues.moves.backs(item.full_id)) else []
        marks += [("»", "small: lighter path")] * is_small(item)
        marks += [("∅", "no build: skips build test and build release")] * is_no_build(item)
        marks += [("⧗", f"waiting on {target}") for target in waits_on(item)]
        parts  = tuple(f"{each.id} {' '.join(each_stage)}" for each in queues.children_of(item) if (each_stage := stage_of(each.tags)))
        marks += [("◆", f"parent: {', '.join(parts)}")] * bool(parts)
        marks += [("⚙", "build waiting" if claim.state == "waiting" else "build") for claim in claims if claim.item in (item.id, item.full_id)]
        return cls(
            item.id, item.full_id, item.title, item.priority, item.status, repo_of(item), tuple(tag for tag in item.tags if tag in backlog.REPOS),
            stage[0] if stage else None, stage[1] if stage else None, item.path.name, parent.full_id if parent else None, reasons, tuple(marks), parts,
        )

    @classmethod
    def from_json(cls, data: dict[str, object]) -> Self:
        fields = {key.replace("-", "_"): value for key, value in data.items()}
        return cls(**{**fields, "repos": tuple(fields["repos"]), "reasons": tuple(fields["reasons"]), "marks": tuple(tuple(mark) for mark in fields["marks"]), "parts": tuple(fields.get("parts", ()))})  # type: ignore[arg-type]

    def to_json(self) -> dict[str, object]:
        return {key.replace("_", "-"): list(map(list, value)) if key == "marks" else list(value) if isinstance(value, tuple) else value for key, value in self.__dict__.items()}

    @property
    def is_flagged(self) -> bool:
        return ON_FELIX in self.reasons

    @property
    def is_paused(self) -> bool:
        return PAUSED in self.reasons

    @property
    def is_held(self) -> bool:
        return self.is_flagged or self.is_paused  # 113414: a wait on another item is drawn in the upper chart

    @property
    def label(self) -> str:
        return f"{self.stage} {self.state}".replace("todo", "to do") if self.stage else "no stage"

    @property
    def first_reason(self) -> str:
        return next((reason for reason in FIRST_REASON if reason in self.reasons), "")


@dataclass(frozen=True)
class StageView:
    name:     Queue
    open_for: str
    limit:    int | None
    gate:     str | None
    note:     str
    states:   dict[str, tuple[str, ...]]
    active:   bool = True

    @classmethod
    def from_json(cls, data: dict[str, object]) -> Self:
        return cls(str(data["name"]), str(data["open-for"]), data["limit"], data["gate"], str(data["note"]), {state: tuple(data[state]) for state in STATES}, data.get("active") is not False)  # type: ignore[arg-type]

    def to_json(self) -> dict[str, object]:
        return {"name": self.name, "open-for": self.open_for, "limit": self.limit, "gate": self.gate, "note": self.note, "active": self.active, **{state: list(ids) for state, ids in self.states.items()}}


@dataclass(frozen=True)
class BuildView:
    item:  str
    state: str
    repo:  str


@dataclass(frozen=True)
class Snapshot:
    stamp:   str
    stages:  tuple[StageView, ...]
    items:   dict[str, Entry]
    flagged: tuple[str, ...]
    closed:  tuple[str, ...]
    builds:  tuple[BuildView, ...]
    pulse:   str = ""

    @classmethod
    def from_queues(cls, queues: Queues, stamp: str) -> Self:
        claims  = queues.claims()
        running = {number for claim in claims if claim.state != "waiting" for number in claim.named}
        queued  = {number for claim in claims if claim.state == "waiting" for number in claim.named}
        below   = queues.below_gate()
        stages  = tuple(StageView(queue, (control := queues.controls.queues[queue]).open_for, control.cap, control.short_gate, cls._note(control), {state: tuple(item.full_id for item in queues.members(queue, state)) for state in STATES}, control.active) for queue in STAGES)
        flagged = sorted((item for item in queues.items if item.is_open and is_waiting_on_felix(item)), key=sort_key)
        lately  = queues.closed_lately()
        shown   = {item.full_id: item for item in (*(item for queue in STAGES for item in queues.members(queue)), *flagged, *lately)}
        shown  |= {parent.full_id: parent for item in list(shown.values()) if (parent := queues.parent_of(item))}
        reasons = lambda item: cls._reasons(item, item.full_id in below, {item.id, item.full_id}, running, queued, queues.off, queues.is_parent(item))
        items   = {full_id: Entry.from_item(item, queues, reasons(item), claims) for full_id, item in sorted(shown.items())}
        builds  = tuple(BuildView(claim.item, claim.state, queues.claim_repo(claim)) for claim in claims)
        return cls(stamp, stages, items, tuple(item.full_id for item in flagged), tuple(item.full_id for item in lately), builds, cls._pulse(queues, claims))

    @staticmethod
    def _pulse(queues: Queues, claims: list[Claim]) -> str:
        # 093539: one line to glance at; ready but idle 0 means everything goes as fast as it can
        now          = datetime.now().astimezone()
        idle, oldest = queues.idle(now)
        limit        = queues.build_state().controls.limit
        held         = sum(claim.state != "waiting" for claim in claims)
        ready        = f"ready but idle: {idle}" + (f" (oldest {oldest} min)" if idle else "")
        builds       = f"builds: held {held}" + (", no limit" if limit is None else f" of {limit}") + f", waiting {len(claims) - held}"
        return f"data as of {now:%H:%M} · {ready} · {builds}"

    @staticmethod
    def _reasons(item: backlog.Item, below: bool, names: set[str], running: set[str], queued: set[str], off: frozenset[Queue] = frozenset(), parent: bool = False) -> tuple[str, ...]:
        stage    = stage_of(item.tags) if item.is_open else None
        stage    = stage if stage and stage[0] in BUILD_STAGES else None
        building = bool(stage and names & running)
        waits    = bool(stage and not building and not is_held(item) and names & queued)
        breach   = column_breach(item, below, off, parent)
        return (*[ON_FELIX] * is_waiting_on_felix(item), *[PAUSED] * is_paused(item), *[WAITING] * is_waiting(item), *[BELOW] * below, *[BUILDING] * building, *[TEST_WAIT if stage and stage[0] == "test" else BUILD_WAIT] * waits, *(breach[:1] if breach else ()))

    @staticmethod
    def _note(control: Control) -> str:
        # 133537: the board's note spells the threshold out ("open for immediate only"), as `queues.py show` does
        return "off · " * (not control.active) + (control.gate or FULLY_OPEN) + (f" · limit {control.cap}" if control.cap is not None else "")

    @classmethod
    def from_path(cls, path: Path) -> Self:
        return cls.from_json(json.loads(path.read_text(encoding="utf-8")))

    @classmethod
    def from_json(cls, data: dict[str, object]) -> Self:
        return cls(
            str(data["stamp"]),
            tuple(StageView.from_json(stage) for stage in data["stages"]),  # type: ignore[attr-defined]
            {full_id: Entry.from_json(entry) for full_id, entry in data["items"].items()},  # type: ignore[attr-defined]
            tuple(data["waiting-on-felix"]),  # type: ignore[arg-type]
            tuple(data["closed-last-day"]),  # type: ignore[arg-type]
            tuple(BuildView(**build) for build in data["builds"]),  # type: ignore[attr-defined]
            str(data.get("pulse", "")),
        )

    def to_json(self) -> dict[str, object]:
        return {
            "stamp":            self.stamp,
            "reasons":          [ON_FELIX, PAUSED, WAITING, BELOW, BUILDING, BUILD_WAIT, TEST_WAIT, *BREACHES],
            "stages":           [stage.to_json() for stage in self.stages],
            "waiting-on-felix": list(self.flagged),
            "closed-last-day":  list(self.closed),
            "builds":           [build.__dict__ for build in self.builds],
            "pulse":            self.pulse,
            "items":            {full_id: entry.to_json() for full_id, entry in self.items.items()},
        }

    def stage(self, name: Queue) -> StageView:
        return next(stage for stage in self.stages if stage.name == name)

    def entries(self, ids: Sequence[str]) -> list[Entry]:
        return [self.items[full_id] for full_id in ids]

    def summary(self, file: Path | str) -> str:
        lines = [f"as of {self.stamp}, from {file}"]
        lines += [f"{stage.name:<16} " + " · ".join(self._state_summary(stage, state) for state in STATES) for stage in self.stages]
        lines += ["builds: " + (", ".join(f"{build.item} {'waiting' if build.state == 'waiting' else 'building'}" for build in self.builds) or "none")]
        breaks = Counter(reason for entry in self.items.values() for reason in entry.reasons if reason in BREACHES)
        lines += [f"in the wrong column: {', '.join(f'{breaks[reason]} {reason}' for reason in BREACHES if breaks[reason])}: queues.py check"] if breaks else []
        return "\n".join(lines)

    def drawn_held(self, entry: Entry) -> bool:
        # 113414: a wait on another item sits in the upper chart (the human, 2026-12-18 13:33); only a pause or the human's flag draws held
        return self.hold_of(entry) not in ("", WAITING)

    def hold_of(self, entry: Entry) -> str:
        # 013621: a part is drawn held when it or any ancestor is; hatching is only a picture, a held parent does not block its parts
        seen = set()
        while entry and entry.full_id not in seen:
            if hold := next((reason for reason in HELD_REASONS if reason in entry.reasons), ""):
                return hold
            seen.add(entry.full_id)
            entry = self.items.get(entry.parent) if entry.parent else None
        return ""

    def _state_summary(self, stage: StageView, state: str) -> str:
        entries = [entry for entry in self.entries(stage.states[state]) if not entry.parts]
        counts  = Counter(entry.first_reason if entry.is_held else self.hold_of(entry) or entry.first_reason for entry in entries)
        parts   = [f"{counts[reason]} {reason or FREE_WORDS[state]}" for reason in ("", *FIRST_REASON) if counts[reason]]
        return f"{'to do' if state == 'todo' else state} {len(entries)}" + (f" ({', '.join(parts)})" if parts else "")


@dataclass(frozen=True)
class Board:
    stamp:   str
    legend:  tuple[str, ...]
    waiting: tuple[Count, tuple[str, ...]]
    columns: tuple[tuple[str, str, tuple[tuple[Count, str], ...]], ...]
    closed:  str
    builds:  tuple[str, ...]
    panels:  tuple[str, ...] = ()
    measures: str = ""

    @classmethod
    def from_queues(cls, queues: Queues, stamp: str) -> Self:
        return cls.from_snapshot(Snapshot.from_queues(queues, stamp))

    @classmethod
    def from_snapshot(cls, snap: Snapshot) -> Self:
        columns = tuple((stage.name, stage.note, tuple((len(stage.states[state]), cls._cards(snap, stage, state)) for state in STATES)) for stage in snap.stages)
        flagged = snap.entries(snap.flagged)
        builds  = tuple(cls._build(build) for build in snap.builds)
        panels  = tuple(cls._panel(entry) for _, entry in sorted(snap.items.items()))
        present = {entry.repo for entry in snap.items.values()} | {build.repo for build in snap.builds}
        legend  = tuple(repo for repo in (*REPO_COLORS, SEVERAL) if repo in present)
        return cls(snap.stamp, legend, (len(flagged), cls._strip(flagged, snap)), columns, cls._chips(snap.entries(snap.closed), snap), builds, panels)

    @staticmethod
    def _color(repo: str) -> str:
        return REPO_COLORS.get(repo, "#8e8e93")

    @classmethod
    def _strip(cls, entries: list[Entry], snap: Snapshot) -> tuple[str, ...]:
        order  = [f"{queue} {state}".replace("todo", "to do") for queue in STAGES for state in STATES]
        labels = sorted({entry.label for entry in entries}, key=lambda label: order.index(label) if label in order else len(order))
        return tuple(f'<div class="row"><h3>{html.escape(label)}</h3>{cls._chips([entry for entry in entries if entry.label == label], snap)}</div>' for label in labels)

    @classmethod
    def _cards(cls, snap: Snapshot, stage: StageView, state: str) -> str:
        entries = snap.entries(stage.states[state])
        if state != "todo" or not stage.gate:
            return cls._chips(entries, snap)
        above = [entry for entry in entries if BELOW not in entry.reasons]
        below = [entry for entry in entries if BELOW in entry.reasons]
        return cls._chips(above, snap) + (f'<div class="gate">+{len(below)} below the gate</div>{cls._chips(below, snap)}' if below else "")

    @classmethod
    def _chips(cls, entries: list[Entry], snap: Snapshot) -> str:
        groups: dict[str, list[str]] = {}
        for entry in entries:
            parent = snap.items.get(entry.parent) if entry.parent else None
            groups.setdefault(cls._chip(parent, snap) if parent else "", []).append(cls._chip(entry, snap))
        return '<div class="chips">' + "".join((f'<span class="group">{head}{"".join(chips)}</span>' if head else "".join(chips)) for head, chips in groups.items()) + "</div>"

    @classmethod
    def _build(cls, build: BuildView) -> str:
        return f'<div class="row"><span class="chip" style="--repo:{cls._color(build.repo)}">{html.escape(build.item)}</span><span class="note">{"waiting" if build.state == "waiting" else "building"}</span></div>'

    @classmethod
    def _chip(cls, entry: Entry, snap: Snapshot) -> str:
        hold  = snap.hold_of(entry)
        look  = " waiting" * (hold == ON_FELIX) + " held" * (hold == PAUSED) + " waits" * (hold == WAITING)
        marks = "".join(f'<small class="{"back" if sign == "↩" else "mark"}">{sign}</small>' for sign, _ in entry.marks)
        return f'<a class="chip{look}" style="--repo:{cls._color(entry.repo)}" href="#i{entry.full_id}" title="{html.escape(entry.title, quote=True)}">{entry.id}{marks}</a>'

    @classmethod
    def _panel(cls, entry: Entry) -> str:
        repos = " ".join(f'<span class="repo" style="color:{cls._color(tag)}">{tag}</span>' for tag in entry.repos)
        words = [ON_FELIX] * entry.is_flagged + [PAUSED] * entry.is_paused + [text for _, text in entry.marks]
        where = entry.label if entry.stage else entry.status
        return (
            f'<div class="info" id="i{entry.full_id}"><b>{entry.id}</b> {html.escape(entry.title)}<br>'
            f'<span class="p">{entry.priority}</span> · {html.escape(where)} {repos}'
            f'{"<br>" + html.escape(" · ".join(words)) if words else ""}<br>'
            f'<a href="../product-backlog/{entry.file}">open the item</a> · <a href="#">close</a></div>'
        )

    def to_html(self) -> str:
        head   = f'<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Backlog board</title><style>{BOARD_CSS}</style>'
        top    = f'<header><h1>Backlog board</h1><span class="stamp">as of {html.escape(self.stamp)}</span></header>'
        legend = "".join(f'<span><i style="background:{self._color(repo)}"></i>{html.escape(repo)}</span>' for repo in self.legend)
        marks  = '<span><b class="ring"></b>waiting on the human</span><span><b class="faded"></b>paused</span><span><b>⧗</b>waiting on an item</span><span><b class="dash"></b>gate</span><span><b>»</b>small: lighter path</span>'
        count, rows = self.waiting
        strip  = f'<section class="strip"><h2>Waiting on the human <span class="stamp">{count}</span></h2>{"".join(rows)}</section>'
        labels = {"todo": "to do", "doing": "doing", "done": "done"}
        stages = "".join(
            f'<section class="stage{" review" * name.startswith("review-")}"><h2>{html.escape(name.replace("-", " "))}</h2><p class="note">{html.escape(note)}</p>'
            + "".join(f'<h3><i style="background:{Chart.FILLS[state]}"></i>{labels[state]} <span>{count}</span></h3>{cards}' for state, (count, cards) in zip(STATES, states))
            + "</section>"
            for name, note, states in self.columns
        )
        closed = f'<section class="stage"><h2>closed · last day</h2>{self.closed}</section>'
        build  = f'<section class="stage"><h2>build</h2>{"".join(self.builds)}</section>'
        flow   = f'<section class="strip"><h2>Flow, by week</h2><pre>{html.escape(self.measures)}</pre></section>' if self.measures else ""
        return f'<!doctype html><html><head>{head}</head><body>{top}<div class="legend">{legend}{marks}</div>{strip}<main>{stages}{closed}{build}</main>{flow}{"".join(self.panels)}</body></html>\n'


BOARD_CSS = (
    "body{background:#1c1c1e;color:#f2f2f7;font:13px -apple-system,Helvetica,Arial,sans-serif;margin:16px}"
    "header{display:flex;gap:4px 12px;align-items:baseline;justify-content:space-between}h1{font-size:20px;font-weight:600;margin:0}.stamp{color:#8e8e93;font-size:12px}"
    ".legend{display:flex;flex-wrap:wrap;gap:4px 14px;margin:10px 0 14px;color:#aeaeb2;font-size:12px}.legend i{display:inline-block;width:10px;height:10px;border-radius:2px;margin-right:5px}"
    ".legend b{display:inline-block;width:18px;height:12px;border-radius:3px;margin-right:5px;vertical-align:-2px;background:#3a3a3c}.legend .ring{position:relative}"
    '.legend .ring::after{content:"";position:absolute;top:-2px;right:-2px;width:6px;height:6px;border-radius:50%;background:#f2f2f7}.legend .faded{background:#636366}'
    ".legend .dash{height:0;background:none;border-top:2px dashed #ff9f0a;vertical-align:3px}"
    ".strip{background:#2c2c2e;border-radius:10px;padding:10px 12px;margin-bottom:14px}.strip h2{margin-bottom:6px}.row{display:flex;gap:10px;align-items:flex-start;margin:4px 0}"
    ".row h3{width:120px;flex:none;margin:3px 0}.row .chips{flex:1;min-width:0}"
    "@media (max-width:600px){body{margin:10px}.row{display:block}.row h3{width:auto}header{flex-wrap:wrap}}"
    "main{display:flex;gap:10px;overflow-x:auto;align-items:flex-start}"
    "section.stage{flex:none;width:176px;background:#2c2c2e;border-radius:10px;padding:10px}section.review{width:132px;margin-left:-4px}"
    "h2{font-size:14px;font-weight:600;margin:0}.note{color:#8e8e93;font-size:11px;margin:2px 0 8px}"
    "h3{font-size:11px;font-weight:500;color:#aeaeb2;margin:10px 0 5px}h3 i{display:inline-block;width:12px;height:3px;border-radius:1px;margin-right:6px;vertical-align:3px}h3 span{color:#8e8e93}"
    ".chips{display:flex;flex-wrap:wrap;gap:4px}"
    ".chip{background:#3a3a3c;color:#f2f2f7;border-radius:4px;padding:2px 5px 2px 7px;font:11px ui-monospace,Menlo,monospace;text-decoration:none;box-shadow:inset 3px 0 0 var(--repo);position:relative}"
    '.chip.waiting::after{content:"";position:absolute;top:-2px;right:-2px;width:6px;height:6px;border-radius:50%;background:#f2f2f7;box-shadow:0 0 0 1.5px #1c1c1e}.chip.held,.chip.waits{background:#636366;box-shadow:inset 3px 0 0 color-mix(in srgb,var(--repo) 45%,#fff)}.chip.waits{outline:1px dashed var(--repo)}.strip .chip.waiting::after{display:none}'
    ".gate{border-top:2px dashed #ff9f0a;color:#ff9f0a;font-size:11px;margin:8px 0 5px;padding-top:3px}"
    ".group{display:flex;flex-wrap:wrap;gap:4px;width:100%;border-left:3px solid #636366;padding-left:4px}small{font-size:9px;margin-left:2px}.p{color:#98989d}.back{color:#ff453a}"
    ".info{display:none;position:fixed;bottom:12px;left:12px;right:12px;background:#3a3a3c;border:1px solid #636366;border-radius:6px;padding:10px;font-size:14px}.info:target{display:block}.info a{color:#0a84ff}"
)


def repo_of(item: backlog.Item) -> str:
    repos = [tag for tag in item.tags if tag in backlog.REPOS]
    return repos[0] if len(repos) == 1 and repos[0] in REPO_COLORS else SEVERAL


@dataclass(frozen=True)
class Column:
    name:   str
    counts: tuple[Counter[str], ...]
    gate:   str | None
    below:  Counter[str] = field(default_factory=Counter)
    held:   tuple[Counter[str], ...] = (Counter(), Counter(), Counter())
    limit:    int | None = None
    active:   bool = True
    items:    dict[tuple[Index, str, str], tuple[str, ...]] = field(default_factory=dict)

    @property
    def entrance_words(self) -> list[str]:
        if not self.active:
            return ["off"]
        gate  = self.gate or ""
        words = gate.removesuffix(" +") + " and above" if gate.endswith(" +") else gate + " only" * (gate == "immediate")
        # 150005: the threshold keeps line one, even when empty, so the limit is always line two
        return [*[words] * bool(gate or self.limit is not None), *[f"limit {self.limit}"] * (self.limit is not None)]

    @property
    def total(self) -> Count:
        return sum(sum(counter.values()) for counter in (*self.counts, *self.held, self.below))


@dataclass(frozen=True)
class Chart:
    stamp:    str
    columns:  tuple[Column, ...]
    pulse:    str = ""

    PLOT:    ClassVar[int]      = 400
    ROOT:    ClassVar[int]      = 428
    CANVAS:  ClassVar[int]      = 486
    TOP:     ClassVar[int]      = 100
    STEP:    ClassVar[int]      = 10
    BRACKET: ClassVar[int]      = 26
    WIDTH:   ClassVar[int]      = 14
    SLICE:   ClassVar[int]      = 12
    GAP:     ClassVar[int]      = 10
    EDGE:    ClassVar[int]      = 8
    FILLS:   ClassVar[dict[str, str]] = {"todo": "#636366", "doing": "#0a84ff", "done": "#30d158"}
    BACK:    ClassVar[str]      = "#1c1c1e"
    SHUT:    ClassVar[str]      = "shut"
    LINE:    ClassVar[int]      = 11
    CHAR:    ClassVar[float]    = 4.9

    @classmethod
    def from_queues(cls, queues: Queues, stamp: str) -> Self:
        return cls.from_snapshot(Snapshot.from_queues(queues, stamp))

    @classmethod
    def from_snapshot(cls, snap: Snapshot) -> Self:
        closed = Column(CLOSED, (Counter(), Counter(), Counter()), None)
        return cls(snap.stamp, (*(cls._column(snap, stage) for stage in snap.stages), closed), snap.pulse)

    @staticmethod
    def _column(snap: Snapshot, stage: StageView) -> Column:
        ranked   = lambda entries: Counter(entry.priority for entry in entries)
        states   = {state: [entry for entry in snap.entries(stage.states[state]) if not entry.parts] for state in STATES}
        above    = {state: [entry for entry in entries if BELOW not in entry.reasons] for state, entries in states.items()}
        below    = [entry for entry in states["todo"] if BELOW in entry.reasons]
        counts   = tuple(ranked([entry for entry in above[state] if not snap.drawn_held(entry)]) for state in STATES)
        held     = tuple(ranked([entry for entry in above[state] if snap.drawn_held(entry)]) for state in STATES)
        return Column(stage.name, counts, stage.gate, ranked(below), held, limit=stage.limit, active=stage.active, items=Chart._items(snap, above, below))

    @staticmethod
    def _items(snap: Snapshot, above: dict[str, list[Entry]], below: list[Entry]) -> dict[tuple[Index, str, str], tuple[str, ...]]:
        # The human, 2026-12-13 17:02: a click on a bar's segment lists its items, so each segment keeps their labels
        def mark(entry: Entry) -> str:
            return "held" if snap.drawn_held(entry) else ""
        keyed  = [((0, "below", entry.priority), entry) for entry in below]
        keyed += [((index, mark(entry), entry.priority), entry) for index, state in enumerate(STATES) for entry in above[state]]
        items: dict[tuple[Index, str, str], list[str]] = {}
        for key, entry in keyed:
            items.setdefault(key, []).append(entry.id_and_slug)
        return {key: tuple(labels) for key, labels in items.items()}

    def to_svg(self) -> str:
        # The human, 2026-12-17 18:17 (175509): two charts, one above the other: active items on top, the cross-hatched (paused and waiting) below
        width  = self._right() + 14
        parts  = [self.panel(), f'<g transform="translate(0,{self.HEIGHT})">{self.panel(lower=True)}</g>']
        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{self.TOTAL}" viewBox="0 0 {width} {self.TOTAL}" font-family="-apple-system, Helvetica, Arial, sans-serif">'
            '<style>.stamp{fill:#8e8e93;font-size:8px}'
            '.axis{fill:#8e8e93;font-size:8px}.label{fill:#aeaeb2;font-size:10px;text-anchor:middle}'
            '.macro{fill:#aeaeb2;font-size:10px;text-anchor:middle}.count{font-size:8px;text-anchor:middle}text{pointer-events:none}.entrance{fill:#8e8e93;font-size:7px;text-anchor:middle}.off{fill:#636366}'
            '.pop:target{display:inline}.pop text{fill:#d1d1d6;font-size:8px}.pop .head{fill:#ffffff;font-size:9px}.pop .row{font-family:ui-monospace,Menlo,monospace}.shut{cursor:default}</style>'
            f'{self._defs(width)}<a href="#{self.SHUT}" class="shut"><rect width="{width}" height="{self.TOTAL}" fill="{self.BACK}" rx="10"/></a>{"".join(parts)}</svg>\n'
        )

    def to_html(self) -> str:
        # the same chart, inline, scaled to fill the window; its pop-ups are the svg's own :target ones, so no script
        return (
            '<!DOCTYPE html>\n<html lang="en"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width, initial-scale=1"><title>Backlog queues</title>'
            f'<style>html,body{{margin:0;height:100%;overflow:hidden;background:{self.BACK}}}svg{{display:block;width:100vw;height:100vh}}</style>'
            f'</head><body>{self.to_svg()}</body></html>\n'
        )

    def _right(self) -> int:
        last = self._placed(self.columns)[-1]
        return last[2] + len(last[0].counts) * (self.WIDTH + 2) - 2 + self.GAP

    def panel(self, lower: bool = False) -> str:
        none    = lambda: (Counter(), Counter(), Counter())
        marked  = lambda column, held: {key: labels for key, labels in column.items.items() if (key[1] == "held") == held}
        columns = tuple(replace(column, counts=none(), below=Counter(), items=marked(column, True)) if lower else replace(column, held=none(), items=marked(column, False)) for column in self.columns)
        right   = self._right()
        placed  = self._placed(columns)
        width   = right + 14
        parts   = [self._grid(self.left, right), self._scale(self.left, "end", -4), self._caption() if lower else self._stamp()]
        parts += [self._divider(x, column.name in MACRO_STARTS) for column, index, x in placed if index]
        parts += [self._brackets(placed)]
        parts += [self._stage(column, x, lower) for column, _, x in placed]
        parts += [self._popups(placed, width)]
        return "".join(parts)

    def _caption(self) -> str:
        return f'<text x="{self.EDGE + 4}" y="{self.HEIGHT - 9}" class="stamp">paused and waiting items (cross-hatched)</text>'

    def _defs(self, width: int) -> str:
        clip  = f'<clipPath id="plot"><rect x="0" y="{self.BASE - self.PLOT}" width="{width}" height="{self.PLOT + 20}"/></clipPath>'
        hatch = f'<pattern id="hatch" width="4" height="4" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><line x1="0" y1="0" x2="0" y2="4" stroke="{self.BACK}" stroke-width="1.2"/></pattern>'
        return f"<defs>{clip}{hatch}</defs>"

    def _brackets(self, placed: list[tuple[Column, int, int]]) -> str:
        spans = {column.name: (x, x + len(column.counts) * (self.WIDTH + 2) - 2) for column, _, x in placed}
        y     = self.BASE - self.PLOT - 20
        parts: list[str] = []
        for name, stages in MACRO_STAGES.items():
            if ends := [spans[stage] for stage in stages if stage in spans]:
                left, right = ends[0][0] - 4, ends[-1][1] + 4
                parts.append(f'<path d="M{left} {y + 5}V{y}H{right}V{y + 5}" fill="none" {BARRIER}/><text x="{(left + right) / 2}" y="{y - 5}" class="macro">{escape(name)}</text>')
        return "".join(parts)

    def _placed(self, columns: tuple[Column, ...]) -> list[tuple[Column, int, int]]:
        placed: list[tuple[Column, int, int]] = []
        x = self.left + self.GAP
        for index, column in enumerate(columns):
            x += 22 * bool(index)
            placed.append((column, index, x))
            x += len(column.counts) * (self.WIDTH + 2) - 2
        return placed

    def _divider(self, x: int, macro: bool) -> str:
        look = BARRIER if macro else 'stroke="#3a3a3c" stroke-width="1"'
        return f'<line x1="{x - 11}" y1="{self.BASE - self.PLOT}" x2="{x - 11}" y2="{self.BASE + 8}" {look}/>'

    @property
    def BASE(self) -> int:
        return self.ROOT + self.BRACKET

    @property
    def HEIGHT(self) -> int:
        return self.CANVAS + self.BRACKET

    @property
    def TOTAL(self) -> int:
        return 2 * self.HEIGHT

    @property
    def step(self) -> Count:
        return self.STEP

    @property
    def top(self) -> Count:
        return self.TOP

    @property
    def unit(self) -> Pixels:
        return self.PLOT / self.top

    @property
    def label_width(self) -> int:
        return 5 * len(str(self.top))

    @property
    def left(self) -> int:
        return self.EDGE + self.label_width + 6

    def _scale(self, x: float, anchor: str, tick: int) -> str:
        ticks = "".join(f'<line x1="{x}" y1="{y}" x2="{x + tick}" y2="{y}" stroke="#48484a" stroke-width="1"/><text x="{x + 1.5 * tick}" y="{y + 3}" class="axis" text-anchor="{anchor}">{value}</text>' for value, y in ((value, self.BASE - value * self.unit) for value in range(0, self.top + 1, self.step)))
        return f'<line x1="{x}" y1="{self.BASE - self.PLOT}" x2="{x}" y2="{self.BASE}" stroke="#48484a" stroke-width="1"/>{ticks}'

    def _grid(self, left: int, right: int) -> str:
        return "".join(f'<line x1="{left}" y1="{self.BASE - value * self.unit}" x2="{right}" y2="{self.BASE - value * self.unit}" stroke="#2c2c2e" stroke-width="1"/>' for value in range(self.step, self.top + 1, self.step))

    def _stamp(self) -> str:
        return f'<text x="{self.EDGE + 4}" y="{self.HEIGHT - 9}" class="stamp">{escape(self.pulse or self.stamp)}</text>'

    def _stage(self, column: Column, x: int, lower: bool = False) -> str:
        span   = len(column.counts) * (self.WIDTH + 2) - 2
        words  = column.name.replace("-", " ").split(" ", 1)
        dim    = "" if column.active else " off"
        parts  = [f'<text x="{x + span / 2}" y="{self.BASE + 18 + 12 * line}" class="label{dim}">{escape(word)}</text>' for line, word in enumerate(words)]
        parts += [f'<text x="{x + span / 2}" y="{self.BASE - self.PLOT - 10 + 8 * line}" class="entrance{dim}">{escape(text)}</text>' for line, text in enumerate(column.entrance_words) if text and not lower]
        for index, state in enumerate(STATES):
            count, below, held = self._layers(column, index)
            items = {(mark, priority): labels for (at, mark, priority), labels in column.items.items() if at == index}
            left = x + index * (self.WIDTH + 2)
            if index == 1 and column.active and column.limit is not None and not lower:
                parts.append(self._bar(left, float(self.BASE - min(column.limit * self.unit, self.PLOT) - 2), "limit"))
            parts.append(self._column_svg(column.name, state, count, left, below, column.gate is not None and index == 0, held, items))
        return "".join(parts) if column.active else f'<g opacity="0.4">{"".join(parts)}</g>'

    @staticmethod
    def _layers(column: Column, index: Index) -> tuple[Counter[str], Counter[str], Counter[str]]:
        first = index == 0
        return column.counts[index], column.below if first else Counter(), column.held[index]

    @staticmethod
    def _anchor(queue: str, state: str, priority: str, mark: str) -> str:
        return f"pop-{queue}-{state}-{priority}-{mark or 'free'}"

    def _popups(self, placed: list[tuple[Column, int, int]], width: int) -> str:
        # drawn last, so a pop-up lies over every bar; CSS :target shows one, since the viewers run no script
        parts: list[str] = []
        for column, _, x in placed:
            for index, state in enumerate(STATES):
                order, _ = self._order(*self._layers(column, index))
                spans, _ = self._stack([number for _, number, _ in order])
                left     = x + index * (self.WIDTH + 2)
                parts   += [
                    self._popup(column.name, state, priority, mark, labels, left, self.BASE - (bottom + height), height, width)
                    for (priority, _, mark), (bottom, height) in zip(order, spans) if (labels := column.items.get((index, mark, priority)))
                ]
        return "".join(parts)

    def _popup(self, queue: str, state: str, priority: str, mark: str, labels: tuple[str, ...], x: int, top: Pixels, height: Pixels, width: int) -> str:
        heading = f"{queue} {state} · {priority}{' ' + mark if mark else ''} · {len(labels)}"
        rows    = max(1, (self.HEIGHT - 40) // self.LINE - 1)
        groups  = [labels[start:start + rows] for start in range(0, len(labels), rows)]
        across  = max(len(label) for label in labels) * self.CHAR + 14
        box_w   = max(len(heading) * self.CHAR + 16, across * len(groups))
        box_h   = self.LINE * (len(groups[0]) + 1) + 12
        box_y   = min(max(4.0, top + height / 2 - box_h / 2), self.HEIGHT - 4 - box_h)
        right   = x + self.WIDTH + 14
        box_x   = max(4.0, min(right if right + box_w <= width - 4 else x - 14 - box_w, width - 4 - box_w))
        near, edge = (box_x, x + self.WIDTH) if box_x >= x else (box_x + box_w, x)
        color   = PRIORITY_COLORS[priority]
        wedge   = f'<path d="M{edge} {top}L{near} {box_y}V{box_y + box_h}L{edge} {top + height - 1}Z" fill="{color}2e" stroke="{color}b3" stroke-width="1"/>'
        ring    = f'<rect x="{x - 1}" y="{top - 1}" width="{self.WIDTH + 2}" height="{height + 1}" rx="2" fill="none" stroke="#f2f2f7" stroke-width="1"/>'
        box     = f'<rect x="{box_x}" y="{box_y}" width="{box_w}" height="{box_h}" rx="6" fill="#2c2c2e" stroke="{color}" stroke-width="1.5"/>'
        head    = f'<text x="{box_x + 8}" y="{box_y + 14}" class="head">{escape(heading)}</text>'
        lines   = "".join(
            f'<text x="{box_x + 8 + across * column}" y="{box_y + 14 + self.LINE * (row + 1)}" class="row">{escape(label)}</text>'
            for column, group in enumerate(groups) for row, label in enumerate(group)
        )
        return f'<a href="#{self.SHUT}" id="{self._anchor(queue, state, priority, mark)}" class="pop" display="none">{wedge}{ring}{box}{head}{lines}</a>'

    @staticmethod
    def _order(count: Counter[str], below: Counter[str], held: Counter[str]) -> tuple[list[tuple[str, Count, str]], Count]:
        order   = [(priority, below[priority], "below") for priority in reversed(PRIORITIES) if below[priority]]
        kept   = len(order)
        # The human, 2026-12-06 21:19: priority first, top down, with each priority's held items just below its moving ones (131908)
        order += [(priority, number, mark) for priority in reversed(PRIORITIES) for number, mark in ((held[priority], "held"), (count[priority], "")) if number]
        return order, kept

    def _stack(self, numbers: list[Count]) -> tuple[list[tuple[Pixels, Pixels]], Index | None]:
        heights = [number * self.unit for number in numbers]
        tops    = list(accumulate(heights))
        spans   = [(top - height, height) for top, height in zip(tops, heights)]
        if not tops or tops[-1] <= self.PLOT:
            return spans, None
        # The human, 2026-12-06 20:29: cut the segment that crosses the top short, leaving a slice for each segment above it (122456);
        # a lower segment is cut instead when the slices need its room
        cut  = next(index for index, top in enumerate(tops) if top + self.SLICE * (len(tops) - 1 - index) > self.PLOT)
        roof = float(self.PLOT - self.SLICE * (len(tops) - 1 - cut))
        return spans[:cut] + [(spans[cut][0], roof - spans[cut][0])] + [(roof + self.SLICE * step, float(self.SLICE)) for step in range(len(tops) - 1 - cut)], cut

    def _fit(self, mark: str, number: Count) -> str:
        # an outlined bar's stroke leaves WIDTH - 1.5 clear inside; a count of 3 digits or more is squeezed to fit
        return f' textLength="{self.WIDTH - 3}" lengthAdjust="spacingAndGlyphs"' if mark == "below" and len(str(number)) >= 3 else ""

    def _column_svg(self, queue: str, state: str, count: Counter[str], x: int, below: Counter[str], gated: bool, held: Counter[str] | None = None, items: dict[tuple[str, str], tuple[str, ...]] | None = None) -> str:
        held        = held or Counter()
        items       = items or {}
        total       = sum(count.values()) + sum(below.values()) + sum(held.values())
        order, kept = self._order(count, below, held)
        spans, cut  = self._stack([number for _, number, _ in order])
        parts: list[str] = [f'<rect x="{x}" y="{self.BASE + 1}" width="{self.WIDTH}" height="2" rx="1" fill="#48484a"/>']
        for (priority, number, mark), (bottom, height) in zip(order, spans):
            words = {"held": " held, waiting on the human or paused", "below": f" {BELOW}: blocked until the gate opens"}.get(mark, "")
            shape = f'x="{x}" y="{self.BASE - (bottom + height)}" width="{self.WIDTH}" height="{height - 1}" rx="1.5"'
            title = f"<title>{escape(queue)} {state}: {escape(priority)} {number}{words} (column total {total})</title>"
            match mark:
                case "held":  drawn = f'<rect {shape} fill="{PRIORITY_COLORS[priority]}"/><rect {shape} fill="url(#hatch)">{title}</rect>'
                case "below": drawn = f'<rect {shape} fill="none" stroke="{PRIORITY_COLORS[priority]}" stroke-width="1.5" pointer-events="all">{title}</rect>'
                case _:       drawn = f'<rect {shape} fill="{PRIORITY_COLORS[priority]}">{title}</rect>'
            parts.append(f'<a href="#{self._anchor(queue, state, priority, mark)}">{drawn}</a>' if (mark, priority) in items else drawn)
        counts = "" if cut is None else "".join(
            f'<text x="{x + self.WIDTH / 2}" y="{self.BASE - bottom - height + self.SLICE / 2 + 3}" class="count" fill="{self.BACK if mark != "below" and priority in LIGHT_FILLS else "#f2f2f7"}"{self._fit(mark, number)}>{number}</text>'
            for (priority, number, mark), (bottom, height) in list(zip(order, spans))[cut:]
        )
        gate = spans[kept][0] if kept < len(spans) else sum(spans[-1]) if spans else 0.0
        return f'<g clip-path="url(#plot)">{"".join(parts)}</g>{self._gate_line(x, gate) if gated and below else ""}{counts}'

    def _gate_line(self, x: int, height: Pixels) -> str:
        return self._bar(x, float(self.BASE - min(height, self.PLOT)), "gate")

    def _bar(self, x: int, y: Pixels, css: str) -> str:
        line = f'x1="{x - 3}" y1="{y}" x2="{x + self.WIDTH + 3}" y2="{y}"'
        return f'<line {line} stroke="{self.BACK}" stroke-width="4" pointer-events="none"/><line {line} class="{css}" {BARRIER} pointer-events="none"/>'



if __name__ == "__main__":  # pragma: no cover
    import queues  # the copy imported as __main__ would load a second time

    sys.exit(queues.main(sys.argv[1:]))
