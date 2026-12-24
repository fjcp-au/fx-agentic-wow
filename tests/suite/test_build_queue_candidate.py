import json
import os
import subprocess
import time

from pathlib import Path

import pytest

import _candidate

from test_build_queue import Queue, queue  # noqa: F401


REAL_POPEN = subprocess.Popen
REAL_RUN_  = subprocess.run
REPO       = "fx-misk"


def REAL_RUN(cmd: list[str], **kwargs: object) -> subprocess.CompletedProcess[str]:
    """
    A real subprocess.run, whatever the queue fixture has patched
    """
    fake = subprocess.Popen
    subprocess.Popen = REAL_POPEN

    try:
        return REAL_RUN_(cmd, **kwargs)
    finally:
        subprocess.Popen = fake


def git(root: Path, *args: str) -> str:
    done = REAL_RUN(["git", "-c", "user.name=t", "-c", "user.email=t@t", "-C", str(root), *args], capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    return done.stdout.strip()


@pytest.fixture
def repo(queue: Queue) -> Path:
    """
    The misk repo as a real git repo with a main branch holding one file, and the queue's fakes let git through
    """
    root = queue.macro / REPO
    git(root, "init", "-b", "main")
    (root / ".gitignore").write_text("worktrees/\n.microspace/\n", encoding="utf-8")
    (root / "shared.txt").write_text("base\n", encoding="utf-8")
    git(root, "add", ".")
    git(root, "commit", "-m", "base")

    fake = subprocess.run

    def through(cmd: list[str], **kwargs: object) -> subprocess.CompletedProcess[str]:
        return REAL_RUN(cmd, **kwargs) if cmd[0] == "git" else fake(cmd, **kwargs)

    queue.monkeypatch.setattr(subprocess, "run", through)
    return root


def branch(root: Path, name: str, file: str, text: str = "x\n") -> None:
    git(root, "switch", "-c", name, "main")
    (root / file).write_text(text, encoding="utf-8")
    git(root, "add", file)
    git(root, "commit", "-m", name)
    git(root, "switch", "main")


def settings(queue: Queue, text: str) -> None:
    """
    Write candidates.toml
    """
    (queue.macro / ".macrospace" / "queues" / "candidates.toml").write_text(text, encoding="utf-8")


def waiting(queue: Queue) -> list[dict]:
    path = queue.macro / ".macrospace" / "queues" / "candidates" / "candidates-waiting.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else []


def results(queue: Queue) -> list[dict]:
    path = queue.macro / ".macrospace" / "queues" / "candidates" / "candidates.jsonl"
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def ready(queue: Queue, repo: Path, *names: str) -> None:
    """
    One branch per name, each adding its own file, waiting for a candidate that is ready at once
    """
    settings(queue, f'min-branches = 1\nmax-minutes = 30\n[repo.{REPO}]\nminutes = 60\nsuite = ["suite", "--all"]\n')

    for number, name in enumerate(names, start=1):
        branch(repo, name, f"{name}.txt")
        assert queue.run("eng", "candidate-add", f"16000{number}", "--branch", name) == 0


def test_add_refuses_an_unknown_branch_and_a_missing_item(queue: Queue, repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert queue.run("eng", "candidate-add", "164848", "--branch", "nosuch") == 1
    assert "has no branch nosuch" in capsys.readouterr().err
    assert queue.run("eng", "candidate-add", "none", "--branch", "main") == 1
    assert queue.run("eng", "candidate-add", "164848") == 1
    assert waiting(queue) == []


def test_adding_an_item_again_replaces_its_branch(queue: Queue, repo: Path) -> None:
    branch(repo, "b1", "b1.txt")
    branch(repo, "b2", "b2.txt")
    queue.run("eng", "candidate-add", "1", "--branch", "b1")
    queue.run("eng", "candidate-add", "1", "--branch", "b2")

    assert [each["branch"] for each in waiting(queue)] == ["b2"]


def test_show_with_nothing_waiting(queue: Queue, repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    queue.run("eng", "candidate-show")
    assert capsys.readouterr().out == "no branch waits\n"


@pytest.mark.parametrize("text", ["min-branches = 0\n", "min-branches = [", "[repo.fx-misk]\nsuite = \"cargo test\"\n", "[repo]\nfx-misk = 3\n"])
def test_a_bad_settings_file_is_refused(queue: Queue, repo: Path, text: str) -> None:
    branch(repo, "b1", "b1.txt")
    settings(queue, text)

    assert queue.run("eng", "candidate-add", "1", "--branch", "b1") == 1
    assert waiting(queue) == []


def test_tick_says_which_repos_have_a_candidate_ready_and_starts_nothing(queue: Queue, repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    branch(repo, "b1", "b1.txt")
    queue.run("eng", "candidate-add", "160001", "--branch", "b1")
    capsys.readouterr()

    assert queue.run("eng", "tick") == 0
    assert capsys.readouterr().out == ""

    settings(queue, f'min-branches = 1\nmax-minutes = 30\n[repo.{REPO}]\nminutes = 60\nsuite = ["suite"]\n')
    assert queue.run("eng", "tick") == 0
    assert capsys.readouterr().out == f"candidate ready: {REPO}\n"
    assert queue.ran == []

    marks = queue.macro / ".macrospace" / "queues" / "candidates" / "candidates-running.json"
    marks.write_text(json.dumps({REPO: os.getpid()}), encoding="utf-8")
    assert queue.run("eng", "tick") == 0
    assert capsys.readouterr().out == ""


def test_tick_survives_a_bad_settings_file(queue: Queue, repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    settings(queue, "min-branches = 0\n")
    capsys.readouterr()

    assert queue.run("eng", "tick") == 0
    assert "candidates.toml" in capsys.readouterr().err


def moves(queue: Queue) -> list[str]:
    """
    The lines of the mails to coord-code that name items to move
    """
    return [line for address, body in queue.mail if address == "arch/coord-code" and "move these items" in body.lower() for line in body.splitlines() if line.startswith("- item")]


def test_an_item_added_again_keeps_the_time_it_began_to_wait(queue: Queue, repo: Path) -> None:
    ready(queue, repo, "b1")
    first = waiting(queue)[0]["added"]
    queue.run("eng", "candidate-add", "160001", "--branch", "b1")

    assert waiting(queue)[0]["added"] == first


def test_add_finds_the_one_branch_that_holds_the_item_id(queue: Queue, repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    branch(repo, "imp/160001-first", "a.txt")
    branch(repo, "imp/160002-one", "b.txt")
    branch(repo, "imp/160002-two", "c.txt")

    assert queue.run("lead", "candidate-add", "160001") == 0
    assert [(each["branch"], each["address"]) for each in waiting(queue)] == [("imp/160001-first", "misk/bli-160001-engineer")]

    capsys.readouterr()
    assert queue.run("lead", "candidate-add", "160002") == 1
    assert "imp/160002-one" in capsys.readouterr().err
    assert queue.run("lead", "candidate-add", "160003") == 1
    assert "160003" in capsys.readouterr().err


def test_a_symlinked_candidate_file_is_never_followed(queue: Queue, repo: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    branch(repo, "b1", "b1.txt")
    target = tmp_path / "victim"
    target.write_text("keep", encoding="utf-8")
    (queue.macro / ".macrospace" / "queues" / "candidates").mkdir()
    (queue.macro / ".macrospace" / "queues" / "candidates" / "candidates-waiting.json").symlink_to(target)

    assert queue.run("eng", "candidate-add", "1", "--branch", "b1") == 1

    assert "symlink" in capsys.readouterr().err
    assert target.read_text(encoding="utf-8") == "keep"


def test_a_symlinked_candidates_folder_is_refused(queue: Queue, repo: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    branch(repo, "b1", "b1.txt")
    (tmp_path / "target").mkdir()
    (queue.macro / ".macrospace" / "queues" / "candidates").symlink_to(tmp_path / "target")

    assert queue.run("eng", "candidate-add", "1", "--branch", "b1") == 1

    assert list((tmp_path / "target").iterdir()) == []


GOOD = {"item": "1", "repo": REPO, "branch": "b1", "address": "misk/bli-1-engineer", "added": 1}


@pytest.mark.parametrize("entry", [
    {**GOOD, "branch": "--upload-pack=x"},
    {**GOOD, "branch": "a/../b"},
    {**GOOD, "branch": "a.lock"},
    {**GOOD, "item": "x", "address": "misk/bli-x-engineer"},
    {**GOOD, "repo": "../x"},
    {**GOOD, "address": "misk/someone-else"},
    {"item": "1"},
    "not an entry",
], ids=["option", "dotdot", "bad-ref", "item", "repo", "address", "malformed", "not-a-dict"])
def test_an_unsafe_entry_in_the_waiting_file_is_dropped_with_a_warning_and_the_rest_is_kept(queue: Queue, repo: Path, entry: object, capsys: pytest.CaptureFixture[str]) -> None:
    (queue.macro / ".macrospace" / "queues" / "candidates").mkdir()
    (queue.macro / ".macrospace" / "queues" / "candidates" / "candidates-waiting.json").write_text(json.dumps([entry, GOOD]), encoding="utf-8")

    assert queue.run("eng", "candidate-show") == 0

    out, err = capsys.readouterr()
    assert "item 1 " in out and out.count("item ") == 1
    assert "dropped an entry with an unsafe or malformed name" in err


def test_a_symlinked_waiting_file_is_not_read(queue: Queue, repo: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    (tmp_path / "other.json").write_text(json.dumps([GOOD]), encoding="utf-8")
    (queue.macro / ".macrospace" / "queues" / "candidates").mkdir()
    (queue.macro / ".macrospace" / "queues" / "candidates" / "candidates-waiting.json").symlink_to(tmp_path / "other.json")

    assert queue.run("eng", "candidate-show") == 0

    out, err = capsys.readouterr()
    assert "no branch waits" in out and "is a symlink: not read" in err


def test_a_symlinked_lock_file_is_not_followed(queue: Queue, repo: Path, tmp_path: Path) -> None:
    branch(repo, "b1", "b1.txt")
    (queue.macro / ".macrospace" / "queues" / "candidates").mkdir()
    (queue.macro / ".macrospace" / "queues" / "candidates" / "candidates.lock").symlink_to(tmp_path / "victim")

    with pytest.raises(OSError):
        queue.run("eng", "candidate-add", "1", "--branch", "b1")

    assert not (tmp_path / "victim").exists()


@pytest.mark.parametrize("name", ["candidates-running.json", "candidates-main-failed.json", "candidates-waiting.json"])
@pytest.mark.parametrize("text", ["{not json", "[1, 2]", '"text"', '{"fx-misk": "x"}', '{"fx-misk": [1]}'], ids=["malformed", "list", "string", "bad-pid", "bad-sha"])
def test_a_bad_candidate_file_never_stops_a_tick(queue: Queue, repo: Path, capsys: pytest.CaptureFixture[str], name: str, text: str) -> None:
    ready(queue, repo, "b1")
    (queue.macro / ".macrospace" / "queues" / "candidates" / name).write_text(text, encoding="utf-8")
    capsys.readouterr()

    assert queue.run("eng", "tick") == 0

    assert "Traceback" not in capsys.readouterr().err


@pytest.mark.parametrize("name", ["candidates-running.json", "candidates-main-failed.json"])
def test_a_symlinked_candidate_file_is_not_read_by_a_tick(queue: Queue, repo: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str], name: str) -> None:
    ready(queue, repo, "b1")
    (tmp_path / "other.json").write_text(json.dumps({REPO: os.getpid()}), encoding="utf-8")
    (queue.macro / ".macrospace" / "queues" / "candidates" / name).symlink_to(tmp_path / "other.json")
    capsys.readouterr()

    assert queue.run("eng", "tick") == 0

    out, err = capsys.readouterr()
    assert f"candidate ready: {REPO}" in out and "is a symlink: not read" in err


def test_a_symlinked_candidates_folder_does_not_stop_a_tick(queue: Queue, repo: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    (queue.macro / ".macrospace" / "queues" / "candidates").symlink_to(tmp_path)

    assert queue.run("eng", "tick") == 0

    assert "is a symlink: refusing to use it" in capsys.readouterr().err


@pytest.mark.parametrize("added", ["x", None, True, [1]])
def test_an_entry_whose_added_is_not_a_number_is_dropped(queue: Queue, repo: Path, capsys: pytest.CaptureFixture[str], added: object) -> None:
    (queue.macro / ".macrospace" / "queues" / "candidates").mkdir()
    (queue.macro / ".macrospace" / "queues" / "candidates" / "candidates-waiting.json").write_text(json.dumps([{**GOOD, "added": added}]), encoding="utf-8")

    assert queue.run("eng", "tick") == 0

    assert "dropped an entry" in capsys.readouterr().err


@pytest.mark.parametrize("pid", [0, -1, 10**30])
def test_a_pid_out_of_range_in_the_running_file_is_ignored(queue: Queue, repo: Path, capsys: pytest.CaptureFixture[str], pid: int) -> None:
    ready(queue, repo, "b1")
    (queue.macro / ".macrospace" / "queues" / "candidates" / "candidates-running.json").write_text(json.dumps({REPO: pid}), encoding="utf-8")
    capsys.readouterr()

    assert queue.run("eng", "tick") == 0

    assert f"candidate ready: {REPO}" in capsys.readouterr().out


SUPERVISOR = "supervisor"


def plan(queue: Queue, capsys: pytest.CaptureFixture[str], *extra: str) -> tuple[int, dict]:
    """
    The candidate supervisor's plan call: its exit code and the JSON line it printed
    """
    capsys.readouterr()
    code = queue.run(SUPERVISOR, "candidate-plan", "--repo", REPO, *extra)
    out  = capsys.readouterr().out.strip().splitlines()
    return code, json.loads(out[-1]) if out else {}


def started(queue: Queue, repo: Path, capsys: pytest.CaptureFixture[str], *names: str) -> dict:
    """
    Branches waiting, the plan taken, and the supervisor's request written as it writes it
    """
    ready(queue, repo, *names)
    code, planned = plan(queue, capsys)
    assert code == 0 and planned["state"] == "go"

    folder = queue.macro / ".macrospace" / "queues" / "candidates" / REPO
    folder.mkdir(parents=True)
    (folder / "request.json").write_text(json.dumps({"id": "r1", "main": planned["main"], "entries": planned["entries"], "time": time.time() - 60}), encoding="utf-8")
    return planned


def answer(queue: Queue, **fields: object) -> None:
    """
    The worker's result file
    """
    folder = queue.macro / ".macrospace" / "candidates" / REPO
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "result.json").write_text(json.dumps({"id": "r1", "result": "passed", "merged": [], "conflicts": [], "failed": None, "output": "", **fields}), encoding="utf-8")


def report(queue: Queue, capsys: pytest.CaptureFixture[str]) -> tuple[int, str]:
    capsys.readouterr()
    code = queue.run(SUPERVISOR, "candidate-report", "--repo", REPO)
    return code, capsys.readouterr().out


def marks(queue: Queue) -> dict:
    path = queue.macro / ".macrospace" / "queues" / "candidates" / "candidates-running.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}


def test_a_plan_claims_the_slot_for_every_item_marks_the_repo_and_says_what_the_worker_needs(queue: Queue, repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    ready(queue, repo, "b1", "b2")

    code, planned = plan(queue, capsys)

    assert code == 0
    assert planned == {"state": "go", "repo": REPO, "main": git(repo, "rev-parse", "main"), "suite": ["suite", "--all"], "minutes": 60, "entries": [{"item": "160001", "branch": "b1"}, {"item": "160002", "branch": "b2"}]}
    [claim] = queue.claims()
    assert (claim["state"], claim["size"], claim["items"], claim["run"], claim["minutes"]) == ("held", 2, ["160001", "160002"], f"candidate {REPO}", 60)
    assert marks(queue) == {REPO: os.getppid()}


def test_a_repo_sets_its_own_minutes_for_the_claim_and_the_go_line(queue: Queue, repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    ready(queue, repo, "b1")
    settings(queue, f'min-branches = 1\nmax-minutes = 30\n[repo.{REPO}]\nsuite = ["suite"]\nminutes = 90\n')

    code, planned = plan(queue, capsys, "--minutes", "5")

    assert code == 0 and planned["minutes"] == 90 and queue.claims()[0]["minutes"] == 90


@pytest.mark.parametrize("minutes", ["0", "true", '"90"', "1.5"])
def test_a_repo_minutes_that_is_not_a_whole_number_of_1_or_more_is_refused(queue: Queue, repo: Path, minutes: str) -> None:
    branch(repo, "b1", "b1.txt")
    settings(queue, f'min-branches = 3\nmax-minutes = 30\n[repo.{REPO}]\nsuite = ["suite"]\nminutes = {minutes}\n')

    assert queue.run("eng", "candidate-add", "1", "--branch", "b1") == 1
    assert waiting(queue) == []


def test_plan_and_report_write_nothing_in_the_folder_the_sandbox_may_write(queue: Queue, repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    started(queue, repo, capsys, "b1")
    sandbox = queue.macro / ".macrospace" / "candidates"
    assert not sandbox.exists()
    answer(queue, merged=["160001"], result="main-failed")
    before = sorted(sandbox.rglob("*"))

    assert report(queue, capsys)[0] == 0

    assert sorted(sandbox.rglob("*")) == before == [sandbox / REPO, sandbox / REPO / "result.json"]
    assert queue.macro.joinpath(".macrospace", "queues", "candidates", "candidates-main-failed.json").is_file()

def test_a_second_plan_for_a_repo_is_refused_while_one_is_marked(queue: Queue, repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    ready(queue, repo, "b1")
    assert plan(queue, capsys)[0] == 0
    capsys.readouterr()

    assert queue.run(SUPERVISOR, "candidate-plan", "--repo", REPO) == 1

    assert f"a candidate run for {REPO} is already going (process {os.getppid()})" in capsys.readouterr().err


def test_a_mark_of_a_process_we_may_not_signal_still_counts(queue: Queue, repo: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch) -> None:
    ready(queue, repo, "b1")
    (queue.macro / ".macrospace" / "queues" / "candidates" / "candidates-running.json").write_text(json.dumps({REPO: 1}), encoding="utf-8")

    def refuse(pid: int, signal: int) -> None:
        raise PermissionError

    monkeypatch.setattr(os, "kill", refuse)

    assert queue.run(SUPERVISOR, "candidate-plan", "--repo", REPO) == 1
    assert "is already going (process 1)" in capsys.readouterr().err


def test_a_mark_of_a_gone_process_is_stale(queue: Queue, repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    ready(queue, repo, "b1")
    (queue.macro / ".macrospace" / "queues" / "candidates" / "candidates-running.json").write_text(json.dumps({REPO: 2**31 - 2}), encoding="utf-8")

    assert plan(queue, capsys)[1]["state"] == "go"
    assert marks(queue) == {REPO: os.getppid()}


def test_a_plan_waits_in_line_while_the_slot_is_busy_and_goes_when_it_is_granted(queue: Queue, repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    ready(queue, repo, "b1")
    assert queue.run("eng", "claim", "160099", "--size", "2") == 0

    assert plan(queue, capsys) == (0, {"state": "waiting"})
    assert marks(queue) == {}
    assert [(each["agent"].split("-", 4)[-1], each["state"]) for each in queue.claims()] == [("eng", "held"), (SUPERVISOR, "waiting")]

    assert [each["pid"] for each in queue.claims() if each["state"] == "waiting"] == [os.getppid()]
    assert queue.run("eng", "free") == 0
    assert not any("slot is free" in body for _, body in queue.mail)
    code, planned = plan(queue, capsys)

    assert (code, planned["state"]) == (0, "go")
    assert [(each["agent"].split("-", 4)[-1], each["state"]) for each in queue.claims()] == [(SUPERVISOR, "held")]


def test_a_plan_is_refused_for_a_repo_that_is_not_ready(queue: Queue, repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    settings(queue, f'min-branches = 3\nmax-minutes = 30\n[repo.{REPO}]\nminutes = 60\nsuite = ["suite"]\n')
    branch(repo, "b1", "b1.txt")
    queue.run("eng", "candidate-add", "160001", "--branch", "b1")
    capsys.readouterr()

    assert queue.run(SUPERVISOR, "candidate-plan", "--repo", REPO) == 1

    assert "no candidate yet: 1 of 3 branches wait" in capsys.readouterr().err
    assert not (queue.macro / ".macrospace" / "queues" / "builds.json").exists() and marks(queue) == {}


def test_a_plan_with_nothing_waiting_is_refused(queue: Queue, repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    settings(queue, f'min-branches = 1\nmax-minutes = 30\n[repo.{REPO}]\nminutes = 60\nsuite = ["suite"]\n')
    capsys.readouterr()

    assert queue.run(SUPERVISOR, "candidate-plan", "--repo", REPO) == 1
    assert f"no branch waits in {REPO}" in capsys.readouterr().err


def test_with_no_suite_configured_the_candidate_is_never_ready(queue: Queue, repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    settings(queue, "min-branches = 1\nmax-minutes = 30\n")
    branch(repo, "b1", "b1.txt")
    queue.run("eng", "candidate-add", "160001", "--branch", "b1")
    capsys.readouterr()

    assert queue.run(SUPERVISOR, "candidate-plan", "--repo", REPO) == 1
    assert f"no suite is configured for {REPO} in candidates.toml" in capsys.readouterr().err


@pytest.mark.parametrize("name", ["..", "/x", "nosuch", "a/b", "."])
def test_a_repo_must_be_a_folder_of_the_macrospace_with_a_microspace(queue: Queue, repo: Path, capsys: pytest.CaptureFixture[str], name: str) -> None:
    branch(repo, "b1", "b1.txt")
    (queue.macro / "plain").mkdir()
    capsys.readouterr()

    assert queue.run("eng", "candidate-add", "1", "--branch", "b1", "--repo", name) == 1

    for command in ("candidate-plan", "candidate-report", "candidate-release", "candidate-notify"):
        assert queue.run("eng", command, "--repo", name) == 1

    assert capsys.readouterr().err.count("--repo is a folder directly under the macrospace that has a .microspace") == 5
    assert waiting(queue) == []


def test_a_pass_drops_the_merged_items_frees_the_slot_and_mails_coord_code_what_to_move(queue: Queue, repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    started(queue, repo, capsys, "b1", "b2")
    answer(queue, merged=["160001", "160002"], output="all 40 passed")

    code, out = report(queue, capsys)

    assert code == 0 and "candidate passed: merged 160001,160002; conflicts none" in out
    assert waiting(queue) == [] and marks(queue) == {} and queue.claims() == []
    assert moves(queue) == ["- item 160001 to test-todo: branch b1 passed the fx-misk candidate's full suite", "- item 160002 to test-todo: branch b2 passed the fx-misk candidate's full suite"]
    assert [address for address, _ in queue.mail if "ended passed" in _] == ["arch/coord-code"]
    assert "all 40 passed" in queue.mail[-1][1] and "the build slot is freed" in queue.mail[-1][1]
    [line] = results(queue)
    assert (line["repo"], line["items"], line["merged"], line["conflicts"], line["result"]) == (REPO, ["160001", "160002"], ["160001", "160002"], [], "passed")
    assert 60 <= line["ran"] < 120


def test_a_failing_item_and_a_conflict_go_back_to_code_with_the_reason_and_the_rest_wait(queue: Queue, repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    started(queue, repo, capsys, "b1", "b2", "b3", "b4", "b5")
    answer(queue, result="failed", merged=["160001", "160002"], failed="160003", conflicts=[{"item": "160004", "blockers": ["main"]}, {"item": "160005", "blockers": ["160001"]}])

    assert report(queue, capsys)[0] == 0

    assert [each["item"] for each in waiting(queue)] == ["160001", "160002"]
    assert moves(queue) == ["- item 160004 to code-todo: branch b4 does not merge with main", "- item 160005 to code-todo: branch b5 does not merge with item 160001 (branch b1), which waited with it", "- item 160003 to code-todo: branch b3 failed the fx-misk candidate's full suite"]
    assert {address for address, _ in queue.mail} == {"arch/coord-code"}
    assert results(queue)[0]["failed"] == "160003" and results(queue)[0]["conflicts"] == ["160004", "160005"]


def test_a_branch_that_clashes_only_with_the_lot_says_so(queue: Queue, repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    started(queue, repo, capsys, "b1", "b2")
    answer(queue, result="conflict", conflicts=[{"item": "160002", "blockers": []}])

    assert report(queue, capsys)[0] == 0

    assert moves(queue) == ["- item 160002 to code-todo: branch b2 does not merge with the other waiting branches together"]


def test_a_blocker_that_has_left_the_waiting_list_is_still_named(queue: Queue, repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    started(queue, repo, capsys, "b1", "b2")
    path = queue.macro / ".macrospace" / "queues" / "candidates" / "candidates-waiting.json"
    path.write_text(json.dumps([each for each in waiting(queue) if each["item"] != "160001"]), encoding="utf-8")
    answer(queue, result="conflict", conflicts=[{"item": "160002", "blockers": ["160001"]}])

    assert report(queue, capsys)[0] == 0

    assert moves(queue) == ["- item 160002 to code-todo: branch b2 does not merge with item 160001 (branch gone), which waited with it"]


def test_a_main_that_fails_alone_blames_no_item_holds_the_repo_and_mails_coord_code_and_the_lead(queue: Queue, repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    planned = started(queue, repo, capsys, "b1", "b2")
    answer(queue, result="main-failed")

    assert report(queue, capsys)[0] == 0

    assert len(waiting(queue)) == 2 and moves(queue) == []
    assert [address for address, _ in queue.mail if "fails on main alone" in _ or "fails its own" in _] == ["arch/coord-code", "misk/lead-eng"]
    assert "- none" in queue.mail[-2][1] and "candidate-release" in queue.mail[-2][1]
    held = json.loads((queue.macro / ".macrospace" / "queues" / "candidates" / "candidates-main-failed.json").read_text(encoding="utf-8"))
    assert held == {REPO: planned["main"]}
    assert queue.run(SUPERVISOR, "candidate-plan", "--repo", REPO) == 1
    assert f"main failed its suite at {planned['main'][:10]}: fix main first" in capsys.readouterr().err

    queue.run("eng", "candidate-show")
    assert f"fx-misk: main failed its suite at {planned['main'][:10]}" in capsys.readouterr().out

    (repo / "shared.txt").write_text("fixed\n", encoding="utf-8")
    git(repo, "commit", "-am", "main moves")

    assert plan(queue, capsys)[1]["state"] == "go"


def test_the_hold_is_on_the_commit_the_candidate_was_built_on_and_a_pass_lifts_it(queue: Queue, repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    started(queue, repo, capsys, "b1")
    sha = git(repo, "rev-parse", "main")
    (repo / "shared.txt").write_text("moved\n", encoding="utf-8")
    git(repo, "commit", "-am", "main moves during the run")
    answer(queue, result="main-failed")
    report(queue, capsys)

    assert json.loads((queue.macro / ".macrospace" / "queues" / "candidates" / "candidates-main-failed.json").read_text(encoding="utf-8")) == {REPO: sha}
    assert plan(queue, capsys)[1]["state"] == "go"

    (queue.macro / ".macrospace" / "queues" / "candidates" / REPO / "request.json").write_text(json.dumps({"id": "r1", "main": "x", "entries": [{"item": "160001", "branch": "b1"}]}), encoding="utf-8")
    answer(queue, merged=["160001"])
    report(queue, capsys)

    assert json.loads((queue.macro / ".macrospace" / "queues" / "candidates" / "candidates-main-failed.json").read_text(encoding="utf-8")) == {}


def test_release_lifts_the_hold(queue: Queue, repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    started(queue, repo, capsys, "b1")
    answer(queue, result="main-failed")
    report(queue, capsys)
    assert queue.run(SUPERVISOR, "candidate-plan", "--repo", REPO) == 1
    capsys.readouterr()

    assert queue.run("eng", "candidate-release", "--repo", REPO) == 0

    assert f"{REPO}: the main-failed hold is lifted" in capsys.readouterr().out
    assert plan(queue, capsys)[1]["state"] == "go"


def test_a_run_with_no_result_ends_stopped_and_merges_and_drops_nothing(queue: Queue, repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    started(queue, repo, capsys, "b1", "b2")

    code, out = report(queue, capsys)

    assert code == 0 and "candidate stopped: merged none; conflicts none" in out
    assert len(waiting(queue)) == 2 and marks(queue) == {} and queue.claims() == []
    assert moves(queue) == []
    assert "ended stopped; the build slot is freed. Nothing was merged." in queue.mail[-1][1] and "- none" in queue.mail[-1][1]
    assert results(queue)[0]["result"] == "stopped"


def test_a_report_with_no_request_ends_stopped(queue: Queue, repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    ready(queue, repo, "b1")
    assert plan(queue, capsys)[0] == 0
    answer(queue, merged=["160001"])

    code, out = report(queue, capsys)

    assert code == 0 and "candidate stopped" in out
    assert len(waiting(queue)) == 1 and results(queue)[0]["ran"] == 0


@pytest.mark.parametrize("request_text", ["[1]", "{\"id\": 1, \"main\": \"x\", \"entries\": []}", "{\"id\": \"r1\", \"main\": 1, \"entries\": []}", "{\"id\": \"r1\", \"main\": \"x\", \"entries\": 3}"])
def test_a_request_that_is_not_shaped_as_one_is_not_trusted(queue: Queue, repo: Path, capsys: pytest.CaptureFixture[str], request_text: str) -> None:
    started(queue, repo, capsys, "b1")
    (queue.macro / ".macrospace" / "queues" / "candidates" / REPO / "request.json").write_text(request_text, encoding="utf-8")
    answer(queue, merged=["160001"])

    code, out = report(queue, capsys)

    assert code == 0 and "candidate stopped" in out and len(waiting(queue)) == 1


@pytest.mark.parametrize("fields", [
    {"id": "other"},
    {"result": "bogus"},
    {"result": 3},
    {"merged": ["160009"]},
    {"merged": "160001"},
    {"merged": [1]},
    {"conflicts": "x"},
    {"conflicts": ["x"]},
    {"conflicts": [{"item": "160009", "blockers": []}]},
    {"conflicts": [{"item": "160001", "blockers": "main"}]},
    {"conflicts": [{"item": "160001", "blockers": ["160009"]}]},
    {"conflicts": [{"item": "160001", "blockers": [3]}]},
    {"failed": "160009"},
    {"failed": ["160001"]},
    {"output": 3},
])
def test_a_result_that_does_not_match_the_request_is_not_trusted(queue: Queue, repo: Path, capsys: pytest.CaptureFixture[str], fields: dict) -> None:
    started(queue, repo, capsys, "b1")
    answer(queue, **fields)

    code, out = report(queue, capsys)

    assert code == 0 and "candidate stopped: merged none" in out
    assert len(waiting(queue)) == 1 and moves(queue) == []


def test_the_output_in_the_mail_is_cut(queue: Queue, repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    started(queue, repo, capsys, "b1")
    answer(queue, output="x" * 5000)

    report(queue, capsys)

    assert "x" * 2000 in queue.mail[-1][1] and "x" * 2001 not in queue.mail[-1][1]


@pytest.mark.parametrize("write", [
    lambda path: path.write_text("{", encoding="utf-8"),
    lambda path: path.write_text("[]", encoding="utf-8"),
    lambda path: path.write_bytes(b"\xff\xfe"),
    lambda path: path.write_text(" " * 70000 + "{}", encoding="utf-8"),
    lambda path: path.symlink_to("/etc/hosts"),
    lambda path: path.mkdir(),
])
def test_a_result_file_that_is_not_a_small_plain_json_file_is_not_trusted(queue: Queue, repo: Path, capsys: pytest.CaptureFixture[str], write: object) -> None:
    started(queue, repo, capsys, "b1")
    folder = queue.macro / ".macrospace" / "candidates" / REPO
    folder.mkdir(parents=True, exist_ok=True)
    write(folder / "result.json")

    code, out = report(queue, capsys)

    assert code == 0 and "candidate stopped" in out and len(waiting(queue)) == 1


def test_a_symlinked_repo_folder_is_not_read_for_the_result(queue: Queue, repo: Path, capsys: pytest.CaptureFixture[str], tmp_path: Path) -> None:
    started(queue, repo, capsys, "b1")
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    (elsewhere / "result.json").write_text(json.dumps({"id": "r1", "result": "passed", "merged": ["160001"], "conflicts": [], "failed": None, "output": ""}), encoding="utf-8")
    (queue.macro / ".macrospace" / "candidates").mkdir()
    (queue.macro / ".macrospace" / "candidates" / REPO).symlink_to(elsewhere)

    code, out = report(queue, capsys)

    assert code == 0 and "candidate stopped" in out and len(waiting(queue)) == 1


def test_a_report_drops_a_claim_that_was_asked_to_yield(queue: Queue, repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    started(queue, repo, capsys, "b1")
    path = queue.macro / ".macrospace" / "queues" / "builds.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    data["claims"][0]["yield_for"] = 1.0
    path.write_text(json.dumps(data), encoding="utf-8")
    answer(queue, merged=["160001"])

    assert report(queue, capsys)[0] == 0
    assert queue.claims() == []
    assert [each.get("exit", "none") for each in queue.events() if each["event"] == "free"] == [0]  # the script's claim is swept once its process is gone, so only the first free is logged


def test_a_repo_whose_main_cannot_be_read_is_not_planned_claimed_or_marked(queue: Queue, repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    ready(queue, repo, "b1")
    git(repo, "branch", "-m", "main", "trunk")

    capsys.readouterr()
    code = queue.run(SUPERVISOR, "candidate-plan", "--repo", REPO)

    assert code == 1
    assert not (queue.macro / ".macrospace" / "queues" / "builds.json").exists() and marks(queue) == {}
    assert f"cannot read main's sha in {REPO}" in capsys.readouterr().err


def test_an_item_added_again_with_a_new_branch_stays_waiting_when_the_old_branch_passed(queue: Queue, repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    started(queue, repo, capsys, "b1", "b2")
    branch(repo, "b1new", "b1new.txt")
    assert queue.run("eng", "candidate-add", "160001", "--branch", "b1new") == 0
    answer(queue, merged=["160001", "160002"])

    code, out = report(queue, capsys)

    assert code == 0 and "merged 160002" in out
    assert [(each["item"], each["branch"]) for each in waiting(queue)] == [("160001", "b1new")]
    assert moves(queue) == ["- item 160002 to test-todo: branch b2 passed the fx-misk candidate's full suite"]


def test_notify_mails_coord_code_how_often_the_candidate_failed_to_run(queue: Queue, repo: Path) -> None:
    assert queue.run(SUPERVISOR, "candidate-notify", "--repo", REPO, "--failures", "3") == 0

    [(address, body)] = queue.mail
    assert address == "arch/coord-code" and "failed to run 3 times in a row" in body


def test_the_candidate_log_keeps_14_days(queue: Queue, repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    started(queue, repo, capsys, "b1")
    path = queue.macro / ".macrospace" / "queues" / "candidates" / "candidates.jsonl"
    path.write_text(json.dumps({"ts": "2026-01-01T00:00:00+00:00", "repo": REPO}) + "\n", encoding="utf-8")
    answer(queue, merged=["160001"])

    assert report(queue, capsys)[0] == 0

    assert [each["repo"] for each in results(queue)] == [REPO] and results(queue)[0]["ts"] > "2026-12"


def test_the_report_gives_suites_and_slot_minutes_per_item_released(queue: Queue, repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    capsys.readouterr()
    queue.run("eng", "report", "--by", "candidate")
    assert capsys.readouterr().out == "no candidates in the last 7 days\n"

    started(queue, repo, capsys, "b1", "b2")
    answer(queue, merged=["160001", "160002"])
    report(queue, capsys)
    path = queue.macro / ".macrospace" / "queues" / "candidates" / "candidates.jsonl"
    path.write_text(json.dumps({**results(queue)[0], "ran": 120}) + "\n", encoding="utf-8")
    capsys.readouterr()

    assert queue.run("eng", "report", "--by", "candidate") == 0

    out = capsys.readouterr().out.splitlines()
    assert out[0] == "candidate log, last 7 days"
    assert out[2].split() == ["fx-misk", "1", "1", "2", "2.0", "1.0"]


def test_a_bad_line_or_a_symlink_in_the_log_is_skipped_by_the_report_and_the_next_report(queue: Queue, repo: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    started(queue, repo, capsys, "b1")
    path = queue.macro / ".macrospace" / "queues" / "candidates" / "candidates.jsonl"
    path.write_text("garbage\n[1]\n" + json.dumps({"ts": "x", "repo": REPO}) + "\n" + json.dumps({"ts": "2026-12-14T00:00:00+00:00", "repo": 3}) + "\n", encoding="utf-8")
    answer(queue, merged=["160001"])
    capsys.readouterr()

    assert queue.run("eng", "report", "--by", "candidate") == 0
    assert queue.run(SUPERVISOR, "candidate-report", "--repo", REPO) == 0

    assert capsys.readouterr().err.count("skipped a line that is not a run") >= 4
    assert [each["repo"] for each in results(queue)] == [REPO]

    path.unlink()
    (tmp_path / "log").write_text("", encoding="utf-8")
    path.symlink_to(tmp_path / "log")
    capsys.readouterr()

    assert queue.run("eng", "report", "--by", "candidate") == 0
    assert "is a symlink: not read" in capsys.readouterr().err


def test_the_candidate_clone_is_in_the_repos_folder_beside_the_workers_files(repo: Path) -> None:
    assert _candidate.checkout_of(repo) == repo.parent / ".macrospace" / "candidates" / REPO / "clone"


def test_a_folder_swapped_for_a_link_after_it_is_opened_is_still_read_from_the_folder_opened(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    base   = tmp_path / "candidates"
    folder = base / REPO
    folder.mkdir(parents=True)
    (folder / "result.json").write_text("mine", encoding="utf-8")
    evil = tmp_path / "evil"
    evil.mkdir()
    (evil / "result.json").write_text("forged", encoding="utf-8")
    real = os.open

    def swapping(path: object, flags: int, *args: object, **kwargs: object) -> int:
        descriptor = real(path, flags, *args, **kwargs)

        if path == REPO:
            folder.rename(base / "moved")
            folder.symlink_to(evil)

        return descriptor

    monkeypatch.setattr(os, "open", swapping)

    assert _candidate.read_plain(folder, "result.json", 100) == "mine"


def test_a_symlinked_candidates_folder_above_the_repo_folder_is_not_read(tmp_path: Path) -> None:
    (tmp_path / "real" / REPO).mkdir(parents=True)
    (tmp_path / "real" / REPO / "result.json").write_text("x", encoding="utf-8")
    (tmp_path / "candidates").symlink_to(tmp_path / "real")

    assert _candidate.read_plain(tmp_path / "candidates" / REPO, "result.json", 100) is None


def test_a_fifo_in_place_of_the_result_is_refused_without_waiting_for_a_writer(tmp_path: Path) -> None:
    os.mkfifo(tmp_path / "result.json")

    assert _candidate.read_plain(tmp_path, "result.json", 100) is None


def test_a_result_that_grows_past_the_cap_after_it_was_measured_is_refused(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    path = tmp_path / "result.json"
    path.write_text("x" * 50, encoding="utf-8")
    real = os.fstat

    def growing(descriptor: int) -> os.stat_result:
        info = real(descriptor)

        with path.open("a", encoding="utf-8") as more:
            more.write("y" * 200)

        return info

    monkeypatch.setattr(os, "fstat", growing)

    assert _candidate.read_plain(tmp_path, "result.json", 100) is None


@pytest.mark.parametrize(("fields", "code"), [
    ({"result": "passed", "merged": ["160001"]}, 0),
    ({"result": "failed", "failed": "160001"}, 1),
    ({"result": "main-failed"}, 1),
    ({"result": "flaky"}, 1),
    ({"result": "passed", "merged": [], "failed": "160001"}, 1),
    ({"result": "conflict"}, None),
    ({"result": "broken"}, None),
    ({"result": "stopped"}, None),
])
def test_the_first_free_of_a_candidate_run_carries_its_exit_code_and_the_second_none(queue: Queue, repo: Path, capsys: pytest.CaptureFixture[str], fields: dict, code: int | None) -> None:
    started(queue, repo, capsys, "b1")
    answer(queue, **fields)

    assert report(queue, capsys)[0] == 0

    frees = [each for each in queue.events() if each["event"] == "free"]
    assert [each.get("exit") for each in frees][:1] == [code]
    assert all("exit" not in each for each in frees[1:])


@pytest.mark.parametrize("text, setting", [
    ('max-minutes = 30\n', "min-branches"),
    ('min-branches = 1\n', "max-minutes"),
    ('min-branches = 1\nmax-minutes = 30\n[repo.fx-misk]\nsuite = ["suite"]\n', "minutes"),
    ('min-branches = 1\nmax-minutes = 30\n[repo.fx-misk]\nprobe = ["suite"]\n', "minutes"),
])
def test_a_missing_setting_stops_with_its_name_and_the_file_080247(tmp_path: Path, text: str, setting: str) -> None:
    path = tmp_path / "candidates.toml"
    path.write_text(text, encoding="utf-8")

    with pytest.raises(SystemExit, match=rf"candidates.toml: .*{setting} is not set"):
        _candidate.Settings.from_path(path)


def test_a_missing_settings_file_reads_as_empty_080247(tmp_path: Path) -> None:
    settings_ = _candidate.Settings.from_path(tmp_path / "candidates.toml")

    assert settings_.suites == {} and settings_.minutes == {}
