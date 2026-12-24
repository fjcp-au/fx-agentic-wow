"""
022345 (175810): the queue tool commits its own changes, each under its own name.

- a change a person asks for (priority, pause, a note, ...) commits at once, alone, naming only the files it wrote
- stage moves commit in one named batch, from the host-run retire step
- a commit that can't be made leaves the file as it is and is queued in `commit-pending.jsonl` for the batch
- git never runs under the queue lock
"""

import fcntl
import json
import os
import subprocess
import time
from datetime import datetime
from pathlib import Path

ENABLED:       bool  = True
TRAILER:       str   = "Co-Authored-By: Micah <micah@ai.fjcp.au>"
BRANCH:        str   = "main"
GIT_WAIT:      float = 30.0
PENDING:       str   = "commit-pending.jsonl"
BATCHED:       str   = "commit-batch.json"
MOVE_LINES:    int   = 60
DROP_LINES:    int   = 5
STALE_RUNS:    int   = 3
BACKLOG_DIR:   str   = "docs/product-backlog"
REFUSED:       str   = "Operation not permitted"
LOCKED:        str   = "index.lock': File exists"  # a held lock; a sandbox refusal names the same file but says "Operation not permitted"


def _git(folder: Path, *args: str, wait: float = 0.0) -> subprocess.CompletedProcess[str]:
    """
    Runs git in `folder`; while git reports its index lock held, retries for up to `wait` s. Never deletes a lock.
    """
    deadline = time.monotonic() + wait
    while True:
        done = subprocess.run(["git", "-C", str(folder), *args], capture_output=True, text=True, check=False)
        if done.returncode and LOCKED in done.stderr and time.monotonic() < deadline:
            time.sleep(0.2)
            continue
        return done


def _message(subject: str, body: str = "") -> str:
    return "\n\n".join(part for part in (subject, body, TRAILER) if part)


