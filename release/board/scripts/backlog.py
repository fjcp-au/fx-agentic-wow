#!/usr/bin/env -S uv run --script
"""
arch's backlog helper: the human's standard table, and the designs found in the items' Plans.
Usage: backlog.py table [ID...] [--stage S] [--priority P] [--tag TAG] [--status S] [--all] [--out FILE --title T]
       backlog.py designed [--stage S]   (open items whose Plan names a design or investigation, at any stage)
"""

import argparse
import contextlib
import fcntl
import time
import re
import subprocess
import sys
from collections.abc import Callable, Iterable, Sequence
from dataclasses     import dataclass, field
from datetime        import datetime, timedelta
from pathlib         import Path
from typing          import Self


type Count    = int
type ItemID   = str
type Priority = str
type Tag      = str
type Wave     = str

KINDS:      tuple[Tag, ...]      = ("bug", "enh", "imp", "job")
LOOKS:      tuple[Tag, ...]      = ("ux", "ui")
REPOS:      tuple[Tag, ...]      = ("arch", "miha", "micl", "milo", "mitp", "mito", "nmcp", "mipy", "mics", "scki", "macs", "maha", "navi", "isos", "mama", "misk", "logo", "all")
WAVES:      tuple[Wave, ...]     = ("immediate", "now", "next", "uber", "later")
SMALL:      Tag                  = "small"
NO_BUILD:   Tag                  = "no-build"
BUNDLE:     Tag                  = "bundle"
CROSSING:   Tag                  = "crossing"
BY_HAND:    Tag                  = "by-hand"
PAUSE:      Tag                  = "pause"
RUN_FIX:    Tag                  = "run-fix"
STAGES:     tuple[Tag, ...]      = ("design", "code", "review", "test", "release")
STATES:     tuple[Tag, ...]      = ("todo", "doing", "done")
OLD_NAMES:   dict[Tag, Tag]     = {"build": "build-test"}  # 235155: the old stage name reads as the new until the retag; remove with the alias
QUEUE_STAGES: tuple[Tag, ...]    = ("analyse", "review-analysis", "design", "review-design", "review-arch", "code", "review-code", "build-test", "test", "review-test", "human-review", "regression", "build-release", "publish", "install", "switch-over")
PRIORITIES: tuple[Priority, ...] = ("immediate", "top", "high", "medium", "low", "none")
CLOSED:     frozenset[str]       = frozenset({"done", "dropped"})
NOTES_MAX:  Count                = 80
DOCS:       Path                 = Path(__file__).resolve().parent.parent / "docs"
BACKLOG:    Path                 = DOCS / "product-backlog"
MS_LINK:    str                  = "$/docs/product-backlog"
DATE_CUT                         = re.compile(r"^\d{4}-\d{2}-\d{2}(?: \d{2}:\d{2}(?:[+-]\d{2}:\d{2})?)?:?\s*")
HEADERS:    tuple[str, ...]      = ("ID", "Priority", "Status", "Paused", "Stage", "Item", "Notes")
DESIGN_PATH                      = re.compile(r"(?<![\w.-])docs/((?:designs/)?[\w.-]+\.md)(?!\.?[\w-])|\]\(\.\./((?:designs/)?[\w.-]+\.md)\)")
REVIEW_MARKER                    = re.compile(r"(?<!code )review: (passed|fixes asked)\b")
ANALYSIS                         = re.compile(r"\banalysis\b", re.IGNORECASE)
LINK                             = re.compile(r"\[([^\]]*)\]\([^)]*\)")
DESIGN_WORDS:   tuple[str, ...]  = ("design", "investigation")
DESIGN_HEADERS: tuple[str, ...]  = ("ID", "Item", "Stage", "Design", "Reviewed")


class BacklogError(Exception): ...


EDIT_LOCK = "item-edits.lock"


def main(argv: Sequence[str]) -> int:
    args    = parser().parse_args(argv)
    backlog = Backlog.from_dir(args.backlog)
    try:
        match args.command:
            case "table" if args.out: TablePage.from_args(args, backlog.select(args)).to_files()
            case "table": print(backlog.table(backlog.select(args)))
            case "designed": print(backlog.designed(args.stage))
    except BacklogError as error:
        print(f"backlog.py: {error}", file=sys.stderr)
        return 1
    return 0


