import json
import os
import runpy
import subprocess
import sys

from pathlib import Path

import pytest

from conftest import SCRIPTS_DIR

from test_build_queue           import Queue, queue  # noqa: F401
from test_build_queue_candidate import REPO, SUPERVISOR, answer, branch, git, plan, repo, report, settings, waiting  # noqa: F401
from test_build_queue_sync      import item_file, show, suite


def two(queue: Queue, repo: Path) -> None:
    """
    Two items at build-test-todo, each with a branch, and the suite on
    """
    suite(queue, REPO)

    for number in ("160001", "160002"):
        branch(repo, f"imp/{number}-a", f"{number}.txt")
        item_file(queue, f"20261213{number}", "imp, misk, build-test-todo")


def test_an_item_the_queue_does_not_admit_is_not_added(queue: Queue, repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    two(queue, repo)
    queue.admitted = "160002\n"

    show(queue, capsys)

    assert [each["item"] for each in waiting(queue)] == ["160002"]


def test_the_sync_asks_the_installed_queues_tool_from_arch_for_the_ids_build_test_would_start(queue: Queue, repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    two(queue, repo)

    show(queue, capsys)

    arch = queue.macro / "fx-agents-arch"
    tool = queue.home / ".config" / "fx-agents" / "reported-scripts.local" / "queues.py"

    assert queue.queues_calls[0] == [sys.executable, "-I", str(tool), "--command", "next", "--args", json.dumps(["build-test", "--entrance"])]
    assert queue.queues_kwargs[0]["cwd"] == arch and queue.queues_kwargs[0]["env"]["MICA_MICROSPACE_ROOT"] == str(arch)
    assert queue.queues_kwargs[0]["timeout"] == 20


def test_a_waiting_item_is_dropped_when_it_stops_qualifying_and_a_held_one_is_not(queue: Queue, repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    two(queue, repo)
    show(queue, capsys)
    assert [each["item"] for each in waiting(queue)] == ["160001", "160002"]

    folder = queue.macro / ".macrospace" / "queues" / "candidates" / REPO
    folder.mkdir(parents=True)
    (folder / "request.json").write_text(json.dumps({"id": "r1", "main": "x", "entries": [{"item": "160002", "branch": "imp/160002-a"}], "time": 1}), encoding="utf-8")
    (queue.macro / ".macrospace" / "queues" / "candidates" / "candidates-running.json").write_text(json.dumps({REPO: os.getpid()}), encoding="utf-8")
    queue.admitted = "\n"

    out = show(queue, capsys)

    assert [each["item"] for each in waiting(queue)] == ["160002"]
    assert f"synced: dropped item 160001 from {REPO}: build-test would not let it start" in out


@pytest.mark.parametrize("answer, code", [("160001\nnot an id\n", 0), ("160001 (high)\n", 0), ("the queue is off", 1), (OSError("gone"), 0), (subprocess.TimeoutExpired("queues", 20), 0)])
def test_a_failed_or_unreadable_call_adds_nothing_and_drops_nothing(queue: Queue, repo: Path, capsys: pytest.CaptureFixture[str], answer: object, code: int) -> None:
    two(queue, repo)
    show(queue, capsys)
    before = waiting(queue)
    item_file(queue, "20261213160003", "imp, misk, build-test-todo")
    branch(repo, "imp/160003-a", "160003.txt")
    queue.admitted, queue.admitted_code = answer, code

    capsys.readouterr()
    assert queue.run("eng", "candidate-show") == 0
    seen = capsys.readouterr()

    assert waiting(queue) == before
    assert "nothing added or dropped" in seen.err


def planned(queue: Queue, repo: Path, capsys: pytest.CaptureFixture[str], limit: str | None) -> tuple[int, dict]:
    """
    Three items at three priorities waiting, and the plan taken at build-test's limit
    """
    suite(queue, REPO)

    for number, priority in (("160001", "low"), ("160002", "immediate"), ("160003", "high")):
        branch(repo, f"imp/{number}-a", f"{number}.txt")
        item_file(queue, f"20261213{number}", "imp, misk, build-test-todo", body=f"priority: {priority}\n")

    queue.build_test_limit(limit)
    return plan(queue, capsys)


def test_a_run_takes_at_most_build_tests_limit_highest_priority_first(queue: Queue, repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    code, taken = planned(queue, repo, capsys, "2")

    assert code == 0 and [each["item"] for each in taken["entries"]] == ["160002", "160003"]
    assert [each["item"] for each in waiting(queue)] == ["160001", "160002", "160003"]


def test_a_changed_limit_changes_the_plan(queue: Queue, repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    code, taken = planned(queue, repo, capsys, "1")

    assert code == 0 and [each["item"] for each in taken["entries"]] == ["160002"]


def test_a_limit_of_none_caps_nothing(queue: Queue, repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    code, taken = planned(queue, repo, capsys, '"none"')

    assert code == 0 and [each["item"] for each in taken["entries"]] == ["160002", "160003", "160001"]


@pytest.mark.parametrize("limit", [None, "0", '"many"', "true"])
def test_an_unreadable_limit_makes_the_plan_refuse(queue: Queue, repo: Path, capsys: pytest.CaptureFixture[str], limit: str | None) -> None:
    code, taken = planned(queue, repo, capsys, limit)

    assert code != 0 and taken == {}


@pytest.mark.parametrize("text", ["[build-test]\nopen-for = \"top\"\n", "[build-test", "limit = 5\n"])
def test_a_queues_file_without_build_tests_limit_makes_the_plan_refuse(queue: Queue, repo: Path, capsys: pytest.CaptureFixture[str], text: str) -> None:
    suite(queue, REPO)
    branch(repo, "imp/160001-a", "a.txt")
    item_file(queue, "20261213160001", "imp, misk, build-test-todo")
    (queue.macro / "fx-agents-arch" / "docs" / "queues" / "queues.toml").write_text(text, encoding="utf-8")

    code, taken = plan(queue, capsys)

    assert code != 0 and taken == {}


def probe(queue: Queue) -> None:
    """
    The repo has a probe line and no suite
    """
    settings(queue, f'min-branches = 1\nmax-minutes = 30\n[repo.{REPO}]\nminutes = 60\nprobe = ["suite", "--probe"]\n')


def ticked(queue: Queue, capsys: pytest.CaptureFixture[str]) -> str:
    capsys.readouterr()
    assert queue.run(SUPERVISOR, "tick") == 0
    return capsys.readouterr().out


def probed(queue: Queue) -> dict:
    path = queue.macro / ".macrospace" / "queues" / "candidates" / "candidates-probed.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}


def requested(queue: Queue, main: str) -> None:
    """
    The supervisor's request for a probe: no entries
    """
    folder = queue.macro / ".macrospace" / "queues" / "candidates" / REPO
    folder.mkdir(parents=True)
    (folder / "request.json").write_text(json.dumps({"id": "r1", "main": main, "entries": [], "time": 1}), encoding="utf-8")


def test_a_probe_repo_is_planned_with_no_entries_and_the_probe_as_its_suite(queue: Queue, repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    probe(queue)

    code, planned = plan(queue, capsys)

    assert code == 0
    assert planned == {"state": "go", "repo": REPO, "main": git(repo, "rev-parse", "main"), "suite": ["suite", "--probe"], "minutes": 60, "entries": []}


def test_a_repo_with_neither_a_suite_nor_a_probe_is_not_planned(queue: Queue, repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    settings(queue, f"min-branches = 1\nmax-minutes = 30\n[repo.{REPO}]\nminutes = 60\n")

    code, planned = plan(queue, capsys)

    assert code != 0 and planned == {}


def test_a_bad_probe_line_is_refused(queue: Queue, repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    settings(queue, f'min-branches = 3\nmax-minutes = 30\n[repo.{REPO}]\nminutes = 60\nprobe = "suite"\n')

    code, planned = plan(queue, capsys)

    assert code != 0 and planned == {}


def test_the_sync_adds_no_item_to_a_probe_repo(queue: Queue, repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    probe(queue)
    branch(repo, "imp/160001-a", "a.txt")
    item_file(queue, "20261213160001", "imp, misk, build-test-todo")

    show(queue, capsys)

    assert waiting(queue) == []


def test_a_probe_repo_is_ready_until_it_is_probed_and_again_when_main_moves(queue: Queue, repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    probe(queue)
    assert ticked(queue, capsys) == f"candidate ready: {REPO}\n"

    main = plan(queue, capsys)[1]["main"]
    requested(queue, main)
    answer(queue)
    code, _ = report(queue, capsys)

    assert code == 0 and probed(queue) == {REPO: main}
    assert ticked(queue, capsys) == ""

    (repo / "later.txt").write_text("later\n", encoding="utf-8")
    git(repo, "add", ".")
    git(repo, "commit", "-m", "later")

    assert ticked(queue, capsys) == f"candidate ready: {REPO}\n"


def test_a_failed_probe_holds_the_repo_and_release_lifts_both_holds(queue: Queue, repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    probe(queue)
    main = plan(queue, capsys)[1]["main"]
    requested(queue, main)
    answer(queue, result="main-failed")
    report(queue, capsys)

    assert probed(queue) == {REPO: main} and ticked(queue, capsys) == ""
    assert queue.run("eng", "candidate-release", "--repo", REPO) == 0

    assert probed(queue) == {} and ticked(queue, capsys) == f"candidate ready: {REPO}\n"


def test_a_probe_with_no_result_is_tried_again(queue: Queue, repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    probe(queue)
    requested(queue, plan(queue, capsys)[1]["main"])
    report(queue, capsys)

    assert probed(queue) == {}
    assert ticked(queue, capsys) == f"candidate ready: {REPO}\n"


def test_a_settled_item_stays_settled_while_it_is_not_admitted_and_is_not_added_back(queue: Queue, repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    two(queue, repo)
    folder = queue.macro / ".macrospace" / "queues" / "candidates"
    folder.mkdir(parents=True)
    (folder / "candidates-settled.json").write_text(json.dumps([[REPO, "160001"]]), encoding="utf-8")
    queue.admitted = "160002\n"
    show(queue, capsys)

    queue.admitted = None
    show(queue, capsys)

    assert [each["item"] for each in waiting(queue)] == ["160002"]
    assert json.loads((folder / "candidates-settled.json").read_text(encoding="utf-8")) == [[REPO, "160001"]]


def test_the_installed_queues_tool_path_matches_the_queue_codes_own() -> None:
    sys.path.insert(0, str(Path(__file__).parent.parent.parent / "release" / "user" / "local-reported-scripts"))
    import _queues

    assert Path.home() / runpy.run_path(str(SCRIPTS_DIR / "build-queue.py"))["QUEUES_TOOL"] == _queues.INSTALLED / "queues.py"
