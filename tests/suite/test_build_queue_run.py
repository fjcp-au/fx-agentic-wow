import json
import os
import signal
import time

import pytest

from test_build_queue import Queue, queue  # noqa: F401


@pytest.fixture(autouse=True)
def no_sleep(monkeypatch: pytest.MonkeyPatch) -> list[float]:
    slept: list[float] = []
    monkeypatch.setattr(time, "sleep", slept.append)
    return slept


def test_run_claims_runs_the_command_and_frees_the_slot(queue: Queue) -> None:
    seen: list[list[str]] = []
    queue.command_effect = lambda: seen.append(queue.holders()) or 0

    assert queue.run("a", "run", "051737", "--", "cargo", "test") == 0

    assert queue.ran == [["cargo", "test"]]
    assert seen == [["a"]]
    assert queue.claims() == []


def test_the_exit_code_of_the_command_is_the_exit_code_of_run(queue: Queue) -> None:
    queue.command_effect = lambda: 3

    assert queue.run("a", "run", "1", "--", "false") == 3
    assert queue.claims() == []


def test_a_command_killed_by_a_signal_gives_128_plus_the_signal(queue: Queue) -> None:
    queue.command_effect = lambda: -9

    assert queue.run("a", "run", "1", "--", "x") == 137


def test_the_slot_is_freed_when_the_command_is_interrupted(queue: Queue) -> None:
    calls: list[int] = []

    def interrupt() -> int:
        calls.append(1)

        if len(calls) == 1:
            raise KeyboardInterrupt

        return 0

    queue.command_effect = interrupt

    assert queue.run("a", "run", "1", "--", "x") == 130
    assert len(calls) == 2
    assert queue.claims() == []


def test_a_term_is_passed_to_the_command_which_is_waited_for_before_the_slot_is_freed(queue: Queue) -> None:
    def terminate() -> int:
        os.kill(os.getpid(), signal.SIGTERM)
        assert len(queue.claims()) == 1
        return -signal.SIGTERM

    queue.command_effect = terminate

    assert queue.run("a", "run", "1", "--", "x") == 128 + signal.SIGTERM
    assert queue.signals == [signal.SIGTERM]
    assert queue.claims() == []


def test_a_missing_command_is_a_127_and_frees_the_slot(queue: Queue, capsys: pytest.CaptureFixture[str]) -> None:
    queue.spawn_error = FileNotFoundError

    assert queue.run("a", "run", "1", "--", "nosuch") == 127
    assert "nosuch: command not found" in capsys.readouterr().err
    assert queue.claims() == []


