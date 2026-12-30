# ---
# description: "the build queue of the macrospace: at most `limit` builds run at once, release first, then priority order. Commands: claim (item, optionally size, priority, minutes, run) asks for a slot and says go, or records the claim as waiting (end your turn: mail wakes you when the slot is free); claiming again renews a held claim; free drops your claim and grants waiting claims that now fit (free as soon as the run ends); show lists the claims; rules prints the queue rules; check prints yield or ok for a held claim; sent-back (since, optionally item) prints yes when the item, and every item of your claim, was sent back since then (stop your run and free the slot), else no; set changes limit, enforce or min-free-gib (the disk floor, in GiB or none), on the human's word only; report prints wait, idle and held times; tick drops gone or self-stopped agents' claims, grants, and mails arch/coord-code a jam; run (item, then `-- COMMAND...`) claims, waits, runs the command and frees the slot: for a script that runs a build itself (xcode-test); agents run builds by hand claim. candidate-* commands batch reviewed branches into one full suite run. Item is a backlog item id, or none; a claim for an item outside build-test, test, build-release is refused. A forgotten hand claim lapses after 60 awake minutes. Claim before every build or test run, and free after it"
#
# args:
#   - name:        command
#     description: "claim, free, show, rules, set, check, sent-back, report, tick, run, candidate-add, candidate-plan, candidate-report, candidate-release, candidate-notify or candidate-show"
#     required:    true
#
#   - name:        item
#     description: "for claim: the backlog item id the build is for (several, comma separated, when the build covers a batch), or none; for sent-back: the item (default the one in your agent name, bli-ID-ROLE)"
#
#   - name:        since
#     description: "for sent-back: when your run started, ISO 8601 with Z or an offset (e.g. 2026-12-30T15:20:36+11:00)"
#
#   - name:        also
#     description: "for claim: more backlog item ids the build covers, comma separated (item may also hold several ids, comma separated); the claim keeps them all in its items list"
#
#   - name:        size
#     description: "for claim: 1 for a light build, 2 for a heavy one that takes both slots (default 1)"
#
#   - name:        priority
#     description: "for claim: the item's priority: immediate, top, high, medium, low or none (a new claim defaults to its item's priority, else medium, a claim made again keeps its own; ignored for item none, which ranks high)"
#
#   - name:        minutes
#     description: "for claim: ignored; a forgotten hand claim lapses after 60 awake minutes, and claiming again renews it"
#
#   - name:        pid
#     description: "for claim, by a build script: the script's own process id; the claim is dropped when it is gone"
#
#   - name:        run
#     description: "for claim: the command the build runs, recorded beside the item in the slot log (a short label such as `swift test`, cut at 80 characters; never a full command line; a heavy script passes its own)"
#
#   - name:        exit
#     description: "for free: the exit code of the run you just ended (0 for a pass), recorded on the free line of the slot log; leave it out when no run happened"
#
#   - name:        repo
#     description: "for the candidate commands: the repo's folder name in the macrospace (default the caller's own)"
#
#   - name:        branch
#     description: "for candidate-add: the reviewed branch that waits for a candidate (default: the one local branch whose name holds the item id)"
#
#   - name:        failures
#     description: "for candidate-notify: how many runs in a row failed"
#
#   - name:        key
#     description: "for set: limit, enforce, cooling or min-free-gib"
#
#   - name:        value
#     description: "for set: for limit a number or none; for enforce or cooling on or off; for min-free-gib a number of GiB or none"
#
#   - name:        days
#     description: "for report: how many days back to report (default 7)"
#
#   - name:        by
#     description: "for report: group by repo (default) or item"
#
# when:        you start a build or test run (claim), end one (free), or see who holds slots (show)
# timeout:     60
# stdout:      go, or a waiting notice, or the claims (show)
# ---

import fcntl
import json
import math
import os
import re
import shutil
import signal
import stat
import statistics
import subprocess
import sys
import time
import tomllib

from argparse        import ArgumentParser, Namespace
from collections.abc import Callable, Iterator
from contextlib      import contextmanager, redirect_stdout
from dataclasses     import asdict, dataclass, field
from datetime        import datetime, timedelta
from io              import StringIO
from pathlib         import Path
from typing          import Self

import _red_alert

from _qos            import PREFIX
from _candidate      import TODO_TAG, Settings, Waiting, Waitlist, git, has_branch, read_backlog, read_json, read_plain, read_rows, write_safely


type Priority  = str
type ItemID    = str
type Address   = str
type AgentName = str
type Seconds   = float

PRIORITIES      = ("immediate", "top", "high", "medium", "low", "none")
DEFAULT_LIMIT   = 2
DEFAULT_MINUTES = 30
LAPSE_MINUTES   = 60
POLL_SECONDS    = 5
OWN_RUN         = "go (inside your own run)"
REFUSED         = ": refused"
END_YOUR_TURN   = re.compile(r"[;:]? end your turn: .*$")
RUN_LENGTH      = 80
RESERVE_SECONDS = 60
BACKFILL_SECONDS = 900
YIELD_SECONDS   = 120
QUEUES          = Path("fx-agents-arch/docs/queues/queues.toml")
ARCH            = "fx-agents-arch"
# a safe script cannot import local-reported-scripts/_queues.py, so this repeats its INSTALLED folder; a test fails when they differ
QUEUES_TOOL     = Path(".config/fx-agents/reported-scripts.local/queues.py")
QUEUES_SECONDS  = 20
SLOTS_DAYS      = 14
THERMAL         = Path(".local/state/fx-agents/thermal")
WATTS_WINDOW    = 180
WATTS_FRESH     = 300
WATTS_LINES     = 2
SLOT_WATTS      = 8.0
BUDGET_COOLED   = 32.0
BUDGET_UNCOOLED = 16.0
THERMAL_DAYS    = 1
SLEEP_GAP       = 300
WAKE_COMMAND    = ["/usr/sbin/sysctl", "-n", "kern.waketime"]
DATA_VOLUME     = Path("/System/Volumes/Data")
GIB             = 2 ** 30
JAM_SECONDS     = 300
JAM_REPEAT_SECONDS = 600
# The env var is a test seam only, not a setting: the sandbox refuses *.agent folders, so the tests use .pkg; a wrong value drops every hand claim
AGENT_SUFFIX    = os.environ.get("MICA_QUEUE_AGENT_SUFFIX", ".agent")
RECORDED        = {"claim": "claim", "grant": "grant", "free": "free", "hot": "hot", "lapse": "drop"}
DAY_SECONDS     = 86400
STOPS_FILE      = "harness.local.json"
STAMP           = re.compile(r"^\d{4}-\d{2}-\d{2}-\d{6}[+-]\d{4}-(?P<name>.+)$")
MAIL_TIMEOUT    = 15
HEAT_NAMES      = ("nominal", "moderate", "heavy", "trapping", "sleeping")
HEAT_KEY        = "com.apple.system.thermalpressurelevel"
HEAT_TIMEOUT    = 5
# fx-agents-arch tests/test_build_queue_rules.py imports RULES, LAPSE_MINUTES, BACKFILL_SECONDS and YIELD_SECONDS from here: keep them importable
RULES           = """\
queue rules:
- grant order: a release claim (its item, the furthest of its items, at build release or later) first, whatever the priority; then the higher priority; a claim whose items name another claim's item in their `before:` list (front matter of the backlog item, read each run, never guessed) goes ahead of that claim and of those it goes before in turn, and of no other
- then the claim whose item (the furthest of its items) is further through the stages (the stage tag, read each run, todo, doing and done of one stage counting alike), then the claim that carries more items (a batch before a single, 080247), then the older claim
- a waiting claim that is granted is taken for its agent at once, with no second claim, and mailed 'your build slot is free: go' (not a run's claim, which polls and is never mailed); a mail that fails to reach an agent is reported on stderr and the exit stays 0
- an immediate claim that has waited 2 minutes and does not fit flags the holders below it (lowest priority first, then the longest held, until it fits) to yield, but only when it is the first waiting claim in grant order, and an immediate test claim never flags a held release claim; each is mailed once and the ask is logged in queues/builds.log; check prints yield for a flagged held claim, else ok; a flagged holder's free keeps its place in line as a waiting claim; the tool never ends a process
- when a held immediate claim is freed, its slot is reserved for the same agent for 60 seconds (logged as reserve and unreserve); no claim below immediate is granted into it, and the agent's next claim takes it at once
- for the first 15 minutes after a heavy (size 2) claim was filed, size-1 claims that fit are granted past it while it waits; after that it holds the line, and an immediate heavy claim, a release claim or a claim for a batch of two or more items is never passed
- a hand claim whose agent's package is gone (no NAME.agent with its stamp in the microspace, its agents/, its worktrees/ or its worktrees/agents/; a file agent's package is not looked for; unknown is never gone) is dropped at the next call (lapse, why agent-gone), a waiting one too
- a forgotten hand claim lapses after 60 awake minutes, the time the Mac sleeps not counted (the minutes asked are ignored); claiming again renews it; a script's claim (it passes its pid) is dropped when the process is gone; a waiting claim holds no pid, so a script told to wait just exits and the agent's claim stays (a run's waiting claim is the exception: it holds the run's pid and is dropped once that process is gone)
- a forgotten hand claim lapses after 60 minutes (the minutes asked are ignored); claiming again renews it; a script's claim (it passes its pid) is dropped when the process is gone; a waiting claim holds no pid, so a script told to wait just exits and the agent's claim stays (a run's waiting claim is the exception: it holds the run's pid and is dropped once that process is gone)
- a script that claims with pid takes a claim granted while it waited; one that finds a hand claim of the agent already held gets `go (your hand claim)` and leaves it to be freed by hand (a hand claim smaller than the size asked is raised first, except for a run, which never raises it; a raise that has to wait gives up the held slot)
- run (`run ITEM -- COMMAND`) claims, polls every 5 seconds with no mail, runs the command and frees the slot however it ends; it goes with no slot of its own inside the agent's own run (a live held claim whose pid is in the run's process group) and under the agent's hand claim for the same item; it takes over a waiting hand claim for its item; for another item, or when the agent's claim is held by a process outside the run's group, it refuses and changes nothing; its waiting claim keeps the run's pid; each run adds a line to builds.log, however it ends
- while a Red Alert is on (090533) the limit is 0, or the record's `builds` when the human set one, still held down by the heat and the low disk; a claim or run not granted ends at once with an error and leaves no waiting claim; `set --key limit` writes `builds` into the record, and that limit ends with the alert
- claiming again with a priority replaces the claim's priority (logged as reclaim); with none it keeps its own; item none (a pin move) ranks high
- while enforced, a claim whose item is outside build-test, test and build-release is refused, naming the stage, and so is a test-stage claim for an item tagged no-build (nothing to compile: run with no slot), and changes nothing (a held claim stays held); review-code-done counts as build-test; review-arch is refused; a parent is granted when it or any child is in an allowed stage; an item with no stage tag, none and regression pass
- while build-queue.toml has no `enforce = true` (the default is false), claims are held, shown, logged and freed as when enforced, but never refused or made to wait: claim always says go
- set changes a control, on the human's word only and with no check of who asks: key limit (a number or none), key enforce or key cooling (on or off) or key min-free-gib (a number of GiB, or none); it grants and mails the claims that now fit and logs who set what
- the Mac's heat caps the limit while enforced (thermal pressure read with notifyutil at each call): moderate allows 1 slot with cooling on and 0 with it off, heavy or above 0; a held-back claim waits with 'waiting (the Mac is hot: thermal pressure LEVEL); end your turn: mail wakes you when the Mac cools and your slot is free', with no retry mail; show prints `limit 2 (heat: moderate, 1)`
- the watts also limit grants while enforced: the mean of the last 3 minutes of the thermal log (~/.local/state/fx-agents/thermal/YYYY-MM-DD.jsonl; no reading when fewer than 2 lines or the last is over 5 minutes old) plus 8 W per slot granted in the last 3 minutes must stay at or under the budget, else the claim waits ('the Mac is near its power budget')
- the budget follows the key `cooling` (from [heavy] of queues.toml when it has one, else build-queue.toml; true when an air con or a fan runs, absent means false): 32 W with cooling on, 16 W with it off; a key that is not true or false is an error; the first build is granted whatever the watts; the stricter of the heat cap and the budget wins; show prints the watts and the budget
- the free space of /System/Volumes/Data (read at each call while enforced and a floor is set) also limits grants: the key `min-free-gib` (from [heavy] of queues.toml when it has one, else build-queue.toml; absent or none means no check) is the floor; below it the limit is 0 and a running build carries on; a failed read means no cap
- a claim held back by the disk waits with 'waiting (the disk is low: X GiB free, floor Y GiB; run sweep-rust-caches with days 1)'; show prints `disk: X GiB free, floor Y`; each low spell goes to slots.jsonl and the tick mails arch/coord-code once ('the disk is low: sweep')
- a limit of 0 (the human's or the heat's) grants nothing, and a running build carries on; no heat reading means no heat cap; the limit comes from the [heavy] table of queues.toml when it has one, else queues/build-queue.toml in the macrospace config (default 2)
- tick sweeps, grants, mails each claim it grants, and mails arch/coord-code when an immediate claim has waited 5 minutes (not held by heat, disk, watts or the entrance), no claim was granted in those 5 minutes and a hand claim holds a slot, again every 10 minutes while it lasts; a reminder, or the candidate supervisor once it is installed, runs it every minute so that no slot sits idle (any other call grants too)
- every claim, grant, take, free and lapse, and each heat change a call saw, is a line of queues/slots.jsonl (kept 14 days; a free line carries exit when the run's code was given: run and the candidate report give it); report (days, by repo or item) prints from it, in awake time (the Mac's sleep, read as gaps of over 5 minutes in maha's heat log, taken out), the median and p90 wait, idle and held times and the hours at heat cap 1 and 0; run is a label cut at 80 characters, recorded on each line of the claim
- sent-back (034639): `sent-back --since TIME [--item ID]` prints yes when the item's send-back mark (fx-agents-arch/docs/queues/sent-back/ID, written by the queue tool on a send-back, a move back, a drop or a close) is newer than TIME, and so is the mark of every item on the caller's claim; else no; the item defaults to the bli-ID- in the agent's name, and a name without one gets no; a bad TIME or an unreadable mark refuses with ERROR
- a claim whose items all have a mark newer than the claim and at least `sent-back-grace` seconds old (build-queue.toml, required: no default) is dropped (lapse, why sent-back), hand claims too; a claim made after the mark, or with an item that has no mark, stays
- claims are kept in the macrospace's queues/builds.json under a lock
- candidates (164848): candidate-add puts a reviewed branch on its repo's waiting list (queues/candidates/candidates-waiting.json; an item waits once, adding again replaces its branch); tick prints `candidate ready: REPO` for each repo whose candidate is ready and not running, and starts nothing (the candidate supervisor starts a run with candidate-plan); the repo's candidate is ready when min-branches have gathered or the oldest has waited max-minutes, both required in queues/candidates.toml (a file without them is an error naming the setting; no file means nothing batches), with each repo's `minutes` (required) and suite as `[repo.fx-NAME]` `suite = ["cargo", "test"]`
- candidate-plan and candidate-show first sync the waiting list from the backlog (the lock held, the backlog only read): an item whose file has the build-test-todo tag joins each repo that has a suite in candidates.toml and whose mail code is among the item's tags, with the one local branch whose name holds the item id (never a branch named in the file); an item whose file is readable and no longer has the tag leaves, unless a run holds it; an item with no file, an unreadable one, or one with no front matter or tags line is left alone; an item a report settled (dropped from the list, queues/candidates/candidates-settled.json) is not added back while its file still says build-test-todo, and is forgotten once the file leaves it; a repo whose config.toml cannot be read is skipped; the files are written by sandboxed agents, so a file counts only when its name is a stamp and a title, it is plain text of at most 64 KiB opened without following a link, and a tag counts only when it is lower-case words; plan prints what it added or dropped on stderr, show on stdout; candidate-add stays for a hand add
- the sync also asks the installed queues tool which items build-test would let start (`next build-test --entrance`: at or above its entrance, and not by-hand, paused, needs-human or waiting on another item) and adds only those; an entry that stops qualifying leaves unless a run holds it; when the call fails, times out or prints anything but six-digit ids, the sync adds and drops nothing and says why on stderr
- one run takes at most build-test's whole `limit` (queues.toml [build-test]), not what hand claims leave of it: highest priority first, then oldest, the rest wait for the next run; a limit of none caps nothing; an unreadable file or limit makes candidate-plan refuse
- a repo with a `probe = [...]` line and no suite in candidates.toml is a probe repo: no item joins it, it is ready whenever main's sha has no probe mark (queues/candidates/candidates-probed.json), candidate-plan plans it with no entries and the probe as its suite, a report with a result (passed, main-failed, failed or flaky) marks main's sha so it does not run again until main moves, and candidate-release lifts the mark as it lifts a main-failed hold
- candidate-plan REPO (run by the candidate supervisor, on the host) takes the lock, refuses a repo that is not ready, is held after main failed, or has a live run, claims the size-2 slot for its waiting items as the caller's own agent (`waiting` is printed while it is not granted: ask again next loop) and marks the repo running with its parent's pid (queues/candidates/candidates-running.json, ignored when the process is gone); it reads main's sha first and refuses when it cannot; on a grant it prints one JSON line with the main sha, the suite, the minutes (the repo's `minutes` in candidates.toml, required) and the entries; a repo has one candidate clone, so a second plan for it is refused while one runs
- the worker (a sandboxed process, never this tool) refreshes the repo's clone (candidates/REPO/clone under the macrospace config, made with git clone --no-hardlinks and refreshed with git fetch), resets it to main's sha, merges each branch and runs the suite once, in its own process group; main is never touched; a branch that does not merge is aborted and left out; it writes candidates/REPO/result.json, which the host reads as data only
- candidate-report REPO reads queues/candidates/REPO/request.json and the worker's result.json (a regular file of at most 64 KiB in a real folder, opened without following a link; the id, the result and every item must match the request, else the run ends stopped), drops the settled entries from the waiting list, clears the mark, frees the slot, and mails arch/coord-code the result and which items go to test-todo (passed) or code-todo (a conflict, or the failing item); it moves no item and mails no engineer, and coord-code moves them with the queues tool; nothing unsandboxed ever runs code or git in candidates/
- candidate-release REPO lifts a main-failed hold when the cause was not main; candidate-notify REPO --failures N mails arch/coord-code that the candidate keeps failing to run; --repo is a folder directly under the macrospace that has a .microspace; a repo with no suite in candidates.toml is never ready
- a candidate that passes takes its merged items off the list and mails arch/coord-code, who moves them to test-todo; one that fails is searched inside the same slot, with a yield check before each extra run (prefixes of the merged branches, halving, so about log2 of the branches' extra runs): the first branch whose prefix fails goes back (off the list, named in the log, and arch/coord-code is mailed to move it to code-todo), then the rest are merged again without it and run once; when that passes they leave the list, else they wait; a failure that needs two branches together blames the later one, which passed only in that order; if main alone fails (main-failed) no item is blamed, the repo's lead engineer and arch/coord-code are mailed, and the repo's candidate is held (queues/candidates/candidates-main-failed.json) until main moves; if the search finds no failing prefix and all the branches pass on a rerun the failure was flaky (flaky): nobody is blamed or released; on a stop or a yield the run ends stopped and the items stay waiting; each run is a line of queues/candidates/candidates.jsonl (kept 14 days), and report --by candidate prints per repo the candidates, those that passed, the items released and the slot minutes for each
"""
BACKLOG         = Path("fx-agents-arch/docs/product-backlog")
# 034639: the queue tool's send-back marks, its queue folder's SENT_BACK (_queue_archive.py); a test checks the two meet
SENT_BACK       = Path("fx-agents-arch/docs/queues/sent-back")
BOARD_ITEM      = re.compile(r"(?:^|-)bli-(\d{6})-")
MARK_BYTES      = 256
STAGES          = ("analyse", "review-analysis", "design", "review-design", "code", "review-code", "build-test", "test", "review-test", "build-release", "publish", "install", "switch-over")
STEPS           = ("todo", "doing", "done")
RELEASE_FIRST   = 1 + STAGES.index("build-release") * len(STEPS)
ALLOWED_STAGES  = ("build-test", "test", "build-release")
NO_BUILD        = "no-build"  # a copy of _backlog.NO_BUILD (arch's tag): this safe script is standard library only and cannot import _backlog; tests/test_build_queue.py checks they match
CANDIDATES_TOML = "candidates.toml"
CANDIDATES      = "candidates"
WAITING         = "candidates-waiting.json"
RUNNING         = "candidates-running.json"
SETTLED         = "candidates-settled.json"
COORD           = "arch/coord-code"
MAIN_FAILED     = "candidates-main-failed.json"
PROBED          = "candidates-probed.json"
MAIN_REF        = "main"
REQUEST         = "request.json"
RESULT          = "result.json"
RESULT_BYTES    = 64 * 1024
RESULT_OUTPUT   = 2000
RESULTS         = ("passed", "failed", "main-failed", "flaky", "conflict", "broken", "stopped")
CANDIDATE_LOG   = "candidates.jsonl"
OLD_STAGE_NAMES = {"build": "build-test"}  # alias until the rename pass is done: remove then


