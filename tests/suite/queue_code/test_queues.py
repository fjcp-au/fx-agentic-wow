"""
Tests for queues.py.
"""

import dataclasses
import hashlib
import json
import os
import re
import subprocess
import sys
import time
from collections import Counter
from datetime    import datetime, timedelta
from html        import escape
from pathlib import Path
from types   import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent / "release" / "user" / "local-reported-scripts"))

import _backlog as backlog  # noqa: E402
import _queue_check as queue_check  # noqa: E402
import _queues as queues  # noqa: E402


def write_item(folder: Path, stamp: str, title: str, tags: str, status: str = "todo", priority: str = "high", plan: tuple[str, ...] = ()) -> None:
    body = f"---\ncreated: x\nstatus: {status}\npriority: {priority}\ntags: [{tags}]\n---\n\n# {title}\n"
    if plan:
        body += "\n\n## Plan\n\n" + "\n".join(f"- {line}" for line in plan) + "\n"
    (folder / f"{stamp}-slug.md").write_text(body, encoding="utf-8")


@pytest.fixture(autouse=True)
def roomy_disk(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(queues.shutil, "disk_usage", lambda path: SimpleNamespace(free=100 * 2**30))


@pytest.fixture(autouse=True)
def fresh_repos() -> None:
    # 180426: repos_under is memoised per process, and each test builds its own repos
    queue_check.repos_under.cache_clear()


@pytest.fixture
def paths(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> queues.Paths:
    monkeypatch.setattr(queues, "INSTALLED", tmp_path / "no-installed-copy")
    monkeypatch.setattr(queues, "RENDER_PNG", False)
    monkeypatch.setattr(queues, "REPOS", tmp_path)  # the sweep reads git there, never the real repos
    monkeypatch.setattr(queues.build_state, "read_heat", lambda: None)  # notifyutil can take its whole timeout in the sandbox
    folder = tmp_path / "product-backlog"
    folder.mkdir()
    write_item(folder, "20261203000001", "Alpha", "bug, arch, code-doing", priority="top")
    write_item(folder, "20261203000002", "Beta", "enh, macs, code-todo", priority="high")
    write_item(folder, "20261203000003", "Gamma", "imp, miha, code-todo", priority="immediate")
    write_item(folder, "20261203000004", "Delta", "imp, test-todo, pause", priority="low")
    write_item(folder, "20261203000005", "Eps", "job, code-doing, needs-human", priority="low")
    write_item(folder, "20261203000006", "Zeta", "job, analyse-todo", priority="none")
    write_item(folder, "20261203000007", "Closed", "job, install-doing", status="done")
    write_item(folder, "20261203000008", "Plain", "job", priority="medium")
    (folder / "_index.md").write_text("# index\n", encoding="utf-8")
    (tmp_path / "queues.toml").write_text(FIXTURE_CONTROLS, encoding="utf-8")  # 103504: the stall settings are required, so the fixture states them, beside the sections check wants
    return queues.Paths(folder, tmp_path / "queues.toml", tmp_path / "out", tmp_path / "builds.json", tmp_path / "build-queue.toml")


@pytest.fixture
def fake(tmp_path_factory: pytest.TempPathFactory, monkeypatch: pytest.MonkeyPatch) -> Path:
    tools = tmp_path_factory.mktemp("bin")
    log   = tools / "log"
    exe   = tools / "pbl-tools"
    exe.write_text(
        '#!/bin/sh\necho "$@" >> "' + str(log) + '"\n'
        'if [ "$1" = new ]; then\n'
        '  while [ $# -gt 0 ]; do [ "$1" = --backlog ] && dir="$2"; shift; done\n'
        '  n=$(ls "$dir" | wc -l)\n'
        '  f="$dir/20261203$(printf %06d $((900 + n)))-child.md"\n'
        '  printf -- "---\\nstatus: todo\\n---\\n\\n# child\\n" > "$f"\n'
        '  echo "$f"\nfi\n',
        encoding="utf-8",
    )
    exe.chmod(0o755)
    monkeypatch.setenv("PATH", f"{tools}:/usr/bin:/bin")
    monkeypatch.setenv("MICA_AGENT", "tester")
    return log


def calls(log: Path) -> list[str]:
    return [line.split("--id ")[1] for line in log.read_text(encoding="utf-8").splitlines() if "--id " in line] if log.exists() else []


def fid(seed: str) -> str:
    return hashlib.sha1(seed.encode("utf-8")).hexdigest()


def load(paths: queues.Paths) -> queues.Queues:
    return queues.Queues.from_paths(paths)


def run(paths: queues.Paths, *args: str) -> int:
    return queues.main(["--backlog", str(paths.backlog), "--controls", str(paths.controls), "--out", str(paths.out), "--builds", str(paths.builds), "--build-controls", str(paths.build_controls), *args])


def test_priorities_rank_immediate_first() -> None:
    assert queues.rank("immediate") < queues.rank("top") < queues.rank("none") < queues.rank("odd")


@pytest.mark.parametrize("value, expected", [(None, None), ("none", None), (0, 0), (3, 3), ("2", 2)])
def test_parse_limit(value: object, expected: int | None) -> None:
    assert queues.parse_limit(value) == expected


@pytest.mark.parametrize("value", ["many", -1, 1.5])
def test_parse_limit_refuses(value: object) -> None:
    with pytest.raises(queues.QueueError):
        queues.parse_limit(value)


def test_parse_target() -> None:
    assert queues.parse_target("code") == ("code", "todo")
    assert queues.parse_target("review-code-doing") == ("review-code", "doing")
    assert queues.parse_target("review-code") == ("review-code", "todo")
    with pytest.raises(queues.QueueError, match="unknown stage nope"):
        queues.parse_target("nope")


def test_stage_of_takes_the_first_queue_tag() -> None:
    assert queues.stage_of(["bug", "design-done", "review-design-doing"]) == ("design", "done")
    assert queues.stage_of(["bug", "review-design-doing"]) == ("review-design", "doing")
    assert queues.stage_of(["bug"]) is None


def test_control_admits_by_priority() -> None:
    gate = queues.Control("immediate")
    assert [gate.admits(p) for p in ("immediate", "top", "none")] == [True, False, False]
    high = queues.Control("high")
    assert [high.admits(p) for p in ("top", "high", "medium")] == [True, True, False]
    assert queues.Control().admits("none")


def test_closed_admits_no_priority() -> None:
    gate = queues.Control("ubermax")
    assert not gate.admits("immediate") and gate.describe() == "no limit · closed"
    assert queues.Controls.from_path(Path("/nonexistent")).changed("install", "closed", None).queues["install"].open_for == "ubermax"


def test_control_describes() -> None:
    assert queues.Control().describe() == "no limit · fully open"
    assert queues.Control("high", 2).describe() == "limit 2 (limits off) · open for high and above"
    assert queues.Control("none", 2, limited=True).describe() == "limit 2 · fully open"
    assert queues.Control("immediate").describe() == "no limit · open for immediate only"


def test_controls_default_and_round_trip(tmp_path: Path) -> None:
    missing = queues.Controls.from_path(tmp_path / "none.toml")
    assert set(missing.queues) == set(queues.QUEUES) and missing.queues["code"] == queues.Control()
    changed = missing.changed("code", "high", None)
    target  = tmp_path / "queues.toml"
    changed.to_path(target)
    again   = queues.Controls.from_path(target)
    assert again.queues["code"] == queues.Control("high", None) and "[heavy]" not in target.read_text(encoding="utf-8")


def test_controls_keep_the_board_section_through_a_rewrite_112554(tmp_path: Path) -> None:
    source = tmp_path / "queues.toml"
    source.write_text(FIXTURE_CONTROLS, encoding="utf-8")
    target = tmp_path / "again.toml"
    queues.Controls.from_path(source).changed("code", "high", None).to_path(target)
    assert queues.Controls.from_path(target).other["board"] == {"floor": 55, "heat-every": 60}


def test_controls_keep_unknown_keys_such_as_enforce(tmp_path: Path) -> None:
    target = tmp_path / "queues.toml"
    target.write_text('[code]\nopen-for = "none"\nlimit = 2\nenforce = false\nnote = "x"\n', encoding="utf-8")
    queues.Controls.from_path(target).changed("code", "low", None).to_path(target)
    text = target.read_text(encoding="utf-8")
    assert "enforce = false" in text and 'note = "x"' in text and 'open-for = "low"' in text
    assert queues.toml_value(True) == "true" and queues.toml_value(3) == "3"


def test_stage_controls_live_in_arch_and_build_controls_are_read_only(paths: queues.Paths, tmp_path: Path) -> None:
    defaults = queues.Paths.default()
    assert defaults.controls.parent == defaults.out and defaults.build_controls == defaults.builds.parent / "build-queue.toml"
    paths.build_controls.write_text('limit = 3\nenforce = true\n', encoding="utf-8")
    assert load(paths).build_state().controls == queues.build_state.BuildControls(3, None, True)
    with pytest.raises(queues.QueueError, match="build-queue set"):
        load(paths).set_control("heavy", limit="3")


def test_controls_refuse_a_bad_entrance() -> None:
    with pytest.raises(queues.QueueError, match="a queue.s threshold is ubermax"):
        queues.Controls.from_path(Path("/nonexistent")).changed("code", "sometimes", None)


def test_move_json_round_trip_and_back() -> None:
    move = queues.Move("t", "1", "test-doing", "code-todo", "me")
    assert queues.Move.from_json(move.to_json()) == move and move.is_back
    assert not queues.Move("t", "1", "", "code-todo", "me").is_back
    assert not queues.Move("t", "1", "code-doing", "test-todo", "me").is_back


def test_show_lists_each_queue(paths: queues.Paths) -> None:
    out = load(paths).show("code")
    assert out.splitlines()[0] == "code · 2 todo, 1 doing / no limit · fully open"
    assert "doing 000001 top       Alpha" in out and "todo  000003 immediate Gamma" in out
    assert "(waiting on the human)" in out and out.index("000003") < out.index("000002")


def test_show_all_lists_stages_and_build(paths: queues.Paths) -> None:
    out = load(paths).show(None)
    assert "analyse · 1 todo, 0 doing /" in out and "install · 0 todo, 0 doing /" in out and "(empty)" in out and out.endswith("heavy · limit 2, not enforced, entrance open")
    assert "\nbuild-test · 0 todo, 0 doing /" in out and load(paths).show("build-test").startswith("build-test · 0 todo, 0 doing /")
    assert load(paths).show("heavy") == "heavy · limit 2, not enforced, entrance open"
    paths.builds.write_text(json.dumps([{"item": "000001", "state": "held"}]), encoding="utf-8")
    assert load(paths).show("heavy").splitlines()[1] == "  claim 000001 held"


def test_next_respects_entrance_limit_and_held(paths: queues.Paths) -> None:
    run(paths, "entrance", "code", "immediate")
    assert load(paths).next("code") == "000003 immediate Gamma"
    run(paths, "entrance", "code", "none")
    run(paths, "limits", "on")
    run(paths, "limit", "code", "2")
    assert load(paths).next("code") == "000003 immediate Gamma"
    run(paths, "limit", "code", "0")
    assert load(paths).next("code") == "nothing may start in code"
    run(paths, "limit", "code", "none")
    assert [line.split()[0] for line in load(paths).next("code").splitlines()] == ["000003", "000002"]
    run(paths, "limit", "code", "2")
    assert load(paths).next("code") == "000003 immediate Gamma"
    assert load(paths).next("code", True) == "nothing may start in code: pull is off"
    run(paths, "pull", "code", "on")
    assert [line.split()[0] for line in load(paths).next("code", True).splitlines()] == ["000003", "000002"]
    run(paths, "pull", "code", "off")
    assert load(paths).next("code", True) == "nothing may start in code: pull is off"


def png_tool(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, body: str) -> None:
    tools = tmp_path / "png-bin"
    tools.mkdir(exist_ok=True)
    exe = tools / "image-tools"
    exe.write_text("#!/bin/sh\n" + body, encoding="utf-8")
    exe.chmod(0o755)
    monkeypatch.setenv("PATH", f"{tools}{os.pathsep}/usr/bin{os.pathsep}/bin")
    monkeypatch.setattr(queues, "RENDER_PNG", True)


def test_drawing_renders_each_chart_as_a_png_beside_its_svg(paths: queues.Paths, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    png_tool(tmp_path, monkeypatch, 'echo png > "$5"\n')
    load(paths).draw(None)
    assert (paths.out / "backlog-queues.png").read_text(encoding="utf-8") == "png\n" and (paths.out / "build-queue.png").exists()
    assert (paths.out / "backlog-queues.svg").exists() and not list(paths.out.glob(".*.tmp.png"))


def test_two_programs_writing_one_file_at_once_do_not_take_each_others_temp_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # 2026-12-11 20:01-20:17: the minute sweep and another draw both used .check.txt.tmp; one moved it away and the other failed
    target, real = tmp_path / "check.txt", Path.replace
    def other_program_finishes_first(self: Path, to: Path) -> Path:
        monkeypatch.setattr(Path, "replace", real)
        with monkeypatch.context() as other:
            other.setattr(os, "getpid", lambda: 999999)
            queues.write_atomically(target, "other\n")
        return real(self, to)
    monkeypatch.setattr(Path, "replace", other_program_finishes_first)
    queues.write_atomically(target, "mine\n")
    assert target.read_text(encoding="utf-8") == "mine\n" and not list(tmp_path.glob(".*.tmp"))


def test_two_programs_rendering_one_png_at_once_use_their_own_temp_files(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    png_tool(tmp_path, monkeypatch, f'echo png > "$5"\necho "$5" >> "{tmp_path / "outputs"}"\n')
    svg = tmp_path / "chart.svg"
    svg.write_text("<svg/>", encoding="utf-8")
    for pid in (111, 222):
        monkeypatch.setattr(os, "getpid", lambda pid=pid: pid)
        queues.render_png(svg)
    outputs = (tmp_path / "outputs").read_text(encoding="utf-8").split()
    assert len(set(outputs)) == 2 and (tmp_path / "chart.png").exists() and not list(tmp_path.glob(".*.tmp.png"))


def test_a_missing_or_failing_image_tools_leaves_the_svgs_drawn(paths: queues.Paths, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(queues, "RENDER_PNG", True)
    monkeypatch.setenv("PATH", str(tmp_path / "nothing"))
    load(paths).draw(None)
    assert (paths.out / "backlog-queues.svg").exists() and not list(paths.out.glob("*.png"))
    png_tool(tmp_path, monkeypatch, 'echo half > "$5"\nexit 1\n')
    load(paths).draw(None)
    assert (paths.out / "backlog-queues.svg").exists() and not list(paths.out.glob("*.png")) and not list(paths.out.glob(".*.tmp.png"))


def test_a_failed_or_slow_render_removes_the_old_png(paths: queues.Paths, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    png_tool(tmp_path, monkeypatch, 'echo png > "$5"\n')
    load(paths).draw(None)
    assert (paths.out / "backlog-queues.png").exists()
    png_tool(tmp_path, monkeypatch, "exit 1\n")
    load(paths).draw(None)
    assert not (paths.out / "backlog-queues.png").exists()
    png_tool(tmp_path, monkeypatch, 'echo png > "$5"\n')
    load(paths).draw(None)
    monkeypatch.setattr(queues, "PNG_TIMEOUT", 0.2)
    png_tool(tmp_path, monkeypatch, "exec sleep 5\n")
    load(paths).draw(None)
    assert not (paths.out / "backlog-queues.png").exists()


def test_move_rewrites_the_tags_and_logs_it(paths: queues.Paths, fake: Path) -> None:
    assert load(paths).move("000002", "review-code") == "000002: code-todo → review-code-todo"
    assert calls(fake) == ["20261203000002 --set enh macs review-code-todo"]
    [move] = queues.Moves(paths.moves).read()
    assert (move.item, move.source, move.target, move.who) == ("20261203000002", "code-todo", "review-code-todo", "tester")


@pytest.mark.parametrize("missing", [False, True])
def test_a_stage_move_start_logs_and_asks_for_a_redraw_even_without_the_measures_module(paths: queues.Paths, real: None, monkeypatch: pytest.MonkeyPatch, missing: bool) -> None:
    monkeypatch.setattr(queues, "DRAW_AFTER_MOVE", True)
    monkeypatch.setattr(queues.build_state, "read_heat", lambda: None)
    if missing:
        monkeypatch.setitem(sys.modules, "queue_measures", None)  # an import now raises ImportError
    assert load(paths).start("000002", by="stage-move") == "000002: code-todo → code-doing"
    [move] = queues.Moves(paths.moves).read()
    assert (move.target, move.by) == ("code-doing", "stage-move")
    assert len(list((paths.out / "board-requests").glob("*"))) == 1  # 112554: the board loop draws, not the move


def test_a_move_from_the_command_line_logs_it_and_asks_for_a_redraw(paths: queues.Paths, fake: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(queues, "DRAW_AFTER_MOVE", True)
    monkeypatch.setattr(queues.build_state, "read_heat", lambda: None)
    assert run(paths, "move", "000002", "review-code") == 0
    [move] = queues.Moves(paths.moves).read()
    assert (move.source, move.target, move.who) == ("code-todo", "review-code-todo", "tester")
    assert list((paths.out / "board-requests").glob("*"))


def test_every_write_that_moves_items_redraws_once_when_called_directly(paths: queues.Paths, real: None, monkeypatch: pytest.MonkeyPatch) -> None:
    drawn: list[int] = []
    monkeypatch.setattr(queues, "DRAW_AFTER_MOVE", True)
    monkeypatch.setattr(queues.queue_board, "request", lambda out: drawn.append(1))
    write_item(paths.backlog, "20261203000030", "Reviewing", "imp, arch, review-code-todo")
    loaded = load(paths)
    loaded.start("000002")
    loaded.finish("000002")
    loaded.start("000030")
    loaded.send_back("000030")
    loaded.set_switch("code", "notify", "on")
    assert len(drawn) == 5
    with pytest.raises(queues.QueueError):
        loaded.start("000008")
    assert len(drawn) == 5


def test_a_call_inside_another_draws_only_at_the_outer_one(monkeypatch: pytest.MonkeyPatch) -> None:
    drawn: list[str] = []
    monkeypatch.setattr(queues, "DRAW_AFTER_MOVE", True)

    monkeypatch.setattr(queues.queue_board, "request", lambda out: drawn.append("drew"))

    class Fake:
        paths = SimpleNamespace(out=Path("unused"))

        @queues.redrawn
        def inner(self) -> str:
            return "inner"

        @queues.redrawn
        def outer(self) -> str:
            drawn.append(self.inner())
            return "outer"

    assert Fake().outer() == "outer"
    assert drawn == ["inner", "drew"]
    assert queues.DRAWING == []


def test_a_command_that_moves_nothing_draws_nothing(paths: queues.Paths, fake: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(queues.build_state, "read_heat", lambda: None)
    assert run(paths, "show") == 0
    assert not (paths.out / "backlog-queues.svg").exists()


def test_the_board_shows_the_flow_figures_and_keeps_them_until_a_move_is_logged(paths: queues.Paths, fake: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    runs: list[Path] = []
    monkeypatch.setattr(queues.Queues, "measures", lambda self, repo: runs.append(repo) or f"figures {len(runs)}")
    load(paths).draw(None)
    assert "<h2>Flow, by week</h2><pre>figures 1</pre>" in (paths.out / "backlog-board.html").read_text(encoding="utf-8")
    load(paths).draw(None)
    assert len(runs) == 1
    load(paths).move("000002", "review-code")
    os.utime(paths.out / queues.MEASURES_FILE, (1, 1))
    load(paths).draw(None)
    assert len(runs) == 2
    monkeypatch.setattr(queues.Queues, "measures", lambda self, repo: (_ for _ in ()).throw(OSError("no git")))
    os.utime(paths.out / queues.MEASURES_FILE, (1, 1))
    assert load(paths).measures_text() == "figures 2"
    (paths.out / queues.MEASURES_FILE).unlink()
    assert load(paths).measures_text() == "measures unavailable: no git"


def test_the_measures_verb_reports_the_logged_weeks(paths: queues.Paths, fake: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert run(paths, "measures") == 0
    assert capsys.readouterr().out.startswith("no moves recorded yet")
    moves = queues.Moves(paths.moves)
    moves.append(queues.Move("2026-12-07T10:00:00+08:00", "20261203000002", "", "code-todo", "x"))
    moves.append(queues.Move("2026-12-08T10:00:00+08:00", "20261203000002", "code-todo", "closed", "x"))
    assert run(paths, "measures") == 0
    assert "2026-12-07" in capsys.readouterr().out


def test_no_other_write_draws_the_chart(paths: queues.Paths, fake: Path) -> None:
    queues_ = load(paths)
    queues_.move("000002", "review-code")
    queues_.set_control("code", entrance="high")
    queues_.set_control("code", limit="1")
    queues_.needs_human("000002", clear=False)
    queues_.size("000002", "small")
    queues_.size("000002", "full", "why")
    assert not (paths.out / "backlog-queues.svg").exists() and not (paths.out / "backlog-board.html").exists()
    queues_.draw(None)
    svg = (paths.out / "backlog-queues.svg").read_text(encoding="utf-8")
    assert ">build<" in svg


def test_the_chart_file_says_which_code_drew_it() -> None:
    comment = queues.writer_comment()
    assert re.fullmatch(r"<!-- drawn by _?queues\.py [0-9a-f]{12} -->\n", comment)
    assert hashlib.sha256(Path(queues.__file__).read_bytes()).hexdigest()[:12] in comment


def test_a_drawn_chart_starts_with_the_writer_comment(paths: queues.Paths) -> None:
    load(paths).draw(None)
    assert (paths.out / "backlog-queues.svg").read_text(encoding="utf-8").startswith(queues.writer_comment() + "<svg")


def test_review_test_sits_between_test_and_build_release_open_for_every_priority(paths: queues.Paths) -> None:
    assert queues.STAGES[queues.STAGES.index("test") + 1] == "review-test" and queues.STAGES[queues.STAGES.index("review-test") + 1] == "human-review" and queues.STAGES[queues.STAGES.index("human-review") + 1] == "regression" and queues.STAGES[queues.STAGES.index("regression") + 1] == "build-release" and queues.STAGES[queues.STAGES.index("build-release") + 1] == "publish"
    assert load(paths).controls.queues["review-test"].open_for == "none"
    write_item(paths.backlog, "20261203000020", "Reviewing", "imp, miha, review-test-doing")
    assert queues.stage_of(["review-test-doing"]) == ("review-test", "doing")
    chart = queues.Chart.from_queues(load(paths), "now")
    assert "review-test" in [column.name for column in chart.columns] and "review-test doing: " in chart.to_svg()
    assert '<section class="stage review"><h2>review test</h2>' in queues.Board.from_queues(load(paths), "now").to_html()


def test_move_an_item_with_no_stage_and_unchanged(paths: queues.Paths, fake: Path) -> None:
    assert load(paths).move("000008", "analyse") == "000008: no stage → analyse-todo"
    assert load(paths).move("000002", "code-todo") == "000002: already code-todo"
    assert calls(fake) == ["20261203000008 --set job analyse-todo"]


def test_a_heatless_redraw_still_reads_the_heat(paths: queues.Paths, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(queues.build_state, "read_heat", lambda: 2)
    paths.build_controls.write_text("limit = 2\nenforce = true\n", encoding="utf-8")
    queues.Queues.from_paths(paths).redraw()
    assert "heat is heavy" in (paths.out / queues.BUILD_CHART_FILE).read_text(encoding="utf-8")
    queues.Queues.from_paths(paths).redraw(None)
    assert "heat is heavy" not in (paths.out / queues.BUILD_CHART_FILE).read_text(encoding="utf-8")


def test_a_redraw_parses_the_moves_log_once(paths: queues.Paths, monkeypatch: pytest.MonkeyPatch) -> None:
    lines = [queues.Move("2026-12-06T10:00:00+08:00", f"20261203{n:06d}", "code-todo", "design-todo", "x").to_json() for n in range(1, 9)]
    paths.out.mkdir(parents=True, exist_ok=True)
    paths.moves.write_text("\n".join(lines) + "\n", encoding="utf-8")
    parsed: list[str] = []
    real = queues.Move.from_json.__func__
    monkeypatch.setattr(queues.Move, "from_json", classmethod(lambda cls, line: parsed.append(line) or real(cls, line)))
    load(paths).redraw()
    assert len(parsed) == len(lines)


def parses(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    parsed: list[str] = []
    real = queues.backlog.Item.from_path.__func__
    monkeypatch.setattr(queues.backlog.Item, "from_path", classmethod(lambda cls, path: parsed.append(path.name[8:14]) or real(cls, path)))
    return parsed


def test_a_reload_reparses_only_the_items_that_changed(paths: queues.Paths, monkeypatch: pytest.MonkeyPatch) -> None:
    loaded = load(paths)
    parsed = parses(monkeypatch)
    write_item(paths.backlog, "20261203000002", "Beta again", "enh, macs, code-doing")
    (paths.backlog / "20261203000008-slug.md").unlink()
    write_item(paths.backlog, "20261203000030", "New", "job, code-todo")
    again = loaded.reloaded()
    assert sorted(parsed) == ["000002", "000030"]
    assert [item.title for item in again.items if item.id in ("000002", "000008", "000030")] == ["Beta again", "New"]


def test_move_does_not_parse_the_backlog_again_and_does_not_draw(paths: queues.Paths, fake: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    loaded = load(paths)
    parsed = parses(monkeypatch)
    loaded.move("000002", "review-code")
    assert parsed == ["000002"] and not (paths.out / "backlog-board.html").exists()  # 022745: the one fresh read under the lock


def log_moves(paths: queues.Paths, *rows: tuple[str, str, str, str]) -> queues.Moves:
    moves = queues.Moves(paths.moves)
    for time_, item, source, target in rows:
        moves.append(queues.Move(f"2026-12-07T{time_}+08:00", item, source, target, "x"))
    return moves


def test_waits_run_from_a_stage_todo_to_its_doing(paths: queues.Paths) -> None:
    moves = log_moves(
        paths,
        ("10:00:00", "a", "build-test-todo", "build-test-doing"),
        ("10:00:00", "a", "code-done", "test-todo"),
        ("10:10:00", "a", "test-todo", "test-doing"),
        ("10:00:00", "b", "code-done", "test-todo"),
        ("10:30:00", "b", "test-todo", "test-doing"),
        ("10:40:00", "b", "test-doing", "test-todo"),
        ("10:50:00", "b", "test-todo", "test-doing"),
    )
    assert moves.waits() == {"test": [600.0, 1800.0, 600.0]}


def test_a_wait_counts_only_a_move_out_of_that_stages_todo(paths: queues.Paths) -> None:
    moves = log_moves(
        paths,
        ("10:00:00", "a", "code-done", "test-todo"),
        ("10:05:00", "a", "test-todo", "code-todo"),
        ("11:00:00", "a", "code-done", "test-doing"),
    )
    assert moves.waits() == {}


def test_waits_keep_only_those_that_ended_inside_the_period(paths: queues.Paths) -> None:
    moves = log_moves(paths, ("09:00:00", "a", "x", "test-todo"), ("09:10:00", "a", "test-todo", "test-doing"), ("11:00:00", "b", "x", "test-todo"), ("11:30:00", "b", "test-todo", "test-doing"))
    since = queues.datetime.fromisoformat("2026-12-07T10:00:00+08:00")
    assert moves.waits(since) == {"test": [1800.0]}
    assert moves.waits(until=since) == {"test": [600.0]}


def test_the_waits_report_gives_median_and_p90_by_stage(paths: queues.Paths, capsys: pytest.CaptureFixture[str]) -> None:
    log_moves(paths, *[row for n, minutes in enumerate((10, 20, 30, 40)) for row in (("10:00:00", f"i{n}", "x", "test-todo"), (f"10:{minutes}:00", f"i{n}", "test-todo", "test-doing"))])
    assert run(paths, "waits") == 0
    assert capsys.readouterr().out.splitlines()[1].split() == ["test", "4", "25.0", "m", "40.0", "m"]


def test_the_waits_report_says_so_when_there_are_none(paths: queues.Paths) -> None:
    assert queues.Moves(paths.moves).report_waits() == "no waits in that period"


def test_the_moves_log_is_read_again_after_it_changes(paths: queues.Paths) -> None:
    moves = queues.Moves(paths.moves)
    assert moves.read() == []
    move = queues.Move("2026-12-06T10:00:00+08:00", "20261203000001", "code-todo", "design-todo", "x")
    moves.append(move)
    assert moves.read() == [move] and moves.backs("20261203000001") == [move]
    moves.append(move)
    assert len(moves.read()) == 2 and len(moves.backs("20261203000001")) == 2


def test_move_to_design_todo_warns_of_a_passed_design(paths: queues.Paths, fake: Path) -> None:
    write_item(paths.backlog, "20261206000020", "Designed", "enh, macs, code-todo", plan=("design [d](../2026-12-06-d-design.md)", "review: passed"))
    write_item(paths.backlog, "20261206000021", "Undesigned", "enh, macs, code-todo", plan=("design [e](../2026-12-06-e-design.md)", "review: fixes asked"))
    warned = load(paths).move("000020", "design")
    assert warned.splitlines() == ["000020: code-todo → design-todo", "warning: 000020's Plan names a design that passed review (2026-12-06-d-design.md); it may belong at review-design-done"]
    assert load(paths).move("000021", "design") == "000021: code-todo → design-todo"
    assert "warning" not in load(paths).move("000020", "code")


def test_move_may_skip_and_go_back(paths: queues.Paths, fake: Path) -> None:
    assert load(paths).move("000006", "test") == "000006: analyse-todo → test-todo"
    assert load(paths).move("000006", "code-todo") == "000006: analyse-todo → code-todo"
    assert calls(fake)[-1] == "20261203000006 --set job code-todo"


def test_move_to_doing_refused_past_a_closed_entrance(paths: queues.Paths, fake: Path) -> None:
    run(paths, "entrance", "code", "top")
    with pytest.raises(queues.QueueError, match="queue is open for top and above, so 000002 .high. waits in todo"):
        load(paths).move("000002", "code-doing")
    assert load(paths).move("000003", "code-doing") == "000003: code-todo → code-doing"


def test_limits_off_ignore_the_limit_and_keep_the_threshold(paths: queues.Paths, fake: Path) -> None:
    run(paths, "limit", "code", "1")
    run(paths, "entrance", "code", "immediate")
    assert load(paths).next("code") == "000003 immediate Gamma"
    assert load(paths).move("000003", "code-doing") == "000003: code-todo → code-doing"


def test_limits_on_keep_the_threshold_and_write_the_switch(paths: queues.Paths, capsys: pytest.CaptureFixture[str]) -> None:
    run(paths, "entrance", "code", "immediate")
    assert run(paths, "limits", "on") == 0
    assert "limits on: each stage's limit holds" in capsys.readouterr().out
    assert "[limits]\non = true" in paths.controls.read_text(encoding="utf-8")
    on = load(paths)
    assert on.controls.limits and on.controls.queues["code"].gate == "open for immediate only" and on.controls.queues["code"].short_gate == "immediate" and not on.controls.queues["code"].admits("low")
    assert on.next("code") == "000003 immediate Gamma"
    assert run(paths, "limits", "off") == 0
    assert "[limits]" not in paths.controls.read_text(encoding="utf-8") and load(paths).next("code") == "000003 immediate Gamma"


def test_a_limit_is_drawn_and_noted_only_while_it_holds(paths: queues.Paths) -> None:
    run(paths, "limit", "code", "2")
    off = queues.Snapshot.from_queues(load(paths), "now")
    assert off.stage("code").limit is None and "limit" not in off.stage("code").note
    assert "limit 2 (limits off)" in load(paths).show("code")
    run(paths, "limits", "on")
    on = queues.Snapshot.from_queues(load(paths), "now")
    assert on.stage("code").limit == 2 and "limit 2" in on.stage("code").note
    assert "limit 2 (limits off)" not in load(paths).show("code")


def test_limits_refuse_a_bad_word(paths: queues.Paths) -> None:
    with pytest.raises(queues.QueueError, match="on or off"):
        load(paths).set_limits("maybe")


def test_move_to_doing_refused_at_the_limit(paths: queues.Paths, fake: Path) -> None:
    run(paths, "limits", "on")
    run(paths, "limit", "code", "1")
    with pytest.raises(queues.QueueError, match="code has 1 doing, at its limit 1"):
        load(paths).move("000002", "code-doing")
    run(paths, "limit", "code", "2")
    assert load(paths).move("000002", "code-doing") == "000002: code-todo → code-doing"


def test_an_item_put_back_from_doing_to_todo_in_one_queue_waits_below_the_gate_again(paths: queues.Paths, fake: Path) -> None:
    moves = queues.Moves(paths.moves)
    moves.append(queues.Move("2026-12-06T10:00:00+08:00", "20261203000002", "", "code-doing", "x"))
    moves.append(queues.Move("2026-12-06T10:00:00+08:00", "20261203000002", "code-doing", "code-todo", "x"))
    run(paths, "entrance", "code", "closed")
    item = next(item for item in load(paths).items if item.id == "000002")
    assert "waits in todo" in load(paths).may_start(item, "code")
    assert load(paths).split_at_gate("code", [item]) == ([], [item])


def test_an_item_bounced_back_from_review_code_waits_below_the_gate_234719(paths: queues.Paths, fake: Path) -> None:
    moves = queues.Moves(paths.moves)
    moves.append(queues.Move("2026-12-06T10:00:00+08:00", "20261203000002", "", "code-doing", "x"))
    moves.append(queues.Move("2026-12-06T10:00:00+08:00", "20261203000002", "code-doing", "review-code-todo", "x"))
    moves.append(queues.Move("2026-12-06T10:00:00+08:00", "20261203000002", "review-code-doing", "code-todo", "x"))
    run(paths, "entrance", "code", "closed")
    item = next(item for item in load(paths).items if item.id == "000002")
    assert load(paths).split_at_gate("code", [item]) == ([], [item])
    assert "waits in todo" in load(paths).may_start(item, "code")
    with pytest.raises(queues.QueueError, match="waits in todo"):
        load(paths).move("000002", "code-doing")


def test_queues_next_skips_a_sent_back_item_below_the_gate_234719(paths: queues.Paths, fake: Path) -> None:
    moves = queues.Moves(paths.moves)
    moves.append(queues.Move("2026-12-06T10:00:00+08:00", "20261203000002", "", "code-doing", "x"))
    moves.append(queues.Move("2026-12-06T10:00:00+08:00", "20261203000002", "code-doing", "review-code-todo", "x"))
    moves.append(queues.Move("2026-12-06T10:00:00+08:00", "20261203000002", "review-code-doing", "code-todo", "x"))
    run(paths, "entrance", "code", "closed")
    assert "000002" not in [item.id for item in load(paths).ready("code")]
    assert "000002" not in load(paths).next("code", False)


def test_a_sent_back_item_is_drawn_below_the_gate_234719(paths: queues.Paths, fake: Path) -> None:
    moves = queues.Moves(paths.moves)
    moves.append(queues.Move("2026-12-07T10:00:00+08:00", "20261203000002", "", "code-doing", "x"))
    moves.append(queues.Move("2026-12-07T10:01:00+08:00", "20261203000002", "code-doing", "review-code-todo", "x"))
    moves.append(queues.Move("2026-12-07T10:02:00+08:00", "20261203000002", "review-code-doing", "code-todo", "x"))
    run(paths, "entrance", "code", "closed")
    snap  = queues.Snapshot.from_queues(load(paths), "now")
    assert snap.items["20261203000002"].reasons == (queues.BELOW,)
    code  = queues.Chart.from_snapshot(snap).columns[next(index for index, stage in enumerate(snap.stages) if stage.name == "code")]
    assert code.below["high"] == 1 and code.counts[0]["high"] == 0
    svg = queues.Chart("now", (code,)).to_svg()
    assert "resumed" not in svg and svg.count(f'rx="1.5" fill="none" stroke="{queues.PRIORITY_COLORS["high"]}"') == 1
    assert [key for key, labels in code.items.items() if any(label.startswith("000002 ") for label in labels)] == [(0, "below", "high")]
    assert '<a href="#pop-code-todo-high-below">' in svg and 'id="pop-code-todo-high-below" class="pop" display="none"' in svg


def test_an_entry_is_labelled_by_its_short_id_and_slug() -> None:
    entry = queues.Entry("070947", "20261213070947", "t", "top", "open", "macs", ("macs",), "analyse", "todo", "20261213070947-markdown-and-svg-files-open.md")  # type: ignore[arg-type]
    assert entry.id_and_slug == "070947 markdown-and-svg-files-open"


def test_a_click_on_a_segment_pops_up_its_items_and_a_click_anywhere_else_shuts_it() -> None:
    items  = {(0, "", "top"): ("000001 one", "000002 two"), (0, "below", "low"): ("000003 three",)}
    column = queues.Column("code", (Counter(top=2, high=1), Counter(), Counter()), "high +", Counter(low=1), items=items)
    svg    = queues.Chart("now", (column,)).to_svg()
    assert '<a href="#pop-code-todo-top-free"><rect' in svg and '<a href="#pop-code-todo-low-below"><rect' in svg and "pop-code-todo-high" not in svg
    pops = re.findall(r'<a href="#shut" id="([^"]+)" class="pop" display="none">(.*?)</a>', svg)
    assert [name for name, _ in pops] == ["pop-code-todo-low-below", "pop-code-todo-top-free"]
    assert ">code todo · top · 2<" in pops[1][1] and ">000001 one<" in pops[1][1] and ">000002 two<" in pops[1][1]
    assert ".pop:target{display:inline}" in svg and '<a href="#shut" class="shut"><rect' in svg
    assert svg.index('id="pop-code-todo-top-free"') > svg.rindex('<a href="#pop-code-todo-top-free">')


def test_a_long_pop_up_wraps_into_columns_and_stays_on_the_canvas() -> None:
    labels = tuple(f"{number:06} item-{number}" for number in range(100))
    chart  = queues.Chart("now", (queues.Column("code", (Counter(low=100), Counter(), Counter()), None, items={(0, "", "low"): labels}),))
    svg    = chart.to_svg()
    width  = float(re.search(r'<svg [^>]*width="(\d+)"', svg)[1])  # type: ignore[index]
    box    = re.search(r'class="pop" display="none">.*?<rect x="([\d.]+)" y="([\d.]+)" width="([\d.]+)" height="([\d.]+)" rx="6"', svg)
    x, y, _, height = (float(value) for value in box.groups())  # type: ignore[union-attr]
    assert x >= 4 and y >= 4 and y + height <= chart.HEIGHT - 4 and svg.count('class="row"') == 100
    assert len({float(column) for column in re.findall(r'<text x="([\d.]+)" y="[\d.]+" class="row"', svg)}) > 1 and width > 0


def test_only_an_item_blocked_below_the_gate_is_drawn_as_an_outline() -> None:
    plain  = queues.Column("code", (Counter(medium=1), Counter(), Counter()), "immediate")
    marked = queues.Column("code", (Counter(medium=1), Counter(), Counter()), "immediate", Counter(low=2))
    assert 'rx="1.5" fill="none" stroke=' not in queues.Chart("now", (plain,)).to_svg()
    drawn = queues.Chart("now", (marked,)).to_svg()
    assert drawn.count('rx="1.5" fill="none" stroke=') == 1 and f'stroke="{queues.PRIORITY_COLORS["low"]}"' in drawn
    assert "code todo: low 2 below the gate: blocked until the gate opens (column total 3)" in drawn


def test_the_chart_page_fills_its_window_holds_the_svg_inline_and_runs_no_script() -> None:
    chart = queues.Chart("now", (queues.Column("code", (Counter(high=2), Counter(), Counter()), None),))
    page  = chart.to_html()
    assert '<meta name="viewport" content="width=device-width, initial-scale=1">' in page
    assert "width:100vw;height:100vh" in page and chart.to_svg().strip() in page
    assert "<script" not in page


def test_the_count_of_an_outlined_slice_above_the_cut_is_drawn_in_white_whatever_its_priority() -> None:
    column = queues.Column("code", (Counter(top=2, none=98), Counter(), Counter()), None, Counter(medium=98))
    svg    = queues.Chart("now", (column,)).to_svg()
    counts = re.findall(r'class="count" fill="(#[0-9a-f]+)"[^>]*>([^<]+)<', svg)
    assert ("#f2f2f7", "98") in counts and queues.PRIORITY_COLORS["medium"] not in [colour for colour, _ in counts] and 'rx="1.5" fill="none" stroke=' in svg


def test_a_count_of_three_digits_on_an_outlined_slice_is_squeezed_inside_the_outline() -> None:
    column = queues.Column("code", (Counter(top=2), Counter(), Counter()), None, Counter(low=160))
    chart  = queues.Chart("now", (column,))
    fitted = re.findall(r'class="count" fill="#f2f2f7" textLength="([\d.]+)" lengthAdjust="spacingAndGlyphs">(\d+)<', chart.to_svg())
    assert [number for _, number in fitted] == ["160"] and float(fitted[0][0]) <= chart.WIDTH - 1.5
    narrow = queues.Chart("now", (queues.Column("code", (Counter(top=2), Counter(), Counter()), None, Counter(low=99)),)).to_svg()
    wide   = queues.Chart("now", (queues.Column("code", (Counter(high=150, top=3), Counter(), Counter()), None),)).to_svg()
    assert 'class="count"' in narrow and "textLength" not in narrow and 'class="count"' in wide and "textLength" not in wide


def test_move_refusals(paths: queues.Paths) -> None:
    with pytest.raises(queues.QueueError, match="no item 999999"):
        load(paths).move("999999", "code")
    with pytest.raises(queues.QueueError, match="unknown stage"):
        load(paths).move("000002", "release")
    write_item(paths.backlog, "20261104000001", "Twin", "imp")
    with pytest.raises(queues.QueueError, match="matches more than one item"):
        load(paths).move("000001", "code")


def test_entrance_and_limit_write_the_controls_file(paths: queues.Paths, capsys: pytest.CaptureFixture[str]) -> None:
    assert run(paths, "entrance", "code", "top") == 0
    assert run(paths, "limit", "code", "2") == 0
    assert capsys.readouterr().out.splitlines() == ["code · no limit · open for top and above", "code · limit 2 (limits off) · open for top and above"]
    assert 'open-for = "top"' in paths.controls.read_text(encoding="utf-8")


def test_main_reports_errors(paths: queues.Paths, capsys: pytest.CaptureFixture[str]) -> None:
    assert run(paths, "move", "999999", "code") == 1
    assert run(paths, "limit", "code", "lots") == 1
    assert "queues.py: no item 999999" in capsys.readouterr().err


def test_main_show_next_and_board(paths: queues.Paths, capsys: pytest.CaptureFixture[str]) -> None:
    assert run(paths, "show", "test") == 0 and run(paths, "next", "code") == 0 and run(paths, "board") == 0
    out = capsys.readouterr().out
    assert "test · 1 todo, 0 doing /" in out and "000003 immediate Gamma" in out and "wrote" not in out and (paths.out / "board.json").exists()


def board_for(paths: queues.Paths) -> str:
    queues.Moves(paths.moves).append(queues.Move("2026-12-07T10:00:00+08:00", "20261203000002", "test-doing", "code-todo", "x"))
    paths.builds.write_text(json.dumps({"claims": [{"item": "000001", "state": "held"}, {"item": "000002", "state": "waiting"}]}), encoding="utf-8")
    return queues.Board.from_queues(load(paths), "now").to_html()


def test_board_has_cards_marks_and_columns(paths: queues.Paths) -> None:
    page = board_for(paths)
    assert "<h1>Backlog board</h1>" in page and "as of now" in page and "<h2>code</h2>" in page
    assert re.search(r'<a class="chip waiting" style="--repo:#[0-9a-f]+" href="#i20261203000005" title="Eps">000005</a>', page) and '<a class="chip held" style="--repo:' in page
    assert "Waiting on the human <span" in page and "done <span>" in page and "<h3>code doing</h3>" in page
    assert '<small class="back">↩</small>' in page and "back from test · round 2" in page and "build waiting" in page and '<small class="mark">⚙</small>' in page
    assert '<span class="repo" style="color:' in page and ">macs</span>" in page and "<h2>closed · last day</h2>" in page and 'id="i20261203000007"' in page
    assert page.index(">000003<") < page.index(">000002<")


def test_board_shows_each_stages_threshold_in_words(paths: queues.Paths) -> None:
    # 133537: the board named the limit but not the threshold the chart and `queues.py show` give
    paths.controls.write_text('[code]\nopen-for = "immediate"\nlimit = 0\n\n[design]\nopen-for = "high"\n\n[install]\nopen-for = "closed"\n', encoding="utf-8")
    page = board_for(paths)
    assert '<p class="note">open for immediate only</p>' in page
    assert '<p class="note">open for high and above</p>' in page
    assert '<p class="note">closed</p>' in page
    assert '<p class="note">immediate' not in page


def test_board_has_one_panel_per_item_and_titles_only_there(paths: queues.Paths) -> None:
    page = board_for(paths)
    assert page.count('id="i20261203000005"') == 1 and page.count('href="#i20261203000005"') == 2
    assert '<a href="../product-backlog/20261203000005-slug.md">open the item</a> · <a href="#">close</a>' in page
    outside = re.sub(r'<div class="info".*?</div>', "", page)
    assert "Alpha" not in re.sub(r"<[^>]*>", "", outside) and "Alpha" in page
    assert ".info:target{display:block}" in page


def test_two_items_sharing_six_digits_get_two_panels(paths: queues.Paths) -> None:
    write_item(paths.backlog, "20261204000001", "Twin A", "bug, code-todo")
    write_item(paths.backlog, "20261205000001", "Twin B", "bug, code-todo")
    page = board_for(paths)
    assert 'id="i20261204000001"' in page and 'id="i20261205000001"' in page
    assert 'href="#i20261204000001" title="Twin A">000001' in page and 'href="#i20261205000001" title="Twin B">000001' in page


def test_chart_has_a_fixed_height_and_shows_every_item_without_a_cut_or_a_wait_count(paths: queues.Paths) -> None:
    for number in range(100, 180):
        write_item(paths.backlog, f"20261207000{number}", f"Many {number}", "enh, analyse-todo", priority="none" if number < 120 else "high")
    run(paths, "entrance", "analyse", "high")
    queues_ = load(paths)
    above, below = queues_.split_at_gate("analyse", queues_.members("analyse", "todo"))
    chart = queues.Chart.from_queues(queues_, "now")
    svg   = chart.to_svg()
    assert len(below) == 21 and len(above) == 60 and "wait</text>" not in svg
    assert int(re.search(r'<svg[^>]* height="(\d+)"', svg).group(1)) == chart.TOTAL
    assert 'class="total"' not in svg and "limit" not in svg
    assert "analyse todo: none 21 " in svg and "analyse todo: high " in svg and 'class="unranked"' not in svg


def test_chart_without_a_cut_or_a_gate_has_neither_mark() -> None:
    column = queues.Column("code", (Counter(macs=3), Counter(macs=1), Counter()), None)
    svg = queues.Chart("now", (column,)).to_svg()
    assert "<polyline" not in svg and 'class="below">' not in svg and 'class="gate"' not in svg and 'class="limit"' not in svg


def limit_ys(svg: str) -> list[float]:
    return [float(y) for y in re.findall(r'y1="([\d.]+)"[^>]*class="limit"', svg)]


def test_a_doing_column_with_a_limit_draws_one_bar_at_its_level_and_only_there() -> None:
    chart = queues.Chart("now", (queues.Column("code", (Counter(high=1), Counter(high=2), Counter(high=1)), None, limit=3),))
    svg   = chart.to_svg()
    assert limit_ys(svg) == [chart.BASE - 3 * chart.unit - 2.0]
    assert svg.count('class="limit"') == 1 and f'stroke="{queues.Chart.BACK}" stroke-width="4" pointer-events="none"/>' in svg


def test_the_gate_and_limit_bars_take_no_click_from_the_chunks_they_cross() -> None:
    chart = queues.Chart("now", ())
    assert chart._bar(10, 20.0, "gate").count('pointer-events="none"') == 2 and chart._gate_line(10, 5.0).count('pointer-events="none"') == 2


def test_no_limit_bar_without_a_limit_or_on_an_off_stage() -> None:
    for column in (queues.Column("code", (Counter(), Counter(high=1), Counter()), None), queues.Column("code", (Counter(), Counter(high=1), Counter()), None, limit=3, active=False)):
        assert 'class="limit"' not in queues.Chart("now", (column,)).to_svg()


def test_the_limit_bar_lies_under_the_items_and_a_full_stack_rests_against_it() -> None:
    chart = queues.Chart("now", (queues.Column("code", (Counter(), Counter(high=4), Counter()), None, limit=3),))
    svg   = chart.to_svg()
    assert svg.index('class="limit"') < svg.index("code doing: high 4")
    full  = queues.Chart("now", (queues.Column("code", (Counter(), Counter(high=3), Counter()), None, limit=3),)).to_svg()
    top   = float(re.search(r'y="([\d.]+)"[^>]*><title>code doing: high 3', full).group(1))
    assert limit_ys(full)[0] + 2 == pytest.approx(top)


def test_a_column_with_items_below_the_gate_draws_a_thick_barrier_between_the_held_and_the_let_in() -> None:
    column = queues.Column("code", (Counter(high=2), Counter(), Counter()), "high +", Counter(low=3))
    svg = queues.Chart("now", (column,)).to_svg()
    chart = queues.Chart("now", (column,))
    lines = re.findall(rf'<line x1="[\d.-]+" y1="([\d.]+)" x2="[\d.]+" y2="[\d.]+" class="gate" {queues.BARRIER} pointer-events="none"/>', svg)
    assert "stroke-dasharray" not in svg and float(lines[-1]) == pytest.approx(chart.BASE - 3 * chart.unit) and "wait</text>" not in svg
    assert f'stroke="{queues.Chart.BACK}" stroke-width="4" pointer-events="none"/>' in svg


def test_a_gate_line_is_drawn_only_over_items_it_holds_back_and_between_the_cut_segment_and_the_slices_when_they_run_off() -> None:
    none = queues.Chart("now", (queues.Column("code", (Counter(high=2), Counter(), Counter()), "high +"),))
    many = queues.Chart("now", (queues.Column("code", (Counter(high=2), Counter(), Counter()), "high +", Counter(low=107, none=52)),))
    svg  = many.to_svg()
    assert 'class="gate"' not in none.to_svg()
    assert re.findall(r'y1="([\d.]+)"[^>]*class="gate"', svg) == [str(float(many.BASE - many.PLOT + many.SLICE))]
    assert svg.index('class="gate"') > svg.index("</g>", svg.index("code todo: none 52 ")) and re.findall(r'class="count"[^>]*>([^<]+)<', svg) == ["107", "2"]


def test_an_item_with_one_repo_takes_its_colour_and_the_rest_are_several(paths: queues.Paths) -> None:
    write_item(paths.backlog, "20261203000050", "Two", "bug, macs, miha")
    write_item(paths.backlog, "20261203000051", "Every", "bug, all")
    queues_ = load(paths)
    repos   = {item.id: queues.repo_of(item) for item in queues_.items}
    assert repos["000002"] == "macs" and repos["000001"] == "arch"
    assert repos["000050"] == repos["000051"] == repos["000008"] == queues.SEVERAL


def test_the_chart_has_no_state_marks_under_its_columns(paths: queues.Paths) -> None:
    svg = queues.Chart.from_queues(load(paths), "now").to_svg()
    assert 'height="3" rx="1"' not in svg and ">to do</text>" not in svg and ">doing</text>" not in svg


def test_the_scale_always_runs_0_to_100_with_a_grid_line_every_10() -> None:
    for counts in (Counter(high=12), Counter(top=213)):
        chart = queues.Chart("now", (queues.Column("code", (counts, Counter(), Counter()), None),))
        svg   = chart.panel()
        assert chart.top == 100 and chart.step == 10 and chart.unit == 4
        assert svg.count('class="axis" text-anchor="end"') == 11 and ">0</text>" in svg and ">100</text>" in svg and ">110</text>" not in svg
        assert svg.count('stroke="#2c2c2e"') == 10


def test_a_column_over_100_cuts_the_segment_that_crosses_the_top_and_slices_the_ones_above_it() -> None:
    column = queues.Column("analyse", (Counter(top=10), Counter(), Counter()), "high +", Counter(medium=100, none=20))
    chart  = queues.Chart("now", (column,))
    svg    = chart.panel()
    base, roof = chart.BASE, chart.PLOT - chart.SLICE
    drawn  = [(float(y), float(height), fill) for y, height, fill in re.findall(r'<rect x="[\d.]+" y="([\d.]+)" width="14" height="([\d.]+)" rx="1.5" fill="(#[0-9a-f]+|none)"', svg)]
    assert drawn == [
        (base - 80, 79, "none"),
        (base - roof, roof - 80 - 1, "none"),
        (base - chart.PLOT, chart.SLICE - 1, queues.PRIORITY_COLORS["top"]),
    ]
    assert 'fill="url(#hatch)"' not in svg and "(column total 130)" in svg
    counts = [(float(y), fill, number) for y, fill, number in re.findall(r'y="([\d.]+)" class="count" fill="(#[0-9a-f]+)"[^>]*>([^<]+)<', svg)]
    assert counts == [
        (base - roof + chart.SLICE / 2 + 3, "#f2f2f7", "100"),
        (base - chart.PLOT + chart.SLICE / 2 + 3, "#f2f2f7", "10"),
    ]
    assert re.findall(r'y1="([\d.]+)"[^>]*class="gate"', svg) == [str(float(base - roof))]
    assert ".count{font-size:8px;text-anchor:middle}" in chart.to_svg() and 'class="over"' not in svg
    assert 'class="count"' not in queues.Chart("now", (queues.Column("code", (Counter(low=100), Counter(), Counter()), None),)).panel()


def test_a_column_stacks_by_priority_first_with_each_prioritys_held_items_just_below_its_moving_ones() -> None:
    column = queues.Column("code", (Counter(immediate=2, high=3), Counter(), Counter()), None, held=(Counter(immediate=1, high=1), Counter(), Counter()))
    svg    = queues.Chart("now", (column,)).panel()
    pattern   = r"<title>code todo: (\w+) (\d+)( held)?"
    assert re.findall(pattern, svg) == [("high", "3", ""), ("immediate", "2", "")]
    assert re.findall(pattern, queues.Chart("now", (column,)).panel(lower=True)) == [("high", "1", " held"), ("immediate", "1", " held")]


def test_a_segment_below_the_top_is_cut_when_the_slices_above_it_need_its_room() -> None:
    chart = queues.Chart("now", (queues.Column("code", (Counter(none=98, high=2, top=2), Counter(), Counter()), None),))
    svg   = chart.to_svg()
    assert re.findall(r'class="count"[^>]*>([^<]+)<', svg) == ["98", "2", "2"]
    assert f'height="{float(chart.PLOT - 2 * chart.SLICE - 1)}" rx="1.5" fill="{queues.PRIORITY_COLORS["none"]}"' in svg


def test_one_item_is_four_pixels_less_the_gap() -> None:
    svg = queues.Chart("now", (queues.Column("code", (Counter(low=1), Counter(), Counter()), None),)).to_svg()
    assert float(re.search(rf'height="([\d.]+)" rx="1.5" fill="{queues.PRIORITY_COLORS["low"]}"', svg).group(1)) == 3


def test_a_bracket_names_each_macro_stage_over_its_stages() -> None:
    columns = tuple(queues.Column(name, (Counter(), Counter(), Counter()), None) for name in queues.STAGES)
    svg     = queues.Chart("now", columns).panel()
    names   = re.findall(r'class="macro">([^<]+)</text>', svg)
    assert names == [escape(name) for name in queues.MACRO_STAGES] and len(re.findall(rf'<path d="M[^"]+" fill="none" {queues.BARRIER}/>', svg)) == 4
    assert 'class="label">closed<' not in svg
    assert names == ["Understand", "Design", "Make", "Release"]
    assert svg.index(">Make<") < svg.index('class="label">code<')


def test_a_macro_stage_label_is_its_name_alone_with_no_counts() -> None:
    code = queues.Column("code", (Counter(low=2), Counter(top=1), Counter()), "high +", Counter(low=3), (Counter(), Counter(high=1), Counter(none=4)))
    test = queues.Column("test", (Counter(), Counter(), Counter(medium=5)), None)
    side = queues.Column("design", (Counter(low=7), Counter(), Counter()), None)
    svg  = queues.Chart("now", (side, code, test)).panel()
    assert re.findall(r'class="macro">([^<]+)</text>', svg) == ["Design", "Make"]


def test_a_bracket_is_left_out_when_none_of_its_stages_is_drawn() -> None:
    svg = queues.Chart("now", (queues.Column("code", (Counter(), Counter(), Counter()), None),)).panel()
    assert re.findall(r'class="macro">([^<]+)</text>', svg) == ["Make"]


def test_priority_none_is_a_grey_bar_like_any_other_and_there_is_no_far_left_column(paths: queues.Paths) -> None:
    svg = queues.Chart.from_queues(load(paths), "now").to_svg()
    assert ": none " in svg and f'fill="{queues.PRIORITY_COLORS["none"]}"><title>' in svg
    assert 'class="unranked"' not in svg and ">no priority</text>" not in svg and ">low priority</text>" not in svg


def test_build_always_has_three_columns_and_every_column_is_fourteen_wide(paths: queues.Paths) -> None:
    chart = queues.Chart.from_queues(load(paths), "now")
    assert len(chart.columns[-1].counts) == 3 and queues.Chart.WIDTH == 14
    assert 'width="12"' not in chart.to_svg()


def test_every_column_has_a_small_grey_baseline_mark_even_when_empty() -> None:
    column = queues.Column("code", (Counter(), Counter(), Counter()), None)
    svg    = queues.Chart("now", (column,)).panel()
    assert svg.count('height="2" rx="1" fill="#48484a"') == 3


def test_a_columns_blocks_follow_priority_order_highest_on_top() -> None:
    column = queues.Column("code", (Counter({"low": 2, "top": 1, "immediate": 1, "medium": 1}), Counter(), Counter()), None)
    svg    = queues.Chart("now", (column,)).to_svg()
    ys     = {priority: float(re.search(rf'y="([\d.]+)"[^>]*fill="#[0-9a-f]+"><title>code todo: {priority} ', svg).group(1)) for priority in ("immediate", "top", "medium", "low")}
    assert ys["immediate"] < ys["top"] < ys["medium"] < ys["low"]
    assert f'fill="{queues.PRIORITY_COLORS["immediate"]}"><title>code todo: immediate' in svg and queues.PRIORITY_COLORS["immediate"] == "#ffffff"


def test_every_stage_gap_has_a_thin_grey_divider_and_a_macro_stage_gap_a_thick_one() -> None:
    columns = tuple(queues.Column(name, (Counter(), Counter(), Counter()), None) for name in ("analyse", "review-analysis", "design", "build-test"))
    svg     = queues.Chart("now", columns).panel()
    assert svg.count('stroke="#3a3a3c" stroke-width="1"') == 2 and len(re.findall(rf'<line [^>]*{queues.BARRIER}', svg)) == 1 and 'x1="13.0"' not in svg


def test_the_macro_stages_cover_every_stage_in_order_then_the_closed_stage() -> None:
    assert tuple(stage for stages in queues.MACRO_STAGES.values() for stage in stages) == (*queues.STAGES, queues.CLOSED)
    assert queues.MACRO_STAGES["Release"] == ("regression", "build-release", "publish", "install", "switch-over", "closed") and queues.CLOSED not in queues.STAGES


def test_the_closed_stage_is_drawn_last_in_release_and_always_empty(paths: queues.Paths) -> None:
    # The human, 2026-12-11 20:14: a closed micro stage in Release whose columns never hold data, so a closed item disappears
    write_item(paths.backlog, "20261211000001", "Switched", "job, switch-over-done")
    write_item(paths.backlog, "20261211000002", "Shut", "job", status="done")
    chart  = queues.Chart.from_queues(load(paths), "now")
    svg    = chart.panel()
    closed = chart.columns[-1]
    assert [column.name for column in chart.columns[-2:]] == ["switch-over", queues.CLOSED]
    assert closed.total == 0 and len(closed.counts) == 3 and closed.gate is None and closed.entrance_words == []
    assert "<title>closed " not in svg
    assert 'class="label">closed<' in svg
    assert "switch-over done: high 1 " in svg and "Shut" not in svg
    assert re.findall(r'class="macro">(Release[^<]*)</text>', svg) == ["Release"]
    assert queues.MACRO_STARTS == {"analyse", "design", "code", "regression"}


def test_build_test_and_build_release_are_stages_in_their_places() -> None:
    assert queues.MACRO_STAGES["Make"] == ("code", "review-code", "build-test", "test", "review-test", "human-review")
    assert queues.STAGES.index("build-test") == queues.STAGES.index("review-code") + 1 == queues.STAGES.index("test") - 1
    assert queues.QUEUES == queues.STAGES and queues.HEAVY_STAGES == {"build-test", "build-release"} and {"build-test", "build-release"} <= queues.BUILD_STAGES and "publish" not in queues.BUILD_STAGES
    assert queues.STAGES.index("build-release") == queues.STAGES.index("regression") + 1
    assert queues.parse_target("build-test-doing") == ("build-test", "doing") and queues.parse_target("build-test") == ("build-test", "todo")


def test_an_item_at_the_build_stage_takes_the_building_and_waiting_marks(paths: queues.Paths) -> None:
    write_item(paths.backlog, "20261203000060", "Builder", "bug, arch, build-test-doing")
    write_item(paths.backlog, "20261203000061", "Waiter", "bug, arch, build-test-todo")
    paths.builds.write_text(json.dumps({"claims": [{"item": "000060", "state": "held"}, {"item": "000061", "state": "waiting"}]}), encoding="utf-8")
    snap = queues.Snapshot.from_queues(load(paths), "now")
    assert snap.items["20261203000060"].reasons == (queues.BUILDING,) and snap.items["20261203000061"].reasons == (queues.BUILD_WAIT,)


def test_a_build_todo_item_with_no_claim_gets_no_waiting_mark(paths: queues.Paths) -> None:
    write_item(paths.backlog, "20261203000062", "Unclaimed", "bug, arch, build-test-todo")
    snap = queues.Snapshot.from_queues(load(paths), "now")
    assert snap.items["20261203000062"].reasons == ()


def test_a_test_item_with_a_waiting_claim_says_it_waits_for_a_test_run_not_a_build(paths: queues.Paths) -> None:
    write_item(paths.backlog, "20261203000063", "Built", "bug, arch, test-todo")
    write_item(paths.backlog, "20261203000064", "Testing", "bug, arch, test-doing")
    paths.builds.write_text(json.dumps({"claims": [{"item": "000063", "state": "waiting"}, {"item": "000064", "state": "waiting"}]}), encoding="utf-8")
    snap = queues.Snapshot.from_queues(load(paths), "now")
    assert snap.items["20261203000063"].reasons == snap.items["20261203000064"].reasons == (queues.TEST_WAIT,)
    assert queues.TEST_WAIT == "waiting for a test run" and queues.BUILD_WAIT == "waiting for a build"


def test_a_build_doing_item_with_no_claim_gets_no_waiting_mark(paths: queues.Paths) -> None:
    write_item(paths.backlog, "20261203000065", "Mid build", "bug, arch, build-test-doing")
    snap = queues.Snapshot.from_queues(load(paths), "now")
    assert snap.items["20261203000065"].reasons == ()


def write_pool(paths: queues.Paths, body: str = "") -> None:
    paths.controls.write_text(body or '[heavy]\nopen-for = "high"\nlimit = 3\nenforce = true\n', encoding="utf-8")


def test_a_claim_never_moves_the_item_and_a_waiting_one_takes_a_place_in_todo(paths: queues.Paths) -> None:
    write_item(paths.backlog, "20261203000070", "Held", "bug, arch, build-test-todo")
    write_item(paths.backlog, "20261203000071", "Queued", "bug, arch, test-todo")
    write_item(paths.backlog, "20261203000073", "Plain", "bug, arch, build-test-doing")
    paths.builds.write_text(json.dumps({"claims": [{"item": "000070", "state": "held"}, {"item": "20261203000071", "state": "waiting"}]}), encoding="utf-8")
    loaded = load(paths)
    assert [item.id for item in loaded.members("build-test", "todo")] == ["000070"] and [item.id for item in loaded.members("build-test", "doing")] == ["000073"]
    assert [loaded.claim_state(loaded._find(ident)) for ident in ("000070", "000071", "000073")] == [queues.CLAIM_GRANTED, queues.CLAIM_WAITING, ""]
    assert loaded.doing("build-test") == 1 and loaded.places_taken("build-test") == 2 and loaded.places_taken("build-test", "20261203000070") == 1
    # test is a light stage (140814): a waiting claim or a started agent there takes no place
    assert loaded.places_taken("test") == 0 and loaded.places_taken("test", started={"20261203000071"}) == 0
    assert loaded.places_taken("code", started={"x"}) == loaded.doing("code")


def test_a_claim_under_the_parent_id_counts_for_a_split_child(paths: queues.Paths) -> None:
    write_item(paths.backlog, "20261203000074", "Child", "bug, arch, parent-000075, build-test-todo")
    paths.builds.write_text(json.dumps({"claims": [{"item": "000075", "state": "held"}]}), encoding="utf-8")
    loaded = load(paths)
    assert loaded.claim_state(loaded._find("000074")) == queues.CLAIM_GRANTED


def test_a_claim_kept_from_before_a_send_back_counts_for_nothing(paths: queues.Paths) -> None:
    write_item(paths.backlog, "20261203000076", "Sent back", "bug, arch, build-test-todo")
    load(paths).moves.append(queues.Move("2026-12-14T01:00:00+08:00", "20261203000076", "code-doing", "build-test-todo", "x"))
    old = datetime.fromisoformat("2026-12-14T00:30:00+08:00").timestamp()
    new = datetime.fromisoformat("2026-12-14T01:30:00+08:00").timestamp()
    paths.builds.write_text(json.dumps({"claims": [{"item": "000076", "state": "held", "time": old}]}), encoding="utf-8")
    assert load(paths).claim_state(load(paths)._find("000076")) == ""
    paths.builds.write_text(json.dumps({"claims": [{"item": "000076", "state": "waiting", "time": new}]}), encoding="utf-8")
    assert load(paths).claim_state(load(paths)._find("000076")) == queues.CLAIM_WAITING


def test_a_claim_made_at_review_code_done_still_counts_at_build_test_todo(paths: queues.Paths) -> None:
    write_item(paths.backlog, "20261203000078", "Early claim", "bug, arch, build-test-todo")
    for source, target, stamp in (("review-code-doing", "review-code-done", "01:00"), ("review-code-done", "build-test-todo", "01:05")):
        load(paths).moves.append(queues.Move(f"2026-12-14T{stamp}:00+08:00", "20261203000078", source, target, "x"))
    claimed = datetime.fromisoformat("2026-12-14T01:02:00+08:00").timestamp()
    paths.builds.write_text(json.dumps({"claims": [{"item": "000078", "state": "held", "time": claimed}]}), encoding="utf-8")
    assert load(paths).claim_state(load(paths)._find("000078")) == queues.CLAIM_GRANTED


def test_a_running_build_keeps_its_claim_from_before_it_entered_doing(paths: queues.Paths) -> None:
    write_item(paths.backlog, "20261203000079", "Running", "bug, arch, build-test-doing")
    for source, target, stamp in (("code-doing", "build-test-todo", "01:00"), ("build-test-todo", "build-test-doing", "01:10")):
        load(paths).moves.append(queues.Move(f"2026-12-14T{stamp}:00+08:00", "20261203000079", source, target, "x"))
    claimed = datetime.fromisoformat("2026-12-14T01:05:00+08:00").timestamp()
    paths.builds.write_text(json.dumps({"claims": [{"item": "000079", "state": "held", "time": claimed}]}), encoding="utf-8")
    assert load(paths).claim_state(load(paths)._find("000079")) == queues.CLAIM_GRANTED


def test_a_claim_under_the_parents_full_id_counts_for_a_split_child(paths: queues.Paths) -> None:
    write_item(paths.backlog, "20261203000074", "Child", "bug, arch, parent-000075, build-test-todo")
    write_item(paths.backlog, "20261203000075", "Parent", "bug, arch, code-doing")
    paths.builds.write_text(json.dumps({"claims": [{"item": "20261203000075", "state": "held"}]}), encoding="utf-8")
    assert load(paths).claim_state(load(paths)._find("20261203000074")) == queues.CLAIM_GRANTED


@pytest.mark.parametrize("stage", ["build-test", "build-release"])
def test_start_in_a_heavy_stage_needs_a_granted_claim(paths: queues.Paths, stage: str) -> None:
    write_item(paths.backlog, "20261203000077", "Heavy", f"bug, arch, {stage}-todo")
    with pytest.raises(queues.QueueError, match="no granted build claim"):
        load(paths).start("000077")
    paths.builds.write_text(json.dumps({"claims": [{"item": "000077", "state": "waiting"}]}), encoding="utf-8")
    with pytest.raises(queues.QueueError, match="no granted build claim"):
        load(paths).start("000077")
    paths.builds.write_text(json.dumps({"claims": [{"item": "000077", "state": "held"}]}), encoding="utf-8")
    assert load(paths).start("000077").startswith(f"000077: {stage}-todo → {stage}-doing")


def test_start_in_the_test_stage_needs_no_claim(paths: queues.Paths) -> None:
    write_item(paths.backlog, "20261203000078", "Light", "bug, arch, test-todo")
    assert load(paths).start("000078").startswith("000078: test-todo → test-doing")


def test_build_release_keeps_a_limit_of_its_own(paths: queues.Paths, tmp_path: Path) -> None:
    target = tmp_path / "limited.toml"
    target.write_text('[build-release]\nopen-for = "high"\nlimit = 3\n', encoding="utf-8")
    controls = queues.Controls.from_path(target)
    assert controls.queues["build-release"].limit == 3
    controls.to_path(target)
    assert queues.Controls.from_path(target).queues["build-release"].limit == 3
    assert controls.changed("build-release", None, "2").queues["build-release"].limit == 2
    assert run(paths, "limit", "build-release", "1") == 0 and run(paths, "limit", "publish", "1") == 0


def test_build_release_refuses_a_start_at_its_own_limit(paths: queues.Paths) -> None:
    write_item(paths.backlog, "20261203000081", "Doing", "bug, arch, build-release-doing")
    write_item(paths.backlog, "20261203000082", "Next", "bug, arch, build-release-todo")
    run(paths, "limits", "on")
    run(paths, "entrance", "build-release", "low")
    run(paths, "limit", "build-release", "1")
    loaded = load(paths)
    assert "at its limit" in loaded.may_start(loaded._find("000082"), "build-release")


def test_build_test_and_test_keep_a_limit_of_their_own(paths: queues.Paths, tmp_path: Path) -> None:
    target = tmp_path / "limited.toml"
    target.write_text('[build-test]\nopen-for = "high"\nlimit = 3\n\n[test]\nopen-for = "high"\n', encoding="utf-8")
    controls = queues.Controls.from_path(target)
    assert controls.queues["build-test"].limit == 3 and controls.queues["test"].limit is None
    controls.changed("test", None, "2").to_path(target)
    again = queues.Controls.from_path(target)
    assert again.queues["build-test"].limit == 3 and again.queues["test"].limit == 2
    assert run(paths, "limit", "build-test", "1") == 0 and run(paths, "limit", "test", "0") == 0
    assert load(paths).controls.queues["build-test"].limit == 1 and load(paths).controls.queues["test"].limit == 0


def test_the_heavy_pool_is_read_kept_and_drives_the_build_view(paths: queues.Paths) -> None:
    write_pool(paths)
    loaded = load(paths)
    assert loaded.controls.pool == queues.Control("high", 3, {"enforce": True})
    assert loaded.build_state().controls == queues.build_state.BuildControls(3, "medium", True)
    run(paths, "entrance", "code", "top")
    assert "[heavy]" in paths.controls.read_text(encoding="utf-8") and load(paths).controls.pool == loaded.controls.pool


def test_without_a_pool_the_old_file_still_decides(paths: queues.Paths) -> None:
    paths.build_controls.write_text("limit = 3\n", encoding="utf-8")
    assert load(paths).controls.pool is None and load(paths).build_state().controls.limit == 3


@pytest.mark.parametrize(("entrance", "open_for"), [(None, "none"), ("immediate", "ubermax"), ("top", "immediate"), ("medium", "high"), ("none", "low")])
def test_open_for_reads_as_the_build_entrance(entrance: str | None, open_for: str) -> None:
    assert queues.build_state.BuildControls.from_pool(open_for, 2, False).entrance == entrance


def test_migrate_heavy_is_gone(paths: queues.Paths) -> None:
    with pytest.raises(SystemExit) as refused:
        run(paths, "migrate-heavy")
    assert refused.value.code == 2


def test_the_floor_is_set_changed_and_cleared_on_the_heavy_pool_only(paths: queues.Paths) -> None:
    write_pool(paths)
    assert run(paths, "min-free-gib", "heavy", "25") == 0
    assert load(paths).controls.pool.extra == {"enforce": True, "min-free-gib": 25}
    assert run(paths, "min-free-gib", "heavy", "22.5") == 0 and load(paths).controls.pool.extra["min-free-gib"] == 22.5
    assert run(paths, "min-free-gib", "heavy", "none") == 0
    assert load(paths).controls.pool.extra == {"enforce": True}


@pytest.mark.parametrize(("queue", "value"), [("code", "25"), ("heavy", "lots"), ("heavy", "-1"), ("heavy", "inf")])
def test_the_floor_refuses_another_queue_and_a_bad_value(paths: queues.Paths, queue: str, value: str) -> None:
    write_pool(paths)
    with pytest.raises(queues.QueueError):
        load(paths).set_floor(queue, value)


def test_the_floor_needs_the_pool(paths: queues.Paths) -> None:
    with pytest.raises(queues.QueueError, match="build-queue set --key min-free-gib"):
        load(paths).set_floor("heavy", "25")


def test_the_build_view_reads_the_floor_from_a_heavy_pool(paths: queues.Paths) -> None:
    write_pool(paths, '[heavy]\nopen-for = "high"\nlimit = 3\nenforce = true\nmin-free-gib = 20\n')
    assert load(paths).build_state().controls.min_free_gib == 20


def set_free(monkeypatch: pytest.MonkeyPatch, gib: float | None) -> None:
    def usage(path: str) -> object:
        if gib is None:
            raise OSError("no")
        return SimpleNamespace(free=int(gib * 2**30))
    monkeypatch.setattr(queues.shutil, "disk_usage", usage)


def beat(paths: queues.Paths) -> str:
    return queues.Heartbeat.beat(load(paths), paths.backlog, queues.disk_lines(queues.Heartbeat.from_path(paths.out / queues.SWEEP_FILE)))


def test_the_disk_warning_prints_under_30_and_over_30_prints_nothing(paths: queues.Paths, monkeypatch: pytest.MonkeyPatch) -> None:
    paths.out.mkdir(parents=True, exist_ok=True)
    set_free(monkeypatch, 45)
    assert beat(paths) == ""
    set_free(monkeypatch, 29)
    assert beat(paths).startswith("the disk is low: 29 GiB free, under the 30 GiB warning")


def test_a_falling_figure_is_one_problem_and_it_stays_until_35(paths: queues.Paths, monkeypatch: pytest.MonkeyPatch) -> None:
    paths.out.mkdir(parents=True, exist_ok=True)
    set_free(monkeypatch, 29)
    assert beat(paths) != ""
    set_free(monkeypatch, 27)
    assert beat(paths) == ""
    set_free(monkeypatch, 32)
    assert beat(paths) == "" and queues.Heartbeat.from_path(paths.out / queues.SWEEP_FILE).problems
    set_free(monkeypatch, 36)
    assert beat(paths) == "" and not queues.Heartbeat.from_path(paths.out / queues.SWEEP_FILE).problems
    set_free(monkeypatch, 32)
    assert beat(paths) == ""
    set_free(monkeypatch, 28)
    assert beat(paths) != ""


def test_an_unreadable_disk_is_a_problem_not_silence(paths: queues.Paths, monkeypatch: pytest.MonkeyPatch) -> None:
    paths.out.mkdir(parents=True, exist_ok=True)
    set_free(monkeypatch, None)
    assert beat(paths) == f"{queues.DISK_UNREAD}\n"


def test_a_refused_worktree_stays_listed_between_retire_sweeps(paths: queues.Paths) -> None:
    paths.out.mkdir(parents=True, exist_ok=True)
    assert queues.refused_worktrees(load(paths)) == []
    (paths.out / queues.RETIRE_FILE).write_text(json.dumps({"at": "x", "lines": ["macs/worktrees/bli-000001-engineer: needs the coordinator: uncommitted changes or untracked files", "removed: macs/worktrees/bli-000002"]}), encoding="utf-8")
    assert queues.refused_worktrees(load(paths)) == ["macs/worktrees/bli-000001-engineer: needs the coordinator: uncommitted changes or untracked files"]
    assert load(paths).retire_sweep(datetime(2030, 1, 1).astimezone()) is not None
    assert any("needs the coordinator" in line for line in json.loads((paths.out / queues.RETIRE_FILE).read_text(encoding="utf-8"))["lines"])


def test_the_worktree_state_of_an_item(paths: queues.Paths) -> None:
    write_item(paths.backlog, "20261203000091", "Late", "bug, arch, publish-todo")
    write_item(paths.backlog, "20261203000092", "Gone", "bug, arch", status="done")
    loaded = load(paths)
    assert loaded.worktree_state("000001") == "open" and loaded.worktree_state("000091") == "published"
    assert loaded.worktree_state("000092") == "finished" and loaded.worktree_state("999999") is None


def test_the_host_sweep_removes_worktrees_and_the_command_line_one_leaves_them(paths: queues.Paths, real: None, monkeypatch: pytest.MonkeyPatch) -> None:
    seen: list[bool] = []
    monkeypatch.setattr(queues.queue_retire, "retire_worktrees", lambda root, spaces, state, started=None: seen.append(True) or ["removed: x"])
    monkeypatch.setattr(queues.queue_retire, "microspaces", lambda root: {})
    load(paths).retire_sweep(datetime(2030, 1, 1).astimezone())
    assert seen == []
    load(paths).retire_sweep(datetime(2030, 2, 1).astimezone(), worktrees=True)
    assert seen == [True]


def test_the_chart_has_no_legend_and_no_gate_word_on_the_axis() -> None:
    code = queues.Column("code", (Counter(low=1), Counter(), Counter()), "high +", Counter(low=2))
    svg  = queues.Chart("now", (code,)).to_svg()
    assert ">immediate</text>" not in svg and ">low</text>" not in svg and ">gate</text>" not in svg
    assert "high +" not in svg


def test_each_stage_column_has_a_small_muted_entrance_label_in_words_and_its_limit() -> None:
    cases = [
        ("low +",    None, ["low and above"]),
        ("medium +", 2,    ["medium and above", "limit 2"]),
        ("immediate", None, ["immediate only"]),
        ("closed",   0,    ["closed", "limit 0"]),
        (None,       None, []),
        (None,       3,    ["", "limit 3"]),
    ]
    for gate, limit, words in cases:
        column = queues.Column("code", (Counter(), Counter(), Counter()), gate, limit=limit)
        svg    = queues.Chart("now", (column,)).panel()
        assert column.entrance_words == words
        assert re.findall(r'class="entrance"[^>]*>([^<]+)</text>', svg) == [text for text in words if text]


def test_the_limit_sits_on_the_same_line_with_or_without_a_threshold() -> None:
    def limit_y(gate: str | None) -> str:
        svg = queues.Chart("now", (queues.Column("code", (Counter(), Counter(), Counter()), gate, limit=3),)).to_svg()
        return re.search(r'y="([\d.]+)" class="entrance"[^>]*>limit 3<', svg).group(1)

    assert limit_y(None) == limit_y("medium +")


def test_the_lower_chart_has_no_limit_bar_and_no_entrance_text() -> None:
    column = queues.Column("code", (Counter(), Counter(high=1), Counter()), "high +", limit=3)
    chart  = queues.Chart("now", (column,))
    assert 'class="limit"' in chart.panel() and 'class="entrance"' in chart.panel()
    assert 'class="limit"' not in chart.panel(lower=True) and 'class="entrance' not in chart.panel(lower=True)


def test_the_entrance_label_sits_above_the_plot_and_is_read_from_the_controls(paths: queues.Paths) -> None:
    chart = queues.Chart.from_queues(load(paths), "now")
    svg   = chart.panel()
    assert len(re.findall(r'class="entrance(?: off)?"', svg)) == sum(1 for column in chart.columns for text in column.entrance_words if text)
    assert all(float(y) < chart.BASE - chart.PLOT for y in re.findall(r'<text x="[\d.]+" y="([\d.]+)" class="entrance(?: off)?"', svg))
    assert ".entrance{fill:#8e8e93" in chart.to_svg()


def test_the_chart_has_no_build_column_since_the_build_words_show_the_builds(paths: queues.Paths) -> None:
    paths.builds.write_text(json.dumps({"claims": [{"item": "000002", "state": "held"}, {"item": "none", "state": "waiting"}]}), encoding="utf-8")
    chart = queues.Chart.from_queues(load(paths), "now")
    assert "build-queue" not in [column.name for column in chart.columns] and not re.search(r"build-queue (todo|doing|done):", chart.to_svg())
    assert "build-test" in [column.name for column in chart.columns]


def test_the_strip_groups_follow_the_stage_order(paths: queues.Paths) -> None:
    write_item(paths.backlog, "20261203000040", "P", "bug, publish-todo, needs-human")
    write_item(paths.backlog, "20261203000041", "N", "bug, needs-human")
    page = board_for(paths)
    strip = page.split("<main>")[0]
    assert strip.index("code doing") < strip.index("publish to do") < strip.index("no stage")


def test_split_at_gate_matches_the_board(paths: queues.Paths) -> None:
    run(paths, "entrance", "code", "top")
    queues_ = load(paths)
    above, below = queues_.split_at_gate("code", queues_.members("code", "todo"))
    assert [item.id for item in above] == ["000003"] and [item.id for item in below] == ["000002"]


def test_board_leaves_out_old_closed_items(paths: queues.Paths) -> None:
    old = time.time() - 3 * 86400
    os.utime(next(paths.backlog.glob("*000007-slug.md")), (old, old))
    assert "000007" not in queues.Board.from_queues(load(paths), "now").to_html()


def test_claims_from_a_list_or_missing_file(tmp_path: Path) -> None:
    other = queues.Paths(tmp_path, tmp_path / "q.toml", tmp_path, tmp_path / "none.json")
    assert queues.Queues.from_paths(other).claims() == []
    other.builds.write_text(json.dumps([{"item": "1"}]), encoding="utf-8")
    assert queues.Queues.from_paths(other).claims() == [queues.Claim("1", "held")]
    assert queues.Queues.from_paths(other).build_state().controls.limit == 2


def test_the_chart_says_how_fresh_it_is_what_is_ready_but_idle_and_how_the_builds_stand(paths: queues.Paths) -> None:
    # 093539: one line the human can glance at, "ready but idle: 0", in place of asking whether everything goes as fast as it can
    paths.builds.write_text(json.dumps({"claims": [{"item": "000001", "state": "held"}, {"item": "000003", "state": "held"}, {"item": "000002", "state": "waiting"}]}), encoding="utf-8")
    snap = queues.Snapshot.from_queues(load(paths), "now")
    assert re.fullmatch(r"data as of \d\d:\d\d · ready but idle: 1 \(oldest 0 min\) · builds: held 2 of 2, waiting 1", snap.pulse)
    assert queues.Snapshot.from_json(json.loads(json.dumps(snap.to_json()))).pulse == snap.pulse
    assert f'class="stamp">{snap.pulse}</text>' in queues.Chart.from_snapshot(snap).to_svg()


def test_the_chart_line_with_nothing_ready_and_no_build_limit(paths: queues.Paths) -> None:
    run(paths, "limits", "on")
    run(paths, "limit", "code", "0")
    run(paths, "limit", "analyse", "0")
    paths.controls.write_text(paths.controls.read_text(encoding="utf-8") + '\n[heavy]\nlimit = "none"\n', encoding="utf-8")
    assert re.fullmatch(r"data as of \d\d:\d\d · ready but idle: 0 · builds: held 0, no limit, waiting 0", queues.Snapshot.from_queues(load(paths), "now").pulse)


def test_chart_stacks_counts_and_marks_closed_entrances(paths: queues.Paths) -> None:
    run(paths, "entrance", "design", "high")
    chart = queues.Chart.from_queues(load(paths), "now")
    svg   = chart.to_svg()
    assert svg.startswith("<svg") and svg.endswith("</svg>\n") and ">Backlog queues<" not in svg and "font-weight" not in svg
    assert f'<text x="{chart.EDGE + 4}" y="{chart.HEIGHT - 9}" class="stamp">data as of ' in svg and ".stamp{fill:#8e8e93;font-size:8px}" in svg
    assert 'class="stamp">now</text>' in queues.Chart("now", chart.columns).to_svg()
    assert queues.PRIORITY_COLORS["high"] in svg
    assert "high +" not in svg and ">review<" in svg and ">code<" in svg and ">build<" in svg and ">build-queue<" not in svg and "done · last day" not in svg
    paths.build_controls.write_text('limit = 2\n', encoding="utf-8")
    assert "limit" not in queues.Chart.from_queues(load(paths), "now").to_svg()


def test_closed_time_comes_from_the_moves_log(paths: queues.Paths, fake: Path) -> None:
    old = time.time() - 3 * 86400
    os.utime(next(paths.backlog.glob("*000007-slug.md")), (old, old))
    queues.Moves(paths.moves).append(queues.Move("2099-01-01T00:00:00+00:00", "20261203000007", "install-doing", "closed", "x"))
    assert [item.id for item in load(paths).closed_lately()] == ["000007"]


def test_close_sets_status_and_tags_and_logs(paths: queues.Paths, fake: Path) -> None:
    assert load(paths).close("000001") == "000001: closed"
    log = fake.read_text(encoding="utf-8").splitlines()
    assert any("--set done" in line for line in log) and not any("untried" in line for line in log)
    write_item(paths.backlog, "20261203000090", "Old switched", "job, untried, switch-over-done")
    assert load(paths).close("000090") == "000090: closed"
    tags = [line for line in fake.read_text(encoding="utf-8").splitlines() if "000090" in line and "tags" in line]
    assert tags and not any("untried" in line or "switch-over" in line for line in tags) and all("job" in line for line in tags)
    assert queues.Moves(paths.moves).read()[-1].target == "closed"
    with pytest.raises(queues.QueueError, match="already done"):
        load(paths).close("000007")
    assert run(paths, "close", "000008") == 0


def test_waiting_lists_by_stage_then_priority(paths: queues.Paths, capsys: pytest.CaptureFixture[str]) -> None:
    write_item(paths.backlog, "20261203000009", "Plan", "job, needs-human")
    out = load(paths).needs_human(None, False).splitlines()
    assert out[0].startswith("code-doing") and "Eps" in out[0] and "Plan" in out[1] and out[1].startswith("no stage")
    assert run(paths, "needs-human") == 0 and "Eps" in capsys.readouterr().out
    for each in paths.backlog.glob("2026*.md"):
        each.unlink()
    assert load(paths).needs_human(None, False) == "nothing is waiting on the human"


def test_a_paused_item_flagged_needs_human_is_not_waiting_on_felix(paths: queues.Paths) -> None:
    write_item(paths.backlog, "20261203000070", "Paused one", "job, needs-human, pause")
    now = load(paths)
    assert "Paused one" not in now.needs_human(None, False) and "Eps" in now.needs_human(None, False)
    assert "20261203000070" not in queues.Snapshot.from_queues(now, "now").flagged
    page = queues.Board.from_queues(now, "now").to_html()
    assert 'id="i20261203000070"' not in page
    assert "(waiting on the human)" not in now._mark(next(item for item in now.items if item.id == "000070"))
    assert "(paused)" in now._mark(next(item for item in now.items if item.id == "000070"))


def test_done_is_a_state_that_counts_nowhere(paths: queues.Paths, fake: Path) -> None:
    assert load(paths).move("000002", "code-done") == "000002: code-todo → code-done"
    write_item(paths.backlog, "20261203000009", "Fin", "job, code-done")
    assert load(paths).doing("code") == 1 and "000009" not in load(paths).next("code")


def test_chart_with_nothing_in_it(tmp_path: Path) -> None:
    (tmp_path / "b").mkdir()
    svg = queues.Chart.from_queues(queues.Queues.from_paths(queues.Paths(tmp_path / "b", tmp_path / "q.toml", tmp_path, tmp_path / "x.json")), "now").to_svg()
    assert "<rect" in svg


@pytest.fixture
def waves(tmp_path: Path) -> queues.Paths:
    folder = tmp_path / "pb"
    folder.mkdir()
    design = "docs/2026-12-06-x-design.md"
    write_item(folder, "20261203000001", "Imm", "bug, immediate, design-done, code-doing, review-todo, test-todo, release-todo", priority="top")
    write_item(folder, "20261203000002", "NowDesign", "bug, now, design-doing", plan=(f"{design} written",))
    write_item(folder, "20261203000003", "NowReviewed", "bug, now, design-doing", plan=(f"{design}, design review: passed",))
    write_item(folder, "20261203000004", "NowAllDone", "bug, now, design-done, code-done, review-done, test-done, release-done")
    write_item(folder, "20261203000005", "NextDesigned", "bug, next", plan=(f"{design} written",))
    write_item(folder, "20261203000006", "NextPassed", "bug, next", plan=(f"{design} review: passed",))
    write_item(folder, "20261203000007", "NextBare", "bug, next")
    write_item(folder, "20261203000008", "Uber", "bug, uber", priority="top")
    write_item(folder, "20261203000009", "Queued", "bug, now, code-todo")
    write_item(folder, "20261203000010", "Closed", "bug, now", status="done")
    write_item(folder, "20261203000011", "NowBare", "bug, now")
    (folder / "_index.md").write_text("---\npriorities: [immediate, top, high, medium, low, none]\n---\n", encoding="utf-8")
    return queues.Paths(folder, tmp_path / "q.toml", tmp_path / "out", tmp_path / "b.json")


def test_migrate_dry_run_maps_every_wave(waves: queues.Paths, fake: Path) -> None:
    out = load(waves).migrate(True)
    assert out.splitlines() == [
        "000001: immediate → code-doing, priority immediate",
        "000002: now → review-design-todo",
        "000003: now → design-doing",
        "000004: now → publish-done, needs-human",
        "000005: next → review-design-todo",
        "000006: next → review-design-done, needs-human",
        "000007: next → analyse-todo",
        "000008: uber → analyse-todo",
        "  The human: 000008 is top in uber; it would now start ahead of next items",
        "000009: now → code-todo",
        "000011: now → design-todo",
        "closed items keep their wave tags, as history",
    ]
    assert calls(fake) == []


def test_migrate_writes_tags_and_the_immediate_priority(waves: queues.Paths, fake: Path) -> None:
    load(waves).migrate(False)
    log = calls(fake)
    assert "20261203000001 --set bug code-doing" in log and "20261203000001 --set immediate" in log
    assert "20261203000008 --set bug analyse-todo" in log and not any("000010" in line for line in log)
    assert sum("--set immediate" in line for line in log) == 1
    assert not any(line.startswith("new ") for line in fake.read_text(encoding="utf-8").splitlines())


def test_migrate_refuses_without_the_immediate_priority(waves: queues.Paths, fake: Path) -> None:
    (waves.backlog / "_index.md").write_text("---\npriorities: [top, high]\n---\n", encoding="utf-8")
    with pytest.raises(queues.QueueError, match="lack immediate"):
        load(waves).migrate(False)
    assert "needs: _index.md's priorities lack immediate" in load(waves).migrate(True)
    assert calls(fake) == []


def test_migrate_with_nothing_to_do(paths: queues.Paths) -> None:
    for each in paths.backlog.glob("2026*.md"):
        each.unlink()
    assert load(paths).migrate(True).splitlines()[-1] == "closed items keep their wave tags, as history"


def test_main_migrate_dry_run(waves: queues.Paths, capsys: pytest.CaptureFixture[str]) -> None:
    assert run(waves, "migrate", "--dry-run") == 0
    assert "000001: immediate → code-doing" in capsys.readouterr().out


def test_needs_human_flags_and_clears(paths: queues.Paths, fake: Path) -> None:
    assert load(paths).needs_human("000002", False) == "000002: needs the human"
    assert calls(fake)[-1] == "20261203000002 --set enh macs code-todo needs-human"
    assert load(paths).needs_human("000005", False) == "000005: already flagged"
    assert load(paths).needs_human("000005", True) == "000005: cleared"
    assert load(paths).needs_human("000002", True) == "000002: already clear"


def test_migrate_turns_status_waiting_into_the_tag(waves: queues.Paths, fake: Path) -> None:
    write_item(waves.backlog, "20261203000050", "Held", "bug, code-todo", status="waiting")
    out = load(waves).migrate(False)
    log = fake.read_text(encoding="utf-8")
    assert "000050: none → code-todo, needs-human" in out
    assert "20261203000050 --set bug code-todo needs-human" in log and "20261203000050 --set todo" in log


def test_split_files_a_child_per_repo_and_keeps_the_parent_at_the_earliest(paths: queues.Paths, fake: Path) -> None:
    out = load(paths).split("000002", ["macs", "miha"]).splitlines()
    assert out[0] == "000002: split into 2 children, at code-todo (its least advanced child's stage)" and len(out) == 3 and out[1].endswith("macs, code-todo")
    log = fake.read_text(encoding="utf-8")
    assert "--title Beta (macs) --slug - --priority high --tags enh macs code-todo parent-000002" in log
    assert "20261203000002 --set" not in log and queues.Moves(paths.moves).read()[-1].target == "split"
    child = next(paths.backlog.glob("*-child.md"))
    assert "- Parent: [000002](" in child.read_text(encoding="utf-8")
    assert "- Child (macs): [" in next(paths.backlog.glob("*000002-slug.md")).read_text(encoding="utf-8")


def test_split_writes_the_sibling_lines_to_each_new_child_and_none_to_an_only_child(paths: queues.Paths, fake: Path) -> None:
    load(paths).split("000002", ["macs", "miha"])
    texts = [each.read_text(encoding="utf-8") for each in sorted(paths.backlog.glob("*-child.md"))]
    assert len(texts) == 2
    assert all("- Siblings: [" in text and "Mail arch/coord-code before merging" in text and "Code reviewer: read the siblings' branches" in text for text in texts)
    assert "(miha)" in texts[0] and "(macs)" in texts[1]


def test_split_with_one_repo_writes_no_sibling_line(paths: queues.Paths, fake: Path) -> None:
    load(paths).split("000002", ["macs"])
    assert "Siblings" not in next(paths.backlog.glob("*-child.md")).read_text(encoding="utf-8")


def test_a_split_retry_that_makes_no_child_writes_no_second_sibling_line(paths: queues.Paths, fake: Path) -> None:
    write_item(paths.backlog, "20261203000021", "Kid A", "enh, macs, parent-000002, code-doing")
    write_item(paths.backlog, "20261203000022", "Kid B", "enh, miha, parent-000002, code-doing")
    load(paths).split("000002", ["macs", "miha"])
    assert list(paths.backlog.glob("*-child.md")) == []


def test_split_names_an_existing_child_as_a_sibling_of_the_new_one(paths: queues.Paths, fake: Path) -> None:
    write_item(paths.backlog, "20261203000021", "Kid A", "enh, macs, parent-000002, code-doing")
    load(paths).split("000002", ["macs", "miha"])
    assert "(macs)" in next(paths.backlog.glob("*-child.md")).read_text(encoding="utf-8")


def test_split_moves_a_parent_from_an_earlier_stage_to_code_todo(paths: queues.Paths, fake: Path) -> None:
    write_item(paths.backlog, "20261203000020", "Parent", "bug, arch, macs, design-done")
    assert load(paths).split("000020", ["macs"]).startswith("000020: split into 1 children, at code-todo")
    assert "20261203000020 --set bug arch macs code-todo" in fake.read_text(encoding="utf-8")


def test_a_parent_is_never_started_and_counts_toward_no_limit(paths: queues.Paths) -> None:
    write_item(paths.backlog, "20261203000020", "Parent", "bug, arch, code-doing", priority="immediate")
    write_item(paths.backlog, "20261203000021", "Kid", "bug, macs, parent-000020, code-todo", priority="immediate")
    write_item(paths.backlog, "20261203000023", "Parent two", "bug, arch, code-todo", priority="immediate")
    write_item(paths.backlog, "20261203000024", "Kid two", "bug, macs, parent-000023, code-todo", priority="immediate")
    loaded = load(paths)
    assert loaded.doing("code") == 1
    assert "000020" not in loaded.next("code") and "000023" not in loaded.next("code") and "000021" in loaded.next("code")
    assert loaded.is_parent(loaded._find("000020")) and not loaded.is_parent(loaded._find("000021"))


def test_112945_a_parent_worked_as_an_item_is_not_a_container(paths: queues.Paths, monkeypatch: pytest.MonkeyPatch) -> None:
    write_item(paths.backlog, "20261203000020", "Parent", "bug, arch, code-done", priority="high")
    write_item(paths.backlog, "20261203000021", "Kid", "bug, arch, parent-000020, code-todo", priority="high")
    monkeypatch.setattr("_queue_retire.item_agents", lambda item, root, roles=None: [])
    assert load(paths).is_container(load(paths)._find("000020")) and not load(paths).is_container(load(paths)._find("000021"))
    monkeypatch.setattr("_queue_retire.item_agents", lambda item, root, roles=None: ["bli-000020-engineer"] if item == "000020" else [])
    worked = load(paths)
    assert worked.is_parent(worked._find("000020")) and not worked.is_container(worked._find("000020"))
    assert worked.reloaded().worked == worked.worked


@pytest.fixture
def lookups(monkeypatch: pytest.MonkeyPatch) -> list[Path]:
    seen: list[Path] = []

    def microspaces(root: Path) -> dict[str, Path]:
        seen.append(root)
        return {"macs": root / "macs"}

    monkeypatch.setattr(queues.queue_retire, "microspaces", microspaces)
    monkeypatch.setattr("_queue_retire.item_agents", lambda item, root, roles=None: [])
    return seen


def parents_with_repo_tags(paths: queues.Paths) -> None:
    for parent, kid in (("000020", "000021"), ("000022", "000023"), ("000024", "000025")):
        write_item(paths.backlog, f"20261203{parent}", "Parent", "bug, macs, code-todo")
        write_item(paths.backlog, f"20261203{kid}", "Kid", f"bug, macs, parent-{parent}, code-todo")


def test_190029_the_microspaces_are_looked_up_once_for_every_parent(paths: queues.Paths, lookups: list[Path]) -> None:
    parents_with_repo_tags(paths)
    loaded = load(paths)
    assert all(loaded.is_container(loaded._find(parent)) for parent in ("000020", "000022", "000024"))
    assert loaded.microspaces() == {"macs": paths.backlog.parents[1] / "macs"}
    assert lookups == [paths.backlog.parents[1]]


def test_190029_a_reload_keeps_the_lookup_and_a_fresh_load_redoes_it(paths: queues.Paths, lookups: list[Path]) -> None:
    parents_with_repo_tags(paths)
    loaded = load(paths)
    loaded.microspaces()
    again = loaded.reloaded()
    again.worked.clear()
    assert again.is_container(again._find("000022"))
    assert len(lookups) == 1
    load(paths).microspaces()
    assert len(lookups) == 2


def test_190029_an_empty_lookup_is_kept_for_the_run(paths: queues.Paths, monkeypatch: pytest.MonkeyPatch) -> None:
    parents_with_repo_tags(paths)
    seen: list[Path] = []
    monkeypatch.setattr(queues.queue_retire, "microspaces", lambda root: seen.append(root) or {})
    monkeypatch.setattr("_queue_retire.item_agents", lambda item, root, roles=None: [])
    loaded = load(paths)
    assert all(loaded.is_container(loaded._find(parent)) for parent in ("000020", "000022", "000024"))
    assert len(seen) == 1


def test_the_show_header_leaves_a_parent_out_of_its_todo_count(paths: queues.Paths) -> None:
    write_item(paths.backlog, "20261203000020", "Parent", "bug, arch, code-todo")
    write_item(paths.backlog, "20261203000021", "Kid", "bug, macs, parent-000020, code-todo")
    assert load(paths).head("code").startswith("code · 3 todo,")


def test_a_childs_move_moves_the_parent_to_the_earliest_child(paths: queues.Paths, fake: Path) -> None:
    write_item(paths.backlog, "20261203000020", "Parent", "bug, macs, miha, code-todo")
    write_item(paths.backlog, "20261203000021", "Kid A", "bug, macs, parent-000020, code-todo")
    write_item(paths.backlog, "20261203000022", "Kid B", "bug, miha, parent-000020, code-todo")
    assert "000020" not in load(paths).move("000021", "code-doing")
    out = load(paths).move("000022", "code-doing")
    assert "000020" not in out
    write_item(paths.backlog, "20261203000021", "Kid A", "bug, macs, parent-000020, code-doing")
    assert "20261203000020 --set bug miha macs review-code-todo" not in fake.read_text(encoding="utf-8")
    out = load(paths).move("000022", "review-code-todo")
    assert "000020: code-todo → code-doing (its least advanced child)" in out
    assert "20261203000020 --set bug miha macs code-doing" in fake.read_text(encoding="utf-8")


def test_a_fresh_parent_becomes_doing_when_its_child_starts(paths: queues.Paths, fake: Path) -> None:
    write_item(paths.backlog, "20261203000020", "Parent", "bug, macs, code-todo")
    write_item(paths.backlog, "20261203000021", "Kid", "bug, macs, parent-000020, code-todo")
    out = load(paths).move("000021", "code-doing")
    assert "000020: code-todo → code-doing (its least advanced child)" in out
    assert "20261203000020 --set doing" in calls(fake)


def test_closing_a_child_lets_the_parent_follow_the_rest(paths: queues.Paths, fake: Path) -> None:
    write_item(paths.backlog, "20261203000020", "Parent", "bug, macs, miha, code-todo")
    write_item(paths.backlog, "20261203000021", "Kid A", "bug, macs, parent-000020, code-todo")
    write_item(paths.backlog, "20261203000022", "Kid B", "bug, miha, parent-000020, test-doing")
    out = load(paths).close("000021")
    assert "000020: code-todo → test-doing (its least advanced child)" in out


def test_a_childs_start_leaves_a_paused_parent_where_it_is(paths: queues.Paths, fake: Path) -> None:
    write_item(paths.backlog, "20261203000020", "Parent", "bug, macs, code-todo, pause")
    write_item(paths.backlog, "20261203000021", "Kid", "bug, macs, parent-000020, code-todo")
    out = load(paths).move("000021", "code-doing")
    assert "000020: left at code-todo (paused), its least advanced child is at code-doing" in out
    assert "20261203000020 --set" not in fake.read_text(encoding="utf-8")


def test_a_childs_start_leaves_a_flagged_parent_where_it_is(paths: queues.Paths, fake: Path) -> None:
    write_item(paths.backlog, "20261203000020", "Parent", "bug, macs, code-todo, needs-human")
    write_item(paths.backlog, "20261203000021", "Kid", "bug, macs, parent-000020, code-todo")
    out = load(paths).move("000021", "code-doing")
    assert "000020: left at code-todo (waiting on the human)" in out
    assert "20261203000020 --set" not in fake.read_text(encoding="utf-8")


def test_a_childs_forced_move_leaves_a_paused_parent_where_it_is(paths: queues.Paths, fake: Path) -> None:
    write_item(paths.backlog, "20261203000020", "Parent", "bug, macs, code-todo, pause")
    write_item(paths.backlog, "20261203000021", "Kid", "bug, macs, parent-000020, code-todo")
    load(paths).move("000021", "code-doing", "why", force=True)
    assert "20261203000020 --set" not in fake.read_text(encoding="utf-8")


def test_closing_a_child_leaves_a_paused_parent_where_it_is(paths: queues.Paths, fake: Path) -> None:
    write_item(paths.backlog, "20261203000020", "Parent", "bug, macs, miha, code-todo, pause")
    write_item(paths.backlog, "20261203000021", "Kid A", "bug, macs, parent-000020, code-todo")
    write_item(paths.backlog, "20261203000022", "Kid B", "bug, miha, parent-000020, test-doing")
    out = load(paths).close("000021")
    assert "000020: left at code-todo (paused)" in out
    assert "20261203000020 --set" not in fake.read_text(encoding="utf-8")


def test_a_child_moving_within_its_paused_parents_stage_gives_no_note(paths: queues.Paths, fake: Path) -> None:
    write_item(paths.backlog, "20261203000020", "Parent", "bug, macs, miha, code-todo, pause")
    write_item(paths.backlog, "20261203000021", "Kid A", "bug, macs, parent-000020, code-todo")
    write_item(paths.backlog, "20261203000022", "Kid B", "bug, miha, parent-000020, code-todo")
    assert "000020" not in load(paths).move("000022", "code-doing")


def test_closing_the_only_child_leaves_a_paused_parent_open(paths: queues.Paths, fake: Path) -> None:
    write_item(paths.backlog, "20261203000020", "Parent", "bug, macs, code-todo, pause")
    write_item(paths.backlog, "20261203000021", "Kid", "bug, macs, parent-000020, code-todo")
    out = load(paths).close("000021")
    assert "000020: left open (paused), its children are all closed" in out
    assert "close it with queues.py close 000020 once the hold lifts" in next(paths.backlog.glob("*000020*.md")).read_text(encoding="utf-8")
    assert "20261203000020 --set" not in fake.read_text(encoding="utf-8")


def test_dropping_the_only_child_leaves_a_flagged_parent_open(paths: queues.Paths, fake: Path) -> None:
    write_item(paths.backlog, "20261203000020", "Parent", "bug, macs, code-todo, needs-human")
    write_item(paths.backlog, "20261203000021", "Kid", "bug, macs, parent-000020, code-todo")
    out = load(paths).drop("000021")
    assert "000020: left open (waiting on the human)" in out
    assert "20261203000020 --set" not in fake.read_text(encoding="utf-8")


def test_check_offers_no_move_for_a_held_lagging_parent(paths: queues.Paths, tmp_path: Path) -> None:
    write_item(paths.backlog, "20261203000020", "Parent", "bug, macs, code-todo, pause")
    write_item(paths.backlog, "20261203000021", "Kid A", "bug, macs, parent-000020, test-todo")
    lines = queue_check.Check.from_queues(load(paths), tmp_path, tmp_path).lines()
    assert not any("queues.py move 000020" in line for line in lines)


def test_check_still_names_unfiled_repos_of_a_held_parent(paths: queues.Paths, tmp_path: Path) -> None:
    write_item(paths.backlog, "20261203000020", "Parent", "bug, macs, miha, test-todo, pause")
    write_item(paths.backlog, "20261203000021", "Kid A", "bug, macs, parent-000020, code-todo")
    lines = queue_check.Check.from_queues(load(paths), tmp_path, tmp_path).lines()
    assert not any("queues.py move 000020" in line for line in lines)
    assert any(line.startswith("000020") and "miha have no child yet" in line for line in lines)


def test_check_names_a_parent_that_lags_its_children(paths: queues.Paths, tmp_path: Path) -> None:
    write_item(paths.backlog, "20261203000020", "Parent", "bug, macs, code-todo")
    write_item(paths.backlog, "20261203000021", "Kid A", "bug, macs, parent-000020, test-todo")
    lines = queue_check.Check.from_queues(load(paths), tmp_path, tmp_path).lines()
    assert any(line.startswith("000020") and "least advanced child is at test-todo → queues.py move 000020 test-todo" in line for line in lines)


def test_quiet_check_prints_nothing_when_all_is_well_and_the_lines_when_not(paths: queues.Paths, tmp_path: Path) -> None:
    for stale in paths.backlog.glob("2*.md"):
        stale.unlink()
    (paths.out / queues.CHECK_FILE).parent.mkdir(parents=True, exist_ok=True)
    load(paths).draw()
    assert queues.run_check(load(paths), tmp_path, quiet=True) == ""
    assert queues.run_check(load(paths), tmp_path) == "nothing looks behind"
    write_item(paths.backlog, "20261203000020", "Parent", "bug, arch, code-todo")
    write_item(paths.backlog, "20261203000021", "Kid A", "bug, macs, parent-000020, test-todo")
    out = queues.run_check(load(paths), tmp_path, quiet=True)
    assert out.startswith("000020") and out.endswith("\n")


def test_duty_lines_name_an_item_newly_waiting_on_felix_and_files_left_uncommitted(paths: queues.Paths, tmp_path: Path) -> None:
    for stale in paths.backlog.glob("2*.md"):
        stale.unlink()
    write_item(paths.backlog, "20261203000030", "Asks", "bug, arch, code-doing, needs-human")
    check = queue_check.Check.from_queues(load(paths), tmp_path, tmp_path)
    assert any(line.startswith("000030") and "newly waiting on the human" in line for line in check.duty_lines())
    later = queue_check.Check(load(paths), [], now=check.now + timedelta(hours=3))
    assert not any("newly waiting" in line for line in later.duty_lines())
    root = paths.backlog.parents[1]
    subprocess.run(["git", "init", "-q", str(root)], check=True)
    (root / "docs" / "plans").mkdir(parents=True, exist_ok=True)
    (root / "docs" / "plans" / "p.md").write_text("x", encoding="utf-8")
    assert any("sit uncommitted" in line for line in later.duty_lines())
    assert not any("sit uncommitted" in line for line in check.duty_lines())


def test_check_gives_a_parent_only_its_parent_line(paths: queues.Paths, tmp_path: Path) -> None:
    write_item(paths.backlog, "20261203000020", "Parent", "bug, arch, code-todo")
    write_item(paths.backlog, "20261203000021", "Kid A", "bug, macs, parent-000020, test-todo")
    check = queue_check.Check.from_queues(load(paths), tmp_path, tmp_path)
    staged = [item.id for item in check._staged()]
    assert "000021" in staged
    assert "000020" not in staged


def test_split_refuses_bad_repos_and_failures(paths: queues.Paths, fake: Path) -> None:
    with pytest.raises(queues.QueueError, match="not nope"):
        load(paths).split("000002", ["nope"])
    with pytest.raises(queues.QueueError, match="not \\(none\\)"):
        load(paths).split("000002", [])
    (fake.parent / "pbl-tools").write_text("#!/bin/sh\nexit 1\n", encoding="utf-8")
    with pytest.raises(queues.backlog.BacklogError, match="pbl-tools failed to file the item"):
        load(paths).split("000002", ["macs"])


def test_the_parent_closes_with_its_last_child(paths: queues.Paths, fake: Path) -> None:
    write_item(paths.backlog, "20261203000020", "Parent", "bug, macs, miha")
    write_item(paths.backlog, "20261203000021", "Kid A", "bug, macs, parent-000020, switch-over-done")
    write_item(paths.backlog, "20261203000022", "Kid B", "bug, miha, parent-000020, code-doing")
    assert load(paths).close("000021") == "000021: closed\n000020: no stage → code-doing (its least advanced child)"
    write_item(paths.backlog, "20261203000022", "Kid B", "bug, miha, parent-000020", status="dropped")
    assert load(paths).close("000021").splitlines()[-1] == "000020: closed"
    assert load(paths).parent_of(load(paths)._find("000022")).id == "000020"
    assert load(paths).parent_of(load(paths)._find("000020")) is None


def test_the_board_groups_children_under_their_parent(paths: queues.Paths) -> None:
    write_item(paths.backlog, "20261203000030", "Parent", "bug, arch")
    write_item(paths.backlog, "20261203000031", "Kid", "bug, macs, parent-000030, code-todo")
    write_item(paths.backlog, "20261203000032", "Orphan", "bug, parent-999999, code-todo")
    page = board_for(paths)
    assert re.search(r'<span class="group"><a class="chip" style="--repo:#[0-9a-f]+" href="#i20261203000030" title="Parent">000030<small class="mark">◆</small></a><a class="chip" style="--repo:#[0-9a-f]+" href="#i20261203000031"', page)
    assert 'id="i20261203000030"' in page
    assert "<h2>switch over</h2>" in page


def test_append_plan_keeps_the_section_tidy(tmp_path: Path) -> None:
    target = tmp_path / "x.md"
    target.write_text("# T\n\n## Plan\n- a\n\n\n## Other\ntext\n", encoding="utf-8")
    queues.append_plan(target, "b")
    assert target.read_text(encoding="utf-8") == "# T\n\n## Plan\n\n- a\n- b\n\n\n## Other\ntext\n"


def test_status_follows_the_first_doing(paths: queues.Paths, fake: Path) -> None:
    load(paths).move("000002", "code-doing")
    assert "20261203000002 --set doing" in calls(fake)
    assert queues.Migration.status_for("doing", "done") == ""


def test_drop_sets_status_dropped_and_logs(paths: queues.Paths, fake: Path) -> None:
    assert load(paths).drop("000001") == "000001: dropped"
    assert any("--set dropped" in line for line in calls(fake))
    assert queues.Moves(paths.moves).read()[-1].target == "dropped"
    assert run(paths, "drop", "000008") == 0


def test_dropping_the_last_child_closes_the_parent(paths: queues.Paths, fake: Path) -> None:
    write_item(paths.backlog, "20261203000020", "Parent", "bug, macs, miha")
    write_item(paths.backlog, "20261203000021", "Kid A", "bug, macs, parent-000020, code-doing")
    write_item(paths.backlog, "20261203000022", "Kid B", "bug, miha, parent-000020", status="done")
    assert load(paths).drop("000021").splitlines()[-1] == "000020: closed"


def test_dropping_every_child_drops_the_parent(paths: queues.Paths, fake: Path) -> None:
    write_item(paths.backlog, "20261203000020", "Parent", "bug, macs, miha")
    write_item(paths.backlog, "20261203000021", "Kid A", "bug, macs, parent-000020, code-doing")
    write_item(paths.backlog, "20261203000022", "Kid B", "bug, miha, parent-000020", status="dropped")
    assert load(paths).drop("000021").splitlines()[-1] == "000020: dropped"


def test_split_skips_a_repo_that_has_a_child(paths: queues.Paths, fake: Path) -> None:
    write_item(paths.backlog, "20261203000021", "Kid A", "enh, macs, parent-000002, code-doing")
    out = load(paths).split("000002", ["macs", "miha"]).splitlines()
    assert out[0] == "000002: split into 1 children, at code-todo (its least advanced child's stage)" and out[1] == "macs: already has a child, skipped"
    assert len(out) == 3 and out[2].endswith("miha, code-todo")


def test_board_shows_each_gate_under_the_heading_and_in_the_todo_list(paths: queues.Paths) -> None:
    run(paths, "entrance", "code", "top")
    page = board_for(paths)
    assert '<h2>code</h2><p class="note">open for top and above</p>' in page
    todo = page[page.index("to do <span>", page.index("<h2>code</h2>")):]
    assert todo.index("000003") < todo.index('<div class="gate">+1 below the gate</div>') < todo.index("000002")
    run(paths, "entrance", "code", "high")
    assert board_for(paths).count("below the gate</div>") == 0
    run(paths, "entrance", "code", "none")
    page = board_for(paths).split("<h2>review code</h2>")[0].split("<h2>code</h2>")[1]
    assert '<p class="note">fully open</p>' in page and 'class="gate"' not in page


def test_the_old_entrance_key_is_refused_and_the_chart_label_is_short(tmp_path: Path) -> None:
    old = tmp_path / "old.toml"
    old.write_text("[code]\nentrance = \"low\"\n", encoding="utf-8")
    with pytest.raises(queues.QueueError, match="says entrance"):
        queues.Controls.from_path(old)
    assert [queues.Control(p).short_gate for p in ("none", "ubermax", "immediate", "medium")] == [None, "closed", "immediate", "medium +"]



def test_note_adds_a_dated_plan_line_and_prints_the_sha(paths: queues.Paths, capsys: pytest.CaptureFixture[str]) -> None:
    assert run(paths, "note", "000002", "hello there") == 0
    text = (paths.backlog / "20261203000002-slug.md").read_text(encoding="utf-8")
    assert re.search(r"## Plan\n\n- \d{4}-\d\d-\d\d \d\d:\d\d[+-]\d\d:\d\d: hello there\n", text)
    assert re.search(r"000002: noted; 20261203000002-slug.md sha=[0-9a-f]{12}", capsys.readouterr().out)


def test_move_with_a_note_moves_then_notes_and_a_refused_move_leaves_no_note(paths: queues.Paths, fake: Path) -> None:
    out = load(paths).move("000002", "review-code", "branch pushed")
    assert out.startswith("000002: code-todo → review-code-todo\n000002: noted")
    assert "branch pushed" in (paths.backlog / "20261203000002-slug.md").read_text(encoding="utf-8")
    run(paths, "entrance", "code", "top")
    with pytest.raises(queues.QueueError):
        load(paths).move("000006", "code-doing", "should not appear")
    assert "should not appear" not in (paths.backlog / "20261203000006-slug.md").read_text(encoding="utf-8")


def test_an_item_is_found_by_its_path_and_a_twin_error_names_both(paths: queues.Paths) -> None:
    write_item(paths.backlog, "20261204000002", "Twin", "job, code-todo")
    found = load(paths)
    assert found.note(str(paths.backlog / "20261204000002-slug.md"), "x").startswith("000002: noted")
    with pytest.raises(queues.QueueError, match="20261203000002, 20261204000002"):
        found.note("000002", "x")


def test_items_below_analyses_gate_are_stacked_under_its_gate_line(paths: queues.Paths) -> None:
    write_item(paths.backlog, "20261208000001", "Low one", "enh, analyse-todo", priority="low")
    write_item(paths.backlog, "20261208000002", "Low two", "enh, analyse-todo", priority="low")
    write_item(paths.backlog, "20261208000003", "Mid", "enh, analyse-todo", priority="medium")
    run(paths, "entrance", "analyse", "medium")
    chart = queues.Chart.from_queues(load(paths), "now")
    assert chart.columns[0].below == Counter(low=2, none=1)
    svg = chart.to_svg()
    assert svg.index("analyse todo: low 2 ") < svg.index("analyse todo: medium 1 ") < svg.index('class="gate"')


def test_the_left_scale_sits_just_left_of_analyse_with_no_divider_there() -> None:
    chart  = queues.Chart("now", (queues.Column("analyse", (Counter(low=3), Counter(), Counter()), None), queues.Column("code", (Counter(low=1), Counter(), Counter()), None)))
    placed = chart._placed(chart.columns)
    svg    = chart.panel()
    assert placed[0][2] == chart.left + chart.GAP and chart.left == chart.EDGE + chart.label_width + 6
    assert f'x1="{chart.left}" y1="{chart.BASE - chart.PLOT}" x2="{chart.left}" y2="{chart.BASE}"' in svg and f'x1="{placed[0][2] - 11}" y1="{chart.BASE - chart.PLOT}"' not in svg
    assert f'x1="{placed[1][2] - 11}" y1="{chart.BASE - chart.PLOT}"' in svg


def test_the_chart_draws_no_building_or_waiting_words_however_many_builds_there_are(paths: queues.Paths) -> None:
    paths.builds.write_text('{"claims": [{"item": "000001", "state": "held"}, {"item": "000002", "state": "waiting"}, {"item": "000003", "state": "waiting"}]}', encoding="utf-8")
    chart = queues.Chart.from_queues(load(paths), "now")
    svg   = chart.to_svg()
    assert 'class="build-test"' not in svg and ">building<" not in svg and ">waiting<" not in svg and "building: " not in svg and "waiting: " not in svg


def builds(paths: queues.Paths) -> tuple[dict[tuple[str, str], list[str]], dict[tuple[str, str], list[str]]]:
    found: tuple[dict[tuple[str, str], list[str]], dict[tuple[str, str], list[str]]] = ({}, {})
    snap = queues.Snapshot.from_queues(load(paths), "now")
    for stage in snap.stages:
        for state in queues.STATES:
            entries = [entry for entry in snap.entries(stage.states[state]) if not entry.parts]
            for kind, named in enumerate(({queues.BUILDING}, {queues.BUILD_WAIT, queues.TEST_WAIT})):
                if ids := [entry.id for entry in entries if named & set(entry.reasons)]:
                    found[kind][(stage.name, state)] = ids
    return found


def test_only_items_a_running_claim_names_count_as_building(paths: queues.Paths) -> None:
    write_item(paths.backlog, "20261203000009", "Same repo", "imp, arch, code-doing")
    write_item(paths.backlog, "20261203000010", "Listed", "imp, arch, test-doing")
    paths.builds.write_text('{"claims": [{"item": "000001", "state": "held", "items": ["000010"]}]}', encoding="utf-8")
    building, waiting = builds(paths)
    assert building == {("code", "doing"): ["000001"], ("test", "doing"): ["000010"]} and waiting == {}


def test_a_claim_marks_only_the_items_still_at_a_stage_a_build_belongs_to(paths: queues.Paths) -> None:
    write_item(paths.backlog, "20261203000009", "Switched over", "imp, arch, switch-over-done")
    write_item(paths.backlog, "20261203000010", "Installed", "imp, arch, install-done")
    write_item(paths.backlog, "20261203000011", "Testing", "imp, arch, test-doing")
    for state in ("held", "waiting"):
        paths.builds.write_text(f'{{"claims": [{{"item": "000011", "state": "{state}", "items": ["000009", "000010"]}}]}}', encoding="utf-8")
        building, waiting = builds(paths)
        marked = building or waiting
        assert marked == {("test", "doing"): ["000011"]} and not (building and waiting)


def test_items_waiting_for_a_build_are_those_a_waiting_claim_names_and_never_held(paths: queues.Paths) -> None:
    write_item(paths.backlog, "20261203000009", "To test", "imp, macs, test-todo")
    write_item(paths.backlog, "20261203000010", "Testing", "imp, miha, test-doing")
    write_item(paths.backlog, "20261203000011", "Flagged", "imp, miha, test-todo, needs-human")
    write_item(paths.backlog, "20261203000012", "Paused", "imp, miha, code-doing, pause")
    paths.builds.write_text('{"claims": [{"item": "000002", "state": "waiting"}, {"item": "000011", "state": "waiting", "items": ["000012"]}]}', encoding="utf-8")
    building, waiting = builds(paths)
    assert building == {} and waiting == {("code", "todo"): ["000002"]}


def test_a_claim_reads_its_items_list() -> None:
    assert queues.Claim("000001", "held", ("000002",)).named == ("000001", "000002")


def test_an_item_behind_several_claims_counts_once_and_a_claim_with_no_item_counts_nothing(paths: queues.Paths) -> None:
    paths.builds.write_text('{"claims": [{"item": "000001", "state": "waiting"}, {"item": "000001", "state": "held"}, {"item": "none", "state": "held"}]}', encoding="utf-8")
    building, waiting = builds(paths)
    assert building == {("code", "doing"): ["000001"]} and waiting == {}


def test_the_small_tag_sits_after_the_kind_tags_and_before_the_repos() -> None:
    assert backlog.order_tags(["macs", "small", "ux", "code-todo", "bug"]) == ["bug", "ux", "small", "macs", "code-todo"]


def test_size_small_adds_the_tag_with_a_plan_note_and_full_removes_it(paths: queues.Paths, fake: Path) -> None:
    assert load(paths).size("000002", "small", "one repo, names the change, no wire") == "000002: small"
    assert calls(fake) == ["20261203000002 --set enh small macs code-todo"]
    assert "small: one repo, names the change, no wire" in (paths.backlog / "20261203000002-slug.md").read_text(encoding="utf-8")
    write_item(paths.backlog, "20261203000020", "Tiny", "enh, small, macs, code-todo")
    assert load(paths).size("000020", "small", "") == "000020: already small"
    assert load(paths).size("000020", "full", "") == "000020: full"
    assert calls(fake)[-1] == "20261203000020 --set enh macs code-todo"
    assert load(paths).size("000002", "full", "") == "000002: already full"


def test_size_refuses_another_size(paths: queues.Paths) -> None:
    with pytest.raises(queues.QueueError, match="small or full"):
        load(paths).size("000002", "medium", "")


def test_size_runs_from_the_command_line(paths: queues.Paths, fake: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert run(paths, "size", "000002", "small", "--note", "clear") == 0
    assert "000002: small" in capsys.readouterr().out
    with pytest.raises(SystemExit):
        run(paths, "size", "000002", "medium")


def test_a_small_item_wears_the_mark_in_show_next_and_the_board(paths: queues.Paths) -> None:
    write_item(paths.backlog, "20261203000021", "Lighter", "enh, small, macs, code-todo", priority="medium")
    loaded = load(paths)
    assert "Lighter  »" in loaded.show("code") and "Beta  »" not in loaded.show("code")
    assert "Lighter »" in loaded.next("code")
    page = queues.Board.from_queues(loaded, "now").to_html()
    assert page.count('<small class="mark">»</small>') == 1 and "small: lighter path" in page
    assert "<span><b>»</b>small: lighter path</span>" in page


def test_the_chart_leaves_a_split_parent_out_so_it_is_not_counted_twice(paths: queues.Paths) -> None:
    write_item(paths.backlog, "20261203000040", "Parent", "bug, arch, macs, code-todo", priority="immediate")
    write_item(paths.backlog, "20261203000041", "Kid one", "bug, macs, parent-000040, code-todo", priority="immediate")
    write_item(paths.backlog, "20261203000042", "Kid two", "bug, arch, parent-000040, code-doing", priority="immediate")
    write_item(paths.backlog, "20261203000043", "Plain", "bug, arch, code-todo", priority="immediate")
    code = next(column for column in queues.Chart.from_queues(load(paths), "now").columns if column.name == "code")
    assert code.total == 7
    assert code.counts[0]["immediate"] == 3


def test_the_board_still_lists_a_parent_marked_with_its_childrens_stages(paths: queues.Paths) -> None:
    write_item(paths.backlog, "20261203000040", "Parent", "bug, arch, macs, code-todo")
    write_item(paths.backlog, "20261203000041", "Kid one", "bug, macs, parent-000040, code-todo")
    write_item(paths.backlog, "20261203000042", "Kid two", "bug, arch, parent-000040, review-code-done")
    page = board_for(paths)
    assert 'id="i20261203000040"' in page and "parent: 000041 code todo, 000042 review-code done" in page
    assert "<small class=\"mark\">◆</small>" in page
    assert queues.Entry.from_json(queues.Snapshot.from_queues(load(paths), "now").items["20261203000040"].to_json()).parts


def test_show_and_the_summary_treat_a_parent_like_the_chart(paths: queues.Paths) -> None:
    write_item(paths.backlog, "20261203000040", "Parent", "bug, arch, macs, code-todo")
    write_item(paths.backlog, "20261203000041", "Kid one", "bug, macs, parent-000040, code-todo")
    loaded = load(paths)
    assert "000040 high      Parent  ◆" in loaded.show("code")
    code = next(line for line in queues.Snapshot.from_queues(loaded, "now").summary(Path("x")).splitlines() if line.startswith("code "))
    assert "to do 3" in code


def test_the_pick_order_is_priority_then_older_whatever_the_stage(paths: queues.Paths) -> None:
    write_item(paths.backlog, "20261203000050", "Old early", "imp, arch, design-done", priority="top")
    write_item(paths.backlog, "20261203000051", "Late", "imp, arch, test-todo", priority="top")
    write_item(paths.backlog, "20261203000052", "New early", "imp, arch, design-done", priority="top")
    write_item(paths.backlog, "20261203000053", "Low but far", "imp, arch, install-done", priority="low")
    ours   = {"000050", "000051", "000052", "000053"}
    picked = [item.id for item in sorted(load(paths).items, key=queues.sort_key) if item.id in ours]
    assert picked == ["000050", "000051", "000052", "000053"]


def test_a_small_item_goes_before_a_full_one_in_a_priority_but_after_a_higher_priority(paths: queues.Paths) -> None:
    write_item(paths.backlog, "20261203000060", "Full old", "imp, arch, code-todo", priority="high")
    write_item(paths.backlog, "20261203000061", "Small new", "imp, arch, small, code-todo", priority="high")
    write_item(paths.backlog, "20261203000062", "Top full", "imp, arch, code-todo", priority="top")
    write_item(paths.backlog, "20261203000063", "Medium small", "imp, arch, small, code-todo", priority="medium")
    ours   = {"000060", "000061", "000062", "000063"}
    picked = [item.id for item in sorted(load(paths).items, key=queues.sort_key) if item.id in ours]
    assert picked == ["000062", "000061", "000060", "000063"]


def test_a_full_item_waiting_over_a_day_goes_ahead_of_small_ones(paths: queues.Paths) -> None:
    write_item(paths.backlog, "20261203000070", "Full old", "imp, arch, code-todo", priority="high")
    write_item(paths.backlog, "20261203000071", "Small", "imp, arch, small, code-todo", priority="high")
    assert [item.id for item in load(paths).members("code", "todo") if item.id in {"000070", "000071"}] == ["000071", "000070"]
    old = (queues.datetime.now().astimezone() - queues.STARVED_AFTER - queues.timedelta(minutes=1)).isoformat(timespec="seconds")
    queues.Moves(paths.moves).append(queues.Move(old, "20261203000070", "design-done", "code-todo", "x"))
    assert [item.id for item in load(paths).members("code", "todo") if item.id in {"000070", "000071"}] == ["000070", "000071"]
    recent = queues.datetime.now().astimezone().isoformat(timespec="seconds")
    queues.Moves(paths.moves).append(queues.Move(recent, "20261203000070", "code-doing", "code-todo", "x"))
    assert [item.id for item in load(paths).members("code", "todo") if item.id in {"000070", "000071"}] == ["000071", "000070"]


def test_a_full_item_with_no_logged_arrival_starves_by_its_files_age(paths: queues.Paths) -> None:
    write_item(paths.backlog, "20261203000080", "Full old", "imp, arch, code-todo", priority="high")
    write_item(paths.backlog, "20261203000081", "Small", "imp, arch, small, code-todo", priority="high")
    ours = lambda: [item.id for item in load(paths).members("code", "todo") if item.id in {"000080", "000081"}]
    assert ours() == ["000081", "000080"]
    path = next(paths.backlog.glob("20261203000080-*.md"))
    old  = (queues.datetime.now() - queues.STARVED_AFTER - queues.timedelta(minutes=1)).timestamp()
    os.utime(path, (old, old))
    assert ours() == ["000080", "000081"]


def test_a_threshold_file_saying_closed_is_read_as_ubermax_and_shown_as_closed(tmp_path: Path) -> None:
    path = tmp_path / "queues.toml"
    path.write_text('[install]\nopen-for = "closed"\nlimit = "none"\n', encoding="utf-8")
    control = queues.Controls.from_path(path).queues["install"]
    assert control.open_for == "ubermax" and control.gate == "closed" and control.short_gate == "closed"
    assert not control.admits("immediate") and 'open-for = "ubermax"' in control.to_toml("install")


EDITING_PBL = """#!/bin/sh
field="$1"; shift
while [ $# -gt 0 ] && [ "$1" != --set ]; do
  case "$1" in --backlog) dir="$2";; --id) id="$2";; esac
  shift
done
if [ $# -eq 0 ]; then echo "fake pbl-tools: no --set in the arguments" >&2; exit 2; fi
shift
file=$(ls "$dir"/"$id"*.md)
case "$field" in
  tags) list=$(echo "$*" | sed 's/ /, /g'); sed "s/^tags: .*/tags: [$list]/" "$file" > "$file.new";;
  status) sed "s/^status: .*/status: $*/" "$file" > "$file.new";;
  priority) sed "s/^priority: .*/priority: $*/" "$file" > "$file.new";;
esac
mv "$file.new" "$file"
"""


def test_the_fake_pbl_tools_fails_loudly_when_set_is_missing(real: None) -> None:
    done = subprocess.run(["pbl-tools", "tags", "--id", "1"], capture_output=True, text=True, timeout=10)
    assert done.returncode != 0 and "no --set" in done.stderr


@pytest.fixture
def real(tmp_path_factory: pytest.TempPathFactory, monkeypatch: pytest.MonkeyPatch) -> None:
    tools = tmp_path_factory.mktemp("real-bin")
    exe   = tools / "pbl-tools"
    exe.write_text(EDITING_PBL, encoding="utf-8")
    exe.chmod(0o755)
    monkeypatch.setenv("PATH", f"{tools}:/usr/bin:/bin")
    monkeypatch.setenv("MICA_AGENT", "tester")


@pytest.fixture
def mail(monkeypatch: pytest.MonkeyPatch) -> list[tuple[str, str, str]]:
    sent: list[tuple[str, str, str]] = []
    monkeypatch.setattr(queues, "send_mail", lambda address, subject, body, low=False, **kwargs: sent.append((address, subject, body)) or True)
    return sent


def tags_of(paths: queues.Paths, ident: str) -> tuple[str, ...]:
    return next(item.tags for item in load(paths).items if item.id == ident)


def switch(paths: queues.Paths, *stages: str, word: str = "notify") -> None:
    for stage in stages:
        assert run(paths, word, stage, "on") == 0


def test_start_pass_and_fail_give_the_stage_and_refuse_the_wrong_ones(paths: queues.Paths, real: None) -> None:
    write_item(paths.backlog, "20261203000030", "Reviewing", "imp, arch, review-code-todo")
    loaded = load(paths)
    assert loaded.start("000002") == "000002: code-todo → code-doing"
    assert "enh" in tags_of(paths, "000002") and "code-doing" in tags_of(paths, "000002")
    with pytest.raises(queues.QueueError, match="not at a todo: start needs it there"):
        loaded.start("000002")
    with pytest.raises(queues.QueueError, match="nothing to send back to: use pass"):
        loaded.send_back("000002")
    assert loaded.finish("000002") == "000002: code-doing → code-done"
    with pytest.raises(queues.QueueError, match="not at a doing: pass needs it there"):
        loaded.finish("000002")
    loaded.start("000030")
    assert loaded.send_back("000030", "found a bug") == "000030: review-code-doing → code-todo\n000030: noted; 20261203000030-slug.md sha=" + hashlib.sha256((paths.backlog / "20261203000030-slug.md").read_bytes()).hexdigest()[:12]
    with pytest.raises(queues.QueueError, match="no stage"):
        loaded.start("000008")


def test_the_words_work_from_the_command_line(paths: queues.Paths, real: None, capsys: pytest.CaptureFixture[str]) -> None:
    assert run(paths, "start", "000002") == 0 and run(paths, "pass", "000002", "--note", "built") == 0
    write_item(paths.backlog, "20261203000031", "Reviewing", "imp, review-code-doing")
    assert run(paths, "fail", "000031") == 0
    assert "code-todo" in tags_of(paths, "000031") and "code-done" in tags_of(paths, "000002")
    assert "000002: code-todo → code-doing" in capsys.readouterr().out


def test_each_move_is_logged_with_the_way_it_was_made(paths: queues.Paths, real: None) -> None:
    loaded = load(paths)
    loaded.start("000002")
    loaded.move("000002", "review-code")
    loaded.finish("000001", by="odd")
    assert [move.by for move in queues.Moves(paths.moves).read()] == ["stage-move", "move", "odd"]
    assert queues.Move.from_json('{"time": "t", "item": "i", "from": "a", "to": "b", "who": "w"}').by == ""


def test_a_second_writer_works_on_a_fresh_read_not_the_one_it_loaded(paths: queues.Paths, real: None) -> None:
    stale = load(paths)
    write_item(paths.backlog, "20261203000002", "Beta", "enh, macs, code-doing")
    with pytest.raises(queues.QueueError, match="not at a todo"):
        stale.start("000002")


@pytest.mark.parametrize("stage, expected", [
    ("analyse", "review-analysis"), ("review-analysis", "design"), ("design", "review-design"), ("review-design", "code"), ("code", "review-code"),
    ("review-code", "build-test"), ("build-test", "test"), ("test", "review-test"), ("review-test", "human-review"), ("human-review", "regression"), ("regression", "build-release"), ("build-release", "publish"), ("publish", "install"), ("install", "switch-over"), ("switch-over", None),
])
def test_the_advance_table_has_one_answer_for_each_stage(paths: queues.Paths, stage: str, expected: str | None) -> None:
    item = next(each for each in load(paths).items if each.id == "000008")
    assert queues.Queues._next_stage(item, stage) == expected


def test_a_small_item_skips_review_test(paths: queues.Paths) -> None:
    write_item(paths.backlog, "20261203000032", "Small", f"job, test-done, {backlog.SMALL}")
    item = next(each for each in load(paths).items if each.id == "000032")
    assert queues.Queues._next_stage(item, "test") == "regression"


def test_only_an_item_crossing_subsystems_enters_architecture_review(paths: queues.Paths) -> None:
    write_item(paths.backlog, "20261203000033", "Crosses", f"job, review-design-done, {backlog.CROSSING}")
    items = {each.id: each for each in load(paths).items}
    assert queues.Queues._next_stage(items["000033"], "review-design") == "review-arch"
    assert queues.Queues._next_stage(items["000033"], "review-arch") == "code"
    assert queues.Queues._next_stage(items["000008"], "review-design") == "code"


def test_architecture_review_sits_between_review_design_and_code_and_sends_back_to_design() -> None:
    assert queues.STAGES[queues.STAGES.index("review-design") + 1] == "review-arch" and queues.STAGES[queues.STAGES.index("review-arch") + 1] == "code"
    assert queues.SEND_BACK["review-arch"] == "design" and queues.RECIPIENTS["review-arch"] == "arch/coord-design"
    assert "review-arch" in queues.MACRO_STAGES["Design"]


def test_the_crossing_tag_sits_after_small_and_before_the_repos() -> None:
    assert backlog.order_tags(["macs", "crossing", "small", "bug", "code-todo"]) == ["bug", "small", "crossing", "macs", "code-todo"]


def test_the_sweep_advances_each_unheld_done_one_hop_and_leaves_the_rest(paths: queues.Paths, real: None, mail: list[tuple[str, str, str]]) -> None:
    write_item(paths.backlog, "20261203000040", "Moves on", "job, analyse-done")
    write_item(paths.backlog, "20261203000041", "Held", "job, code-done, needs-human")
    write_item(paths.backlog, "20261203000042", "Gate", "job, review-design-done")
    write_item(paths.backlog, "20261203000043", "End", "job, switch-over-done")
    write_item(paths.backlog, "20261203000044", "Small", f"job, test-done, {backlog.SMALL}")
    write_item(paths.backlog, "20261203000045", "Parent", "job, design-done")
    write_item(paths.backlog, "20261203000046", "Child", "job, design-todo, parent-000045")
    switch(paths, *queues.STAGES, word="advance")
    assert run(paths, "sweep") == 0
    assert "review-analysis-todo" in tags_of(paths, "000040") and "code-done" in tags_of(paths, "000041")
    assert "code-todo" in tags_of(paths, "000042") and "switch-over-done" not in tags_of(paths, "000043")
    assert "regression-todo" in tags_of(paths, "000044") and "design-done" in tags_of(paths, "000045")
    assert [(move.item, move.by) for move in queues.Moves(paths.moves).read() if move.target == "review-analysis-todo"] == [("20261203000040", "advance")]


def test_a_finish_moves_the_item_on_once_and_a_switch_off_moves_nothing(paths: queues.Paths, real: None) -> None:
    loaded = load(paths)
    loaded.finish("000001")
    assert "code-done" in tags_of(paths, "000001")
    switch(paths, "code", word="advance")
    assert "review-code-todo" in tags_of(paths, "000001")
    write_item(paths.backlog, "20261203000050", "Next", "job, code-doing")
    assert "000050: code-doing → code-done\n000050: code-done → review-code-todo" == load(paths).finish("000050")
    assert "review-code-todo" in tags_of(paths, "000050")


def test_a_switch_is_kept_and_read_back_and_refused_when_wrong(paths: queues.Paths, mail: list[tuple[str, str, str]]) -> None:
    assert run(paths, "notify", "code", "on") == 0
    control = load(paths).controls.queues["code"]
    assert control.notify and not control.advance and "notify = true" in control.to_toml("code")
    assert run(paths, "notify", "code", "off") == 0 and not load(paths).controls.queues["code"].notify
    with pytest.raises(queues.QueueError, match="a switch is notify or advance"):
        load(paths).set_switch("code", "notify", "maybe")
    with pytest.raises(queues.QueueError, match="a switch is notify or advance"):
        load(paths).set_switch("heavy", "notify", "on")
    assert not queues.Control().notify and not queues.Control().advance


def test_a_notice_goes_to_the_coordinator_once_for_each_item_that_may_start(paths: queues.Paths, real: None, mail: list[tuple[str, str, str]]) -> None:
    switch(paths, "code")
    assert run(paths, "sweep") == 0 and run(paths, "sweep") == 0
    assert sorted((address, subject) for address, subject, _ in mail) == [("arch/coord-code", "000003 code: ready"), ("arch/coord-macs", "000002 code: ready")]
    immediate = next(body for _, subject, body in mail if subject == "000003 code: ready")
    assert "brief its agent; the agent calls `stage-move start`" in immediate and "(immediate)" in immediate
    assert all(notice.sent for notice in queues.Notices(paths.out / "notices.jsonl").read().values())


def test_a_sent_back_item_is_told_again(paths: queues.Paths, real: None, mail: list[tuple[str, str, str]]) -> None:
    switch(paths, "code")
    run(paths, "sweep")
    queues.Moves(paths.moves).append(queues.Move("2026-12-07T12:00:00+08:00", "20261203000002", "review-code-doing", "code-todo", "x"))
    run(paths, "sweep")
    assert [subject for _, subject, _ in mail].count("000002 code: ready") == 2


def test_a_stage_with_notify_off_sends_nothing(paths: queues.Paths, real: None, mail: list[tuple[str, str, str]]) -> None:
    switch(paths, "design")
    run(paths, "sweep")
    assert mail == [] and not (paths.out / "notices.jsonl").exists()


def test_no_notice_for_a_held_item_a_closed_entrance_or_a_full_limit(paths: queues.Paths, real: None, mail: list[tuple[str, str, str]]) -> None:
    run(paths, "limits", "on")
    assert run(paths, "limit", "code", "1") == 0
    switch(paths, "code")
    run(paths, "sweep")
    assert mail == []
    assert run(paths, "entrance", "code", "ubermax") == 0 and run(paths, "limits", "off") == 0 and run(paths, "limit", "code", "none") == 0
    run(paths, "sweep")
    assert mail == []


def test_a_finish_that_frees_a_slot_sends_the_held_notice(paths: queues.Paths, real: None, mail: list[tuple[str, str, str]]) -> None:
    run(paths, "limits", "on")
    run(paths, "limit", "code", "1")
    switch(paths, "code")
    assert mail == []
    out = load(paths).finish("000001")
    assert [subject for _, subject, _ in mail] == ["000003 code: ready"] and "000003: told arch/coord-code (code)" in out


def test_a_failed_mail_leaves_the_move_done_and_the_notice_owed(paths: queues.Paths, real: None, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    sent: list[str] = []
    monkeypatch.setattr(queues, "send_mail", lambda address, subject, body, **kwargs: False)
    switch(paths, "code")
    assert "mail to arch/coord-code failed; the notice is still owed" in capsys.readouterr().out
    assert len(queues.Notices(paths.out / "notices.jsonl").owed()) == 2
    monkeypatch.setattr(queues, "send_mail", lambda address, subject, body, **kwargs: sent.append(subject) or True)
    run(paths, "sweep")
    run(paths, "sweep")
    assert sorted(sent) == ["000002 code: ready", "000003 code: ready"] and queues.Notices(paths.out / "notices.jsonl").owed() == []


def test_a_notice_for_an_item_that_is_gone_is_skipped(paths: queues.Paths, mail: list[tuple[str, str, str]]) -> None:
    notices = queues.Notices(paths.out / "notices.jsonl")
    notices.write(queues.Notice("20269999999999", "code-todo", "", None, "arch/coord-code"))
    assert load(paths).deliver() == [] and mail == []


def test_a_notice_another_process_sent_meanwhile_is_not_sent_again(paths: queues.Paths, mail: list[tuple[str, str, str]]) -> None:
    notices = queues.Notices(paths.out / "notices.jsonl")
    owed    = queues.Notice("20261203000002", "code-todo", "", None, "arch/coord-code")
    notices.write(owed)
    notices.write(queues.Notice("20261203000002", "code-todo", "", "2026-12-07T12:00:00+08:00", "arch/coord-code"))
    assert load(paths)._deliver(notices, owed) == "" and mail == []


def test_the_recipient_map_names_a_coordinator_for_every_stage_and_never_a_lead_or_felix() -> None:
    assert set(queues.RECIPIENTS) == set(queues.STAGES)
    for address in queues.RECIPIENTS.values():
        assert address.startswith("arch/") and not any(lead in address for lead in queues.LEADS) and "leadarch" not in address and "felix" not in address.lower()


def test_send_back_names_an_earlier_stage_for_each_stage_it_lists() -> None:
    assert all(queues.STAGES.index(back) < queues.STAGES.index(stage) for stage, back in queues.SEND_BACK.items())
    assert queues.SEND_BACK["review-test"] == "test" and queues.SEND_BACK["publish"] == "build-release"
    assert queues.REVIEWED["review-test"] == "test" and queues.REVIEWED["review-code"] == "code" and all(stage.startswith("review-") for stage in queues.REVIEWED)


def test_siblings_advanced_in_one_sweep_leave_the_parent_at_the_next_stage(paths: queues.Paths, real: None) -> None:
    write_item(paths.backlog, "20261203000080", "Parent", "job, code-doing")
    write_item(paths.backlog, "20261203000081", "First", "job, code-done, parent-000080")
    write_item(paths.backlog, "20261203000082", "Second", "job, code-done, parent-000080")
    switch(paths, "code", word="advance")
    assert "review-code-todo" in tags_of(paths, "000081") and "review-code-todo" in tags_of(paths, "000082")
    assert "review-code-todo" in tags_of(paths, "000080")


def test_an_owed_notice_that_is_out_of_date_is_voided_not_sent(paths: queues.Paths, real: None, mail: list[tuple[str, str, str]]) -> None:
    switch(paths, "code")
    mail.clear()
    notices = queues.Notices(paths.out / "notices.jsonl")
    notices.write(queues.Notice("20261203000001", "code-todo", "", None, "arch/coord-code"))
    notices.write(queues.Notice("20269999999999", "code-todo", "", None, "arch/coord-code"))
    assert load(paths).deliver() == [] and mail == [] and notices.owed() == []
    assert {notice.sent for notice in notices.read().values()} >= {queues.VOID}


def test_an_owed_notice_to_an_archived_engineer_is_voided_and_the_lead_eng_told(paths: queues.Paths, real: None, mail: list[tuple[str, str, str]]) -> None:
    pull_items(paths)
    notices = queues.Notices(paths.out / "notices.jsonl")
    notices.write(queues.Notice("20261203000002", "code-todo", "", None, "macs/engineer"))
    switch(paths, "code", word="pull")
    run(paths, "sweep")
    assert "macs/engineer" not in [address for address, _, _ in mail]
    assert ("arch/coord-macs", "000002 code: ready") in [(address, subject) for address, subject, _ in mail]
    assert notices.owed() == []


def test_a_heavy_item_tagged_doing_owes_no_ready_notice_whatever_its_claim_view(paths: queues.Paths, real: None, mail: list[tuple[str, str, str]], monkeypatch: pytest.MonkeyPatch) -> None:
    write_item(paths.backlog, "20261203000090", "Yielded", "job, build-test-doing")
    switch(paths, "build-test")
    assert not [subject for _, subject, _ in mail if "000090" in subject]


def test_send_mail_runs_fx_macromail_with_the_subject_and_body(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(queues, "MAIL_FAILURES", str(tmp_path / "mail-failures.log"))
    seen: dict[str, object] = {}

    def run_(command: list[str], **kwargs: object) -> object:
        seen.update(command=command, **kwargs)
        return type("Done", (), {"returncode": 0})()

    monkeypatch.setattr(queues.subprocess, "run", run_)
    assert queues.send_mail("arch/coord-code", "000002 code: ready", "body")
    assert seen["command"] == ["fx-macromail", "send", "--address", "arch/coord-code"] and seen["input"] == "---\nsubject: 000002 code: ready\n---\nbody\n"
    assert not (tmp_path / "mail-failures.log").exists()
    monkeypatch.setattr(queues.subprocess, "run", lambda *args, **kwargs: type("Done", (), {"returncode": 1, "stderr": "fx-microharness:\n not found", "stdout": ""})())
    assert not queues.send_mail("a", "s", "b")
    assert "to a (s): exit 1: fx-microharness: not found" in (tmp_path / "mail-failures.log").read_text(encoding="utf-8")

    def missing(*args: object, **kwargs: object) -> object:
        raise FileNotFoundError("no fx-macromail")

    monkeypatch.setattr(queues.subprocess, "run", missing)
    assert not queues.send_mail("a", "s", "b")
    assert "could not start fx-macromail: no fx-macromail" in (tmp_path / "mail-failures.log").read_text(encoding="utf-8")


def test_the_failure_log_follows_a_root_re_aimed_after_import(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    # stage-move runs a copy of this module and points ROOT at arch's docs only after importing it
    monkeypatch.setattr(queues, "MAIL_FAILURES", "mail-failures.log")
    monkeypatch.setattr(queues, "ROOT", tmp_path)
    (tmp_path / "queues").mkdir()
    monkeypatch.setattr(queues.subprocess, "run", lambda *args, **kwargs: type("Done", (), {"returncode": 1, "stderr": "no harness", "stdout": ""})())
    assert not queues.send_mail("a", "s", "b")
    assert "exit 1: no harness" in (tmp_path / "queues" / "mail-failures.log").read_text(encoding="utf-8")


def test_a_log_that_cannot_be_written_does_not_hide_the_failure(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(queues, "MAIL_FAILURES", str(tmp_path / "no-folder" / "mail-failures.log"))
    monkeypatch.setattr(queues.subprocess, "run", lambda *args, **kwargs: type("Done", (), {"returncode": 1, "stderr": "", "stdout": ""})())
    assert not queues.send_mail("a", "s", "b")


RACER = """
import sys, time
from pathlib import Path
sys.path.insert(0, sys.argv[1])
import _queues as queues
counter = Path(sys.argv[3])
with queues.Lock(Path(sys.argv[2])):
    value = int(counter.read_text())
    time.sleep(0.05)
    counter.write_text(str(value + 1))
"""


def test_processes_contending_for_the_lock_never_lose_a_write(tmp_path: Path) -> None:
    counter = tmp_path / "counter"
    counter.write_text("0")
    script  = tmp_path / "racer.py"
    script.write_text(RACER, encoding="utf-8")
    racers  = [queues.subprocess.Popen([sys.executable, str(script), str(Path(queues.__file__).parent), str(tmp_path / "queues.lock"), str(counter)]) for _ in range(6)]
    assert [racer.wait() for racer in racers] == [0] * 6
    assert counter.read_text() == "6"


def test_a_lock_held_too_long_is_a_clear_failure(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(queues, "LOCK_WAIT", 0.1)
    path = tmp_path / "queues.lock"
    with queues.Lock(path):
        with pytest.raises(queues.QueueError, match="another move holds"), queues.Lock(path):
            pass
    with queues.Lock(path):
        assert path in queues.HELD
    assert path not in queues.HELD


def test_a_failed_lock_is_logged_and_a_quick_one_is_not(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(queues, "LOCK_WAIT", 0.1)
    path = tmp_path / "queues.lock"
    with queues.Lock(path):
        assert not (tmp_path / queues.WAITS_FILE).exists()
        with pytest.raises(queues.QueueError), queues.Lock(path):
            pass
    assert re.search(r"failed 0\.\d\ds pid=\d+ queues.lock", (tmp_path / queues.WAITS_FILE).read_text(encoding="utf-8"))


def test_a_note_does_not_wait_for_the_queue_lock(paths: queues.Paths) -> None:
    with queues.Lock(paths.out / queues.LOCK_FILE):
        assert run(paths, "note", "000002", "while a move holds the lock") == 0
    assert "while a move holds the lock" in (paths.backlog / "20261203000002-slug.md").read_text(encoding="utf-8")


def test_an_item_edit_waits_for_another_edit(paths: queues.Paths) -> None:
    with backlog.item_lock(paths.backlog), pytest.raises(backlog.BacklogError, match="another edit holds"), backlog.item_lock(paths.backlog, wait=0.05):
        pass


def test_the_edit_lock_still_holds_when_an_item_file_is_replaced(paths: queues.Paths) -> None:
    item = paths.backlog / "20261203000002-slug.md"
    with backlog.item_lock(paths.backlog):
        temp = item.with_suffix(".tmp")
        temp.write_text(item.read_text(encoding="utf-8"), encoding="utf-8")
        os.replace(temp, item)
        with pytest.raises(backlog.BacklogError, match="another edit holds"), backlog.item_lock(paths.backlog, wait=0.05):
            pass


def test_an_edit_that_changes_nothing_starts_no_pbl_tools(paths: queues.Paths, monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[object] = []
    monkeypatch.setattr(backlog.subprocess, "run", lambda *args, **kwargs: calls.append(args))
    item = load(paths).items[0]
    backlog.change_tags(paths.backlog, item, add=item.tags[:1])
    backlog.set_with_pbl(paths.backlog, item, "status", item.status)
    backlog.set_with_pbl(paths.backlog, item, "priority", item.priority)
    assert calls == []


def test_a_change_the_fresh_read_already_holds_starts_no_pbl_tools(paths: queues.Paths, monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[object] = []
    monkeypatch.setattr(backlog.subprocess, "run", lambda *args, **kwargs: calls.append(args))
    stale = next(each for each in load(paths).items if each.id == "000002")
    text  = stale.path.read_text(encoding="utf-8")
    stale.path.write_text(text.replace("code-todo]", "code-todo, needs-human]"), encoding="utf-8")
    backlog.change_tags(paths.backlog, stale, add=[queues.NEEDS])
    assert calls == []


def add_tag_after_read(monkeypatch: pytest.MonkeyPatch, paths: queues.Paths, ident: str, *added: str) -> None:
    original = queues.Queues._find
    done: list[bool] = []

    def find(self: queues.Queues, name: str) -> backlog.Item:
        item = original(self, name)
        if not done:
            done.append(True)
            subprocess.run(["pbl-tools", "tags", "--backlog", str(paths.backlog), "--id", item.full_id, "--set", " ".join([*item.tags, *added])], check=True)
        return item

    monkeypatch.setattr(queues.Queues, "_find", find)


def test_needs_human_keeps_a_tag_added_after_its_read(paths: queues.Paths, real: None, monkeypatch: pytest.MonkeyPatch) -> None:
    add_tag_after_read(monkeypatch, paths, "000002", "by-hand")
    load(paths).needs_human("000002", False)
    assert {"by-hand", queues.NEEDS} <= set(tags_of(paths, "000002"))


def test_start_keeps_a_tag_added_and_judges_the_stage_after_its_read(paths: queues.Paths, real: None, monkeypatch: pytest.MonkeyPatch) -> None:
    add_tag_after_read(monkeypatch, paths, "000002", "review-code-todo", "by-hand")
    load(paths).start("000002")
    tags = tags_of(paths, "000002")
    assert "by-hand" in tags
    assert [tag for tag in tags if queues.stage_of([tag])] == ["code-doing"]
    assert next(each.status for each in load(paths).items if each.id == "000002") == "doing"


def test_a_tag_added_meanwhile_survives_a_queue_write(paths: queues.Paths, real: None) -> None:
    item = load(paths).items[0]
    subprocess.run(["pbl-tools", "tags", "--backlog", str(paths.backlog), "--id", item.full_id, "--set", " ".join([*item.tags, "by-hand"])], check=True)
    backlog.change_tags(paths.backlog, item, add=[queues.NEEDS])
    assert {"by-hand", queues.NEEDS} <= set(tags_of(paths, item.id))


def test_a_stage_change_judges_the_stage_on_a_fresh_read(paths: queues.Paths, real: None) -> None:
    item = next(each for each in load(paths).items if each.id == "000002")
    old  = next(tag for tag in item.tags if queues.stage_of([tag]))
    subprocess.run(["pbl-tools", "tags", "--backlog", str(paths.backlog), "--id", item.full_id, "--set", " ".join([*item.tags, "review-code-todo"])], check=True)
    backlog.change_tags(paths.backlog, item, add=["code-doing"], drop=lambda tag: bool(queues.stage_of([tag])))
    tags = tags_of(paths, item.id)
    assert "code-doing" in tags and old not in tags and "review-code-todo" not in tags


def test_a_status_write_is_judged_on_a_fresh_read(paths: queues.Paths, real: None) -> None:
    item  = load(paths).items[0]
    other = "doing" if item.status != "doing" else "todo"
    backlog.set_with_pbl(paths.backlog, item, "status", other)
    backlog.set_with_pbl(paths.backlog, item, "status", item.status)
    assert next(each.status for each in load(paths).items if each.id == item.id) == item.status


def test_tags_never_go_through_set_with_pbl(paths: queues.Paths) -> None:
    with pytest.raises(ValueError, match="change_tags"):
        backlog.set_with_pbl(paths.backlog, load(paths).items[0], "tags", "x")


def test_a_moved_item_file_is_reported(paths: queues.Paths) -> None:
    item = load(paths).items[0]
    item.path.rename(item.path.with_name("elsewhere.md"))
    with pytest.raises(backlog.BacklogError, match="item file moved"):
        backlog.change_tags(paths.backlog, item, add=["x"])


def test_a_notice_that_cannot_get_the_lock_leaves_the_move_standing_and_says_so(paths: queues.Paths, monkeypatch: pytest.MonkeyPatch) -> None:
    def refuse(self: queues.Queues, notices: queues.Notices, notice: queues.Notice) -> None:
        raise queues.QueueError("another move holds it")

    queue = load(paths)
    queues.Notices(paths.out / queues.NOTICES_FILE).write(queues.Notice("20261203000002", "code-todo", "t", None, "arch/coord-code"))
    monkeypatch.setattr(queues.Queues, "_void", refuse)
    assert "the move went through; the notice to arch/coord-code is still owed" in "\n".join(queue.deliver())


def pull_items(paths: queues.Paths) -> None:
    write_item(paths.backlog, "20261203000070", "Ours", "imp, arch, code-todo", priority="medium")
    write_item(paths.backlog, "20261203000071", "Ours held", "imp, arch, code-todo, pause", priority="top")
    write_item(paths.backlog, "20261203000072", "Several", "imp, arch, miha, code-todo", priority="immediate")
    write_item(paths.backlog, "20261203000073", "Ours to review", "imp, arch, review-code-todo")


def test_arch_has_no_lead_eng_so_its_pull_notices_go_to_coord_code(paths: queues.Paths, real: None, mail: list[tuple[str, str, str]]) -> None:
    pull_items(paths)
    switch(paths, "code", "review-code", word="pull")
    run(paths, "sweep")
    addresses = {address for address, _, _ in mail}
    assert "arch/lead-eng" not in addresses and "arch/coord-code" in addresses and "arch/coord-macs" in addresses and "macs/lead-eng" not in addresses


def test_a_move_into_a_pulled_stage_wakes_that_repos_lead_eng_once(paths: queues.Paths, real: None, mail: list[tuple[str, str, str]]) -> None:
    pull_items(paths)
    switch(paths, "code", "review-code", word="pull")
    run(paths, "sweep")
    assert sorted((address, subject) for address, subject, _ in mail) == [
        ("arch/coord-code", "000070 code: ready"), ("arch/coord-code", "000073 review-code: ready"),
        ("arch/coord-macs", "000002 code: ready"), ("miha/lead-eng", "000003 work waiting in code"),
    ]
    assert "claim it with stage-move --item next" in mail[0][2]


def test_an_item_of_several_repos_is_left_to_the_coordinator_and_gets_no_wake(paths: queues.Paths, real: None, mail: list[tuple[str, str, str]]) -> None:
    pull_items(paths)
    switch(paths, "code", word="pull")
    assert "000072 work waiting in code" not in [subject for _, subject, _ in mail]
    assert not any(subject.startswith("000072") for _, subject, _ in mail)
    switch(paths, "code")
    assert [(address, subject) for address, subject, _ in mail][-1] == ("arch/coord-code", "000072 code: ready")


def test_with_pull_off_no_wake_goes(paths: queues.Paths, real: None, mail: list[tuple[str, str, str]]) -> None:
    pull_items(paths)
    run(paths, "sweep")
    assert mail == []


def test_pull_is_for_code_review_code_and_review_test_only(paths: queues.Paths) -> None:
    with pytest.raises(queues.QueueError, match="pull is for code, review-code, review-test only, not build"):
        load(paths).set_switch("build-test", "pull", "on")
    assert not queues.Control().pull


def test_a_review_test_pool_member_claims_the_top_review_test_item_of_its_repo(paths: queues.Paths, real: None, mail: list[tuple[str, str, str]]) -> None:
    write_item(paths.backlog, "20261203000074", "Ours to test review", "imp, arch, review-test-todo", priority="medium")
    write_item(paths.backlog, "20261203000075", "Several to test review", "imp, arch, miha, review-test-todo", priority="immediate")
    with pytest.raises(queues.QueueError, match="pull is off for review-test"):
        load(paths).claim("arch/test-reviewer-1")
    switch(paths, "review-test", word="pull")
    assert load(paths).claim("arch/test-reviewer-1", "pool").startswith("000074: review-test-todo → review-test-doing")
    assert load(paths).claim("arch/test-reviewer-2") == "nothing to claim"
    with pytest.raises(queues.QueueError, match="can't claim"):
        load(paths).claim("arch/test-reviewer")


def test_a_lead_free_at_two_stages_takes_the_later_one_and_every_queue_sorts_by_priority_then_age(paths: queues.Paths, real: None, mail: list[tuple[str, str, str]]) -> None:
    write_item(paths.backlog, "20261203000081", "Early code", "imp, arch, code-todo", priority="high")
    write_item(paths.backlog, "20261203000082", "Late review", "imp, arch, review-code-todo", priority="medium")
    write_item(paths.backlog, "20261203000083", "Newer code", "imp, arch, code-todo", priority="high")
    write_item(paths.backlog, "20261203000084", "Urgent code", "imp, arch, code-todo", priority="immediate")
    switch(paths, "code", word="pull")
    switch(paths, "review-code", word="pull")
    assert [item.id for item in load(paths).members("code", "todo") if item.id in {"000081", "000083", "000084"}] == ["000084", "000081", "000083"]
    assert load(paths).claim("arch/lead-eng").startswith("000082: review-code-todo")
    assert load(paths).claim("arch/lead-eng").startswith("000084: code-todo")


def test_a_claim_takes_only_what_the_stage_may_start_in_the_boards_order(paths: queues.Paths, real: None) -> None:
    write_item(paths.backlog, "20261203000091", "Busy", "imp, arch, code-doing", priority="medium")
    write_item(paths.backlog, "20261203000092", "Other repo first", "imp, miha, code-todo", priority="immediate")
    write_item(paths.backlog, "20261203000093", "Own repo behind", "imp, arch, code-todo", priority="medium")
    switch(paths, "code", word="pull")
    ahead = [item.id for item in load(paths).ready("code")].index("000093")
    busy  = load(paths).doing("code")
    run(paths, "limits", "on")
    run(paths, "limit", "code", str(busy + ahead))  # room for every item ahead of ours, none for ours
    assert load(paths).claim("arch/lead-eng") == "nothing to claim"
    run(paths, "limit", "code", "1")
    assert load(paths).claim("arch/lead-eng") == "nothing to claim"
    run(paths, "limit", "code", str(busy + 1 + ahead))
    assert load(paths).claim("arch/lead-eng").startswith("000093: code-todo → code-doing")


def test_a_review_is_never_given_to_the_agent_that_did_the_stage_before(paths: queues.Paths, real: None, monkeypatch: pytest.MonkeyPatch) -> None:
    write_item(paths.backlog, "20261203000080", "Tested by member 1", "imp, arch, test-doing", priority="medium")
    monkeypatch.setenv("MICA_AGENT", "2026-12-14-010000+0800-test-reviewer-1")
    load(paths).finish("000080")
    write_item(paths.backlog, "20261203000080", "Tested by member 1", "imp, arch, review-test-todo", priority="medium")
    switch(paths, "review-test", word="pull")
    assert load(paths).claim("arch/test-reviewer-1") == "nothing to claim"
    with pytest.raises(queues.QueueError, match="may not review it"):
        load(paths).start("000080")
    monkeypatch.setenv("MICA_AGENT", "2026-12-14-010000+0800-test-reviewer-2")
    assert load(paths).claim("arch/test-reviewer-2").startswith("000080: review-test-todo → review-test-doing")


def logged(paths: queues.Paths, item: str, source: str, target: str, who: str) -> None:
    load(paths).moves.append(queues.Move("2026-12-14T01:00:00+08:00", item, source, target, f"2026-12-14-010000+0800-{who}"))


def test_per_item_engineer_may_not_review_code_but_its_reviewer_may(paths: queues.Paths, real: None, monkeypatch: pytest.MonkeyPatch) -> None:
    write_item(paths.backlog, "20261203000081", "Coded", "imp, arch, review-code-todo", priority="medium")
    logged(paths, "20261203000081", "code-todo", "code-doing", "bli-000081-engineer")
    monkeypatch.setenv("MICA_AGENT", "2026-12-14-010000+0800-bli-000081-engineer")
    with pytest.raises(queues.QueueError, match="may not review it"):
        load(paths).start("000081")
    monkeypatch.setenv("MICA_AGENT", "2026-12-14-010000+0800-bli-000081-code-reviewer")
    assert load(paths).start("000081").startswith("000081: review-code-todo → review-code-doing")


def test_a_reviewer_that_sent_back_may_review_again_and_a_second_engineer_is_a_doer_too(paths: queues.Paths, real: None, monkeypatch: pytest.MonkeyPatch) -> None:
    write_item(paths.backlog, "20261203000082", "Redone", "imp, arch, review-code-todo", priority="medium")
    logged(paths, "20261203000082", "code-todo", "code-doing", "eng-1")
    logged(paths, "20261203000082", "review-code-doing", "code-todo", "rev-1")
    logged(paths, "20261203000082", "code-todo", "code-doing", "eng-2")
    monkeypatch.setenv("MICA_AGENT", "2026-12-14-010000+0800-rev-1")
    assert load(paths).start("000082").startswith("000082: review-code-todo → review-code-doing")
    assert load(paths).doers(next(each for each in load(paths).items if each.id == "000082"), "review-code") == {"eng-1", "eng-2"}


def test_review_test_checks_the_tester_not_the_build_engineer_125911(paths: queues.Paths, real: None) -> None:
    write_item(paths.backlog, "20261203000095", "Tested", "imp, arch, review-test-todo", priority="medium")
    logged(paths, "20261203000095", "test-todo", "test-doing", "tester-1")
    logged(paths, "20261203000095", "build-test-todo", "build-test-doing", "builder-1")
    item = next(each for each in load(paths).items if each.id == "000095")
    assert load(paths).doers(item, "review-test") == {"tester-1"}


def test_a_sent_back_item_can_be_reviewed_again_by_its_reviewer_and_started_by_hand_175833(paths: queues.Paths, real: None, monkeypatch: pytest.MonkeyPatch) -> None:
    write_item(paths.backlog, "20261203000090", "Resent", "imp, arch, review-code-todo", priority="medium")
    stamp = "2026-12-14-010000+0800-"
    moves = [("code-todo", "code-doing", "coord", queues.BY_SWEEP), ("code-doing", "review-code-todo", "coord", queues.BY_MOVE),
             ("review-code-todo", "review-code-doing", "rev-1", queues.BY_FILL), ("review-code-doing", "code-todo", "rev-1", queues.BY_STAGE_MOVE),
             ("code-todo", "code-doing", "eng-1", queues.BY_STAGE_MOVE), ("code-doing", "code-done", "rev-1", queues.BY_STAGE_MOVE),
             ("code-done", "review-code-todo", "coord", queues.BY_MOVE)]
    for source, target, who, by in moves:
        load(paths).moves.append(queues.Move("2026-12-14T01:00:00+08:00", "20261203000090", source, target, stamp + who, by))
    item = next(each for each in load(paths).items if each.id == "000090")
    assert load(paths).doers(item, "review-code") == {"eng-1"}
    monkeypatch.setenv("MICA_AGENT", stamp + "coord")
    assert load(paths).start("000090").startswith("000090: review-code-todo → review-code-doing")


def test_the_coder_may_start_the_build_that_follows_its_code(paths: queues.Paths, real: None, monkeypatch: pytest.MonkeyPatch) -> None:
    write_item(paths.backlog, "20261203000084", "Built", "imp, arch, build-test-todo", priority="medium")
    logged(paths, "20261203000084", "code-todo", "code-doing", "bli-000084-engineer")
    monkeypatch.setenv("MICA_AGENT", "2026-12-14-010000+0800-bli-000084-engineer")
    paths.builds.write_text(json.dumps({"claims": [{"item": "000084", "state": "held"}]}), encoding="utf-8")
    assert load(paths).start("000084").startswith("000084: build-test-todo → build-test-doing")


def test_lead_eng_may_not_claim_the_code_review_of_what_it_coded(paths: queues.Paths, real: None) -> None:
    write_item(paths.backlog, "20261203000085", "Lead coded", "imp, arch, review-code-todo", priority="medium")
    logged(paths, "20261203000085", "code-todo", "code-doing", "lead-eng")
    switch(paths, "review-code", word="pull")
    assert load(paths).claim("arch/lead-eng") == "nothing to claim"


def test_an_unstamped_caller_is_not_checked(paths: queues.Paths, real: None, monkeypatch: pytest.MonkeyPatch) -> None:
    write_item(paths.backlog, "20261203000086", "Unnamed", "imp, arch, review-code-todo", priority="medium")
    logged(paths, "20261203000086", "code-todo", "code-doing", "eng-1")
    monkeypatch.setenv("MICA_AGENT", "eng-1")
    assert load(paths).start("000086").startswith("000086: review-code-todo → review-code-doing")


def test_force_lets_the_doer_start_the_review(paths: queues.Paths, real: None, monkeypatch: pytest.MonkeyPatch) -> None:
    write_item(paths.backlog, "20261203000083", "Forced", "imp, arch, review-code-todo", priority="medium")
    logged(paths, "20261203000083", "code-todo", "code-doing", "eng-1")
    monkeypatch.setenv("MICA_AGENT", "2026-12-14-010000+0800-eng-1")
    assert "review-code-doing" in load(paths).move("000083", "review-code-doing", "why", force=True)
    assert load(paths).moves.of("20261203000083")[-1].by == queues.BY_FORCE


def test_a_review_test_notice_goes_to_the_coordinator_never_to_a_repos_lead_eng(paths: queues.Paths, real: None, mail: list[tuple[str, str, str]]) -> None:
    write_item(paths.backlog, "20261203000076", "Misk to test review", "imp, misk, review-test-todo")
    write_item(paths.backlog, "20261203000077", "Arch to test review", "imp, arch, review-test-todo")
    switch(paths, "review-test", word="pull")
    switch(paths, "review-test")
    run(paths, "sweep")
    assert {address for address, _, _ in mail} == {"arch/coord-code"}


def test_a_pool_member_claim_honours_the_limit_of_review_test(paths: queues.Paths, real: None, mail: list[tuple[str, str, str]]) -> None:
    write_item(paths.backlog, "20261203000078", "Being reviewed", "imp, arch, review-test-doing")
    write_item(paths.backlog, "20261203000079", "Waiting", "imp, arch, review-test-todo")
    run(paths, "limits", "on")
    run(paths, "limit", "review-test", "1")
    switch(paths, "review-test", word="pull")
    assert load(paths).claim("arch/test-reviewer-1") == "nothing to claim"


def test_a_claim_takes_the_top_item_of_the_callers_repo_and_skips_held_and_several_repo_items(paths: queues.Paths, real: None, mail: list[tuple[str, str, str]]) -> None:
    pull_items(paths)
    switch(paths, "code", word="pull")
    out = load(paths).claim("arch/lead-eng", "taking it")
    assert out.startswith("000070: code-todo → code-doing\n000070: noted;") and "code-doing" in tags_of(paths, "000070")
    assert "claimed by arch/lead-eng: taking it" in "\n".join(next(item.plan for item in load(paths).items if item.id == "000070"))
    assert load(paths).claim("arch/lead-eng") == "nothing to claim"
    assert load(paths).claim("miha/lead-eng").startswith("000003: code-todo → code-doing")
    assert [move.by for move in queues.Moves(paths.moves).read()] == ["stage-move", "stage-move"]


def test_a_claim_refuses_a_wrong_role_a_wrong_code_and_pull_off(paths: queues.Paths, real: None, mail: list[tuple[str, str, str]]) -> None:
    pull_items(paths)
    with pytest.raises(queues.QueueError, match="pull is off for review-code"):
        load(paths).claim("arch/lead-eng")
    switch(paths, "code", word="pull")
    for address in ("arch/designer", "arch/reviewer-2", "arch/engineer", "arch/engineer-2", "arch/reviewer", "nowhere/lead-eng", "arch"):
        with pytest.raises(queues.QueueError, match="can't claim"):
            load(paths).claim(address)
    assert load(paths).claim("arch/bli-000070-engineer").startswith("000070: code-todo → code-doing")
    with pytest.raises(queues.QueueError, match="pull is off for review-code"):
        load(paths).claim("arch/bli-000073-code-reviewer")


def test_lead_eng_claims_from_review_code_when_code_is_empty(paths: queues.Paths, real: None, mail: list[tuple[str, str, str]]) -> None:
    pull_items(paths)
    switch(paths, "review-code", word="pull")
    assert load(paths).claim("arch/lead-eng").startswith("000073: review-code-todo → review-code-doing")


def test_a_claim_honours_the_limit(paths: queues.Paths, real: None, mail: list[tuple[str, str, str]]) -> None:
    pull_items(paths)
    run(paths, "limits", "on")
    run(paths, "limit", "code", "1")
    switch(paths, "code", word="pull")
    assert load(paths).claim("arch/lead-eng") == "nothing to claim"


def test_a_claim_works_from_the_command_line(paths: queues.Paths, real: None, mail: list[tuple[str, str, str]], capsys: pytest.CaptureFixture[str]) -> None:
    pull_items(paths)
    switch(paths, "code", word="pull")
    assert run(paths, "claim", "arch/lead-eng", "--note", "x") == 0 and run(paths, "claim", "arch/lead-eng") == 0
    out = capsys.readouterr().out
    assert "000070: code-todo → code-doing" in out and "nothing to claim" in out


# 093539: push is the human's nudge, run by Flow Lead in place of a relayed mail

def test_push_tells_the_owner_again_naming_felix_and_leaves_the_order_alone(paths: queues.Paths, real: None, mail: list[tuple[str, str, str]], capsys: pytest.CaptureFixture[str]) -> None:
    write_item(paths.backlog, "20261203000050", "Late", "job, arch, code-todo", priority="high")
    switch(paths, "code")
    run(paths, "sweep")
    mail.clear()
    assert run(paths, "push", "000050", "--note", "the human wants it today") == 0
    assert "000050: pushed at code-todo" in capsys.readouterr().out
    assert [(address, subject) for address, subject, _ in mail] == [("arch/coord-code", "000050 code: ready (the human pushed it)")]
    assert "the human pushed it" in mail[0][2]
    assert [line.split()[0] for line in load(paths).next("code").splitlines()] == ["000003", "000002", "000050"]
    assert "pushed" not in tags_of(paths, "000050") and "(pushed)" not in load(paths).show("code")
    assert "pushed: the human wants it today" in next(item for item in load(paths).items if item.id == "000050").path.read_text(encoding="utf-8")
    assert [(move.source, move.target) for move in queues.Moves(paths.moves).read() if move.by == queues.BY_PUSH] == [("code-todo", "code-todo")]


def test_a_push_sets_no_tag_and_an_old_pushed_tag_goes_on_the_next_move(paths: queues.Paths, real: None, mail: list[tuple[str, str, str]]) -> None:
    assert load(paths).push("000002").startswith("000002: pushed at code-todo")
    assert "pushed" not in tags_of(paths, "000002")
    write_item(paths.backlog, "20261203000085", "Old mark", "imp, arch, code-doing, pushed")
    load(paths).finish("000085")
    assert "pushed" not in tags_of(paths, "000085")
    assert load(paths).push("000001").startswith("000001: pushed at code-doing")
    assert "pushed" not in tags_of(paths, "000001")


def test_push_says_why_an_item_cannot_start_yet(paths: queues.Paths, real: None, mail: list[tuple[str, str, str]]) -> None:
    assert run(paths, "entrance", "code", "ubermax") == 0
    assert "it can't start yet: the code queue is closed" in load(paths).push("000002")


def test_push_refuses_an_item_at_no_stage_closed_or_held(paths: queues.Paths, real: None) -> None:
    for ident, why in (("000008", "at no stage"), ("000007", "at no stage"), ("000004", "held")):
        with pytest.raises(queues.QueueError, match=why):
            load(paths).push(ident)


def test_a_push_is_not_an_arrival_for_waits_or_the_idle_count(paths: queues.Paths) -> None:
    log_moves(paths, ("10:00:00", "20261203000002", "design-done", "code-todo"), ("11:00:00", "20261203000002", "code-todo", "code-todo"))
    assert load(paths).idle(datetime.fromisoformat("2026-12-07T12:00:00+08:00"))[1] == 120
    log_moves(paths, ("12:00:00", "20261203000002", "code-todo", "code-doing"))
    assert queues.Moves(paths.moves).waits()["code"] == [7200.0]


def test_an_item_tagged_all_is_no_single_repo_and_goes_to_the_coordinator_not_all_engineer(paths: queues.Paths, real: None, mail: list[tuple[str, str, str]]) -> None:
    write_item(paths.backlog, "20261203000074", "Every repo", "imp, all, code-todo")
    switch(paths, "code", word="pull")
    assert not any(address.startswith("all/") for address, _, _ in mail)
    switch(paths, "code")
    assert ("arch/coord-code", "000074 code: ready") in [(address, subject) for address, subject, _ in mail]


def flag_move(paths: queues.Paths, item: str, who: str, by: str = "stage-move") -> None:
    queues.Moves(paths.moves).append(queues.Move("2026-12-09T10:00:00+11:00", item, "code-todo", "code-doing", who, by))


def flags(mail: list[tuple[str, str, str]]) -> list[tuple[str, str, str]]:
    return [each for each in mail if "has no bli- name" in each[1]]


def test_the_stalls_loop_flags_a_numbered_role_agent_once(paths: queues.Paths, real: None, mail: list[tuple[str, str, str]]) -> None:
    flag_move(paths, "20261203000001", "2026-12-09-100000+1100-engineer-7")
    assert run(paths, "stalls") == 0
    assert [(each[0], each[1]) for each in flags(mail)] == [("arch/coord-code", "000001 agent engineer-7 has no bli- name")]
    assert run(paths, "stalls") == 0
    assert len(flags(mail)) == 1


def test_the_stalls_loop_does_not_flag_bli_standing_or_other_names(paths: queues.Paths, real: None, mail: list[tuple[str, str, str]]) -> None:
    for who in ("2026-12-09-100000+1100-bli-094735-engineer", "2026-12-09-100000+1100-engineer", "2026-12-09-100000+1100-coord-code", "2026-12-09-100000+1100-bli-1-engineer-7"):
        flag_move(paths, "20261203000001", who)
    flag_move(paths, "20261203000001", "2026-12-09-100000+1100-engineer-8", by="move")
    flag_move(paths, "20261203000007", "2026-12-09-100000+1100-engineer-9")
    assert run(paths, "stalls") == 0
    assert flags(mail) == []


def test_the_sweep_sends_no_mail_and_draws_nothing(paths: queues.Paths, real: None, mail: list[tuple[str, str, str]], monkeypatch: pytest.MonkeyPatch) -> None:
    flag_move(paths, "20261203000001", "2026-12-09-100000+1100-engineer-7")
    drawn: list[int] = []
    monkeypatch.setattr(queues.Queues, "draw", lambda self, heat: drawn.append(1) or "")
    assert run(paths, "sweep") == 0
    assert flags(mail) == [] and drawn == []
    assert not (paths.out / queues.FLAGS_FILE).exists()


def test_a_failed_flag_mail_is_tried_again(paths: queues.Paths, real: None, monkeypatch: pytest.MonkeyPatch) -> None:
    flag_move(paths, "20261203000001", "2026-12-09-100000+1100-engineer-7")
    monkeypatch.setattr(queues, "send_mail", lambda address, subject, body, low=False, **kwargs: False)
    run(paths, "stalls")
    assert not (paths.out / queues.FLAGS_FILE).exists()
    sent: list[str] = []
    monkeypatch.setattr(queues, "send_mail", lambda address, subject, body, low=False, **kwargs: sent.append(subject) or True)
    run(paths, "stalls")
    assert "000001 agent engineer-7 has no bli- name" in sent


def test_new_files_an_item_through_pbl_tools_and_prints_its_path(paths: queues.Paths, fake: Path, capsys: pytest.CaptureFixture[str]) -> None:
    capsys.readouterr()
    assert run(paths, "new", "--title", "Fresh", "--priority", "high", "--tags", "imp arch") == 0
    printed = capsys.readouterr().out.splitlines()[0]
    assert Path(printed).exists() and Path(printed).parent == paths.backlog
    [line] = fake.read_text(encoding="utf-8").splitlines()
    assert "--title Fresh --slug - --priority high --tags imp arch" in line
    capsys.readouterr()
    assert run(paths, "new", "--title", "Bare") == 0
    last = fake.read_text(encoding="utf-8").splitlines()[-1]
    assert "--priority" not in last and "--tags" not in last


def test_a_stage_is_active_unless_switched_off_and_the_switch_is_kept(paths: queues.Paths) -> None:
    assert queues.Control().active and load(paths).controls.queues["code"].active
    assert run(paths, "active", "code", "off") == 0
    control = load(paths).controls.queues["code"]
    assert not control.active and "active = false" in control.to_toml("code")
    assert run(paths, "active", "code", "on") == 0 and load(paths).controls.queues["code"].active


def test_the_last_stage_cannot_be_switched_off(paths: queues.Paths) -> None:
    with pytest.raises(queues.QueueError, match="switch-over"):
        load(paths).set_switch("switch-over", "active", "off")
    assert load(paths).set_switch("switch-over", "active", "on") == "switch-over · active on"


def plan_text(paths: queues.Paths, ident: str) -> str:
    return next(paths.backlog.glob(f"2026*{ident}-*.md")).read_text(encoding="utf-8")


def switched_off(paths: queues.Paths, *stages: str) -> None:
    for stage in stages:
        assert run(paths, "active", stage, "off") == 0


def test_a_move_ahead_into_an_off_stage_lands_in_the_next_stage_that_is_on_and_says_what_it_passed(paths: queues.Paths, real: None) -> None:
    write_item(paths.backlog, "20261203000030", "Built", "imp, review-code-done")
    switched_off(paths, "build-test", "test")
    assert load(paths).move("000030", "build-test-todo").splitlines()[0] == "000030: review-code-done → review-test-todo"
    assert "review-test-todo" in tags_of(paths, "000030")
    assert "passed through build-test, test (off)" in plan_text(paths, "000030")


def test_finishing_in_a_stage_switched_off_passes_the_item_on(paths: queues.Paths, real: None) -> None:
    switched_off(paths, "code")
    assert load(paths).finish("000001").splitlines()[0] == "000001: code-doing → review-code-todo"
    assert "passed through code (off)" in plan_text(paths, "000001")


def test_nothing_starts_or_is_reached_at_an_off_stage(paths: queues.Paths, real: None) -> None:
    switched_off(paths, "code")
    with pytest.raises(queues.QueueError, match="code is off: switch it on with queue-controls first"):
        load(paths).move("000006", "code-doing")
    with pytest.raises(queues.QueueError, match="code is off"):
        load(paths).move("000006", "code-done")


def test_a_send_back_walks_past_an_off_stage_and_is_refused_where_nothing_is_further_back(paths: queues.Paths, real: None) -> None:
    write_item(paths.backlog, "20261203000030", "Reviewing", "imp, review-test-doing")
    switched_off(paths, "test")
    assert load(paths).send_back("000030").splitlines()[0] == "000030: review-test-doing → code-todo"
    assert "passed through test (off)" in plan_text(paths, "000030")
    write_item(paths.backlog, "20261203000031", "Second", "imp, review-code-doing")
    switched_off(paths, "code")
    with pytest.raises(queues.QueueError, match="code is off and has nothing further back"):
        load(paths).send_back("000031")
    assert "review-code-doing" in tags_of(paths, "000031")


def test_human_review_reads_as_off_with_no_controls_file_or_a_dropped_section_031430(paths: queues.Paths) -> None:
    paths.controls.unlink()
    assert not load(paths).controls.queues["human-review"].active
    paths.controls.write_text('[code]\nopen-for = "none"\n', encoding="utf-8")
    assert not load(paths).controls.queues["human-review"].active


def test_an_item_past_review_test_skips_human_review_while_it_is_off_and_stops_there_when_on_031430(paths: queues.Paths, real: None) -> None:
    write_item(paths.backlog, "20261203000030", "Tested", "imp, review-test-done")
    assert load(paths).move("000030", "human-review-todo").splitlines()[0] == "000030: review-test-done → regression-todo"
    assert "passed through human-review (off)" in plan_text(paths, "000030")
    switched_on(paths, "human-review")
    write_item(paths.backlog, "20261203000031", "Tested too", "imp, review-test-done")
    assert load(paths).move("000031", "human-review-todo").splitlines()[0] == "000031: review-test-done → human-review-todo"
    assert "human-review-todo" in tags_of(paths, "000031")


def test_switching_human_review_off_passes_on_an_item_resting_in_its_todo_031430(paths: queues.Paths, real: None) -> None:
    switched_on(paths, "human-review")
    write_item(paths.backlog, "20261203000030", "Waiting", "imp, human-review-todo")
    switched_off(paths, "human-review")
    assert "regression-todo" in tags_of(paths, "000030")


def test_every_stage_has_a_coordinator_to_notify_031430() -> None:
    assert set(queues.STAGES) <= set(queues.RECIPIENTS) and queues.RECIPIENTS["human-review"] == "arch/coord-code"


def switched_on(paths: queues.Paths, *stages: str) -> None:
    for stage in stages:
        assert run(paths, "active", stage, "on") == 0


def test_a_move_back_to_an_off_stage_follows_the_send_back_walk(paths: queues.Paths, real: None) -> None:
    write_item(paths.backlog, "20261203000030", "Late", "imp, review-test-todo")
    switched_off(paths, "test")
    assert load(paths).move("000030", "test-todo").splitlines()[0] == "000030: review-test-todo → code-todo"


def test_turning_a_stage_off_passes_on_its_todo_and_done_items_and_leaves_its_doing(paths: queues.Paths, real: None, capsys: pytest.CaptureFixture[str]) -> None:
    write_item(paths.backlog, "20261203000030", "Finished", "imp, code-done")
    capsys.readouterr()
    switched_off(paths, "code")
    out = capsys.readouterr().out
    assert "000002: code-todo → review-code-todo" in out and "000003: code-todo → review-code-todo" in out and "000030: code-done → review-code-todo" in out
    assert "code-doing" in tags_of(paths, "000001") and "review-code-todo" in tags_of(paths, "000002")


def test_advance_lands_in_the_next_stage_that_is_on(paths: queues.Paths, real: None) -> None:
    switch(paths, "code", word="advance")
    switched_off(paths, "review-code")
    assert load(paths).finish("000001").splitlines()[:2] == ["000001: code-doing → code-done", "000001: code-done → build-test-todo"]


def test_a_small_item_passes_from_test_over_an_off_stage_to_the_next_one_that_is_on(paths: queues.Paths, real: None) -> None:
    write_item(paths.backlog, "20261203000030", "Small", "imp, small, test-done")
    small = next(item for item in load(paths).items if item.id == "000030")
    assert queues.following(small, "test") == "regression"
    assert queues.column_breach(small) == (queues.FREE_DONE, "regression-todo")
    assert queues.column_breach(small, off=frozenset({"regression", "build-release"})) == (queues.FREE_DONE, "publish-todo")


def test_a_held_item_goes_back_only_to_a_stage_it_does_not_skip(paths: queues.Paths, real: None) -> None:
    write_item(paths.backlog, "20261203000040", "Plain", "imp, code-todo, needs-human")
    write_item(paths.backlog, "20261203000041", "Crossing", "imp, crossing, code-doing, pause")
    write_item(paths.backlog, "20261203000042", "Small", "imp, small, regression-todo, needs-human")
    items = {item.id: item for item in load(paths).items}
    assert queues.preceding(items["000040"], "code") == "review-design"
    assert queues.preceding(items["000041"], "code") == "review-arch"
    assert queues.preceding(items["000042"], "regression") == "test"
    assert queues.column_breach(items["000040"]) == (queues.HELD_TODO, "review-design-done")
    assert queues.column_breach(items["000041"]) == (queues.HELD_DOING, "code-todo")
    assert queues.column_breach(items["000042"]) == (queues.HELD_TODO, "test-done")


def test_an_item_sent_back_from_architecture_review_lands_at_design_todo(paths: queues.Paths, real: None) -> None:
    write_item(paths.backlog, "20261203000043", "Crossing", "imp, crossing, review-arch-doing")
    assert load(paths).send_back("000043").splitlines()[0] == "000043: review-arch-doing → design-todo"
    assert "design-todo" in tags_of(paths, "000043")


def test_a_fact_whose_target_stage_is_off_is_skipped(paths: queues.Paths, real: None) -> None:
    switched_off(paths, "review-code")
    assert load(paths).apply_facts([("000001", "code-doing", "review-code-todo", "merged")]) == ""
    assert "code-doing" in tags_of(paths, "000001")


def test_an_off_stage_starts_nothing_and_shows_off(paths: queues.Paths, real: None) -> None:
    switch(paths, "code", word="pull")
    write_item(paths.backlog, "20261203000070", "Ours", "imp, arch, code-doing", priority="medium")
    switched_off(paths, "code")
    write_item(paths.backlog, "20261203000071", "Stale", "imp, arch, code-todo", priority="medium")
    loaded = load(paths)
    assert loaded.next("code") == "code is off: nothing starts here"
    assert loaded.may_start(next(item for item in loaded.items if item.id == "000071"), "code") == "code is off: nothing starts here"
    with pytest.raises(queues.QueueError, match="code is off: nothing starts here"):
        loaded.claim("arch/lead-eng")
    assert loaded.head("code").endswith(" · off")
    assert not loaded.head("review-code").endswith(" · off")
    assert "· off" in loaded.show("code").splitlines()[0]


def test_the_sweep_passes_on_what_it_finds_in_an_off_stage_and_leaves_a_held_item(paths: queues.Paths, real: None) -> None:
    switched_off(paths, "code")
    write_item(paths.backlog, "20261203000071", "Stale", "imp, code-todo")
    write_item(paths.backlog, "20261203000072", "Done", "imp, code-done")
    write_item(paths.backlog, "20261203000073", "Held", "imp, code-done, needs-human")
    lines = load(paths).pass_over_off().splitlines()
    assert lines[0] == "000071: code-todo → review-code-todo" and "000072: code-done → review-code-todo" in lines
    assert "review-code-todo" in tags_of(paths, "000071") and "code-done" in tags_of(paths, "000073")
    assert load(paths).pass_over_off() == ""


def test_an_off_stage_is_dimmed_on_the_chart_and_marked_on_the_board_and_the_snapshot_keeps_it(paths: queues.Paths, real: None) -> None:
    switched_off(paths, "build-test")
    snap = queues.Snapshot.from_queues(load(paths), "now")
    assert [stage.name for stage in snap.stages if not stage.active] == ["build-test", "human-review"]
    assert [stage.name for stage in queues.Snapshot.from_json(json.loads(json.dumps(snap.to_json()))).stages if not stage.active] == ["build-test", "human-review"]
    old = snap.to_json()
    for stage in old["stages"]:  # type: ignore[union-attr]
        del stage["active"]
    assert all(stage.active for stage in queues.Snapshot.from_json(old).stages)
    html = queues.Board.from_snapshot(snap).to_html()
    assert '<p class="note">off · ' in html and html.count('<p class="note">off · ') == 2
    svg = queues.Chart.from_snapshot(snap).panel()
    assert 'class="label off">build<' in svg and 'class="label off">test<' in svg and 'class="entrance off">off<' in svg and svg.count('class="label off"') == 4


def test_an_active_column_draws_as_before(paths: queues.Paths) -> None:
    svg = queues.Chart("now", (queues.Column("code", (Counter(low=1), Counter(), Counter()), None),)).to_svg()
    assert ' off"' not in svg and "opacity" not in svg.replace("fill-opacity", "")


def test_advance_from_a_review_stage_goes_on_to_the_next_stage(paths: queues.Paths) -> None:
    gate = next(item for item in load(paths).items if item.id == "000001")
    assert queues.Queues._next_stage(gate, "review-design") == "code"
    assert queues.Queues._next_stage(gate, "design") == "review-design"


def test_a_parent_with_unfiled_repos_stays_at_its_stage_when_a_child_finishes(paths: queues.Paths, fake: Path) -> None:
    write_item(paths.backlog, "20261203000020", "Parent", "enh, scki, macs, isos, code-doing")
    write_item(paths.backlog, "20261203000021", "Kid", "enh, scki, parent-000020, code-doing")
    out = load(paths).move("000021", "switch-over-done", "012720: a hand move past install needs force", True)
    assert "000020" not in out
    assert "20261203000020 --set" not in calls(fake)


def test_a_gap_for_arch_names_it_and_keeps_the_parent_at_its_stage(paths: queues.Paths) -> None:
    write_item(paths.backlog, "20261203000020", "Parent", "enh, arch, macs, code-doing")
    write_item(paths.backlog, "20261203000021", "Kid", "enh, macs, parent-000020, test-todo")
    board  = load(paths)
    parent = board.parent_of(board.items[-1])
    assert board.unfiled_repos(parent) == ["arch"] and board.least_advanced(parent) == ("code", "doing")


def test_a_parent_with_an_arch_child_follows_its_children_and_closes_with_the_last(paths: queues.Paths) -> None:
    write_item(paths.backlog, "20261203000020", "Parent", "enh, arch, macs, code-doing")
    write_item(paths.backlog, "20261203000021", "Arch kid", "enh, arch, parent-000020, test-todo")
    write_item(paths.backlog, "20261203000022", "Macs kid", "enh, macs, parent-000020, switch-over-done", status="done")
    board  = load(paths)
    parent = board.parent_of(board.items[-1])
    assert board.unfiled_repos(parent) == [] and board.least_advanced(parent) == ("test", "todo")
    write_item(paths.backlog, "20261203000021", "Arch kid", "enh, arch, parent-000020, switch-over-done")
    assert "000020" in load(paths).close("000021")


def test_a_closed_child_still_counts_as_filed(paths: queues.Paths) -> None:
    write_item(paths.backlog, "20261203000020", "Parent", "enh, scki, macs, code-doing")
    write_item(paths.backlog, "20261203000021", "Kid A", "enh, scki, parent-000020, switch-over-done", status="done")
    write_item(paths.backlog, "20261203000022", "Kid B", "enh, macs, parent-000020, test-todo")
    board = load(paths)
    assert board.least_advanced(board.parent_of(board.items[-1])) == ("test", "todo")


def test_the_last_child_closing_leaves_a_parent_with_unfiled_repos_open(paths: queues.Paths) -> None:
    write_item(paths.backlog, "20261203000020", "Parent", "enh, scki, macs, code-doing")
    write_item(paths.backlog, "20261203000021", "Kid", "enh, scki, parent-000020, switch-over-done")
    assert "000020" not in load(paths).close("000021")


def test_a_parent_tagged_all_has_no_unfiled_repo_and_follows_its_child(paths: queues.Paths) -> None:
    write_item(paths.backlog, "20261203000020", "Parent", "enh, all, code-doing")
    write_item(paths.backlog, "20261203000021", "Kid", "enh, macs, parent-000020, test-todo")
    board  = load(paths)
    parent = board.parent_of(board.items[-1])
    assert board.unfiled_repos(parent) == []
    assert board.least_advanced(parent) == ("test", "todo")


def test_build_test_and_build_release_are_stages_to_show(paths: queues.Paths) -> None:
    # 235155: `show build-test` was "invalid choice" before the rename
    assert run(paths, "show", "build-test") == 0 and run(paths, "show", "build-release") == 0


def test_an_item_tagged_with_the_old_build_name_reads_as_build_test(paths: queues.Paths) -> None:
    write_item(paths.backlog, "20261203000050", "Old", "bug, arch, build-doing")
    item = next(each for each in load(paths).items if each.id == "000050")
    assert queues.stage_of(item.tags) == ("build-test", "doing") and item.queue_stage == ("build-test", "doing")
    assert queues.parse_target("build-todo") == ("build-test", "todo")
    assert [each.id for each in load(paths).members("build-test", "doing")] == ["000050"]


def test_moving_an_item_with_the_old_build_tag_leaves_one_stage_tag(paths: queues.Paths, real: None) -> None:
    write_item(paths.backlog, "20261203000051", "Old", "bug, arch, build-doing")
    load(paths).finish("000051")
    tags = tags_of(paths, "000051")
    assert "build-test-done" in tags and "build-doing" not in tags
    assert sum(queues.stage_of([tag]) is not None for tag in tags) == 1


def test_a_wait_in_the_old_build_name_counts_as_build_test(paths: queues.Paths) -> None:
    moves = log_moves(
        paths,
        ("10:00:00", "a", "review-code-done", "build-todo"),
        ("10:20:00", "a", "build-todo", "build-doing"),
    )
    assert moves.waits() == {"build-test": [1200.0]}


def test_build_release_goes_back_to_code_to_coord_release_and_ships_off(tmp_path: Path) -> None:
    # 125855: a fixture, never the live queues.toml, so switching a stage on cannot fail it
    assert queues.SEND_BACK["build-release"] == "code" and queues.RECIPIENTS["build-release"] == "arch/coord-release" and queues.RECIPIENTS["build-test"] == "arch/coord-code"
    path = tmp_path / "queues.toml"
    path.write_text('[build-test]\nopen-for = "none"\n\n[build-release]\nopen-for = "none"\nactive = false\n', encoding="utf-8")
    assert queues.Controls.from_path(path).queues["build-release"].active is False


def test_an_item_waiting_on_felix_steps_aside_and_others_move_past_it_until_the_flag_comes_off(paths: queues.Paths) -> None:
    # 124406: no item behind one waiting on the human waits because of it
    run(paths, "limits", "on")
    run(paths, "limit", "code", "1")
    assert load(paths).next("code") == "nothing may start in code"
    load(paths).needs_human("000001", False)
    assert [line.split()[0] for line in load(paths).next("code").splitlines()] == ["000003"]
    load(paths).needs_human("000001", True)
    assert load(paths).next("code") == "nothing may start in code"


def test_passing_switch_over_closes_the_item_at_once_with_no_wait_for_felix(paths: queues.Paths, fake: Path) -> None:
    # 124409: an item closes when it goes live
    write_item(paths.backlog, "20261203000091", "Live", "job, arch, switch-over-doing")
    switch(paths, "switch-over", word="advance")
    out = load(paths).finish("000091")
    assert "switch-over-doing → switch-over-done" in out and out.endswith("000091: closed")
    log = fake.read_text(encoding="utf-8").splitlines()
    assert any("000091" in line and "--set done" in line for line in log) and not any("untried" in line for line in log)
    assert queues.Moves(paths.moves).read()[-1].target == "closed"


def test_with_advance_off_an_item_passing_switch_over_waits_and_turning_it_on_closes_it(paths: queues.Paths, real: None) -> None:
    # 114629: advance on switch-over decides whether a live item closes
    write_item(paths.backlog, "20261203000091", "Live", "job, arch, switch-over-doing")
    write_item(paths.backlog, "20261203000092", "Held", "job, arch, switch-over-done, needs-human")
    write_item(paths.backlog, "20261203000093", "Parent", "job, arch, switch-over-done")
    write_item(paths.backlog, "20261203000094", "Child", "job, arch, code-todo, parent-000093")
    switch(paths, "switch-over", word="active")
    out = load(paths).finish("000091")
    assert "switch-over-done" in tags_of(paths, "000091") and "closed" not in out
    assert run(paths, "advance", "switch-over", "on") == 0
    assert "switch-over-done" not in tags_of(paths, "000091") and "switch-over-done" in tags_of(paths, "000092")
    assert "switch-over-done" in tags_of(paths, "000093")
    assert load(paths)._find("000091").status == "done"
    assert [move.by for move in queues.Moves(paths.moves).read() if move.target == "closed"] == ["advance"]


@pytest.fixture
def retired(monkeypatch: pytest.MonkeyPatch) -> list[tuple[str, list[str], object, Path, object]]:
    monkeypatch.setattr(queues, "RETIRE_AFTER_MOVE", True)
    monkeypatch.setattr(queues.queue_retire, "microspaces", lambda root: {"macs": root / "macs"})
    seen: list[tuple[str, list[str], object, Path, object]] = []

    def retire_item(item, codes, roles, root, spaces=None):
        seen.append((item, codes, roles, root, spaces))
        return [f"archived: bli-{item}-analyst"]

    monkeypatch.setattr(queues.queue_retire, "retire_item", retire_item)
    return seen


def test_a_move_into_code_retires_the_early_agents(paths: queues.Paths, fake: Path, retired: list) -> None:
    out = load(paths).move("000002", "review-code")
    assert out.endswith("\narchived: bli-000002-analyst")
    [(item, codes, roles, root, spaces)] = retired
    assert (item, codes, roles, root) == ("000002", ["macs"], queues.queue_retire.EARLY, paths.backlog.parents[1])
    assert spaces == {"macs": root / "macs"}


def test_a_move_before_code_retires_nothing(paths: queues.Paths, fake: Path, retired: list) -> None:
    assert "archived" not in load(paths).move("000002", "design")
    assert retired == []


def test_a_failing_retire_is_a_line_and_the_move_stands(paths: queues.Paths, fake: Path, retired: list, monkeypatch: pytest.MonkeyPatch) -> None:
    def broken(*args, **kwargs):
        raise RuntimeError("boom")

    monkeypatch.setattr(queues.queue_retire, "retire_item", broken)
    out = load(paths).move("000002", "review-code")
    assert out.startswith("000002: code-todo → review-code-todo") and out.endswith("\nretire: failed: boom")
    assert calls(fake) == ["20261203000002 --set enh macs review-code-todo"]


def test_an_arch_item_looks_only_here(paths: queues.Paths, fake: Path, retired: list) -> None:
    queue = load(paths)
    queue._retire(queue.items[0], ("code", "todo"))
    assert retired[-1][1] == [] and retired[-1][4] is None


def test_retire_is_off_when_the_switch_is_off(paths: queues.Paths, fake: Path, retired: list, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(queues, "RETIRE_AFTER_MOVE", False)
    load(paths).move("000002", "review-code")
    assert retired == []


def test_a_finished_item_retires_every_agent(paths: queues.Paths, fake: Path, retired: list) -> None:
    out = load(paths)._retire(load(paths).items[0], None, finished=True)
    assert out == "\narchived: bli-000001-analyst" and retired[0][2] is None


@pytest.mark.parametrize("tags", [("macs", "needs-human", "code-done"), ("macs", "pause", "code-done")])
def test_a_held_open_item_retires_nothing_but_closed_it_retires_every_agent(paths: queues.Paths, fake: Path, retired: list, tags: tuple[str, ...]) -> None:
    queue = load(paths)
    item = dataclasses.replace(queue.items[0], tags=tags)
    assert queue._retire(item, ("code", "done")) == "" and retired == []
    assert queue._retire(item, None, finished=True) == "\narchived: bli-000001-analyst" and retired[0][2] is None


def test_an_item_at_switch_over_retires_nothing_until_closed(paths: queues.Paths, fake: Path, retired: list) -> None:
    queue = load(paths)
    item = dataclasses.replace(queue.items[0], tags=("macs", "switch-over-doing"))
    assert queue._retire(item, ("switch-over", "doing")) == "" and retired == []
    assert queue._retire(item, None, finished=True) != "" and retired[0][2] is None


def test_the_sweep_keeps_the_agents_of_held_open_items(paths: queues.Paths, fake: Path, retired: list, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(queues, "is_held", lambda item: True)
    load(paths).retire_sweep()
    assert all(call[2] is None for call in retired)


def test_the_catch_up_sweep_retries_open_items_and_is_throttled(paths: queues.Paths, fake: Path, retired: list) -> None:
    now = datetime(2026, 12, 14, 10, 0).astimezone()
    out = load(paths).retire_sweep(now)
    assert "archived: bli-" in out and retired
    seen = len(retired)
    assert load(paths).retire_sweep(now + timedelta(minutes=5)) == "" and len(retired) == seen
    assert load(paths).retire_sweep(now + timedelta(minutes=11)) != "" and len(retired) > seen


def test_the_sweep_tries_again_after_a_bad_stamp(paths: queues.Paths, fake: Path, retired: list) -> None:
    paths.out.mkdir(parents=True, exist_ok=True)
    (paths.out / queues.RETIRE_FILE).write_text("not json", encoding="utf-8")
    assert load(paths).retire_sweep() != ""


def test_the_retire_command_runs_the_catch_up(paths: queues.Paths, real: None, retired: list) -> None:
    assert run(paths, "retire") == 0
    assert (paths.out / queues.RETIRE_FILE).exists() and retired


def test_a_routine_retire_run_prints_nothing(paths: queues.Paths, real: None, retired: list, capsys: pytest.CaptureFixture[str]) -> None:
    # 123311: the host reminder wakes coord-code with any output, so a run that archived agents says nothing
    paths.out.mkdir(parents=True, exist_ok=True)
    (paths.out / queues.CHECK_FILE).write_text("2 items look behind their facts\n", encoding="utf-8")
    capsys.readouterr()
    assert run(paths, "retire") == 0
    assert retired and capsys.readouterr().out == ""


def test_a_run_the_sandbox_stopped_writes_no_stamp(paths: queues.Paths, fake: Path, retired: list, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(queues.queue_retire, "retire_item", lambda *args, **kwargs: ["left to the sweep: bli-000001-analyst (a sandboxed run can't archive)"])
    assert "left to the sweep" in load(paths).retire_sweep()
    assert not (paths.out / queues.RETIRE_FILE).exists()


def test_the_sandboxed_sweep_archives_nobody_and_leaves_the_retire_throttle_alone(paths: queues.Paths, real: None, retired: list) -> None:
    # 123311: the sweep's stamp used to throttle the host's retire for ten minutes while archiving nothing
    assert run(paths, "sweep") == 0
    assert retired == [] and not (paths.out / queues.RETIRE_FILE).exists()


def test_a_stage_missing_from_the_stages_is_a_line_and_the_move_stands(paths: queues.Paths, fake: Path, retired: list) -> None:
    out = load(paths)._retire(load(paths).items[1], ("nowhere", "todo"))
    assert out.startswith("\nretire: failed:")


def test_the_sweep_keeps_its_retire_lines_for_the_next_reader(paths: queues.Paths, fake: Path, retired: list) -> None:
    load(paths).retire_sweep()
    saved = json.loads((paths.out / queues.RETIRE_FILE).read_text(encoding="utf-8"))
    assert saved["at"] and "archived: bli-000002-analyst" in saved["lines"]


def test_a_heavy_item_is_placed_by_its_tag_not_by_its_build_claim(paths: queues.Paths) -> None:
    # 004317: a test-doing item with a waiting claim was drawn in todo, counted idle there, and its head count split
    write_item(paths.backlog, "20261203000081", "Doing", "bug, arch, test-doing")
    write_item(paths.backlog, "20261203000082", "Held", "bug, arch, test-doing")
    paths.builds.write_text(json.dumps({"claims": [{"item": "000081", "state": "waiting"}, {"item": "000082", "state": "held"}]}), encoding="utf-8")
    state = load(paths)
    idle  = [item.id for item, _, _ in state.idle_items(datetime.now().astimezone())]
    assert [item.id for item in state.members("test", "doing")] == ["000081", "000082"] and not {"000081", "000082"} & {item.id for item in state.members("test", "todo")}
    assert "2 doing" in state.head("test") and not {"000081", "000082"} & set(idle)



def full_code_todo(paths: queues.Paths, code_limit: str = "2", tags: str = "imp, arch, review-design-todo", priority: str = "high") -> None:
    write_item(paths.backlog, "20261203000010", "Rev", tags, priority=priority)
    run(paths, "limits", "on")
    run(paths, "limit", "code", code_limit)


def test_a_stage_starts_while_the_next_todo_is_over_its_limit_232238(paths: queues.Paths) -> None:
    full_code_todo(paths)
    write_item(paths.backlog, "20261203000030", "Third", "imp, arch, code-todo")
    assert load(paths).next("review-design") == "000010 high Rev"
    assert "can't start" not in load(paths).push("000010")
    assert load(paths).move("000010", "review-design-doing") == "000010: review-design-todo → review-design-doing"


def test_a_skip_past_a_full_next_todo_is_allowed_232238(paths: queues.Paths) -> None:
    full_code_todo(paths)
    write_item(paths.backlog, "20261203000030", "Third", "imp, arch, code-todo")
    for target in ("review-design-done", "code-todo"):
        assert load(paths).move("000010", target).endswith(target)
        assert load(paths).moves.of("20261203000010")[-1].by == queues.BY_MOVE
    write_item(paths.backlog, "20261203000040", "Second", "imp, arch, review-analysis-todo")
    write_item(paths.backlog, "20261203000041", "Waits", "imp, arch, design-todo")
    run(paths, "limit", "design", "1")
    assert load(paths).move("000040", "design-todo").endswith("design-todo")
    assert load(paths).moves.of("20261203000040")[-1].by == queues.BY_MOVE


def test_an_immediate_skip_passes_a_full_doing_limit_084707(paths: queues.Paths) -> None:
    one_item(paths, "imp, arch, review-design-todo", priority="immediate")
    write_item(paths.backlog, "20261203000011", "Busy", "imp, arch, review-design-doing")
    run(paths, "limit", "review-design", "1")
    assert load(paths).move("000010", "review-design-done").endswith("review-design-done")


def test_a_skip_past_a_stage_in_the_middle_gets_the_threshold_check_only_084707(paths: queues.Paths) -> None:
    write_item(paths.backlog, "20261203000010", "Rev", "imp, arch, design-todo", priority="medium")
    run(paths, "entrance", "review-design", "high")
    with pytest.raises(queues.QueueError, match="would skip the start at review-design, which refuses it now: the review-design queue is"):
        load(paths).move("000010", "code-todo")


def test_the_walk_counts_only_the_stages_left_without_a_start_084707(paths: queues.Paths) -> None:
    write_item(paths.backlog, "20261203000010", "Rev", "imp, arch, code-doing")
    item = load(paths)._find("000010")
    assert load(paths)._left_behind(item, ("code", "doing"), "design", "todo") == []
    assert load(paths)._left_behind(item, ("code", "todo"), "code", "doing") == []
    assert load(paths)._left_behind(item, ("code", "todo"), "switch-over", "done") == []
    assert load(paths)._left_behind(item, None, "analyse", "todo") == []
    assert load(paths)._left_behind(item, ("code", "todo"), "code", "done") == ["code"]
    assert load(paths)._left_behind(item, None, "design", "todo") == ["analyse", "review-analysis"]


def test_an_item_resting_in_a_stage_switched_off_passes_a_full_next_todo_232238(paths: queues.Paths) -> None:
    run(paths, "limits", "on")
    run(paths, "limit", "code", "2")
    switched_off(paths, "review-design")
    write_item(paths.backlog, "20261203000010", "Rev", "imp, arch, review-design-todo")
    item = load(paths)._find("000010")
    assert load(paths)._skip_refusal(item, ("review-design", "todo"), "code", "todo") == ""


def test_switching_a_stage_off_passes_items_on_as_switch_past_a_full_todo_084707(paths: queues.Paths) -> None:
    full_code_todo(paths)
    switched_off(paths, "review-design")
    assert stage_tag(paths) == "code-todo"
    assert load(paths).moves.of("20261203000010")[-1].by == queues.BY_SWITCH


def one_item(paths: queues.Paths, tags: str, priority: str = "high") -> None:
    write_item(paths.backlog, "20261203000010", "Rev", tags, priority=priority)
    run(paths, "limits", "on")


def moves_logged(paths: queues.Paths) -> int:
    return len(load(paths).moves.of("20261203000010"))


@pytest.mark.parametrize("force", [False, True])
def test_a_skip_past_a_full_doing_limit_is_refused_even_forced_084707(paths: queues.Paths, force: bool) -> None:
    one_item(paths, "imp, arch, review-design-todo")
    write_item(paths.backlog, "20261203000011", "Busy", "imp, arch, review-design-doing")
    run(paths, "limit", "review-design", "1")
    with pytest.raises(queues.QueueError, match="would skip the start at review-design, which refuses it now: review-design has 1 doing"):
        load(paths).move("000010", "review-design-done", "why" if force else "", force)
    assert stage_tag(paths) == "review-design-todo" and moves_logged(paths) == 0


def test_a_move_to_a_done_gets_the_full_check_of_that_stage_084707(paths: queues.Paths) -> None:
    one_item(paths, "imp, arch, review-design-done")
    run(paths, "limit", "code", "1")
    with pytest.raises(queues.QueueError, match="would skip the start at code, which refuses it now: code has 1 doing"):
        load(paths).move("000010", "code-done")
    run(paths, "limit", "code", "none")
    run(paths, "entrance", "code", "top")
    with pytest.raises(queues.QueueError, match="would skip the start at code, which refuses it now: the code queue is"):
        load(paths).move("000010", "code-done")
    assert stage_tag(paths) == "review-design-done" and moves_logged(paths) == 0


def test_a_forced_move_records_its_reason_and_a_plain_move_does_not_084707(paths: queues.Paths) -> None:
    one_item(paths, "imp, arch, review-design-todo")
    load(paths).move("000010", "review-design-done", "the human: go ahead", True)
    row = load(paths).moves.of("20261203000010")[-1]
    assert (row.by, row.reason) == (queues.BY_FORCE, "the human: go ahead")
    assert "forced: the human: go ahead" in plan_text(paths, "000010")
    assert '"reason"' in row.to_json()
    load(paths).move("000010", "code-todo")
    plain = load(paths).moves.of("20261203000010")[-1]
    assert plain.reason == "" and '"reason"' not in plain.to_json()


def test_a_skip_past_stages_in_the_middle_at_their_doing_limits_is_allowed_084707(paths: queues.Paths) -> None:
    one_item(paths, "imp, arch, analyse-todo")
    for index, stage in enumerate(("review-analysis", "design", "review-design")):
        write_item(paths.backlog, f"2026120300002{index}", "Busy", f"imp, arch, {stage}-doing")
        run(paths, "limit", stage, "1")
    assert load(paths).move("000010", "code-todo").startswith("000010: analyse-todo → code-todo")


def test_a_move_to_switch_over_done_and_a_parent_are_not_checked_084707(paths: queues.Paths) -> None:
    one_item(paths, "imp, arch, review-test-done")
    assert load(paths).move("000010", "switch-over-done").startswith("000010: review-test-done → switch-over-done")
    write_item(paths.backlog, "20261203000020", "Parent", "enh, arch, macs, review-design-todo")
    write_item(paths.backlog, "20261203000021", "Kid", "enh, macs, parent-000020, review-design-todo")
    write_item(paths.backlog, "20261203000022", "Busy", "imp, arch, review-design-doing")
    run(paths, "limits", "on")
    run(paths, "limit", "review-design", "1")
    assert load(paths).is_parent(load(paths)._find("000020"))
    assert load(paths).move("000020", "code-todo").endswith("code-todo")


def test_a_sweep_move_and_a_send_back_are_not_checked_084707(paths: queues.Paths) -> None:
    one_item(paths, "imp, arch, review-design-todo")
    write_item(paths.backlog, "20261203000011", "Busy", "imp, arch, review-design-doing")
    run(paths, "limit", "review-design", "1")
    item = load(paths)._find("000010")
    assert load(paths)._skip_refusal(item, ("review-design", "todo"), "design", "todo") == ""
    assert load(paths)._move("000010", "code-todo", queues.BY_SWEEP).endswith("code-todo")
    assert load(paths)._move("000010", "design-todo").endswith("design-todo")
    assert load(paths)._move("000010", "code-todo", queues.BY_ADVANCE).endswith("code-todo")


def test_a_skip_past_a_run_in_doing_is_refused_and_a_switched_off_middle_stage_is_passed_084707(paths: queues.Paths) -> None:
    one_item(paths, "imp, arch, regression-todo")
    write_item(paths.backlog, "20261203000011", "Run", "imp, arch, regression-doing")
    run(paths, "entrance", "regression", "none")
    with pytest.raises(queues.QueueError, match="would skip the start at regression, which refuses it now: a run is in doing"):
        load(paths).move("000010", "build-release-todo")
    assert stage_tag(paths) == "regression-todo" and moves_logged(paths) == 0
    write_item(paths.backlog, "20261203000012", "Mid", "imp, arch, design-todo", priority="medium")
    run(paths, "entrance", "review-design", "top")
    switched_off(paths, "review-design")
    assert load(paths).move("000012", "code-todo").endswith("code-todo")


def test_a_move_into_publish_doing_from_build_release_todo_with_publish_open_084707(paths: queues.Paths) -> None:
    one_item(paths, "imp, arch, build-release-todo")
    run(paths, "entrance", "build-release", "low")
    run(paths, "entrance", "publish", "low")
    assert load(paths).move("000010", "publish-doing").endswith("publish-doing")


def stage_tag(paths: queues.Paths) -> str:
    return "-".join(queues.stage_of(load(paths)._find("000010").tags) or ())


def test_a_missing_regression_section_reads_as_closed_with_batch_on(paths: queues.Paths) -> None:
    control = load(paths).controls.queues["regression"]
    assert control.gate == "closed" and control.batch and control.notify and control.advance and control.active
    assert not load(paths).controls.queues["code"].batch
    assert queues.RECIPIENTS["regression"] == "arch/coord-release"


def test_batch_start_with_nothing_admitted_changes_nothing(paths: queues.Paths, real: None) -> None:
    write_item(paths.backlog, "20261203000050", "Waiting", "imp, miha, regression-todo")
    assert load(paths).batch("regression", "start") == "nothing to start"
    assert "regression-todo" in tags_of(paths, "000050")


def test_a_regression_run_starts_every_admitted_item_takes_a_fix_and_passes_together(paths: queues.Paths, real: None) -> None:
    write_item(paths.backlog, "20261203000050", "One", "imp, miha, regression-todo")
    write_item(paths.backlog, "20261203000051", "Two", "imp, macs, regression-todo")
    write_item(paths.backlog, "20261203000052", "Fix", "bug, miha, run-fix, regression-todo", priority="immediate")
    write_item(paths.backlog, "20261203000055", "Held", "imp, miha, regression-todo, needs-human")
    assert run(paths, "entrance", "regression", "high") == 0
    with pytest.raises(queues.QueueError, match="moves as one run"):
        load(paths).start("000050")
    out = load(paths).batch("regression", "start").splitlines()
    assert sorted(line.split(":")[0] for line in out) == ["000050", "000051", "000052"]
    assert all("regression-doing" in tags_of(paths, ident) for ident in ("000050", "000051", "000052")) and "regression-todo" in tags_of(paths, "000055")
    with pytest.raises(queues.QueueError, match="a run is in doing"):
        load(paths).batch("regression", "start")
    write_item(paths.backlog, "20261203000053", "Late", "imp, miha, regression-todo")
    write_item(paths.backlog, "20261203000054", "Late fix", "bug, miha, run-fix, regression-todo", priority="low")
    assert "000053" not in load(paths).next("regression") and "000054" in load(paths).next("regression")
    with pytest.raises(queues.QueueError, match="moves as one run"):
        load(paths).start("000053")
    assert load(paths).start("000054") == "000054: regression-todo → regression-doing"
    load(paths).batch("regression", "pass")
    assert all("regression-done" in tags_of(paths, ident) or "build-release-todo" in tags_of(paths, ident) for ident in ("000050", "000051", "000052", "000054"))
    assert not any(queues.backlog.RUN_FIX in tags_of(paths, ident) for ident in ("000052", "000054"))
    assert "regression-todo" in tags_of(paths, "000053")


def test_batch_start_writes_its_note_to_each_moved_items_plan(paths: queues.Paths, real: None) -> None:
    write_item(paths.backlog, "20261203000050", "One", "imp, miha, regression-todo")
    assert run(paths, "entrance", "regression", "high") == 0
    load(paths).batch("regression", "start", note="the board briefed the coordinator")
    assert "the board briefed the coordinator" in next(each for each in load(paths).items if each.id == "000050").path.read_text(encoding="utf-8")


def test_main_batch_runs_the_command(paths: queues.Paths, real: None, capsys: pytest.CaptureFixture[str]) -> None:
    assert run(paths, "batch", "regression", "start") == 0
    assert capsys.readouterr().out.strip() == "nothing to start"
    assert run(paths, "batch", "regression", "pass") == 0
    assert capsys.readouterr().out.strip() == "nothing in doing"


def test_batch_refuses_a_stage_that_is_not_a_batch_stage(paths: queues.Paths) -> None:
    with pytest.raises(queues.QueueError, match="not a batch stage"):
        load(paths).batch("code", "start")


def test_a_closed_regression_threshold_holds_immediate_items_too(paths: queues.Paths) -> None:
    write_item(paths.backlog, "20261203000050", "Urgent", "imp, miha, regression-todo", priority="immediate")
    assert load(paths).next("regression") == "nothing may start in regression"


# 061451: the lock log names the holder; the install gate's answer is kept

def test_a_lock_writes_its_holder_and_a_failed_wait_logs_it(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(queues, "LOCK_WAIT", 0.1)
    path = tmp_path / "queues.lock"
    with queues.Lock(path, by="start 061451"):
        assert re.fullmatch(r"pid=\d+ by=start 061451 since=\S+", path.read_text(encoding="utf-8").strip())
        with pytest.raises(queues.QueueError), queues.Lock(path):
            pass
    log = (tmp_path / queues.WAITS_FILE).read_text(encoding="utf-8")
    assert "holder=pid=" in log and "by=start 061451" in log


def test_a_lock_with_no_name_is_named_by_the_command_line(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(sys, "argv", ["_queues.py", "start", "061451", "x"])
    with queues.Lock(tmp_path / "queues.lock") as lock:
        assert lock.holder.endswith("by=start 061451")


def test_only_a_hold_over_the_limit_is_logged(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(queues, "HOLD_LOGGED", 0.05)
    with queues.Lock(tmp_path / "queues.lock", by="quick"):
        pass
    assert not (tmp_path / queues.WAITS_FILE).exists()
    with queues.Lock(tmp_path / "queues.lock", by="slow"):
        time.sleep(0.1)
    assert re.search(r" held 0\.\d\ds \(wall 0m0\ds\) pid=\d+ by=slow", (tmp_path / queues.WAITS_FILE).read_text(encoding="utf-8"))


@pytest.fixture
def gate(paths: queues.Paths, monkeypatch: pytest.MonkeyPatch) -> list[str]:
    asked: list[str] = []
    monkeypatch.setattr(queues.Queues, "install_refusal", lambda self, item, merged=None: asked.append(item.id) or "not tagged")
    write_item(paths.backlog, "20261203000060", "Held", "imp, arch, publish-done")
    return asked


def at_gate(paths: queues.Paths) -> tuple[queues.Queues, list[backlog.Item]]:
    queue = load(paths)
    return queue, [item for item in queue.items if item.id == "000060"]


def test_the_install_answer_is_kept_for_five_minutes(paths: queues.Paths, gate: list[str]) -> None:
    queue, items = at_gate(paths)
    assert queue.held_at_install(items) == {items[0].full_id: "not tagged"}
    assert queue.held_at_install(items) == {items[0].full_id: "not tagged"}
    assert gate == ["000060"]


def test_a_new_move_or_a_switched_off_publish_or_an_old_entry_redoes_the_install_check(paths: queues.Paths, gate: list[str], monkeypatch: pytest.MonkeyPatch) -> None:
    queue, items = at_gate(paths)
    queue.held_at_install(items)
    queues.Moves(paths.moves).append(queues.Move("2026-12-16T10:00:00+08:00", items[0].full_id, "publish-doing", "publish-done", "tester", queues.BY_MOVE))
    queue, items = at_gate(paths)
    queue.held_at_install(items)
    assert len(gate) == 2
    monkeypatch.setattr(queues.Queues, "off", frozenset({"publish"}))
    queue.held_at_install(items)
    assert len(gate) == 3
    monkeypatch.setattr(queues.Queues, "off", frozenset())
    file = paths.out / queues.INSTALL_HELD_FILE
    data = json.loads(file.read_text(encoding="utf-8"))
    for entry in data.values():
        entry["at"] = (datetime.now().astimezone() - timedelta(seconds=queues.INSTALL_HELD_FOR + 5)).isoformat(timespec="seconds")
    file.write_text(json.dumps(data), encoding="utf-8")
    at_gate(paths)[0].held_at_install(items)
    assert len(gate) == 4


def test_a_broken_install_held_file_is_read_as_empty_and_other_items_are_dropped(paths: queues.Paths, gate: list[str]) -> None:
    paths.out.mkdir(exist_ok=True)
    file = paths.out / queues.INSTALL_HELD_FILE
    file.write_text("{broken", encoding="utf-8")
    queue, items = at_gate(paths)
    assert queue.held_at_install(items) == {items[0].full_id: "not tagged"}
    file.write_text(json.dumps({"gone": {"at": "x", "key": "k", "why": "w"}, items[0].full_id: "bad"}), encoding="utf-8")
    queue.held_at_install(items)
    assert list(json.loads(file.read_text(encoding="utf-8"))) == [items[0].full_id]


def test_a_move_into_install_asks_the_gate_afresh_when_the_kept_answer_is_empty(paths: queues.Paths, gate: list[str]) -> None:
    queue, items = at_gate(paths)
    paths.out.mkdir(exist_ok=True)
    (paths.out / queues.INSTALL_HELD_FILE).write_text(json.dumps({items[0].full_id: {"at": datetime.now().astimezone().isoformat(timespec="seconds"), "key": " False", "why": ""}}), encoding="utf-8")
    with pytest.raises(queues.Refused, match="not tagged"):
        queue._move(items[0].full_id, "install-todo", queues.BY_MOVE)


def test_a_kept_install_entry_with_no_why_is_checked_again(paths: queues.Paths, gate: list[str]) -> None:
    queue, items = at_gate(paths)
    key = f" {'publish' in queue.off}"
    paths.out.mkdir(exist_ok=True)
    (paths.out / queues.INSTALL_HELD_FILE).write_text(json.dumps({items[0].full_id: {"at": datetime.now().astimezone().isoformat(timespec="seconds"), "key": key}}), encoding="utf-8")
    assert queue.held_at_install(items) == {items[0].full_id: "not tagged"}


def fill_ready(paths: queues.Paths, *stages: str) -> None:
    assert run(paths, "limits", "on") == 0
    for stage in stages:
        assert run(paths, "limit", stage, "2") == 0


def test_send_mail_passes_cc_urgent_and_a_timeout_to_fx_macromail(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(queues, "MAIL_FAILURES", str(tmp_path / "mail-failures.log"))
    seen: dict[str, object] = {}

    def run_(command: list[str], **kwargs: object) -> object:
        seen.update(command=command, **kwargs)
        return type("Done", (), {"returncode": 0})()

    monkeypatch.setattr(queues.subprocess, "run", run_)
    assert queues.send_mail("a", "s", "b", cc=("c",), urgent=True, timeout=15)
    command = seen["command"]
    assert isinstance(command, list) and "--urgent" in command and "--cc" in command and "c" in command and seen["timeout"] == 15


def test_send_mail_that_times_out_is_a_failure(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(queues, "MAIL_FAILURES", str(tmp_path / "mail-failures.log"))

    def run_(command: list[str], **kwargs: object) -> object:
        raise subprocess.TimeoutExpired(command, 15)

    monkeypatch.setattr(queues.subprocess, "run", run_)
    assert not queues.send_mail("a", "s", "b", timeout=15)
    assert "to a (s)" in (tmp_path / "mail-failures.log").read_text(encoding="utf-8")


def test_fill_is_refused_only_with_pull_on(paths: queues.Paths, real: None) -> None:
    assert run(paths, "fill", "review-test", "on") == 0
    assert run(paths, "fill", "review-test", "off") == 0
    assert run(paths, "fill", "code", "on") == 0
    assert run(paths, "fill", "code", "off") == 0
    fill_ready(paths, "code")
    switch(paths, "code", word="pull")
    with pytest.raises(queues.QueueError, match="pull"):
        load(paths).set_switch("code", "fill", "on")


def test_pull_is_refused_while_fill_is_on_and_fill_off_allows_it(paths: queues.Paths, real: None) -> None:
    fill_ready(paths, "code")
    switch(paths, "code", word="fill")
    with pytest.raises(queues.QueueError, match="fill"):
        load(paths).set_switch("code", "pull", "on")
    assert run(paths, "fill", "code", "off") == 0
    assert run(paths, "pull", "code", "on") == 0


def test_a_stage_with_fill_on_is_told_to_no_one(paths: queues.Paths, real: None) -> None:
    fill_ready(paths, "code")
    write_item(paths.backlog, "20261203000070", "Ours", "imp, arch, code-todo")
    switch(paths, "code", word="notify")
    item = next(each for each in load(paths).items if each.id == "000070")
    assert load(paths)._told(item, "code") == queues.RECIPIENTS["code"]
    switch(paths, "code", word="fill")
    assert load(paths)._told(item, "code") == ""


def test_fill_takes_nothing_retry_or_a_stage_and_a_word(paths: queues.Paths, real: None) -> None:
    with pytest.raises(queues.QueueError, match="fill takes"):
        queues.run_fill(load(paths), ["code"])
    assert queues.run_fill(load(paths), ["code", "off"]).endswith("\n")


def test_queues_lock_is_taken_and_released_twice(paths: queues.Paths) -> None:
    loaded = load(paths)
    with loaded.lock():
        pass
    with loaded.lock():
        pass


def test_a_hand_start_resets_tries_and_switching_fill_keeps_them(paths: queues.Paths, real: None) -> None:
    import _queue_fill as queue_fill
    fill_ready(paths, "code")
    write_item(paths.backlog, "20261203000070", "Ours", "imp, arch, code-todo")
    first = load(paths)
    key = queue_fill.Fill.key(first, next(each for each in first.items if each.id == "000070"))
    queue_fill.State({"000070": queue_fill.Record("code", key, tries=3)}).to_path(paths.out / queue_fill.STATE_FILE)
    switch(paths, "code", word="fill")
    assert run(paths, "fill", "code", "off") == 0
    assert queue_fill.State.from_path(paths.out / queue_fill.STATE_FILE).items["000070"].tries == 3
    load(paths).start("000070")
    fresh = load(paths)
    state = queue_fill.State.from_path(paths.out / queue_fill.STATE_FILE)
    assert queue_fill.Fill(fresh).record(state, fresh, next(each for each in fresh.items if each.id == "000070"), "code").tries == 0

def test_a_copy_beside_no_backlog_moves_items_but_draws_and_sweeps_nothing(paths: queues.Paths, fake: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    monkeypatch.setattr(queues, "DRAWS", False)
    monkeypatch.setattr(queues, "DRAW_AFTER_MOVE", True)
    assert run(paths, "move", "000002", "review-code") == 0
    [move] = queues.Moves(paths.moves).read()
    assert move.target == "review-code-todo"
    for command in ("board", "build-chart"):
        capsys.readouterr()
        assert run(paths, command) == 0
        assert capsys.readouterr().out.startswith("not drawn")
    capsys.readouterr()
    assert run(paths, "snapshot") == 0
    summary = capsys.readouterr().out
    assert "not drawn here" in summary and "code" in summary and str(paths.out) not in summary
    capsys.readouterr()
    assert run(paths, "sweep") == 1
    assert "sweep runs only in arch's scripts/queues.py" in capsys.readouterr().err
    written = {file.name for file in paths.out.iterdir()} if paths.out.exists() else set()
    assert not written & {"backlog-queues.json", "backlog-queues.svg", "backlog-queues.png", "backlog-queues.html", "backlog-board.html", "build-queue.svg", "sweep.json", "check.txt"}


def test_a_fill_move_names_the_caller_so_it_is_no_doer_and_its_start_is_not_judged(paths: queues.Paths, real: None, monkeypatch: pytest.MonkeyPatch) -> None:
    write_item(paths.backlog, "20261203000087", "Filled", "imp, arch, review-design-todo", priority="medium")
    load(paths).moves.append(queues.Move("2026-12-14T01:00:00+08:00", "20261203000087", "design-todo", "design-doing", "2026-12-14-010000+0800-coord-code", queues.BY_FILL))
    assert load(paths).doers(next(each for each in load(paths).items if each.id == "000087"), "review-design") == set()
    monkeypatch.setenv("MICA_AGENT", "2026-12-14-010000+0800-coord-code")
    assert load(paths).start("000087", by=queues.BY_FILL).startswith("000087: review-design-todo → review-design-doing")


def test_a_stage_move_start_by_the_doer_is_still_refused_after_a_fill_move(paths: queues.Paths, real: None, monkeypatch: pytest.MonkeyPatch) -> None:
    write_item(paths.backlog, "20261203000088", "Doer", "imp, arch, review-design-todo", priority="medium")
    logged(paths, "20261203000088", "design-todo", "design-doing", "bli-000088-designer")
    monkeypatch.setenv("MICA_AGENT", "2026-12-14-010000+0800-bli-000088-designer")
    with pytest.raises(queues.QueueError, match="may not review it"):
        load(paths).start("000088")


@pytest.fixture
def passes(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    import _queue_fill as queue_fill
    ran: list[str] = []
    monkeypatch.setattr(queue_fill.Fill, "run", lambda self: ran.append("pass") or "")
    return ran


def test_a_changing_write_runs_one_fill_pass_with_the_flag_on_and_none_with_it_off(paths: queues.Paths, passes: list[str], monkeypatch: pytest.MonkeyPatch) -> None:
    load(paths).set_switch("code", "notify", "on")
    assert passes == []
    monkeypatch.setattr(queues, "FILL_ON_CHANGE", True)
    load(paths).set_switch("design", "notify", "on")
    assert passes == ["pass"]


def test_a_write_that_changes_nothing_or_a_read_runs_no_fill_pass(paths: queues.Paths, passes: list[str], fake: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(queues, "FILL_ON_CHANGE", True)
    load(paths).needs_human(None, False)
    load(paths).pause(None, False)
    assert passes == []


def test_a_write_inside_a_pass_runs_no_fill_pass(paths: queues.Paths, passes: list[str], monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(queues, "FILL_ON_CHANGE", True)
    monkeypatch.setattr(queues, "FILLING", True)
    load(paths).set_switch("code", "notify", "on")
    assert passes == []


def test_a_write_made_while_another_settles_runs_no_second_pass(paths: queues.Paths, passes: list[str], monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(queues, "FILL_ON_CHANGE", True)
    once = iter([True])

    def catch_up(self: queues.Queues) -> list[str]:
        if next(once, False):
            load(paths).set_switch("code", "notify", "on")
        return []

    monkeypatch.setattr(queues.Queues, "catch_up", catch_up)
    load(paths).set_switch("design", "notify", "on")
    assert passes == ["pass"]


def test_a_failed_pass_leaves_the_write_done_and_adds_its_line(paths: queues.Paths, monkeypatch: pytest.MonkeyPatch) -> None:
    import _queue_fill as queue_fill

    def broken(self: queue_fill.Fill) -> str:
        raise OSError("no token")

    monkeypatch.setattr(queue_fill.Fill, "run", broken)
    monkeypatch.setattr(queues, "FILL_ON_CHANGE", True)
    out = load(paths).set_switch("design", "notify", "on")
    assert out.splitlines()[0] == "design · notify on" and "fill after the change failed: no token" in out
    assert load(paths).controls.queues["design"].notify


def test_a_settled_advance_alone_runs_one_pass(paths: queues.Paths, fake: Path, passes: list[str], monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(queues, "FILL_ON_CHANGE", True)
    monkeypatch.setattr(queues.Queues, "settle", lambda self: write_item(paths.backlog, "20261203000099", "New", "bug, arch, code-todo") or [])
    load(paths).needs_human("000002", False)
    assert passes == ["pass"]


def test_priority_sets_the_field_and_refuses_a_bad_value(paths: queues.Paths, fake: Path) -> None:
    assert load(paths).priority("000002", "top") == "000002: priority top"
    assert load(paths).priority("000001", "top") == "000001: already top"
    assert calls(fake)[-1] == "20261203000002 --set top"
    with pytest.raises(queues.QueueError, match="a priority is"):
        load(paths).priority("000002", "urgent")
    assert run(paths, "priority", "000002", "low") == 0


def test_priority_and_pause_each_run_one_fill_pass(paths: queues.Paths, real: None, passes: list[str], monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(queues, "FILL_ON_CHANGE", True)
    load(paths).priority("000002", "top")
    assert passes == ["pass"]
    load(paths).pause("000002", False)
    assert passes == ["pass", "pass"]
    load(paths).pause("000002", False)
    assert passes == ["pass", "pass"]


def test_a_pass_leaves_the_settling_flag_alone(paths: queues.Paths, passes: list[str], monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(queues, "FILL_ON_CHANGE", True)
    monkeypatch.setattr(queues, "FILLING", True)
    monkeypatch.setattr(queues, "SETTLING", False)
    seen: list[bool] = []
    monkeypatch.setattr(queues.Queues, "deliver", lambda self: seen.append(queues.SETTLING) or [])
    load(paths).set_switch("design", "notify", "on")
    assert seen == [False] and queues.SETTLING is False


def test_pause_tags_lists_and_clears(paths: queues.Paths, fake: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert load(paths).pause("000002", False) == "000002: paused"
    assert "pause" in calls(fake)[-1]
    assert load(paths).pause("000002", True) == "000002: already clear"
    assert load(paths).pause(None, False) == "test-todo         000004 low       Delta"
    assert run(paths, "pause") == 0 and "Delta" in capsys.readouterr().out


def test_the_chart_is_two_charts_active_items_above_and_held_items_below() -> None:
    column = queues.Column("code", (Counter(top=2), Counter(), Counter()), None, held=(Counter(low=3), Counter(), Counter()), items={(0, "", "top"): ("000001 one",), (0, "held", "low"): ("000002 two",)})
    chart  = queues.Chart("now", (column,))
    above, below = chart.to_svg().split(f'<g transform="translate(0,{chart.HEIGHT})">')
    assert "code todo: top 2 " in above and "code todo: low 3 held" not in above and "pop-code-todo-low-held" not in above
    assert "code todo: low 3 held" in below and "code todo: top 2 " not in below and "pop-code-todo-low-held" in below and "paused and waiting" in below


@pytest.mark.parametrize("force", [False, True])
@pytest.mark.parametrize("priority", ["high", "immediate"])
def test_no_move_skips_a_closed_stage_whoever_asks_145821(paths: queues.Paths, force: bool, priority: str) -> None:
    write_item(paths.backlog, "20261203000010", "Rev", "imp, arch, review-test-done", priority=priority)
    run(paths, "entrance", "regression", "closed")
    with pytest.raises(queues.Refused, match="would skip regression, which is closed: only the human opens it"):
        load(paths).move("000010", "build-release-todo", "why" if force else "", force)
    assert stage_tag(paths) == "review-test-done" and moves_logged(paths) == 0


def test_a_move_into_a_closed_stage_todo_is_allowed_145821(paths: queues.Paths) -> None:
    write_item(paths.backlog, "20261203000010", "Rev", "imp, arch, review-test-done")
    run(paths, "entrance", "regression", "closed")
    assert load(paths).move("000010", "regression-todo").endswith("regression-todo")


def test_a_move_past_a_stage_that_is_off_is_allowed_145821(paths: queues.Paths) -> None:
    write_item(paths.backlog, "20261203000010", "Rev", "imp, arch, review-test-done", priority="immediate")
    run(paths, "entrance", "regression", "closed")
    switched_off(paths, "regression")
    assert load(paths).move("000010", "build-release-todo").endswith("build-release-todo")


def test_a_move_past_a_stage_that_is_open_is_allowed_145821(paths: queues.Paths) -> None:
    write_item(paths.backlog, "20261203000010", "Rev", "imp, arch, review-test-done")
    run(paths, "entrance", "regression", "closed")
    run(paths, "entrance", "regression", "none")
    assert load(paths).move("000010", "build-release-todo").endswith("build-release-todo")


def close_release_stages(paths: queues.Paths) -> None:
    for stage in ("regression", "publish", "install", "switch-over"):
        run(paths, "entrance", stage, "closed")


@pytest.mark.parametrize("force", [False, True])
def test_143612s_own_path_is_refused_145821(paths: queues.Paths, force: bool) -> None:
    write_item(paths.backlog, "20261203000010", "Rev", "imp, arch, regression-todo", priority="immediate")
    close_release_stages(paths)
    with pytest.raises(queues.Refused, match="would skip regression, which is closed"):
        load(paths).move("000010", "build-release-doing", "why" if force else "", force)
    assert stage_tag(paths) == "regression-todo" and moves_logged(paths) == 0


def test_the_same_move_is_allowed_once_regression_is_open_145821(paths: queues.Paths) -> None:
    write_item(paths.backlog, "20261203000010", "Rev", "imp, arch, regression-todo")
    run(paths, "entrance", "regression", "none")
    assert load(paths).move("000010", "build-release-todo").endswith("build-release-todo")


def test_regression_todo_to_a_closed_regression_done_is_refused_145821(paths: queues.Paths) -> None:
    write_item(paths.backlog, "20261203000010", "Rev", "imp, arch, regression-todo")
    close_release_stages(paths)
    with pytest.raises(queues.Refused, match="would skip regression"):
        load(paths).move("000010", "regression-done")


def test_a_small_item_cannot_skip_regression_from_test_done_145821(paths: queues.Paths) -> None:
    write_item(paths.backlog, "20261203000010", "Rev", "imp, arch, small, test-done")
    close_release_stages(paths)
    with pytest.raises(queues.Refused, match="would skip regression"):
        load(paths).move("000010", "build-release-todo")


def test_an_item_not_marked_crossing_skips_review_arch_closed_145821(paths: queues.Paths) -> None:
    write_item(paths.backlog, "20261203000010", "Rev", "imp, arch, review-design-done")
    run(paths, "entrance", "review-arch", "closed")
    assert load(paths).move("000010", "code-todo").endswith("code-todo")


def test_a_send_back_past_a_closed_stage_is_allowed_145821(paths: queues.Paths) -> None:
    write_item(paths.backlog, "20261203000010", "Rev", "imp, arch, build-release-todo")
    close_release_stages(paths)
    assert load(paths).move("000010", "code-todo").endswith("code-todo")


@pytest.mark.parametrize(("tags", "target"), [
    ("switch-over-todo", "switch-over-done"),
    ("install-done", "switch-over-done"),
    ("publish-done", "switch-over-todo"),
    ("publish-todo", "install-todo"),
    ("review-test-done", "switch-over-done"),
    ("", "switch-over-done"),
])
def test_the_routine_release_moves_pass_closed_release_stages_145821(paths: queues.Paths, tags: str, target: str) -> None:
    write_item(paths.backlog, "20261203000010", "Rev", f"imp, arch, {tags}" if tags else "imp, arch")
    close_release_stages(paths)
    assert f"→ {target}" in load(paths).move("000010", target)


def test_an_item_that_ran_the_closed_stage_once_passes_it_again_145821(paths: queues.Paths) -> None:
    write_item(paths.backlog, "20261203000010", "Rev", "imp, arch, code-todo", priority="immediate")
    run(paths, "entrance", "regression", "closed")
    load(paths).moves.append(queues.Move("2026-12-08T10:00:00+08:00", "20261203000010", "regression-todo", "regression-doing", "x"))
    assert load(paths).move("000010", "build-release-todo").endswith("build-release-todo")


def test_closing_an_item_passes_a_closed_stage_145821(paths: queues.Paths) -> None:
    write_item(paths.backlog, "20261203000010", "Rev", "imp, arch, review-test-done")
    run(paths, "entrance", "regression", "closed")
    assert "review-test-done → switch-over-done" in load(paths).move("000010", "switch-over-done")


# 060245: who is told, and told again when room opens
def told_then_crowded_out(paths: queues.Paths, mail: list[tuple[str, str, str]]) -> queues.Notices:
    run(paths, "limits", "on")
    switch(paths, "code")
    run(paths, "sweep")
    assert {subject for _, subject, _ in mail} >= {"000002 code: ready", "000003 code: ready"}
    mail.clear()
    run(paths, "limit", "code", "1")
    run(paths, "sweep")
    return queues.Notices(paths.out / "notices.jsonl")


def sent_of(notices: queues.Notices, item: str) -> list[str | None]:
    return [notice.sent for notice in notices.read().values() if notice.item.endswith(item)]


def test_a_macs_item_in_code_is_told_to_coord_macs_with_pull_on_and_off(paths: queues.Paths, real: None, mail: list[tuple[str, str, str]]) -> None:
    switch(paths, "code")
    assert ("arch/coord-macs", "000002 code: ready") in [(address, subject) for address, subject, _ in mail]
    assert "brief its agent" in next(body for address, _, body in mail if address == "arch/coord-macs")
    mail.clear()
    switch(paths, "code", word="pull")
    run(paths, "sweep")
    assert not any(address == "macs/lead-eng" for address, _, _ in mail)


def test_an_item_in_macs_and_another_repo_keeps_the_code_coordinator(paths: queues.Paths) -> None:
    write_item(paths.backlog, "20261203000090", "Both", "imp, arch, macs, code-todo")
    write_item(paths.backlog, "20261203000091", "Macs", "imp, macs, review-code-todo")
    loaded = load(paths)
    both, macs = (next(item for item in loaded.items if item.id == ident) for ident in ("000090", "000091"))
    assert loaded.coordinator(both, "code") == "arch/coord-code"
    assert loaded.coordinator(macs, "code") == loaded.coordinator(macs, "review-code") == "arch/coord-macs"
    assert loaded.coordinator(macs, "publish") == "arch/coord-release"


def test_a_macs_item_in_doing_goes_to_coord_macs(paths: queues.Paths) -> None:
    write_item(paths.backlog, "20261203000092", "Worked", "imp, macs, code-doing")
    loaded = load(paths)
    item   = next(each for each in loaded.items if each.id == "000092")
    assert loaded.coordinator(item, "code") == "arch/coord-macs"


def test_a_limit_raise_tells_a_crowded_out_item_again(paths: queues.Paths, real: None, mail: list[tuple[str, str, str]], monkeypatch: pytest.MonkeyPatch) -> None:
    notices = told_then_crowded_out(paths, mail)
    assert sent_of(notices, "000002") == [queues.LAPSED] and mail == []
    monkeypatch.setattr(queues, "RENEW_QUIET", timedelta(0))
    run(paths, "limit", "code", "none")
    run(paths, "sweep")
    run(paths, "sweep")
    assert ("arch/coord-macs", "000002 code: ready again") in [(address, subject) for address, subject, _ in mail]
    body = next(body for address, subject, body in mail if subject == "000002 code: ready again")
    assert "if an agent already has it" in body and "the human pushed" not in body


def test_inside_the_quiet_time_nothing_is_written_and_after_it_the_mail_goes(paths: queues.Paths, real: None, mail: list[tuple[str, str, str]], monkeypatch: pytest.MonkeyPatch) -> None:
    notices = told_then_crowded_out(paths, mail)
    run(paths, "limit", "code", "none")
    run(paths, "sweep")
    assert mail == [] and sent_of(notices, "000002") == [queues.LAPSED]
    monkeypatch.setattr(queues, "RENEW_QUIET", timedelta(0))
    run(paths, "sweep")
    run(paths, "sweep")
    assert "000002 code: ready again" in [subject for _, subject, _ in mail]


def test_a_failed_first_mail_then_crowded_out_is_told_with_the_plain_words(paths: queues.Paths, real: None, mail: list[tuple[str, str, str]], monkeypatch: pytest.MonkeyPatch) -> None:
    run(paths, "limits", "on")
    run(paths, "limit", "code", "1")
    switch(paths, "code")
    assert mail == []
    monkeypatch.setattr(queues, "send_mail", lambda address, subject, body, low=False, **kwargs: False)
    run(paths, "limit", "code", "none")
    run(paths, "limit", "code", "1")
    run(paths, "sweep")
    monkeypatch.setattr(queues, "send_mail", lambda address, subject, body, low=False, **kwargs: mail.append((address, subject, body)) or True)
    run(paths, "limit", "code", "none")
    run(paths, "sweep")
    run(paths, "sweep")
    assert "000002 code: ready" in [subject for _, subject, _ in mail] and not any("again" in subject for _, subject, _ in mail)


def test_a_voided_todo_record_whose_item_may_start_is_told_with_the_plain_words(paths: queues.Paths, real: None, mail: list[tuple[str, str, str]]) -> None:
    switch(paths, "code")
    mail.clear()
    notices = queues.Notices(paths.out / "notices.jsonl")
    for notice in notices.read().values():
        notices.write(dataclasses.replace(notice, sent=queues.VOID, told=None))
    run(paths, "sweep")
    run(paths, "sweep")
    assert "000002 code: ready" in [subject for _, subject, _ in mail]


def test_a_voided_publish_done_record_is_never_owed_again(paths: queues.Paths) -> None:
    notices = queues.Notices(paths.out / "notices.jsonl")
    notice  = queues.Notice("20261203000007", "publish-done", "", queues.VOID, "arch/coord-release")
    notices.write(notice)
    load(paths)._owe()
    assert notices.read()[notice.key].sent == queues.VOID


def test_after_a_push_a_first_notice_says_so_and_a_renewal_does_not(paths: queues.Paths, real: None, mail: list[tuple[str, str, str]]) -> None:
    stamp   = "2026-12-17T10:00:00+08:00"
    paths.out.mkdir(parents=True, exist_ok=True)
    paths.moves.write_text(queues.Move(stamp, "20261203000002", "code-todo", "code-todo", "x", queues.BY_PUSH).to_json() + "\n", encoding="utf-8")
    notices = queues.Notices(paths.out / "notices.jsonl")
    first   = queues.Notice("20261203000002", "code-todo", stamp, None, "arch/coord-macs")
    notices.write(first)
    load(paths)._deliver(notices, first)
    assert mail[-1][1] == "000002 code: ready (the human pushed it)"
    again = dataclasses.replace(first, sent=None, told=stamp)
    notices.write(again)
    load(paths)._deliver(notices, again)
    assert mail[-1][1] == "000002 code: ready again" and "pushed" not in mail[-1][2]


def test_a_record_without_told_lapses_and_renews(paths: queues.Paths, real: None, monkeypatch: pytest.MonkeyPatch) -> None:
    sent    = "2026-12-17T10:00:00+08:00"
    notices = queues.Notices(paths.out / "notices.jsonl")
    old     = queues.Notice("20261203000002", "code-todo", "", sent, "arch/coord-macs")
    notices.write(old)
    run(paths, "limits", "on")
    run(paths, "limit", "code", "0")
    switch(paths, "code")
    load(paths)._owe()
    assert notices.read()[old.key] == dataclasses.replace(old, sent=queues.LAPSED, told=sent)
    monkeypatch.setattr(queues, "RENEW_QUIET", timedelta(0))
    run(paths, "limit", "code", "none")
    load(paths)._owe()
    renewed = notices.read()[old.key]
    assert renewed.sent not in (None, queues.LAPSED, queues.VOID) and renewed.sent != sent and renewed.told == renewed.sent


def test_a_new_arrival_gets_a_fresh_notice_not_a_renewal(paths: queues.Paths, real: None, mail: list[tuple[str, str, str]]) -> None:
    sent    = "2026-12-17T10:00:00+08:00"
    notices = queues.Notices(paths.out / "notices.jsonl")
    old     = queues.Notice("20261203000002", "code-todo", "", sent, "arch/coord-macs")
    notices.write(old)
    arrival = "2026-12-17T11:00:00+08:00"
    paths.moves.write_text(queues.Move(arrival, "20261203000002", "review-code-todo", "code-todo", "x", queues.BY_MOVE).to_json() + "\n", encoding="utf-8")
    switch(paths, "code")
    load(paths)._owe()
    assert notices.read()[old.key].sent == sent
    assert "000002 code: ready" in [subject for _, subject, _ in mail]
    assert not [subject for _, subject, _ in mail if "again" in subject]


def test_a_freed_place_tells_a_crowded_out_item_again(paths: queues.Paths, real: None, mail: list[tuple[str, str, str]], monkeypatch: pytest.MonkeyPatch) -> None:
    notices = told_then_crowded_out(paths, mail)
    assert sent_of(notices, "000002") == [queues.LAPSED]
    monkeypatch.setattr(queues, "RENEW_QUIET", timedelta(0))
    load(paths).finish("000001")
    run(paths, "sweep")
    run(paths, "sweep")
    assert ("arch/coord-code", "000003 code: ready again") in [(address, subject) for address, subject, _ in mail]


def test_a_macs_items_no_bli_name_flag_goes_to_coord_macs(paths: queues.Paths, real: None, mail: list[tuple[str, str, str]]) -> None:
    write_item(paths.backlog, "20261203000093", "Macs worked", "imp, macs, code-doing")
    flag_move(paths, "20261203000093", "2026-12-09-100000+1100-engineer-7")
    assert run(paths, "stalls") == 0
    assert [(each[0], each[1]) for each in flags(mail)] == [("arch/coord-macs", "000093 agent engineer-7 has no bli- name")]


def test_a_voided_first_notice_after_a_push_still_says_so_when_it_is_sent_again(paths: queues.Paths, real: None, mail: list[tuple[str, str, str]]) -> None:
    stamp   = "2026-12-17T10:00:00+08:00"
    paths.out.mkdir(parents=True, exist_ok=True)
    paths.moves.write_text(queues.Move(stamp, "20261203000002", "code-todo", "code-todo", "x", queues.BY_PUSH).to_json() + "\n", encoding="utf-8")
    notices = queues.Notices(paths.out / "notices.jsonl")
    voided  = queues.Notice("20261203000002", "code-todo", stamp, queues.VOID, "arch/coord-macs")
    notices.write(voided)
    switch(paths, "code")
    assert "000002 code: ready (the human pushed it)" in [subject for _, subject, _ in mail]


@pytest.mark.parametrize("status", ["done", "dropped"])
def test_a_closed_item_refuses_split_and_move(paths: queues.Paths, status: str) -> None:
    write_item(paths.backlog, "20261203000070", "Closed", "bug, macs, miha", status=status)
    before = {file.name: file.read_text(encoding="utf-8") for file in paths.backlog.glob("*.md")}
    with pytest.raises(queues.QueueError, match=f"000070 is {status}: reopen it first.*or file a new item"):
        load(paths).split("000070", ["macs", "miha"])
    with pytest.raises(queues.QueueError, match=f"000070 is {status}: reopen it first"):
        load(paths).move("000070", "code-todo")
    assert {file.name: file.read_text(encoding="utf-8") for file in paths.backlog.glob("*.md")} == before


def test_a_move_to_switch_over_done_still_closes_an_open_item(paths: queues.Paths) -> None:
    write_item(paths.backlog, "20261203000071", "Open", "bug, macs, install-done")
    switch(paths, "switch-over", word="advance")
    load(paths).move("000071", "switch-over-done", "going live", True)
    assert load(paths)._find("000071").status == "done"


@pytest.mark.parametrize("status", ["done", "dropped"])
def test_start_of_a_closed_item_with_a_stale_todo_tag_is_refused(paths: queues.Paths, status: str) -> None:
    write_item(paths.backlog, "20261203000073", "Closed", "bug, macs, code-todo", status=status)
    before = {file.name: file.read_text(encoding="utf-8") for file in paths.backlog.glob("*.md")}
    with pytest.raises(queues.QueueError, match=f"000073 is {status}: reopen it first"):
        load(paths).start("000073")
    assert {file.name: file.read_text(encoding="utf-8") for file in paths.backlog.glob("*.md")} == before


def move_lines(paths: queues.Paths) -> list[dict[str, str]]:
    return [json.loads(line) for line in paths.moves.read_text(encoding="utf-8").splitlines()] if paths.moves.exists() else []


@pytest.mark.parametrize("doing", ["review-design-doing", "code-doing"])
def test_pausing_an_item_in_a_doing_moves_it_to_that_stages_to_do_in_one_step(paths: queues.Paths, real: None, doing: str) -> None:
    write_item(paths.backlog, "20261203000080", "Working", f"imp, arch, {doing}", priority="medium")
    stage = doing.removesuffix("-doing")
    answer = load(paths).pause("000080", False)
    assert answer == f"000080: paused\n000080: {doing} → {stage}-todo"
    assert {f"{stage}-todo", "pause"} <= set(tags_of(paths, "000080")) and doing not in tags_of(paths, "000080")
    [line] = [each for each in move_lines(paths) if each["to"] == f"{stage}-todo"]
    assert line["from"] == doing and line["by"] == queues.BY_MOVE


def test_a_paused_item_freed_from_a_doing_is_never_listed_to_start(paths: queues.Paths, real: None) -> None:
    write_item(paths.backlog, "20261203000080", "Working", "imp, arch, code-doing", priority="medium")
    load(paths).pause("000080", False)
    assert "000080" not in load(paths).next("code", True)


def test_lifting_a_pause_leaves_the_item_in_its_to_do(paths: queues.Paths, real: None) -> None:
    write_item(paths.backlog, "20261203000080", "Working", "imp, arch, code-doing", priority="medium")
    load(paths).pause("000080", False)
    before = move_lines(paths)
    assert load(paths).pause("000080", True) == "000080: unpaused"
    assert "code-todo" in tags_of(paths, "000080") and "pause" not in tags_of(paths, "000080") and move_lines(paths) == before


def test_pausing_a_parent_or_an_item_in_an_off_stage_moves_nothing(paths: queues.Paths, real: None) -> None:
    write_item(paths.backlog, "20261203000080", "Parent", "imp, arch, code-doing", priority="medium")
    write_item(paths.backlog, "20261203000081", "Child", "imp, arch, code-todo, parent-000080", priority="medium")
    write_item(paths.backlog, "20261203000082", "Off", "imp, arch, review-code-doing", priority="medium")
    switched_off(paths, "review-code")
    assert load(paths).pause("000080", False) == "000080: paused"
    assert "stage review-code is off" in load(paths).pause("000082", False)
    assert "code-doing" in tags_of(paths, "000080") and "review-code-doing" in tags_of(paths, "000082")
    assert queues.column_breach(next(item for item in load(paths).items if item.id == "000082"), off=frozenset({"review-code"})) is None


def test_a_paused_item_is_refused_a_start_unless_forced(paths: queues.Paths, real: None) -> None:
    write_item(paths.backlog, "20261203000080", "Rests", "imp, arch, code-todo, pause", priority="top")
    with pytest.raises(queues.QueueError, match="paused: lift the pause first"):
        load(paths).move("000080", "code-doing")
    load(paths).move("000080", "code-doing", "the human said so", force=True)
    assert "code-doing" in tags_of(paths, "000080")


def test_paused_with_needs_human_in_a_doing_goes_to_its_to_do_and_flagged_alone_to_its_done(paths: queues.Paths) -> None:
    write_item(paths.backlog, "20261203000080", "Both", "imp, arch, code-doing, needs-human, pause")
    write_item(paths.backlog, "20261203000081", "Flag", "imp, arch, code-doing, needs-human")
    items = {item.id: item for item in load(paths).items}
    assert queues.column_breach(items["000080"]) == (queues.HELD_DOING, "code-todo")
    assert queues.column_breach(items["000081"]) == (queues.HELD_DOING, "code-done")
    assert queues.column_breach(dataclasses.replace(items["000080"], tags=("imp", "arch", "code-todo", "pause"))) is None


def test_pausing_an_already_paused_item_still_in_a_doing_moves_it(paths: queues.Paths, real: None) -> None:
    write_item(paths.backlog, "20261203000080", "By hand", "imp, arch, code-doing, pause", priority="medium")
    assert load(paths).pause("000080", False) == "000080: already paused\n000080: code-doing → code-todo"


def test_a_paused_parent_in_a_doing_is_no_column_breach(paths: queues.Paths) -> None:
    write_item(paths.backlog, "20261203000080", "Parent", "imp, arch, code-doing, pause")
    write_item(paths.backlog, "20261203000081", "Child", "imp, arch, code-todo, parent-000080")
    queue = load(paths)
    parent = next(item for item in queue.items if item.id == "000080")
    assert queues.column_breach(parent) == (queues.HELD_DOING, "code-todo")
    assert queues.column_breach(parent, parent=queue.is_parent(parent)) is None
    assert queue.rest_held() == ""


def test_a_paused_item_in_a_batch_stage_is_refused_a_batch_start_too(paths: queues.Paths, real: None) -> None:
    write_item(paths.backlog, "20261203000080", "Rests", "imp, arch, code-todo, pause", priority="top")
    with pytest.raises(queues.QueueError, match="paused"):
        load(paths)._move("000080", "code-doing", queues.BY_BATCH)


def test_the_sweep_moves_a_hand_set_pause_out_of_a_doing_and_leaves_an_unpaused_item(paths: queues.Paths, real: None) -> None:
    write_item(paths.backlog, "20261203000080", "By hand", "imp, arch, code-doing, pause", priority="medium")
    write_item(paths.backlog, "20261203000081", "Lifted", "imp, arch, code-doing", priority="medium")
    assert load(paths).rest_held() == "000080: code-doing → code-todo"
    assert "code-todo" in tags_of(paths, "000080") and "code-doing" in tags_of(paths, "000081")
    [line] = [each for each in move_lines(paths) if each["to"] == "code-todo" and each["by"] == queues.BY_SWEEP]
    assert line["from"] == "code-doing"


def test_wait_on_holds_an_item_in_a_doing_until_the_target_is_installed(paths: queues.Paths, real: None) -> None:
    write_item(paths.backlog, "20261203000080", "Waits", "imp, arch, code-doing", priority="medium")
    write_item(paths.backlog, "20261203000081", "Target", "imp, arch, code-todo", priority="medium")
    assert load(paths).wait_on("000080", "000081", False) == "000080: waits on 000081\n000080: code-doing → code-todo"
    assert "waits-on-000081" in tags_of(paths, "000080")
    queue = load(paths)
    item  = next(each for each in queue.items if each.id == "000080")
    assert queues.is_held(item) and queues.waits_on(item) == ("000081",) and "(waiting on 000081)" in queue._mark(item)
    assert item not in queue.ready("code")
    assert "000080" in queue.wait_on(None, None, False)
    assert load(paths).wait_on("000080", "000081", False).startswith("000080: already waits on 000081")
    with pytest.raises(queues.QueueError, match="waits on 000081"):
        load(paths)._move("000080", "code-doing", queues.BY_MOVE)
    assert load(paths)._move("000080", "code-doing", queues.BY_FORCE)


def test_wait_on_refuses_what_makes_no_sense(paths: queues.Paths, real: None) -> None:
    write_item(paths.backlog, "20261203000080", "A", "imp, arch, code-todo", priority="medium")
    write_item(paths.backlog, "20261203000081", "B", "imp, arch, code-todo", priority="medium")
    write_item(paths.backlog, "20261203000082", "Done", "imp, arch, install-done", priority="medium")
    write_item(paths.backlog, "20261203000083", "Closed", "imp, arch", status="done")
    write_item(paths.backlog, "20261203000084", "Parent", "imp, arch, code-todo", priority="medium")
    write_item(paths.backlog, "20261203000085", "Child", "imp, arch, code-todo, parent-000084", priority="medium")
    queue = load(paths)
    for ident, target, text in (("000080", "000080", "itself"), ("000080", "000082", "installed already"), ("000083", "000081", "nothing to hold"), ("000084", "000081", "split parent"), ("000080", None, "name the item")):
        with pytest.raises(queues.QueueError, match=text):
            queue.wait_on(ident, target, False)
    queue.wait_on("000080", "000081", False)
    with pytest.raises(queues.QueueError, match="cycle"):
        load(paths).wait_on("000081", "000080", False)


def test_wait_on_clear_lifts_one_or_all(paths: queues.Paths, real: None) -> None:
    write_item(paths.backlog, "20261203000080", "A", "imp, arch, code-todo, waits-on-000081, waits-on-000082", priority="medium")
    write_item(paths.backlog, "20261203000081", "B", "imp, arch, code-todo", priority="medium")
    write_item(paths.backlog, "20261203000082", "C", "imp, arch, code-todo", priority="medium")
    assert load(paths).wait_on("000080", "000081", True) == "000080: no longer waits"
    assert tags_of(paths, "000080").count("waits-on-000082") == 1 and "waits-on-000081" not in tags_of(paths, "000080")
    assert load(paths).wait_on("000080", "000081", True) == "000080: does not wait on 000081"
    assert load(paths).wait_on("000080", None, True) == "000080: no longer waits"
    assert load(paths).wait_on("000080", None, True) == "000080: waits on nothing"
    assert load(paths).wait_on(None, None, False) == "nothing waits on another item"


def test_the_sweep_clears_a_wait_when_the_target_is_installed_dropped_or_missing(paths: queues.Paths, real: None) -> None:
    write_item(paths.backlog, "20261203000080", "A", "imp, arch, code-todo, waits-on-000081, waits-on-000082, waits-on-000083, waits-on-000084", priority="medium")
    write_item(paths.backlog, "20261203000081", "Installed", "imp, arch, install-done", priority="medium")
    write_item(paths.backlog, "20261203000082", "Published", "imp, arch, publish-done", priority="medium")
    write_item(paths.backlog, "20261203000083", "Dropped", "imp, arch", status="dropped")
    assert load(paths).clear_waits().splitlines()[:3] == ["000080: no longer waits on 000081: installed", "000080: no longer waits on 000083: dropped", "000080: no longer waits on 000084: no such item"]
    assert tags_of(paths, "000080").count("waits-on-000082") == 1 and "waits-on-000081" not in tags_of(paths, "000080")
    assert load(paths).clear_waits() == ""


def test_the_sweep_moves_a_hand_set_wait_out_of_a_doing(paths: queues.Paths, real: None) -> None:
    write_item(paths.backlog, "20261203000080", "A", "imp, arch, code-doing, waits-on-000081", priority="medium")
    write_item(paths.backlog, "20261203000081", "B", "imp, arch, code-todo", priority="medium")
    assert load(paths).rest_held() == "000080: code-doing → code-todo"


@pytest.mark.parametrize("stage", ["analyse", "code", "build-release"])
def test_every_stage_skips_a_waiting_item_alike(paths: queues.Paths, stage: str) -> None:
    write_item(paths.backlog, "20261203000080", "Waits", f"imp, arch, {stage}-todo, waits-on-000081", priority="top")
    write_item(paths.backlog, "20261203000081", "Target", "imp, arch, install-todo", priority="top")
    queue = load(paths)
    assert not [each for each in queue.ready(stage) if each.id == "000080"]
    assert not [each for each in queue.startable(stage) if each.id == "000080"]
    assert not [each for each in queue.idle_ready(stage) if each.id == "000080"]
    assert "000080" not in queue.next(stage)


def test_a_push_names_the_wait_and_a_clear_by_hand_works_for_a_gone_target(paths: queues.Paths, real: None) -> None:
    write_item(paths.backlog, "20261203000080", "Waits", "imp, arch, code-done, waits-on-000099, needs-human", priority="top")
    with pytest.raises(queues.QueueError, match=r"held \(waiting on the human, waiting on 000099\)"):
        load(paths).push("000080", "")
    assert load(paths).wait_on("000080", "000099", True) == "000080: no longer waits"


def test_the_sweep_says_closed_for_a_closed_target_and_holds_for_a_shared_id(paths: queues.Paths, real: None) -> None:
    write_item(paths.backlog, "20261203000080", "A", "imp, arch, code-todo, waits-on-000081, waits-on-000082", priority="medium")
    write_item(paths.backlog, "20261203000081", "Closed", "imp, arch", status="done")
    write_item(paths.backlog, "20261203000082", "Open", "imp, arch, code-todo", priority="medium")
    write_item(paths.backlog, "20261204000082", "Shared", "imp, arch, install-done", priority="medium")
    assert load(paths).clear_waits().splitlines()[0] == "000080: no longer waits on 000081: closed"
    assert "waits-on-000082" in tags_of(paths, "000080")


def test_a_wait_cycle_through_a_third_item_is_refused_and_a_seen_item_is_not_walked_twice(paths: queues.Paths, real: None) -> None:
    write_item(paths.backlog, "20261203000080", "A", "imp, arch, code-todo", priority="medium")
    write_item(paths.backlog, "20261203000081", "B", "imp, arch, code-todo, waits-on-000082, waits-on-000083", priority="medium")
    write_item(paths.backlog, "20261203000082", "C", "imp, arch, code-todo, waits-on-000083", priority="medium")
    write_item(paths.backlog, "20261203000083", "D", "imp, arch, code-todo, waits-on-000080", priority="medium")
    with pytest.raises(queues.QueueError, match="cycle"):
        load(paths).wait_on("000080", "000081", False)


def test_a_diamond_of_waits_is_no_cycle_and_walks_a_shared_item_once(paths: queues.Paths, real: None) -> None:
    write_item(paths.backlog, "20261203000080", "A", "imp, arch, code-todo", priority="medium")
    write_item(paths.backlog, "20261203000081", "B", "imp, arch, code-todo, waits-on-000082, waits-on-000083", priority="medium")
    write_item(paths.backlog, "20261203000082", "C", "imp, arch, code-todo, waits-on-000083", priority="medium")
    write_item(paths.backlog, "20261203000083", "D", "imp, arch, code-todo", priority="medium")
    assert load(paths).wait_on("000080", "000081", False) == "000080: waits on 000081"


def test_a_by_hand_item_waits_it_is_not_idle_and_next_marks_it_113414(paths: queues.Paths) -> None:
    write_item(paths.backlog, "20261203000090", "Held", "imp, by-hand, arch, code-todo")
    write_item(paths.backlog, "20261203000091", "Free", "imp, arch, code-todo")
    run(paths, "limit", "code", "none")
    queue = load(paths)
    ours  = lambda items: [item.id for item in items if item.id in ("000090", "000091")]
    assert ours(queue.idle_ready("code")) == ["000091"]
    assert ours(queue.idle_ready("code", with_by_hand=True)) == ["000090", "000091"]
    assert queues.BY_HAND_NEXT in queue.next("code")


def test_a_lifted_wait_writes_the_pin_note_and_the_item_is_ready_113414(paths: queues.Paths, real: None) -> None:
    write_item(paths.backlog, "20261203000085", "A", "imp, arch, code-todo, waits-on-000086", priority="medium")
    write_item(paths.backlog, "20261203000086", "Installed", "imp, arch, install-done", priority="medium")
    assert "000085" not in [item.id for item in load(paths).ready("code")]
    load(paths).clear_waits()
    queue = load(paths)
    assert "000085" in [item.id for item in queue.ready("code")]
    assert queues.PIN_NOTE in queue._find("000085").path.read_text(encoding="utf-8")


def test_the_by_hand_item_stays_in_stalls_113414(paths: queues.Paths) -> None:
    write_item(paths.backlog, "20261203000087", "Held", "imp, by-hand, arch, code-todo")
    queue = load(paths)
    assert "000087" not in [item.id for item in queue.idle_ready("code")]  # fixture items share the stage
    assert "000087" in [item.id for item in queue.idle_ready("code", with_by_hand=True)]


def test_release_check_passes_the_tree_that_the_tester_recorded_164849(paths: queues.Paths) -> None:
    write_item(paths.backlog, "20261203000164", "Released", "enh, arch, build-release-todo", priority="immediate")
    assert load(paths).tested("000164", fid("c1"), fid("t1")).startswith(f"000164: tested {fid('c1')[:9]}")
    assert load(paths).release_check("000164", fid("c2"), fid("t1").upper()) == f"000164: {fid('c2')[:9]} has the tree that passed test"


def test_release_check_sends_back_another_tree_or_no_record_164849(paths: queues.Paths, fake: Path) -> None:
    write_item(paths.backlog, "20261203000165", "Changed", "enh, arch, build-release-todo", priority="immediate")
    with pytest.raises(queues.QueueError, match="no passing tree recorded"):
        load(paths).release_check("000165", fid("c"), fid("x"))
    load(paths).tested("000165", fid("d"), fid("a"))
    with pytest.raises(queues.QueueError, match=f"test passed tree {fid('a')[:9]}; sent back to build-test-todo"):
        load(paths).release_check("000165", fid("e"), fid("b"))
    assert any("build-test-todo" in call for call in calls(fake))
    assert "release check refused" in (paths.backlog / "20261203000165-slug.md").read_text(encoding="utf-8")


def test_the_tested_and_release_check_commands_run_from_the_command_line_164849(paths: queues.Paths) -> None:
    write_item(paths.backlog, "20261203000166", "Cli", "enh, arch, build-release-todo", priority="immediate")
    assert run(paths, "tested", "000166", fid("f"), fid("c")) == 0
    assert run(paths, "release-check", "000166", fid("g"), fid("c")) == 0


def test_release_check_counts_only_the_latest_tested_record_133027(paths: queues.Paths, fake: Path) -> None:
    write_item(paths.backlog, "20261203000167", "Retested", "enh, arch, build-release-todo", priority="immediate")
    load(paths).tested("000167", fid("a"), fid("ta"))
    load(paths).tested("000167", fid("b"), fid("tb"))
    assert load(paths).release_check("000167", fid("c"), fid("tb")).endswith("has the tree that passed test")
    with pytest.raises(queues.QueueError, match=f"test passed tree {fid('tb')[:9]}; sent back to build-test-todo"):
        load(paths).release_check("000167", fid("d"), fid("ta"))


def test_tested_and_release_check_refuse_a_short_or_odd_id_and_change_nothing_182504(paths: queues.Paths, fake: Path) -> None:
    write_item(paths.backlog, "20261203000168", "Short", "enh, arch, build-release-todo", priority="immediate")
    for commit, tree in [("abc123", fid("t")), (fid("c"), fid("t")[:12]), ("g" * 40, fid("t")), (fid("c") + "0", fid("t"))]:
        with pytest.raises(queues.QueueError, match="is not a full id"):
            load(paths).tested("000168", commit, tree)
        with pytest.raises(queues.QueueError, match="is not a full id"):
            load(paths).release_check("000168", commit, tree)
    assert not paths.tested.exists()
    assert not any("build-test-todo" in call for call in calls(fake))
    assert "release check refused" not in (paths.backlog / "20261203000168-slug.md").read_text(encoding="utf-8")


def entrance_ids(paths: queues.Paths, capsys: pytest.CaptureFixture[str], stage: str = "code") -> tuple[int, str, str]:
    capsys.readouterr()
    code = run(paths, "next", stage, "--entrance")
    out, err = capsys.readouterr()
    return code, out, err


def test_next_entrance_prints_bare_ids_with_no_footer_or_sweep_line_134816(paths: queues.Paths, capsys: pytest.CaptureFixture[str]) -> None:
    run(paths, "entrance", "code", "none")
    paths.out.mkdir(parents=True, exist_ok=True)
    (paths.out / queues.CHECK_FILE).write_text("000001 looks behind\n", encoding="utf-8")
    capsys.readouterr()
    run(paths, "next", "code")
    assert "1 items look behind" in capsys.readouterr().out
    assert entrance_ids(paths, capsys) == (0, "000003\n000002\n", "")
    run(paths, "entrance", "code", "immediate")
    assert entrance_ids(paths, capsys) == (0, "000003\n", "")


def test_next_entrance_is_empty_when_none_is_admitted_134816(paths: queues.Paths, capsys: pytest.CaptureFixture[str]) -> None:
    run(paths, "entrance", "code", "ubermax")
    assert entrance_ids(paths, capsys) == (0, "\n", "")


def test_next_entrance_leaves_out_held_by_hand_parent_and_waiting_items_134816(paths: queues.Paths, capsys: pytest.CaptureFixture[str]) -> None:
    run(paths, "entrance", "code", "none")
    write_item(paths.backlog, "20261203000011", "Paused", "enh, arch, code-todo, pause")
    write_item(paths.backlog, "20261203000012", "Flagged", "enh, arch, code-todo, needs-human")
    write_item(paths.backlog, "20261203000013", "ByHand", "enh, arch, code-todo, by-hand")
    write_item(paths.backlog, "20261203000014", "Waiter", "enh, arch, code-todo, waits-on-000002")
    write_item(paths.backlog, "20261203000015", "Parent", "enh, arch, code-todo")
    write_item(paths.backlog, "20261203000016", "Child", "enh, arch, code-doing, parent-000015")
    assert entrance_ids(paths, capsys)[1].split() == ["000003", "000002"]


def test_next_entrance_ignores_the_limit_134816(paths: queues.Paths, capsys: pytest.CaptureFixture[str]) -> None:
    run(paths, "entrance", "code", "none")
    run(paths, "limits", "on")
    run(paths, "limit", "code", "0")
    assert load(paths).next("code") == "nothing may start in code"
    assert entrance_ids(paths, capsys)[1].split() == ["000003", "000002"]


def test_next_entrance_fails_for_a_queue_that_is_off_134816(paths: queues.Paths, capsys: pytest.CaptureFixture[str]) -> None:
    run(paths, "active", "code", "off")
    code, out, err = entrance_ids(paths, capsys)
    assert code == 1 and out == "" and "code is off" in err


def test_next_entrance_prints_no_sweep_line_when_the_sweep_is_down_134816(paths: queues.Paths, capsys: pytest.CaptureFixture[str]) -> None:
    run(paths, "entrance", "code", "none")
    paths.out.mkdir(parents=True, exist_ok=True)
    (paths.out / queues.SWEEP_FILE).write_text(json.dumps({"time": (datetime.now().astimezone() - timedelta(hours=3)).isoformat(timespec="seconds")}), encoding="utf-8")
    capsys.readouterr()
    run(paths, "next", "code")
    assert "sweep loop is down" in capsys.readouterr().out
    assert entrance_ids(paths, capsys) == (0, "000003\n000002\n", "")


def test_next_refuses_all_and_entrance_together_134816(paths: queues.Paths) -> None:
    with pytest.raises(SystemExit) as stop:
        run(paths, "next", "code", "--all", "--entrance")
    assert stop.value.code == 2


def test_the_no_build_tag_sits_after_small_and_before_the_repos() -> None:
    assert backlog.order_tags(["macs", "no-build", "small", "ux", "code-todo", "bug"]) == ["bug", "ux", "small", "no-build", "macs", "code-todo"]


def test_a_no_build_item_skips_build_test_and_build_release_143521(paths: queues.Paths) -> None:
    write_item(paths.backlog, "20261203000601", "Docs", f"job, review-code-done, {backlog.NO_BUILD}")
    write_item(paths.backlog, "20261203000602", "Docs small", f"job, test-done, {backlog.NO_BUILD}, {backlog.SMALL}")
    items = {each.id: each for each in load(paths).items}
    assert queues.following(items["000601"], "review-code") == "test"
    assert queues.following(items["000601"], "regression") == "publish"
    assert queues.following(items["000601"], "test") == "review-test"
    assert queues.following(items["000602"], "test") == "regression"
    assert queues.preceding(items["000601"], "test") == "review-code"
    assert queues.preceding(items["000601"], "publish") == "regression"
    assert queues.following(items["000008"], "review-code") == "build-test"


def test_a_no_build_item_is_sent_back_to_test_never_to_a_build_stage_143521(paths: queues.Paths) -> None:
    write_item(paths.backlog, "20261203000603", "Docs", f"job, review-test-doing, {backlog.NO_BUILD}")
    item = next(each for each in load(paths).items if each.id == "000603")
    assert queues.sent_back_to(item, "review-test") == "test"
    assert queues.sent_back_to(item, "publish") == "test"
    assert queues.sent_back_to(item, "review-code") == "code"


def test_a_full_item_is_sent_back_as_before_143521(paths: queues.Paths) -> None:
    item = next(each for each in load(paths).items if each.id == "000008")
    assert queues.sent_back_to(item, "review-test") == "test" and queues.sent_back_to(item, "publish") == "build-release"


def test_build_none_adds_the_tag_with_a_plan_note_and_full_removes_it_143521(paths: queues.Paths, fake: Path) -> None:
    assert load(paths).build("000002", "none", "scripts only") == "000002: build none"
    assert calls(fake) == ["20261203000002 --set enh no-build macs code-todo"]
    assert "build none: scripts only" in (paths.backlog / "20261203000002-slug.md").read_text(encoding="utf-8")
    write_item(paths.backlog, "20261203000021", "Docs", "enh, no-build, macs, code-todo")
    assert load(paths).build("000021", "none", "") == "000021: already no build"
    assert load(paths).build("000021", "full", "") == "000021: build full"
    assert calls(fake)[-1] == "20261203000021 --set enh macs code-todo"
    assert load(paths).build("000002", "full", "") == "000002: already full build"
    with pytest.raises(queues.QueueError, match="none or full"):
        load(paths).build("000002", "some", "")


def test_build_runs_from_the_command_line_143521(paths: queues.Paths, fake: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert run(paths, "build", "000002", "none", "--note", "docs") == 0
    assert "000002: build none" in capsys.readouterr().out
    with pytest.raises(SystemExit):
        run(paths, "build", "000002", "some")


def test_release_check_sends_a_no_build_item_to_test_todo_and_a_full_one_to_build_test_todo_143521(paths: queues.Paths, fake: Path) -> None:
    write_item(paths.backlog, "20261203000611", "Docs", f"enh, arch, publish-todo, {backlog.NO_BUILD}", priority="immediate")
    write_item(paths.backlog, "20261203000612", "Code", "enh, arch, build-release-todo", priority="immediate")
    load(paths).tested("000611", fid("d"), fid("a"))
    load(paths).tested("000612", fid("d"), fid("a"))
    with pytest.raises(queues.QueueError, match="sent back to test-todo"):
        load(paths).release_check("000611", fid("e"), fid("b"))
    with pytest.raises(queues.QueueError, match="sent back to build-test-todo"):
        load(paths).release_check("000612", fid("e"), fid("b"))
    assert any("test-todo" in call and "build-test" not in call for call in calls(fake))


def test_a_failure_at_review_test_or_publish_sends_a_no_build_item_to_test_todo_143521(paths: queues.Paths, real: None) -> None:
    write_item(paths.backlog, "20261203000613", "Docs", f"imp, review-test-doing, {backlog.NO_BUILD}")
    write_item(paths.backlog, "20261203000614", "Docs", f"imp, publish-doing, {backlog.NO_BUILD}")
    assert load(paths).send_back("000613").splitlines()[0] == "000613: review-test-doing → test-todo"
    assert load(paths).send_back("000614").splitlines()[0] == "000614: publish-doing → test-todo"


def test_a_no_build_send_back_walks_back_past_an_off_stage_and_lands_where_it_skips_143521(paths: queues.Paths, real: None) -> None:
    write_item(paths.backlog, "20261203000615", "Docs", f"imp, review-test-doing, {backlog.NO_BUILD}")
    switched_off(paths, "test")
    assert load(paths).send_back("000615").splitlines()[0] == "000615: review-test-doing → code-todo"


def test_a_no_build_item_is_not_left_behind_at_a_build_stage_143521(paths: queues.Paths) -> None:
    write_item(paths.backlog, "20261203000616", "Docs", f"imp, review-code-doing, {backlog.NO_BUILD}")
    item = next(each for each in load(paths).items if each.id == "000616")
    behind = load(paths)._left_behind(item, ("review-code", "doing"), "test", "todo")
    assert "build-test" not in behind and "build-release" not in behind
    assert queues.landing(item, "review-code", frozenset({"review-code"})) == "test"


@pytest.fixture
def archiving(paths: queues.Paths, monkeypatch: pytest.MonkeyPatch) -> list[tuple[str, bool]]:
    monkeypatch.setattr(queues, "RETIRE_AFTER_MOVE", True)
    monkeypatch.setattr(queues.queue_retire, "microspaces", lambda root: {})
    seen: list[tuple[str, bool]] = []

    def archive(folder: Path, stamp: str, undo: bool = False) -> None:
        seen.append((stamp, undo))
        source, target = (folder / "z_archive", folder) if undo else (folder, folder / "z_archive")
        target.mkdir(exist_ok=True)
        found = next(source.glob(f"{stamp}-*.md"))
        found.rename(target / found.name)

    monkeypatch.setattr(queues.backlog, "archive_with_pbl", archive)
    (paths.backlog.parent / "designs").mkdir()
    (paths.backlog.parent / "designs" / "2026-12-03-000007-closed-design.md").write_text("[i](../product-backlog/20261203000007-slug.md)\n", encoding="utf-8")
    return seen


def test_a_close_only_records_that_its_archive_is_owed(paths: queues.Paths, fake: Path) -> None:
    load(paths).close("000008")
    assert queues.queue_archive.owed(paths.out) == ["000008"]
    assert (paths.backlog.parent / "designs" / "z_archive").exists() is False


def test_the_pass_archives_the_docs_and_file_of_a_closed_item(paths: queues.Paths, archiving: list, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(queues.queue_retire, "retire_branches", lambda repos, closed, host: [f"branches: {sorted(closed)} {host}"])
    docs  = paths.backlog.parent
    monkeypatch.setattr(queues.queue_archive, "link_files", lambda root: sorted(docs.rglob("*.md")))  # the test's docs folder is not under root/docs
    lines = load(paths).archive_pass(worktrees=True)
    assert archiving == [("20261203000007", False)] and lines == ["branches: ['000007'] True"]
    assert (docs / "designs" / "z_archive" / "2026-12-03-000007-closed-design.md").is_file()
    assert "](../../product-backlog/z_archive/20261203000007-slug.md)" in (docs / "designs" / "z_archive" / "2026-12-03-000007-closed-design.md").read_text(encoding="utf-8")


def test_the_pass_removes_worktrees_first_for_an_item_just_closed(paths: queues.Paths, archiving: list, monkeypatch: pytest.MonkeyPatch) -> None:
    queues.queue_archive.add_owed(paths.out, "000007")
    monkeypatch.setattr(queues.queue_retire, "retire_worktrees", lambda root, spaces, state: [f"state: {state('000007')} {state('000001')}", "left alone: x"])
    assert load(paths).archive_pass() == [f"state: {queues.queue_retire.STATE_FINISHED} None"]


def test_the_pass_does_nothing_with_retiring_off(paths: queues.Paths, archiving: list, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(queues, "RETIRE_AFTER_MOVE", False)
    assert load(paths).archive_pass() == [] and archiving == []


def test_a_failing_pass_is_a_line_and_never_a_failure(paths: queues.Paths, archiving: list, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(queues.queue_archive, "archive_closed", lambda *args, **kwargs: (_ for _ in ()).throw(RuntimeError("boom")))
    assert load(paths).archive_pass() == ["archive: failed: boom"]


def test_the_sweep_runs_the_pass_and_commits_what_moved(paths: queues.Paths, archiving: list, monkeypatch: pytest.MonkeyPatch) -> None:
    committed: list[list[Path]] = []
    monkeypatch.setattr(queues, "queue_commit", SimpleNamespace(commit=lambda moved, subject, out: committed.append(moved) or "queued: x"))
    out = load(paths).retire_sweep(datetime(2030, 1, 1).astimezone())
    assert archiving == [("20261203000007", False)] and "queued: x" in out and committed


def test_archive_closed_says_when_nothing_is_left(paths: queues.Paths, archiving: list) -> None:
    assert load(paths).archive_closed() == "nothing to archive\n"
    assert load(paths).archive_closed() == "nothing to archive\n" and archiving == [("20261203000007", False)]
    assert run(paths, "archive-closed") == 0


def test_restore_brings_back_the_file_and_sets_its_status(paths: queues.Paths, archiving: list, fake: Path) -> None:
    load(paths).archive_closed()
    out = load(paths).restore("20261203000007", "doing")
    assert out.splitlines()[0] == "000007: restored, status doing"
    assert archiving[-1] == ("20261203000007", True) and (paths.backlog / "20261203000007-slug.md").is_file()
    assert (paths.backlog.parent / "designs" / "2026-12-03-000007-closed-design.md").is_file()
    assert "20261203000007 --set doing" in calls(fake)


def test_restore_refuses_a_closed_status_and_an_item_not_archived(paths: queues.Paths, archiving: list) -> None:
    with pytest.raises(queues.QueueError, match="closed status"):
        load(paths).restore("000007", "done")
    with pytest.raises(queues.QueueError, match="no archived item 000007"):
        load(paths).restore("000007", "doing")
    assert run(paths, "restore", "000007", "--status", "doing") == 1


def test_the_close_path_takes_only_the_owed_ids(paths: queues.Paths, archiving: list) -> None:
    write_item(paths.backlog, "20261203000009", "Also closed", "job", status="done")
    queues.queue_archive.add_owed(paths.out, "000009")
    load(paths).archive_pass(only_owed=True)
    assert archiving == [("20261203000009", False)]
    assert queues.queue_archive.owed(paths.out) == []
    load(paths).archive_pass()
    assert archiving == [("20261203000009", False), ("20261203000007", False)]


def test_an_item_with_a_worktree_left_keeps_its_file(paths: queues.Paths, archiving: list, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(queues.queue_retire, "item_worktrees", lambda item, repos: [f"r/worktrees/bli-{item}-engineer"])
    lines = load(paths).archive_pass()
    assert archiving == [] and any("kept" in line and "000007" in line for line in lines)


def test_the_commit_names_the_index_when_a_file_moves(paths: queues.Paths, archiving: list, monkeypatch: pytest.MonkeyPatch) -> None:
    committed: list[list[Path]] = []
    monkeypatch.setattr(queues, "queue_commit", SimpleNamespace(commit=lambda moved, subject, out: committed.append(moved) or ""))
    load(paths).archive_pass()
    assert paths.backlog / "_index.md" in committed[0]
    committed.clear()
    load(paths).archive_pass()
    assert committed == []


def test_the_host_sweep_removes_worktrees_before_it_archives(paths: queues.Paths, archiving: list, monkeypatch: pytest.MonkeyPatch) -> None:
    order: list[str] = []
    monkeypatch.setattr(queues.queue_retire, "retire_worktrees", lambda root, spaces, state, started=None: order.append("worktrees") or [])
    monkeypatch.setattr(queues.queue_retire, "retire_branches", lambda repos, closed, host: [])
    monkeypatch.setattr(queues.Queues, "archive_pass", lambda self, worktrees=False, **kwargs: order.append("archive") or [])
    load(paths).retire_sweep(datetime(2030, 1, 1).astimezone(), worktrees=True)
    assert order == ["worktrees", "archive"]


def test_the_archive_closed_command_also_repairs_archived_files(paths: queues.Paths, archiving: list, monkeypatch: pytest.MonkeyPatch) -> None:
    seen: list[dict[str, bool]] = []
    monkeypatch.setattr(queues.Queues, "archive_pass", lambda self, **kwargs: seen.append(kwargs) or [])
    load(paths).archive_closed()
    assert seen == [{"repair": True}]


def test_a_full_pass_says_afresh_what_needs_a_person_and_a_close_adds_to_it(paths: queues.Paths, archiving: list, monkeypatch: pytest.MonkeyPatch) -> None:
    held = {"on": True}
    monkeypatch.setattr(queues.queue_retire, "item_worktrees", lambda item, repos: ["r/worktrees/bli-000007-engineer"] * held["on"])
    load(paths).archive_pass()
    [kept] = queues.queue_archive.read_problems(paths.out)
    assert kept.startswith("kept:") and "000007" in kept
    queues.queue_archive.add_owed(paths.out, "000007")
    load(paths).archive_pass(only_owed=True)
    assert queues.queue_archive.read_problems(paths.out) == [kept]
    held["on"] = False
    load(paths).archive_pass()
    assert queues.queue_archive.read_problems(paths.out) == []


def test_a_failed_pass_is_kept_for_the_check(paths: queues.Paths, archiving: list, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(queues.queue_archive, "archive_closed", lambda *args, **kwargs: (_ for _ in ()).throw(RuntimeError("boom")))
    load(paths).archive_pass()
    assert queues.queue_archive.read_problems(paths.out) == ["archive: failed: boom"]


def test_an_advance_close_keeps_the_lines_that_need_a_person(paths: queues.Paths, real: None, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(queues, "RETIRE_AFTER_MOVE", True)
    monkeypatch.setattr(queues.queue_retire, "microspaces", lambda root: {})
    monkeypatch.setattr(queues.queue_retire, "retire_item", lambda *args, **kwargs: ["archived: a", "refused: bli-000091-engineer: busy"])
    monkeypatch.setattr(queues.Queues, "archive_pass", lambda self, **kwargs: [])
    write_item(paths.backlog, "20261203000091", "Live", "job, arch, switch-over-doing")
    switch(paths, "switch-over", word="active")
    load(paths).finish("000091")
    assert run(paths, "advance", "switch-over", "on") == 0
    assert queues.queue_archive.read_problems(paths.out) == ["refused: bli-000091-engineer: busy"]


def test_a_close_does_not_list_a_file_held_by_its_own_active_agent(paths: queues.Paths, archiving: list, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(queues.queue_retire, "item_worktrees", lambda item, repos: ["r/worktrees/bli-000007-engineer"])
    queues.queue_archive.add_owed(paths.out, "000007")
    lines = load(paths).archive_pass(only_owed=True)
    assert any("kept" in line for line in lines)
    assert queues.queue_archive.read_problems(paths.out) == []


def caller(monkeypatch: pytest.MonkeyPatch, name: str) -> None:
    monkeypatch.setenv("MICA_AGENT", f"2026-12-22-010000+1100-{name}")


@pytest.mark.parametrize("stage, wrong", [("code-doing", "bli-000901-code-reviewer"), ("review-code-doing", "bli-000901-engineer"), ("design-doing", "bli-000901-engineer"), ("build-test-doing", "bli-000901-tester"), ("build-release-doing", "bli-000901-engineer")])
def test_a_wrong_role_may_not_move_the_stage_it_is_not_in(paths: queues.Paths, real: None, monkeypatch: pytest.MonkeyPatch, stage: str, wrong: str) -> None:
    write_item(paths.backlog, "20261203000901", "Wrong role", f"imp, arch, {stage}", priority="medium")
    caller(monkeypatch, wrong)
    with pytest.raises(queues.QueueError, match="may not move 000901: it is in .*mail your coordinator"):
        load(paths).move("000901", stage.replace("doing", "done"))


@pytest.mark.parametrize("stage, right", [("code-doing", "bli-000902-engineer-2"), ("review-code-doing", "bli-000902-code-reviewer"), ("build-release-doing", "bli-000902-publisher2"), ("review-test-doing", "test-reviewer-1"), ("code-doing", "coord-code"), ("code-doing", "lead-eng"), ("code-doing", "bli-000902-misk-publisher")])
def test_the_right_role_a_coordinator_or_an_unknown_role_may_move(paths: queues.Paths, real: None, monkeypatch: pytest.MonkeyPatch, stage: str, right: str) -> None:
    write_item(paths.backlog, "20261203000902", "Right role", f"imp, arch, {stage}", priority="medium")
    caller(monkeypatch, right)
    assert "→" in load(paths).move("000902", stage.replace("doing", "done"))


def test_a_reviewers_send_back_from_review_code_todo_and_a_forced_move_pass(paths: queues.Paths, real: None, monkeypatch: pytest.MonkeyPatch) -> None:
    write_item(paths.backlog, "20261203000903", "Send back", "imp, arch, review-code-todo", priority="medium")
    caller(monkeypatch, "bli-000903-code-reviewer")
    assert "code-todo" in load(paths).move("000903", "code-todo")
    write_item(paths.backlog, "20261203000904", "Forced", "imp, arch, code-doing", priority="medium")
    caller(monkeypatch, "bli-000904-code-reviewer")
    assert "code-done" in load(paths).move("000904", "code-done", "why", force=True)


def test_a_wrong_role_mover_is_no_doer_and_no_reviewer(paths: queues.Paths, real: None) -> None:
    write_item(paths.backlog, "20261203000905", "History", "imp, arch, review-code-todo", priority="medium")
    logged(paths, "20261203000905", "code-doing", "code-done", "bli-000905-code-reviewer")
    logged(paths, "20261203000905", "review-code-doing", "review-code-done", "bli-000905-engineer")
    logged(paths, "20261203000905", "code-todo", "code-doing", "bli-000905-engineer")
    item = next(each for each in load(paths).items if each.id == "000905")
    assert load(paths).doers(item, "review-code") == {"bli-000905-engineer"}


def test_role_helpers_read_names() -> None:
    assert queues.item_role("bli-000906-engineer-2") == ("000906", "engineer")
    assert queues.item_role("bli-000906-misk-publisher") == ("000906", "misk-publisher")
    assert queues.item_role("test-reviewer-1") is None
    assert queues.role_ok("bli-000906-engineer", "regression")


def test_every_fill_start_role_is_in_the_role_table() -> None:
    import _queue_fill as queue_fill
    for stage, starts in queue_fill.STARTS.items():
        assert not starts.suffix or starts.suffix in queues.STAGE_ROLES[stage], stage


@pytest.mark.parametrize("stage, wrong", [("code-doing", "bli-000907-code-reviewer"), ("review-code-doing", "bli-000907-engineer")])
def test_pass_by_a_wrong_role_is_refused_and_leaves_the_stage_alone(paths: queues.Paths, real: None, monkeypatch: pytest.MonkeyPatch, stage: str, wrong: str) -> None:
    write_item(paths.backlog, "20261203000907", "Pass", f"imp, arch, {stage}", priority="medium")
    caller(monkeypatch, wrong)
    with pytest.raises(queues.QueueError, match="may not move 000907"):
        load(paths).finish("000907", "done")
    assert stage in next(each for each in load(paths).items if each.id == "000907").tags


def test_the_engineers_own_build_test_pass_is_allowed(paths: queues.Paths, real: None, monkeypatch: pytest.MonkeyPatch) -> None:
    write_item(paths.backlog, "20261203000908", "Built", "imp, arch, build-test-doing", priority="medium")
    caller(monkeypatch, "bli-000908-engineer")
    assert "build-test-done" in load(paths).finish("000908", "built")


def test_a_wrong_role_may_not_send_back_from_a_reviews_doing(paths: queues.Paths, real: None, monkeypatch: pytest.MonkeyPatch) -> None:
    write_item(paths.backlog, "20261203000909", "Back", "imp, arch, review-code-doing", priority="medium")
    caller(monkeypatch, "bli-000909-engineer")
    with pytest.raises(queues.QueueError, match="may not move 000909"):
        load(paths).send_back("000909", "no")


def test_a_tester_may_not_send_back_from_build_test_todo(paths: queues.Paths, real: None, monkeypatch: pytest.MonkeyPatch) -> None:
    write_item(paths.backlog, "20261203000910", "Tester back", "imp, arch, build-test-todo", priority="medium")
    caller(monkeypatch, "bli-000910-tester")
    with pytest.raises(queues.QueueError, match="may not move 000910"):
        load(paths).move("000910", "code-todo")


def test_release_check_by_a_caller_outside_build_release_gets_the_role_refusal(paths: queues.Paths, real: None, monkeypatch: pytest.MonkeyPatch) -> None:
    write_item(paths.backlog, "20261203000911", "Release", "imp, arch, build-release-doing", priority="medium")
    caller(monkeypatch, "bli-000911-engineer")
    with pytest.raises(queues.QueueError, match="may not move 000911"):
        load(paths).release_check("000911", fid("c"), fid("t"))
    caller(monkeypatch, "bli-000911-publisher")
    with pytest.raises(queues.QueueError, match="sent back to build-test-todo"):
        load(paths).release_check("000911", fid("c"), fid("t"))


def test_an_engineer_of_another_item_a_stage_outside_the_table_and_a_fill_move_pass(paths: queues.Paths, real: None, monkeypatch: pytest.MonkeyPatch) -> None:
    write_item(paths.backlog, "20261203000912", "Bundle member", "imp, arch, code-doing", priority="medium")
    caller(monkeypatch, "bli-000999-engineer")
    assert "code-done" in load(paths).move("000912", "code-done")
    write_item(paths.backlog, "20261203000913", "Regressing", "imp, arch, regression-doing", priority="medium")
    caller(monkeypatch, "bli-000913-engineer")
    assert "regression-done" in load(paths).move("000913", "regression-done")
    write_item(paths.backlog, "20261203000914", "Filled", "imp, arch, code-todo", priority="medium")
    caller(monkeypatch, "bli-000914-code-reviewer")
    assert "code-doing" in load(paths).start("000914", by=queues.BY_FILL)


@pytest.mark.parametrize("item, moves, queue, expected", [
    ("000915", [("code-doing", "code-done", "bli-000915-code-reviewer"), ("code-doing", "code-done", "bli-000915-engineer")], "review-code", {"bli-000915-engineer"}),
    ("000916", [("code-todo", "code-doing", "bli-000916-engineer"), ("review-code-doing", "review-code-done", "bli-000916-engineer")], "review-code", {"bli-000916-engineer"}),
    ("000918", [("code-todo", "code-doing", "bli-000918-misk-publisher")], "review-code", set()),
    ("000917", [("code-todo", "code-doing", "bli-000917-engineer"), ("review-code-doing", "review-code-done", "bli-000917-code-reviewer")], "review-code", {"bli-000917-engineer"})])
def test_doers_reads_the_recorded_histories_by_role(paths: queues.Paths, real: None, item: str, moves: list[tuple[str, str, str]], queue: str, expected: set[str]) -> None:
    write_item(paths.backlog, f"20261203{item}", "History", f"imp, arch, {queue}-todo", priority="medium")
    for source, target, who in moves:
        logged(paths, f"20261203{item}", source, target, who)
    assert load(paths).doers(next(each for each in load(paths).items if each.id == item), queue) == expected


def test_find_matches_by_id_without_resolving_any_path(paths: queues.Paths, monkeypatch: pytest.MonkeyPatch) -> None:
    for number in range(20):
        write_item(paths.backlog, f"2026120300{number:04d}", f"Item {number}", "bug, arch, code-todo")
    loaded = load(paths)
    resolved: list[Path] = []
    original = Path.resolve
    monkeypatch.setattr(Path, "resolve", lambda self, *args, **kwargs: resolved.append(self) or original(self, *args, **kwargs))
    assert loaded._find("000005").full_id == "20261203000005" and loaded._find("20261203000007").id == "000007"
    assert resolved == []


def test_find_still_finds_by_a_path_and_refuses_an_unknown_id(paths: queues.Paths) -> None:
    write_item(paths.backlog, "20261203000001", "One", "bug, arch, code-todo")
    loaded = load(paths)
    assert loaded._find(str(paths.backlog / "20261203000001-slug.md")).id == "000001"
    with pytest.raises(queues.QueueError, match="no item 999999"):
        loaded._find("999999")


def test_find_refuses_an_id_two_items_share(paths: queues.Paths) -> None:
    write_item(paths.backlog, "20261203000001", "One", "bug, arch, code-todo")
    write_item(paths.backlog, "20261204000001", "Two", "bug, arch, code-todo")
    with pytest.raises(queues.QueueError, match="more than one item"):
        load(paths)._find("000001")


def test_the_sweep_records_each_locked_steps_time(paths: queues.Paths, real: None) -> None:
    took: dict[str, float] = {}
    load(paths).sweep_writes([], took)
    assert set(took) == {"apply_facts", "pass_over_off", "clear_waits", "rest_held"}


def test_a_waiting_item_with_a_released_target_still_clears(paths: queues.Paths, real: None) -> None:
    write_item(paths.backlog, "20261203000001", "Waiting", f"bug, arch, code-todo, {queues.WAITS_ON}000002")
    write_item(paths.backlog, "20261203000002", "Gone", "bug, arch, code-todo", status="dropped")
    assert "no longer waits on 000002" in load(paths).clear_waits()
    assert load(paths).clear_waits() == ""


def test_a_long_wall_hold_is_logged_though_the_monotonic_one_is_short(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(queues, "HOLD_LOGGED", 3.0)
    lock = tmp_path / "queues.lock"
    with queues.Lock(lock, by="slept"):
        queues.HELD_WALL[lock] = time.time() - 962
    assert re.search(r" held 0\.\d\ds \(wall 16m0\ds\) pid=\d+ by=slept", (tmp_path / queues.WAITS_FILE).read_text(encoding="utf-8"))



def test_a_sweep_over_many_resting_and_waiting_items_none_due_reloads_and_resolves_nothing_per_item(paths: queues.Paths, real: None, monkeypatch: pytest.MonkeyPatch) -> None:
    # 200 items stand in for the design's 800: the counts, not the clock, show a per-item reload coming back
    write_item(paths.backlog, "20261203999999", "Target", "bug, arch, code-todo")
    for number in range(40):
        write_item(paths.backlog, f"2026120300{number:04d}", f"Resting {number}", "bug, arch, code-todo, pause")
    for number in range(18):
        write_item(paths.backlog, f"2026120301{number:04d}", f"Waiting {number}", f"bug, arch, code-todo, {queues.WAITS_ON}999999")
    for number in range(140):
        write_item(paths.backlog, f"2026120302{number:04d}", f"Plain {number}", "bug, arch, code-todo")
    queue    = load(paths)
    reloads: list[int] = []
    resolved: list[Path] = []
    original_reloaded = queues.Queues.reloaded
    original_resolve  = Path.resolve
    monkeypatch.setattr(queues.Queues, "reloaded", lambda self: reloads.append(1) or original_reloaded(self))
    monkeypatch.setattr(Path, "resolve", lambda self, *args, **kwargs: resolved.append(self) or original_resolve(self, *args, **kwargs))
    started = time.monotonic()
    assert queue.sweep_writes([]) == ""
    assert time.monotonic() - started < 1.0
    assert len(reloads) <= 10 and len(resolved) <= 1  # a fixed few (the lock wrapper reloads around each step), never one per item


def test_find_finds_an_item_by_a_bare_file_name(paths: queues.Paths, monkeypatch: pytest.MonkeyPatch) -> None:
    write_item(paths.backlog, "20261203000001", "One", "bug, arch, code-todo")
    write_item(paths.backlog, "20261203000002", "Two", "bug, arch, code-todo")
    monkeypatch.chdir(paths.backlog)
    assert load(paths)._find("20261203000002-slug.md").id == "000002"


def test_a_pause_set_after_the_sweep_began_is_seen_by_rest_held(paths: queues.Paths, real: None) -> None:
    write_item(paths.backlog, "20261203000080", "Late pause", "imp, arch, code-doing", priority="medium")
    queue = load(paths)
    write_item(paths.backlog, "20261203000080", "Late pause", "imp, arch, code-doing, pause", priority="medium")
    assert queue.rest_held() == "000080: code-doing → code-todo"


FIXTURE_CONTROLS = '''[regression]
open-for = "ubermax"
limit = "none"
notify = true
advance = true
batch = true
act-after = 5
tell-after = 20

[install]
open-for = "none"
limit = "none"
notify = true
advance = true
batch = true
act-after = 5
tell-after = 20

[human-review]
open-for = "none"
limit = "none"
notify = true
advance = true
active = false
act-after = 5
tell-after = 20

''' + "".join(f"[{stage}]\nact-after = {10 if stage in ('build-test', 'build-release') else 5}\ntell-after = 20\n\n" for stage in queues.QUEUES if stage not in ("regression", "install", "human-review")) + '''[stalls]
mail-budget = 30
mail-timeout = 10

[board]
floor = 55
heat-every = 60

[fill]
act-per-pass = 3
'''


def test_board_command_draws_and_beats_and_prints_nothing(paths: queues.Paths, capsys: pytest.CaptureFixture[str]) -> None:
    # 103504
    assert run(paths, "board") == 0
    assert capsys.readouterr().out == "" and (paths.out / "board.json").exists() and (paths.out / "backlog-board.html").exists()


def test_board_pass_with_no_reason_loads_no_items_and_prints_nothing(paths: queues.Paths, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    # 112554
    assert run(paths, "board") == 0
    monkeypatch.setattr(queues.Queues, "from_paths", classmethod(lambda cls, *args, **kwargs: pytest.fail("no items should load")))
    assert run(paths, "board") == 0
    assert capsys.readouterr().out == ""


def test_a_writer_asks_for_a_redraw_and_a_reader_does_not(paths: queues.Paths, fake: Path) -> None:
    # 112554
    folder = paths.out / "board-requests"
    assert run(paths, "show") == 0 and not folder.exists()
    assert run(paths, "priority", "000002", "low") == 0 and list(folder.glob("*"))


def test_the_next_board_pass_draws_a_request_and_clears_it(paths: queues.Paths) -> None:
    assert run(paths, "board") == 0
    (paths.out / "backlog-board.html").unlink()
    queues.queue_board.request(paths.out)
    assert run(paths, "board") == 0
    assert (paths.out / "backlog-board.html").exists() and not list((paths.out / "board-requests").glob("*"))


def test_a_missing_board_setting_stops_the_command_naming_key_and_file(paths: queues.Paths, capsys: pytest.CaptureFixture[str]) -> None:
    paths.controls.write_text(FIXTURE_CONTROLS.replace("floor = 55\n", ""), encoding="utf-8")
    assert run(paths, "board") == 1
    err = capsys.readouterr().err
    assert "floor" in err and "queues.toml" in err


def test_stalls_command_sends_nothing_and_beats_when_nothing_is_due(paths: queues.Paths, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    monkeypatch.setattr(queues, "send_mail", lambda *args, **kwargs: pytest.fail("no mail expected"))
    monkeypatch.setattr(queues.Queues, "flag_agents", lambda self, budget=None: [])
    monkeypatch.setattr(queues.Queues, "flag_stalls", lambda self, now, budget=None: [])
    assert run(paths, "stalls") == 0
    assert capsys.readouterr().out == "" and (paths.out / "stalls.json").exists()


def test_stalls_command_prints_a_notice_still_owed(paths: queues.Paths, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    monkeypatch.setattr(queues.Queues, "flag_agents", lambda self, budget=None: ["000001: mail to a/b failed; the flag for x is still owed"])
    monkeypatch.setattr(queues.Queues, "flag_stalls", lambda self, now, budget=None: [])
    run(paths, "stalls")
    assert "still owed" in capsys.readouterr().out


def test_a_missing_stalls_setting_stops_the_command_naming_key_and_file(paths: queues.Paths, capsys: pytest.CaptureFixture[str]) -> None:
    paths.controls.write_text(FIXTURE_CONTROLS.replace("mail-timeout = 10\n", ""), encoding="utf-8")
    assert run(paths, "stalls") == 1
    err = capsys.readouterr().err
    assert "mail-timeout" in err and "queues.toml" in err


def test_no_stalls_section_at_all_stops_the_command_naming_the_file(paths: queues.Paths, capsys: pytest.CaptureFixture[str]) -> None:
    paths.controls.write_text(FIXTURE_CONTROLS.split("[stalls]")[0], encoding="utf-8")
    assert run(paths, "stalls") == 1
    err = capsys.readouterr().err
    assert "mail-budget" in err and "queues.toml" in err


def test_the_mail_budget_starts_no_send_with_less_than_one_timeout_left() -> None:
    assert not queues.MailBudget(left=5.0, each=10.0).allows() and queues.MailBudget(left=10.0, each=10.0).allows()


def test_a_send_inside_the_budget_spends_its_time(monkeypatch: pytest.MonkeyPatch) -> None:
    seen: list[float | None] = []
    ticks = [100.0, 103.5]
    real  = queues.time.monotonic
    monkeypatch.setattr(queues, "send_mail", lambda address, subject, body, **kwargs: seen.append(kwargs["timeout"]) or True)
    monkeypatch.setattr(queues.time, "monotonic", lambda: ticks.pop(0) if ticks else real())
    budget = queues.MailBudget(left=30.0, each=10.0)
    assert budget.send("a/b", "s", "b") and seen == [10.0] and budget.left == 26.5


def one_stall(paths: queues.Paths, monkeypatch: pytest.MonkeyPatch) -> queues.Queues:
    from _queue_stalls import Stall
    paths.out.mkdir(parents=True, exist_ok=True)
    found = load(paths)
    monkeypatch.setattr(queues.Queues, "stalls", lambda self, now: [(Stall("20261203000001", "Alpha", "code", "doing", "2026-12-22T10:00:00+11:00", 7200.0, 600.0, 2), found._find("000001"))])
    return found


def test_112945_a_missing_fill_setting_mails_coord_code_and_the_pass_still_flags_a_stall(paths: queues.Paths, monkeypatch: pytest.MonkeyPatch, mail: list[tuple[str, str, str]]) -> None:
    paths.controls.write_text(FIXTURE_CONTROLS.replace("act-per-pass = 3\n", ""), encoding="utf-8")
    write_item(paths.backlog, "20261203000001", "Alpha", "bug, arch, code-doing")
    one_stall(paths, monkeypatch)
    monkeypatch.setattr(queues.Queues, "flag_agents", lambda self, budget=None: [])
    run(paths, "stalls")
    assert "arch/coord-code" in [address for address, _, _ in mail]
    assert any("act-per-pass" in body for _, _, body in mail)
    assert any(subject == "000001 stalled in code-doing" for _, subject, _ in mail)


def test_a_notice_held_back_for_want_of_budget_is_neither_recorded_nor_owed_and_goes_next_pass(paths: queues.Paths, monkeypatch: pytest.MonkeyPatch) -> None:
    found = one_stall(paths, monkeypatch)
    monkeypatch.setattr(queues, "send_mail", lambda *args, **kwargs: pytest.fail("no send without budget"))
    assert found.flag_stalls(datetime.now().astimezone(), queues.MailBudget(left=0.0, each=10.0)) == []
    assert not (paths.out / queues.STALLS_FILE).exists()
    sent: list[str] = []
    monkeypatch.setattr(queues, "send_mail", lambda address, subject, body, **kwargs: sent.append(subject) or True)
    assert found.flag_stalls(datetime.now().astimezone(), queues.MailBudget(left=30.0, each=10.0)) == []
    assert len(sent) == 1 and (paths.out / queues.STALLS_FILE).exists()


def test_a_send_that_times_out_is_reported_owed_and_not_recorded(paths: queues.Paths, monkeypatch: pytest.MonkeyPatch) -> None:
    found = one_stall(paths, monkeypatch)
    monkeypatch.setattr(queues, "send_mail", lambda *args, **kwargs: False)
    lines = found.flag_stalls(datetime.now().astimezone(), queues.MailBudget(left=30.0, each=10.0))
    assert len(lines) == 1 and queues.MAIL_OWED in lines[0] and not (paths.out / queues.STALLS_FILE).exists()


def test_each_stale_loop_file_sends_one_down_mail_per_outage(paths: queues.Paths, monkeypatch: pytest.MonkeyPatch) -> None:
    paths.out.mkdir(parents=True, exist_ok=True)
    old = (datetime.now().astimezone() - timedelta(minutes=10)).isoformat(timespec="seconds")
    for name in ("board.json", "stalls.json"):
        (paths.out / name).write_text(f'{{"time": "{old}"}}', encoding="utf-8")
    sent: list[str] = []
    monkeypatch.setattr(queues, "send_mail", lambda address, subject, body, **kwargs: sent.append(subject) or True)
    load(paths).catch_up()
    load(paths).catch_up()
    assert sorted(sent) == [f"the board loop is down since {datetime.fromisoformat(old):%H:%M}", f"the stalls loop is down since {datetime.fromisoformat(old):%H:%M}"]


def test_a_light_heartbeat_keeps_the_files_told(paths: queues.Paths) -> None:
    paths.out.mkdir(parents=True, exist_ok=True)
    (paths.out / "board.json").write_text('{"time": "2026-12-22T10:00:00+11:00", "told": "2026-12-22T10:00:00+11:00"}', encoding="utf-8")
    queues.Heartbeat.light(load(paths), "board.json", queues.time.monotonic())
    beat = queues.Heartbeat.from_path(paths.out / "board.json")
    assert beat.told == "2026-12-22T10:00:00+11:00" and beat.time != beat.told


def test_each_loop_beats_in_its_own_file_and_down_names_the_stale_one(paths: queues.Paths) -> None:
    out = paths.out
    out.mkdir(parents=True, exist_ok=True)
    assert queues.loops_down(out) is None  # no file yet: not down
    old = (datetime.now().astimezone() - timedelta(minutes=10)).isoformat(timespec="seconds")
    (out / "board.json").write_text(f'{{"time": "{old}"}}', encoding="utf-8")
    (out / "stalls.json").write_text(f'{{"time": "{datetime.now().astimezone().isoformat(timespec="seconds")}"}}', encoding="utf-8")
    found = queues.loops_down(out)
    assert found is not None and found[0] == "board"


def test_an_agent_flag_held_back_for_want_of_budget_is_neither_recorded_nor_owed_and_goes_next_pass(paths: queues.Paths, monkeypatch: pytest.MonkeyPatch) -> None:
    paths.out.mkdir(parents=True, exist_ok=True)
    found = load(paths)
    monkeypatch.setattr(queues.Queues, "flagged_agents", lambda self: [("some-agent", found._find("000001"), "code")])
    monkeypatch.setattr(queues, "send_mail", lambda *args, **kwargs: pytest.fail("no send without budget"))
    assert found.flag_agents(queues.MailBudget(left=0.0, each=10.0)) == []
    assert not (paths.out / queues.FLAGS_FILE).exists()
    sent: list[str] = []
    monkeypatch.setattr(queues, "send_mail", lambda address, subject, body, **kwargs: sent.append(subject) or True)
    assert found.flag_agents(queues.MailBudget(left=30.0, each=10.0)) == []
    assert len(sent) == 1 and (paths.out / queues.FLAGS_FILE).exists()


def test_a_stage_without_act_after_is_an_error_naming_section_key_and_file(paths: queues.Paths) -> None:
    # 112945
    paths.controls.write_text(FIXTURE_CONTROLS.replace("[code]\nact-after = 5\n", "[code]\n"), encoding="utf-8")
    controls = queues.Controls.from_path(paths.controls)
    with pytest.raises(queues.QueueError, match=r"queues.toml \[code\] act-after: missing"):
        controls.act_after("code")
    assert controls.act_after("design") == 5 and controls.tell_after("code") == 20


def test_a_bad_span_or_cap_is_an_error(paths: queues.Paths) -> None:
    paths.controls.write_text(FIXTURE_CONTROLS.replace("[design]\nact-after = 5", "[design]\nact-after = 0").replace("act-per-pass = 3", "act-per-pass = \"x\""), encoding="utf-8")
    controls = queues.Controls.from_path(paths.controls)
    with pytest.raises(queues.QueueError, match="not whole minutes"):
        controls.act_after("design")
    with pytest.raises(queues.QueueError, match=r"\[fill\] act-per-pass"):
        controls.act_per_pass()
    assert [name for name, _ in controls.missing_settings()] == ["[design] act-after", "[fill] act-per-pass"]


def test_every_setting_present_reads_and_none_is_missing(paths: queues.Paths) -> None:
    controls = queues.Controls.from_path(paths.controls)
    assert controls.act_per_pass() == 3 and controls.missing_settings() == []


def test_to_path_keeps_an_unknown_top_level_section(tmp_path: Path) -> None:
    target = tmp_path / "queues.toml"
    target.write_text(FIXTURE_CONTROLS + "\n[later]\nkey = \"v\"\n", encoding="utf-8")
    queues.Controls.from_path(target).to_path(target)
    again = queues.Controls.from_path(target)
    assert again.other == {"board": {"floor": 55, "heat-every": 60}, "fill": {"act-per-pass": 3}, "later": {"key": "v"}} and again.stalls["mail-budget"] == 30


def test_a_missing_setting_is_mailed_to_coord_code_once_per_stay(paths: queues.Paths, monkeypatch: pytest.MonkeyPatch) -> None:
    # 112945: an old copy of the scripts drops [fill]; the stalls pass tells coord-code while it is gone, then again after a restore and a second drop
    paths.out.mkdir(parents=True, exist_ok=True)
    sent: list[tuple[str, str]] = []
    monkeypatch.setattr(queues, "send_mail", lambda address, subject, body, **kwargs: sent.append((address, subject)) or True)
    whole = FIXTURE_CONTROLS
    paths.controls.write_text(whole.split("[fill]")[0], encoding="utf-8")
    assert load(paths).flag_settings() == [] and load(paths).flag_settings() == []
    assert sent == [("arch/coord-code", "queues.toml [fill] act-per-pass is missing")]
    paths.controls.write_text(whole, encoding="utf-8")
    assert load(paths).flag_settings() == [] and len(sent) == 1
    paths.controls.write_text(whole.split("[fill]")[0], encoding="utf-8")
    load(paths).flag_settings()
    assert len(sent) == 2
    row = json.loads((paths.out / queues.STALLS_FILE).read_text(encoding="utf-8").splitlines()[0])
    assert {"item", "at", "since", "level"} <= row.keys()


def test_a_failed_setting_mail_is_owed_and_not_recorded(paths: queues.Paths, monkeypatch: pytest.MonkeyPatch) -> None:
    paths.out.mkdir(parents=True, exist_ok=True)
    paths.controls.write_text(FIXTURE_CONTROLS.split("[fill]")[0], encoding="utf-8")
    monkeypatch.setattr(queues, "send_mail", lambda *args, **kwargs: False)
    lines = load(paths).flag_settings(queues.MailBudget(left=30.0, each=10.0))
    assert len(lines) == 1 and queues.MAIL_OWED in lines[0] and not (paths.out / queues.STALLS_FILE).exists()


def test_an_item_left_in_done_is_told_to_the_coordinator_after_tell_after(paths: queues.Paths, mail: list[tuple[str, str, str]]) -> None:
    # 112945
    from _queue_stalls import Stall
    now = datetime.now().astimezone()
    write_item(paths.backlog, "20261203000009", "Stuck", "imp, arch, review-code-done")
    write_item(paths.backlog, "20261203000010", "Live", "imp, arch, switch-over-done")
    for ident, stage in (("20261203000009", "review-code"), ("20261203000010", "switch-over")):
        queues.Moves(paths.moves).append(queues.Move((now - timedelta(minutes=30)).isoformat(timespec="seconds"), ident, f"{stage}-doing", f"{stage}-done", "x", queues.BY_MOVE))
    found = [(each.item, each.state, each.level) for each, _ in load(paths).stalls(now)]
    assert found == [("20261203000009", "done", 2)]
    load(paths).flag_stalls(now)
    assert [subject for _, subject, _ in mail] == ["000009 stalled in review-code-done"]
    load(paths).flag_stalls(now)
    assert len(mail) == 1
    assert Stall("20261203000009", "Stuck", "review-code", "done", "x", 1800.0, 0.0, 2).describe().endswith("not moved on")


def test_a_move_retires_agents_only_after_the_lock_is_released(paths: queues.Paths, fake: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """
    144956: retiring runs subprocesses that can take minutes, so the lock must be free by then.
    """
    monkeypatch.setattr(queues, "RETIRE_AFTER_MOVE", True)
    held: list[bool] = []

    def microspaces(root):
        held.append(paths.out / queues.LOCK_FILE in queues.HELD)
        return {"macs": root / "macs"}

    monkeypatch.setattr(queues.queue_retire, "microspaces", microspaces)
    monkeypatch.setattr(queues.queue_retire, "retire_item", lambda *args, **kwargs: ["archived: bli-000002-analyst"])
    out = load(paths).move("000002", "review-code")
    assert held == [False]
    assert out.endswith("\narchived: bli-000002-analyst")


def test_a_failed_write_leaves_no_retire_for_the_next_write(paths: queues.Paths, fake: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """
    150221: a retire deferred by a write that then raises must not run in the next write.
    """
    monkeypatch.setattr(queues, "RETIRE_AFTER_MOVE", True)
    monkeypatch.setattr(queues.queue_retire, "microspaces", lambda root: {})
    monkeypatch.setattr(queues.queue_retire, "retire_item", lambda *args, **kwargs: ["archived: late"])

    def broken(self):
        raise RuntimeError("settle failed")

    monkeypatch.setattr(queues.Queues, "settle", broken)
    with pytest.raises(RuntimeError):
        load(paths).move("000002", "review-code")
    assert queues.DEFERRED == []



MARK_LINE = re.compile(r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d[+-]\d\d:\d\d (\S+)\n$")


def marks(paths: queues.Paths) -> dict[str, str]:
    """
    034639: each send-back mark's item and where the item went
    """
    folder = paths.out / queues.queue_archive.SENT_BACK
    return {path.name: MARK_LINE.fullmatch(path.read_text(encoding="utf-8"))[1] for path in sorted(folder.iterdir())} if folder.is_dir() else {}  # type: ignore[index]


def test_a_forced_move_back_a_fail_a_drop_and_a_close_each_write_the_mark_and_nothing_else_034639(paths: queues.Paths, real: None, monkeypatch: pytest.MonkeyPatch) -> None:
    write_item(paths.backlog, "20261203000951", "Forced", "imp, arch, test-doing", priority="medium")
    assert "code-todo" in load(paths).move("000951", "code-todo", "why", force=True)
    assert marks(paths) == {"000951": "code-todo"}
    write_item(paths.backlog, "20261203000952", "Failed", "imp, arch, test-doing", priority="medium")
    caller(monkeypatch, "bli-000952-tester")
    assert "code-todo" in load(paths).send_back("000952", "fails")
    assert marks(paths) == {"000951": "code-todo", "000952": "code-todo"}
    load(paths).drop("000006")
    load(paths).close("000008")
    assert marks(paths) == {"000951": "code-todo", "000952": "code-todo", "000006": "dropped", "000008": "closed"}


def test_a_fill_or_sweep_bounce_the_release_check_refusal_and_a_forward_move_write_no_mark_034639(paths: queues.Paths, real: None, monkeypatch: pytest.MonkeyPatch) -> None:
    write_item(paths.backlog, "20261203000953", "Bounced", "imp, arch, test-doing", priority="medium")
    load(paths)._moved("20261203000953", "code-todo", "x", queues.BY_FILL)
    write_item(paths.backlog, "20261203000954", "Swept", "imp, arch, test-doing", priority="medium")
    load(paths)._moved("20261203000954", "code-todo", "x", queues.BY_SWEEP)
    write_item(paths.backlog, "20261203000955", "Release", "enh, arch, build-release-todo", priority="immediate")
    with pytest.raises(queues.QueueError, match="no passing tree recorded"):
        load(paths).release_check("000955", fid("c"), fid("x"))
    assert "build-test-todo" in (paths.backlog / "20261203000955-slug.md").read_text(encoding="utf-8")
    write_item(paths.backlog, "20261203000956", "Forward", "imp, arch, code-doing", priority="medium")
    caller(monkeypatch, "bli-000956-engineer")
    assert "code-done" in load(paths).finish("000956")
    assert marks(paths) == {}


def test_a_second_send_back_overwrites_the_mark_034639(paths: queues.Paths, real: None, monkeypatch: pytest.MonkeyPatch) -> None:
    write_item(paths.backlog, "20261203000957", "Twice", "imp, arch, review-test-doing", priority="medium")
    caller(monkeypatch, "test-reviewer-1")
    load(paths).send_back("000957", "first")
    assert marks(paths) == {"000957": "test-todo"}
    load(paths).move("000957", "code-todo", "again", force=True)
    assert marks(paths) == {"000957": "code-todo"}