def parser() -> argparse.ArgumentParser:
    top = argparse.ArgumentParser(prog="backlog.py", description=__doc__)
    sub = top.add_subparsers(dest="command", required=True)
    tab = sub.add_parser("table", help="the human's standard table")
    tab.add_argument("ids", nargs="*", help="6- or 14-digit item ids; named items show whatever their status")
    tab.add_argument("--priority", choices=PRIORITIES)
    tab.add_argument("--stage", help="only items in this queue stage, such as code or code-doing")
    tab.add_argument("--tag")
    tab.add_argument("--status", help="only items at this status, such as waiting")
    tab.add_argument("--all", action="store_true", help="include done and dropped items")
    tab.add_argument("--out", type=Path, help="write the table to this markdown file, aligned, and render it to HTML beside it")
    tab.add_argument("--title", default="Backlog items", help="the page's heading, with --out")
    tab.add_argument("--backlog", type=Path, default=BACKLOG)
    des = sub.add_parser("designed", help="open items whose Plan names a design or investigation, at any stage")
    des.add_argument("--stage", help="only this stage (code) or stage and state (code-todo)")
    des.add_argument("--backlog", type=Path, default=BACKLOG)
    return top


def order_tags(tags: Iterable[Tag]) -> list[Tag]:
    """
    Kind, ux, ui, small, no-build, bundle, crossing, by-hand, repos, wave, pause, stages in order, then the rest as they came.
    """
    tags   = list(dict.fromkeys(tags))
    ranked = (*KINDS, *LOOKS, SMALL, NO_BUILD, BUNDLE, CROSSING, BY_HAND, *REPOS, *WAVES, PAUSE)
    first  = [tag for name in ranked for tag in tags if tag == name]
    stages = [tag for name in STAGES for tag in tags if tag.rsplit("-", 1)[0] == name and tag.rsplit("-", 1)[-1] in STATES]
    rest   = [tag for tag in tags if tag not in first and tag not in stages]
    return first + stages + rest


def stage_parts(tag: Tag) -> tuple[str, str] | None:
    name, _, state = tag.rpartition("-")
    return (name, state) if name in STAGES and state in STATES else None


@contextlib.contextmanager
def item_lock(folder: Path, wait: float = 5.0):
    """
    095128: one edit lock beside the backlog, never replaced (pbl-tools replaces the item files): a note and a pbl-tools edit never overlap, and neither waits for the queue lock.
    """
    path = folder.parent / "queues" / EDIT_LOCK
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        deadline = time.monotonic() + wait
        while True:
            try:
                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except BlockingIOError:
                if time.monotonic() > deadline:
                    raise BacklogError(f"another edit holds {path.name} (waited {wait:.0f} s): try again") from None
                time.sleep(0.02)
        try:
            yield
        finally:
            fcntl.flock(handle, fcntl.LOCK_UN)


def file_with_pbl(folder: Path, *args: str) -> Path:
    """
    095056: files an item with pbl-tools new, then moves its stamp on a second at a time until its 6-digit part is free, so a short id names one item
    """
    with item_lock(folder):
        done = subprocess.run(["pbl-tools", "new", "--backlog", str(folder), *args], capture_output=True, text=True, check=False)
        if done.returncode or not done.stdout.strip():
            raise BacklogError(f"pbl-tools failed to file the item: {(done.stderr or done.stdout).strip()}")
        made = Path(done.stdout.strip().splitlines()[-1])
        if made.is_symlink() or not made.is_file() or made.resolve().parent != folder.resolve():
            raise BacklogError(f"pbl-tools printed {made}, which is not a regular file directly in the backlog")
        path = _free_stamp(folder, made)
        touch(path)
        return path


def _free_stamp(folder: Path, path: Path) -> Path:
    taken = {each.name[8:14] for each in folder.rglob("*.md") if each != path and each.name[:14].isdigit()}
    try:  # 165242: pbl-tools can give seconds 60 to 99: they roll over into the next minute
        stamp = datetime.strptime(path.name[:12], "%Y%m%d%H%M") + timedelta(seconds=int(path.name[12:14]))
    except ValueError:
        path.unlink(missing_ok=True)
        index = folder / "_index.md"
        if index.exists():
            kept = [line for line in index.read_text(encoding="utf-8").splitlines(keepends=True) if f"[[{path.stem}]]" not in line]
            write_nofollow(index, "".join(kept))
        raise BacklogError(f"pbl-tools gave a stamp that is no time ({path.name[:14]}): the item was removed, file it again") from None
    while f"{stamp:%H%M%S}" in taken:
        stamp += timedelta(seconds=1)
    if f"{stamp:%Y%m%d%H%M%S}" == path.name[:14]:
        return path
    moved = path.with_name(f"{stamp:%Y%m%d%H%M%S}{path.name[14:]}")
    path.rename(moved)
    index = folder / "_index.md"
    if index.exists():
        write_nofollow(index, index.read_text(encoding="utf-8").replace(f"[[{path.stem}]]", f"[[{moved.stem}]]"))
    return moved