def test_run_waits_for_a_slot_and_does_not_start_the_command_until_it_is_granted(queue: Queue, no_sleep: list[float], monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    queue.run("a", "claim", "1", "--size", "2")
    seen: list[int] = []

    def free_a(seconds: float) -> None:
        seen.append(len(queue.ran))
        who = os.environ["MICA_AGENT"]
        queue.run("a", "free")
        monkeypatch.setenv("MICA_AGENT", who)

    monkeypatch.setattr(time, "sleep", free_a)

    assert queue.run("b", "run", "2", "--", "swift", "test") == 0

    assert seen == [0]
    assert queue.ran == [["swift", "test"]]
    assert "waiting" in capsys.readouterr().err


def test_a_waiting_run_is_not_mailed_when_it_is_granted(queue: Queue, monkeypatch: pytest.MonkeyPatch) -> None:
    queue.run("a", "claim", "1", "--size", "2")

    def free_a(seconds: float) -> None:
        who = os.environ["MICA_AGENT"]
        queue.run("a", "free")
        monkeypatch.setenv("MICA_AGENT", who)

    monkeypatch.setattr(time, "sleep", free_a)
    queue.run("b", "run", "2", "--", "x")

    assert queue.mail == []


def test_a_run_that_fails_to_claim_does_not_start_its_command(queue: Queue, capsys: pytest.CaptureFixture[str]) -> None:
    assert queue.run("a", "run", "1", "--priority", "urgent", "--", "x") == 1

    assert queue.ran == []
    assert "unknown priority" in capsys.readouterr().err


def test_a_hand_claim_for_another_item_stops_the_run_and_is_left_alone(queue: Queue, capsys: pytest.CaptureFixture[str]) -> None:
    queue.run("a", "claim", "9")
    capsys.readouterr()

    assert queue.run("a", "run", "1", "--", "x") == 1

    assert queue.ran == []
    assert "you already hold a claim for item 9" in capsys.readouterr().err
    assert len(queue.claims()) == 1


def test_run_says_once_that_it_waits_however_long_it_polls(queue: Queue, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    queue.run("a", "claim", "1", "--size", "2")
    polls: list[int] = []

    def poll(seconds: float) -> None:
        polls.append(1)

        if len(polls) == 3:
            who = os.environ["MICA_AGENT"]
            queue.run("a", "free")
            monkeypatch.setenv("MICA_AGENT", who)

    monkeypatch.setattr(time, "sleep", poll)
    queue.run("b", "run", "2", "--", "x")

    err = capsys.readouterr().err

    assert err.count("build queue: waiting") == 1
    assert "end your turn" not in err and "mail wakes" not in err
    assert len(polls) == 3


def test_the_command_gets_the_environment_and_process_group_of_the_caller(queue: Queue) -> None:
    queue.run("a", "run", "1", "--", "x")

    assert queue.ran_kwargs == [{}]


def test_a_term_before_the_grant_drops_the_waiting_claim(queue: Queue, monkeypatch: pytest.MonkeyPatch) -> None:
    queue.run("a", "claim", "1", "--size", "2")

    def term(seconds: float) -> None:
        os.kill(os.getpid(), signal.SIGTERM)

    monkeypatch.setattr(time, "sleep", term)

    assert queue.run("b", "run", "2", "--", "x") == 128 + signal.SIGTERM
    assert queue.ran == []
    assert [each["agent"].split("-", 4)[-1] for each in queue.claims()] == ["a"]


@pytest.fixture
def outer(monkeypatch: pytest.MonkeyPatch) -> None:
    """
    Pid 1 stands for the outer run: a live process in this run's process group
    """
    real = os.getpgid
    monkeypatch.setattr(os, "getpgid", lambda pid: os.getpgrp() if pid == 1 else real(pid))


def test_a_run_inside_a_run_of_the_same_agent_does_not_wait_or_free_the_outer_slot(queue: Queue, outer: None) -> None:
    queue.run("a", "claim", "1", "--size", "2", "--pid", "1")

    assert queue.run("a", "run", "1", "--size", "2", "--", "inner") == 0

    assert queue.ran == [["inner"]]
    assert [each["state"] for each in queue.claims()] == ["held"]


def test_a_run_under_the_agents_own_hand_claim_goes_and_leaves_it(queue: Queue) -> None:
    queue.run("a", "claim", "1")

    assert queue.run("a", "run", "1", "--", "x") == 0

    assert queue.ran == [["x"]]
    assert len(queue.claims()) == 1


def test_a_term_while_waiting_drops_the_claim_and_is_logged(queue: Queue, monkeypatch: pytest.MonkeyPatch) -> None:
    queue.run("a", "claim", "1", "--size", "2")
    monkeypatch.setattr(time, "sleep", lambda seconds: os.kill(os.getpid(), signal.SIGTERM))

    assert queue.run("b", "run", "2", "--", "x") == 143

    assert queue.log_lines()[-1].endswith("run item 2 size 1 waited 0s ran 0s exit 143")


def test_ctrl_c_while_waiting_drops_the_claim_and_gives_130(queue: Queue, monkeypatch: pytest.MonkeyPatch) -> None:
    queue.run("a", "claim", "1", "--size", "2")

    def interrupt(seconds: float) -> None:
        raise KeyboardInterrupt

    monkeypatch.setattr(time, "sleep", interrupt)

    assert queue.run("b", "run", "2", "--", "x") == 130
    assert [each["agent"].split("-", 4)[-1] for each in queue.claims()] == ["a"]
    assert queue.log_lines()[-1].endswith("exit 130")


def test_a_waiting_run_claim_carries_the_runs_pid_and_a_dead_one_is_swept(queue: Queue, monkeypatch: pytest.MonkeyPatch) -> None:
    queue.run("a", "claim", "1", "--size", "2")
    seen: list[tuple[object, object]] = []

    def look(seconds: float) -> None:
        waiting = queue.claims()[1]
        seen.append((waiting["pid"], waiting["quiet"]))
        raise KeyboardInterrupt

    monkeypatch.setattr(time, "sleep", look)
    queue.run("b", "run", "2", "--", "x")

    assert seen == [(os.getpid(), True)]

    path = queue.macro / ".macrospace" / "queues" / "builds.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    data["claims"].append({**data["claims"][0], "agent": "2026-12-06-000538+0800-c", "state": "waiting", "pid": 99999999, "quiet": True})
    path.write_text(json.dumps(data), encoding="utf-8")
    queue.run("a", "tick")

    assert [each["agent"].split("-", 4)[-1] for each in queue.claims()] == ["a"]


def test_a_refused_run_leaves_the_agents_claim_as_it_was(queue: Queue) -> None:
    queue.run("a", "claim", "9")
    before = queue.claims()

    assert queue.run("a", "run", "1", "--size", "2", "--", "x") == 1

    assert queue.claims() == before


def test_a_run_inside_a_run_for_another_item_goes_and_changes_nothing(queue: Queue, outer: None) -> None:
    queue.run("a", "claim", "9", "--pid", "1")
    before = queue.claims()

    assert queue.run("a", "run", "1", "--", "x") == 0

    assert queue.ran == [["x"]]
    assert queue.claims() == before


def test_a_run_in_a_parallel_shell_is_refused_for_another_item_and_for_the_same(queue: Queue, capsys: pytest.CaptureFixture[str]) -> None:
    queue.run("a", "claim", "9", "--pid", "1")
    before = queue.claims()

    assert queue.run("a", "run", "1", "--", "x") == 1
    assert queue.run("a", "run", "9", "--", "x") == 1

    assert queue.ran == []
    assert queue.claims() == before
    assert "held by another process of yours: refused" in capsys.readouterr().err


def test_a_pid_that_cannot_be_looked_up_is_not_inside(queue: Queue, monkeypatch: pytest.MonkeyPatch) -> None:
    def gone(pid: int) -> int:
        raise ProcessLookupError

    monkeypatch.setattr(os, "getpgid", gone)
    queue.run("a", "claim", "9", "--pid", "1")

    assert queue.run("a", "run", "1", "--", "x") == 1


def test_an_inner_run_larger_than_the_outer_one_does_not_demote_it(queue: Queue, outer: None) -> None:
    queue.run("a", "claim", "1", "--pid", "1")
    before = queue.claims()

    queue.run("a", "run", "1", "--size", "2", "--", "x")

    assert queue.claims() == before


def test_a_hand_claim_for_the_item_is_used_as_it_is_whatever_the_size_asked(queue: Queue) -> None:
    queue.run("a", "claim", "1")
    before = queue.claims()

    queue.run("a", "run", "1", "--size", "2", "--", "x")

    assert queue.claims() == before


def test_a_run_takes_over_a_waiting_hand_claim_for_its_item(queue: Queue, monkeypatch: pytest.MonkeyPatch) -> None:
    queue.run("a", "claim", "1", "--size", "2")
    queue.run("b", "claim", "2")

    def free_a(seconds: float) -> None:
        who = os.environ["MICA_AGENT"]
        queue.run("a", "free")
        monkeypatch.setenv("MICA_AGENT", who)

    monkeypatch.setattr(time, "sleep", free_a)

    assert queue.run("b", "run", "2", "--", "x") == 0
    assert queue.ran == [["x"]]
    assert queue.claims() == []


def test_run_needs_a_command(queue: Queue, capsys: pytest.CaptureFixture[str]) -> None:
    assert queue.run("a", "run", "1") == 1
    assert "run needs an item and a command after --" in capsys.readouterr().err


def test_a_command_after_the_double_dash_is_for_run_only(queue: Queue, capsys: pytest.CaptureFixture[str]) -> None:
    assert queue.run("a", "show", "--", "x") == 1
    assert "for run only" in capsys.readouterr().err


def test_the_priority_comes_from_the_item_file_when_left_out(queue: Queue) -> None:
    queue.item("051737", "build-test-doing", body="")
    folder = queue.macro / "fx-agents-arch" / "docs" / "product-backlog"
    path   = next(folder.glob("*051737*"))
    path.write_text(path.read_text(encoding="utf-8").replace("status: todo\n", "status: todo\npriority: immediate\n"), encoding="utf-8")
    seen: list[str] = []
    queue.command_effect = lambda: seen.append(queue.claims()[0]["priority"]) or 0

    queue.run("a", "run", "051737", "--", "x")

    assert seen == ["immediate"]


def test_a_priority_argument_beats_the_item_file(queue: Queue) -> None:
    queue.item("051737", "build-test-doing")
    folder = queue.macro / "fx-agents-arch" / "docs" / "product-backlog"
    path   = next(folder.glob("*051737*"))
    path.write_text(path.read_text(encoding="utf-8").replace("status: todo\n", "status: todo\npriority: immediate\n"), encoding="utf-8")
    seen: list[str] = []
    queue.command_effect = lambda: seen.append(queue.claims()[0]["priority"]) or 0

    queue.run("a", "run", "051737", "--priority", "low", "--", "x")

    assert seen == ["low"]


def test_the_highest_priority_of_several_items_is_used_and_odd_files_are_skipped(queue: Queue) -> None:
    folder = queue.macro / "fx-agents-arch" / "docs" / "product-backlog"
    folder.mkdir(parents=True)
    (folder / "20261206111111-a.md").write_text("---\npriority: low\n---\n", encoding="utf-8")
    (folder / "20261206222222-b.md").write_text("---\npriority: high\n---\n", encoding="utf-8")
    (folder / "20261206333333-c.md").write_bytes(b"\xff\xfe")
    (folder / "20261206444444-d.md").write_text("---\npriority: bogus\n---\n", encoding="utf-8")
    seen: list[str] = []
    queue.command_effect = lambda: seen.append(queue.claims()[0]["priority"]) or 0

    queue.run("a", "run", "111111,222222,333333,444444,none", "--", "x")

    assert seen == ["high"]


def test_run_with_no_priority_anywhere_uses_the_claims_default(queue: Queue) -> None:
    seen: list[str] = []
    queue.command_effect = lambda: seen.append(queue.claims()[0]["priority"]) or 0

    queue.run("a", "run", "none", "--", "x")

    assert seen == ["high"]


def test_each_run_writes_one_log_line(queue: Queue) -> None:
    queue.command_effect = lambda: 2

    queue.run("a", "run", "051737", "--size", "2", "--", "x")

    lines = [each for each in queue.log_lines() if " run item " in each]
    assert len(lines) == 1
    assert lines[0].endswith("run item 051737 size 2 waited 0s ran 0s exit 2")


def test_a_run_that_does_not_start_writes_no_log_line(queue: Queue) -> None:
    queue.run("a", "run", "1", "--priority", "urgent", "--", "x")

    assert [each for each in queue.log_lines() if " run item " in each] == []


def test_the_run_is_named_in_the_slot_log_by_its_command(queue: Queue) -> None:
    queue.run("a", "run", "1", "--", "cargo", "test", "-q")

    assert any(each.get("run") == "cargo test -q" for each in queue.events())


def test_a_run_asked_to_yield_leaves_no_waiting_claim_behind(queue: Queue) -> None:
    def ask_yield() -> int:
        queue.age("a", "since", 0)
        who = os.environ["MICA_AGENT"]
        queue.run("z", "claim", "9", "--priority", "immediate", "--size", "2")
        queue.age("z", "time", 600)
        queue.run("z", "tick")
        queue.monkeypatch.setenv("MICA_AGENT", who)
        return 0

    queue.command_effect = ask_yield

    queue.run("a", "run", "1", "--size", "2", "--", "x")

    assert [each["agent"].split("-", 4)[-1] for each in queue.claims()] == ["z"]
    assert free_exits(queue) == [0, "none"]


def test_run_for_an_item_in_code_fails_and_never_runs_the_command(queue: Queue, capsys: pytest.CaptureFixture[str]) -> None:
    queue.item("051737", "code-doing")

    assert queue.run("a", "run", "051737", "--", "cargo", "test") == 1

    assert queue.ran == []
    assert "item 051737 is in code-doing" in capsys.readouterr().err


def free_exits(queue: Queue) -> list[object]:
    return [each.get("exit", "none") for each in queue.events() if each["event"] == "free"]


def test_a_held_claim_freed_with_an_exit_logs_it_and_without_one_logs_none(queue: Queue) -> None:
    queue.run("a", "claim", "1")
    queue.run("a", "free", "--exit", "1")
    queue.run("a", "claim", "1")
    queue.run("a", "free")

    assert free_exits(queue) == [1, "none"]


def test_a_waiting_claim_freed_with_an_exit_logs_none(queue: Queue) -> None:
    queue.run("a", "claim", "1", "--size", "2")
    queue.run("b", "claim", "2")
    queue.run("b", "free", "--exit", "1")

    assert free_exits(queue) == ["none"]


def test_run_logs_0_for_a_pass_the_code_for_a_fail_and_130_for_an_interrupt(queue: Queue) -> None:
    calls: list[int] = []

    def interrupt_once() -> int:
        calls.append(1)

        if len(calls) == 1:
            raise KeyboardInterrupt

        return 0

    for effect in (lambda: 0, lambda: 3, lambda: -9, interrupt_once):
        queue.command_effect = effect
        queue.run("a", "run", "1", "--", "x")

    assert free_exits(queue) == [0, 3, 137, 130]


def test_run_logs_no_exit_after_an_unhandled_error(queue: Queue) -> None:
    def explode() -> int:
        raise RuntimeError("boom")

    queue.command_effect = explode

    with pytest.raises(RuntimeError):
        queue.run("a", "run", "1", "--", "x")

    assert free_exits(queue) == ["none"]
