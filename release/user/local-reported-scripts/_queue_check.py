"""
Read-only report for queues.py check: items whose stage looks behind the facts on disk.
"""

import hashlib
import json
import re
import subprocess
from collections import Counter
from dataclasses import dataclass, field
from datetime    import date, datetime, timedelta
from functools   import cache, cached_property
from pathlib     import Path
from typing      import Self

import _backlog as backlog
import _queue_archive as queue_archive
import _queue_work as queue_work
import _queues as queues

type Fact = tuple[int | None, str]

QUIET_MINUTES: dict[str, int] = {"immediate": 5, "top": 10, "high": 15, "medium": 30, "low": 60}  # 010429: a doing item quiet this long is named, sooner the higher its priority
LOOP_STAGES: tuple[str, ...] = tuple(stage for stage in queues.STAGES if stage in queues.HEAVY_STAGES)
LOOP_GRANTS: int = 3  # 010429: build slots held this often with no note since means a fix-and-rebuild loop
STALE_BOARD: timedelta = timedelta(minutes=10)
RELEASED_IN: str       = "60.days"
BRACKETS:    re.Pattern[str] = re.compile(r"\(([^)]*)\)")
SIX_DIGITS:  re.Pattern[str] = re.compile(r"\b\d{6}\b")
FULL_ID:     re.Pattern[str] = re.compile(r"\b\d{14}\b")
FRESH_FOR:   timedelta = timedelta(minutes=50)  # 112326: the coordinators' check runs every 50 minutes, so a line is due by its next run
MERGE_FROM:  tuple[str, ...] = ("code-todo", "code-doing", "code-done", "review-code-todo", "review-code-doing")
WAITING_AT_CODE: str = "a build claim waits at code-doing and holds a code slot (allowed only for a big UI rework's preview build)"  # 145823
SLOT_FROM:   tuple[str, ...] = ("review-code-done", *(f"{stage}-todo" for stage in LOOP_STAGES))
BACK_AFTER:  timedelta       = timedelta(minutes=60)  # 054829: the build queue's own hand-claim lapse
RELEASE_SUBJECT: re.Pattern[str] = re.compile(r"^\s*(release\s+v?\d|v?\d+\.\d+\.\d+\b)", re.IGNORECASE)
NOTE_TIME:   re.Pattern[str] = re.compile(r"^(\d{4}-\d\d-\d\d)(?: (\d\d:\d\d)(?::\d\d)?(Z|[+-]\d\d:\d\d)?)?")
NOT_CODE:    tuple[str, ...] = ("docs/", ".microspace/")
COMMIT_PATHS: tuple[str, ...] = ("docs/queues/", "docs/product-backlog/", "docs/plans/")
GIT_CACHE:   str             = ".git-facts.json"
CACHE_FORM:  int             = 2
FACTS:       tuple[str, ...] = ("unmerged", "untagged", "released")
DRIFT_WATCHED: tuple[tuple[str, str, str], ...] = (("_backlog.py", "_backlog.py", "QUEUE_STAGES"), ("_queues.py", "_queues.py", "QUEUES"))
DOING:       str             = "doing"
SHARED_ID_FROM: str          = "20261211054000"  # 095056: UTC stamp (13:40+08:00): items filed after queues.py new existed
REWORK_AT:   tuple[str, ...] = ("code-todo", "code-doing")
SKIPPED:     tuple[str, ...] = ("analyse", "review-analysis", "design", "review-design", "review-arch", "review-test", "human-review")


def rank(stage: str, state: str) -> int:
    return queues.STAGES.index(stage) * len(queues.STATES) + queues.STATES.index(state)


@dataclass(frozen=True)
class Commit:
    time:    datetime
    subject: str
    files:   tuple[str, ...]

    @property
    def ids(self) -> set[str]:
        return {number for group in BRACKETS.findall(self.subject) for pattern in (SIX_DIGITS, FULL_ID) for number in pattern.findall(group)}

    @property
    def is_release(self) -> bool:
        return bool(RELEASE_SUBJECT.match(self.subject))

    @property
    def is_code(self) -> bool:
        return any(not (name.endswith(".md") or name.startswith(NOT_CODE)) for name in self.files)

    @classmethod
    def from_json(cls, data: list[object]) -> Self:
        # a cached commit has no file names, so its is_code is False: filter before caching, never after
        stamp, subject = data
        return cls(datetime.fromtimestamp(int(stamp)).astimezone(), str(subject), ())  # type: ignore[call-overload]

    def to_json(self) -> list[object]:
        # only code commits are kept, so the cache needs no file names (they made it 3 MB)
        return [int(self.time.timestamp()), self.subject]