@dataclass
class Draw:
    watts:   float | None
    budget:  float
    cooling: bool = False

    @classmethod
    def from_path(cls, folder: Path, now: Seconds, cooling: bool) -> Self:
        """
        The Mac's recent watts and its watt budget, from maha's thermal log: the smoothed watts of the last 3 minutes (none when the log is thin or stale), and the budget for the cooling state
        """
        lines   = _thermal_lines(folder, now)
        recent  = [each for each in lines if now - WATTS_WINDOW < each[0] <= now]
        watts   = statistics.fmean(each[1] for each in recent) if len(recent) >= WATTS_LINES and now - recent[-1][0] <= WATTS_FRESH else None
        return cls(watts, BUDGET_COOLED if cooling else BUDGET_UNCOOLED, cooling)

    def describe(self) -> str:
        """
        The line `show` prints
        """
        what = "watts: no reading" if self.watts is None else f"watts {self.watts:.1f} ({WATTS_WINDOW // 60} min)"
        return f"{what}, budget {self.budget:.1f} W (cooling {'on' if self.cooling else 'off'})"


@dataclass
class Controls:
    limit:    int | None
    entrance: Priority | None
    enforce:  bool
    heat:     int | None = None
    draw:     Draw | None = None
    min_free_gib: float | None = None
    free_gib: float | None = None
    source:   str = "build-queue.toml"
    cooling:  bool = False
    sent_back_grace: int = field(kw_only=True)

    @classmethod
    def from_path(cls, path: Path, queues: Path | None = None) -> Self:
        """
        The build queue's controls: the [heavy] table of queues.toml when it has one, else build-queue.toml; enforced only by enforce = true
        """
        heavy = _read_heavy(queues) if queues is not None else None
        name  = "queues.toml [heavy]" if heavy is not None else "build-queue.toml"

        try:
            old = tomllib.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
        except tomllib.TOMLDecodeError as error:
            raise SystemExit(f"ERROR: build-queue.toml: {error}") from None

        data    = heavy if heavy is not None else old
        limit   = data.get("limit", DEFAULT_LIMIT)
        enforce = data.get("enforce", old.get("enforce", False))
        gate    = _entrance(data.get("open-for", "none")) if heavy is not None else data.get("entrance", "open")
        floor   = data.get("min-free-gib", "none")
        cooling = data.get("cooling", old.get("cooling", False))
        grace   = old.get("sent-back-grace")

        if grace is None or isinstance(grace, bool) or not isinstance(grace, int) or grace < 0:
            raise SystemExit(f"ERROR: {path}: {'no sent-back-grace' if grace is None else f'bad sent-back-grace {grace!r}'}: the seconds a sent-back item's claim is kept, a whole number; it has no default (034639)")

        if limit != "none" and (isinstance(limit, bool) or not isinstance(limit, int) or limit < 0):
            raise SystemExit(f"ERROR: {name}: bad limit {limit!r} (a number, or \"none\")")

        if gate != "open" and gate not in PRIORITIES:
            raise SystemExit(f"ERROR: {name}: unknown entrance {gate}")

        if not isinstance(enforce, bool):
            raise SystemExit(f"ERROR: {name}: enforce is true or false, not {enforce!r}")

        if not isinstance(cooling, bool):
            raise SystemExit(f"ERROR: {name}: cooling is true or false, not {cooling!r}")

        if floor != "none" and (isinstance(floor, bool) or not isinstance(floor, (int, float)) or floor < 0):
            raise SystemExit(f"ERROR: {name}: bad min-free-gib {floor!r} (a number of GiB, or \"none\")")

        return cls(None if limit == "none" else limit, None if gate == "open" else gate, enforce, min_free_gib=None if floor == "none" else floor, source=name, cooling=cooling, sent_back_grace=grace)

    def to_path(self, path: Path) -> None:
        lines = [f"limit = {json.dumps('none' if self.limit is None else self.limit)}", f"enforce = {json.dumps(self.enforce)}", f"cooling = {json.dumps(self.cooling)}", f"sent-back-grace = {json.dumps(self.sent_back_grace)}"]

        if self.entrance is not None:
            lines.append(f"entrance = {json.dumps(self.entrance)}")

        if self.min_free_gib is not None:
            lines.append(f"min-free-gib = {json.dumps(self.min_free_gib)}")

        temp = path.with_suffix(".tmp")
        temp.write_text("\n".join(lines) + "\n", encoding="utf-8")
        temp.replace(path)

    @property
    def cap(self) -> int | None:
        """
        The slots the Mac's heat allows: none capped at nominal or with no reading, 1 at moderate with cooling on and 0 with it off, 0 at heavy or above
        """
        match self.heat:
            case None | 0: return None
            case 1:        return 1 if self.cooling else 0
            case _:        return 0

    @property
    def disk_low(self) -> bool:
        """
        Whether the free space of the data volume is below the floor; never while the queue is not enforced, with no floor set, or with no reading
        """
        return self.enforce and self.min_free_gib is not None and self.free_gib is not None and self.free_gib < self.min_free_gib

    @property
    def heat_limit(self) -> int | None:
        """
        The human's limit, held down by the heat's cap alone
        """
        match self.limit, self.cap:
            case limit, None: return limit
            case None, cap:   return cap
            case limit, cap:  return min(limit, cap)

    @property
    def effective(self) -> int | None:
        """
        The limit in force: the human's limit, held down by the heat's cap, and 0 while the disk is low; none while the queue is not enforced, so no claim waits; during a Red Alert 0, or the record's `builds` in place of the human's limit (still held down by the heat's cap and the low disk)
        """
        if _red_alert.on():  # 090533: a Red Alert holds every build at 0, unless the human gave it `builds`
            limit = _red_alert.builds() or 0
            return 0 if self.disk_low else limit if self.cap is None else min(limit, self.cap)

        if not self.enforce:
            return None

        return 0 if self.disk_low else self.heat_limit

    @property
    def heat_name(self) -> str:
        return "no reading" if self.heat is None else HEAT_NAMES[min(self.heat, len(HEAT_NAMES) - 1)]


@dataclass
class Claim:
    agent:    AgentName
    address:  Address
    item:     ItemID
    repo:     str
    size:     int
    priority: Priority
    time:     Seconds
    state:    str
    since:    Seconds
    minutes:  int
    pid:      int | None = None
    items:    list[ItemID] = field(default_factory=list)
    stage:    int = 0
    took:     Seconds = 0
    yield_for: AgentName | None = None
    before:   list[ItemID] = field(default_factory=list)
    auto:     bool = False
    run:      str = ""
    granted_at: Seconds = 0
    quiet:    bool = False

    @classmethod
    def from_json(cls, data: dict) -> Self:
        return cls(**{name: data[name] for name in cls.__dataclass_fields__ if name in data})

    @property
    def ids(self) -> str:
        return ",".join(self.items) or self.item

    def to_json(self) -> dict:
        return asdict(self)

    @property
    def is_release(self) -> bool:
        return self.stage >= RELEASE_FIRST

    @property
    def stage_stem(self) -> int:
        """
        The stage without its step: todo, doing and done of one stage give the same number, 1 for the first stage up, and 0 for a claim with no stage
        """
        return (self.stage + len(STEPS) - 1) // len(STEPS)

    @property
    def rank(self) -> tuple[int, int, int, int, Seconds]:
        return 0 if self.is_release else 1, PRIORITIES.index(self.priority), -self.stage_stem, -len(self.items or [self.item]), self.time

    def goes_before(self, other: Self) -> bool:
        """
        Whether an item of this claim names an item of the other claim in its before list; a 6-digit id matches the full id that ends with it
        """
        return any(named.endswith(mine) or mine.endswith(named) for named in self.before for mine in other.items or [other.item])

    def at_entrance(self, controls: Controls) -> bool:
        return controls.enforce and controls.entrance is not None and PRIORITIES.index(self.priority) >= PRIORITIES.index(controls.entrance)

    def passable(self, now: Seconds) -> bool:
        """
        Whether size-1 claims may be granted past this blocked claim: not when it is immediate or a release claim, nor when it carries a batch of items (080247), nor after it has waited the backfill bound
        """
        return self.priority != "immediate" and not self.is_release and len(self.items or [self.item]) < 2 and now - self.time <= BACKFILL_SECONDS

    def held_for(self, now: Seconds) -> dict[str, int]:
        """
        The seconds the claim has been held, as a log field; none while it is not held
        """
        return {"held": round(now - (self.took or self.since))} if self.state == "held" else {}

    def is_gone(self, now: Seconds) -> bool:
        match self.state, self.pid:
            case "held", int(pid):  return not _alive(pid)
            case "waiting", int(pid) if self.quiet: return not _alive(pid)
            case "held", None:      return now - self.since > LAPSE_MINUTES * 60 and now - self.since - asleep(self.since, now) > LAPSE_MINUTES * 60
            case _:                 return False


