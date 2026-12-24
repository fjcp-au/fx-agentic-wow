"""
Tests for queue_watch.py.
"""

import os
import subprocess
import sys
from pathlib import Path

import pytest


sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent / "release" / "user" / "local-reported-scripts"))

import _backlog as backlog      # noqa: E402
import _queue_check as queue_check  # noqa: E402
import _queue_watch as queue_watch  # noqa: E402
import _queues as queues       # noqa: E402
from test_queues import fresh_repos, paths  # noqa: E402,F401


@pytest.fixture
def watcher(paths: queues.Paths, tmp_path: Path) -> queue_watch.Watcher:
    repos = tmp_path / "repos"
    repos.mkdir()
    return queue_watch.Watcher(paths, repos, read_heat=lambda: None)


def board(watcher: queue_watch.Watcher) -> Path:
    return watcher.paths.out / "backlog-board.html"


def test_a_changed_code_file_restarts_the_watcher(watcher: queue_watch.Watcher, tmp_path: Path) -> None:
    code = tmp_path / "queues.py"
    code.write_text("x", encoding="utf-8")
    restarted: list[bool] = []
    watcher.code, watcher.restart, watcher.loaded = (code,), lambda: restarted.append(True), code.stat().st_mtime
    watcher.tick(0)
    assert restarted == []
    os.utime(code, (code.stat().st_atime, code.stat().st_mtime + 100))
    watcher.tick(1)
    assert restarted == [True]


def test_a_broken_code_file_keeps_the_old_watcher_until_it_is_fixed(watcher: queue_watch.Watcher, tmp_path: Path) -> None:
    code = tmp_path / "queues.py"
    code.write_text("x", encoding="utf-8")
    restarted: list[bool] = []
    watcher.code, watcher.restart, watcher.loaded = (code,), lambda: restarted.append(True), code.stat().st_mtime
    code.write_text("def (:", encoding="utf-8")
    os.utime(code, (code.stat().st_atime, watcher.loaded + 100))
    watcher.tick(0)
    assert restarted == [] and "queues.py" in watcher.problems[-1]
    watcher.tick(1)
    assert restarted == []
    code.write_text("x = 1", encoding="utf-8")
    os.utime(code, (code.stat().st_atime, watcher.loaded + 100))
    watcher.tick(2)
    assert restarted == [True]


