"""
Tests for build_state.py and build_chart.py: the one reader, the chart's words and marks, and the copy guard.
"""

import dataclasses
import importlib.util
import itertools
import sys
from pathlib import Path

import pytest


sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent / "release" / "user" / "local-reported-scripts"))

import _build_chart as build_chart  # noqa: E402
import _build_state as build_state  # noqa: E402
import _queues as queues       # noqa: E402
from test_queues import paths  # noqa: E402,F401

NOW = 10_000.0


def claim(item: str, state: str = "waiting", size: int = 1, priority: str = "medium", time: float = 0.0, **more: object) -> build_state.Claim:
    return build_state.Claim(item, state, (), f"miha/engineer", size, priority, time, NOW - 300 if state != "waiting" else 0.0, 30, more.pop("pid", None), 0)  # type: ignore[arg-type]


def state(*claims: build_state.Claim, limit: int | None = 2, heat: int | None = None, enforce: bool = True, entrance: str | None = None, cooling: bool = True) -> build_state.BuildState:
    return build_state.BuildState(claims, build_state.BuildControls(limit, entrance, enforce, cooling=cooling), heat)


def svg(*claims: build_state.Claim, **more: object) -> str:
    return build_chart.BuildChart.from_state(state(*claims, **more), "2026-12-07 04:00+08:00", NOW, {"miha": "#bf5af2"}, {"medium": "#30d158"}).to_svg()  # type: ignore[arg-type]


def test_the_reader_reads_claims_and_controls(tmp_path: Path) -> None:
    (tmp_path / "builds.json").write_text('{"claims": [{"item": "1", "state": "held", "address": "arch/x", "size": 2, "priority": "top", "pid": 7, "items": ["2"]}]}', encoding="utf-8")
    (tmp_path / "build-queue.toml").write_text('limit = "none"\nenforce = true\nentrance = "low"\ncooling = true\n', encoding="utf-8")
    read = build_state.BuildState.from_paths(tmp_path / "builds.json", tmp_path / "build-queue.toml", 1)
    assert read.claims[0].named == ("1", "2") and read.claims[0].code == "arch" and read.claims[0].size == 2
    assert read.controls == build_state.BuildControls(None, "low", True, cooling=True) and read.cap == 1 and read.heat_name == "moderate"


def test_the_reader_survives_missing_and_bad_files(tmp_path: Path) -> None:
    (tmp_path / "builds.json").write_text("{not json", encoding="utf-8")
    (tmp_path / "b.toml").write_text("limit = -1\nentrance = 5\n[[", encoding="utf-8")
    read = build_state.BuildState.from_paths(tmp_path / "builds.json", tmp_path / "b.toml")
    assert read.claims == () and read.controls == build_state.BuildControls()
    assert build_state.BuildState.from_paths(tmp_path / "none.json", tmp_path / "none.toml").claims == ()
    (tmp_path / "list.json").write_text('[{"item": "3"}]', encoding="utf-8")
    assert build_state.BuildState.from_paths(tmp_path / "list.json", tmp_path / "none.toml").claims[0].state == "held"
    (tmp_path / "limit.toml").write_text("limit = true\n", encoding="utf-8")
    assert build_state.BuildControls.from_path(tmp_path / "limit.toml").limit == 2


def test_the_reader_reads_the_disk_floor(tmp_path: Path) -> None:
    (tmp_path / "ok.toml").write_text("min-free-gib = 20\n", encoding="utf-8")
    (tmp_path / "decimal.toml").write_text("min-free-gib = 22.5\n", encoding="utf-8")
    (tmp_path / "bad.toml").write_text('min-free-gib = "lots"\n', encoding="utf-8")
    (tmp_path / "negative.toml").write_text("min-free-gib = -1\n", encoding="utf-8")
    (tmp_path / "bool.toml").write_text("min-free-gib = true\n", encoding="utf-8")
    floors = [build_state.BuildControls.from_path(tmp_path / f"{name}.toml").min_free_gib for name in ("ok", "decimal", "bad", "negative", "bool", "missing")]
    assert floors == [20, 22.5, None, None, None, None]
    assert build_state.BuildControls.from_pool("high", 3, True, 25).min_free_gib == 25
    assert build_state.BuildControls.from_pool("high", 3, True).min_free_gib is None