@dataclass
class Reservation:
    claim: Claim
    until: Seconds

    @classmethod
    def from_json(cls, data: dict) -> Self:
        return cls(Claim.from_json(data["claim"]), data["until"])

    @property
    def agent(self) -> AgentName:
        return self.claim.agent

    def to_json(self) -> dict:
        return {"claim": self.claim.to_json(), "until": self.until}


@dataclass
class Queue:
    claims:   list[Claim]
    events:   list[dict] = field(default_factory=list)
    reserved: list[Reservation] = field(default_factory=list)
    disk_mailed: bool = False
    jam_mailed: Seconds = 0
    dropped:  list[Claim] = field(default_factory=list)

    @classmethod
    def from_path(cls, path: Path) -> Self:
        data   = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {"claims": []}
        claims = [Claim.from_json(each) for each in data["claims"]]

        return cls(claims, reserved=[Reservation.from_json(each) for each in data.get("reserved", [])], disk_mailed=data.get("disk_mailed", False), jam_mailed=data.get("jam_mailed", 0))

    def to_path(self, path: Path) -> None:
        temp = path.with_suffix(".tmp")
        temp.write_text(json.dumps({"claims": [each.to_json() for each in self.claims], "reserved": [each.to_json() for each in self.reserved], "disk_mailed": self.disk_mailed, "jam_mailed": self.jam_mailed}, indent=2) + "\n", encoding="utf-8")
        temp.replace(path)

    def restage(self, backlog: Path) -> None:
        """
        Give each claim the furthest stage of its items and the items they go before, read from their backlog files now
        """
        for each in self.claims:
            each.stage  = max((_stage(backlog, item) for item in each.items or [each.item]), default=0)
            each.before = sorted({name for item in each.items or [each.item] for name in _before(backlog, item)})

    def ordered(self) -> list[Claim]:
        """
        The claims in rank order, except that a claim waits for the claims that go before it, through chains; the link orders those claims only, so it lifts nothing above an unrelated claim; a cycle falls back to rank
        """
        pending = sorted(self.claims, key=lambda each: each.rank)
        result  = []

        while pending:
            pick    = next((each for each in pending if not any(other is not each and other.goes_before(each) for other in pending)), pending[0])
            pending = [each for each in pending if each is not pick]
            result.append(pick)

        return result

    def find(self, agent: AgentName) -> Claim | None:
        return next((each for each in self.claims if each.agent == agent), None)

    def in_use(self) -> int:
        return sum(each.size for each in self.claims if each.state != "waiting")

    def fits(self, claim: Claim, limit: int | None) -> bool:
        """
        Whether the claim fits under the limit: a heavy claim runs alone under a limit of 1, and nothing fits under 0
        """
        return limit is None or (limit > 0 and self.in_use() + self.held_back(claim) + min(claim.size, limit) <= limit)

    def held_back(self, claim: Claim) -> int:
        """
        The slots reserved for other agents' immediate claims, which every claim below immediate leaves free
        """
        return 0 if claim.priority == "immediate" else sum(each.claim.size for each in self.reserved if each.agent != claim.agent)

    def hot(self, controls: Controls) -> list[Claim]:
        """
        The waiting claims that would fit at the human's limit but are held back by the heat or the low disk
        """
        return [each for each in self.ordered() if each.state == "waiting" and not each.at_entrance(controls) and self.fits(each, controls.limit) and not self.fits(each, controls.effective)]

    def warm(self, controls: Controls, now: Seconds) -> list[Claim]:
        """
        The waiting claims that fit the human's limit and the heat's cap but are held back by the watts
        """
        return [each for each in self.ordered() if each.state == "waiting" and not each.at_entrance(controls) and self.fits(each, controls.effective) and self.over_budget(controls, now)]

    def over_budget(self, controls: Controls, now: Seconds) -> bool:
        """
        Whether the recent watts, with a guess for the builds they do not yet show, leave no room for another build; never while the queue is not enforced, with no reading, or while no build runs
        """
        draw = controls.draw

        if not controls.enforce or draw is None or draw.watts is None or self.in_use() == 0:
            return False

        return draw.watts + self.unseen(now) > draw.budget

    def unseen(self, now: Seconds) -> float:
        """
        The watts of the builds the 3-minute mean has not caught up with: a guess per slot, fading over the 3 minutes from the grant
        """
        return sum(SLOT_WATTS * each.size * max(0, 1 - (now - each.granted_at) / WATTS_WINDOW) for each in self.claims if each.state != "waiting")

    def reserve(self, claim: Claim, now: Seconds) -> None:
        """
        Keep the slot of a freed immediate claim for its agent for RESERVE_SECONDS
        """
        self.reserved = [each for each in self.reserved if each.agent != claim.agent] + [Reservation(claim, now + RESERVE_SECONDS)]
        self.note("reserve", claim, now, seconds=RESERVE_SECONDS)

    def release(self, agent: AgentName, now: Seconds, why: str) -> None:
        for each in (each for each in self.reserved if each.agent == agent):
            self.note("unreserve", each.claim, now, why=why)

        self.reserved = [each for each in self.reserved if each.agent != agent]

    def note(self, event: str, claim: Claim, now: Seconds, **extra: object) -> None:
        """
        Record a slot event for the log, written after the state is saved
        """
        minutes = None if claim.pid else claim.minutes
        self.events.append({"ts": _stamp(now), "event": event, "agent": claim.agent, "repo": claim.repo, "item": claim.ids, "size": claim.size, "priority": claim.priority, "minutes": minutes, **({"run": claim.run} if claim.run else {}), **extra})

    def sweep(self, now: Seconds, root: Path, stops: Path, grace: Seconds, marks: Path) -> None:
        """
        Drop held claims whose process or minutes are gone, and hand claims whose agent's package is gone from the folders under root, the claims of an agent that stopped itself (its mark in the stops file), and the claims whose items were all sent back at least `grace` seconds ago (their marks in the marks folder)
        """
        for each in [each for each in self.reserved if each.until <= now]:
            self.release(each.agent, now, "expired")

        gone = [each for each in self.claims if each.is_gone(now)]

        orphans = [each for each in self.claims if each not in gone and _agent_gone(each, root)]

        open_to_stop = [each for each in self.claims if each not in gone and each not in orphans and _could_stop(each)]
        stop_marks   = _stop_marks(stops) if open_to_stop else None
        stopped      = [each for each in open_to_stop if stop_marks is not None and _self_stopped(each, stop_marks)]
        sent_back    = [each for each in self.claims if each not in gone and each not in orphans and each not in stopped and _sent_back_before(each, marks, now, grace)]

        for each in gone:
            self.note("lapse", each, now, **each.held_for(now))

        for each in orphans:
            self.note("lapse", each, now, why="agent-gone", **each.held_for(now))

        for each in stopped:
            self.note("lapse", each, now, why="stopped", **each.held_for(now))

        for each in sent_back:
            self.note("lapse", each, now, why="sent-back", **each.held_for(now))

        self.dropped = stopped
        self.claims  = [each for each in self.claims if each not in gone and each not in orphans and each not in stopped and each not in sent_back]

    def ask_yield(self, controls: Controls, now: Seconds) -> list[tuple[Claim, Claim]]:
        """
        Flag the holders an immediate claim waits on: when it has waited YIELD_SECONDS and does not fit, the holders below immediate, lowest priority first then the longest held, until their release makes it fit; return the (holder, immediate claim) pairs asked for the first time. Never ends a process
        """
        waiting = {each.agent for each in self.claims if each.state == "waiting" and each.priority == "immediate"}

        for each in self.claims:
            if each.yield_for not in waiting:
                each.yield_for = None

        limit = controls.effective
        first = next((each for each in self.ordered() if each.state == "waiting" and not each.at_entrance(controls)), None)

        if first is None or first.priority != "immediate" or limit is None or limit == 0 or now - first.time < YIELD_SECONDS or self.fits(first, limit):
            return []

        holders = sorted((each for each in self.claims if each.state == "held" and each.priority != "immediate" and (first.is_release or not each.is_release)), key=lambda each: (-PRIORITIES.index(each.priority), each.took or each.since))
        use     = self.in_use()
        need    = min(first.size, limit)
        chosen  = []

        for each in holders:
            if use + need <= limit:
                break

            chosen.append(each)
            use -= each.size

        if use + need > limit:
            return []

        asked = [each for each in chosen if each.yield_for != first.agent]

        for each in asked:
            each.yield_for = first.agent

        return [(each, first) for each in asked]

    def grant(self, controls: Controls, now: Seconds) -> None:
        """
        Grant waiting claims in grant order while they fit, taking each slot for its agent; a claim that does not fit holds back those behind it, unless it is passable: then later claims that fit (size 1) go ahead
        """
        blocked = None

        for each in self.ordered():
            if each.state != "waiting" or each.at_entrance(controls):
                continue

            if not self.fits(each, controls.effective) or self.over_budget(controls, now):
                blocked = blocked or each
                continue

            if blocked is not None and not blocked.passable(now):
                break

            self.note("grant", each, now, wait=round(now - each.time))
            each.state, each.since, each.took, each.auto, each.granted_at = "held", now, now, True, now
            self.note("take", each, now, idle=0)


def main() -> int:
    own, command = _split(sys.argv[1:])
    args         = _create_arg_parser().parse_args(own)

    if args.command == "run":
        return _run(args, command)

    if command:
        return _fail("a command after -- is for run only")

    match args.command:
        case "candidate-add":  return _candidate_add(args)
        case "candidate-plan":    return _candidate_plan(args)
        case "candidate-report":  return _candidate_report(args)
        case "candidate-notify":  return _candidate_notify(args)
        case "candidate-release": return _candidate_release(args)
        case "candidate-show": return _candidate_show(args)

    return _dispatch(args)


def _split(argv: list[str]) -> tuple[list[str], list[str]]:
    """
    The arguments before the first --, and the command after it
    """
    if "--" not in argv:
        return argv, []

    at = argv.index("--")
    return argv[:at], argv[at + 1:]


def _run(args: Namespace, command: list[str]) -> int:
    """
    Claim a slot, wait for it, run the command with the caller's output, and free the slot however it ends; the exit code is the command's
    """
    if args.item is None or not command:
        return _fail("run needs an item and a command after --")

    config = _config_dir()
    asked  = Namespace(**{**vars(args), "command": "claim", "priority": args.priority or _item_priority(config.parent / BACKLOG, _item_ids(args)), "pid": os.getpid(), "polling": True, "run": args.run or " ".join(command)})
    run    = Run(began=time.time())
    code   = _slotted(asked, lambda: _execute(command), run)

    if run.entered:
        waited, ran = run.times(time.time())
        _log(config, f"run item {args.item} size {args.size} waited {round(waited)}s ran {round(ran)}s exit {code}")

    return code


def _slotted(asked: Namespace, work: Callable[[], int], run: Run) -> int:
    """
    Claim a slot, wait for it, do the work with the caller's output, and free the slot however it ends; the exit code is the work's
    """
    before = signal.signal(signal.SIGTERM, _terminate)

    ended: int | None = None

    try:
        code = ended = _queued(asked, work, run)
    except KeyboardInterrupt:
        code = ended = 130
    except Stopped as stop:
        code = ended = stop.code
    finally:
        signal.signal(signal.SIGTERM, before)

        # a claim flagged to yield is only put back in line by its first free: the second drops it
        for exit_code in (ended, None) if run.owns else ():
            _quietly(Namespace(**{**vars(asked), "command": "free", "exit": exit_code}))

    return code


@dataclass
class Run:
    """
    What a run has done: entered the queue (so it is logged), owns its claim (so it frees it: a hand claim or an outer run's claim is never freed by it), and when it began and was granted
    """
    began:   Seconds
    started: Seconds | None = None
    entered: bool = False
    owns:    bool = False

    def times(self, now: Seconds) -> tuple[Seconds, Seconds]:
        return (self.started or now) - self.began, 0 if self.started is None else now - self.started


class Stopped(BaseException):
    def __init__(self, code: int) -> None:
        self.code = code


def _queued(asked: Namespace, work: Callable[[], int], run: Run) -> int:
    if (failed := _wait_for_slot(asked, run)) is not None:
        return failed

    run.started = time.time()
    return work()


def _wait_for_slot(asked: Namespace, run: Run) -> int | None:
    """
    Claim, and claim again every POLL_SECONDS until the answer is go; an error code when the claim fails
    """
    told = False

    while True:
        code, text = _quietly(asked)
        answer     = text.strip().splitlines()[-1] if text.strip() else ""

        if code != 0:
            return code

        if answer.endswith(REFUSED):
            return _fail(answer)

        run.entered = True

        if answer in (OWN_RUN, "go (your hand claim)"):
            return None

        run.owns = True

        if answer.startswith("go"):
            return None

        if _red_alert.on():
            return _fail("a Red Alert is on: no build waits for a slot")

        if not told:
            print(f"build queue: {END_YOUR_TURN.sub('', answer)}", file=sys.stderr)
            told = True

        time.sleep(POLL_SECONDS)


def _execute(command: list[str], cwd: Path | None = None) -> int:
    """
    Run the command in the caller's process group and environment (in cwd, when given); a TERM is passed on to it and waited for, so it can clean up
    """
    try:
        child = subprocess.Popen(command, **({} if cwd is None else {"cwd": cwd}))
    except FileNotFoundError:
        _fail(f"{command[0]}: command not found")
        return 127

    before      = signal.signal(signal.SIGTERM, lambda signum, frame: child.send_signal(signum))
    interrupted = False

    try:
        while True:
            try:
                code = child.wait()
                break
            except KeyboardInterrupt:
                interrupted = True
    finally:
        signal.signal(signal.SIGTERM, before)

    if interrupted:
        return 130

    return code if code >= 0 else 128 - code


def _quietly(args: Namespace) -> tuple[int, str]:
    """
    One command of the queue with its output held back
    """
    out = StringIO()

    with redirect_stdout(out):
        code = _dispatch(args)

    return code, out.getvalue()