@dataclass(frozen=True)
class Repo:
    path: Path

    def git(self, *args: str) -> str:
        done = subprocess.run(["git", "-C", str(self.path), *args], capture_output=True, text=True, check=False)
        return done.stdout if done.returncode == 0 else ""

    @cached_property
    def refs(self) -> str:
        return self.git("for-each-ref", "--format=%(objectname) %(refname)", "refs/heads", "refs/tags")

    @property
    def has_tags(self) -> bool:
        return " refs/tags/" in self.refs

    @property
    def key(self) -> str:
        # every answer follows from the branches and tags, but released also counts back from today
        return f"{CACHE_FORM} {date.today().isoformat()} {hashlib.sha256(self.refs.encode()).hexdigest()}"

    def facts(self, cache: dict[str, object]) -> dict[str, list[Commit]]:
        held = cache.get(str(self.path))
        if isinstance(held, dict) and held.get("key") == self.key and all(name in held for name in FACTS):
            return {name: [Commit.from_json(each) for each in held[name]] for name in FACTS}
        found = {name: getattr(self, name)() for name in FACTS}
        cache[str(self.path)] = {"key": self.key, **{name: [commit.to_json() for commit in commits] for name, commits in found.items()}}
        return found

    @cached_property
    def latest_tag(self) -> str:
        return next(iter(self.git("tag", "--sort=-v:refname", "--sort=-creatordate").split()), "")

    def unmerged(self) -> list[Commit]:
        return self._commits("--branches", "--not", "main")

    def untagged(self) -> list[Commit]:
        return self._commits(f"{self.latest_tag}..main") if self.latest_tag else []

    def released(self) -> list[Commit]:
        return self._commits(f"--since={RELEASED_IN}", self.latest_tag) if self.latest_tag else []

    @cached_property
    def branch_log(self) -> list[tuple[str, Commit]]:
        # 180426: one git log per range per repo; each item filters it in Python
        return self._log("--branches", "--not", "main")

    @cached_property
    def untagged_log(self) -> list[tuple[str, Commit]]:
        return self._log("main", "--not", "--tags")

    @cached_property
    def _containing(self) -> dict[str, list[str]]:
        return {}

    @cached_property
    def _cherried(self) -> dict[str, str]:
        return {}

    def branches_with(self, sha: str) -> list[str]:
        if sha not in self._containing:
            self._containing[sha] = self.git("branch", "--format=%(refname:short)", "--contains", sha).split()
        return self._containing[sha]

    def cherry(self, branch: str, limit: str = "") -> str:
        # 160846: a limit skips the commits up to and including that tip, so only later ones count (a logged --merged override)
        if limit and not self.git("rev-parse", "--verify", "-q", f"{limit}^{{commit}}"):
            limit = ""  # a tip this repo does not hold can pass nothing
        key = f"{branch} {limit}"
        if key not in self._cherried:
            self._cherried[key] = self.git("cherry", "main", branch, *([limit] if limit else []))
        return self._cherried[key]

    @cached_property
    def heads(self) -> dict[str, str]:
        found: dict[str, str] = {}
        for line in self.refs.splitlines():
            sha, _, ref = line.partition(" ")
            if ref.startswith("refs/heads/"):
                found[ref.removeprefix("refs/heads/")] = sha
        return found

    def _log(self, *revs: str) -> list[tuple[str, Commit]]:
        found: list[tuple[str, Commit]] = []
        for block in self.git("log", "--format=%x01%H%x02%ct%x02%s", "--name-only", *revs).split("\x01")[1:]:
            head, *names = block.strip("\n").split("\n")
            sha, stamp, subject = head.split("\x02", 2)
            commit = Commit(datetime.fromtimestamp(int(stamp)).astimezone(), subject, tuple(name for name in names if name))
            if commit.is_code and not commit.is_release:
                found.append((sha, commit))
        return found

    @staticmethod
    def named(item: backlog.Item, log: list[tuple[str, Commit]]) -> list[tuple[str, Commit]]:
        # the id counts anywhere in a subject, as in queue_work.commits (Commit.ids reads only the brackets)
        own = id_pattern(item)
        return [(sha, commit) for sha, commit in log if own.search(commit.subject)]

    def unmerged_for(self, item: backlog.Item, since: datetime | None) -> str:
        for sha, commit in self.named(item, self.branch_log):
            if since and commit.time <= since:
                continue
            for branch in self.branches_with(sha):
                if f"+ {sha}" in self.cherry(branch):
                    return f"not merged: {self.path.name} branch {branch} holds `{commit.subject[:60]}` that main lacks: merge first"
        return ""

    def untagged_for(self, item: backlog.Item) -> str:
        found = self.named(item, self.untagged_log)
        return f"not released: {self.path.name} main holds `{found[0][1].subject[:60]}` that no release tag contains: release first" if found else ""

    def _commits(self, *args: str) -> list[Commit]:
        out = self.git("log", "--format=%x01%ct%x02%s", "--name-only", *args)
        found: list[Commit] = []
        for block in out.split("\x01")[1:]:
            head, *names = block.strip("\n").split("\n")
            stamp, _, subject = head.partition("\x02")
            found.append(Commit(datetime.fromtimestamp(int(stamp)).astimezone(), subject, tuple(name for name in names if name)))
        return [commit for commit in found if commit.is_code]


