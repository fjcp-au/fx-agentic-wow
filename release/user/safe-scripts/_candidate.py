"""
Candidates of the build queue: the reviewed branches waiting in one repo, merged with main in a candidate checkout and given one full suite
"""

from __future__ import annotations

import json
import os
import re
import stat
import subprocess
import sys
import tempfile
import tomllib

from dataclasses import asdict, dataclass, field
from datetime    import datetime
from pathlib     import Path
from typing      import Any, Callable, Self


type ItemID  = str
type Branch  = str
type Repo    = str
type Seconds = float

MAIN          = "main"
CHECKOUT      = "candidates"
IDENTITY      = ("-c", "user.name=build-queue", "-c", "user.email=build-queue@localhost")
GIT_TIMEOUT   = 120
BACKLOG_BYTES = 65536
TODO_TAG      = "build-test-todo"


@dataclass
class Waiting:
    """
    A reviewed branch that waits in its repo's list; `address` is who put it there, and who hears if it conflicts
    """
    item:    ItemID
    repo:    Repo
    branch:  Branch
    address: str
    added:   Seconds

    def is_plain(self) -> bool:
        """
        Whether its names are plain: the file is in a folder any sandboxed agent may write, so what it holds is untrusted
        """
        if type(self.added) not in (int, float):
            return False

        names = (str(self.item), str(self.repo), str(self.branch), str(self.address))
        shape = (r"\d+", r"\w[\w.-]*", r"\w[\w./-]*", rf"[\w.-]+/bli-{names[0]}-engineer")

        return all(re.fullmatch(pattern, name) for pattern, name in zip(shape, names)) and subprocess.run(["git", "check-ref-format", "--branch", names[2]], capture_output=True, timeout=GIT_TIMEOUT).returncode == 0


@dataclass
class Settings:
    """
    The dials of candidates (min-branches, max-minutes) and each repo's full suite command, from candidates.toml of the queue's folder
    """
    min_branches: int
    max_minutes:  int
    suites:       dict[Repo, list[str]] = field(default_factory=dict)
    minutes:      dict[Repo, int]       = field(default_factory=dict)
    probes:       dict[Repo, list[str]] = field(default_factory=dict)

    def is_probe_only(self, repo: Repo) -> bool:
        """
        Whether the repo has a probe command and no suite: its candidate is main alone, run once per main sha
        """
        return bool(self.probes.get(repo)) and not self.suites.get(repo)

    @classmethod
    def from_path(cls, path: Path) -> Self:
        if not path.is_file():
            return cls(0, 0)  # no file: no repo batches, so no dial is read

        try:
            data = tomllib.loads(path.read_text(encoding="utf-8"))
        except tomllib.TOMLDecodeError as error:
            raise SystemExit(f"ERROR: candidates.toml: {error}") from None

        for name in ("min-branches", "max-minutes"):
            if name not in data:
                raise SystemExit(f"ERROR: {path.name}: {name} is not set; it is required (no built-in default)")

            if isinstance(data[name], bool) or not isinstance(data[name], int) or data[name] < 1:
                raise SystemExit(f"ERROR: {path.name}: min-branches and max-minutes are whole numbers of 1 or more, not {data[name]!r}")

        settings = cls(data["min-branches"], data["max-minutes"])

        for repo, table in data.get("repo", {}).items():
            suite = table.get("suite", []) if isinstance(table, dict) else None

            if not isinstance(suite, list) or not all(isinstance(word, str) for word in suite):
                raise SystemExit(f"ERROR: candidates.toml: [repo.{repo}] is a table whose suite is a list of words, such as [\"cargo\", \"test\"]")

            probe = table.get("probe", [])

            if not isinstance(probe, list) or not all(isinstance(word, str) for word in probe):
                raise SystemExit(f"ERROR: candidates.toml: [repo.{repo}] probe is a list of words, such as [\"cargo\", \"test\"]")

            settings.suites[repo] = suite
            settings.probes[repo] = probe

            if "minutes" not in table:
                raise SystemExit(f"ERROR: {path.name}: [repo.{repo}] minutes is not set; it is required (no built-in default)")

            run = table["minutes"]

            if isinstance(run, bool) or not isinstance(run, int) or run < 1:
                raise SystemExit(f"ERROR: candidates.toml: [repo.{repo}] minutes is a whole number of 1 or more, not {run!r}")

            settings.minutes[repo] = run

        return settings