def _terminate(signum: int, frame: object) -> None:
    raise Stopped(128 + signum)


def _item_priority(backlog: Path, items: list[ItemID]) -> Priority | None:
    """
    The highest priority named in the front matter of the items' backlog files; none when no file names one
    """
    found = []

    for item in items:
        for path in _files(backlog, item) if re.fullmatch(r"\d+", item) else ():
            try:
                line = re.search(r"^priority:[ \t]*(\w+)", path.read_text(encoding="utf-8"), re.MULTILINE)
            except (OSError, UnicodeDecodeError):
                continue

            if line and line.group(1) in PRIORITIES:
                found.append(line.group(1))

    return min(found, key=PRIORITIES.index, default=None)


def _candidate_add(args: Namespace) -> int:
    """
    A reviewed branch joins its repo's waiting list; says whether the repo's candidate is ready to run
    """
    config = _config_dir()
    item   = (args.item or "").strip()

    if (repo := _candidate_repo(config, args.repo)) is None:
        return _fail("--repo is a folder directly under the macrospace that has a .microspace")

    if not re.fullmatch(r"\d+", item):
        return _fail("candidate-add needs an item (a backlog item id)")

    root    = config.parent / repo
    address = f"{_code(root)}/bli-{item}-engineer"

    if not args.branch:
        args.branch, error = _find_branch(root, item)

        if args.branch is None:
            return _fail(error)

    if not has_branch(root, args.branch):
        return _fail(f"{repo} has no branch {args.branch}")

    now = time.time()

    with _candidate_locked(config):
        settings = Settings.from_path(config / "queues" / CANDIDATES_TOML)
        waiting  = Waitlist.from_path(_candidates(config) / WAITING)

        waiting.add(Waiting(item, repo, args.branch, address, now))
        waiting.to_path(_candidates(config) / WAITING)

        why = _why_not(config, waiting, repo, settings, now)

    _log(config, f"candidate-add item {item} repo {repo} branch {args.branch}")
    print(f"waiting: item {item}, branch {args.branch}, in {repo}; " + ("the candidate is ready: the candidate supervisor runs it" if why is None else f"the candidate waits: {why}"))
    return 0


def _candidate_show(args: Namespace) -> int:
    config = _config_dir()
    now    = time.time()

    with _candidate_locked(config):
        settings = Settings.from_path(config / "queues" / CANDIDATES_TOML)
        waiting  = Waitlist.from_path(_candidates(config) / WAITING)

        for line in _synced(config, settings, waiting, now):
            print(line)

    if not waiting.entries:
        print("no branch waits")

    for repo in dict.fromkeys(each.repo for each in waiting.entries):
        why = _why_not(config, waiting, repo, settings, now)
        print(f"{repo}: {'ready' if why is None else why}")

        for each in waiting.of(repo):
            print(f"  item {each.item:<8} {each.branch:<40} {each.address:<24} {_age(each.added, now)}")

    return 0


def _candidate_plan(args: Namespace) -> int:
    """
    Start a ready repo's candidate run: claim the size-2 slot for its waiting items, and mark the repo as running; prints one JSON line, `go` with what the worker needs (the main sha, the suite, the entries), or `waiting` while the slot is not granted (the claim stays queued: ask again next loop)
    """
    config = _config_dir()

    if (repo := _candidate_repo(config, args.repo)) is None:
        return _fail("--repo is a folder directly under the macrospace that has a .microspace")

    now = time.time()

    with _candidate_locked(config):
        settings = Settings.from_path(config / "queues" / CANDIDATES_TOML)
        waiting  = Waitlist.from_path(_candidates(config) / WAITING)

        for line in _synced(config, settings, waiting, now):
            print(line, file=sys.stderr)

        if (why := _why_not(config, waiting, repo, settings, now)) is not None:
            return _fail(f"no candidate yet: {why}")

        if (pid := _running(config).get(repo)) is not None and _alive(pid):
            return _fail(f"a candidate run for {repo} is already going (process {pid}): the repo has one candidate clone")

        if not (main := _main_sha(config.parent / repo)):
            return _fail(f"cannot read main's sha in {repo}")

        probing = settings.is_probe_only(repo)
        cap     = None if probing else _run_cap(config)
        backlog = config.parent / BACKLOG
        ranked  = [] if probing else sorted(waiting.of(repo), key=lambda each: (PRIORITIES.index(_item_priority(backlog, [each.item]) or "none"), each.added))
        entries = ranked if cap is None else ranked[:cap]
        items   = [each.item for each in entries] or ["none"]  # a probe claims for no item
        minutes = settings.minutes[repo]
        holder  = args.pid or os.getppid()  # a claim with a pid is quiet: no grant mail goes to the supervisor, which is no agent, and it ends with the supervisor
        asked   = Namespace(**{**vars(args), "command": "claim", "item": items[0], "also": ",".join(items[1:]), "minutes": minutes, "size": 2, "priority": _item_priority(config.parent / BACKLOG, items), "run": f"candidate {repo}", "pid": holder, "polling": True})

        _quietly(asked)
        mine = Queue.from_path(config / "queues" / "builds.json").find(_agent())

        if mine is None or mine.state != "held":
            print(json.dumps({"state": "waiting"}))
            return 0

        _mark_running(config, repo, holder)

    print(json.dumps({"state": "go", "repo": repo, "main": main, "suite": settings.probes[repo] if probing else settings.suites[repo], "minutes": minutes, "entries": [{"item": each.item, "branch": each.branch} for each in entries]}))
    return 0


def _synced(config: Path, settings: Settings, waiting: Waitlist, now: Seconds) -> list[str]:
    """
    Under the lock: bring the waiting list in line with the backlog, and write it when it changed; says what was added or dropped. An item joins each repo (one with a suite, found by its mail code among the item's tags) when its file has the build-test-todo tag and the repo has one local branch for it; it leaves when its file is readable and no longer has the tag, unless a run holds it. The backlog is only read, and the branch is never taken from the file
    """
    tagged = read_backlog(config.parent / BACKLOG)
    codes  = {}

    for repo in settings.suites:
        if settings.is_probe_only(repo):
            continue  # a probe runs main alone: no item joins it

        try:
            if _candidate_repo(config, repo):
                codes[_code(config.parent / repo)] = repo
        except (tomllib.TOMLDecodeError, OSError, UnicodeDecodeError):
            continue  # a repo whose config.toml cannot be read is left out, so a bad file never stops a tick

    if tagged is None:
        return []

    if (admitted := _admitted(config)) is None:
        return []  # the call failed and said why on stderr: add nothing and drop nothing

    held  = {(repo, item) for repo in _running(config) for item in (_request_of(config, repo) or {}).get("items", [])}
    every = {(codes[tag], item) for item, tags in tagged.items() if TODO_TAG in (tags or []) for tag in tags if tag in codes}
    todo  = {(repo, item) for repo, item in every if item in admitted}
    made  = []
    there = {(each.repo, each.item) for each in waiting.entries}
    settled = _settled(config)

    for repo, item in sorted(todo - there - settled):
        root      = config.parent / repo
        branch, _ = _find_branch(root, item)
        entry     = Waiting(item, repo, branch or "", f"{_code(root)}/bli-{item}-engineer", now)

        if branch is not None and has_branch(root, branch) and entry.is_plain():
            waiting.add(entry)
            made.append(f"synced: added item {item} ({branch}) to {repo}")

    gone = [each for each in waiting.entries if tagged.get(each.item) is not None and (each.repo, each.item) not in todo | held]
    waiting.drop(gone)
    _write_settled(config, {(repo, item) for repo, item in settled if (repo, item) in every or tagged.get(item, None) is None})

    if made or gone:
        waiting.to_path(_candidates(config) / WAITING)

    return made + [f"synced: dropped item {each.item} from {each.repo}: no longer at {TODO_TAG}" if (each.repo, each.item) not in every else f"synced: dropped item {each.item} from {each.repo}: build-test would not let it start" for each in gone]


def _admitted(config: Path) -> set[ItemID] | None:
    """
    The items build-test's queue would let start (at or above its entrance, not by-hand, paused or needs-human), from the installed queues tool, so the rule is queues.py's alone; none when the call fails, times out or prints anything but bare six-digit ids, with the reason on stderr
    """
    arch = config.parent / ARCH
    tool = Path.home() / QUEUES_TOOL
    call = [sys.executable, "-I", str(tool), "--command", "next", "--args", json.dumps(["build-test", "--entrance"])]

    try:
        done = subprocess.run(call, capture_output=True, text=True, timeout=QUEUES_SECONDS, cwd=arch, env={**os.environ, "MICA_MICROSPACE_ROOT": str(arch)})
    except (OSError, subprocess.SubprocessError) as error:
        print(f"sync: the queues tool failed ({type(error).__name__}: {error}): nothing added or dropped", file=sys.stderr)
        return None

    lines = done.stdout.split()

    if done.returncode != 0 or not all(re.fullmatch(r"\d{6}", each) for each in lines):
        print(f"sync: the queues tool did not answer with ids (exit {done.returncode}: {(done.stderr or done.stdout).strip()[:200]}): nothing added or dropped", file=sys.stderr)
        return None

    return set(lines)


def _run_cap(config: Path) -> int | None:
    """
    The most items one candidate run takes: build-test's own limit in queues.toml; none when that limit is none (no cap); refuses when the file or the limit cannot be read, so no number is made up
    """
    try:
        limit = tomllib.loads((config.parent / QUEUES).read_text(encoding="utf-8"))["build-test"]["limit"]
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError, KeyError, TypeError) as error:
        raise SystemExit(f"ERROR: cannot read build-test's limit in {QUEUES} ({type(error).__name__}): the plan needs it to cap a run") from None

    if limit == "none":
        return None

    if isinstance(limit, bool) or not isinstance(limit, int) or limit < 1:
        raise SystemExit(f"ERROR: {QUEUES} [build-test]: bad limit {limit!r}: the plan needs a number, or \"none\", to cap a run")

    return limit


def _sync_for_tick(config: Path) -> None:
    """
    Sync the waiting list from the backlog before the tick takes the queue's lock (a plan holds the candidates' lock and then asks for the queue's, so the tick must not take them the other way round); what it did goes to stderr, so the tick's stdout holds only `candidate ready:` lines; a bad candidates.toml is left for the tick to say, and a failure of the sync (a hung or missing git, an unwritable folder) is only printed, so the tick still grants every agent's slot
    """
    try:
        settings = Settings.from_path(config / "queues" / CANDIDATES_TOML)
    except SystemExit:
        return

    if not settings.suites:
        return

    try:
        with _candidate_locked(config):
            waiting = Waitlist.from_path(_candidates(config) / WAITING)

            for line in _synced(config, settings, waiting, time.time()):
                print(line, file=sys.stderr)
    except (SystemExit, OSError, subprocess.SubprocessError, ValueError) as error:
        print(f"sync failed: {type(error).__name__}: {error}", file=sys.stderr)  # the tick's grants for every agent go on


def _settled(config: Path) -> set[tuple[str, str]]:
    """
    The (repo, item) pairs a report settled that may still be at build-test-todo until coord-code moves them: the sync must not add them back; only the plain entries of a file any sandboxed agent may write
    """
    rows = read_json(_candidates(config) / SETTLED, list)
    return {(row[0], row[1]) for row in rows if isinstance(row, list) and len(row) == 2 and all(isinstance(each, str) for each in row) and re.fullmatch(r"\w[\w.-]*", row[0]) and re.fullmatch(r"\d+", row[1])}


def _write_settled(config: Path, pairs: set[tuple[str, str]]) -> None:
    if pairs != _settled(config):
        write_safely(_candidates(config) / SETTLED, json.dumps(sorted(pairs)))


def _candidate_release(args: Namespace) -> int:
    """
    Lift a repo's main-failed hold, when the cause was not main (the Mac: disk, a killed run); the next tick finds the candidate ready again
    """
    config = _config_dir()

    if (repo := _candidate_repo(config, args.repo)) is None:
        return _fail("--repo is a folder directly under the macrospace that has a .microspace")

    with _candidate_locked(config):
        _release_main(config, repo)

    print(f"{repo}: the main-failed hold is lifted")
    return 0


def _candidate_exit(result: dict) -> int | None:
    """
    The suite's outcome as an exit code: 0 for a pass with no item blamed, 1 for a failure (a pass that blamed an item, or a flaky run, counts as one), none when no suite outcome exists (conflict, broken, stopped)
    """
    match result["result"]:
        case "passed" if result["failed"] is None: return 0
        case "passed" | "failed" | "main-failed" | "flaky": return 1
        case _: return None


def _candidate_report(args: Namespace) -> int:
    """
    End a repo's candidate run from the worker's result: drop the entries it settled from the waiting list, clear the running mark, free the slot and mail arch/coord-code what to move; a missing or invalid result is reported as stopped, with nothing merged and nothing dropped
    """
    config = _config_dir()

    if (repo := _candidate_repo(config, args.repo)) is None:
        return _fail("--repo is a folder directly under the macrospace that has a .microspace")

    request = _request_of(config, repo)
    result  = _result_of(config, repo, request)
    began   = request.get("time") if request else None

    with _candidate_locked(config):
        waiting = Waitlist.from_path(_candidates(config) / WAITING)
        entries = waiting.of(repo)
        ran_on  = request["branches"] if request else {}
        by_item = {each.item: each for each in entries if ran_on.get(each.item) == each.branch}
        merged  = [by_item[item] for item in result["merged"] if item in by_item]
        failed  = by_item.get(result["failed"])
        clashes = {row["item"]: row["blockers"] for row in result["conflicts"]}
        lost    = [by_item[item] for item in clashes if item in by_item]
        passed  = result["result"] == "passed"

        done = lost + (merged if passed else []) + ([failed] if failed else [])

        waiting.drop(done)
        waiting.to_path(_candidates(config) / WAITING)
        _write_settled(config, _settled(config) | {(each.repo, each.item) for each in done})

        if result["result"] == "main-failed" and request:
            _note_main_failed(config, repo, request["main"])

        if passed:
            _release_main(config, repo)

        _mark_running(config, repo, None)

        if request and not request["items"] and result["result"] in ("passed", "main-failed", "failed", "flaky"):
            write_safely(_candidates(config) / PROBED, json.dumps({**_probed(config), repo: request["main"]}))  # a probe ran: not again on this sha

        ran = round(time.time() - began) if type(began) in (int, float) else 0
        _log_candidate(_candidates(config) / CANDIDATE_LOG, {"ts": _stamp(time.time()), "repo": repo, "items": list(by_item), "merged": [each.item for each in merged], "conflicts": [each.item for each in lost], "failed": failed.item if failed else None, "result": result["result"], "ran": ran}, time.time())

    # the first free turns a claim asked to yield back to waiting, the second drops it
    for exit_code in (_candidate_exit(result), None):
        _quietly(Namespace(**{**vars(args), "command": "free", "exit": exit_code}))

    moves = [(each, "code-todo", f"branch {each.branch} {_clash(clashes[each.item], entries)[0]}") for each in lost]
    moves += [(failed, "code-todo", f"branch {failed.branch} failed the {repo} candidate's full suite")] if failed else []
    moves += [(each, "test-todo", f"branch {each.branch} passed the {repo} candidate's full suite") for each in merged] if passed else []

    _log(config, f"candidate repo {repo} {result['result']} items {','.join(by_item)} conflicts {','.join(clashes) or 'none'} failed {failed.item if failed else 'none'} ran {ran}s")
    _report_moves(repo, result, moves, config.parent / repo)
    print(f"candidate {result['result']}: merged {','.join(each.item for each in merged) or 'none'}; conflicts {','.join(clashes) or 'none'}" + (f"; {failed.item} failed the suite and goes back" if failed else ""))
    return 0