def test_the_heat_reading(monkeypatch: pytest.MonkeyPatch) -> None:
    class Done:
        returncode, stdout = 0, "com.apple.system.thermalpressurelevel 1\n"

    monkeypatch.setattr(build_state.subprocess, "run", lambda *args, **kwargs: Done())
    assert build_state.read_heat() == 1
    Done.returncode = 1
    assert build_state.read_heat() is None

    def boom(*args: object, **kwargs: object) -> None:
        raise OSError

    monkeypatch.setattr(build_state.subprocess, "run", boom)
    assert build_state.read_heat() is None


def test_moderate_heat_caps_at_one_slot_cooled_and_none_uncooled() -> None:
    assert [state(heat=heat, cooling=False).cap for heat in (None, 0, 1, 2)] == [None, None, 0, 0]
    assert [state(heat=heat, cooling=True).cap for heat in (None, 0, 1, 2)] == [None, None, 1, 0]


def test_cooling_is_read_from_the_file_and_the_pool(tmp_path: Path) -> None:
    (tmp_path / "on.toml").write_text("cooling = true\n", encoding="utf-8")
    (tmp_path / "bad.toml").write_text("cooling = \"yes\"\n", encoding="utf-8")
    assert [build_state.BuildControls.from_path(tmp_path / f"{name}.toml").cooling for name in ("on", "bad", "missing")] == [True, False, False]
    assert build_state.BuildControls.from_pool("high", 3, True, None, True).cooling and not build_state.BuildControls.from_pool("high", 3, True).cooling


def test_the_caps_and_the_limit_in_force() -> None:
    assert [state(heat=heat).cap for heat in (None, 0, 1, 2, 4)] == [None, None, 1, 0, 0]
    assert state(limit=2, heat=1).effective == 1 and state(limit=None, heat=1).effective == 1 and state(limit=None).effective is None
    assert state(limit=2, heat=2).effective == 0 and state(limit=2).heat_name == "no reading" and state(heat=9).heat_name == "sleeping"


def test_rank_orders_by_priority_then_stage_then_time() -> None:
    low   = build_state.Claim("a", "waiting", priority="low")
    top   = build_state.Claim("b", "waiting", priority="top", time=5)
    far   = build_state.Claim("c", "waiting", priority="top", time=9, stage=3)
    odd   = build_state.Claim("d", "waiting", priority="bogus")
    assert [each.item for each in state(low, top, far, odd).ordered] == ["c", "b", "a", "d"]


def waits(item: str, *, before: tuple[str, ...] = (), size: int = 1, priority: str = "medium", minutes: int = 30, stage: int = 0, time: float = 0.0, items: tuple[str, ...] = ()) -> build_state.Claim:
    return build_state.Claim(item, "waiting", items, "x/y", size, priority, time, 0.0, minutes, None, stage, before)


def order(*claims: build_state.Claim) -> list[str]:
    return [each.item for each in state(*claims).ordered]


def test_what_goes_before_another_claim_is_first_whatever_the_priority_size_and_stage() -> None:
    fix  = waits("105422", before=("074311",), priority="low", time=9)
    run  = waits("074311", size=2, priority="immediate", stage=9)
    assert order(run, fix) == ["105422", "074311"]
    assert order(waits("a", priority="medium", before=("b",)), waits("b", priority="high")) == ["a", "b"]