def _unchanged(item: Item, command: Sequence[str]) -> bool:
    match command:
        case ["status", "--set", value]:
            return value == item.status
        case ["priority", "--set", value]:
            return value == item.priority
    return False


TOUCHED: list[Path] | None = None  # 022345: while a command that commits at once runs, the item files it wrote


def touch(path: Path) -> None:
    if TOUCHED is not None and path not in TOUCHED:
        TOUCHED.append(path)


def _run_pbl(folder: Path, item: Item, *command: str) -> None:
    done = subprocess.run(["pbl-tools", command[0], "--backlog", str(folder), "--id", item.full_id, *command[1:]], capture_output=True, text=True, check=False)
    if done.returncode:
        raise BacklogError(f"pbl-tools failed for {item.id}: {(done.stderr or done.stdout).strip()}")
    touch(item.path)


def _fresh(item: Item) -> Item:
    try:
        return Item.from_path(item.path)
    except FileNotFoundError:
        raise BacklogError(f"item file moved ({item.id}): try again") from None


def set_with_pbl(folder: Path, item: Item, field: str, value: str) -> None:
    """
    175829: status and priority only; the unchanged check runs on a fresh read under the lock
    """
    if field == "tags":
        raise ValueError("tags change through change_tags")
    with item_lock(folder):
        command = (field, "--set", value)
        if not _unchanged(_fresh(item), command):  # 095128: no subprocess when nothing would change
            _run_pbl(folder, item, *command)


def archive_with_pbl(folder: Path, stamp: str, undo: bool = False) -> str | None:
    """
    020829: moves one item's file into (or, with `undo`, out of) `z_archive/` with pbl-tools, which keeps `_index.md` right; None when done, else why not.
    """
    target = folder / ("." if undo else "z_archive")
    with item_lock(folder):
        if any(target.glob(f"{stamp}-*.md")):
            return f"refused: item {stamp[8:]} is already in {target.name}/"
        done = subprocess.run(["pbl-tools", "archive", "--backlog", str(folder), "--id", stamp, *(["--undo"] if undo else [])], capture_output=True, text=True, check=False)
    said = (done.stderr or done.stdout).strip()
    if done.returncode and "Operation not permitted" in said:
        return f"left to the sweep: item {stamp[8:]} (a sandboxed run can't archive its file)"
    if done.returncode:
        return f"refused: pbl-tools archive {stamp[8:]}: {said}"
    return None


def change_tags(folder: Path, item: Item, add: Iterable[Tag] = (), drop: Callable[[Tag], bool] = lambda tag: False) -> None:
    """
    175829: re-reads the item under the lock and applies the change to what is on disk, so a tag added meanwhile is never lost
    """
    with item_lock(folder):
        fresh  = _fresh(item)
        result = order_tags([tag for tag in fresh.tags if not drop(tag)] + [*add])
        if set(result) != set(fresh.tags):
            _run_pbl(folder, item, "tags", "--set", " ".join(result) or "-")