def _candidate_notify(args: Namespace) -> int:
    """
    Mail arch/coord-code that a repo's candidate keeps failing to run
    """
    config = _config_dir()

    if (repo := _candidate_repo(config, args.repo)) is None:
        return _fail("--repo is a folder directly under the macrospace that has a .microspace")

    _mail(COORD, f"---\nsubject: {repo}: the candidate failed to run {args.failures} times in a row\n---\nThe {repo} candidate ended stopped {args.failures} times in a row, with no result from the worker, so nothing merged. The supervisor backs off up to an hour between tries. Look at the Candidate runs row and its log, and at the worker's.\n")
    return 0


def _request_of(config: Path, repo: str) -> dict | None:
    """
    The run's request, which the supervisor wrote in the host's folder; none when it is missing or not shaped as one
    """
    request = read_json(_candidates(config) / repo / REQUEST, dict)
    entries = request.get("entries")

    if not (isinstance(request.get("id"), str) and isinstance(request.get("main"), str) and isinstance(entries, list)):
        return None

    rows = [row for row in entries if isinstance(row, dict) and isinstance(row.get("item"), str)]
    return request | {"items": [row["item"] for row in rows], "branches": {row["item"]: row.get("branch") for row in rows}}


def _result_of(config: Path, repo: str, request: dict | None) -> dict:
    """
    The worker's result, read as data: it counts only when the request's id matches and every item and result it names is the request's; otherwise the run ended stopped
    """
    text = read_plain(config / CANDIDATES / repo, RESULT, RESULT_BYTES) if request else None

    try:
        data = json.loads(text) if text is not None else None
    except ValueError:
        data = None

    return _clean_result(data, request) or {"result": "stopped", "merged": [], "conflicts": [], "failed": None, "output": "no valid result from the worker"}


def _clean_result(data: object, request: dict | None) -> dict | None:
    """
    The result's parts, each checked against the request; none when anything is off
    """
    if request is None or not isinstance(data, dict) or data.get("id") != request["id"] or data.get("result") not in RESULTS:
        return None

    items    = request["items"]
    merged   = data.get("merged")
    conflict = data.get("conflicts")
    failed   = data.get("failed")
    output   = data.get("output", "")
    named    = isinstance(merged, list) and all(isinstance(each, str) and each in items for each in merged)
    shaped   = isinstance(conflict, list) and all(isinstance(row, dict) and row.get("item") in items and isinstance(row.get("blockers"), list) and all(isinstance(each, str) and (each == MAIN_REF or each in items) for each in row["blockers"]) for row in conflict)

    if not (named and shaped and (failed is None or failed in items) and isinstance(output, str)):
        return None

    return {"result": data["result"], "merged": merged, "conflicts": [{"item": row["item"], "blockers": row["blockers"]} for row in conflict], "failed": failed, "output": output[:RESULT_OUTPUT]}


def _why_not(config: Path, waiting: Waitlist, repo: str, settings: Settings, now: Seconds) -> str | None:
    """
    Why the repo's candidate is not ready: not enough branches yet, or main failed its own suite and has not moved since; a probe repo is ready until main's sha has been probed
    """
    probing = settings.is_probe_only(repo)

    if not probing and (why := waiting.why_not(repo, settings, now)) is not None:
        return why

    failed = _held(config).get(repo)

    if not probing and not settings.suites.get(repo):
        return f"no suite is configured for {repo} in candidates.toml"

    main = _main_sha(config.parent / repo)

    if failed and failed == main:
        return f"main failed its suite at {failed[:10]}: fix main first"

    return f"main at {main[:10]} was probed already: it waits until main moves, or candidate-release lifts the hold" if probing and main and _probed(config).get(repo) == main else None


def _main_sha(root: Path) -> str:
    return git(root, "rev-parse", "--verify", "--quiet", f"refs/heads/{MAIN_REF}^{{commit}}").stdout.strip()


def _note_main_failed(config: Path, repo: str, sha: str) -> None:
    """
    Under the lock: remember the commit the candidate was built on when main failed its own suite, so the candidate is held until main moves
    """
    write_safely(_candidates(config) / MAIN_FAILED, json.dumps({**_held(config), repo: sha}))


def _release_main(config: Path, repo: str) -> None:
    """
    Under the lock: drop the repo's main-failed hold and its probed mark, if it has them
    """
    held = _held(config)

    if held.pop(repo, None) is not None:
        write_safely(_candidates(config) / MAIN_FAILED, json.dumps(held))

    probed = _probed(config)

    if probed.pop(repo, None) is not None:
        write_safely(_candidates(config) / PROBED, json.dumps(probed))


def _probed(config: Path) -> dict[str, str]:
    """
    The sha of main each probe-only repo was last probed on, repo to sha: only the plain string entries of a file any sandboxed agent may write
    """
    marks = read_json(_candidates(config) / PROBED, dict)
    return {repo: sha for repo, sha in marks.items() if isinstance(sha, str)}


def _code(root: Path) -> str:
    """
    The macromail code of a repo's microspace
    """
    conf = root / ".microspace" / "config.toml"
    return tomllib.loads(conf.read_text(encoding="utf-8")).get("mail", {}).get("address", root.name) if conf.is_file() else root.name


def _lead(root: Path) -> Address:
    return f"{_code(root)}/lead-eng"


def _find_branch(root: Path, item: ItemID) -> tuple[str | None, str]:
    """
    The one local branch of the repo whose name holds the item's id, or none and why
    """
    found = git(root, "branch", "--list", f"*{item}*", "--format=%(refname:short)").stdout.split()

    match found:
        case [only]: return only, ""
        case []:     return None, f"{root.name} has no local branch whose name holds {item}: give --branch"
        case _:      return None, f"{root.name} has several branches whose names hold {item} ({', '.join(found)}): give --branch"


def _candidate_repo(config: Path, name: str | None) -> str | None:
    """
    The repo a candidate command is for: a folder directly under the macrospace that has a .microspace; none otherwise
    """
    repo = name or _repo()
    return repo if re.fullmatch(r"\w[\w.-]*", repo) and (config.parent / repo / ".microspace").is_dir() else None


def _running(config: Path) -> dict[str, int]:
    marks = read_json(_candidates(config) / RUNNING, dict)
    return {repo: pid for repo, pid in marks.items() if type(pid) is int and 0 < pid < 2**31}


def _held(config: Path) -> dict[str, str]:
    """
    The main-failed holds, repo to the sha main had: only the plain string entries of a file any sandboxed agent may write
    """
    held = read_json(_candidates(config) / MAIN_FAILED, dict)
    return {repo: sha for repo, sha in held.items() if isinstance(sha, str)}


def _mark_running(config: Path, repo: str, pid: int | None) -> None:
    """
    Under the lock: mark the repo's candidate as run by `pid`, or clear the mark
    """
    marks = {key: value for key, value in _running(config).items() if key != repo}
    path  = _candidates(config) / RUNNING
    write_safely(path, json.dumps(marks if pid is None else {**marks, repo: pid}))


def _report_moves(repo: str, result: dict, moves: list[tuple[Waiting, str, str]], root: Path) -> None:
    """
    Build-queue never moves an item: whatever the result, it mails arch/coord-code (and the repo's lead when main failed) the result and which item goes to which stage and why; coord-code moves them with the queues tool
    """
    lines = "".join(f"- item {each.item} to {stage}: {note}\n" for each, stage, note in moves) or "- none\n"
    held  = f"The candidate's full suite fails on main alone, so no item is blamed and all of them stay waiting. Fix main (or the Mac: disk, a killed run): the candidate is held until main moves, then it runs again. If the cause was the Mac and main is fine, `build-queue candidate-release --repo {repo}` lifts the hold.\n" if result["result"] == "main-failed" else ""
    quiet = "Nothing was merged.\n" if result["result"] == "stopped" else ""
    tail  = f"The last of the suite's output:\n{result['output']}\n" if result["output"] else ""

    _mail(COORD, f"---\nsubject: {repo}: the candidate ended {result['result']}\n---\nThe {repo} candidate ended {result['result']}; the build slot is freed. {quiet}{held}Move these items with the queues tool:\n{lines}{tail}")

    if held:
        _mail(_lead(root), f"---\nsubject: {repo}: main fails its own full suite\n---\n{held}")


def _clash(blockers: list[str], entries: list[Waiting]) -> tuple[str, str]:
    """
    What a branch that did not merge clashed with, and what its engineer does about it
    """
    branches = {other.item: other.branch for other in entries}

    match blockers:
        case ["main"]:
            return "does not merge with main", "Rebase it onto main."
        case []:
            return "does not merge with the other waiting branches together", "Rebase it onto main."
        case _:
            named = ", ".join(f"item {item} (branch {branches.get(item, 'gone')})" for item in blockers)
            return f"does not merge with {named}, which waited with it", "Wait until that item reaches main, then rebase onto main."


