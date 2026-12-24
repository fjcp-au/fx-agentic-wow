"""
Tests for the queues' JSON snapshot, and the board and chart drawn from it.
"""

import dataclasses
import json
import re
import sys
from collections import Counter
from pathlib     import Path

import pytest


sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent / "release" / "user" / "local-reported-scripts"))

import _queues as queues  # noqa: E402
from test_queues import load, paths, run, write_item  # noqa: E402,F401


def snapshot(paths: queues.Paths) -> queues.Snapshot:
    return queues.Snapshot.from_queues(load(paths), "now")


def test_every_stage_lists_its_items_by_state_with_their_priority_and_reasons(paths: queues.Paths) -> None:
    snap = snapshot(paths)
    code = snap.stage("code")
    assert [stage.name for stage in snap.stages] == list(queues.STAGES)
    assert code.states == {"todo": ("20261203000003", "20261203000002"), "doing": ("20261203000001", "20261203000005"), "done": ()}
    assert snap.items["20261203000005"].reasons == ("waiting on the human", "held in a doing") and snap.items["20261203000005"].priority == "low"
    assert snap.items["20261203000004"].reasons == ("paused",)
    assert snap.drawn_held(snap.items["20261203000004"])  # 113414: a pause still draws held
    assert snap.items["20261203000002"].reasons == () and snap.items["20261203000002"].repo == "macs"


def test_a_closed_item_draws_with_no_stage_even_with_a_tag_left(paths: queues.Paths) -> None:
    write_item(paths.backlog, "20261203000072", "Closed", "bug, macs, code-todo", status="done")
    entry = snapshot(paths).items["20261203000072"]
    assert (entry.stage, entry.state) == (None, None)


def test_an_item_below_the_gate_says_so(paths: queues.Paths) -> None:
    run(paths, "entrance", "code", "immediate")
    snap = snapshot(paths)
    assert snap.items["20261203000002"].reasons == ("below the gate",) and snap.items["20261203000003"].reasons == ()
    assert snap.stage("code").gate == "immediate" and snap.stage("code").open_for == "immediate"


def test_claims_give_building_and_waiting_for_a_build_or_a_test_run(paths: queues.Paths) -> None:
    write_item(paths.backlog, "20261203000009", "To test", "imp, macs, test-todo")
    paths.builds.write_text('{"claims": [{"item": "000001", "state": "held"}, {"item": "000002", "state": "waiting"}]}', encoding="utf-8")
    snap = snapshot(paths)
    assert snap.items["20261203000001"].reasons == ("building",)
    assert snap.items["20261203000002"].reasons == ("waiting for a build",)
    assert snap.items["20261203000009"].reasons == ()
    assert snap.items["20261203000004"].reasons == ("paused",)
    assert [(build.item, build.state, build.repo) for build in snap.builds] == [("000001", "held", "arch"), ("000002", "waiting", "macs")]


def test_the_reasons_flag_items_in_the_wrong_column(paths: queues.Paths) -> None:
    write_item(paths.backlog, "20261203000009", "Finished", "imp, design-done")
    write_item(paths.backlog, "20261203000010", "Waiting", "imp, design-done, needs-human")
    write_item(paths.backlog, "20261203000011", "Last", "imp, switch-over-done")
    snap = snapshot(paths)
    assert snap.items["20261203000009"].reasons == ("done, not waiting on the human",)
    assert snap.items["20261203000010"].reasons == ("waiting on the human",)
    assert snap.items["20261203000011"].reasons == ()
    assert "in the wrong column: 1 held in a doing, 1 done, not waiting on the human: queues.py check" in snap.summary(paths.out)


def test_the_snapshot_survives_a_trip_through_json(paths: queues.Paths) -> None:
    write_item(paths.backlog, "20261203000009", "Child", "imp, macs, code-todo, parent-000008")
    snap = snapshot(paths)
    again = queues.Snapshot.from_json(json.loads(json.dumps(snap.to_json())))
    assert again == snap and snap.items["20261203000009"].parent == "20261203000008" and "20261203000008" in snap.items


def test_check_files_guards_every_board_and_chart_file_a_redraw_writes(paths: queues.Paths) -> None:
    import _arch

    load(paths).redraw()
    drawn = [each for each in paths.out.iterdir() if each.name.startswith("backlog-") and each.suffix != ".png"]
    assert {"backlog-queues.html", "backlog-queues.svg", "backlog-board.html", "backlog-queues.json"} <= {each.name for each in drawn}
    _arch.check_files(paths)
    for each in drawn:
        target = paths.out.parent / "elsewhere"
        target.write_text("x", encoding="utf-8")
        content = each.read_bytes()
        each.unlink()
        each.symlink_to(target)
        with pytest.raises(_arch.Refused, match="regular file"):
            _arch.check_files(paths)
        each.unlink()
        each.write_bytes(content)