def id_pattern(item: backlog.Item) -> re.Pattern[str]:
    # 160846: one pattern for an item's id (six digits or the full id) in a commit subject or a branch name
    return re.compile(rf"(?<!\d)({item.id}|{item.full_id})(?!\d)")


@cache
def repos_under(root: Path, skip: Path | None, tagged: bool = True) -> list[Repo]:
    # 180426: one list, so one set of Repo objects and their git reads, per process; each board pass is a new process
    found = (Repo(folder) for folder in sorted(root.iterdir()) if (folder / ".git").exists() and (skip is None or folder.resolve() != skip.resolve()))
    return [repo for repo in found if repo.has_tags or not tagged]


MERGED_REASON: re.Pattern[str] = re.compile(r"merged ([^\s@;]+)@([0-9a-f]{7,40})")


def overrides(loaded: queues.Queues, item: backlog.Item) -> dict[str, str]:
    """
    160846: "repo:branch" -> tip a coordinator passed with --merged, read from the item's moves (the last one wins)
    """
    found: dict[str, str] = {}
    for move in loaded.moves.of(item.full_id):
        if move.reason.startswith("merged "):
            found.update(MERGED_REASON.findall(move.reason))
    return found


def merged_tips(item: backlog.Item, root: Path, names: list[str]) -> dict[str, str]:
    """
    160846: the tip of each local branch named for --merged; a name that is no branch of this item raises ValueError, so a typo is never logged
    """
    own, tips = id_pattern(item), {}
    for given in names:
        where, _, name = given.rpartition(":")  # git forbids ":" in a branch name, so REPO:BRANCH is plain
        found = {f"{repo.path.name}:{name}": repo.heads[name] for repo in repos_under(root, None, False) if name in repo.heads and own.search(name) and where in ("", repo.path.name)}
        if not found:
            raise ValueError(f"{given} is no local branch named for {item.id}")
        if len(found) > 1:
            raise ValueError(f"{given} is a branch of {len(found)} repos: name one as REPO:BRANCH, each one that needs it")
        tips.update(found)
    return tips


def skipped(loaded: queues.Queues, item: backlog.Item) -> bool:
    return loaded.is_parent(item) or sum(1 for each in loaded.items if each.is_open and each.id == item.id) > 1  # a parent moves with its children, and twins can't be told apart (093539)


def branch_refusal(loaded: queues.Queues, item: backlog.Item, root: Path, merged: dict[str, str] | None = None) -> str:
    """
    160846: why an item may not go past build release or close: a branch named for it holds commits main lacks, or empty
    """
    if skipped(loaded, item):
        return ""
    own, passed = id_pattern(item), {**overrides(loaded, item), **(merged or {})}
    for repo in repos_under(root, None, False):
        for branch in repo.heads:
            if own.search(branch) and "+ " in repo.cherry(branch, passed.get(f"{repo.path.name}:{branch}", "")):
                return f"not merged: {repo.path.name} branch {branch} holds commits main lacks: merge first, or if its work is on main, a coordinator runs queues.py move {item.id} STAGE --merged {repo.path.name}:{branch} --note WHY"
    return ""