@contextmanager
def _candidate_locked(config: Path) -> Iterator[None]:
    """
    The candidate files' lock, in the host's folder; the lock file is opened without following a link
    """
    descriptor = os.open(_candidates(config) / "candidates.lock", os.O_WRONLY | os.O_CREAT | os.O_NOFOLLOW, 0o600)

    with os.fdopen(descriptor, "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        yield


def _candidates(config: Path) -> Path:
    """
    The host's folder (queues/candidates/, which no sandboxed shell can write): the waiting list, the run marks, the holds, the log, the lock, and each repo's request and stop; the worker's own folder is candidates/REPO/, beside queues/
    """
    folder = config / "queues" / CANDIDATES

    if folder.is_symlink():
        raise SystemExit(f"ERROR: {folder} is a symlink: refusing to use it")

    folder.mkdir(parents=True, exist_ok=True)
    return folder


def _log_candidate(path: Path, line: dict, now: Seconds) -> None:
    """
    Append a run to the candidate log and keep 14 days of it
    """
    cut  = now - SLOTS_DAYS * DAY_SECONDS
    rows = [*read_rows(path), line]
    write_safely(path, "".join(f"{json.dumps(row)}\n" for row in rows if datetime.fromisoformat(row["ts"]).timestamp() >= cut))


def _report_candidates(config: Path, days: int, now: Seconds) -> int:
    """
    Per repo: candidates run, the suites that passed, the items released, and the slot minutes for each item released
    """
    path = _candidates(config) / CANDIDATE_LOG
    rows = [each for each in read_rows(path) if datetime.fromisoformat(each["ts"]).timestamp() >= now - days * DAY_SECONDS]

    if not rows:
        print(f"no candidates in the last {days} days")
        return 0

    print(f"candidate log, last {days} days")
    print(f"{'repo':<22} candidates  passed  items released  slot minutes  minutes per item released")

    for repo in sorted({each["repo"] for each in rows}):
        mine     = [each for each in rows if each["repo"] == repo]
        passed   = [each for each in mine if each["result"] == "passed"]
        released = sum(len(each["merged"]) for each in passed)
        minutes  = sum(each["ran"] for each in mine) / 60
        print(f"{repo:<22} {len(mine):>10}  {len(passed):>6}  {released:>14}  {minutes:>12.1f}  {f'{minutes / released:.1f}' if released else '-'}")

    return 0


def _dispatch(args: Namespace) -> int:
    config = _config_dir()

    if args.command == "claim" and args.item is None:
        return _fail("claim needs an item (a backlog item id, or none)")

    if args.command == "tick":
        _sync_for_tick(config)

    with _locked(config):
        path     = config / "queues" / "builds.json"
        queue    = Queue.from_path(path)
        controls = Controls.from_path(config / "queues" / "build-queue.toml", config.parent / QUEUES)
        before   = {each.agent: each.state for each in queue.claims}
        now      = time.time()

        if controls.enforce:
            controls.heat = _heat_level()
            controls.draw = Draw.from_path(Path.home() / THERMAL, now, controls.cooling)
            controls.free_gib = _free_gib() if controls.min_free_gib is not None else None
            _note_heat(config, controls, queue, now)
            _note_disk(config, controls, queue, now)

        queue.sweep(now, config.parent, config / STOPS_FILE, controls.sent_back_grace, config.parent / SENT_BACK)
        queue.restage(config.parent / BACKLOG)
        queue.grant(controls, now)

        asks = queue.ask_yield(controls, now) if controls.enforce else []

        for holder, waiter in asks:
            _log(config, f"asked {holder.address} (item {holder.ids}) to yield for immediate item {waiter.ids} of {waiter.address}")

        code   = _COMMANDS[args.command](args, queue, controls, now, config)
        notices = [(text, told) for text, told in ((_disk_notice(queue, controls), "the disk is low"), (_jam_notice(queue, controls, now), "the build queue is jammed")) if text is not None] if args.command == "tick" else []

        queue.to_path(path)
        _write_events(config, queue.events, now)
        _record(config, queue, controls)
        granted = _newly_granted(queue, before, args.command == "claim")

    sent = _wake(granted, asks, notices, queue.dropped)

    return code or sent


def _stage(backlog: Path, item: ItemID) -> int:
    """
    How far the backlog item is through the stages: 0 when it has no file or no stage tag, else 1 + its place in the order
    """
    if not re.fullmatch(r"\d+", item):
        return 0

    return max((_file_stage(path) for path in _files(backlog, item)), default=0)


def _outside(backlog: Path, items: list[ItemID]) -> tuple[ItemID, str] | None:
    """
    The first item with its stage tag that is outside build-test, test, build-release and review-code-done, since a build or test run happens only in them; a parent counts with its children, and is granted when any of them is in an allowed stage; none when every item is allowed, has no stage tag and no children, or is not a number
    """
    for item in items:
        if not re.fullmatch(r"\d+", item):
            continue

        kids  = _children(backlog, item)
        own   = [tag for path in _files(backlog, item) for tag in _file_tags(path)]
        under = [tag for path in kids for tag in _file_tags(path)]
        found = [*own, *under]

        if any(_allowed(tag) for tag in found):
            continue

        if found or kids:
            return item, (own or under or ["no stage tag"])[0]

    return None


def _no_build_at_test(backlog: Path, items: list[ItemID]) -> ItemID | None:
    """
    The first item tagged no-build that is in the test stage: it has nothing to compile, so its suite runs with no slot; none when there is no such item
    """
    for item in items:
        if not re.fullmatch(r"\d+", item):
            continue

        for path in _files(backlog, item):
            if NO_BUILD in _file_tag_names(path) and any(tag.rpartition("-")[0] == "test" for tag in _file_tags(path)):
                return item

    return None


def _allowed(tag: str) -> bool:
    """
    Whether a build or test run may be claimed for an item with this stage tag: build-test, test and build-release in any step, and review-code-done
    """
    return tag == "review-code-done" or tag.rpartition("-")[0] in ALLOWED_STAGES


def _children(backlog: Path, item: ItemID) -> list[Path]:
    """
    The backlog files tagged parent-ID, with the last 6 digits of the item as ID; none for a file that is not readable text
    """
    found = []

    for path in backlog.glob("*.md"):
        if f"parent-{item[-6:]}" in _file_tag_names(path):
            found.append(path)

    return found


def _files(backlog: Path, item: ItemID) -> list[Path]:
    return [path for path in backlog.glob(f"*{item}-*.md") if re.match(rf"\d*{item}-", path.name)]


def _before(backlog: Path, item: ItemID) -> set[ItemID]:
    """
    The item ids named in the before line of the item's front matter; none for an item that is not a number, has no file or has no before line
    """
    if not re.fullmatch(r"\d+", item):
        return set()

    return {name for path in _files(backlog, item) for name in _file_before(path)}


def _file_before(path: Path) -> set[ItemID]:
    """
    The ids on the before line of one backlog file's front matter; none for a file that is not readable text
    """
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return set()

    head  = re.match(r"---\n(.*?)\n---", text, re.DOTALL)
    found = re.search(r"^before:[ \t]*(.*)$", head.group(1), re.MULTILINE) if head else None
    return set(re.findall(r"\d+", found.group(1))) if found else set()


def _file_tag_names(path: Path) -> list[str]:
    """
    Every tag on the tags line of one backlog file; none for a file that is not readable text or has no tags line
    """
    try:
        tags = re.search(r"^tags:\s*\[(.*)\]", path.read_text(encoding="utf-8"), re.MULTILINE)
    except (OSError, UnicodeDecodeError):
        return []

    return [each.strip() for each in tags.group(1).split(",")] if tags else []


def _file_tags(path: Path) -> list[str]:
    """
    The stage tags of one backlog file, such as review-arch-doing: a tag ending in todo, doing or done, except regression's; none for a file that is not readable text or has no tags line
    """
    found = []

    for tag in _file_tag_names(path):
        stem, _, step = tag.rpartition("-")
        stem = OLD_STAGE_NAMES.get(stem, stem)

        if step in STEPS and stem and not stem.startswith("regression"):
            found.append(f"{stem}-{step}")

    return found


def _file_stage(path: Path) -> int:
    """
    The stage of one backlog file, by its stage tag; 0 for a file that is not readable text, has no tags line or has no known stage tag
    """
    for tag in _file_tags(path):
        stem, _, step = tag.rpartition("-")

        if stem in STAGES:
            return 1 + STAGES.index(stem) * len(STEPS) + STEPS.index(step)

    return 0


def _claim(args: Namespace, queue: Queue, controls: Controls, now: Seconds, config: Path) -> int:
    me = _agent()

    items    = _item_ids(args)
    priority = (args.priority or _item_priority(config.parent / BACKLOG, items) or "medium") if items else "high"

    if priority not in PRIORITIES:
        return _fail(f"unknown priority {priority} (use {', '.join(PRIORITIES)})")

    if args.size not in (1, 2):
        return _fail("--size is 1 or 2")

    if controls.enforce and (outside := _outside(config.parent / BACKLOG, items)):
        _log(config, f"refused {me} items {','.join(items)}: item {outside[0]} is in {outside[1]}")
        return _fail(f"item {outside[0]} is in {outside[1]}: builds and test runs happen only in build-test, test and build-release. Claim again when the item is there.")

    if controls.enforce and (bare := _no_build_at_test(config.parent / BACKLOG, items)):
        _log(config, f"refused {me} item {bare}: no-build")
        return _fail(f"item {bare} is tagged no-build: nothing to compile: run with no slot")

    if (existing := queue.find(me)) is not None:
        return _reclaim(existing, args, queue, controls, now, items)

    queue.release(me, now, "taken")
    queue.claims.append(Claim(me, _address(), items[0] if items else "none", _repo(), args.size, priority, now, "waiting", now, args.minutes, items=items, run=(args.run or "")[:RUN_LENGTH], quiet=getattr(args, "polling", False), pid=args.pid if getattr(args, "polling", False) else None))

    queue.restage(config.parent / BACKLOG)

    mine = queue.find(me)

    queue.note("claim", mine, now)
    queue.grant(controls, now)

    if mine.state == "held":
        mine.pid, mine.auto = args.pid, False
    elif _red_alert.on() and not getattr(args, "polling", False):
        queue.claims.remove(mine)  # 090533: no claim waits during a Red Alert
        queue.note("lapse", mine, now, why="red-alert")
        return _fail("a Red Alert is on: no build waits for a slot")

    _answer(_status(mine, queue, controls, now), args)
    return 0


def _own_claim(existing: Claim, args: Namespace, same: bool) -> str | None:
    """
    A run's answer when the agent already holds a claim, before anything is changed: go inside the agent's own live run (any item), go under its hand claim for the item, a refusal for another item; none when the claim is the run's own, or a waiting hand claim for the item, which the run takes over
    """
    other = existing.state == "held" and existing.pid not in (None, args.pid)

    if other and _inside(existing.pid):
        return OWN_RUN

    if not same:
        return f"you already hold a claim for item {existing.ids}{REFUSED}"

    if other and _alive(existing.pid):
        return f"your claim for item {existing.ids} is held by another process of yours{REFUSED}"

    if existing.state == "held" and existing.pid is None:
        return "go (your hand claim)"

    if existing.state == "waiting":
        existing.pid, existing.quiet = args.pid, True

    return None


def _inside(pid: int) -> bool:
    """
    Whether the process is in this run's process group: a run keeps its command in its caller's group, so a heavy script that started this run is, and a run in a parallel shell is not
    """
    try:
        return os.getpgid(pid) == os.getpgrp()
    except OSError:
        return False


def _reclaim(existing: Claim, args: Namespace, queue: Queue, controls: Controls, now: Seconds, items: list[ItemID]) -> int:
    same = set(existing.items or [existing.item]) <= set(items or ["none"])
    note = "" if same else f"you already hold a claim for item {existing.ids}: "
    auto = existing.auto

    if getattr(args, "polling", False) and (answer := _own_claim(existing, args, same)) is not None:
        print(answer)
        return 0

    if not note:
        was = existing.priority
        existing.items = items
        existing.run   = (args.run or existing.run)[:RUN_LENGTH]

        if args.priority is not None and items:
            existing.priority = args.priority

        if existing.priority != was:
            queue.note("reclaim", existing, now, was=was)
            queue.grant(controls, now)

    if existing.state == "held" and existing.size < args.size:
        queue.note("reclaim", existing, now, was_size=existing.size)
        existing.state, existing.size = "waiting", args.size
        queue.grant(controls, now)

    existing.auto = auto

    match existing.state:
        case "held" if existing.auto:
            existing.since, existing.minutes, existing.pid, existing.auto = now, args.minutes, args.pid, False
        case "held" if args.pid is not None and existing.pid is None:
            existing.since = now
            _answer(note + "go (your hand claim)", args)
            return 0
        case "held":
            existing.since, existing.minutes, existing.pid = now, args.minutes, args.pid

    _answer(note + _status(existing, queue, controls, now), args)
    return 0


def _free(args: Namespace, queue: Queue, controls: Controls, now: Seconds, config: Path) -> int:
    if (mine := queue.find(_agent())) is None:
        print("you hold no claim")
    else:
        ran = getattr(args, "exit", None) if mine.state == "held" else None
        queue.note("free", mine, now, **mine.held_for(now), **({} if ran is None else {"exit": ran}))

        if mine.yield_for is not None and mine.state == "held":
            mine.state, mine.since, mine.took, mine.pid, mine.yield_for = "waiting", now, 0, None, None
            print("freed; your place in line is kept: claim again when the slot is free")
        else:
            queue.claims = [each for each in queue.claims if each.agent != mine.agent]

            if mine.priority == "immediate" and mine.state == "held":
                queue.reserve(mine, now)

    queue.grant(controls, now)
    return 0


def _check(args: Namespace, queue: Queue, controls: Controls, now: Seconds, config: Path) -> int:
    mine = queue.find(_agent()) if controls.enforce else None
    print("yield" if mine is not None and mine.state == "held" and mine.yield_for is not None else "ok")
    return 0


def _sent_back(args: Namespace, queue: Queue, controls: Controls, now: Seconds, config: Path) -> int:
    """
    034639: yes when the item, and every item of the caller's claim, has a send-back mark newer than --since; the item is --item, else the bli-ID- of the agent's name, and with neither the answer is no
    """
    if (since := _since(args.since)) is None:
        return _fail(f"sent-back needs --since, a time in ISO 8601 with Z or an offset, not {args.since!r}")

    agent = os.environ.get("MICA_AGENT", "")

    if (item := args.item or ((found := BOARD_ITEM.search(agent)) and found[1])) is None:
        print("no")
        return 0

    mine  = queue.find(agent) if agent else None
    items = list(dict.fromkeys([item, *([] if mine is None else [each for each in mine.items or [mine.item] if each != "none"])]))

    try:
        times = [_mark_time(config.parent / SENT_BACK, each) for each in items]
    except MarkError as error:
        return _fail(str(error))

    print("yes" if all(each is not None and each > since for each in times) else "no")
    return 0


class MarkError(Exception): ...


def _since(text: str | None) -> Seconds | None:
    """
    An ISO 8601 time with Z or an offset, as seconds; none for a missing, bad or naive one
    """
    try:
        when = datetime.fromisoformat(text.removesuffix("Z") + "+00:00" if text and text.endswith("Z") else text or "")
    except ValueError:
        return None

    return None if when.tzinfo is None else when.timestamp()


def _mark_time(folder: Path, item: ItemID) -> Seconds | None:
    """
    034639: when the item was last sent back, from its mark (a 6-digit id, or the full id that ends with one): none when the folder or the mark is not there; a mark that is a link, not a regular file or not a time refuses, without echoing it
    """
    if not re.fullmatch(r"\d{6}|\d{14}", item):
        return None

    path = folder / item[-6:]

    try:
        descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except FileNotFoundError:
        return None
    except OSError as error:
        raise MarkError(f"cannot read the send-back mark {path} ({type(error).__name__})") from None

    try:
        if not stat.S_ISREG(os.fstat(descriptor).st_mode):
            raise MarkError(f"the send-back mark {path} is not a regular file")
        text = os.read(descriptor, MARK_BYTES).decode("utf-8", errors="replace")
    finally:
        os.close(descriptor)

    if (when := _since(text.split(maxsplit=1)[0] if text.split() else "")) is None:
        raise MarkError(f"the send-back mark {path} does not start with a time")

    return when


def _sent_back_before(claim: Claim, folder: Path, now: Seconds, grace: Seconds) -> bool:
    """
    Whether every item of the claim was sent back after the claim was made, at least `grace` seconds ago; a claim with no item, or an unreadable mark, keeps the claim
    """
    items = [each for each in claim.items or [claim.item] if each != "none"]

    try:
        times = [_mark_time(folder, each) for each in items]
    except MarkError:
        return False

    return bool(times) and all(each is not None and claim.time < each <= now - grace for each in times)


def _is_gib(text: str) -> bool:
    return text.replace(".", "", 1).isascii() and text.replace(".", "", 1).isdigit()


def _set(args: Namespace, queue: Queue, controls: Controls, now: Seconds, config: Path) -> int:
    if args.key == "limit" and _red_alert.on():
        if re.fullmatch(r"[0-9]+", str(args.value)) is None or not _red_alert.set_builds(int(args.value)):
            return _fail("during a Red Alert, set --key limit needs --value a number")

        _log(config, f"{_address()} set the Red Alert builds to {args.value}")
        print(f"builds is now {args.value}; this limit ends with the Red Alert")
        return 0

    if controls.source != "build-queue.toml":
        return _fail(f"the limit is in {controls.source}, which no tool writes: the human removes that table, then build-queue set works again")

    match args.key, args.value:
        case "limit", "none":
            controls.limit = None
        case "limit", str(number) if number.isdigit():
            controls.limit = int(number)
        case "enforce", "on" | "off":
            controls.enforce = args.value == "on"
        case "cooling", "on" | "off":
            controls.cooling = args.value == "on"
        case "min-free-gib", "none":
            controls.min_free_gib = None
        case "min-free-gib", str(number) if _is_gib(number):
            controls.min_free_gib = float(number) if "." in number else int(number)
        case _:
            return _fail("set needs --key limit with --value a number or none, --key enforce or --key cooling with --value on or off, or --key min-free-gib with --value a number of GiB or none")

    controls.to_path(config / "queues" / "build-queue.toml")
    _log(config, f"{_address()} set {args.key} to {args.value}")
    queue.grant(controls, now)

    print(f"{args.key} is now {args.value}")
    return 0


def _show(args: Namespace, queue: Queue, controls: Controls, now: Seconds, config: Path) -> int:
    limit = controls.limit if controls.limit is not None else "none"
    heat  = f"heat: {controls.heat_name}{'' if controls.cap is None else f', {controls.cap}'}"
    disk  = "" if controls.min_free_gib is None else f"disk: {'no reading' if controls.free_gib is None else f'{controls.free_gib:.0f} GiB free'}, floor {controls.min_free_gib:g}{', 0' if controls.disk_low else ''}"
    heat  = f" ({'; '.join(each for each in (heat, disk) if each)})" if controls.enforce else ""
    print(f"limit {limit}{heat}, entrance {controls.entrance or 'open'}, {'enforced' if controls.enforce else 'not enforced'}, slots in use {queue.in_use()}")

    if controls.draw is not None:
        print(controls.draw.describe())

    if not queue.claims:
        print("no claims")

    for each in queue.reserved:
        print(f"reserved {each.claim.address:<24} item {each.claim.ids:<8} size {each.claim.size}  for {round(each.until - now)}s more")

    for each in queue.ordered():
        how = f"pid {each.pid}" if each.pid else "hand"
        print(f"{each.state:<8} {each.address:<24} item {each.ids:<8} size {each.size}  {each.priority:<9} {each.repo:<20} {_age(each.time, now)}  {how}")

    print("queue rules: build-queue rules")
    return 0


def _rules(args: Namespace, queue: Queue, controls: Controls, now: Seconds, config: Path) -> int:
    print(RULES, end="")
    return 0


def _tick(args: Namespace, queue: Queue, controls: Controls, now: Seconds, config: Path) -> int:
    """
    Sweep and grant (done by the caller), then say which repos have a candidate ready and not running; tick starts nothing
    """
    try:
        settings = Settings.from_path(config / "queues" / CANDIDATES_TOML)
        waiting  = Waitlist.from_path(_candidates(config) / WAITING)
        running  = _running(config)
    except SystemExit as error:
        print(error, file=sys.stderr)
        return 0

    for repo in dict.fromkeys([*(each.repo for each in waiting.entries), *(each for each in settings.suites if settings.is_probe_only(each))]):
        if _why_not(config, waiting, repo, settings, now) is None and not ((pid := running.get(repo)) is not None and _alive(pid)):
            print(f"candidate ready: {repo}")

    return 0


def _report(args: Namespace, queue: Queue, controls: Controls, now: Seconds, config: Path) -> int:
    if args.by == "candidate":
        return _report_candidates(config, args.days, now)

    events = _read_events(config, now - args.days * DAY_SECONDS)

    if not events:
        print(f"no slot events in the last {args.days} days")
        return 0

    spans  = sleep_spans(min(_event_start(each) for each in events), now, now)
    events = _awake_events(events, spans)

    print(f"slot log, last {args.days} days, by {args.by}; the heat is counted only from calls that saw it; times are awake time, the Mac's sleep left out")
    print(f"{args.by:<22} claims  wait p50/p90   idle p50/p90   held p50/p90   held of command minutes")

    for key in sorted({each[args.by] for each in events if args.by in each}):
        mine = [each for each in events if each.get(args.by) == key]
        held = [each for each in mine if "held" in each]
        used = [each["held"] / (each["minutes"] * 60) for each in held if each["minutes"]]
        pct  = f"{statistics.median(used):.0%}" if used else "-"
        print(f"{key:<22} {sum(1 for each in mine if each['event'] == 'claim'):>6}  {_spread(mine, 'grant', 'wait'):<14} {_spread(mine, 'take', 'idle'):<14} {_spread(held, None, 'held'):<14} {pct}")

    one, zero = _cap_hours(events, now, spans)
    print(f"heat: {one:.1f} hours at cap 1, {zero:.1f} hours at cap 0")
    return 0


_COMMANDS = {"check": _check, "claim": _claim, "free": _free, "report": _report, "rules": _rules, "sent-back": _sent_back, "set": _set, "show": _show, "tick": _tick}


def _newly_granted(queue: Queue, before: dict[AgentName, str], skip_caller: bool) -> list[Claim]:
    """
    The waiting claims granted, and so taken for their agents, by this run, to be mailed; a claiming caller gets its own answer, so it is not mailed
    """
    me = os.environ.get("MICA_AGENT") if skip_caller else None
    return [each for each in queue.claims if each.state == "held" and before.get(each.agent) == "waiting" and each.agent != me and not each.quiet]


def _wake(granted: list[Claim], asks: list[tuple[Claim, Claim]] = (), notices: list[tuple[str, str]] = (), dropped: list[Claim] = ()) -> int:
    """
    Mail the claims granted by this run, and the holders asked to yield, after the lock is released; a failed mail is reported on stderr but does not fail the call: the claim or free itself worked
    """
    failed = [each for each in granted if not _mail_go(each)]

    for each in granted:
        print(f"ERROR: could not mail {each.address}" if each in failed else f"granted {each.address} (item {each.ids})", file=sys.stderr if each in failed else sys.stdout)

    for holder, waiter in asks:
        sent = _mail_yield(holder, waiter)
        print(f"asked {holder.address} (item {holder.ids}) to yield" if sent else f"ERROR: could not mail {holder.address}", file=sys.stdout if sent else sys.stderr)

    for each in dropped:
        sent = _mail_dropped(each)
        print(f"dropped {each.address} (item {each.ids}): stopped" if sent else f"ERROR: could not mail {each.address}", file=sys.stdout if sent else sys.stderr)

    for notice, told in notices:
        sent = _mail(COORD, notice)
        print(f"told {COORD} {told}" if sent else f"ERROR: could not mail {COORD}", file=sys.stdout if sent else sys.stderr)

    return 0


def _disk_notice(queue: Queue, controls: Controls) -> str | None:
    """
    The mail that tells coord-code the disk is low, once for each low spell (the queue keeps a flag until the space is back); none otherwise
    """
    if not controls.disk_low:
        unread = controls.enforce and controls.min_free_gib is not None and controls.free_gib is None
        queue.disk_mailed = queue.disk_mailed and unread
        return None

    if queue.disk_mailed:
        return None

    queue.disk_mailed = True
    waiting = ", ".join(f"{each.address} (item {each.ids})" for each in queue.ordered() if each.state == "waiting") or "none yet"
    return (
        "---\nsubject: the disk is low: sweep\n---\n"
        f"The data volume has {controls.free_gib:.0f} GiB free, below the build queue's floor of {controls.min_free_gib:g} GiB, so no build slot is granted.\n"
        f"Waiting claims: {waiting}.\n"
        "Run sweep-rust-caches with days 1: mail wakes each waiting agent when the space is back.\n"
    )


def _jam_notice(queue: Queue, controls: Controls, now: Seconds) -> str | None:
    """
    The mail that tells coord-code the queue is jammed: an immediate claim has waited JAM_SECONDS with no grant in that time, and a hand claim holds a slot; sent again every JAM_REPEAT_SECONDS while it lasts, none otherwise
    """
    held   = [each for each in queue.claims if each.state == "held"]
    skip   = {each.agent for each in (*queue.hot(controls), *queue.warm(controls, now))}
    first  = next((each for each in queue.ordered() if each.state == "waiting" and each.priority == "immediate" and not each.at_entrance(controls) and each.agent not in skip), None)
    jammed = first is not None and now - first.time >= JAM_SECONDS and all(now - each.granted_at >= JAM_SECONDS for each in held) and any(each.pid is None for each in held)

    if not jammed:
        queue.jam_mailed = 0
        return None

    if now - queue.jam_mailed < JAM_REPEAT_SECONDS:
        return None

    queue.jam_mailed = now
    lines = "".join(f"- {each.address} (item {each.ids}), size {each.size}, {'a script' if each.pid else 'a hand claim'}, held {_age(each.took or each.since, now)}\n" for each in held)
    return (
        "---\nsubject: the build queue is jammed\n---\n"
        f"Immediate claim {first.address} (item {first.ids}, size {first.size}) has waited {_age(first.time, now)} with no slot granted.\n"
        f"Held:\n{lines}"
        f"The limit in force is {controls.effective}, with {max((controls.effective or 0) - queue.in_use(), 0)} free.\n"
        "A script's claim is building. Mail each hand claim's agent to ask whether it is building.\n"
        "If that agent is stopped, tell wow/flow-lead: archiving it drops its claim at the next tick.\n"
    )


def _agent_gone(claim: Claim, root: Path) -> bool:
    """
    Whether a hand claim's agent has no package with its stamp in the repo, its agents/, its worktrees/ or its worktrees/agents/; unknown (a script's claim, an unsplittable name, no .microspace, an unreadable agent.json) is never gone
    """
    if claim.pid is not None or (match := STAMP.match(claim.agent)) is None or not (repo := root / claim.repo / ".microspace").is_dir():
        return False

    name    = match["name"]
    stamp   = claim.agent.removesuffix(f"-{name}")
    folders = (repo.parent, repo.parent / "agents", repo.parent / "worktrees", repo.parent / "worktrees" / "agents")
    own     = [each / f"{name}{AGENT_SUFFIX}" / "agent.json" for each in folders]
    others  = [path for each in folders for path in sorted(each.glob(f"*{AGENT_SUFFIX}/agent.json")) if path not in own]

    for path in (*own, *others):
        try:
            if path.is_file() and json.loads(path.read_text(encoding="utf-8")).get("stamp") == stamp:
                return False
        except (OSError, ValueError, AttributeError):
            return False

    return True


def _could_stop(claim: Claim) -> bool:
    """
    Whether a claim is one a stop may drop: no pid, and waiting, or held by the queue's grant and never claimed again; a started build is never cut off
    """
    return claim.pid is None and (claim.state == "waiting" or (claim.state == "held" and claim.auto)) and STAMP.match(claim.agent) is not None


def _stop_marks(stops: Path) -> list | None:
    """
    The `stops` list of maha's state file; None when unknown (no file, unreadable, another shape)
    """
    try:
        marks = json.loads(stops.read_text(encoding="utf-8"))["stops"]
    except (OSError, ValueError, KeyError, TypeError):
        return None

    return marks if isinstance(marks, list) else None


def _self_stopped(claim: Claim, marks: list) -> bool:
    """
    Whether the claim's agent stopped itself (maha's stop mark: stopped, set by its own CODE/STAMP); a held claim counts only when granted after the stop; a pending mark, an unreadable one or an unreadable time is never a stop
    """
    stamp = claim.agent.removesuffix(f"-{STAMP.match(claim.agent)['name']}")
    code  = claim.address.split("/")[0]

    try:
        mark = next((each["stop"] for each in marks if each["microspace"] == claim.repo and each["stamp"] == stamp), None)

        if mark is None or mark["state"] != "stopped" or mark["by"] != f"{code}/{stamp}":
            return False

        return claim.state == "waiting" or claim.granted_at > datetime.fromisoformat(mark["at"]).timestamp()
    except (ValueError, KeyError, TypeError, AttributeError):
        return False


def _mail_dropped(claim: Claim) -> bool:
    body = (
        "---\nsubject: your build claim was dropped\n---\n"
        f"Your claim for {claim.ids} was dropped because you stopped yourself. If you are running again, claim again.\n"
    )
    return _mail(claim.address, body)


def _mail_go(claim: Claim) -> bool:
    body = (
        "---\nsubject: your build slot is free: go\n---\n"
        f"Your build slot is free: go. Item {claim.ids}, size {claim.size}.\n"
        f"It is already yours, held for up to {LAPSE_MINUTES} awake minutes: build now, then `build-queue free`. `build-queue claim {claim.ids}` renews it.\n"
        f"Start the build as `{' '.join(PREFIX)} CMD`, so the apps and voice keep the cores.\n"
    )
    return _mail(claim.address, body)


def _mail_yield(holder: Claim, waiter: Claim) -> bool:
    body = (
        "---\nsubject: yield: an immediate build waits\n---\n"
        f"Yield: immediate item {waiter.ids} ({waiter.address}) waits for a slot you hold (item {holder.ids}, size {holder.size}).\n"
        "Finish your current run, then `build-queue free` and claim again: your place in line is kept. Start no other run first.\n"
    )
    return _mail(holder.address, body)


def _mail(address: Address, body: str) -> bool:
    try:
        result = subprocess.run(
            ["fx-macromail", "send", "--microbox", os.environ["MICA_MICROSPACE_ROOT"], "--address", address],
            input          = body,
            text           = True,
            timeout        = MAIL_TIMEOUT,
            capture_output = True,
        )
    except (OSError, subprocess.TimeoutExpired):
        return False

    return result.returncode == 0


def _answer(answer: str, args: Namespace) -> None:
    """
    Print a claim's answer; a hand claim's go also names, on stderr, the priority prefix its builds start under (a run's claim starts its own command, and callers read stdout)
    """
    print(answer)

    if answer.startswith("go") and not getattr(args, "polling", False):
        print(f"start your build as: {' '.join(PREFIX)} CMD", file=sys.stderr)


def _status(claim: Claim, queue: Queue, controls: Controls, now: Seconds) -> str:
    if claim.state != "waiting":
        return "go" if controls.enforce else "go (the build queue is not enforced yet)"

    if claim.at_entrance(controls):
        return f"waiting: held at the entrance (closed at {controls.entrance}); end your turn: mail wakes you after the entrance opens and someone runs free or set"

    if any(claim is each for each in queue.hot(controls)):
        by_heat = not queue.fits(claim, controls.heat_limit)
        queue.note("hot", claim, now, why=",".join((["heat"] if by_heat else []) + (["disk"] if controls.disk_low else [])))
        return _hot_answer(controls, by_heat)

    if any(claim is each for each in queue.warm(controls, now)):
        queue.note("hot", claim, now, why="watts")
        return _watts_answer(controls)

    line  = [each for each in queue.ordered() if each.state == "waiting"]
    ahead = next((index for index, each in enumerate(line) if each is claim), len(line))
    return f"waiting ({ahead} ahead): end your turn: mail wakes you when your slot is free"


def _hot_answer(controls: Controls, by_heat: bool = True) -> str:
    heat = f"the Mac is hot: thermal pressure {controls.heat_name}"
    disk = f"the disk is low: {controls.free_gib:.0f} GiB free, floor {controls.min_free_gib:g} GiB; run sweep-rust-caches with days 1" if controls.disk_low else ""

    match by_heat, controls.disk_low:
        case True, False:  return f"waiting ({heat}); end your turn: mail wakes you when the Mac cools and your slot is free"
        case False, _:     return f"waiting ({disk}); end your turn: mail wakes you when the disk has space and your slot is free"
        case True, True:   return f"waiting ({heat}, and {disk}); end your turn: mail wakes you when the Mac cools, the disk has space and your slot is free"


def _watts_answer(controls: Controls) -> str:
    return f"waiting (the Mac is near its power budget: {controls.draw.watts:.1f} W of {controls.draw.budget:.1f} W); end your turn: mail wakes you when the load falls and your slot is free"


def _thermal_lines(folder: Path, now: Seconds) -> list[tuple[Seconds, float]]:
    """
    The (time, watts) lines of maha's thermal log for the last day and the one before, oldest first; a line that does not parse is skipped
    """
    lines = []

    for back in range(THERMAL_DAYS, -1, -1):
        path = folder / f"{datetime.fromtimestamp(now - back * DAY_SECONDS).date()}.jsonl"

        for text in path.read_text(encoding="utf-8", errors="replace").splitlines() if path.is_file() else []:
            try:
                row   = json.loads(text)
                at    = datetime.fromisoformat(row["at"]).timestamp()
                watts = row["watts"]
            except (ValueError, KeyError, TypeError):
                continue

            if isinstance(watts, (int, float)) and not isinstance(watts, bool):
                lines.append((at, float(watts)))

    return sorted(lines)


def _wake_time() -> Seconds | None:
    """
    The last wake of the Mac in epoch seconds, from sysctl kern.waketime; None when it cannot be read
    """
    try:
        out = subprocess.run(WAKE_COMMAND, capture_output=True, text=True, timeout=HEAT_TIMEOUT).stdout
    except (OSError, subprocess.SubprocessError):
        return None

    match = re.search(r"sec = (\d+)", out)
    return float(match[1]) if match else None


def sleep_spans(first: Seconds, last: Seconds, now: Seconds, folder: Path | None = None) -> list[tuple[Seconds, Seconds]]:
    """
    The Mac's sleep spans touching first to last, as (start, end) pairs: each gap of over SLEEP_GAP seconds between lines of maha's heat log, and the open end after the last line up to the last wake; none where no log is kept
    """
    folder = folder or Path.home() / THERMAL
    day    = datetime.fromtimestamp(first).date() - timedelta(days=1)
    stop   = datetime.fromtimestamp(last).date() + timedelta(days=1)
    times  = []

    while day <= stop:
        path = folder / f"{day}.jsonl"

        for text in path.read_text(encoding="utf-8", errors="replace").splitlines() if path.is_file() else []:
            try:
                times.append(datetime.fromisoformat(json.loads(text)["at"]).timestamp())
            except (ValueError, KeyError, TypeError):
                continue

        day += timedelta(days=1)

    times.sort()
    spans = [(one, two) for one, two in zip(times, times[1:]) if two - one > SLEEP_GAP]

    # the days read end a day after last: when now is further on, lines after them are unread, so the open end is not known
    if times and now - times[-1] > SLEEP_GAP and now - last < DAY_SECONDS and (wake := _wake_time()) is not None and wake > times[-1]:
        spans.append((times[-1], min(wake, now)))

    return spans


def asleep_in(spans: list[tuple[Seconds, Seconds]], start: Seconds, end: Seconds) -> Seconds:
    """
    The seconds of start to end that fall inside the sleep spans
    """
    return sum(max(0.0, min(end, two) - max(start, one)) for one, two in spans)


def asleep(start: Seconds, end: Seconds, now: Seconds | None = None, folder: Path | None = None) -> Seconds:
    """
    The seconds of start to end the Mac was asleep
    """
    return asleep_in(sleep_spans(start, end, end if now is None else now, folder), start, end)


AWAKE_FIELDS = (("wait", "grant"), ("idle", "take"), ("held", None))


def _event_start(event: dict) -> Seconds:
    """
    The time the earliest of the event's wait, idle or held span began
    """
    at = datetime.fromisoformat(event["ts"]).timestamp()
    return at - max((event[name] for name, _ in AWAKE_FIELDS if isinstance(event.get(name), (int, float))), default=0)


def _awake_events(events: list[dict], spans: list[tuple[Seconds, Seconds]]) -> list[dict]:
    """
    Copies of the events with the sleep inside each wait, idle and held span taken out of it; the log itself stays wall-clock
    """
    out = []

    for each in events:
        at   = datetime.fromisoformat(each["ts"]).timestamp()
        copy = dict(each)

        for name, kind in AWAKE_FIELDS:
            if isinstance(each.get(name), (int, float)) and (kind is None or each["event"] == kind):
                copy[name] = max(0.0, each[name] - asleep_in(spans, at - each[name], at))

        out.append(copy)

    return out


def _record(config: Path, queue: Queue, controls: Controls) -> None:
    """
    Add a line to builds.log for each claim, grant, free, drop and hot answer of the run, with the watts, the budget and the heat, so the budget can be measured
    """
    draw   = controls.draw
    figure = lambda value: "none" if value is None else f"{value:.1f}"
    state  = f"in_use={queue.in_use()} watts={figure(draw and draw.watts)} budget={figure(draw and draw.budget)} heat={'none' if controls.heat is None else controls.heat}"

    lines = []

    for each in (each for each in queue.events if each["event"] in RECORDED):
        why = each.get("why") or ("gone" if each["minutes"] is None else "minutes") if each["event"] in ("hot", "lapse") else ""
        lines.append(f"{each['ts']} {RECORDED[each['event']]} agent={each['agent']} item={each['item']} size={each['size']} priority={each['priority']} {state}{f' why={why}' if why else ''}\n")

    if lines:
        with open(config / "queues" / "builds.log", "a", encoding="utf-8") as log:
            log.writelines(lines)


def _heat_level() -> int | None:
    """
    macOS's thermal pressure level, 0 (nominal) to 4 (sleeping); None when it cannot be read
    """
    try:
        result = subprocess.run(["notifyutil", "-g", HEAT_KEY], capture_output=True, text=True, timeout=HEAT_TIMEOUT)
    except (OSError, subprocess.TimeoutExpired):
        return None

    found = re.search(r"(\d+)\s*$", result.stdout) if result.returncode == 0 else None
    return int(found[1]) if found else None


def _free_gib() -> float | None:
    """
    The free space of the data volume in GiB; None when it cannot be read
    """
    try:
        return shutil.disk_usage(DATA_VOLUME).free / GIB
    except OSError:
        return None


def _alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True

    return True


def _config_dir() -> Path:
    """
    The one macrospace config folder the laptop's build queue lives in: [build-queue] home of the user's macrospace.local.toml or macrospace.toml; no fallback
    """
    folder = Path.home() / ".config" / "fx-agents"

    for name in ("macrospace.local.toml", "macrospace.toml"):
        try:
            data = tomllib.loads((folder / name).read_text(encoding="utf-8"))
        except FileNotFoundError:
            continue
        except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError) as error:
            raise SystemExit(f"ERROR: cannot read {folder / name}: {error}") from None

        table = data.get("build-queue", {})

        if isinstance(table, dict) and isinstance(home := table.get("home"), str) and home:
            return Path(home).expanduser()

    raise SystemExit(f"ERROR: [build-queue] home is not set in {folder / 'macrospace.toml'}: the build queue needs the macrospace config folder it lives in")