@dataclass(frozen=True)
class Item:
    path:     Path
    status:   str
    priority: Priority
    tags:     tuple[Tag, ...]
    title:    str
    plan:     tuple[str, ...]

    @classmethod
    def from_path(cls, path: Path) -> Self:
        lines = path.read_text(encoding="utf-8").split("\n")
        front = dict(cls._front(lines))
        tags  = tuple(tag.strip() for tag in front.get("tags", "").strip("[]").split(",") if tag.strip())
        title = next((line[2:].strip() for line in lines if line.startswith("# ")), path.stem)
        return cls(path, front.get("status", ""), front.get("priority", "none"), tags, title, tuple(cls._plan(lines)))

    @staticmethod
    def _front(lines: list[str]) -> Iterable[tuple[str, str]]:
        if lines[:1] != ["---"]:
            return
        for line in lines[1:]:
            if line == "---":
                return
            key, _, value = line.partition(":")
            yield key.strip(), value.strip()

    @staticmethod
    def _plan(lines: list[str]) -> Iterable[str]:
        inside = False
        for line in lines:
            if line.startswith("## "):
                inside = line == "## Plan"
            elif inside and line.startswith("- "):
                yield line[2:].strip()

    @property
    def id(self) -> ItemID:
        return self.path.name[8:14]

    @property
    def full_id(self) -> ItemID:
        return self.path.name[:14]

    @property
    def is_open(self) -> bool:
        return self.status not in CLOSED

    @property
    def wave(self) -> Wave:
        return next((tag for tag in self.tags if tag in WAVES), "none")

    @property
    def queue_stage(self) -> tuple[Tag, str] | None:
        for tag in self.tags:
            name, _, state = tag.rpartition("-")
            name = OLD_NAMES.get(name, name)
            if name in QUEUE_STAGES and state in STATES:
                return name, state
        return None

    def in_stage(self, stage: str | None) -> bool:
        return stage is None or (self.queue_stage is not None and stage in (self.queue_stage[0], "-".join(self.queue_stage)))

    @property
    def stage(self) -> str:
        if (queued := self.queue_stage) and self.wave == "none":
            return " ".join(queued)
        found = {name: state for tag in self.tags for name, _, state in [tag.rpartition("-")] if name in STAGES and state in STATES}
        for name in STAGES:
            if found.get(name, "done") != "done":
                return f"{name}-{found[name]}"
        return "released" if found.get("release") == "done" else ""

    @property
    def notes(self) -> str:
        last = LINK.sub(r"\1", DATE_CUT.sub("", self.plan[-1])) if self.plan else ""
        return last if len(last) <= NOTES_MAX else last[:NOTES_MAX - 1].rstrip() + "…"

    @staticmethod
    def names_in(line: str) -> list[str]:
        names = [first or second for first, second in DESIGN_PATH.findall(line)]
        return [name for name in dict.fromkeys(names) if any(word in name.lower() for word in DESIGN_WORDS) and not name.endswith("review.md")]

    @property
    def designs(self) -> list[str]:
        return list(dict.fromkeys(name for line in self.plan for name in self.names_in(line)))

    def review_of(self, design: str) -> str:
        start  = next(i for i, line in enumerate(self.plan) if design in self.names_in(line))
        alone  = len(self.designs) == 1
        result = "unclear"
        for line in self.plan[start:]:
            named = self.names_in(line)
            if (found := REVIEW_MARKER.search(line)) and (alone or design in named) and (named or not ANALYSIS.search(line)):
                result = found.group(1)
        return result

    @property
    def passed_designs(self) -> list[str]:
        return [design for design in self.designs if self.review_of(design) == "passed"]

    def matches(self, name: str) -> bool:
        return name in (self.id, self.full_id)

    def sort_key(self) -> tuple[int, int, ItemID]:
        rank = lambda names, value: names.index(value) if value in names else len(names)
        return rank(PRIORITIES, self.priority), rank(WAVES, self.wave), self.full_id

    def to_row(self, base: str = MS_LINK) -> list[str]:
        link = f"[{self.id}]({base}/{self.path.name})"
        return [link, self.priority, self.status, "paused" if PAUSE in self.tags else "", self.stage, self.title, self.notes]


@dataclass
class ItemCache:
    """
    Parsed items by path; a load reparses only the files whose mtime or size changed (113447).
    """
    known: dict[Path, tuple[tuple[int, int], Item]] = field(default_factory=dict)

    def load(self, folder: Path) -> tuple[Item, ...]:
        found: dict[Path, tuple[tuple[int, int], Item]] = {}
        for path in sorted(folder.glob("*.md")):
            if path.name == "_index.md":
                continue
            stat = path.stat()
            key  = (stat.st_mtime_ns, stat.st_size)
            held = self.known.get(path)
            found[path] = held if held and held[0] == key else (key, Item.from_path(path))
        self.known = found
        return tuple(item for _, item in found.values())