def test_a_chain_orders_first_to_last_and_an_id_matches_any_item_of_a_claim() -> None:
    first  = waits("a1", before=("000002",), priority="low")
    second = waits("b1", before=("c1",), priority="medium", items=("000001", "000002"))
    third  = waits("c1", priority="immediate")
    assert order(third, second, first) == ["a1", "b1", "c1"]
    assert order(waits("x", before=("000001",), priority="low"), second, waits("y", priority="high")) == ["y", "x", "b1"]


def test_a_cycle_or_an_id_that_names_no_claim_does_not_loop_or_drop_a_claim() -> None:
    assert sorted(order(waits("a", before=("b", "a"), priority="low"), waits("b", before=("a",), priority="high"))) == ["a", "b"]
    assert order(waits("a", before=("zzz",), priority="low"), waits("b", priority="high")) == ["b", "a"]


def test_the_order_is_priority_then_stage_then_time_whatever_the_size_and_minutes() -> None:
    assert order(waits("low", priority="low"), waits("top", priority="top")) == ["top", "low"]
    assert order(waits("big", size=2, time=1), waits("small", size=1, time=2)) == ["big", "small"]
    assert order(waits("long", minutes=30, time=1), waits("quick", minutes=5, time=2)) == ["long", "quick"]
    assert order(waits("near", stage=1), waits("far", stage=4)) == ["far", "near"]
    assert order(waits("late", time=9), waits("early", time=1)) == ["early", "late"]
    assert order(waits("big-top", size=2, priority="top", time=2), waits("small-low", priority="low", time=1)) == ["big-top", "small-low"]


def test_a_claim_reads_what_it_goes_before_from_the_json() -> None:
    assert build_state.Claim.from_json({"item": "1", "before": ["2", 3]}).before == ("2", "3")
    assert build_state.Claim.from_json({"item": "1"}).before == () and build_state.Claim.from_json({"item": "1"}).agent == ""
    assert build_state.Claim.from_json({"item": "1", "agent": "miha-engineer"}).agent == "miha-engineer"


def test_a_six_digit_id_in_before_matches_the_full_id_that_ends_with_it_and_unlocks_is_gone() -> None:
    assert waits("a", before=("123456",)).goes_before(waits("20261208123456")) and waits("a", before=("20261208123456",)).goes_before(waits("123456"))
    assert not waits("a", before=("654321",)).goes_before(waits("20261208123456"))
    assert not hasattr(build_state.BuildState, "unlocks")


def test_the_reader_reads_reservations_and_a_reserved_slot_counts_as_used_for_a_claim_below_immediate(tmp_path: Path) -> None:
    (tmp_path / "builds.json").write_text('{"claims": [], "reserved": [{"claim": {"agent": "a", "size": 2}, "until": 100}]}', encoding="utf-8")
    read = build_state.BuildState.from_paths(tmp_path / "builds.json", tmp_path / "none.toml")
    assert read.reserved == (build_state.Reservation("a", 2, 100.0),)
    mine, other, top = waits("1"), build_state.Claim("2", "waiting", agent="a"), waits("3", priority="immediate")
    assert not read.fits(mine, 2, now=50) and read.fits(mine, 2, now=150) and read.fits(other, 2, now=50) and read.fits(top, 2, now=50)
    assert [each.item for each in build_state.BuildState((mine, other, top), read.controls, None, read.reserved).would_grant(2, 50)] == ["3", "2"]
    (tmp_path / "list.json").write_text('[{"item": "3"}]', encoding="utf-8")
    assert build_state.BuildState.from_paths(tmp_path / "list.json", tmp_path / "none.toml").reserved == ()


def test_a_held_claim_with_no_process_is_never_gone_here_and_one_whose_process_dies_is() -> None:
    assert not claim("1", "held").is_gone(NOW + 3601)
    assert not claim("1", "held").is_gone(NOW)
    assert claim("1", "held", pid=2_000_000_000).is_gone(NOW)
    assert not claim("1", "held", pid=build_state.os.getpid()).is_gone(NOW)
    assert not build_state.Claim("1", "waiting").is_gone(NOW + 1e9) and not build_state.Claim("1", "other").is_gone(NOW)