def commit(paths: list[Path], subject: str, out: Path, body: str = "", queued: bool = True, to_add: list[Path] | None = None) -> str:
    """
    Commits exactly `paths` with the message, on main only. Returns "" when done or when there is no git to use (not a repository);
    otherwise a line saying the commit was queued or left uncommitted. Never raises.
    `to_add` names the paths `git add` gets (default: all); a staged delete is left out, since `git add` can't name it, and `commit --only` still commits it.
    """
    if not ENABLED or not paths:
        return ""
    folder = paths[0].parent
    try:
        top = _git(folder, "rev-parse", "--show-toplevel")
        if top.returncode:
            return ""
        branch = _git(folder, "rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
        if branch != BRANCH:
            return _fail(queued, out, paths, subject, body, f"on branch {branch or 'none'}")
        names = [str(path) for path in paths]
        adding = names if to_add is None else [str(path) for path in to_add]
        added  = _git(folder, "add", "--", *adding, wait=GIT_WAIT) if adding else None
        if added and added.returncode:
            return _fail(queued, out, paths, subject, body, added.stderr)
        done = _git(folder, "commit", "--only", "-m", _message(subject, body), "--", *names, wait=GIT_WAIT)
        if done.returncode and not any(words in done.stdout + done.stderr for words in ("nothing to commit", "no changes added")):
            return _fail(queued, out, paths, subject, body, done.stderr or done.stdout)
        return ""
    except OSError as error:
        return _fail(queued, out, paths, subject, body, str(error))


def _fail(queued: bool, out: Path, paths: list[Path], subject: str, body: str, why: str) -> str:
    if queued:
        return _queue(out, paths, subject, body, why)
    return f"left uncommitted: {' '.join(why.split())[:200]}"


def _queue(out: Path, paths: list[Path], subject: str, body: str, why: str) -> str:
    """
    Records a commit that couldn't be made; returns the line to show. A sandbox refusal is expected, so it says only that the retire run will commit.
    """
    entry = {"paths": [str(path) for path in paths], "subject": subject, "body": body, "at": datetime.now().astimezone().isoformat(timespec="seconds"), "runs": 0}
    try:
        _rewrite(out, lambda entries: [*entries, entry])
    except OSError:
        return f"left uncommitted: {' '.join(why.split())[:200]}"
    if REFUSED in why:
        return "commit queued for the retire run"
    return f"left uncommitted: {' '.join(why.split())[:200]}"


def _rewrite(out: Path, change) -> None:
    """
    Reads, changes and writes the pending list under a lock of its own, so two writers never lose an entry.
    """
    out.mkdir(parents=True, exist_ok=True)
    with (out / (PENDING + ".lock")).open("a", encoding="utf-8") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        file = out / PENDING
        try:
            entries = [json.loads(line) for line in file.read_text(encoding="utf-8").splitlines() if line.strip()]
        except OSError:
            entries = []
        entries = change(entries)
        file.write_text("".join(json.dumps(entry) + "\n" for entry in entries), encoding="utf-8")


def pending(out: Path) -> list[dict]:
    try:
        return [json.loads(line) for line in (out / PENDING).read_text(encoding="utf-8").splitlines() if line.strip()]
    except OSError:
        return []


def commit_batch(root: Path, out: Path, moves: Path) -> str:
    """
    The retire run's step: first each queued entry, one commit each; then one commit of the item files changed since (stage tags, `_index.md`).
    No queue lock is held. Silent when it works; one line when an entry has stayed queued for STALE_RUNS runs.
    """
    if not ENABLED:
        return ""
    lines: list[str] = []
    taken = pending(out)
    if _git(root, "rev-parse", "--show-toplevel").returncode:
        return ""
    dropped: list[str] = []
    for entry in taken:
        paths = [Path(each) for each in entry["paths"]]
        live  = [path for path in paths if not _committed(root, path)]
        if not live:
            dropped.append(f"{entry['subject']}: {' '.join(entry['paths'])}")
            _rewrite(out, lambda entries, entry=entry: [each for each in entries if each != entry])
        elif note := commit(live, entry["subject"], out, entry.get("body", ""), queued=False, to_add=[path for path in live if _addable(root, path)]):
            if REFUSED in note:
                continue  # a sandboxed retire can't commit; that says nothing about the entry
            runs = entry.get("runs", 0) + 1
            kept = {**entry, "paths": [str(path) for path in live], "runs": runs}
            _rewrite(out, lambda entries, entry=entry, kept=kept: [kept if each == entry else each for each in entries])
            if runs >= STALE_RUNS:
                lines.append(f"queued commit stuck for {runs} runs: {entry['subject']}: {note}")
        else:
            _rewrite(out, lambda entries, entry=entry: [each for each in entries if each != entry])
    if dropped:
        shown = "; ".join(dropped[:DROP_LINES]) + (f"; and {len(dropped) - DROP_LINES} more" if len(dropped) > DROP_LINES else "")
        lines.append(f"queued commit dropped, paths already committed: {shown}")
    lines += _batch(root, out, moves)
    return "\n".join(lines)


def _committed(root: Path, path: Path) -> bool:
    """
    True only when git shows nothing to commit for `path` and it is gone from disk (moved away and committed). A git fault leaves it open.
    """
    status = _git(root, "status", "--porcelain", "--", str(path))
    return status.returncode == 0 and not status.stdout.strip() and not path.exists()


def _addable(root: Path, path: Path) -> bool:
    return path.exists() or bool(_git(root, "ls-files", "--", str(path)).stdout.strip())


def _batch(root: Path, out: Path, moves: Path) -> list[str]:
    if _git(root, "rev-parse", "--abbrev-ref", "HEAD").stdout.strip() != BRANCH:
        return []  # a checkout on another branch is not the queue's to commit
    status = _git(root, "status", "--porcelain", "--untracked-files=all", "--", BACKLOG_DIR)
    if status.returncode:
        return []
    changed: list[str] = []
    other:   list[str] = []
    for line in status.stdout.splitlines():
        code, name = line[:2], line[3:].strip().strip('"')
        if "D" in code:
            continue
        changed.append(name)
        if code == "??":
            other.append(name)
    if not changed:
        return []
    top   = Path(_git(root, "rev-parse", "--show-toplevel").stdout.strip())
    paths = [top / name for name in changed]
    since = _last(out)
    rows  = _moves(moves, since)
    items = len({row["item"][-6:] for row in rows})
    clock = (since or datetime.now().astimezone()).strftime("%H:%M")
    body  = [f"{row['item'][-6:]} {row['from']} → {row['to']} ({row['who']})" for row in rows[:MOVE_LINES]]
    if len(rows) > MOVE_LINES:
        body.append(f"and {len(rows) - MOVE_LINES} more")
    if other:
        body.append("Other edits: " + ", ".join(Path(name).stem[8:14] or Path(name).name for name in other))
    note = commit(paths, f"Queue moves: {items} items since {clock}", out, "\n".join(body), queued=False)
    if note:
        return [f"queue batch: {note}"]
    _mark(out)
    return []


def _last(out: Path) -> datetime | None:
    try:
        return datetime.fromisoformat(json.loads((out / BATCHED).read_text(encoding="utf-8"))["at"])
    except (OSError, ValueError, KeyError, TypeError):
        return None


def _mark(out: Path) -> None:
    try:
        (out / BATCHED).write_text(json.dumps({"at": datetime.now().astimezone().isoformat(timespec="seconds")}), encoding="utf-8")
    except OSError:
        pass


def _moves(moves: Path, since: datetime | None) -> list[dict]:
    rows: list[dict] = []
    try:
        lines = moves.read_text(encoding="utf-8").splitlines()
    except OSError:
        return rows
    for line in lines[-5000:]:
        try:
            row = json.loads(line)
            when = datetime.fromisoformat(row["time"])
        except (ValueError, KeyError):
            continue
        if (since is None or when > since) and row.get("from") and row.get("to"):
            rows.append(row)
    return rows
