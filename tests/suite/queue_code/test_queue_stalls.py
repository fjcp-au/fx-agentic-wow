"""
Tests for stalls: the usual time learned from the moves log, the two levels, and the flags mailed once each.
"""

import json
import sys
from datetime import datetime, timedelta
from pathlib  import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent / "release" / "user" / "local-reported-scripts"))

import _queue_stalls as stalls  # noqa: E402
import _queues as queues                  # noqa: E402
from test_queues import load, mail, paths, run, write_item  # noqa: E402,F401


def at(minute: int) -> datetime:
    return datetime.fromisoformat("2026-12-10T10:00:00+08:00") + timedelta(minutes=minute)


def history(count: int, minutes: int, stage: str = "code") -> list[tuple[datetime, str, str, str]]:
    found = []
    for number in range(count):
        found += [(at(0), f"i{number}", "", f"{stage}-todo"), (at(minutes), f"i{number}", f"{stage}-todo", f"{stage}-doing"), (at(minutes + 1), f"i{number}", f"{stage}-doing", f"{stage}-done")]
    return found


def test_the_usual_is_the_ninetieth_percentile_of_past_spans_and_needs_enough_of_them() -> None:
    usual = stalls.Usual.from_moves(history(10, 30))
    assert usual.usual("code", "todo") == 30 * 60 and usual.usual("code", "doing") == 60
    assert stalls.Usual.from_moves(history(9, 30)).usual("code", "todo") is None
    assert usual.usual("code", "done") is None and usual.usual("test", "todo") is None


def test_a_stay_and_an_open_span_teach_nothing() -> None:
    moves = history(10, 30) + [(at(5), "i0", "code-done", "code-done"), (at(0), "open", "", "code-todo")]
    assert stalls.Usual.from_moves(moves).usual("code", "todo") == 30 * 60


def test_an_item_is_well_over_at_twice_the_usual_and_far_over_at_four_times() -> None:
    usual = stalls.Usual.from_moves(history(10, 30))
    assert [usual.level("code", "todo", minutes * 60) for minutes in (30, 60, 61, 120, 121)] == [0, 0, 1, 1, 2]
    assert stalls.Usual.from_moves([]).level("code", "todo", 10**9) == 0


def test_a_stall_describes_itself_in_minutes_then_hours() -> None:
    stall = stalls.Stall("20261210000002", "Beta", "code", "doing", "t", 3 * 3600, 600.0, 1)
    assert stall.describe() == "000002 Beta: in code-doing for 3.0 hours, usually within 10 minutes"
    assert stall.key == ("20261210000002", "code-doing", "t", 1)


def learn(paths: queues.Paths, moves: list[tuple[datetime, str, str, str]]) -> None:
    log = queues.Moves(paths.moves)
    for time, item, source, target in moves:
        log.append(queues.Move(time.isoformat(), f"2026120100{item[1:]:0>4}", source, target, "x"))


def seed(paths: queues.Paths, worker: str = "2026-12-10-100000+0800-bli-000002-engineer", seconds: int = 125 * 60) -> str:
    now = datetime.now().astimezone()
    write_item(paths.backlog, "20261203000002", "Beta", "imp, macs, code-doing")
    learn(paths, [(now - timedelta(days=1) + (time - at(0)), item, source, target) for time, item, source, target in history(10, 30)])
    queues.Moves(paths.moves).append(queues.Move((now - timedelta(seconds=seconds)).isoformat(timespec="seconds"), "20261203000002", "code-todo", "code-doing", worker, "stage-move"))
    return worker