def test_restarting_runs_the_same_command_again(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[tuple[str, list[str]]] = []
    monkeypatch.setattr(os, "execv", lambda program, argv: calls.append((program, argv)))
    monkeypatch.setattr(sys, "argv", ["scripts/queues.py", "watch"])
    queue_watch.reexec()
    assert calls == [(sys.executable, [sys.executable, "scripts/queues.py", "watch"])]


def test_the_first_tick_draws_and_checks(watcher: queue_watch.Watcher) -> None:
    watcher.tick(0)
    assert board(watcher).exists() and (watcher.paths.out / queues.CHECK_FILE).exists()


def test_a_change_redraws_only_after_two_quiet_seconds(watcher: queue_watch.Watcher) -> None:
    watcher.tick(0)
    board(watcher).unlink()
    item = next(watcher.paths.backlog.glob("2026*-slug.md"))
    os.utime(item, (item.stat().st_atime, item.stat().st_mtime + 100))
    watcher.tick(10)
    assert not board(watcher).exists()
    watcher.tick(12)
    assert board(watcher).exists()


def redraws(watcher: queue_watch.Watcher, monkeypatch: pytest.MonkeyPatch) -> list[float]:
    drawn: list[float] = []
    clock: list[float] = [0.0]
    tick = watcher.tick
    watcher.paths.out.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(queues.Queues, "draw", lambda self, heat=None: drawn.append(clock[0]) or "")
    monkeypatch.setattr(watcher, "tick", lambda now: clock.__setitem__(0, now) or tick(now))
    return drawn


def touch(watcher: queue_watch.Watcher, ahead: float) -> None:
    item = next(watcher.paths.backlog.glob("2026*-slug.md"))
    os.utime(item, (item.stat().st_atime, item.stat().st_mtime + ahead))


def test_a_quiet_backlog_costs_one_scan_a_poll_and_no_redraw(watcher: queue_watch.Watcher, monkeypatch: pytest.MonkeyPatch) -> None:
    drawn = redraws(watcher, monkeypatch)
    for second in range(0, 300, 5):
        watcher.tick(second)
    assert drawn == [0]


def test_steady_churn_redraws_at_most_once_per_gap_and_at_least_once_per_wait(watcher: queue_watch.Watcher, monkeypatch: pytest.MonkeyPatch) -> None:
    drawn = redraws(watcher, monkeypatch)
    for step, second in enumerate(range(0, 120, 5), start=1):
        touch(watcher, step * 10)
        watcher.tick(second)
    gaps = [later - earlier for earlier, later in zip(drawn, drawn[1:])]
    assert len(drawn) >= 1 + 120 // queue_watch.MAX_WAIT - 1
    assert all(queue_watch.MIN_GAP <= gap <= queue_watch.MAX_WAIT + 5 for gap in gaps)


def test_the_watcher_parses_each_item_once_then_only_the_changed_ones(watcher: queue_watch.Watcher, monkeypatch: pytest.MonkeyPatch) -> None:
    parsed: list[str] = []
    real = backlog.Item.from_path.__func__
    monkeypatch.setattr(backlog.Item, "from_path", classmethod(lambda cls, path: parsed.append(path.name) or real(cls, path)))
    watcher.tick(0)
    assert sorted(parsed) == sorted(path.name for path in watcher.paths.backlog.glob("2026*.md"))
    parsed.clear()
    touch(watcher, 100)
    watcher.tick(5)
    watcher.tick(10)
    assert parsed == [next(watcher.paths.backlog.glob("2026*-slug.md")).name]


def test_no_change_means_no_redraw_and_the_check_runs_every_five_minutes(watcher: queue_watch.Watcher) -> None:
    watcher.tick(0)
    board(watcher).unlink()
    watcher.tick(100)
    assert not board(watcher).exists()
    watcher.tick(300)
    assert board(watcher).exists()


def test_a_change_to_build_queue_toml_counts_as_a_change(watcher: queue_watch.Watcher) -> None:
    watcher.paths.build_controls.write_text("limit = 2\n", encoding="utf-8")
    before = watcher.newest()
    os.utime(watcher.paths.build_controls, (before + 500, before + 500))
    assert watcher.newest() == before + 500


def test_a_changed_heat_redraws_at_the_next_minute_and_a_steady_one_does_not(watcher: queue_watch.Watcher) -> None:
    levels: list[int | None] = [None, None, 1, 1]
    seen:   list[int | None] = []
    watcher.read_heat = lambda: levels.pop(0)
    watcher.tick(0)
    for at in (60, 120):
        board(watcher).unlink(missing_ok=True)
        watcher.tick(at)
        seen.append(board(watcher).exists())
    board(watcher).unlink(missing_ok=True)
    watcher.tick(180)
    seen.append(board(watcher).exists())
    assert seen == [False, True, False] and watcher.heat == 1


def test_the_build_chart_files_are_in_the_code_the_watcher_restarts_on() -> None:
    assert {path.name for path in queue_watch.CODE} >= {"_build_state.py", "_build_chart.py"}


def test_the_check_file_holds_one_line_per_finding(watcher: queue_watch.Watcher) -> None:
    watcher.paths.builds.write_text('{"claims": [{"item": "000002", "state": "running"}]}', encoding="utf-8")
    watcher.tick(0)
    assert "move 000002 code-doing" in (watcher.paths.out / queues.CHECK_FILE).read_text(encoding="utf-8")


def test_an_error_does_not_end_the_loop(watcher: queue_watch.Watcher, capsys: pytest.CaptureFixture[str]) -> None:
    watcher.paths.controls.write_text("[[[ not toml", encoding="utf-8")
    watcher.safely(0)
    assert watcher.problems and "queues.py watch" in capsys.readouterr().err


def test_run_ticks_and_sleeps_until_stopped(watcher: queue_watch.Watcher) -> None:
    sleeps: list[float] = []

    def sleep(seconds: float) -> None:
        sleeps.append(seconds)
        if len(sleeps) == 2:
            raise KeyboardInterrupt

    with pytest.raises(KeyboardInterrupt):
        watcher.run(sleep, lambda: 0.0)
    assert sleeps == [5, 5] and board(watcher).exists()


def test_a_removed_item_counts_as_a_change_and_nothing_at_all_is_zero(watcher: queue_watch.Watcher) -> None:
    before = watcher.newest()
    os.utime(watcher.paths.backlog, (0, 0))
    for path in watcher.paths.backlog.glob("*.md"):
        path.unlink()
    assert watcher.newest() >= 0.0
    assert before > 0.0
    watcher.paths.backlog.rmdir()
    watcher.paths.controls.unlink(missing_ok=True)  # 112945: the shared fixture writes a controls file
    assert watcher.newest() == 0.0


def test_the_watch_command_runs_the_watcher(paths: queues.Paths, monkeypatch: pytest.MonkeyPatch) -> None:
    ran: list[Path] = []
    monkeypatch.setattr(queue_watch.Watcher, "run", lambda self: ran.append(self.repos))
    base = ["--backlog", str(paths.backlog), "--controls", str(paths.controls), "--out", str(paths.out), "--builds", str(paths.builds)]
    assert queues.main([*base, "--repos", str(paths.out), "watch"]) == 0 and ran == [paths.out]


def test_the_hourly_check_flags_an_installed_copy_that_drifted(watcher: queue_watch.Watcher, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    stale = tmp_path / "stale"
    stale.mkdir()
    (stale / "_backlog.py").write_text('QUEUE_STAGES = ("code",)\n', encoding="utf-8")
    monkeypatch.setattr(queues, "INSTALLED", stale)
    watcher.paths.out.mkdir(exist_ok=True)
    watcher.write_check()
    assert "the installed _backlog.py has a different QUEUE_STAGES" in (watcher.paths.out / queues.CHECK_FILE).read_text(encoding="utf-8")


def test_each_tick_reads_git_afresh(watcher: queue_watch.Watcher, tmp_path: Path) -> None:
    folder = watcher.repos / "miha"
    folder.mkdir()

    def git(*args: str) -> None:
        subprocess.run(["git", "-C", str(folder), "-c", "user.name=t", "-c", "user.email=t@t", *args], check=True, capture_output=True)

    for args in (("init", "-b", "main"), ("commit", "--allow-empty", "-m", "start"), ("tag", "v1")):
        git(*args)
    watcher.tick(0)
    first = queue_check.repos_under(watcher.repos, tmp_path)[0]
    assert queue_check.repos_under(watcher.repos, tmp_path)[0] is first
    assert first.untagged_log == []
    (folder / "src.rs").write_text("x", encoding="utf-8")
    git("add", ".")
    git("commit", "-m", "More (000001)")
    watcher.tick(1)
    second = queue_check.repos_under(watcher.repos, tmp_path)[0]
    assert second is not first
    assert [commit.subject for _, commit in second.untagged_log] == ["More (000001)"]