def _agent() -> AgentName:
    if not (agent := os.environ.get("MICA_AGENT")):
        raise SystemExit("ERROR: MICA_AGENT is not set; run this script through MICA")
    return agent


def _item_ids(args: Namespace) -> list[ItemID]:
    """
    Every id the build covers, in order and without repeats: those in item (comma separated) then those in also; none gives no ids
    """
    ids = [each.strip() for each in f"{args.item},{args.also or ''}".split(",") if each.strip() not in ("", "none")]
    return list(dict.fromkeys(ids))


def _address() -> Address:
    """
    The caller's macromail address, CODE/NAME: the microspace's code, and the agent's name after its start stamp
    """
    root = Path(os.environ["MICA_MICROSPACE_ROOT"])
    conf = root / ".microspace" / "config.toml"
    code = tomllib.loads(conf.read_text(encoding="utf-8")).get("mail", {}).get("address", root.name) if conf.is_file() else root.name

    if not (match := STAMP.match(_agent())):
        raise SystemExit(f"ERROR: cannot find an agent name in MICA_AGENT ({_agent()})")

    return f"{code}/{match['name']}"


def _repo() -> str:
    return Path(os.environ.get("MICA_MICROSPACE_ROOT") or ".").name


def _age(then: Seconds, now: Seconds) -> str:
    seconds = int(now - then)
    return f"{seconds // 3600}h{seconds % 3600 // 60:02d}m" if seconds >= 3600 else f"{seconds // 60}m{seconds % 60:02d}s"


