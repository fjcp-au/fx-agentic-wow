"""
020829: closing an item archives its docs and its backlog file, and rewrites the links to them.
Standard library only: misk copies this module. Nothing here deletes work: a move that would overwrite is refused; only an archived item's send-back mark (034639) goes with it.
"""

import contextlib
import fcntl
import json
import os
import re
from collections.abc import Callable, Collection, Iterable, Iterator
from pathlib         import Path

type Lock = Callable[[], contextlib.AbstractContextManager[None]]

ARCHIVE         = "z_archive"
ARCHIVED_KINDS  = ("analyses", "designs", "reviews", "investigations")
CLOSED          = frozenset({"done", "dropped"})
OWED_FILE       = "archive-owed.json"
PASS_LOCK       = "archive.lock"
PROBLEMS_FILE   = "archive-problems.json"
STILL_HELD      = "still has an agent or a worktree to remove"
NEEDS_A_PERSON  = ("kept:", "skipped:", "refused:", "archive: failed", "retire: failed")
LEFT_TO_HOST    = "left to the sweep"  # the same words as queue_retire.LEFT_TO_HOST: a sandboxed pass must not stamp the retire sweep
SANDBOXED       = "Operation not permitted"
STAMP           = re.compile(r"\d{14}")
SIX             = re.compile(r"\d{6}")
DATED           = re.compile(r"\d{4}-\d{2}-\d{2}-\d{6}-")
LINK            = re.compile(r"(\]\()([^)\s]+)(\))")
SCHEME          = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]*:|^[#/$]")
INSTRUCTIONS    = (".microspace/skills", ".microspace/roles")
SENT_BACK       = "sent-back"  # 034639: the folder under the queue folder of each item's send-back mark; build-queue.py's SENT_BACK names the same place


def status_of(path: Path) -> str:
    try:
        lines = path.read_text(encoding="utf-8").split("\n")
    except OSError:
        return ""
    for line in lines[1:] if lines[:1] == ["---"] else ():
        if line == "---":
            break
        key, _, value = line.partition(":")
        if key.strip() == "status":
            return value.strip()
    return ""


def item_states(backlog: Path) -> dict[str, bool]:
    """
    Every item token (14-digit stamp, or 6-digit id when one item has it) mapped to whether the item is closed; live and archived items together.
    """
    states: dict[str, bool] = {}
    owners: dict[str, set[str]] = {}
    for folder in (backlog, backlog / ARCHIVE):
        for path in sorted(folder.glob("*.md")):
            if STAMP.fullmatch(stamp := path.name[:14]):
                states[stamp] = folder.name == ARCHIVE or status_of(path) in CLOSED
                owners.setdefault(stamp[8:], set()).add(stamp)
    return states | {ident: states[next(iter(stamps))] for ident, stamps in owners.items() if len(stamps) == 1}


def doc_tokens(name: str, states: dict[str, bool]) -> list[str]:
    """
    The item tokens a doc's file name carries: a 14-digit stamp, or a 6-digit id of an item; the time in `DATE-HHMMSS-ITEM-name.md` names none.
    """
    tokens = [token for token in Path(name).stem.split("-") if STAMP.fullmatch(token) or SIX.fullmatch(token)]
    if DATED.match(name) and len(tokens) > 1:
        tokens = tokens[1:]
    return [token for token in tokens if token in states]


def planned_moves(docs: Path, states: dict[str, bool]) -> list[tuple[Path, Path]]:
    """
    Each doc of an archived kind whose item tokens are all closed (and at least one), from file names only.
    """
    found = []
    for kind in ARCHIVED_KINDS:
        for path in sorted((docs / kind).glob("*.md")):
            tokens = doc_tokens(path.name, states)
            if tokens and all(states[token] for token in tokens):
                found.append((path, path.parent / ARCHIVE / path.name))
    return found


def archived_docs(docs: Path, ident: str, states: dict[str, bool]) -> list[tuple[Path, Path]]:
    """
    The archived docs that name the item `ident`, for a restore: each from `z_archive/` back to its kind's folder.
    """
    stamp = next((token for token in states if len(token) == 14 and token[8:] == ident), ident)
    return [
        (path, docs / kind / path.name)
        for kind in ARCHIVED_KINDS for path in sorted((docs / kind / ARCHIVE).glob("*.md"))
        if {ident, stamp} & set(doc_tokens(path.name, states))
    ]


def move(src: Path, dst: Path) -> str | None:
    """
    None when moved, else the reason it was not: `link` then `unlink`, so an existing target is refused where `rename` would replace it.
    """
    try:
        dst.parent.mkdir(parents=True, exist_ok=True)
        os.link(src, dst)
    except FileExistsError:
        return f"refused: {dst.name} is already in {dst.parent.name}/ ({src.name} stays)"
    except OSError as error:
        return f"{LEFT_TO_HOST}: {src.name} (a sandboxed run can't move)" if SANDBOXED in str(error) else f"refused: {src.name}: {error}"
    try:
        src.unlink()
    except OSError as error:
        dst.unlink(missing_ok=True)
        return f"refused: {src.name}: {error}"
    return None


def link_files(root: Path) -> Iterator[Path]:
    """
    Where a moved doc may be linked from: `docs/` (not the queue's own output), the README and the instruction files; never the mail or an agent package.
    """
    yield from (path for path in sorted((root / "docs").rglob("*.md")) if "queues" not in path.relative_to(root / "docs").parts[:1] and ".agent" not in str(path))
    if (readme := root / "README.md").is_file():
        yield readme
    for folder in INSTRUCTIONS:
        yield from sorted((root / folder).rglob("*.md")) if (root / folder).is_dir() else ()


def rewrite_links(root: Path, moved: dict[Path, Path], lock: Lock) -> tuple[list[Path], list[str]]:
    """
    Make every relative link follow the moves: a link to a moved file, and each link of a moved file (it sits one folder deeper or shallower).
    A file is written only when unchanged since it was read; a refused or changed one is reported.
    """
    written: list[Path] = []
    lines:   list[str]  = []
    if not moved:
        return written, lines  # nothing moved: no link can have changed, so no scan
    where = {new: old for old, new in moved.items()}
    for path in link_files(root):
        old = where.get(path, path)
        match rewrite_file(path, lambda target, path=path, old=old: retarget(target, path, old, moved), lock):
            case Path() as done: written.append(done)
            case str()  as line: lines.append(line)
    return written, lines


def repair_archived(backlog: Path, moved: dict[Path, Path], lock: Lock) -> tuple[list[Path], list[str]]:
    """
    051606: a backlog file archived by hand sits one folder down with its links unchanged: each link that no longer resolves, but does from the folder above, is pointed at its target again.
    """
    written: list[Path] = []
    lines:   list[str]  = []
    for path in sorted((backlog / ARCHIVE).glob("*.md")):
        match rewrite_file(path, lambda target, path=path: repaired(target, path, backlog, moved), lock):
            case Path() as done: written.append(done)
            case str()  as line: lines.append(line)
    return written, lines


def repaired(target: str, path: Path, backlog: Path, moved: dict[Path, Path]) -> str:
    link, hash_, fragment = target.partition("#")
    if not link or SCHEME.match(link) or (path.parent / link).exists():
        return target
    old = Path(os.path.normpath(backlog / link))
    if old not in moved and not old.exists():
        return target
    return os.path.relpath(moved.get(old, old), path.parent) + hash_ + fragment


def rewrite_file(path: Path, fix: Callable[[str], str], lock: Lock) -> Path | str | None:
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return None
    fixed = LINK.sub(lambda match: match.group(1) + fix(match.group(2)) + match.group(3), text)
    if fixed == text:
        return None
    try:
        with lock():
            if path.read_text(encoding="utf-8") != text:
                return f"skipped: links in {path.name} (changed while read)"
            path.write_text(fixed, encoding="utf-8")
    except Exception as error:  # noqa: BLE001 - a refused write is a line, never a failed close
        return f"skipped: links in {path.name}: {error}"
    return path


def retarget(target: str, path: Path, old_path: Path, moved: dict[Path, Path]) -> str:
    link, hash_, fragment = target.partition("#")
    if not link or SCHEME.match(link):
        return target
    old_target = Path(os.path.normpath(old_path.parent / link))
    new_target = moved.get(old_target, old_target)
    if path == old_path and new_target == old_target:
        return target  # neither this file nor its target moved: the text stays as written
    return os.path.relpath(new_target, path.parent) + hash_ + fragment


def owed(out: Path) -> list[str]:
    try:
        data = json.loads((out / OWED_FILE).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    return [each for each in data if isinstance(each, str)] if isinstance(data, list) else []


def write_owed(out: Path, ids: Iterable[str]) -> None:
    path = out / OWED_FILE
    if not (kept := sorted(set(ids))):
        path.unlink(missing_ok=True)
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    temp.write_text(json.dumps(kept), encoding="utf-8")
    temp.replace(path)


def add_owed(out: Path, ident: str) -> None:
    """
    Under the queue lock: only a record that this item's archive is due.
    """
    write_owed(out, [*owed(out), ident])


def problems(lines: Iterable[str]) -> list[str]:
    """
    The report lines that need a person (a kept branch or file, a skipped rewrite, a refused move), for `queues check`; a line left to the sweep is a retry, not a problem.
    """
    return [line for line in lines if line.startswith(NEEDS_A_PERSON) or "needs the coordinator" in line]


def read_problems(out: Path) -> list[str]:
    try:
        data = json.loads((out / PROBLEMS_FILE).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    return [each for each in data if isinstance(each, str)] if isinstance(data, list) else []


def write_problems(out: Path, lines: Iterable[str]) -> None:
    path = out / PROBLEMS_FILE
    if not (kept := list(dict.fromkeys(lines))):
        path.unlink(missing_ok=True)
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    temp.write_text(json.dumps(kept), encoding="utf-8")
    temp.replace(path)


def add_problems(out: Path, lines: Iterable[str]) -> None:
    if lines := list(lines):
        write_problems(out, [*read_problems(out), *lines])


@contextlib.contextmanager
def one_pass(out: Path) -> Iterator[None]:
    """
    The pass, a restore and the sweep take one flock of their own, so they never overlap.
    """
    out.mkdir(parents=True, exist_ok=True)
    with (out / PASS_LOCK).open("a", encoding="utf-8") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(handle, fcntl.LOCK_UN)


def archive_closed(
    root: Path, backlog: Path, out: Path, lock: Lock, archive_file: Callable[[str], str | None],
    held: Callable[[str], bool] = lambda ident: False, only: Collection[str] | None = None, repair: bool = False,
) -> tuple[list[Path], list[str]]:
    """
    Move the docs of every closed item (only the 6-digit ids in `only`, when given: the close path's owed ids), then the backlog file of each closed item `held` does not keep (agents still to retire), then rewrite the links once.
    `archive_file(ident)` moves one backlog file (pbl-tools archive); it returns None when done, else why not.
    Returns the paths to commit (both ends of each move, and each rewritten file) and the report lines.
    """
    docs = backlog.parent
    with one_pass(out):
        states = item_states(backlog)
        if only is not None:
            states = {token: done and (token[8:] if len(token) == 14 else token) in only for token, done in states.items()}
        moved: dict[Path, Path] = {}
        lines: list[str] = []
        for src, dst in planned_moves(docs, states):
            if (why := move(src, dst)) is None:
                moved[src] = dst
            else:
                lines.append(why)
        for path in sorted(backlog.glob("*.md")):
            if not STAMP.fullmatch(path.name[:14]) or status_of(path) not in CLOSED or (only is not None and path.name[8:14] not in only):
                continue
            if held(ident := path.name[8:14]):
                lines.append(f"kept: {path.name} (item {ident} {STILL_HELD})")
            elif (why := archive_file(path.name[:14])) is None:
                moved[path] = backlog / ARCHIVE / path.name
                (out / SENT_BACK / ident).unlink(missing_ok=True)
            else:
                lines.append(why)
        written, more = rewrite_links(root, moved, lock)
        if repair:
            fixed, said = repair_archived(backlog, moved, lock)
            written, more = [*written, *(path for path in fixed if path not in written)], [*more, *said]
        # a reopened or vanished item is struck off: only a closed file still in the backlog stays owed
        write_owed(out, [ident for ident in owed(out) if (path := next(backlog.glob(f"????????{ident}-*.md"), None)) is not None and status_of(path) in CLOSED])
    return [*(path for pair in moved.items() for path in reversed(pair)), *written], [*lines, *more]


def restore(
    root: Path, backlog: Path, out: Path, lock: Lock, ident: str, status: str,
    unarchive_file: Callable[[str], str | None], set_status: Callable[[str, str], None],
) -> tuple[list[Path], list[str]]:
    """
    The pass in reverse for one wrongly closed item: its file comes back (pbl-tools archive --undo), then its docs and the links, then its status is set before the flock is released, so a sweep never finds it closed again.
    """
    docs = backlog.parent
    with one_pass(out):
        archived = sorted((backlog / ARCHIVE).glob(f"????????{ident}-*.md"))  # before the undo: afterwards the file is no longer there
        if (why := unarchive_file(ident)) is not None:
            return [], [why]
        states = item_states(backlog)
        moved: dict[Path, Path] = {}
        lines: list[str] = []
        for path in archived:
            moved[path] = backlog / path.name
        for src, dst in archived_docs(docs, ident, states):
            if (why := move(src, dst)) is None:
                moved[src] = dst
            else:
                lines.append(why)
        written, more = rewrite_links(root, moved, lock)
        set_status(ident, status)
    return [*(path for pair in moved.items() for path in reversed(pair)), *written], [*lines, *more]