def install_refusal(loaded: queues.Queues, item: backlog.Item, root: Path, skip: Path, merged: dict[str, str] | None = None) -> str:
    """
    012720: why an item may not reach install yet (code not merged, not tagged, or not published), or empty
    """
    if why := branch_refusal(loaded, item, root, merged):
        return why
    if skipped(loaded, item):
        return ""
    backs = loaded.moves.backs(item.full_id)
    since = max((datetime.fromisoformat(move.time) for move in backs), default=None)
    for repo in repos_under(root, skip):
        if why := repo.unmerged_for(item, since) or repo.untagged_for(item):
            return why
    needs = any(tag in backlog.REPOS and tag != "arch" for tag in item.tags) and "publish" not in loaded.off
    passed = any(move.by == queues.BY_STAGE_MOVE and move.source == "publish-doing" and move.target == "publish-done" and (since is None or datetime.fromisoformat(move.time) > since) for move in loaded.moves.of(item.full_id))
    return "" if passed or not needs else "not published: publish first (stage-move pass at publish-doing), or a coordinator moves it with --force and a note"


def assignment(path: Path, name: str) -> str:
    found = re.search(rf"^{name}\b[^=\n]*=\s*(.+)$", path.read_text(encoding="utf-8"), re.MULTILINE)
    return found.group(1).strip() if found else ""


def note_time(line: str) -> datetime | None:
    found = NOTE_TIME.match(line)
    if not found:
        return None
    day, clock, zone = found.groups()
    stamp = datetime.fromisoformat(f"{day}T{clock or '00:00'}{'+00:00' if zone == 'Z' else zone or ''}")
    return stamp if stamp.tzinfo else stamp.astimezone()