def test_an_item_in_doing_well_over_its_usual_is_flagged_to_its_worker_once(paths: queues.Paths, mail: list[tuple[str, str, str]], monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("_queue_retire.microspaces", lambda root: {"macs": root / "macs"})
    monkeypatch.setattr("_queue_retire.item_agents", lambda item, root, roles=None: ["bli-000002-engineer"] if root.name == "macs" else [])
    seed(paths, seconds=150)
    now = datetime.now().astimezone()
    [(stall, _)] = load(paths).stalls(now)
    assert (stall.queue, stall.state, stall.level) == ("code", "doing", 1)
    assert load(paths).flag_stalls(now) == []
    assert [(address, subject) for address, subject, _ in mail] == [("macs/bli-000002-engineer", "000002 stalled in code-doing")]
    assert load(paths).flag_stalls(now) == [] and len(mail) == 1
    rows = [json.loads(line) for line in (paths.out / queues.STALLS_FILE).read_text(encoding="utf-8").splitlines()]
    assert [(row["at"], row["level"], row["to"]) for row in rows] == [("code-doing", 1, "macs/bli-000002-engineer")]


def test_190029_workers_reads_the_runs_one_lookup(paths: queues.Paths, monkeypatch: pytest.MonkeyPatch) -> None:
    seen: list[Path] = []
    monkeypatch.setattr("_queue_retire.microspaces", lambda root: seen.append(root) or {"macs": root / "macs"})
    monkeypatch.setattr("_queue_retire.item_agents", lambda item, root, roles=None: [])
    seed(paths)
    now = datetime.now().astimezone()
    stalls.workers(load(paths), now)
    assert len(seen) == 1  # a doing item past the grace period: workers does reach the lookup
    loaded = load(paths)
    loaded.microspaces()
    stalls.workers(loaded, now)
    stalls.workers(loaded.reloaded(), now)
    assert len(seen) == 2


def test_an_item_far_over_its_usual_goes_to_the_stages_coordinator(paths: queues.Paths, mail: list[tuple[str, str, str]]) -> None:
    seed(paths)
    assert load(paths).flag_stalls(datetime.now().astimezone()) == []
    assert [address for address, _, _ in mail] == ["arch/coord-macs"]


def test_a_stall_flag_that_cannot_be_mailed_is_owed_and_tried_again(paths: queues.Paths, monkeypatch: pytest.MonkeyPatch) -> None:
    seed(paths)
    monkeypatch.setattr(queues, "send_mail", lambda *args, **kwargs: False)
    [line] = load(paths).flag_stalls(datetime.now().astimezone())
    assert line.endswith(queues.MAIL_OWED) and not (paths.out / queues.STALLS_FILE).exists()


def test_a_held_item_or_a_stage_with_no_history_is_never_flagged(paths: queues.Paths) -> None:
    seed(paths)
    write_item(paths.backlog, "20261203000008", "Waiting", "imp, macs, code-doing, needs-human")
    write_item(paths.backlog, "20261203000009", "Other", "imp, macs, test-doing")
    assert [item.id for _, item in load(paths).stalls(datetime.now().astimezone())] == ["000002"]


def test_a_doing_item_whose_last_mover_is_no_agent_goes_to_the_coordinator(paths: queues.Paths, mail: list[tuple[str, str, str]]) -> None:
    seed(paths, worker="comms", seconds=150)
    load(paths).flag_stalls(datetime.now().astimezone())
    assert [address for address, _, _ in mail] == ["arch/coord-macs"]


def test_a_heavy_todo_item_with_a_claim_made_since_it_arrived_is_not_a_stall_but_one_without_is(paths: queues.Paths) -> None:
    # 004317: "idle in build-test-todo, nobody on it" while its build ran
    now = datetime.now().astimezone()
    write_item(paths.backlog, "20261203000002", "Beta", "imp, arch, build-test-todo")
    learn(paths, [(now - timedelta(days=1) + (time - at(0)), item, source, target) for time, item, source, target in history(10, 30, "build-test")])
    queues.Moves(paths.moves).append(queues.Move((now - timedelta(hours=3)).isoformat(timespec="seconds"), "20261203000002", "code-done", "build-test-todo", "x", "stage-move"))
    found = {}
    for state in ("waiting", "held"):
        paths.builds.write_text(json.dumps({"claims": [{"item": "000002", "state": state, "time": now.timestamp()}]}), encoding="utf-8")
        found[state] = [stall.item for stall, _ in load(paths).stalls(now)]
    assert found == {"waiting": [], "held": []}
    paths.builds.write_text("{}", encoding="utf-8")
    assert [stall.item for stall, _ in load(paths).stalls(now)] == ["20261203000002"]


# 112945: nobody on it

NOW = datetime(2026, 12, 22, 12, 0).astimezone()


def worker(tmp_path: Path, arrived: int = 30, names: tuple[str, ...] = ("bli-1-designer",), mover: str = "") -> stalls.Worker:
    packages = {name: tmp_path / f"{name}.agent" for name in names}
    return stalls.Worker(None, "design", tmp_path, packages, tmp_path / f"{mover}.agent" if mover else None, NOW - timedelta(minutes=arrived))


def seen(tmp_path: Path, name: str = "bli-1-designer", **fields: object) -> dict[Path, object]:
    import _queue_start as queue_start
    return {(tmp_path / f"{name}.agent").resolve(): queue_start.Presence(**fields)}


def test_112945_judge_leaves_an_item_somebody_is_on_or_nobody_is_known_for(tmp_path: Path) -> None:
    assert stalls.judge(worker(tmp_path), seen(tmp_path, live=True), NOW) is None
    assert stalls.judge(worker(tmp_path), {}, NOW) is None
    both = {**seen(tmp_path, live=False), **seen(tmp_path, "bli-1-designer-2", live=True)}
    assert stalls.judge(worker(tmp_path, names=("bli-1-designer", "bli-1-designer-2")), both, NOW) is None


def test_112945_judge_calls_an_item_gone_when_it_has_no_package_or_every_agent_stopped_itself(tmp_path: Path) -> None:
    verdict = stalls.judge(worker(tmp_path), seen(tmp_path, stopped_by="x", self_stop=True), NOW)
    assert verdict is not None and verdict.cause == "gone" and verdict.names == ["bli-1-designer"] and verdict.spent == 30 * 60
    none = stalls.Worker(None, "design", tmp_path, {}, None, NOW - timedelta(minutes=30))
    verdict = stalls.judge(none, {}, NOW)
    assert verdict is not None and verdict.cause == "gone" and verdict.names == [] and verdict.spent == 30 * 60


@pytest.mark.parametrize(("fields", "cause"), [
    ({}, "wake"),
    ({"stopped_by": "felix"}, "felix"),
    ({"stopped_by": "arch/coord-code"}, "other"),
    ({"stopped_by": "felix", "stop_cause": "red-alert"}, "red-alert"),
])
def test_112945_judge_names_the_cause(tmp_path: Path, fields: dict[str, str], cause: str) -> None:
    verdict = stalls.judge(worker(tmp_path), seen(tmp_path, **fields), NOW)
    assert verdict is not None and verdict.cause == cause and verdict.names == ["bli-1-designer"]


def test_112945_the_wait_counts_from_the_later_of_arrival_and_the_last_turn(tmp_path: Path) -> None:
    last = int((NOW - timedelta(minutes=12)).timestamp())
    verdict = stalls.judge(worker(tmp_path, arrived=30), seen(tmp_path, last_active=last), NOW)
    assert verdict is not None and verdict.spent == 12 * 60
    verdict = stalls.judge(worker(tmp_path, arrived=5), seen(tmp_path, last_active=0), NOW)
    assert verdict is not None and verdict.spent == 5 * 60


def test_112945_nobody_moves_counts_the_stage_s_fill_moves_and_the_wait_is_read_from_the_last(tmp_path: Path, paths: queues.Paths) -> None:
    moves = queues.Moves(paths.moves)
    def add(source: str, target: str, by: str = queues.BY_FILL, reason: str = "") -> None:
        moves.append(queues.Move("2026-12-22T10:00:00+11:00", "20261203000001", source, target, "x", by, reason))
    add("review-todo", "design-todo", queues.BY_MOVE)
    add("design-doing", "design-todo", reason="fill: nobody on it: a has had no session for 7 minutes")
    add("design-todo", "design-doing", queues.BY_MOVE)
    assert stalls.nobody_moves(load(paths), "20261203000001", "design") == 1
    assert stalls.nobody_minutes(load(paths), "20261203000001", "design") == 0  # the last move is not one
    add("design-doing", "design-todo", reason="fill: nobody on it: a has had no session for 9 minutes")
    assert stalls.nobody_moves(load(paths), "20261203000001", "design") == 2 and stalls.nobody_minutes(load(paths), "20261203000001", "design") == 9
    add("code-done", "design-todo", queues.BY_MOVE)
    add("design-doing", "design-todo", reason="fill: gone")
    assert stalls.nobody_moves(load(paths), "20261203000001", "design") == 0
    assert stalls.nobody_minutes(load(paths), "20261203000001", "design") == 0
