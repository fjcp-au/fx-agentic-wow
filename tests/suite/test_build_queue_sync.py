import json
import subprocess
import time

from pathlib import Path

import pytest

import _candidate

from test_build_queue           import Queue, queue  # noqa: F401
from test_build_queue_candidate import REPO, SUPERVISOR, branch, git, plan, repo, settings, waiting  # noqa: F401


BACKLOG = "fx-agents-arch/docs/product-backlog"
OTHER   = "fx-other"


def item_file(queue: Queue, stamp: str, tags: str, name: str = "x", body: str = "") -> Path:
    """
    A backlog item file, with the item id as the last six digits of its stamp
    """
    folder = queue.macro / BACKLOG
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{stamp}-{name}.md"
    path.write_text(f"---\ntags: [{tags}]\n{body}---\n\ntext\n", encoding="utf-8")
    return path


def suite(queue: Queue, *repos: str) -> None:
    settings(queue, "min-branches = 1\nmax-minutes = 30\n" + "".join(f'[repo.{each}]\nminutes = 60\nsuite = ["suite"]\n' for each in repos))


def second_repo(queue: Queue, name: str = OTHER) -> Path:
    root = queue.repo(name.removeprefix("fx-"))
    git(root, "init", "-b", "main")
    (root / "shared.txt").write_text("base\n", encoding="utf-8")
    git(root, "add", ".")
    git(root, "commit", "-m", "base")
    return root


def show(queue: Queue, capsys: pytest.CaptureFixture[str]) -> str:
    capsys.readouterr()
    assert queue.run("eng", "candidate-show") == 0
    return capsys.readouterr().out


