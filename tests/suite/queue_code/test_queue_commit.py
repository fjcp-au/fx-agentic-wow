"""
022345: the queue tool commits its own changes, each alone and named, in a temp repository.
"""

import json
import subprocess
import time
from types import SimpleNamespace
from pathlib import Path

import pytest

import _backlog as backlog
import _queue_commit as queue_commit
import _queues as queues

ENV = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@x", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@x"}


def git(repo: Path, *args: str) -> str:
    import os
    done = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, check=True, env={**os.environ, **ENV})
    return done.stdout


def item(folder: Path, stamp: str, title: str = "T", priority: str = "high") -> Path:
    path = folder / f"{stamp}-{title.lower()}.md"
    path.write_text(f"---\ncreated: 2026-12-03 00:00:00+08:00\nstatus: todo\npriority: {priority}\ntags: [bug, arch, code-todo]\n---\n\n# {title}\n\n\n## Plan\n\n- start\n", encoding="utf-8")
    return path


@pytest.fixture
def repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setattr(queue_commit, "ENABLED", True)
    root = tmp_path / "repo"
    (root / "docs" / "product-backlog").mkdir(parents=True)
    (root / "docs" / "queues").mkdir()
    item(root / "docs" / "product-backlog", "20261203000001", "Alpha")
    item(root / "docs" / "product-backlog", "20261203000002", "Beta")
    (root / "docs" / "queues" / "moves.jsonl").write_text("", encoding="utf-8")
    git(root, "init", "-q", "-b", "main")
    git(root, "add", ".")
    git(root, "commit", "-q", "-m", "start")
    for key, value in ENV.items():
        monkeypatch.setenv(key, value)
    return root


def files(repo: Path, rev: str = "HEAD") -> list[str]:
    return git(repo, "show", "--name-only", "--format=", rev).split()


def test_a_change_commits_alone_with_a_named_message_and_trailer(repo: Path) -> None:
    out   = repo / "docs" / "queues"
    alpha = repo / "docs" / "product-backlog" / "20261203000001-alpha.md"
    beta  = repo / "docs" / "product-backlog" / "20261203000002-beta.md"
    beta.write_text(beta.read_text(encoding="utf-8") + "\nstray\n", encoding="utf-8")
    alpha.write_text(alpha.read_text(encoding="utf-8").replace("high", "low"), encoding="utf-8")
    (repo / "docs" / "untracked").mkdir()
    (repo / "docs" / "untracked" / "x").write_text("x", encoding="utf-8")
    assert queue_commit.commit([alpha], "queues priority 000001: high → low (by me)", out) == ""
    assert files(repo) == ["docs/product-backlog/20261203000001-alpha.md"]
    message = git(repo, "log", "-1", "--format=%B")
    assert "queues priority 000001: high → low (by me)" in message
    assert "Co-Authored-By: Micah <micah@ai.fjcp.au>" in message
    assert "20261203000002-beta.md" in git(repo, "status", "--porcelain")


def test_nothing_to_commit_is_not_a_fault(repo: Path) -> None:
    alpha = repo / "docs" / "product-backlog" / "20261203000001-alpha.md"
    assert queue_commit.commit([alpha], "same", repo / "docs" / "queues") == ""


def test_a_new_file_is_added_and_committed(repo: Path) -> None:
    path = item(repo / "docs" / "product-backlog", "20261203000003", "Gamma")
    assert queue_commit.commit([path], "queues new 000003: Gamma (by me)", repo / "docs" / "queues") == ""
    assert files(repo) == ["docs/product-backlog/20261203000003-gamma.md"]


def test_another_branch_queues_the_change(repo: Path) -> None:
    git(repo, "switch", "-q", "-c", "feat/x")
    out   = repo / "docs" / "queues"
    alpha = repo / "docs" / "product-backlog" / "20261203000001-alpha.md"
    alpha.write_text("changed\n", encoding="utf-8")
    note = queue_commit.commit([alpha], "queued", out)
    assert note.startswith("left uncommitted: on branch feat/x")
    assert [entry["subject"] for entry in queue_commit.pending(out)] == ["queued"]
    assert git(repo, "log", "--format=%s").split("\n")[0] == "start"