def test_redraw_writes_the_json_first_and_draws_the_board_and_chart_from_it_alone(paths: queues.Paths) -> None:
    load(paths).redraw()
    file = paths.out / "backlog-queues.json"
    data = json.loads(file.read_text(encoding="utf-8"))
    assert data["stages"][0]["name"] == "analyse" and "items" in data
    data["items"]["20261203000002"]["title"] = "Drawn from the file"
    snap = queues.Snapshot.from_json(data)
    assert "Drawn from the file" in queues.Board.from_snapshot(snap).to_html()
    drawn = queues.Snapshot.from_path(file)
    assert (paths.out / "backlog-queues.svg").read_text(encoding="utf-8") == queues.writer_comment() + queues.Chart.from_snapshot(drawn).to_svg()
    assert (paths.out / "backlog-queues.html").read_text(encoding="utf-8") == queues.writer_comment() + queues.Chart.from_snapshot(drawn).to_html()
    assert (paths.out / "backlog-board.html").read_text(encoding="utf-8") == dataclasses.replace(queues.Board.from_snapshot(drawn), measures=(paths.out / queues.MEASURES_FILE).read_text(encoding="utf-8").rstrip("\n")).to_html()


def test_the_snapshot_command_prints_a_short_summary_per_stage(paths: queues.Paths, capsys: pytest.CaptureFixture[str]) -> None:
    paths.builds.write_text('{"claims": [{"item": "000001", "state": "held"}]}', encoding="utf-8")
    assert run(paths, "snapshot") == 0
    out = capsys.readouterr().out
    lines = {line.split()[0]: " ".join(line.split()[1:]) for line in out.splitlines() if line.strip()}
    assert lines["code"] == "to do 2 (2 can start) · doing 2 (1 building, 1 waiting on the human) · done 0"
    assert lines["test"] == "to do 1 (1 paused) · doing 0 · done 0"
    assert "builds: 000001 building" in out and str(paths.out / "backlog-queues.json") in out
    assert (paths.out / "backlog-queues.json").exists()


def test_the_chart_draws_held_items_hatched_on_top_apart_from_what_can_start(paths: queues.Paths) -> None:
    chart = queues.Chart.from_snapshot(snapshot(paths))
    code  = next(column for column in chart.columns if column.name == "code")
    test  = next(column for column in chart.columns if column.name == "test")
    assert code.counts[1] == Counter(top=1) and code.held[1] == Counter(low=1)
    assert test.counts[0] == Counter() and test.held[0] == Counter(low=1)
    svg = chart.to_svg()
    assert 'fill="url(#hatch)"><title>code doing: low 1 held, waiting on the human or paused (column total 2)</title>' in svg and svg.count("opacity") == 1  # only human review is off
    assert re.search(r'fill="#0a84ff"/><rect [^>]*fill="url\(#hatch\)"><title>code doing: low 1 held', svg)
    assert '<pattern id="hatch"' in svg and 'patternTransform="rotate(45)"' in svg
    assert svg.index("code doing: top 1") > svg.index("code doing: low 1 held")


def test_held_chips_on_the_board_are_tinted_not_transparent() -> None:
    assert ".chip.held{opacity" not in queues.BOARD_CSS and "color-mix(in srgb,var(--repo) 45%,#fff)" in queues.BOARD_CSS



def test_a_part_of_a_held_parent_counts_as_held_on_the_chart_the_board_and_the_summary(paths: queues.Paths) -> None:
    write_item(paths.backlog, "20261203000008", "Parent", "imp, arch, code-todo, needs-human")
    write_item(paths.backlog, "20261203000009", "Part", "imp, macs, code-doing, parent-000008", priority="low")
    snap = snapshot(paths)
    part = snap.items["20261203000009"]
    assert not part.is_held and snap.hold_of(part) == queues.ON_FELIX
    code = next(column for column in queues.Chart.from_snapshot(snap).columns if column.name == "code")
    assert code.held[1] == Counter(low=2) and code.counts[1] == Counter(top=1)
    assert 'class="chip waiting"' in queues.Board._chip(part, snap) and 'class="chip"' in queues.Board._chip(snap.items["20261203000001"], snap)
    assert "2 waiting on the human" in snap.summary(paths.out)


def test_a_part_of_a_paused_grandparent_is_drawn_paused_and_a_free_chain_stays_free(paths: queues.Paths) -> None:
    write_item(paths.backlog, "20261203000007", "Grandparent", f"imp, arch, code-todo, {queues.backlog.PAUSE}")
    write_item(paths.backlog, "20261203000008", "Parent", "imp, arch, code-todo, parent-000007")
    write_item(paths.backlog, "20261203000009", "Part", "imp, macs, code-doing, parent-000008")
    snap = snapshot(paths)
    assert snap.hold_of(snap.items["20261203000009"]) == queues.PAUSED
    assert 'class="chip held"' in queues.Board._chip(snap.items["20261203000009"], snap)
    assert snap.hold_of(snap.items["20261203000001"]) == ""


def test_a_waiting_item_is_drawn_held_with_the_wait_in_its_mark_panel_and_chip(paths: queues.Paths) -> None:
    write_item(paths.backlog, "20261203000010", "Waits", "imp, arch, code-todo, waits-on-000011")
    write_item(paths.backlog, "20261203000011", "Target", "imp, arch, code-todo")
    snap  = snapshot(paths)
    entry = snap.items["20261203000010"]
    assert entry.reasons == (queues.WAITING,) and not entry.is_held and not snap.drawn_held(entry) and not entry.is_flagged  # 113414: drawn in the upper chart
    assert ("⧗", "waiting on 000011") in entry.marks
    assert snap.hold_of(entry) == queues.WAITING
    assert 'class="chip waits"' in queues.Board._chip(entry, snap)
    assert "waiting on 000011" in queues.Board._panel(entry)
    assert "waiting on an item" in queues.Board.from_snapshot(snap).to_html()
    assert queues.WAITING in snap.to_json()["reasons"]