def test_a_plan_adds_the_item_at_build_test_todo_that_has_a_branch(queue: Queue, repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    suite(queue, REPO)
    branch(repo, "imp/160001-a", "a.txt")
    item_file(queue, "20261213160001", f"imp, misk, build-test-todo")

    code, planned = plan(queue, capsys)

    assert code == 0 and planned["state"] == "go"
    assert [(each["item"], each["branch"]) for each in planned["entries"]] == [("160001", "imp/160001-a")]
    assert [(each["repo"], each["address"]) for each in waiting(queue)] == [(REPO, f"misk/bli-160001-engineer")]


def test_the_plan_says_on_stderr_what_it_added(queue: Queue, repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    suite(queue, REPO)
    branch(repo, "imp/160001-a", "a.txt")
    item_file(queue, "20261213160001", f"imp, misk, build-test-todo")
    capsys.readouterr()

    queue.run(SUPERVISOR, "candidate-plan", "--repo", REPO)

    assert f"synced: added item 160001 (imp/160001-a) to {REPO}" in capsys.readouterr().err


def test_an_item_with_two_repo_tags_joins_both_lists(queue: Queue, repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    suite(queue, REPO, OTHER)
    other = second_repo(queue)
    branch(repo, "imp/160001-a", "a.txt")
    branch(other, "imp/160001-b", "b.txt")
    item_file(queue, "20261213160001", f"imp, misk, other, build-test-todo")

    out = show(queue, capsys)

    assert sorted((each["repo"], each["branch"]) for each in waiting(queue)) == [(REPO, "imp/160001-a"), (OTHER, "imp/160001-b")]
    assert f"synced: added item 160001 (imp/160001-a) to {REPO}" in out and f"synced: added item 160001 (imp/160001-b) to {OTHER}" in out


def test_a_repo_with_no_suite_is_skipped(queue: Queue, repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    suite(queue, REPO)
    other = second_repo(queue)
    branch(repo, "imp/160001-a", "a.txt")
    branch(other, "imp/160001-b", "b.txt")
    item_file(queue, "20261213160001", f"imp, misk, other, build-test-todo")

    show(queue, capsys)

    assert [each["repo"] for each in waiting(queue)] == [REPO]


@pytest.mark.parametrize("tag", ["test-todo", "code-doing", "build-test-done"])
def test_an_item_that_moves_on_or_back_is_dropped(queue: Queue, repo: Path, capsys: pytest.CaptureFixture[str], tag: str) -> None:
    suite(queue, REPO)
    branch(repo, "imp/160001-a", "a.txt")
    path = item_file(queue, "20261213160001", f"imp, misk, build-test-todo")
    show(queue, capsys)
    assert len(waiting(queue)) == 1

    path.write_text(path.read_text(encoding="utf-8").replace("build-test-todo", tag), encoding="utf-8")
    out = show(queue, capsys)

    assert waiting(queue) == []
    assert f"synced: dropped item 160001 from {REPO}: no longer at build-test-todo" in out
    assert "no branch waits" in out


def test_an_item_that_loses_the_repo_tag_is_dropped(queue: Queue, repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    suite(queue, REPO)
    branch(repo, "imp/160001-a", "a.txt")
    path = item_file(queue, "20261213160001", f"imp, misk, build-test-todo")
    show(queue, capsys)

    path.write_text(path.read_text(encoding="utf-8").replace("misk", "elsewhere"), encoding="utf-8")
    show(queue, capsys)

    assert waiting(queue) == []


def test_an_item_in_a_running_candidate_stays_whatever_its_file_says(queue: Queue, repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    suite(queue, REPO)
    branch(repo, "imp/160001-a", "a.txt")
    path = item_file(queue, "20261213160001", f"imp, misk, build-test-todo")
    code, planned = plan(queue, capsys)
    assert code == 0 and planned["state"] == "go"

    folder = queue.macro / ".macrospace" / "queues" / "candidates" / REPO
    folder.mkdir(parents=True)
    (folder / "request.json").write_text(json.dumps({"id": "r1", "main": planned["main"], "entries": planned["entries"], "time": time.time()}), encoding="utf-8")
    path.write_text(path.read_text(encoding="utf-8").replace("build-test-todo", "test-todo"), encoding="utf-8")

    out = show(queue, capsys)

    assert [each["item"] for each in waiting(queue)] == ["160001"]
    assert "dropped" not in out


def test_a_second_sync_adds_nothing_and_keeps_the_first_wait_time(queue: Queue, repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    suite(queue, REPO)
    branch(repo, "imp/160001-a", "a.txt")
    item_file(queue, "20261213160001", f"imp, misk, build-test-todo")
    show(queue, capsys)
    first = waiting(queue)

    out = show(queue, capsys)

    assert waiting(queue) == first
    assert "synced" not in out


def test_an_item_with_no_branch_or_two_is_skipped_and_the_rest_sync(queue: Queue, repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    suite(queue, REPO)
    branch(repo, "imp/160002-a", "a.txt")
    branch(repo, "imp/160003-a", "b.txt")
    branch(repo, "imp/160003-b", "c.txt")
    branch(repo, "imp/160004-a", "d.txt")
    for stamp in ("20261213160001", "20261213160002", "20261213160003", "20261213160004"):
        item_file(queue, stamp, f"imp, misk, build-test-todo")

    show(queue, capsys)

    assert sorted(each["item"] for each in waiting(queue)) == ["160002", "160004"]


def test_a_hand_added_item_with_no_backlog_file_or_no_backlog_stays(queue: Queue, repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    suite(queue, REPO)
    branch(repo, "imp/160001-a", "a.txt")
    assert queue.run("eng", "candidate-add", "160001") == 0

    show(queue, capsys)
    assert len(waiting(queue)) == 1

    item_file(queue, "20261213999999", f"imp, misk, build-test-todo")
    show(queue, capsys)
    assert len(waiting(queue)) == 1


def test_a_hostile_backlog_is_refused_and_the_others_still_sync(queue: Queue, repo: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    suite(queue, REPO)
    for number in range(1, 8):
        branch(repo, f"imp/16000{number}-a", f"{number}.txt")

    item_file(queue, "20261213160001", f"imp, misk, build-test-todo")
    item_file(queue, "20261213160002", "imp, ../x, build-test-todo")
    item_file(queue, "20261213160003", f"imp, build-test-todo", body="branch: evil\nrepo: elsewhere\n")
    item_file(queue, "2026121316abcd", f"imp, misk, build-test-todo")
    item_file(queue, "20261213160005", f"imp, misk, build-test-todo", name="big", body="pad: " + "x" * 70000 + "\n")
    target = tmp_path / "outside.md"
    target.write_text(f"---\ntags: [imp, misk, build-test-todo]\n---\n", encoding="utf-8")
    (queue.macro / BACKLOG / "20261213160006-link.md").symlink_to(target)
    (queue.macro / BACKLOG / "20261213160007-dir.md").mkdir()
    (queue.macro / BACKLOG / "_index.md").write_text(f"---\ntags: [misk, build-test-todo]\n---\n", encoding="utf-8")

    show(queue, capsys)

    assert [each["item"] for each in waiting(queue)] == ["160001"]


def test_an_unreadable_file_does_not_drop_an_item_that_waits(queue: Queue, repo: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    suite(queue, REPO)
    branch(repo, "imp/160001-a", "a.txt")
    path = item_file(queue, "20261213160001", f"imp, misk, build-test-todo")
    show(queue, capsys)

    path.unlink()
    path.symlink_to(tmp_path)

    out = show(queue, capsys)

    assert len(waiting(queue)) == 1 and "dropped" not in out


def test_the_branch_comes_from_the_repo_and_never_the_file(queue: Queue, repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    suite(queue, REPO)
    branch(repo, "imp/160001-a", "a.txt")
    item_file(queue, "20261213160001", f"imp, misk, build-test-todo", body="branch: main\n")

    show(queue, capsys)

    assert [each["branch"] for each in waiting(queue)] == ["imp/160001-a"]


def test_a_branch_name_that_is_not_plain_is_not_added(queue: Queue, repo: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    suite(queue, REPO)
    branch(repo, "imp/160001-a", "a.txt")
    item_file(queue, "20261213160001", f"imp, misk, build-test-todo")
    monkeypatch.setattr(_candidate.Waiting, "is_plain", lambda self: False)

    show(queue, capsys)

    assert waiting(queue) == []


def test_a_sync_writes_only_under_the_candidates_folder_and_never_the_backlog(queue: Queue, repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    suite(queue, REPO)
    branch(repo, "imp/160001-a", "a.txt")
    path   = item_file(queue, "20261213160001", f"imp, misk, build-test-todo")
    before = path.read_bytes()

    show(queue, capsys)

    assert path.read_bytes() == before
    assert sorted(each.name for each in (queue.macro / BACKLOG).iterdir()) == [path.name]


def settle(queue: Queue, capsys: pytest.CaptureFixture[str], **fields: object) -> None:
    """
    Plan the item in, write the supervisor's request, give the worker's result and report it
    """
    code, planned = plan(queue, capsys)
    assert code == 0 and planned["state"] == "go"

    folder = queue.macro / ".macrospace" / "queues" / "candidates" / REPO
    folder.mkdir(parents=True)
    (folder / "request.json").write_text(json.dumps({"id": "r1", "main": planned["main"], "entries": planned["entries"], "time": time.time()}), encoding="utf-8")
    result = queue.macro / ".macrospace" / "candidates" / REPO
    result.mkdir(parents=True, exist_ok=True)
    (result / "result.json").write_text(json.dumps({"id": "r1", "result": "passed", "merged": [], "conflicts": [], "failed": None, "output": "", **fields}), encoding="utf-8")
    capsys.readouterr()
    assert queue.run(SUPERVISOR, "candidate-report", "--repo", REPO) == 0


def retag(path: Path, old: str, new: str) -> None:
    path.write_text(path.read_text(encoding="utf-8").replace(old, new), encoding="utf-8")


def test_a_settled_item_is_not_added_back_until_its_file_leaves_build_test_todo(queue: Queue, repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    suite(queue, REPO)
    branch(repo, "imp/160001-a", "a.txt")
    path = item_file(queue, "20261213160001", f"imp, misk, build-test-todo")
    settle(queue, capsys, merged=["160001"])
    assert waiting(queue) == []

    out = show(queue, capsys)
    assert waiting(queue) == [] and out == "no branch waits\n"

    retag(path, "build-test-todo", "test-todo")
    show(queue, capsys)
    retag(path, "test-todo", "build-test-todo")
    out = show(queue, capsys)

    assert [each["item"] for each in waiting(queue)] == ["160001"] and "synced: added item 160001" in out


@pytest.mark.parametrize("fields", [{"result": "failed", "failed": "160001"}, {"result": "conflict", "conflicts": [{"item": "160001", "blockers": []}]}])
def test_a_failed_or_conflicting_item_is_not_tried_again_before_it_is_moved(queue: Queue, repo: Path, capsys: pytest.CaptureFixture[str], fields: dict) -> None:
    suite(queue, REPO)
    branch(repo, "imp/160001-a", "a.txt")
    item_file(queue, "20261213160001", f"imp, misk, build-test-todo")
    settle(queue, capsys, **fields)

    show(queue, capsys)

    assert waiting(queue) == []


def test_the_settled_file_is_read_as_untrusted_data(queue: Queue, repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    suite(queue, REPO)
    branch(repo, "imp/160001-a", "a.txt")
    item_file(queue, "20261213160001", f"imp, misk, build-test-todo")
    folder = queue.macro / ".macrospace" / "queues" / "candidates"
    folder.mkdir(parents=True)
    (folder / "candidates-settled.json").write_text(json.dumps([["fx-misk"], [1, 2], ["../x", "1"], ["fx-misk", "abc"], "x", ["fx-other", "160009"]]), encoding="utf-8")

    show(queue, capsys)

    assert [each["item"] for each in waiting(queue)] == ["160001"]


def test_a_half_written_file_leaves_a_waiting_item_alone(queue: Queue, repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    suite(queue, REPO)
    branch(repo, "imp/160001-a", "a.txt")
    path = item_file(queue, "20261213160001", f"imp, misk, build-test-todo")
    show(queue, capsys)

    for text in ("", "no front matter\n", "---\ntitle: x\n---\n"):
        path.write_text(text, encoding="utf-8")
        out = show(queue, capsys)

        assert len(waiting(queue)) == 1 and "dropped" not in out


def test_a_bad_config_toml_of_one_repo_does_not_stop_the_sync(queue: Queue, repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    suite(queue, REPO, OTHER, "fx-gone")
    other = second_repo(queue)
    (other / ".microspace" / "config.toml").write_text("[mail\n", encoding="utf-8")
    branch(repo, "imp/160001-a", "a.txt")
    item_file(queue, "20261213160001", f"imp, misk, other, build-test-todo")

    show(queue, capsys)

    assert [each["repo"] for each in waiting(queue)] == [REPO]


def test_a_tick_syncs_first_and_says_the_candidate_is_ready_with_synced_lines_only_on_stderr(queue: Queue, repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    suite(queue, REPO)
    branch(repo, "imp/160001-a", "a.txt")
    item_file(queue, "20261213160001", "imp, misk, build-test-todo")
    capsys.readouterr()

    assert queue.run("eng", "tick") == 0
    seen = capsys.readouterr()

    assert seen.out == f"candidate ready: {REPO}\n"
    assert f"synced: added item 160001 (imp/160001-a) to {REPO}" in seen.err


def test_a_tick_with_no_suite_or_a_bad_candidates_toml_syncs_nothing(queue: Queue, repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    branch(repo, "imp/160001-a", "a.txt")
    item_file(queue, "20261213160001", "imp, misk, build-test-todo")

    assert queue.run("eng", "tick") == 0
    assert waiting(queue) == []

    settings(queue, "min-branches = 0\n")
    capsys.readouterr()

    assert queue.run("eng", "tick") == 0
    assert waiting(queue) == [] and capsys.readouterr().out == ""


@pytest.mark.parametrize("error", [subprocess.TimeoutExpired("git", 120), OSError("no git"), SystemExit("ERROR: broken"), ValueError("bad")])
def test_a_failing_sync_does_not_stop_the_ticks_grants(queue: Queue, repo: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], error: BaseException) -> None:
    suite(queue, REPO)
    branch(repo, "imp/160001-a", "a.txt")
    item_file(queue, "20261213160001", "imp, misk, build-test-todo")
    queue.run("a", "claim", "1", "--size", "2")
    queue.run("b", "claim", "2")
    queue.heat = 2
    queue.run("a", "free")
    queue.heat = 0

    def broken(root: Path, branch: str) -> bool:
        raise error

    monkeypatch.setattr(_candidate, "has_branch", broken)
    capsys.readouterr()

    assert queue.run("z", "tick") == 0
    assert "sync failed" in capsys.readouterr().err
    assert queue.holders() == ["b"]


def test_two_files_of_one_item_with_one_unreadable_leave_it_alone(tmp_path: Path) -> None:
    good = tmp_path / "20261213160001-a.md"
    good.write_text("---\ntags: [x, build-test-todo]\n---\n", encoding="utf-8")
    (tmp_path / "20261214160001-b.md").symlink_to(good)

    assert _candidate.read_backlog(tmp_path) == {"160001": None}


def test_the_files_of_one_item_add_their_tags_and_a_file_without_front_matter_or_tags_is_none(tmp_path: Path) -> None:
    (tmp_path / "20261213160001-a.md").write_text("---\ntags: [x, Bad Tag, build-test-todo]\n---\n", encoding="utf-8")
    (tmp_path / "20261214160001-b.md").write_text("---\ntags: [y]\n---\n", encoding="utf-8")
    (tmp_path / "20261213160002-c.md").write_text("---\ntitle: c\n---\n", encoding="utf-8")
    (tmp_path / "20261213160003-d.md").write_text("no front matter\n", encoding="utf-8")
    (tmp_path / "20261213160004-e.md").write_bytes(b"\xff\xfe")

    assert _candidate.read_backlog(tmp_path) == {"160001": ["x", "build-test-todo", "y"], "160002": None, "160003": None, "160004": None}


def test_a_missing_backlog_folder_is_none(tmp_path: Path) -> None:
    assert _candidate.read_backlog(tmp_path / "gone") is None