def test_alive_treats_a_process_it_may_not_signal_as_alive(monkeypatch: pytest.MonkeyPatch) -> None:
    def refuse(pid: int, sig: int) -> None:
        raise PermissionError

    monkeypatch.setattr(build_state.os, "kill", refuse)
    assert build_state._alive(1)


def test_the_slots_show_two_running_claims_and_no_waiting_rows() -> None:
    drawn = svg(claim("100", "held"), claim("200", "held"))
    assert "Running 2, waiting 0" in drawn and "Limit 2." in drawn and drawn.count("running 5 min") == 2 and "free" not in drawn


def test_moderate_heat_loses_a_slot_and_names_the_heat() -> None:
    drawn = svg(claim("100", "held"), limit=2, heat=1)
    assert "1 in force" in drawn and "heat is moderate" in drawn
    assert "lost to the heat" in drawn and "free" not in drawn


def test_a_free_slot_is_drawn_when_the_heat_allows() -> None:
    drawn = svg(claim("100", "held"), heat=0)
    assert ">free<" in drawn and "lost" not in drawn and "No reading" not in drawn


def test_only_the_first_claim_the_heat_alone_holds_is_marked() -> None:
    drawn = svg(claim("100", "held"), claim("200", time=1), claim("300", time=2), limit=2, heat=1)
    assert drawn.count("held by the heat alone") == 1
    assert state(claim("100", "held"), claim("200", time=1), claim("300", time=2), limit=2, heat=1).held_by_heat(NOW) == [claim("200", time=1)]


def test_running_over_the_limit_is_still_drawn() -> None:
    for more in ({"limit": 2, "heat": 2}, {"limit": 0}):
        drawn = svg(claim("100", "held"), **more)
        assert "running over the limit" in drawn and ">free<" not in drawn and "100" in drawn
    assert "lost to the heat" in svg(claim("100", "held"), limit=2, heat=2)


def test_a_heavy_claim_under_a_limit_of_one_fills_the_one_box_and_runs_alone() -> None:
    assert "heavy: runs alone" in svg(claim("100", "held", size=2), limit=1)
    drawn = svg(claim("100", "held", size=2), limit=2)
    assert "heavy" not in drawn and ">free<" not in drawn


def test_a_claim_that_does_not_fit_holds_back_the_ones_behind_it() -> None:
    claims = (claim("100", "held"), claim("200", size=2, time=1), claim("300", priority="low", time=2))
    drawn  = svg(*claims, limit=2)
    assert drawn.count("doesn&#x27;t fit") + drawn.count("doesn't fit") == 1 and "would fit, but waits behind it" in drawn and "stroke-dasharray=\"6 4\"" in drawn
    assert state(*claims).holds_back(NOW) == claims[1]


def test_a_blocked_claim_lets_size_one_claims_past_for_fifteen_minutes_unless_it_is_immediate() -> None:
    def held_and(blocker: build_state.Claim) -> build_state.BuildState:
        return state(claim("100", "held"), blocker, claim("300", priority="low", time=NOW - 30))

    fresh = claim("200", size=2, time=NOW - 60)
    assert [each.item for each in held_and(fresh).would_grant(2, NOW)] == ["300"]
    assert held_and(fresh).holds_back(NOW) is None
    assert "waits behind it" not in svg(*held_and(fresh).claims) and "doesn't fit" not in svg(*held_and(fresh).claims)
    stale = claim("200", size=2, time=NOW - 901)
    assert held_and(stale).would_grant(2, NOW) == [] and held_and(stale).holds_back(NOW) == stale
    urgent = claim("200", size=2, priority="immediate", time=NOW - 60)
    assert held_and(urgent).would_grant(2, NOW) == [] and held_and(urgent).holds_back(NOW) == urgent
    assert "waits behind it" in svg(*held_and(urgent).claims)