@dataclass(frozen=True)
class Backlog:
    items: tuple[Item, ...]

    @classmethod
    def from_dir(cls, folder: Path, cache: "ItemCache | None" = None) -> Self:
        return cls((ItemCache() if cache is None else cache).load(folder))

    def select(self, args: argparse.Namespace) -> list[Item]:
        if missing := [name for name in args.ids if not any(item.matches(name) for item in self.items)]:
            raise BacklogError("\n".join(f"no item {name}" for name in missing))
        chosen = [item for item in self.items if not args.ids or any(item.matches(name) for name in args.ids)]
        keep = [
            item for item in chosen
            if (args.ids or args.all or item.is_open)
            and (args.priority is None or item.priority == args.priority)
            and item.in_stage(args.stage)
            and (args.tag is None or args.tag in item.tags)
            and (args.status is None or item.status == args.status)
        ]
        if args.ids:
            return sorted(keep, key=lambda item: next(i for i, name in enumerate(args.ids) if item.matches(name)))
        return sorted(keep, key=Item.sort_key)

    def designed(self, stage: str | None = None) -> str:
        rows = [
            (item, design)
            for item in sorted(self.items, key=Item.sort_key) if item.is_open and item.in_stage(stage)
            for design in item.designs
        ]
        if not rows:
            return "no designs"
        body = [(f"[{item.id}]($/docs/product-backlog/{item.path.name})", item.title, item.stage, f"[{design}]($/docs/{design})", item.review_of(design)) for item, design in rows]
        return self._markdown(DESIGN_HEADERS, body)

    def table(self, items: Sequence[Item], base: str = MS_LINK) -> str:
        if not items:
            return "no items"
        return self._markdown(HEADERS, [tuple(item.to_row(base)) for item in items])

    @staticmethod
    def _markdown(headers: tuple[str, ...], body: Sequence[Sequence[str]]) -> str:
        rows = [headers, ("---",) * len(headers), *(tuple(cell.replace("|", "\\|") for cell in row) for row in body)]
        return "\n".join("| " + " | ".join(row) + " |" for row in rows)


@dataclass(frozen=True)
class TablePage:
    path:    Path
    title:   str
    filters: str
    table:   str

    @classmethod
    def from_args(cls, args: argparse.Namespace, items: Sequence[Item]) -> Self:
        path    = args.out.resolve()
        base    = args.backlog.resolve().relative_to(path.parent, walk_up=True).as_posix()
        given   = {"status": args.status, "stage": args.stage, "priority": args.priority, "tag": args.tag}
        filters = ", ".join(f"{name} {value}" for name, value in given.items() if value) or "open items"
        return cls(path, args.title, filters, Backlog(()).table(items, base))

    def to_markdown(self) -> str:
        stamp = datetime.now().astimezone().isoformat(sep=" ", timespec="minutes")
        lines = [f"# {self.title}", "", f"- Made by `scripts/backlog.py table` ({self.filters}), as of {stamp}", "", self.table, ""]
        return "\n".join(lines)

    def to_files(self) -> None:
        write_page(self.path, self.to_markdown())


def write_nofollow(path: Path, text: str, *, append: bool = False, exclusive: bool = False) -> None:
    """
    Write a file without following a link at its name, and only if it is a regular file (changed from arch's copy, for the unsandboxed script)
    """
    import os, stat
    flags = os.O_WRONLY | os.O_CREAT | os.O_NOFOLLOW | (os.O_APPEND if append else os.O_EXCL if exclusive else os.O_TRUNC)
    fd    = os.open(path, flags, 0o644)
    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise OSError(f"{path} is not a regular file")
        os.write(fd, text.encode("utf-8"))
    finally:
        os.close(fd)


def open_nofollow(path: Path, flags: int) -> int:
    """
    Open a file without following a link at its name, and only if it is a regular file; the descriptor is the caller's to close (074112: what the board's fill pass opens)
    """
    import os, stat
    fd = os.open(path, flags | os.O_NOFOLLOW | os.O_NONBLOCK, 0o644)  # NONBLOCK: a planted FIFO is refused below, never waited on
    if not stat.S_ISREG(os.fstat(fd).st_mode):
        os.close(fd)
        raise OSError(f"{path} is not a regular file")
    return fd


def read_nofollow(path: Path) -> str:
    """
    Read a regular file without following a link at its name; OSError if it is a link or not a file
    """
    import os
    with os.fdopen(open_nofollow(path, os.O_RDONLY), encoding="utf-8") as handle:
        return handle.read()


def write_page(path: Path, markdown: str) -> None:
    write_nofollow(path, markdown)
    html = path.with_suffix(".html")
    subprocess.run(["markdown-tools", "format", "-i", str(path), "-w"], check=True)
    subprocess.run(["markdown-tools", "convert", "-i", str(path), "-o", str(html), "-k"], check=True)
    print(f"wrote {path} and {html}")


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main(sys.argv[1:]))
