"""
Tests for 164901: an experiment's check says kept or stepped back, and the dial turns only within the human's bounds.
"""

import sys
from datetime import datetime, timedelta, timezone
from pathlib  import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent / "release" / "user" / "local-reported-scripts"))
sys.path.insert(0, str(Path(__file__).parent))

import _queue_experiments as experiments  # noqa: E402
import _queues as queues                    # noqa: E402
from _queue_experiments import Event    # noqa: E402
from test_queues import load, paths, run  # noqa: E402,F401

NOW = datetime(2026, 12, 17, 12, 0, tzinfo=timezone(timedelta(hours=8)))


def day(count: float) -> datetime:
    return NOW + timedelta(days=count)


def closed(item: str, when: float) -> Event:
    return Event(day(when), item, "switch-over-done", "closed")


def back(item: str, when: float) -> Event:
    return Event(day(when), item, "review-code-doing", "code-todo", True)


def history() -> list[Event]:
    # before the start: 7 closes and 7 send-backs in 7 days; after it: see each test
    return [*(closed(f"b{n}", -n - 0.5) for n in range(7)), *(back(f"b{n}", -n - 0.5) for n in range(7))]


def start(measure: str = "sendbacks", direction: str = "down", by: float = 0.5, within: int = 3, guards: tuple[str, ...] = ()) -> experiments.Experiment:
    return experiments.begin("000001", measure, direction, by, within, guards, history(), NOW)


def test_the_baseline_is_the_week_before_and_quality_is_always_guarded() -> None:
    each = start("released", "up", 0.2)
    assert each.baseline == {"released": 1.0, "sendbacks": 1.0} and each.guards == ("sendbacks",)


def test_a_measure_with_no_baseline_cannot_start() -> None:
    with pytest.raises(experiments.ExperimentError, match="no baseline"):
        experiments.begin("000001", "wait:code", "down", 0.1, 3, (), [], NOW)


@pytest.mark.parametrize("measure, direction, message", [
    ("speed", "up", "a measure is one of"),
    ("wait:", "down", "a measure is one of"),
    ("sendbacks", "up", "better lower"),
    ("released", "down", "better higher"),
    ("sendbacks", "sideways", "up or down"),
])
def test_a_bad_measure_or_direction_is_refused(measure: str, direction: str, message: str) -> None:
    with pytest.raises(experiments.ExperimentError, match=message):
        experiments.begin("000001", measure, direction, 0.1, 3, (), history(), NOW)


@pytest.mark.parametrize("by, within", [(0, 3), (0.1, 0)])
def test_an_empty_move_or_window_is_refused(by: float, within: int) -> None:
    with pytest.raises(experiments.ExperimentError, match="above 0"):
        experiments.begin("000001", "sendbacks", "down", by, within, (), history(), NOW)


def test_the_check_waits_for_enough_items() -> None:
    result = experiments.judge(start(), [*history(), closed("a", 0.5)], day(1))
    assert result.result == experiments.PENDING and "1 of 3" in result.note


def test_fewer_send_backs_with_no_guard_worse_is_kept() -> None:
    after = [closed(str(n), n * 0.5 + 0.2) for n in range(3)]
    result = experiments.judge(start(), [*history(), *after, back("x", 0.3)], day(2))
    assert result.result == experiments.KEPT and "sendbacks went 1.00 to 0.50" in result.note


def test_a_target_that_did_not_move_is_stepped_back() -> None:
    after = [closed(str(n), n * 0.5 + 0.2) for n in range(3)] + [back(str(n), n * 0.5 + 0.3) for n in range(3)]
    result = experiments.judge(start(), [*history(), *after], day(2))
    assert result.result == experiments.STEPPED and "short of down 50%" in result.note


def test_a_worse_guard_steps_the_change_back_even_when_the_target_moved() -> None:
    each   = start("released", "up", 0.1)
    after  = [closed(str(n), n * 0.1 + 0.1) for n in range(6)] + [back(str(n), n * 0.1 + 0.1) for n in range(6)]
    result = experiments.judge(each, [*history(), *after], day(1))
    assert result.result == experiments.STEPPED and "sendbacks got worse, 1.00 to 6.00" in result.note


def test_a_decided_experiment_is_not_judged_again() -> None:
    kept = experiments.judge(start(), [*history(), *(closed(str(n), 0.1 * n + 0.1) for n in range(3))], day(2))
    assert kept.result == experiments.KEPT and experiments.judge(kept, history(), day(30)) is kept


def test_a_wait_is_the_median_hours_in_todo() -> None:
    events = [Event(day(-1), "a", "analyse-done", "code-todo"), Event(day(-1) + timedelta(hours=2), "a", "code-todo", "code-doing"),
              Event(day(-1), "b", "analyse-done", "code-todo"), Event(day(-1) + timedelta(hours=6), "b", "code-todo", "code-doing"),
              Event(day(-1), "c", "analyse-done", "design-todo"), Event(day(-1) + timedelta(hours=9), "c", "design-todo", "design-doing")]
    assert experiments.value("wait:code", events, day(-2), NOW) == 4.0
    assert experiments.value("wait:review-code", events, day(-2), NOW) is None
    assert experiments.value("released", events, NOW, NOW) is None


