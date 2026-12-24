import os
import signal
import subprocess
import time

from pathlib import Path

import pytest

import _candidate
import _candidate_work

from _candidate import Waiting


def git(root: Path, *args: str) -> str:
    done = subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "-C", str(root), *args], capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    return done.stdout.strip()


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    """
    A real git repo in a macrospace folder, with a main branch holding one file
    """
    root = tmp_path / "macro" / "fx-misk"
    root.mkdir(parents=True)
    git(root, "init", "-b", "main")
    (root / "shared.txt").write_text("base\n", encoding="utf-8")
    git(root, "add", ".")
    git(root, "commit", "-m", "base")
    return root


@pytest.fixture(autouse=True)
def quick(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(_candidate_work, "CHECK_SECONDS", 0.05)
    monkeypatch.setattr(_candidate_work, "KILL_SECONDS", 0.3)


def branch(root: Path, name: str, file: str = "", text: str = "x\n") -> Waiting:
    git(root, "switch", "-c", name, "main")
    (root / (file or f"{name}.txt")).write_text(text, encoding="utf-8")
    git(root, "add", ".")
    git(root, "commit", "-m", name)
    git(root, "switch", "main")
    return Waiting(name.removeprefix("b"), root.name, name, f"misk/bli-{name.removeprefix('b')}-engineer", 0.0)


def sh(script: str) -> list[str]:
    return ["sh", "-c", script]


def run(root: Path, entries: list[Waiting], suite: list[str], halt: object = lambda: False, beat: object = lambda: None) -> _candidate_work.Outcome:
    return _candidate_work.run_request(root, entries, suite, git(root, "rev-parse", "main"), halt, beat)


def test_a_passing_suite_runs_once_in_the_clone_on_main_plus_every_branch(repo: Path) -> None:
    entries = [branch(repo, "b1"), branch(repo, "b2")]
    before  = git(repo, "rev-parse", "main")

    outcome = run(repo, entries, sh("ls b*.txt >> ../ran; echo done"))

    assert (outcome.result, [each.item for each in outcome.merged.merged], outcome.failed) == ("passed", ["1", "2"], None)
    assert (_candidate.checkout_of(repo).parent / "ran").read_text(encoding="utf-8").split() == ["b1.txt", "b2.txt"]
    assert outcome.output == "done"
    assert git(repo, "rev-parse", "main") == before


def test_the_clone_shares_no_object_file_with_the_repo_and_the_repo_gets_no_worktree(repo: Path) -> None:
    run(repo, [branch(repo, "b1")], sh("true"))

    objects = _candidate.checkout_of(repo) / ".git" / "objects"
    ours    = {each.stat().st_ino for each in (repo / ".git" / "objects").rglob("*") if each.is_file()}

    assert not ours & {each.stat().st_ino for each in objects.rglob("*") if each.is_file()}
    assert git(repo, "worktree", "list").count("\n") == 0


def test_a_second_run_starts_again_from_main(repo: Path) -> None:
    run(repo, [branch(repo, "b1")], sh("true"))

    outcome = run(repo, [branch(repo, "b2")], sh("test ! -f b1.txt && test -f b2.txt"))

    assert outcome.result == "passed"


def test_a_branch_that_conflicts_is_left_out_and_named(repo: Path) -> None:
    one = branch(repo, "b1", "shared.txt", "one\n")
    two = branch(repo, "b2", "shared.txt", "two\n")

    outcome = run(repo, [one, two], sh("true"))

    assert outcome.result == "passed"
    assert [each.item for each in outcome.merged.merged] == ["1"] and [each.item for each in outcome.merged.conflicts] == ["2"]
    assert outcome.merged.blockers == {"2": ["1"]}


def test_a_candidate_whose_every_branch_conflicts_runs_no_suite(repo: Path) -> None:
    (repo / "shared.txt").write_text("moved\n", encoding="utf-8")
    git(repo, "commit", "-am", "main moves")
    git(repo, "switch", "-c", "b1", "main~1")
    (repo / "shared.txt").write_text("clash\n", encoding="utf-8")
    git(repo, "commit", "-am", "b1")
    git(repo, "switch", "main")

    outcome = run(repo, [Waiting("1", repo.name, "b1", "misk/bli-1-engineer", 0.0)], sh("echo ran >> ../ran"))

    assert outcome.result == "conflict" and outcome.merged.blockers == {"1": ["main"]}
    assert not (_candidate.checkout_of(repo).parent / "ran").exists()


def test_main_alone_with_no_entries_runs_the_suite_once_and_passes(repo: Path) -> None:
    outcome = run(repo, [], sh("echo x >> ../runs"))

    assert (outcome.result, outcome.failed) == ("passed", None)
    assert outcome.merged.merged == []
    assert len((_candidate.checkout_of(repo).parent / "runs").read_text(encoding="utf-8").split()) == 1


def test_main_alone_failing_twice_is_main_failed(repo: Path) -> None:
    outcome = run(repo, [], sh("echo x >> ../runs; false"))

    assert (outcome.result, outcome.failed) == ("main-failed", None)
    assert len((_candidate.checkout_of(repo).parent / "runs").read_text(encoding="utf-8").split()) == 2


def test_main_alone_failing_then_passing_is_flaky(repo: Path) -> None:
    outcome = run(repo, [], sh("test -f ../ran || { touch ../ran; exit 1; }"))

    assert (outcome.result, outcome.failed) == ("flaky", None)


def test_the_failing_item_is_found_and_the_rest_pass(repo: Path) -> None:
    entries = [branch(repo, name) for name in ("b1", "b2", "b3", "b4")]

    outcome = run(repo, entries, sh("echo x >> ../runs; test ! -f b3.txt"))

    assert (outcome.result, outcome.failed.item, [each.item for each in outcome.merged.merged]) == ("passed", "3", ["1", "2", "4"])
    assert len((_candidate.checkout_of(repo).parent / "runs").read_text(encoding="utf-8").split()) == 4


def test_the_first_branch_failing_is_found_and_the_rest_still_failing_stay(repo: Path) -> None:
    entries = [branch(repo, name) for name in ("b1", "b2", "b3")]

    outcome = run(repo, entries, sh("test ! -f b1.txt && test ! -f b3.txt"))

    assert (outcome.result, outcome.failed.item) == ("failed", "1")


def test_one_failing_branch_alone_is_failed_with_nothing_left_to_release(repo: Path) -> None:
    outcome = run(repo, [branch(repo, "b1")], sh("test ! -f b1.txt"))

    assert (outcome.result, outcome.failed.item) == ("failed", "1")


def test_a_main_that_fails_alone_blames_no_item(repo: Path) -> None:
    outcome = run(repo, [branch(repo, "b1"), branch(repo, "b2")], sh("echo oops; exit 1"))

    assert (outcome.result, outcome.failed, outcome.output) == ("main-failed", None, "oops")


def test_a_failure_no_prefix_repeats_is_flaky(repo: Path) -> None:
    outcome = run(repo, [branch(repo, "b1"), branch(repo, "b2")], sh("test -f ../seen || { touch ../seen; exit 1; }"))

    assert (outcome.result, outcome.failed) == ("flaky", None)


def test_a_suite_that_is_not_found_fails_main_with_a_plain_message(repo: Path) -> None:
    outcome = run(repo, [branch(repo, "b1")], ["no-such-suite-command"])

    assert outcome.result == "main-failed" and outcome.output == "no-such-suite-command: command not found"


def test_a_stop_between_suite_runs_ends_stopped(repo: Path) -> None:
    entries = [branch(repo, "b1"), branch(repo, "b2"), branch(repo, "b3")]

    outcome = run(repo, entries, sh("touch ../seen; exit 1"), halt=lambda: (_candidate.checkout_of(repo).parent / "seen").exists())

    assert outcome.result == "stopped" and outcome.failed is None


def test_a_stop_kills_a_hung_suite_and_its_children(repo: Path) -> None:
    pid = _candidate.checkout_of(repo).parent / "pid"
    began = time.time()

    outcome = run(repo, [branch(repo, "b1")], sh("sleep 60 & echo $! > ../child; echo $$ > ../pid; wait"), halt=lambda: pid.exists())

    assert outcome.result == "stopped" and time.time() - began < 10
    time.sleep(0.2)

    for name in ("pid", "child"):
        with pytest.raises(ProcessLookupError):
            os.kill(int((pid.parent / name).read_text(encoding="utf-8")), 0)


def test_a_suite_that_ignores_term_is_killed(repo: Path) -> None:
    pid = _candidate.checkout_of(repo).parent / "pid"

    outcome = run(repo, [branch(repo, "b1")], sh("trap '' TERM; echo $$ > ../pid; while true; do sleep 1; done"), halt=lambda: pid.exists())

    assert outcome.result == "stopped"
    time.sleep(0.2)

    with pytest.raises(ProcessLookupError):
        os.kill(int(pid.read_text(encoding="utf-8")), 0)


def test_the_beat_is_called_while_the_suite_runs(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(_candidate_work, "BEAT_SECONDS", 0)
    beats: list[int] = []

    outcome = run(repo, [branch(repo, "b1")], sh("sleep 0.4"), beat=lambda: beats.append(1))

    assert outcome.result == "passed" and beats


def test_only_the_last_lines_of_the_output_are_kept(repo: Path) -> None:
    outcome = run(repo, [branch(repo, "b1")], sh("seq 1 30"))

    assert outcome.output.splitlines() == [str(number) for number in range(11, 31)]


def test_a_clone_that_is_not_a_clone_ends_broken_with_a_plain_message(repo: Path) -> None:
    (_candidate.checkout_of(repo).parent).mkdir(parents=True)
    (_candidate.checkout_of(repo).parent / "clone").mkdir()
    (_candidate.checkout_of(repo) / "stray.txt").write_text("x", encoding="utf-8")

    outcome = run(repo, [branch(repo, "b1")], sh("echo ran >> ../ran"))

    assert outcome.result == "broken" and "git clone" in outcome.output
    assert not (_candidate.checkout_of(repo).parent / "ran").exists()
    assert git(repo, "rev-parse", "--abbrev-ref", "HEAD") == "main"


def test_a_clone_that_breaks_while_the_failing_item_is_sought_ends_broken(repo: Path) -> None:
    outcome = run(repo, [branch(repo, "b1"), branch(repo, "b2")], sh("rm -rf .git; exit 1"))

    assert outcome.result == "broken" and "git clone" in outcome.output


def test_a_git_step_that_times_out_ends_broken_with_the_reason(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    def slow(root: Path, *args: str) -> subprocess.CompletedProcess[str]:
        raise subprocess.TimeoutExpired(["git", *args], 1)

    monkeypatch.setattr(_candidate, "git", slow)

    outcome = run(repo, [branch(repo, "b1")], sh("true"))

    assert outcome.result == "broken" and "TimeoutExpired" in outcome.output and "timed out" in outcome.output


def test_a_suite_log_that_cannot_be_written_ends_broken_with_the_reason(repo: Path) -> None:
    (_candidate.checkout_of(repo).parent / "suite.log").mkdir(parents=True)

    outcome = run(repo, [branch(repo, "b1")], sh("true"))

    assert outcome.result == "broken" and "suite.log" in outcome.output


def test_the_beat_is_called_before_each_git_step_and_each_merge(repo: Path) -> None:
    beats: list[int] = []

    run(repo, [branch(repo, "b1"), branch(repo, "b2")], sh("true"), beat=lambda: beats.append(1))

    assert len(beats) >= 4 + 2


@pytest.mark.parametrize("vanishes", [signal.SIGTERM, signal.SIGKILL])
def test_a_suite_that_is_gone_before_it_is_killed_is_no_error(repo: Path, monkeypatch: pytest.MonkeyPatch, vanishes: signal.Signals) -> None:
    pid  = _candidate.checkout_of(repo).parent / "pid"
    real = os.killpg

    def gone(group: int, number: int) -> None:
        real(group, number)

        if number == vanishes:
            raise ProcessLookupError

    monkeypatch.setattr(_candidate_work.os, "killpg", gone)
    script = f"{'trap \"\" TERM; ' if vanishes == signal.SIGKILL else ''}echo $$ > ../pid; while true; do sleep 1; done"

    outcome = run(repo, [branch(repo, "b1")], sh(script), halt=lambda: pid.exists())

    assert outcome.result == "stopped"
