import os

import pytest

from conftest       import RunScript
from fake_processes import FakeProcesses, Reply


def ps_line(pid: int, ppid: int, command: str, pgid: int = 1, stat: str = "S", elapsed: str = "01:02") -> str:
    return f"{pid:>7} {ppid:>7} {pgid:>7} {stat:<5} {elapsed:>11} {command}\n"


def listing(*lines: str) -> Reply:
    return Reply(0, "".join(lines))


def shown(capsys: pytest.CaptureFixture[str]) -> list[str]:
    return capsys.readouterr().out.splitlines()


def test_the_matches_and_all_their_descendants_are_listed(processes: FakeProcesses, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    processes.reply("ps", listing(
        ps_line(1, 0, "/sbin/launchd"),
        ps_line(100, 1, "/Apps/FXMacroscope.app/Contents/MacOS/FXMacroscope"),
        ps_line(101, 100, "fx-macroharness --serve"),
        ps_line(102, 101, "sleep 100"),
        ps_line(200, 1, "/usr/bin/vim notes.txt"),
    ))

    assert run_script("list-processes", filter="macroscope") == 0

    lines = shown(capsys)
    assert [line.split()[0] for line in lines[1:-1]] == ["100", "101", "102"]
    assert lines[-1] == "(3 of 5 processes)"
    assert processes.commands == [["/bin/ps", "-axww", "-o", "pid=,ppid=,pgid=,stat=,etime=,command="]]


def test_the_header_names_the_columns(processes: FakeProcesses, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    processes.reply("ps", listing(ps_line(5, 1, "ssh host")))

    run_script("list-processes", filter="ssh")

    assert shown(capsys)[0].split() == ["PID", "PPID", "PGID", "STAT", "ELAPSED", "COMMAND"]


def test_the_filter_is_case_insensitive(processes: FakeProcesses, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    processes.reply("ps", listing(ps_line(5, 1, "SSH host")))

    run_script("list-processes", filter="ssh")

    assert shown(capsys)[-1] == "(1 of 1 processes)"


def test_nothing_matching_lists_nothing(processes: FakeProcesses, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    processes.reply("ps", listing(ps_line(5, 1, "vim")))

    run_script("list-processes", filter="ssh")

    assert shown(capsys)[1:] == ["(0 of 1 processes)"]


def test_this_script_and_its_ps_are_never_listed(processes: FakeProcesses, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    me = os.getpid()
    processes.reply("ps", listing(
        ps_line(me, 1, "python list-processes.py --filter ssh"),
        ps_line(me + 1_000_000, me, "/bin/ps -axww -o ssh"),
        ps_line(7, 1, "ssh host"),
    ))

    run_script("list-processes", filter="ssh")

    assert [line.split()[0] for line in shown(capsys)[1:-1]] == ["7"]


def test_a_long_command_is_clipped(processes: FakeProcesses, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    processes.reply("ps", listing(ps_line(5, 1, "ssh " + "x" * 400)))

    run_script("list-processes", filter="ssh")

    line = shown(capsys)[1]
    assert line.endswith(" …")
    assert line.endswith("x" * 100 + " …")
    assert "x" * 200 not in line


def test_lines_that_are_not_processes_are_skipped(processes: FakeProcesses, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    processes.reply("ps", listing("PID PPID PGID STAT ELAPSED COMMAND\n", "garbage\n", ps_line(5, 1, "ssh host")))

    run_script("list-processes", filter="ssh")

    assert shown(capsys)[-1] == "(1 of 1 processes)"


@pytest.mark.parametrize(("flags", "message"), [({}, "--filter"), ({"filter": ""}, "must not be empty"), ({"filter": "  "}, "must not be empty"), ({"filter": "("}, "not a regular expression"), ({"filter": ".*"}, "matches the empty string"), ({"filter": "^"}, "matches the empty string"), ({"filter": "|x"}, "matches the empty string"), ({"filter": "x?"}, "matches the empty string")])
def test_a_missing_empty_or_bad_filter_is_refused_and_ps_never_runs(processes: FakeProcesses, run_script: RunScript, capsys: pytest.CaptureFixture[str], flags: dict[str, str], message: str) -> None:
    assert run_script("list-processes", **flags) == 2

    assert message in capsys.readouterr().err
    assert processes.commands == []
