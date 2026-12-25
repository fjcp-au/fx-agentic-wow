import json
import os
import tomllib

from pathlib import Path

import pytest

from conftest import RunScript
from test_stage_move import World, world  # noqa: F401


def queues(run_script: RunScript, command: str, *words: str) -> int:
    return run_script("queues", command=command, args=json.dumps(list(words)))


def test_show_prints_the_queues(world: World, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:  # noqa: F811
    world.item("141721", "analyse-todo")

    assert queues(run_script, "show") == 0
    assert "analyse" in capsys.readouterr().out


PATH_BEFORE: list[str] = []


def test_a_run_changes_path_and_the_queue_paths(world: World, run_script: RunScript) -> None:  # noqa: F811
    import _queues
    PATH_BEFORE[:] = [os.environ["PATH"], str(_queues.ROOT), str(_queues.CONFIG), str(_queues.REPOS)]
    world.item("141721", "analyse-todo")

    assert queues(run_script, "show") == 0
    assert os.environ["PATH"] != PATH_BEFORE[0]


def test_the_run_before_left_path_and_the_queue_paths_as_they_were() -> None:  # 044934: needs the test above to run just before it
    assert PATH_BEFORE, "the test above did not run"
    import _queues
    assert [os.environ["PATH"], str(_queues.ROOT), str(_queues.CONFIG), str(_queues.REPOS)] == PATH_BEFORE


def test_move_goes_to_any_stage(world: World, run_script: RunScript) -> None:  # noqa: F811
    world.item("141721", "analyse-todo", mine=False)

    assert queues(run_script, "move", "141721", "code-todo", "--note", "skip ahead") == 0
    assert any(call.startswith("tags ") and "code-todo" in call for call in world.calls())


def test_a_command_not_allowed_is_refused(world: World, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:  # noqa: F811
    for command in ("entrance", "limit", "drop", "migrate", "watch", "sweep"):
        assert queues(run_script, command, "code", "none") == 1
        assert "is not a command here" in capsys.readouterr().err
    assert not world.called()


def test_merged_is_for_move_and_close_only(world: World, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:  # noqa: F811
    world.item("141721", "analyse-todo", mine=False)

    assert queues(run_script, "note", "141721", "x", "--merged", "b") == 1
    assert "--merged is for move and close only" in capsys.readouterr().err
    assert not world.called()


def test_close_is_refused_without_merged(world: World, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:  # noqa: F811
    world.item("141721", "switch-over-todo", mine=False)

    assert queues(run_script, "close", "141721", "--note", "why") == 1
    assert "close needs --merged" in capsys.readouterr().err
    assert not world.called()


def test_move_and_close_reach_the_queue_code_with_merged(world: World, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:  # noqa: F811
    world.item("141721", "switch-over-todo", mine=False)

    for command, words in (("move", ("code-todo", "--merged", "b", "--note", "why")), ("close", ("--merged", "b", "--note", "why"))):
        assert queues(run_script, command, "141721", *words) == 1
        assert "b is no local branch named for 141721" in capsys.readouterr().err


def test_push_is_a_command_here(world: World, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:  # noqa: F811
    world.item("141721", "analyse-todo", mine=False)

    assert queues(run_script, "push", "141721", "--note", "the human wants it today") == 0
    assert "141721: pushed at analyse-todo" in capsys.readouterr().out


@pytest.mark.parametrize("option", ["--out=/tmp/x", "--o", "--backlog", "-h", "--repos"])
def test_no_option_that_moves_the_data_path_gets_through(world: World, run_script: RunScript, option: str, capsys: pytest.CaptureFixture[str]) -> None:  # noqa: F811
    assert queues(run_script, "board", option, "/tmp/x") == 1
    assert "is not allowed" in capsys.readouterr().err
    assert not world.called()


def test_args_must_be_a_json_array_of_strings(world: World, run_script: RunScript) -> None:  # noqa: F811
    assert run_script("queues", command="show", args="show") == 2
    assert run_script("queues", command="show", args='{"a": 1}') == 2
    assert run_script("queues", command="show", args="[1]") == 2


def test_no_macrospace_is_refused(world: World, run_script: RunScript, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:  # noqa: F811
    monkeypatch.setenv("MICA_MICROSPACE_ROOT", "/")

    assert queues(run_script, "show") == 1
    assert "no macrospace" in capsys.readouterr().err


def test_a_link_in_the_data_is_refused_before_the_command_runs(world: World, run_script: RunScript, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:  # noqa: F811
    (world.docs / "queues").mkdir()
    (world.docs / "queues" / "moves.jsonl").symlink_to(tmp_path / "victim")

    assert queues(run_script, "board") == 1
    assert "not a link" in capsys.readouterr().err
    assert not (tmp_path / "victim").exists()


def test_controls_are_changed_by_the_controls_script(world: World, run_script: RunScript) -> None:  # noqa: F811
    assert run_script("queue-controls", command="limit", queue="code", value="3") == 0
    assert "limit = " in (world.docs / "queues" / "queues.toml").read_text(encoding="utf-8")


def test_the_controls_script_takes_only_entrance_and_limit(world: World, run_script: RunScript) -> None:  # noqa: F811
    assert run_script("queue-controls", command="move", queue="code", value="3") == 2


def test_a_link_at_the_controls_file_is_refused(world: World, run_script: RunScript, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:  # noqa: F811
    (world.docs / "queues").mkdir()
    (world.docs / "queues" / "queues.toml").symlink_to(tmp_path / "victim")

    assert run_script("queue-controls", command="limit", queue="code", value="3") == 1
    assert "not a link" in capsys.readouterr().err


def test_a_writing_helper_never_follows_a_link(tmp_path: Path) -> None:
    import sys
    sys.path.insert(0, str(Path(__file__).parent.parent.parent / "release" / "user" / "local-reported-scripts"))
    import _backlog

    (tmp_path / "target").write_text("keep", encoding="utf-8")
    (link := tmp_path / "link").symlink_to(tmp_path / "target")

    for kwargs in ({}, {"append": True}, {"exclusive": True}):
        with pytest.raises(OSError):
            _backlog.write_nofollow(link, "x", **kwargs)
    assert (tmp_path / "target").read_text(encoding="utf-8") == "keep"


def test_a_writing_helper_refuses_a_non_regular_file(tmp_path: Path) -> None:
    import sys
    sys.path.insert(0, str(Path(__file__).parent.parent.parent / "release" / "user" / "local-reported-scripts"))
    import _backlog

    fifo = tmp_path / "fifo"
    os.mkfifo(fifo)
    fd = os.open(fifo, os.O_RDONLY | os.O_NONBLOCK)
    try:
        with pytest.raises(OSError, match="not a regular file"):
            _backlog.write_nofollow(fifo, "x")
    finally:
        os.close(fd)


def test_the_atomic_write_replaces_a_planted_temp_link(tmp_path: Path) -> None:
    import sys
    sys.path.insert(0, str(Path(__file__).parent.parent.parent / "release" / "user" / "local-reported-scripts"))
    import _queues

    (tmp_path / "victim").write_text("keep", encoding="utf-8")
    (tmp_path / ".out.json.tmp").symlink_to(tmp_path / "victim")

    _queues.write_atomically(tmp_path / "out.json", "new")

    assert (tmp_path / "victim").read_text(encoding="utf-8") == "keep"
    assert (tmp_path / "out.json").read_text(encoding="utf-8") == "new"


def test_a_link_at_an_item_is_refused_by_stage_move(world: World, run_script: RunScript, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:  # noqa: F811
    (tmp_path / "x.md").write_text("---\ntags: [misk, analyse-todo]\n---\n", encoding="utf-8")
    (world.docs / "product-backlog" / "20261206141721-t.md").symlink_to(tmp_path / "x.md")

    assert run_script("stage-move", item="141721", stage="analyse-doing", note="n") == 1
    assert "not directly in the backlog" in capsys.readouterr().err
    assert not world.called()


def test_a_link_to_a_file_in_the_backlog_is_refused_by_stage_move(world: World, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:  # noqa: F811
    world.item("999999", "misk, analyse-todo")
    (world.docs / "product-backlog" / "20261206141721-t.md").symlink_to(world.docs / "product-backlog" / "20261206999999-some-title.md")

    assert run_script("stage-move", item="141721", stage="analyse-doing", note="n") == 1
    assert "not a link" in capsys.readouterr().err
    assert not world.called()


@pytest.mark.parametrize("command", ["show", "board", "check"])
def test_a_linked_item_in_the_backlog_is_refused_by_every_queues_command(world: World, run_script: RunScript, tmp_path: Path, command: str, capsys: pytest.CaptureFixture[str]) -> None:  # noqa: F811
    (tmp_path / "secret.md").write_text("---\ntitle: SECRET\n---\n", encoding="utf-8")
    (world.docs / "product-backlog" / "20261206000000-x.md").symlink_to(tmp_path / "secret.md")

    assert queues(run_script, command) == 1
    captured = capsys.readouterr()
    assert "not a link" in captured.err
    assert "SECRET" not in captured.out


def test_a_linked_item_is_refused_by_move(world: World, run_script: RunScript, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:  # noqa: F811
    world.item("141721", "analyse-todo")
    (tmp_path / "secret.md").write_text("x", encoding="utf-8")
    (world.docs / "product-backlog" / "20261206000000-x.md").symlink_to(tmp_path / "secret.md")

    assert queues(run_script, "move", "141721", "code-todo") == 1
    assert "not a link" in capsys.readouterr().err
    assert not world.called()


@pytest.mark.parametrize("command", ["notify", "advance"])
def test_the_controls_script_turns_a_switch_on_and_off(world: World, run_script: RunScript, command: str) -> None:  # noqa: F811
    path = world.docs / "queues" / "queues.toml"

    assert run_script("queue-controls", command=command, queue="code", value="on") == 0
    assert tomllib.loads(path.read_text(encoding="utf-8"))["code"][command] is True

    assert run_script("queue-controls", command=command, queue="code", value="off") == 0
    assert tomllib.loads(path.read_text(encoding="utf-8"))["code"].get(command) is not True


@pytest.mark.parametrize("command", ["notify", "advance"])
def test_a_switch_takes_only_on_or_off(world: World, run_script: RunScript, command: str) -> None:  # noqa: F811
    assert run_script("queue-controls", command=command, queue="code", value="maybe") != 0


def test_the_controls_script_turns_pull_on_for_code_only_stages(world: World, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:  # noqa: F811
    path = world.docs / "queues" / "queues.toml"

    assert run_script("queue-controls", command="pull", queue="code", value="on") == 0
    assert "pull = true" in path.read_text(encoding="utf-8")

    assert run_script("queue-controls", command="pull", queue="design", value="on") == 1
    assert "pull is for" in capsys.readouterr().err


def test_the_controls_script_switches_a_stage_off_and_on(world: World, run_script: RunScript) -> None:  # noqa: F811
    path = world.docs / "queues" / "queues.toml"

    assert run_script("queue-controls", command="active", queue="test", value="off") == 0
    assert "active = false" in path.read_text(encoding="utf-8")

    assert run_script("queue-controls", command="active", queue="test", value="on") == 0
    assert "active = false" not in path.read_text(encoding="utf-8").split("[human-review]")[0]


def test_the_controls_script_will_not_switch_over_off(world: World, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:  # noqa: F811
    assert run_script("queue-controls", command="active", queue="switch-over", value="off") == 1
    assert "switch-over" in capsys.readouterr().err


def test_the_floor_is_set_by_the_controls_script_on_a_hand_added_heavy_pool(world: World, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:  # noqa: F811
    path = world.docs / "queues" / "queues.toml"
    world.controls('[heavy]\nopen-for = "high"\nlimit = 3\nenforce = true\n')

    assert run_script("queue-controls", command="min-free-gib", queue="heavy", value="25") == 0
    assert tomllib.loads(path.read_text(encoding="utf-8"))["heavy"]["min-free-gib"] == 25

    assert run_script("queue-controls", command="min-free-gib", queue="heavy", value="none") == 0
    assert "min-free-gib" not in tomllib.loads(path.read_text(encoding="utf-8"))["heavy"]
    capsys.readouterr()

    assert run_script("queue-controls", command="min-free-gib", queue="code", value="25") == 1
    assert "build-queue set --key min-free-gib" in capsys.readouterr().err
    assert run_script("queue-controls", command="min-free-gib", queue="heavy", value="lots") == 1
    assert "a number of GiB, or none" in capsys.readouterr().err


def test_the_controls_script_refuses_the_floor_with_no_heavy_table(world: World, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:  # noqa: F811
    path = world.docs / "queues" / "queues.toml"
    world.controls('[code]\nopen-for = "high"\n')
    before = path.read_text(encoding="utf-8")

    assert run_script("queue-controls", command="min-free-gib", queue="heavy", value="25") == 1
    assert "build-queue set --key min-free-gib" in capsys.readouterr().err
    assert path.read_text(encoding="utf-8") == before


def test_the_controls_script_turns_fill_on_and_off_and_keeps_it_apart_from_pull(world: World, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:  # noqa: F811
    path = world.docs / "queues" / "queues.toml"

    assert run_script("queue-controls", command="limit", queue="code", value="2") == 0
    assert run_script("queue-controls", command="fill", queue="code", value="on") == 0
    assert tomllib.loads(path.read_text(encoding="utf-8"))["code"]["fill"] is True

    assert run_script("queue-controls", command="pull", queue="code", value="on") == 1
    assert "fill on" in capsys.readouterr().err

    assert run_script("queue-controls", command="fill", queue="code", value="off") == 0
    assert tomllib.loads(path.read_text(encoding="utf-8"))["code"].get("fill") is not True


def test_the_controls_script_will_not_fill_a_stage_with_pull_on_but_fills_review_test(world: World, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:  # noqa: F811
    assert run_script("queue-controls", command="limit", queue="code", value="2") == 0
    assert run_script("queue-controls", command="pull", queue="code", value="on") == 0
    assert run_script("queue-controls", command="fill", queue="code", value="on") == 1
    assert "pull" in capsys.readouterr().err

    assert run_script("queue-controls", command="fill", queue="review-test", value="on") == 0


def test_the_queues_script_lets_a_coordinator_switch_fill_off_and_refuses_the_rest(world: World, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:  # noqa: F811
    assert run_script("queue-controls", command="limit", queue="code", value="2") == 0
    assert run_script("queue-controls", command="fill", queue="code", value="on") == 0
    assert queues(run_script, "fill", "code", "off") == 0
    assert "code · fill off" in capsys.readouterr().out
    assert queues(run_script, "fill", "nonsense") == 1
    assert "fill takes nothing, retry, or STAGE on|off" in capsys.readouterr().err
    assert queues(run_script, "fill", "code", "on") == 1
    assert "queue-controls" in capsys.readouterr().err
    assert queues(run_script, "fill", "--out=/tmp/x") == 1
    assert "is not allowed" in capsys.readouterr().err


def test_the_queues_script_runs_retire_for_the_host_reminder(world: World, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:  # noqa: F811
    # 123311: the sandboxed sweep can't archive, so the host's reminder runs `retire` through this tool
    assert queues(run_script, "retire") == 0
    assert "not a command here" not in capsys.readouterr().err


def test_the_queues_script_runs_tested_and_release_check_164849(world: World, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:  # noqa: F811
    world.item("141730", "build-release-todo")
    assert queues(run_script, "tested", "141730", "a" * 40, "b" * 40) == 0
    assert queues(run_script, "release-check", "141730", "c" * 40, "b" * 40) == 0
    assert "not a command here" not in capsys.readouterr().err


def test_each_host_tool_runs_one_fill_pass_after_a_change(world: World, run_script: RunScript, monkeypatch: pytest.MonkeyPatch) -> None:  # noqa: F811
    import itertools
    import _queues
    ticks = itertools.count()
    monkeypatch.setattr(_queues, "signature", lambda queues: next(ticks))
    world.item("141721", "analyse-todo", mine=False)

    assert run_script("queue-controls", command="notify", queue="code", value="on") == 0
    assert queues(run_script, "move", "141721", "code-todo", "--note", "skip ahead") == 0
    world.item("141722", "code-doing")
    assert run_script("stage-move", item="141722", stage="code-done", note="done") == 0
    assert run_script.passes == ["pass", "pass", "pass"]  # type: ignore[attr-defined]


def test_the_queues_script_takes_priority_and_pause(world: World, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:  # noqa: F811
    world.item("141721", "analyse-todo", mine=False)

    assert queues(run_script, "priority", "141721", "low") == 0
    assert queues(run_script, "pause", "141721") == 0
    assert queues(run_script, "pause") == 0
    assert any(call.startswith("priority ") and call.endswith("--set low") for call in world.calls())
    assert "141721" in capsys.readouterr().out


def test_the_watcher_path_never_turns_the_flag_on(world: World, run_script: RunScript) -> None:  # noqa: F811
    import _arch
    import _queues
    _arch.point_queues(world.macro)
    assert _queues.FILL_ON_CHANGE is False


def test_the_backlog_folder_comes_from_queues_home_and_is_required(tmp_path: Path) -> None:
    import sys
    sys.path.insert(0, str(Path(__file__).parent.parent.parent / "release" / "user" / "local-reported-scripts"))
    import _arch
    (config := tmp_path / ".macrospace").mkdir()

    with pytest.raises(_arch.Refused, match=r"\[queues\] home is not set in .*config\.toml"):
        _arch.queues_home(tmp_path)

    (config / "config.toml").write_text('[queues]\nhome = "fx-agents-arch"\n', encoding="utf-8")
    assert _arch.queues_home(tmp_path) == tmp_path / "fx-agents-arch"

    (config / "config.local.toml").write_text('[queues]\nhome = "fx-agentic-wow"\n', encoding="utf-8")
    assert _arch.queues_home(tmp_path) == tmp_path / "fx-agentic-wow"

    (config / "config.local.toml").write_text("[queues\n", encoding="utf-8")
    with pytest.raises(_arch.Refused, match="cannot read"):
        _arch.queues_home(tmp_path)


def test_the_fill_pass_opens_nothing_through_a_link(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    import subprocess
    import sys
    from types import SimpleNamespace
    sys.path.insert(0, str(Path(__file__).parent.parent.parent / "release" / "user" / "local-reported-scripts"))
    import _backlog
    import _queue_fill

    (target := tmp_path / "target").write_text("secret", encoding="utf-8")
    (state := tmp_path / "state").symlink_to(target)
    (item  := tmp_path / "item").symlink_to(target)

    assert _backlog.read_nofollow(target) == "secret"
    with pytest.raises(OSError):
        _backlog.read_nofollow(state)
    os.mkfifo(fifo := tmp_path / "fifo")
    with pytest.raises(OSError, match="not a regular file"):  # no writer needed: the open never waits
        _backlog.read_nofollow(fifo)
    with pytest.raises(OSError):  # no reader: ENXIO, not a wait
        _backlog.open_nofollow(fifo, os.O_WRONLY)

    # the share port: a link is refused without echoing what it points at
    import _queue_start
    (macro := tmp_path / "macro" / ".macrospace").mkdir(parents=True)
    target.write_text("topsecret", encoding="utf-8")
    (macro / "share-port.local").symlink_to(target)
    with pytest.raises(_queue_start.Refused) as refused:
        _queue_start.port_of(macro.parent)
    assert "topsecret" not in str(refused.value)
    (macro / "share-port.local").unlink()
    (macro / "share-port.local").write_text("topsecret", encoding="utf-8")
    with pytest.raises(_queue_start.Refused, match="it is not a number") as refused:
        _queue_start.port_of(macro.parent)
    assert "topsecret" not in str(refused.value)
    target.write_text('{"items": {"000001": {}}}', encoding="utf-8")

    # the state file: a link reads as no state
    target.write_text('{"items": {"000001": {}}}', encoding="utf-8")
    assert _queue_fill.State.from_path(state) == _queue_fill.State()

    # the pass lock: a link stops the pass (the process clock is reset and the sandbox check off, so the pass reaches the lock in any order of tests)
    import time
    monkeypatch.setattr(_queue_fill.queues, "STARTED", time.monotonic())
    monkeypatch.setattr(_queue_fill.queue_start, "sandboxed", lambda: False)
    out = tmp_path / "out"
    out.mkdir()
    (out / _queue_fill.PASS_LOCK).symlink_to(target)
    fill = _queue_fill.Fill(SimpleNamespace(paths=SimpleNamespace(out=out, backlog=tmp_path / "x" / "y" / "backlog")))  # type: ignore[arg-type]
    with pytest.raises(OSError):
        fill.run()

    # the again marker: a link is refused and its target is left alone
    again = tmp_path / "again"
    again.mkdir()
    target.write_text("keep", encoding="utf-8")
    (again / _queue_fill.AGAIN).symlink_to(target)
    with pytest.raises(OSError):
        _queue_fill.Fill(SimpleNamespace(paths=SimpleNamespace(out=again, backlog=tmp_path / "x" / "y" / "backlog"))).run()  # type: ignore[arg-type]
    assert target.read_text(encoding="utf-8") == "keep"

    # the item's Plan: a link reads as no Plan, so the doer is the one the item's name gives
    target.write_text("zz/bli-000001-engineer", encoding="utf-8")
    assert _queue_fill.Fill.doer(SimpleNamespace(path=item, id="000001"), "review-code", "misk") == "misk/bli-000001-engineer"  # type: ignore[arg-type]

    # the repo's exclude file: a link is refused and its target is left alone
    repo = tmp_path / "repo"
    subprocess.run(["git", "init", "--quiet", str(repo)], check=True)
    (exclude := repo / ".git" / "info" / "exclude").unlink(missing_ok=True)
    exclude.parent.mkdir(exist_ok=True)
    exclude.symlink_to(target)
    with pytest.raises(OSError):
        fill.ignore(repo)
    assert target.read_text(encoding="utf-8") == "zz/bli-000001-engineer"


def test_the_copy_sends_its_mail_from_the_arch_repo_not_the_config_folder(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    import sys
    sys.path.insert(0, str(Path(__file__).parent.parent.parent / "release" / "user" / "local-reported-scripts"))
    import _arch
    import _queues

    seen: list[Path] = []

    def fake_run(command: list[str], **kwargs: object) -> object:
        seen.append(kwargs["cwd"])  # type: ignore[arg-type]
        return type("Done", (), {"returncode": 0})()

    monkeypatch.setattr(_queues, "ROOT", Path("/config/reported-scripts.local"))
    monkeypatch.setattr(_queues, "CONFIG", Path("/config/.macrospace"))
    monkeypatch.setattr(_queues, "REPOS", Path("/config"))
    monkeypatch.setattr(_queues.subprocess, "run", fake_run)

    (tmp_path / ".macrospace").mkdir()
    (tmp_path / ".macrospace" / "config.toml").write_text('[queues]\nhome = "fx-agents-arch"\n', encoding="utf-8")
    (tmp_path / ".config" / "fx-agents").mkdir(parents=True)
    (tmp_path / ".config" / "fx-agents" / "macrospace.toml").write_text(f'[build-queue]\nhome = "{tmp_path / ".macrospace"}"\n', encoding="utf-8")
    monkeypatch.setenv("HOME", str(tmp_path))
    _arch.point_queues(tmp_path)
    assert _queues.send_mail("arch", "s", "b")

    assert seen == [tmp_path / "fx-agents-arch"]
    assert _queues.REPOS == tmp_path


def test_the_queue_tools_read_the_build_queue_home_not_the_nearest_macrospace(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    import runpy
    import sys
    sys.path.insert(0, str(Path(__file__).parent.parent.parent / "release" / "user" / "local-reported-scripts"))
    import _arch
    import _queues

    (nearest := tmp_path / "near" / ".macrospace").mkdir(parents=True)
    (nearest / "config.toml").write_text('[queues]\nhome = "backlog-repo"\n', encoding="utf-8")
    (tmp_path / "near" / "backlog-repo" / "docs" / "product-backlog").mkdir(parents=True)
    (folder := tmp_path / ".config" / "fx-agents").mkdir(parents=True)
    (folder / "macrospace.toml").write_text('[build-queue]\nhome = "~/far/.macrospace"\n', encoding="utf-8")
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setattr(_queues, "CONFIG", nearest)

    home = tmp_path / "far" / ".macrospace"
    assert _arch.build_queue_home() == home
    assert _arch.arch_paths(tmp_path / "near").builds == home / "queues" / "builds.json"
    _arch.point_queues(tmp_path / "near")
    assert _queues.CONFIG == home

    scripts = Path(__file__).parent.parent.parent / "release" / "user" / "safe-scripts" / "build-queue.py"
    assert runpy.run_path(str(scripts), run_name="not_main")["_config_dir"]() == _arch.build_queue_home()

    (folder / "macrospace.local.toml").write_text("[build-queue\n", encoding="utf-8")
    with pytest.raises(_arch.Refused, match="cannot read"):
        _arch.build_queue_home()
    (folder / "macrospace.local.toml").unlink()
    (folder / "macrospace.toml").write_text("", encoding="utf-8")
    with pytest.raises(_arch.Refused, match=r"\[build-queue\] home is not set"):
        _arch.build_queue_home()


BOUND = "[bounds.limit]\ncode = [2, 6]\n"


def bound_of(world: World) -> dict[str, list[int]]:  # noqa: F811
    return tomllib.loads((world.docs / "queues" / "queues.toml").read_text(encoding="utf-8"))["bounds"]["limit"]


@pytest.mark.parametrize("command, queue, value", [("limit", "code", "3"), ("entrance", "code", "high"), ("limit", "review-code", "2"), ("notify", "code", "on"), ("advance", "code", "on")])
def test_a_control_write_keeps_the_bounds_054153(world: World, run_script: RunScript, command: str, queue: str, value: str) -> None:  # noqa: F811
    world.controls("[code]\nopen-for = \"immediate\"\nlimit = 4\n\n" + BOUND)
    assert run_script("queue-controls", command=command, queue=queue, value=value) == 0
    assert bound_of(world) == {"code": [2, 6]}


def test_a_fill_switch_keeps_the_bounds_054153(world: World, run_script: RunScript) -> None:  # noqa: F811
    world.controls("[code]\nopen-for = \"immediate\"\nlimit = 4\n\n" + BOUND)
    assert run_script("queue-controls", command="fill", queue="code", value="on") == 0
    assert queues(run_script, "fill", "code", "off") == 0
    assert bound_of(world) == {"code": [2, 6]}


def test_the_dial_turns_a_limit_only_inside_the_bound_054153(world: World, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:  # noqa: F811
    world.controls("[code]\nopen-for = \"immediate\"\nlimit = 4\n")
    assert queues(run_script, "dial", "code", "3") == 1
    assert "no bound is set for code" in capsys.readouterr().err
    world.controls("[code]\nopen-for = \"immediate\"\nlimit = 4\n\n" + BOUND)
    assert queues(run_script, "dial", "code", "9") == 1
    assert "only within 2 to 6" in capsys.readouterr().err
    assert queues(run_script, "dial", "code", "3") == 0
    assert "limit = 3" in (world.docs / "queues" / "queues.toml").read_text(encoding="utf-8")
    assert bound_of(world) == {"code": [2, 6]}


def test_the_experiment_command_takes_its_five_options_054153(world: World, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:  # noqa: F811
    assert queues(run_script, "experiment", "list") == 0
    assert "no experiments" in capsys.readouterr().out
    assert queues(run_script, "experiment", "start", "000001", "--measure", "sendbacks", "--direction", "down", "--by", "0.1", "--within", "2", "--guard", "released") == 1
    assert "is not allowed" not in capsys.readouterr().err
    assert queues(run_script, "experiment", "start", "000001", "--other", "x") == 1
    assert "is not allowed" in capsys.readouterr().err


@pytest.mark.parametrize("make", ["link", "directory"])
def test_a_planted_experiment_record_is_refused_054153(world: World, run_script: RunScript, tmp_path: Path, make: str, capsys: pytest.CaptureFixture[str]) -> None:  # noqa: F811
    (world.docs / "queues").mkdir(exist_ok=True)
    plant = world.docs / "queues" / "experiments.jsonl"
    (plant.symlink_to(tmp_path / "victim") if make == "link" else plant.mkdir())
    assert queues(run_script, "experiment", "list") == 1
    assert "regular file" in capsys.readouterr().err
    assert not (tmp_path / "victim").exists()


def test_a_planted_experiment_temp_is_refused_054153(world: World, run_script: RunScript, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:  # noqa: F811
    (world.docs / "queues").mkdir(exist_ok=True)
    (world.docs / "queues" / ".experiments.jsonl.1.tmp").symlink_to(tmp_path / "victim")
    assert queues(run_script, "experiment", "list") == 1
    assert "regular file" in capsys.readouterr().err


def test_the_experiment_record_is_written_through_no_link_054153(tmp_path: Path) -> None:
    import _queue_experiments as experiments
    record = experiments.Record.read(tmp_path / "queues" / "experiments.jsonl")
    assert record.each == []
    (tmp_path / "queues").mkdir()
    (tmp_path / "queues" / f".experiments.jsonl.{os.getpid()}.tmp").symlink_to(tmp_path / "victim")
    record.write()
    assert not (tmp_path / "victim").exists()
    assert (tmp_path / "queues" / "experiments.jsonl").is_file()
    (tmp_path / "queues" / "experiments.jsonl").unlink()
    (tmp_path / "queues" / "experiments.jsonl").symlink_to(tmp_path / "victim")
    with pytest.raises(OSError):
        experiments.Record.read(tmp_path / "queues" / "experiments.jsonl")


@pytest.mark.parametrize("files", [{}, {"config.toml": ""}, {"config.toml": '[queues]\nhome = "a"\n'}, {"config.toml": '[queues]\nhome = "a"\n', "config.local.toml": '[queues]\nhome = "b"\n'}, {"config.local.toml": "[queues\n"}, {"config.toml": "[queues]\nhome = 3\n"}])
def test_the_stage_check_and_the_queue_tools_read_queues_home_alike(tmp_path: Path, files: dict[str, str]) -> None:
    import sys
    sys.path.insert(0, str(Path(__file__).parent.parent.parent / "release" / "user" / "local-reported-scripts"))
    import _arch
    _stage_gate = pytest.importorskip("_stage_gate")  # 050001: lives only in misk

    (config := tmp_path / ".macrospace").mkdir()
    for name, text in files.items():
        (config / name).write_text(text, encoding="utf-8")

    def outcome(read) -> tuple[str, str]:
        try:
            return "home", str(read(tmp_path))
        except (SystemExit, _arch.Refused) as error:
            return "refused", str(error).removeprefix("ERROR: ").split(":")[0].split(" in ")[0]

    assert outcome(_stage_gate.queues_home) == outcome(_arch.queues_home)