def _stamp(now: Seconds) -> str:
    return datetime.fromtimestamp(now).astimezone().isoformat(timespec="seconds")


def _read_events(config: Path, since: Seconds = 0) -> list[dict]:
    """
    The slot log's events from `since` on, oldest first
    """
    path = config / "queues" / "slots.jsonl"
    rows = []

    for line in path.read_text(encoding="utf-8", errors="replace").splitlines() if path.is_file() else []:
        try:
            row = json.loads(line)
            at  = datetime.fromisoformat(row["ts"]).timestamp()
            row["event"]
        except (ValueError, KeyError, TypeError):
            continue

        if isinstance(row, dict) and at >= since:
            rows.append(row)

    return rows


def _write_events(config: Path, events: list[dict], now: Seconds) -> None:
    """
    Append the run's events to the slot log, and trim it to 14 days
    """
    path = config / "queues" / "slots.jsonl"

    if events:
        with open(path, "a", encoding="utf-8") as log:
            log.writelines(json.dumps(each) + "\n" for each in events)

    if path.is_file() and (rows := _read_events(config)) and (kept := _read_events(config, now - SLOTS_DAYS * DAY_SECONDS)) != rows:
        path.write_text("".join(json.dumps(each) + "\n" for each in kept), encoding="utf-8")


def _note_heat(config: Path, controls: Controls, queue: Queue, now: Seconds) -> None:
    """
    Log the thermal level when it differs from the last one logged
    """
    last = next((each for each in reversed(_read_events(config)) if each["event"] == "heat"), None)

    if last is None or last.get("level") != controls.heat:
        queue.events.append({"ts": _stamp(now), "event": "heat", "level": controls.heat, "cap": controls.cap, "limit": controls.effective})


def _note_disk(config: Path, controls: Controls, queue: Queue, now: Seconds) -> None:
    """
    Log the disk when it turns low or recovers, once per change; nothing while no floor is set
    """
    if controls.min_free_gib is None or controls.free_gib is None:
        return

    last = next((each for each in reversed(_read_events(config)) if each["event"] == "disk"), None)

    if controls.disk_low != (last is not None and last["low"]) and (last is not None or controls.disk_low):
        queue.events.append({"ts": _stamp(now), "event": "disk", "low": controls.disk_low, "free_gib": round(controls.free_gib, 1), "floor_gib": controls.min_free_gib})


def _spread(rows: list[dict], event: str | None, field_name: str) -> str:
    """
    The median and p90 of a field over the rows of an event, in minutes
    """
    values = sorted(each[field_name] for each in rows if (event is None or each["event"] == event) and field_name in each)

    if not values:
        return "-"

    return f"{statistics.median(values) / 60:.1f}m/{values[math.ceil(0.9 * len(values)) - 1] / 60:.1f}m"


def _cap_hours(events: list[dict], now: Seconds, spans: list[tuple[Seconds, Seconds]]) -> tuple[float, float]:
    """
    The awake hours the logged heat held the limit at 1 and at 0, each level lasting until the next logged one, less the sleep inside it
    """
    heat   = [each for each in events if each["event"] == "heat"]
    starts = [datetime.fromisoformat(each["ts"]).timestamp() for each in heat]
    ends   = [*starts[1:], now]
    hours  = {1: 0.0, 0: 0.0}

    for each, start, end in zip(heat, starts, ends):
        if each["cap"] in hours:
            hours[each["cap"]] += (end - start - asleep_in(spans, start, end)) / 3600

    return hours[1], hours[0]


def _read_heavy(path: Path) -> dict | None:
    """
    The [heavy] table of queues.toml, or None when the file or the table is missing
    """
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
    except tomllib.TOMLDecodeError as error:
        raise SystemExit(f"ERROR: queues.toml: {error}") from None

    heavy = data.get("heavy")

    if heavy is not None and not isinstance(heavy, dict):
        raise SystemExit("ERROR: queues.toml: [heavy] is a table")

    return heavy


def _entrance(open_for: object) -> str:
    """
    The entrance a [heavy] open-for means: open-for X lets in X and above, so the entrance is the priority below X; none is open and closed lets nothing in
    """
    if open_for == "none":
        return "open"

    if open_for in ("closed", "ubermax"):
        return PRIORITIES[0]

    if open_for in PRIORITIES[:-1]:
        return PRIORITIES[PRIORITIES.index(open_for) + 1]

    raise SystemExit(f"ERROR: queues.toml [heavy]: unknown open-for {open_for!r}")


def _log(config: Path, line: str) -> None:
    with open(config / "queues" / "builds.log", "a", encoding="utf-8") as log:
        log.write(f"{datetime.now().astimezone().isoformat(timespec='seconds')} {line}\n")


@contextmanager
def _locked(config: Path) -> Iterator[None]:
    folder = config / "queues"
    folder.mkdir(exist_ok=True)

    with open(folder / "builds.lock", "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        yield


def _fail(message: str) -> int:
    print(f"ERROR: {message}", file=sys.stderr)
    return 1


def _create_arg_parser() -> ArgumentParser:
    ap = ArgumentParser(description="The build queue: claim a slot before a build, free it after")
    ap.add_argument("--command",  required=True, choices=sorted([*_COMMANDS, "run", "candidate-add", "candidate-notify", "candidate-plan", "candidate-release", "candidate-report", "candidate-show"]))
    ap.add_argument("--item",     default=None,  help="for claim: a backlog item id, or none; for sent-back: the item (default the bli-ID- of the agent's name)")
    ap.add_argument("--since",    default=None,                      help="for sent-back: when the run started, ISO 8601 with Z or an offset")
    ap.add_argument("--also",     default=None,                      help="for claim: more item ids the build covers, comma separated")
    ap.add_argument("--size",     type=int, default=1,               help="for claim: 1 (light) or 2 (heavy); default 1")
    ap.add_argument("--priority", default=None,                      help="for claim: the item's priority; a new claim defaults to its item's priority, else medium, a claim made again keeps its own")
    ap.add_argument("--minutes",  type=int, default=DEFAULT_MINUTES, help="for claim: ignored (a forgotten hand claim lapses after a fixed 60 awake minutes)")
    ap.add_argument("--pid",      type=int, default=None,            help="for claim, by a script: its own process id")
    ap.add_argument("--days",     type=int, default=7,               help="for report: how many days back; default 7")
    ap.add_argument("--by",       default="repo", choices=("repo", "item", "candidate"), help="for report: group by repo or item, or candidate for the candidate log; default repo")
    ap.add_argument("--repo",     default=None,                      help="for the candidate commands: the repo's folder name; default the caller's own")
    ap.add_argument("--branch",   default=None,                      help="for candidate-add: the reviewed branch that waits")
    ap.add_argument("--failures", type=int, default=0,               help="for candidate-notify: how many runs in a row failed")
    ap.add_argument("--run",      default=None,                      help="for claim: the command the build runs, recorded beside the item in the slot log")
    ap.add_argument("--exit",     type=int, default=None,            help="for free: the exit code of the run that held the slot")
    ap.add_argument("--key",      default=None,                      help="for set: limit, enforce, cooling or min-free-gib")
    ap.add_argument("--value",    default=None,                      help="for set: a number or none (limit), on or off (enforce, cooling), a number of GiB or none (min-free-gib)")
    return ap


if __name__ == "__main__":
    raise SystemExit(main())