@dataclass
class Waitlist:
    entries: list[Waiting] = field(default_factory=list)

    @classmethod
    def from_path(cls, path: Path) -> Self:
        """
        The waiting list; a symlinked file is not read, and an entry with an unsafe or malformed name is dropped with a warning, so a bad file never stops a tick
        """
        kept = []

        for row in read_json(path, list):
            try:
                entry = Waiting(**row)
            except TypeError:
                entry = None

            if entry is not None and entry.is_plain():
                kept.append(entry)
            else:
                print(f"warning: {path.name}: dropped an entry with an unsafe or malformed name: {row!r}", file=sys.stderr)

        return cls(kept)

    def to_path(self, path: Path) -> None:
        write_safely(path, json.dumps([asdict(each) for each in self.entries]))

    def add(self, waiting: Waiting) -> None:
        """
        An item waits once: adding it again replaces its branch, and keeps the time it first began to wait
        """
        same = [each for each in self.entries if (each.repo, each.item) == (waiting.repo, waiting.item)]

        if same:
            waiting.added = min(each.added for each in same)

        self.entries = [each for each in self.entries if each not in same] + [waiting]

    def of(self, repo: Repo) -> list[Waiting]:
        return [each for each in self.entries if each.repo == repo]

    def drop(self, gone: list[Waiting]) -> None:
        self.entries = [each for each in self.entries if each not in gone]

    def why_not(self, repo: Repo, settings: Settings, now: Seconds) -> str | None:
        """
        Why the repo's candidate is not formed yet, or none when it is: enough branches have gathered, or the oldest has waited long enough
        """
        mine = self.of(repo)

        if not mine:
            return f"no branch waits in {repo}"

        oldest = now - min(each.added for each in mine)

        if len(mine) >= settings.min_branches or oldest >= settings.max_minutes * 60:
            return None

        return f"{len(mine)} of {settings.min_branches} branches wait in {repo}, the oldest for {round(oldest / 60)} of {settings.max_minutes} minutes"


@dataclass
class Merged:
    merged:    list[Waiting]           = field(default_factory=list)
    conflicts: list[Waiting]           = field(default_factory=list)
    broken:    str | None              = None
    blockers:  dict[ItemID, list[str]] = field(default_factory=dict)


def read_json(path: Path, kind: type) -> Any:
    """
    A JSON file of the agent-writable candidates folder, as a `kind` (dict or list): a symlink is not read, and a missing, malformed or wrongly typed file warns on stderr (a missing one does not) and gives an empty `kind`, so one bad file never stops a tick
    """
    if path.is_symlink():
        print(f"warning: {path} is a symlink: not read", file=sys.stderr)
        return kind()

    if not path.is_file():
        return kind()

    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        data = None

    if not isinstance(data, kind):
        print(f"warning: {path.name} is not a JSON {kind.__name__}: ignored", file=sys.stderr)
        return kind()

    return data


def read_rows(path: Path) -> list[dict]:
    """
    The lines of a JSON-lines log of runs (candidates.jsonl) that are objects with a `ts` time and a `repo`; a symlink is not read, and a bad line is skipped with a warning
    """
    if path.is_symlink():
        print(f"warning: {path} is a symlink: not read", file=sys.stderr)
        return []

    rows = []

    for line in path.read_text(encoding="utf-8").splitlines() if path.is_file() else []:
        try:
            row = json.loads(line)
            datetime.fromisoformat(row["ts"])
            ok  = isinstance(row["repo"], str)
        except (ValueError, TypeError, KeyError):
            ok = False

        if ok:
            rows.append(row)
        else:
            print(f"warning: {path.name}: skipped a line that is not a run", file=sys.stderr)

    return rows


def read_plain(folder: Path, name: str, limit: int) -> str | None:
    """
    The text of a regular file of at most `limit` bytes in a repo's folder of candidates/, which a sandboxed worker writes: none when the folder is not a real folder, or the file is a link, not a regular file, too big, or not text; the file is opened without following a link
    """
    flags = os.O_RDONLY | os.O_NOFOLLOW
    held  = []

    try:
        held.append(os.open(folder.parent, flags | os.O_DIRECTORY))
        held.append(os.open(folder.name, flags | os.O_DIRECTORY, dir_fd=held[0]))
        descriptor = os.open(name, flags | os.O_NONBLOCK, dir_fd=held[1])
    except OSError:
        return None
    finally:
        for each in held:
            os.close(each)

    info = os.fstat(descriptor)

    if not stat.S_ISREG(info.st_mode) or info.st_size > limit:
        os.close(descriptor)
        return None

    with os.fdopen(descriptor, "rb") as handle:
        try:
            data = handle.read(limit + 1)
            return data.decode("utf-8") if len(data) <= limit else None
        except UnicodeDecodeError:
            return None