@dataclass(frozen=True)
class Check:
    queues: queues.Queues
    repos:  list[Repo]
    now:    datetime = field(default_factory=lambda: datetime.now().astimezone())
    installed: Path | None = None

    @classmethod
    def from_paths(cls, paths: queues.Paths, root: Path, skip: Path) -> Self:
        return cls.from_queues(queues.Queues.from_paths(paths), root, skip)

    @classmethod
    def from_queues(cls, loaded: queues.Queues, root: Path, skip: Path, installed: Path | None = None) -> Self:
        return cls(loaded, repos_under(root, skip), installed=installed)

    def lines(self, quiet: bool = False) -> list[str]:
        unmerged, untagged, released = (self._by_id(facts[name] for facts in self.git_facts()) for name in FACTS)
        twins  = {number for number, count in Counter(item.id for item in self.queues.items).items() if count > 1}
        below  = self.queues.below_gate()
        found  = [self._held_line(item, item.full_id in below) for item in self.queues.items if queues.is_held(item)]
        # 093539: an item below its stage's entrance waits on purpose, so check lists nothing about it but a held breach
        found += [self._item_line(item, twins, unmerged, untagged, released) for item in self._staged() if item.full_id not in below]
        found += [self._off_line(item) for item in self.queues.items if self._rests_off(item)]
        found += [line for item in self._staged() if (line := self._gate_line(item))]
        found += self._shared_id_lines(quiet)
        found += [self._unstaged_line(item) for item in self.queues.items if item.is_open and item.status == DOING and not queues.stage_of(item.tags)]
        found += [self._parent_line(item) for item in self.queues.items if item.is_open and self.queues.is_parent(item)]
        found += [self._small_line(item) for item in self.queues.items if item.is_open and queues.is_small(item)]
        found += [self._closed_line(item, unmerged, untagged, released) for item in self.queues.closed_lately()]
        return [line for line in (*self._board_lines(), *self._drift_lines(), *self._section_lines(), *self._idle_lines(), *self._archive_lines(), *found) if line]

    def _archive_lines(self) -> list[str]:
        # 020829: what the archive pass could not do and a person must (a kept branch or file, a skipped rewrite, a refused move), from the last pass
        return [f"archive: {line} → tell arch/coord-release" for line in queue_archive.read_problems(self.queues.paths.out)]

    def _section_lines(self) -> list[str]:
        # 054812, 031430: a stage with no section reads as its SECTION_DEFAULTS entry: closed for regression, open for install, off for human review (a copy of the queue code that predates it drops the section on a write)
        data = queues.Controls._read(self.queues.paths.controls)
        if not data:
            return []
        return [self._section_line(name, values) for name, values in queues.SECTION_DEFAULTS.items() if name not in data]

    @staticmethod
    def _section_line(name: str, values: dict[str, object]) -> str:
        if values.get("active") is False:
            return f"queues.toml has no [{name}] section: it reads as off → add it (open-for = \"{values['open-for']}\", active = false)"
        return f"queues.toml has no [{name}] section: it reads as {'closed' if values['open-for'] == 'ubermax' else 'open'} → add it (open-for = \"{values['open-for']}\"{', batch = true' if values.get('batch') else ''}), or set the threshold with queues.py entrance {name} VALUE"

    def _idle_lines(self) -> list[str]:
        # 102206, 124402: an item that may start, sits in its todo with nobody on it, and has waited well over what that todo usually takes
        # 113414: a by-hand item is not idle, it waits: its line says to give it a wait-on or start it
        return [self._idle_line(item, stall) for stall, item in self.queues.stalls(self.now) if stall.state == "todo" and stall.level == 2]

    @staticmethod
    def _idle_line(item: backlog.Item, stall: "queue_stalls.Stall") -> str:
        head = f"{item.id} {item.path.stem[15:]}"
        if queues.is_by_hand(item):
            return f"{head}: by-hand for {int(stall.spent // 60)} minutes in {stall.queue}-todo ({item.priority}): still waiting? → queues.py wait-on {item.id} TARGET, or start it"
        return f"{head}: idle in {stall.queue}-todo for {int(stall.spent // 60)} minutes ({item.priority}), nobody on it → queues.py next {stall.queue}, and start it"

    def duty_lines(self) -> list[str]:
        """
        074752: what the hourly check owes beyond lines(): idle stages, items newly waiting on the human, files left uncommitted; for the scripted reminder, which wakes a coordinator only on a line
        """
        count, oldest = self.queues.idle(self.now)
        idle    = [f"{count} items may start but sit idle, the oldest for {oldest} minutes → queues.py next STAGE, and start them"] if oldest is not None and oldest >= FRESH_FOR.total_seconds() // 60 else []
        flagged = [f"{item.id} {item.path.stem[15:]}: newly waiting on the human ({item.priority}) → mail arch/lead-assistant if it meets the rule" for item in self.queues.items if item.is_open and queues.is_waiting_on_felix(item) and self.now - datetime.fromtimestamp(item.path.stat().st_mtime).astimezone() < FRESH_FOR + timedelta(minutes=10)]
        return [*idle, *flagged, *self._uncommitted_lines()]

    def _uncommitted_lines(self) -> list[str]:
        root = self.queues.paths.backlog.parents[1]
        out  = subprocess.run(["git", "-C", str(root), "status", "--porcelain", "-uall", "--", *COMMIT_PATHS], capture_output=True, text=True, check=False).stdout
        ages = [self.now - datetime.fromtimestamp(path.stat().st_mtime).astimezone() for line in out.splitlines() if (path := root / line[3:].strip()).is_file()]
        return [f"{len(ages)} files under {', '.join(COMMIT_PATHS)} sit uncommitted, the oldest for {int(max(ages).total_seconds() // 60)} minutes → commit them (arch/coord-code)"] if ages and max(ages) >= FRESH_FOR else []

    def due_moves(self) -> list[tuple[str, str, str, str]]:
        """
        093539: the stages the facts on disk prove, forward only, as (full id, from, to, the fact); queues.py sweep applies them
        """
        found   = self.git_facts()
        branch  = self._by_id(facts["unmerged"] for facts in found)
        merged  = self._by_id(facts[name] for facts in found for name in ("untagged", "released"))
        twins   = {number for number, count in Counter(item.id for item in self.queues.items if item.is_open).items() if count > 1}
        below   = self.queues.below_gate()
        due     = self.back_moves()
        for item in self._staged():
            at    = "-".join(queues.stage_of(item.tags) or ())
            names = {item.full_id} if item.id in twins else {item.id, item.full_id}
            since = max(self.now - FRESH_FOR, self._arrived(item, at) or self.now - FRESH_FOR)
            fresh = lambda table: [commit for name in names for commit in table.get(name, []) if commit.time > since and not commit.is_release]  # noqa: B023
            # a release that names an item proves nothing, and reworked code sent back by a review waits for its review
            reviewed = fresh(merged) if at not in REWORK_AT or not self._sent_back(item) else []
            if item.full_id not in below and (proved := self._proved(at, fresh(branch), reviewed, self.queues.claim_state(item) == queues.CLAIM_GRANTED)):
                due.append((item.full_id, at, *proved))
        return due

    def back_moves(self) -> list[tuple[str, str, str, str]]:
        """
        054829: a heavy-stage item in doing that has held no slot since it entered doing, for 60 minutes, goes back to todo; run before the forward moves, so a granted item is not held behind it.
        """
        back = []
        for item in self._staged():
            stage = queues.stage_of(item.tags)
            if not stage or stage[0] not in queues.HEAVY_STAGES or stage[1] != DOING:
                continue
            at, entered = "-".join(stage), self._arrived(item, "-".join(stage))
            if entered is None or self.now - entered < BACK_AFTER or self.queues.claim_state(item) == queues.CLAIM_GRANTED:
                continue
            ids = {item.id, *(tag.removeprefix(queues.PARENT) for tag in item.tags if tag.startswith(queues.PARENT))}
            if any(span.end > entered for each in ids for span in queue_work.held_slots(self.queues.paths.builds.parent / "slots.jsonl", each)):
                continue
            back.append((item.full_id, at, f"{stage[0]}-todo", f"it held no build slot in the {int((self.now - entered).total_seconds() // 60)} minutes since it entered doing"))
        return back

    def _arrived(self, item: backlog.Item, at: str) -> datetime | None:
        return self.queues.arrived(item, at)

    @staticmethod
    def _proved(at: str, branch: list[Commit], merged: list[Commit], slotted: bool) -> tuple[str, str] | None:
        # a slot proves a build only once the code review passed; a merge proves the review, as repos merge only after it; a branch proves code has begun
        if slotted and at in SLOT_FROM:
            return "build-test-doing" if at == "review-code-done" else at.replace("-todo", "-doing"), "a build slot is held for it"
        if merged and at in MERGE_FROM:
            return "review-code-done", f"a commit in main names it ({merged[0].subject[:50]})"
        if branch and at == "code-todo":
            return "code-doing", f"a commit on a branch not in main names it ({branch[0].subject[:50]})"
        return None

    def git_facts(self) -> list[dict[str, list[Commit]]]:
        # check runs every five minutes and by hand, and git is most of its cost, so its answers keep until a repo's refs change (113447)
        file  = self.queues.paths.out / GIT_CACHE
        try:
            read = json.loads(file.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            read = {}
        cache: dict[str, object] = read if isinstance(read, dict) else {}
        before = json.dumps(cache, sort_keys=True)
        found  = [repo.facts(cache) for repo in self.repos]
        if json.dumps(cache, sort_keys=True) != before:
            file.parent.mkdir(parents=True, exist_ok=True)
            queues.write_atomically(file, json.dumps(cache) + "\n")
        return found

    @cached_property
    def claims(self) -> list[queues.Claim]:
        return self.queues.claims()

    def _staged(self) -> list[backlog.Item]:
        return [item for item in self.queues.items if item.is_open and queues.stage_of(item.tags) and not queues.is_held(item) and not self.queues.is_parent(item)]

    @staticmethod
    def _by_id(groups: object) -> dict[str, list[Commit]]:
        found: dict[str, list[Commit]] = {}
        for group in groups:  # type: ignore[attr-defined]
            for commit in group:
                for number in commit.ids:
                    found.setdefault(number, []).append(commit)
        return found

    def _drift_lines(self) -> list[str]:
        # 233838: the installed copy of these scripts once drew the chart without the build stage; a stage list that differs from arch's is how it shows
        if self.installed is None:
            return []
        arch = Path(queues.__file__).parent
        return [
            f"the installed {copy} has a different {name} from arch's {source}: resync the installed scripts (misk)"
            for copy, source, name in DRIFT_WATCHED
            if (self.installed / copy).exists() and assignment(self.installed / copy, name) != assignment(arch / source, name)
        ]

    def _board_lines(self) -> list[str]:
        board = self.queues.paths.out / "backlog-board.html"
        if not board.exists():
            return ["the board has not been drawn: queues.py board"]
        age = self.now - datetime.fromtimestamp(board.stat().st_mtime).astimezone()
        return [f"the board loop has stopped: the board is {int(age.total_seconds() // 60)} minutes old: check the board-draw row of services.toml"] if age > STALE_BOARD else []

    def _item_line(self, item: backlog.Item, twins: set[str], unmerged: dict[str, list[Commit]], untagged: dict[str, list[Commit]], released: dict[str, list[Commit]]) -> str:
        stage, state = queues.stage_of(item.tags) or ("", "")
        here         = rank(stage, state)
        facts: list[Fact] = []
        if item.id not in twins:  # 093539: a twin's git facts can't be told apart, and there is nothing to do about it, so it is skipped quietly
            facts += self._claim_facts(item) + self._git_facts(item.id, unmerged, untagged, released, self._sent_back(item))
        facts += self._done_facts(item)
        facts += self._quiet_facts(item, state, unmerged, untagged, released)
        behind = [(target, text) for target, text in facts if target is None or target > here]
        if not behind:
            return ""
        best    = max((target for target, _ in behind if target is not None), default=None)
        command = "" if best is None else f" → queues.py move {item.id} {queues.STAGES[best // 3]}-{queues.STATES[best % 3]}"
        return f"{item.id} {item.path.stem[15:]}: {stage}-{state}; {'; '.join(text for _, text in behind)}{command}"

    def _shared_id_lines(self, quiet: bool) -> list[str]:
        # 095056: a filing outside queues.py new can still give two open items one 6-digit id; quiet leaves out the pairs that existed before the fix, which would wake every coordinator for nothing
        groups: dict[str, list[str]] = {}
        for item in self.queues.items:
            if item.is_open:
                groups.setdefault(item.id, []).append(item.full_id)
        shared = {number: names for number, names in groups.items() if len(names) > 1 and (not quiet or max(names) >= SHARED_ID_FROM)}
        return [f"{number}: shared by {len(names)} open items, so the short id is ambiguous → name them by their 14-digit ids, and file with queues.py new" for number, names in sorted(shared.items())]

    @staticmethod
    def _unstaged_line(item: backlog.Item) -> str:
        # 042337: a doing item with no stage tag is missing from the chart, so check says so
        return f"{item.full_id} {item.path.stem[15:]}: status doing with no stage tag, so it is not on the chart → queues.py move {item.full_id} STAGE"

    @staticmethod
    def _small_line(item: backlog.Item) -> str:
        # 135628: a small item skips analysis, design, review test and human review; it is one repo; check reports, it blocks nothing
        stage, state = queues.stage_of(item.tags) or ("", "")
        repos        = [tag for tag in item.tags if tag in backlog.REPOS]
        facts        = ["more than one repo"] * (len(repos) > 1 or "all" in repos) + ["a parent"] * any(tag.startswith(queues.PARENT) for tag in item.tags)
        name         = f"{item.id} {item.path.stem[15:]}: small item"
        if facts:
            return f"{name} with {' and '.join(facts)} → queues.py size {item.id} full --note TEXT"
        if stage in SKIPPED:
            return f"{name} in {stage}-{state}, which the lighter path skips → queues.py move {item.id} {'regression' if stage in ('review-test', 'human-review') else 'code'}-todo"
        return ""

    def _parent_line(self, parent: backlog.Item) -> str:
        want, have = self.queues.least_advanced(parent), queues.stage_of(parent.tags)
        gap  = self.queues.unfiled_repos(parent)
        note = f"{parent.id} {parent.path.stem[15:]}: {', '.join(gap)} have no child yet → queues.py split {parent.id} {' '.join(gap)}, or drop the tag if that repo has nothing to do" if gap else ""
        if want is None or want == have or queues.is_held(parent):
            return note
        return note + "\n" * bool(note) + f"{parent.id} {parent.path.stem[15:]}: parent at {'-'.join(have) if have else 'no stage'}, its least advanced child is at {'-'.join(want)} → queues.py move {parent.id} {'-'.join(want)}"

    def _rests_off(self, item: backlog.Item) -> bool:
        # 054810: an off stage holds nothing at rest, so an item in its todo or done was missed by the switch
        stage = queues.stage_of(item.tags) if item.is_open else None
        return bool(stage and stage[0] in self.queues.off and stage[1] != "doing" and not queues.is_held(item))

    def _gate_line(self, item: backlog.Item) -> str:
        # 012720: an item that waits at publish-done or sits at install on the install gate says why
        if queues.stage_of(item.tags) not in (("publish", "done"), ("install", "todo"), ("install", "doing")) or not (why := self.queues.install_refusal(item)):
            return ""
        return f"{item.id} {item.path.stem[15:]}: {'-'.join(queues.stage_of(item.tags) or ())}; install waits: {why}"

    @staticmethod
    def _off_line(item: backlog.Item) -> str:
        stage = "-".join(queues.stage_of(item.tags) or ())
        return f"{item.id} {item.path.stem[15:]}: {stage}, but {stage.rsplit('-', 1)[0]} is off and holds nothing at rest → queues.py sweep"

    def _held_line(self, item: backlog.Item, below: bool) -> str:
        breach = queues.column_breach(item, below, self.queues.off, self.queues.is_parent(item))
        if not breach:
            return ""
        why = ", ".join(word for word, held in ((queues.ON_FELIX, queues.is_flagged(item)), (queues.PAUSED, queues.is_paused(item)), (queues.WAITING, queues.is_waiting(item))) if held)
        return f"{item.id} {item.path.stem[15:]}: {'-'.join(queues.stage_of(item.tags) or ())}; {breach[0]} ({why}) → queues.py move {item.id} {breach[1]}"

    def _done_facts(self, item: backlog.Item) -> list[Fact]:
        breach = queues.column_breach(item, off=self.queues.off)
        if not breach or breach[0] != queues.FREE_DONE:
            return []
        stage, state = breach[1].rsplit("-", 1)
        return [(rank(stage, state), breach[0])]

    def _claim_facts(self, item: backlog.Item) -> list[Fact]:
        mine = [claim for claim in self.claims if claim.item == item.id]
        if not mine:
            return []
        if queues.stage_of(item.tags) == ("code", "doing") and all(claim.state == "waiting" for claim in mine):
            return [(rank("code", "done"), WAITING_AT_CODE)]  # 145823
        return [(rank("code", "doing"), "a build claim names it")]

    def _sent_back(self, item: backlog.Item) -> datetime | None:
        return max((datetime.fromisoformat(move.time) for move in self.queues.moves.backs(item.full_id)), default=None)

    @staticmethod
    def _git_facts(number: str, unmerged: dict[str, list[Commit]], untagged: dict[str, list[Commit]], released: dict[str, list[Commit]], sent_back: datetime | None = None) -> list[Fact]:
        # 093539: a branch commit from before the item was last sent back is the work that was sent back, not new work
        if fresh := [commit for commit in unmerged.get(number, []) if sent_back is None or commit.time > sent_back]:
            return [(rank("code", "doing"), f"a commit on a branch not in main names it ({fresh[0].subject[:50]})")]
        if untagged.get(number):
            return [(rank("build-test", "done"), f"a commit in main, not yet tagged, names it ({untagged[number][0].subject[:50]})")]
        if released.get(number):
            return [(rank("test", "done"), f"a release tag holds a commit that names it ({released[number][0].subject[:50]})")]
        return []

    def _quiet_facts(self, item: backlog.Item, state: str, unmerged: dict[str, list[Commit]], untagged: dict[str, list[Commit]], released: dict[str, list[Commit]]) -> list[Fact]:
        # 093539: "news since its last move" and "started by hand" asked no one to act, so they are gone
        return self._quiet_fact(item, unmerged, untagged, released) if state == "doing" else []

    def _quiet_fact(self, item: backlog.Item, unmerged: dict[str, list[Commit]], untagged: dict[str, list[Commit]], released: dict[str, list[Commit]]) -> list[Fact]:
        noted  = [datetime.fromisoformat(move.time) for move in self.queues.moves.of(item.full_id) if not move.stays]
        noted += [stamp for line in item.plan if (stamp := note_time(line))]
        since  = max(noted, default=datetime.fromtimestamp(item.path.stat().st_mtime).astimezone())
        times  = [commit.time for table in (unmerged, untagged, released) for commit in table.get(item.id, [])]
        last   = max([since, *times])
        spans  = queue_work.held_slots(self.queues.paths.builds.parent / "slots.jsonl", item.id)
        # 010429: a fix-and-rebuild loop is counted from the last move or note, so commits don't hide it; only stages that send back to code
        if len(looped := [span for span in spans if span.end > since]) >= LOOP_GRANTS and (queues.stage_of(item.tags) or ("",))[0] in LOOP_STAGES:
            return [(None, f"{len(looped)} build slots held with no note since: a fix-and-rebuild loop? → queues.py move {item.id} code-todo")]
        last = max([last, *(span.end for span in spans)])
        mine = [claim for claim in self.claims if item.id in claim.named]
        if any(claim.state != "waiting" for claim in mine):
            return []
        minutes = int((self.now - last).total_seconds() // 60)
        if minutes < QUIET_MINUTES.get(item.priority, QUIET_MINUTES["medium"]):
            return []
        return [(None, f"quiet {minutes} minutes: {'waits on a build slot' if mine else 'nobody holds it'}")]

    def _closed_line(self, item: backlog.Item, unmerged: dict[str, list[Commit]], untagged: dict[str, list[Commit]], released: dict[str, list[Commit]]) -> str:
        waiting = unmerged.get(item.id) or untagged.get(item.id)
        return f"{item.id} {item.path.stem[15:]}: closed, not released: its commits aren't in a release tag" if waiting and not released.get(item.id) else ""