def test_the_record_round_trips_and_allows_one_running_experiment_per_item(tmp_path: Path) -> None:
    record = experiments.Record.read(tmp_path / "experiments.jsonl")
    record.add(start())
    assert experiments.Record.read(tmp_path / "experiments.jsonl").each == record.each
    with pytest.raises(experiments.ExperimentError, match="already has an experiment"):
        record.add(start())
    with pytest.raises(experiments.ExperimentError, match="has no experiment"):
        record.check([], NOW, "999999")
    assert "running" in experiments.describe(record.each[0]) and "guards none" in experiments.describe(record.each[0])


def test_checking_a_decided_experiment_returns_it_and_writes_nothing_new(tmp_path: Path) -> None:
    record = experiments.Record.read(tmp_path / "experiments.jsonl")
    record.add(start())
    record.check([*history(), *(closed(str(n), 0.1 * n + 0.1) for n in range(3))], day(2))
    assert record.check([], day(3), "000001")[0].result == experiments.KEPT
    assert record.check([], day(3)) == []


def bounded(paths: queues.Paths, text: str = "") -> None:
    paths.controls.parent.mkdir(parents=True, exist_ok=True)
    paths.controls.write_text("[code]\nopen-for = \"immediate\"\nlimit = 4\n\n" + text, encoding="utf-8")


def test_the_dial_turns_nothing_without_a_bound(paths: queues.Paths, capsys: pytest.CaptureFixture[str]) -> None:
    bounded(paths)
    assert run(paths, "dial", "code", "3") == 1
    assert "no bound is set for code" in capsys.readouterr().err
    assert load(paths).controls.queues["code"].limit == 4


@pytest.mark.parametrize("value, ok", [("3", True), ("2", True), ("6", True), ("1", False), ("7", False), ("none", False)])
def test_the_dial_turns_only_within_the_bound_and_keeps_it(paths: queues.Paths, value: str, ok: bool, capsys: pytest.CaptureFixture[str]) -> None:
    bounded(paths, "[bounds.limit]\ncode = [2, 6]\n")
    assert run(paths, "dial", "code", value) == (0 if ok else 1)
    assert load(paths).controls.queues["code"].limit == (int(value) if ok else 4)
    assert load(paths).controls.bounds == {"code": (2, 6)}


@pytest.mark.parametrize("text", ["code = [6, 2]\n", "code = [1]\n", "nowhere = [1, 2]\n", "code = \"2-6\"\n", "code = [true, 3]\n"])
def test_a_malformed_bound_is_refused(paths: queues.Paths, text: str, capsys: pytest.CaptureFixture[str]) -> None:
    bounded(paths, "[bounds.limit]\n" + text)
    with pytest.raises(queues.QueueError, match="bounds.limit"):
        load(paths)


def test_a_bounds_limit_that_is_not_a_table_is_refused(paths: queues.Paths) -> None:
    bounded(paths, "[bounds]\nlimit = 3\n")
    with pytest.raises(queues.QueueError, match="bounds.limit"):
        load(paths)


def test_the_experiment_commands_start_check_and_list(paths: queues.Paths, capsys: pytest.CaptureFixture[str]) -> None:
    bounded(paths)
    assert run(paths, "experiment", "list") == 0 and "no experiments" in capsys.readouterr().out
    assert run(paths, "experiment", "start", "000001") == 1 and "start needs" in capsys.readouterr().err
    assert run(paths, "experiment", "start", "000001", "--measure", "sendbacks", "--direction", "down", "--by", "0.1", "--within", "2") == 1
    assert "no baseline" in capsys.readouterr().err
    when = datetime.now().astimezone() - timedelta(days=1)
    queues.Moves(paths.moves).append(queues.Move(when.isoformat(), "20261203000001", "review-code-doing", "code-todo", "x", queues.BY_STAGE_MOVE))
    queues.Moves(paths.moves).append(queues.Move(when.isoformat(), "20261203000001", "x", "closed", "x", queues.BY_STAGE_MOVE))
    assert run(paths, "experiment", "start", "000001", "--measure", "sendbacks", "--direction", "down", "--by", "0.1", "--within", "2") == 0
    assert "running" in capsys.readouterr().out
    assert run(paths, "experiment", "check") == 0 and "pending" in capsys.readouterr().out
    assert run(paths, "experiment", "list") == 0 and "000001" in capsys.readouterr().out
    assert run(paths, "experiment", "check", "000009") == 1 and "has no experiment" in capsys.readouterr().err
    assert run(paths, "experiment", "check") == 0 and "pending" in capsys.readouterr().out