def write_safely(path: Path, text: str) -> None:
    """
    Write a file in the agent-writable candidates folder: refuse a symlinked file or folder (a sandboxed agent may plant one), and write a temporary file beside it that replaces it, so a link is never followed
    """
    if path.is_symlink() or path.parent.is_symlink():
        raise SystemExit(f"ERROR: {path} is a symlink: refusing to write it")

    handle, name = tempfile.mkstemp(dir=path.parent, prefix=".write-")

    with os.fdopen(handle, "w", encoding="utf-8") as temp:
        temp.write(text)

    os.replace(name, path)


def read_backlog(backlog: Path) -> dict[ItemID, list[str] | None] | None:
    """
    The tags of each item file of the backlog, by item id (the last six digits of the file name's stamp); none when the folder cannot be listed. An item whose file cannot be read as plain text is mapped to none: it is neither added nor dropped. The files are written by sandboxed agents, so only the names and tags that match a strict pattern count
    """
    try:
        names = sorted(os.listdir(backlog))
    except OSError:
        return None

    found: dict[ItemID, list[str] | None] = {}

    for name in names:
        if (named := re.fullmatch(r"\d{8}(\d{6})-[\w.-]+\.md", name)) is None:
            continue

        item = named.group(1)
        text = read_plain(backlog, name, BACKLOG_BYTES)
        head = re.match(r"---\n(.*?)\n---", text, re.DOTALL) if text is not None else None
        line = re.search(r"^tags:[ \t]*\[(.*)\][ \t]*$", head.group(1), re.MULTILINE) if head else None

        if line is None or item in found and found[item] is None:
            found[item] = None  # unreadable, or half written: no front matter or no tags line
        else:
            tags = [each for each in (word.strip() for word in line.group(1).split(",")) if re.fullmatch(r"[a-z][a-z0-9-]*", each)]
            found[item] = (found.get(item) or []) + tags

    return found


def git(root: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, timeout=GIT_TIMEOUT)


def has_branch(root: Path, branch: Branch) -> bool:
    return git(root, "rev-parse", "--verify", "--quiet", f"refs/heads/{branch}").returncode == 0


def checkout_of(root: Path) -> Path:
    """
    The repo's clone, in the repo's own folder of candidates/ (beside the worker's result, heartbeat and suite log, which a clean of the clone never touches)
    """
    return root.parent / ".macrospace" / CHECKOUT / root.name / "clone"


def merge_branches(root: Path, entries: list[Waiting], base: str = MAIN, beat: Callable[[], None] = lambda: None) -> Merged:
    """
    Bring the repo's candidate clone (under .macrospace/candidates/, made with git clone --no-hardlinks, so no object file is shared with the repo) up to date with git fetch, reset it to base (main, or the sha main had when the run began) and merge each waiting branch into it; neither the repo nor its main is touched; a branch that does not merge is aborted, left out and returned in conflicts
    """
    checkout = checkout_of(root)
    result   = Merged()

    if (checkout / ".git").exists():
        steps = [(checkout, "fetch", "--quiet", "origin", "+refs/heads/*:refs/remotes/origin/*")]
    else:
        checkout.parent.mkdir(parents=True, exist_ok=True)
        steps = [(root, "clone", "--no-hardlinks", "--no-checkout", "--quiet", str(root), str(checkout))]

    steps += [(checkout, "checkout", "--detach", "--force", base), (checkout, "reset", "--hard", base), (checkout, "clean", "-fd")]

    for where, *step in steps:
        beat()

        if (done := git(where, *step)).returncode != 0:
            result.broken = f"git {step[0]}: {done.stderr.strip()}"
            return result

    for each in entries:
        beat()
        done = git(checkout, *IDENTITY, "merge", "--no-ff", "--no-edit", "-m", f"candidate: {each.item} ({each.branch})", f"refs/remotes/origin/{each.branch}")

        if done.returncode == 0:
            result.merged.append(each)
            continue

        git(checkout, "merge", "--abort")
        result.conflicts.append(each)
        result.blockers[each.item] = blockers_of(root, each, result.merged, base)

    return result


def clashes(root: Path, one: str, other: str) -> bool:
    """
    Whether two refs do not merge with each other, tried in memory: no checkout is touched
    """
    return git(root, "merge-tree", "--write-tree", "--no-messages", one, other).returncode != 0


def blockers_of(root: Path, each: Waiting, merged: list[Waiting], base: str = MAIN) -> list[str]:
    """
    What a branch that did not merge clashes with: `main`, or else the items of the merged branches it clashes with, named (none named when only the lot together clash)
    """
    if clashes(root, base, f"refs/heads/{each.branch}"):
        return [MAIN]

    return [other.item for other in merged if clashes(root, f"refs/heads/{other.branch}", f"refs/heads/{each.branch}")]