def test_no_hold_back_when_no_slot_is_free_or_nothing_behind_would_fit() -> None:
    full = (claim("100", "held"), claim("200", "held"), claim("300", size=2, time=1), claim("400", time=2))
    assert state(*full).holds_back(NOW) is None and "holds back" not in svg(*full)
    assert state(claim("100", "held"), claim("200", size=2), claim("300", size=2, time=2)).holds_back(NOW) is None
    assert state(claim("100", size=1), limit=None).holds_back(NOW) is None


def test_not_enforced_says_so_and_draws_no_free_boxes() -> None:
    drawn = svg(claim("100", "held"), enforce=False)
    assert "Not enforced: builds start without waiting" in drawn and ">free<" not in drawn and "100" in drawn


def test_limit_zero_and_limit_none_have_their_words() -> None:
    assert "No builds start (limit 0)" in svg(limit=0)
    drawn = svg(claim("100", "held"), limit=None)
    assert "No limit" in drawn and ">free<" not in drawn
    assert "none in force" in svg(limit=2, heat=2) and svg(limit=2, heat=2).count("lost to the heat") == 2


def test_no_limit_names_the_limit_in_force_when_the_heat_caps_it() -> None:
    assert "No limit, 1 in force: the Mac&#x27;s heat is moderate" in svg(claim("100", "held"), limit=None, heat=1)
    assert "No limit, none in force: the Mac&#x27;s heat is heavy" in svg(limit=None, heat=2)
    assert "in force" not in svg(limit=None, heat=0)


def test_no_claims_draws_free_boxes() -> None:
    drawn = svg()
    assert "Running 0, waiting 0" in drawn and drawn.count(">free<") == 2


def test_past_its_time_is_marked() -> None:
    assert "past its time" not in svg(build_state.Claim("1", "held", address="miha/e", since=0, minutes=1))
    assert "past its time" in svg(build_state.Claim("1", "held", address="miha/e", since=NOW, pid=2_000_000_000))


def test_the_entrance_is_in_the_words_and_a_claim_at_it_is_listed_last() -> None:
    claims = (claim("100", priority="high"), claim("200", priority="low", time=1), claim("300", priority="medium", time=2))
    chart  = build_chart.BuildChart.from_state(state(*claims, limit=2, entrance="low"), "now", NOW)
    assert "entrance closed at low" in chart.allowed
    assert [(row.claim.item, row.notes) for row in chart.rows][-1] == ("200", ("held at the entrance",))
    assert "entrance open" in svg()


def test_more_than_twelve_waiting_end_in_a_count() -> None:
    drawn = svg(*[claim(str(number), time=number) for number in range(15)], limit=2)
    assert "+3 more" in drawn and "Running 0, waiting 15" in drawn and "12." in drawn and "13." not in drawn


def test_repo_colour_comes_from_the_address_code() -> None:
    assert "#bf5af2" in svg(claim("100", "held"))


def test_the_chart_is_well_formed_svg() -> None:
    import xml.etree.ElementTree as ET

    ET.fromstring(svg(claim("100", "held", size=2), claim("200"), claim("300", priority="none"), limit=1, heat=1))


def test_a_redraw_and_the_build_chart_command_write_the_build_chart(paths: queues.Paths) -> None:
    queues.Queues.from_paths(paths).draw(1)
    drawn = paths.out / queues.BUILD_CHART_FILE
    assert "Build queue" in drawn.read_text(encoding="utf-8")
    drawn.unlink()
    base = ["--backlog", str(paths.backlog), "--controls", str(paths.controls), "--out", str(paths.out), "--builds", str(paths.builds), "--build-controls", str(paths.build_controls)]
    assert queues.main([*base, "build-chart"]) == 0 and drawn.exists()


BUILD_QUEUE = Path(__file__).resolve().parents[4] / "release" / "user" / "safe-scripts" / "build-queue.py"