def test_a_sandbox_refusal_says_the_retire_run_will_commit(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    real = subprocess.run

    def run(argv, *rest, **kwargs):
        if argv[:2] == ["git", "-C"] and "add" in argv:
            return subprocess.CompletedProcess(argv, 128, "", "fatal: Unable to create '/x/.git/index.lock': Operation not permitted")
        return real(argv, *rest, **kwargs)

    monkeypatch.setattr(subprocess, "run", run)
    out     = repo / "docs" / "queues"
    alpha   = repo / "docs" / "product-backlog" / "20261203000001-alpha.md"
    started = time.monotonic()
    assert queue_commit.commit([alpha], "q", out) == "commit queued for the retire run"
    assert time.monotonic() - started < 5  # a refusal is not a held lock: no 30 s wait
    assert len(queue_commit.pending(out)) == 1


def test_a_held_index_lock_waits_then_queues(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(queue_commit, "GIT_WAIT", 0.3)
    (repo / ".git" / "index.lock").write_text("", encoding="utf-8")
    alpha = repo / "docs" / "product-backlog" / "20261203000001-alpha.md"
    alpha.write_text("changed\n", encoding="utf-8")
    note = queue_commit.commit([alpha], "q", repo / "docs" / "queues")
    assert note.startswith("left uncommitted:") and "index.lock" in note
    assert (repo / ".git" / "index.lock").exists()


def test_no_repository_is_silent(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(queue_commit, "ENABLED", True)
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(tmp_path))
    (tmp_path / "plain").mkdir()
    path = tmp_path / "plain" / "a.md"
    path.write_text("a", encoding="utf-8")
    assert queue_commit.commit([path], "q", tmp_path / "out") == ""
    assert queue_commit.commit([], "q", tmp_path / "out") == ""


def test_the_pending_file_keeps_both_writers_entries(tmp_path: Path) -> None:
    queue_commit._queue(tmp_path, [Path("a")], "one", "", "x")
    queue_commit._queue(tmp_path, [Path("b")], "two", "", "x")
    assert [entry["subject"] for entry in queue_commit.pending(tmp_path)] == ["one", "two"]


def test_a_command_commits_after_the_queue_lock_and_a_note_inside_push_waits(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    folder = repo / "docs" / "product-backlog"
    paths  = queues.Paths(folder, repo / "docs" / "queues" / "queues.toml", repo / "docs" / "queues", repo / "b.json", repo / "bq.toml")
    seen: list[bool] = []
    free: list[bool] = []

    def set_priority(backlog_folder: Path, target: backlog.Item, *command: str) -> None:
        target.path.write_text(target.path.read_text(encoding="utf-8").replace("priority: high", f"priority: {command[-1]}"), encoding="utf-8")
        backlog.touch(target.path)

    real = queue_commit.commit

    def spy(written, subject, out, body=""):
        seen.append(paths.out / queues.LOCK_FILE in queues.HELD)
        with queues.Lock(paths.out / queues.LOCK_FILE):  # another move gets the queue lock while git runs
            free.append(True)
        return real(written, subject, out, body)

    monkeypatch.setattr(backlog, "set_with_pbl", set_priority)
    monkeypatch.setattr(queue_commit, "commit", spy)
    monkeypatch.setenv("MICA_AGENT", "agent-x")
    qs = queues.Queues.from_paths(paths) if hasattr(queues.Queues, "from_paths") else queues.Queues(paths)
    qs.priority("000001", "low")
    assert seen == [False]
    assert git(repo, "log", "-1", "--format=%s").strip() == "queues priority 000001: high → low (by agent-x)"
    assert free == [True]
    assert files(repo) == ["docs/product-backlog/20261203000001-alpha.md"]
    qs.note("000002", "hello")
    assert files(repo) == ["docs/product-backlog/20261203000002-beta.md"]
    assert seen == [False, False]
    before = git(repo, "rev-list", "--count", "HEAD")
    qs.push("000002", "hi")
    assert int(git(repo, "rev-list", "--count", "HEAD")) == int(before) + 1
    assert git(repo, "log", "-1", "--format=%s").startswith("queues push 000002: ")
    assert files(repo) == ["docs/product-backlog/20261203000002-beta.md"]


def set_anything(backlog_folder: Path, target: backlog.Item, *command: str) -> None:
    field = {"priority": "priority", "tags": "tags", "status": "status"}[command[0]]
    value = f"[{command[-1].replace(' ', ', ')}]" if field == "tags" else command[-1]
    lines = [f"{field}: {value}" if line.startswith(f"{field}:") else line for line in target.path.read_text(encoding="utf-8").split("\n")]
    target.path.write_text("\n".join(lines), encoding="utf-8")
    backlog.touch(target.path)


@pytest.fixture
def queue(repo: Path, monkeypatch: pytest.MonkeyPatch) -> queues.Queues:
    folder = repo / "docs" / "product-backlog"
    paths  = queues.Paths(folder, repo / "docs" / "queues" / "queues.toml", repo / "docs" / "queues", repo / "b.json", repo / "bq.toml")
    monkeypatch.setattr(backlog, "set_with_pbl", set_anything)
    monkeypatch.setenv("MICA_AGENT", "agent-x")
    return queues.Queues.from_paths(paths)


def subjects(repo: Path) -> list[str]:
    return git(repo, "log", "--format=%s").splitlines()


def test_pause_and_close_commit_once_each_with_the_change_named(repo: Path, queue: queues.Queues) -> None:
    queue.pause("000001", False)
    assert subjects(repo)[0] == "queues pause 000001: +pause (by agent-x)"
    assert files(repo) == ["docs/product-backlog/20261203000001-alpha.md"]
    queue.needs_human("000002", False)
    assert subjects(repo)[0] == "queues needs-human 000002: +needs-human (by agent-x)"
    queue.close("000002")
    assert subjects(repo)[0].startswith("queues close 000002: ")
    assert files(repo) == ["docs/product-backlog/20261203000002-beta.md"]
    assert len(subjects(repo)) == 4


def test_what_settle_advances_is_not_in_the_commit(repo: Path, queue: queues.Queues, monkeypatch: pytest.MonkeyPatch) -> None:
    beta = repo / "docs" / "product-backlog" / "20261203000002-beta.md"

    def settle(self: queues.Queues) -> list[str]:
        beta.write_text(beta.read_text(encoding="utf-8") + "\nadvanced\n", encoding="utf-8")
        backlog.touch(beta)
        return []

    monkeypatch.setattr(queues.Queues, "settle", settle)
    queue.priority("000001", "low")
    assert files(repo) == ["docs/product-backlog/20261203000001-alpha.md"]


def test_without_the_module_every_command_still_runs(repo: Path, queue: queues.Queues, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(queues, "queue_commit", None)
    before = len(subjects(repo))
    assert "low" in queue.priority("000001", "low")
    assert "noted" in queue.note("000002", "hello")
    assert len(subjects(repo)) == before


def test_new_commits_the_new_file_alone(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    folder = repo / "docs" / "product-backlog"
    monkeypatch.setattr(backlog, "file_with_pbl", lambda *args: item(folder, "20261203000007", "Newer"))
    monkeypatch.setenv("MICA_AGENT", "agent-x")
    fake = SimpleNamespace(paths=SimpleNamespace(backlog=folder, out=repo / "docs" / "queues"))
    shown = queues.new_item(fake, SimpleNamespace(title="Newer", slug="newer", priority=None, tags=None))
    assert shown == str(folder / "20261203000007-newer.md")
    assert subjects(repo)[0] == "queues new 000007: Newer (by agent-x)"
    assert files(repo) == ["docs/product-backlog/20261203000007-newer.md"]


def test_the_batch_commits_queued_entries_then_the_changed_item_files(repo: Path) -> None:
    out   = repo / "docs" / "queues"
    moves = out / "moves.jsonl"
    alpha = repo / "docs" / "product-backlog" / "20261203000001-alpha.md"
    beta  = repo / "docs" / "product-backlog" / "20261203000002-beta.md"
    alpha.write_text(alpha.read_text(encoding="utf-8") + "\nqueued\n", encoding="utf-8")
    queue_commit._queue(out, [alpha], "queued first", "", "Operation not permitted")
    beta.write_text(beta.read_text(encoding="utf-8").replace("code-todo", "code-doing"), encoding="utf-8")
    new = item(repo / "docs" / "product-backlog", "20261203000009", "Lost")
    moves.write_text(json.dumps({"time": "2099-01-01T10:00:00+08:00", "item": "20261203000002", "from": "code-todo", "to": "code-doing", "who": "w", "by": "fill"}) + "\n", encoding="utf-8")
    assert queue_commit.commit_batch(repo, out, moves) == ""
    subjects = git(repo, "log", "--format=%s", "-3").splitlines()
    assert subjects[0].startswith("Queue moves: 1 items since")
    assert subjects[1] == "queued first"
    body = git(repo, "log", "-1", "--format=%b")
    assert "000002 code-todo → code-doing (w)" in body and "Other edits: 000009" in body
    assert queue_commit.pending(out) == []
    assert new.name in git(repo, "show", "--name-only", "--format=", "HEAD")
    assert queue_commit.commit_batch(repo, out, moves) == ""
    assert git(repo, "log", "--format=%s", "-1").startswith("Queue moves")
    assert len(git(repo, "log", "--format=%s").splitlines()) == 3


def test_the_batch_ignores_deleted_files_and_a_missing_log(repo: Path) -> None:
    out = repo / "docs" / "queues"
    (repo / "docs" / "product-backlog" / "20261203000001-alpha.md").unlink()
    assert queue_commit.commit_batch(repo, out, out / "none.jsonl") == ""
    assert len(git(repo, "log", "--format=%s").splitlines()) == 1


def test_an_entry_stuck_for_three_runs_prints_one_line(repo: Path) -> None:
    git(repo, "switch", "-q", "-c", "feat/x")
    out   = repo / "docs" / "queues"
    alpha = repo / "docs" / "product-backlog" / "20261203000001-alpha.md"
    alpha.write_text("changed\n", encoding="utf-8")
    queue_commit._queue(out, [alpha], "stuck", "", "x")
    results = [queue_commit.commit_batch(repo, out, out / "moves.jsonl") for _ in range(3)]
    assert results[0] == "" and results[1] == ""
    assert "stuck for 3 runs" in results[2]
    assert [entry["runs"] for entry in queue_commit.pending(out)] == [3]


def test_a_disabled_commit_does_nothing(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(queue_commit, "ENABLED", False)
    assert queue_commit.commit([repo / "x"], "q", repo) == ""
    assert queue_commit.commit_batch(repo, repo, repo / "m") == ""


def test_split_commits_the_parent_and_every_child_in_one_commit(repo: Path, queue: queues.Queues, monkeypatch: pytest.MonkeyPatch) -> None:
    stamps = iter(["20261203000011", "20261203000012"])

    def file_child(target: Path, *args: str) -> Path:
        path = item(target, next(stamps), "Child")
        backlog.touch(path)
        return path

    monkeypatch.setattr(backlog, "file_with_pbl", file_child)
    before = len(subjects(repo))
    queue.split("000001", ["miha", "macs"])
    assert len(subjects(repo)) == before + 1
    assert subjects(repo)[0].startswith("queues split 000001: ")
    assert sorted(files(repo)) == sorted(f"docs/product-backlog/{name}" for name in ("20261203000001-alpha.md", "20261203000011-child.md", "20261203000012-child.md"))


def moved_and_committed(repo: Path, name: str) -> Path:
    old = repo / "docs" / "product-backlog" / name
    new = repo / "docs" / "z_archive" / name
    new.parent.mkdir(exist_ok=True)
    old.rename(new)
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "archive")
    return old


def test_an_entry_whose_paths_are_committed_is_dropped_with_one_line(repo: Path) -> None:
    out  = repo / "docs" / "queues"
    gone = moved_and_committed(repo, "20261203000001-alpha.md")
    queue_commit._queue(out, [gone], "old", "", "x")
    result = queue_commit.commit_batch(repo, out, out / "moves.jsonl")
    assert result == f"queued commit dropped, paths already committed: old: {gone}"
    assert queue_commit.pending(out) == []


def test_many_drops_make_one_line_with_the_first_subjects(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    out  = repo / "docs" / "queues"
    gone = moved_and_committed(repo, "20261203000001-alpha.md")
    monkeypatch.setattr(queue_commit, "DROP_LINES", 1)
    for subject in ("one", "two", "three"):
        queue_commit._queue(out, [gone], subject, "", "x")
    result = queue_commit.commit_batch(repo, out, out / "moves.jsonl")
    assert "\n" not in result and "one:" in result and "two:" not in result and result.endswith("and 2 more")


def test_an_entry_with_a_live_and_a_gone_path_commits_the_live_one(repo: Path) -> None:
    out  = repo / "docs" / "queues"
    gone = moved_and_committed(repo, "20261203000001-alpha.md")
    beta = repo / "docs" / "product-backlog" / "20261203000002-beta.md"
    beta.write_text("changed\n", encoding="utf-8")
    queue_commit._queue(out, [gone, beta], "mixed", "", "x")
    assert queue_commit.commit_batch(repo, out, out / "moves.jsonl") == ""
    assert queue_commit.pending(out) == []
    assert git(repo, "log", "--format=%s", "-1") == "mixed\n"
    assert any(name.endswith(beta.name) for name in files(repo))


def test_a_staged_delete_the_head_holds_is_committed_as_the_delete(repo: Path) -> None:
    out   = repo / "docs" / "queues"
    alpha = repo / "docs" / "product-backlog" / "20261203000001-alpha.md"
    git(repo, "rm", "-q", str(alpha))
    queue_commit._queue(out, [alpha], "del", "", "x")
    assert queue_commit.commit_batch(repo, out, out / "moves.jsonl") == ""
    assert queue_commit.pending(out) == []
    assert git(repo, "ls-files", str(alpha)) == ""
    assert git(repo, "status", "--porcelain", "--", str(alpha)) == ""


def test_a_live_path_and_a_real_failure_bumps_runs_and_keeps_the_open_paths(repo: Path) -> None:
    out  = repo / "docs" / "queues"
    gone = moved_and_committed(repo, "20261203000001-alpha.md")
    git(repo, "switch", "-q", "-c", "feat/x")
    beta = repo / "docs" / "product-backlog" / "20261203000002-beta.md"
    beta.write_text("changed\n", encoding="utf-8")
    queue_commit._queue(out, [gone, beta], "mixed", "", "x")
    queue_commit.commit_batch(repo, out, out / "moves.jsonl")
    [entry] = queue_commit.pending(out)
    assert entry["runs"] == 1 and entry["paths"] == [str(beta)]


def test_a_sandbox_refusal_leaves_runs_alone_and_adds_no_line(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    out  = repo / "docs" / "queues"
    beta = repo / "docs" / "product-backlog" / "20261203000002-beta.md"
    beta.write_text("changed\n", encoding="utf-8")
    queue_commit._queue(out, [beta], "refused", "", "x")
    monkeypatch.setattr(queue_commit, "commit", lambda *args, **kwargs: "left uncommitted: Operation not permitted")
    monkeypatch.setattr(queue_commit, "STALE_RUNS", 1)
    result = queue_commit.commit_batch(repo, out, out / "moves.jsonl")
    assert "stuck" not in result and "refused" not in result
    assert [entry["runs"] for entry in queue_commit.pending(out)] == [0]


def test_a_git_status_fault_never_drops_a_path(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    gone = repo / "docs" / "product-backlog" / "nothing.md"
    real = queue_commit._git

    def broken(folder: Path, *args: str, wait: float = 0.0) -> subprocess.CompletedProcess[str]:
        return subprocess.CompletedProcess(args, 1, "", "boom") if args[0] == "status" else real(folder, *args, wait=wait)

    monkeypatch.setattr(queue_commit, "_git", broken)
    assert not queue_commit._committed(repo, gone)