def _load(path: Path, monkeypatch: pytest.MonkeyPatch) -> object:
    if not path.is_file():
        pytest.skip("build-queue.py is not readable here")
    monkeypatch.syspath_prepend(str(path.parent))
    spec   = importlib.util.spec_from_file_location("build_queue_original", path)
    module = importlib.util.module_from_spec(spec)  # type: ignore[arg-type]
    spec.loader.exec_module(module)  # type: ignore[union-attr]
    return module


@pytest.fixture
def original(monkeypatch: pytest.MonkeyPatch) -> object:
    return _load(BUILD_QUEUE, monkeypatch)


def test_the_loader_finds_a_module_beside_the_script(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    (tmp_path / "_chart_helper_beside.py").write_text("VALUE = 7\n", encoding="utf-8")
    (tmp_path / "build-queue.py").write_text("from _chart_helper_beside import VALUE\n", encoding="utf-8")
    assert _load(tmp_path / "build-queue.py", monkeypatch).VALUE == 7  # type: ignore[attr-defined]


def test_the_loader_fails_on_a_script_that_will_not_import(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    (tmp_path / "build-queue.py").write_text("raise RuntimeError('broken')\n", encoding="utf-8")
    with pytest.raises(RuntimeError, match="broken"):
        _load(tmp_path / "build-queue.py", monkeypatch)


def test_the_loader_skips_only_when_the_script_is_missing(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    with pytest.raises(pytest.skip.Exception):
        _load(tmp_path / "build-queue.py", monkeypatch)


def test_the_copied_order_agrees_with_build_queue_py_on_what_goes_first_priority_but_not_stage_or_several_items(original: object) -> None:
    names = ("a", "b", "c")
    links = [tuple(each for each, kept in zip(names, mask) if kept) for mask in itertools.product((False, True), repeat=3)]
    for priorities, sizes, before_a, before_b in itertools.product(itertools.product(("high", "low"), repeat=3), itertools.product((1, 2), repeat=3), links, links):
        befores = {"a": before_a, "b": before_b, "c": ()}
        ours    = [waits(name, before=befores[name], size=size, priority=priority, minutes=30 + index, time=index) for index, (name, size, priority) in enumerate(zip(names, sizes, priorities))]
        theirs  = [original.Claim("a", "x/y", each.item, "r", each.size, each.priority, each.time, each.state, 0.0, each.minutes, before=list(each.before)) for each in ours]  # type: ignore[attr-defined]
        assert [each.item for each in state(*ours).ordered] == [each.item for each in original.Queue(theirs).ordered()]  # type: ignore[attr-defined]


def test_the_copied_reservation_and_before_match_agree_with_build_queue_py(original: object) -> None:
    assert build_state.RESERVE_SECONDS == original.RESERVE_SECONDS  # type: ignore[attr-defined]
    for named, mine in itertools.product(("123456", "20261208123456", "654321"), ("123456", "20261208123456", "999999")):
        ours   = waits("a", before=(named,)).goes_before(waits(mine))
        theirs = original.Claim("x", "x/y", "a", "r", 1, "low", 0.0, "waiting", 0.0, 30, before=[named]).goes_before(original.Claim("y", "x/y", mine, "r", 1, "low", 0.0, "waiting", 0.0, 30))  # type: ignore[attr-defined]
        assert ours == theirs
    for limit, priority, size, reserved_size, same, now in itertools.product((None, 1, 2, 3), ("immediate", "high", "low"), (1, 2), (1, 2), (True, False), (50.0, 150.0)):
        ours   = build_state.Claim("w", "waiting", (), "x/y", size, priority, 0.0, 0.0, 30, None, 0, (), "res" if same else "me")
        held   = build_state.Claim("h", "held", (), "x/y", 1, "low", 0.0, 0.0, 30, None, 0, (), "other")
        shape  = build_state.BuildState((held, ours), build_state.BuildControls(limit, None, True), None, (build_state.Reservation("res", reserved_size, 100.0),))
        theirs = [original.Claim(each.agent, "x/y", each.item, "r", each.size, each.priority, each.time, each.state, each.since, each.minutes) for each in (held, ours)]  # type: ignore[attr-defined]
        queue  = original.Queue(theirs, reserved=[original.Reservation(original.Claim("res", "x/y", "f", "r", reserved_size, "immediate", 0.0, "held", 0.0, 30), 100.0)])  # type: ignore[attr-defined]
        queue.sweep(now, Path("/nonexistent"), Path("/nonexistent"))
        assert shape.held_back(ours, now) == queue.held_back(theirs[1]) and shape.fits(ours, limit, now=now) == queue.fits(theirs[1], limit)


def test_the_copied_rules_agree_with_build_queue_py(original: object) -> None:
    sizes    = (1, 2)
    for cooling, heat, limit, entrance, running, waiting, now, stages in itertools.product((True, False), (None, 0, 1, 2, 4), (None, 0, 1, 2, 3), (None, "low"), ((), (1,), (2,), (1, 1)), itertools.product(itertools.product(sizes, ("immediate", "high", "low", "none")), repeat=2), (0.0, 1000.0), ((0, 0), (27, 28), (28, 27))):
        ours   = [claim(f"r{index}", "held", size=size) for index, size in enumerate(running)]
        ours  += [claim(f"w{index}", size=size, priority=priority, time=index) for index, (size, priority) in enumerate(waiting)]
        ours   = [dataclasses.replace(each, stage=stages[int(each.item[1:])]) if each.state == "waiting" else each for each in ours]
        theirs = [original.Claim("a", "x/y", each.item, "r", each.size, each.priority, each.time, each.state, 0.0, 30, stage=each.stage) for each in ours]  # type: ignore[attr-defined]
        queue  = original.Queue(theirs)  # type: ignore[attr-defined]
        gate   = original.Controls(limit, entrance, True, heat, cooling=cooling, sent_back_grace=300)  # type: ignore[attr-defined]
        mine   = state(*ours, limit=limit, heat=heat, entrance=entrance, cooling=cooling)
        assert mine.cap == gate.cap and mine.effective == gate.effective
        assert [each.item for each in mine.ordered] == [each.item for each in queue.ordered()]
        assert [mine.at_entrance(each) for each in ours] == [each.at_entrance(gate) for each in theirs]
        assert all(mine.fits(each, gate.effective) == queue.fits(theirs[index], gate.effective) for index, each in enumerate(ours))
        waited = {each.item for each in theirs if each.state == "waiting"}
        queue.grant(gate, now)
        assert [each.item for each in mine.would_grant(gate.effective, now)] == [each.item for each in queue.ordered() if each.state == "held" and each.item in waited]


def test_the_copied_order_and_passing_agree_with_build_queue_py_across_the_release_band(original: object) -> None:
    assert build_state.RELEASE_FIRST == original.RELEASE_FIRST  # type: ignore[attr-defined]
    for stages, priorities, sizes in itertools.product(itertools.product((0, 27, 28), repeat=3), itertools.product(("immediate", "low"), repeat=3), itertools.product((1, 2), repeat=3)):
        ours   = [waits(name, size=size, priority=priority, stage=stage, time=index) for index, (name, size, priority, stage) in enumerate(zip("abc", sizes, priorities, stages))]
        theirs = [original.Claim("a", "x/y", each.item, "r", each.size, each.priority, each.time, each.state, 0.0, each.minutes, stage=each.stage) for each in ours]  # type: ignore[attr-defined]
        assert [each.item for each in state(*ours).ordered] == [each.item for each in original.Queue(theirs).ordered()]  # type: ignore[attr-defined]
        assert [each.passable(100.0) for each in ours] == [each.passable(100.0) for each in theirs]
