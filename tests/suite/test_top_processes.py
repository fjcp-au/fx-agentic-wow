import os
import subprocess
import time

import pytest

from conftest       import RunScript
from fake_processes import FakeProcesses, Reply


def ps_line(pid: int, ppid: int, cpu: str, command: str, elapsed: str = "01:02:03", rss: str = "2048") -> str:
    return f"{pid:>7} {ppid:>7} {cpu:>12} {elapsed:>11} {rss:>8} {command}\n"


class TwoReads:
    """
    Replays one `ps` output per call and a clock that reads 0 then `gap`, so a test needs no real `ps` and no real wait
    """
    def __init__(self, monkeypatch: pytest.MonkeyPatch) -> None:
        self.outputs:  list[str]       = []
        self.commands: list[list[str]] = []
        self.clock:    list[float]     = [0.0, 1.0]
        self.slept:    list[float]     = []

        monkeypatch.setattr(subprocess, "run", self._run)
        monkeypatch.setattr(time, "sleep", self.slept.append)
        monkeypatch.setattr(time, "monotonic", lambda: self.clock.pop(0))

    def reads(self, first: list[str], second: list[str], gap: float = 1.0) -> None:
        self.outputs = ["".join(first), "".join(second)]
        self.clock   = [0.0, gap]

    def _run(self, command: list[str], **kwargs: object) -> subprocess.CompletedProcess[str]:
        self.commands.append(command)
        return subprocess.CompletedProcess(command, 0, stdout=self.outputs.pop(0), stderr="")


@pytest.fixture
def two_reads(monkeypatch: pytest.MonkeyPatch) -> TwoReads:
    return TwoReads(monkeypatch)


def shown(capsys: pytest.CaptureFixture[str]) -> list[str]:
    return capsys.readouterr().out.splitlines()


def pids(lines: list[str]) -> list[str]:
    return [line.split()[0] for line in lines[1:-1]]


def test_processes_are_ranked_by_the_cpu_used_between_the_reads_and_ties_by_pid(two_reads: TwoReads, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    two_reads.reads(
        [ps_line(10, 1, "00:01.00", "a"), ps_line(20, 1, "00:01.00", "b"), ps_line(30, 1, "00:01.00", "c"), ps_line(40, 1, "00:01.00", "d")],
        [ps_line(10, 1, "00:01.50", "a"), ps_line(20, 1, "00:03.00", "b"), ps_line(30, 1, "00:01.50", "c"), ps_line(40, 1, "00:01.00", "d")],
    )

    assert run_script("top-processes") == 0

    lines = shown(capsys)
    assert pids(lines) == ["20", "10", "30", "40"]
    assert lines[0].split() == ["PID", "PPID", "%CPU", "MEM", "ELAPSED", "NAME"]
    assert lines[1].split()[:3] == ["20", "1", "200.0"]
    assert lines[2].split()[2] == "50.0"
    assert lines[-1] == "(4 of 4 processes)"
    assert two_reads.slept == [1]


def test_a_long_lived_process_with_a_high_lifetime_average_ranks_below_one_busy_now(two_reads: TwoReads, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    two_reads.reads(
        [ps_line(10, 1, "5-04:03:02.00", "old", elapsed="9-00:00:00"), ps_line(20, 1, "00:00.10", "new", elapsed="00:05")],
        [ps_line(10, 1, "5-04:03:02.00", "old", elapsed="9-00:00:01"), ps_line(20, 1, "00:00.90", "new", elapsed="00:06")],
    )

    run_script("top-processes")

    assert pids(shown(capsys)) == ["20", "10"]


def test_the_rate_uses_the_measured_gap_and_the_cpu_time_shapes_are_read(two_reads: TwoReads, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    two_reads.reads(
        [ps_line(10, 1, "1-01:01:01.00", "a")],
        [ps_line(10, 1, "1-01:01:03.00", "a")],
        gap=4.0,
    )

    run_script("top-processes")

    assert shown(capsys)[1].split()[2] == "50.0"


def test_a_process_in_only_one_read_is_left_out(two_reads: TwoReads, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    two_reads.reads(
        [ps_line(10, 1, "00:01.00", "stays"), ps_line(20, 1, "00:01.00", "ends")],
        [ps_line(10, 1, "00:02.00", "stays"), ps_line(30, 1, "00:09.00", "starts")],
    )

    run_script("top-processes")

    lines = shown(capsys)
    assert pids(lines) == ["10"]
    assert lines[-1] == "(1 of 2 processes)"


def test_the_count_is_honored_and_defaults_to_fifteen(two_reads: TwoReads, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    first  = [ps_line(pid, 1, "00:00.00", f"p{pid}") for pid in range(100, 140)]
    second = [ps_line(pid, 1, f"00:{pid - 99:02d}.00", f"p{pid}") for pid in range(100, 140)]

    two_reads.reads(first, second)
    run_script("top-processes")
    assert len(pids(shown(capsys))) == 15

    two_reads.reads(first, second)
    run_script("top-processes", count="3")
    assert pids(shown(capsys)) == ["139", "138", "137"]

    two_reads.reads(first, second)
    run_script("top-processes", count="30")
    assert len(pids(shown(capsys))) == 30


@pytest.mark.parametrize("count", ["31", "0", "-2", "many"])
def test_a_count_over_thirty_or_below_one_is_refused_and_ps_never_runs(two_reads: TwoReads, run_script: RunScript, capsys: pytest.CaptureFixture[str], count: str) -> None:
    assert run_script("top-processes", count=count) == 2

    assert two_reads.commands == []


def test_the_filter_only_narrows_the_ranking_case_insensitively(two_reads: TwoReads, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    two_reads.reads(
        [ps_line(1, 0, "00:00.00", "/sbin/launchd"), ps_line(10, 1, "00:00.00", "SWIFT-build"), ps_line(11, 10, "00:00.00", "clang child")],
        [ps_line(1, 0, "00:05.00", "/sbin/launchd"), ps_line(10, 1, "00:01.00", "SWIFT-build"), ps_line(11, 10, "00:03.00", "clang child")],
    )

    run_script("top-processes", filter="swift")

    lines = shown(capsys)
    assert pids(lines) == ["10"]
    assert lines[-1] == "(1 of 3 processes)"


def test_a_filter_with_no_match_shows_the_header_and_a_zero_count(two_reads: TwoReads, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    two_reads.reads([ps_line(10, 1, "00:00.00", "a")], [ps_line(10, 1, "00:01.00", "a")])

    run_script("top-processes", filter="zzz")

    lines = shown(capsys)
    assert len(lines) == 2
    assert lines[-1] == "(0 of 1 processes)"


@pytest.mark.parametrize(("pattern", "message"), [("", "must not be empty"), ("  ", "must not be empty"), ("[", "not a regular expression"), (".*", "matches the empty string")])
def test_an_empty_bad_or_empty_matching_filter_is_refused_and_ps_never_runs(two_reads: TwoReads, run_script: RunScript, capsys: pytest.CaptureFixture[str], pattern: str, message: str) -> None:
    assert run_script("top-processes", filter=pattern) == 2

    assert message in capsys.readouterr().err
    assert two_reads.commands == []


def test_a_long_command_is_clipped_at_one_hundred_characters(two_reads: TwoReads, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    two_reads.reads([ps_line(10, 1, "00:00.00", "x" * 150), ps_line(11, 1, "00:00.00", "y" * 100)], [ps_line(10, 1, "00:01.00", "x" * 150), ps_line(11, 1, "00:00.50", "y" * 100)])

    run_script("top-processes")

    lines = shown(capsys)
    assert lines[1].endswith("x" * 100 + " …")
    assert lines[2].endswith("y" * 100)


def test_this_script_and_its_ps_are_never_ranked(two_reads: TwoReads, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    me = os.getpid()
    two_reads.reads(
        [ps_line(me, 1, "00:00.00", "top-processes"), ps_line(me + 1, me, "00:00.00", "ps"), ps_line(10, 1, "00:00.00", "other")],
        [ps_line(me, 1, "00:09.00", "top-processes"), ps_line(me + 1, me, "00:09.00", "ps"), ps_line(10, 1, "00:01.00", "other")],
    )

    run_script("top-processes")

    assert pids(shown(capsys)) == ["10"]


def test_odd_lines_and_an_unparsable_cpu_time_are_skipped(two_reads: TwoReads, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    two_reads.reads(
        ["PID PPID TIME ELAPSED COMMAND\n", "garbage\n", "x 1 00:01.00 00:01 cmd\n", "1 x 00:01.00 00:01 cmd\n", ps_line(10, 1, "bad", "a"), ps_line(20, 1, "00:01.00", "b")],
        [ps_line(10, 1, "00:05.00", "a"), ps_line(20, 1, "00:02.00", "b")],
    )

    run_script("top-processes")

    assert pids(shown(capsys)) == ["20"]


def test_a_cpu_time_that_went_backwards_counts_as_zero(two_reads: TwoReads, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    two_reads.reads([ps_line(10, 1, "00:05.00", "a")], [ps_line(10, 1, "00:04.00", "a")])

    run_script("top-processes")

    assert shown(capsys)[1].split()[2] == "0.0"


def test_only_bin_ps_is_run_with_fixed_arguments(two_reads: TwoReads, run_script: RunScript) -> None:
    two_reads.reads([ps_line(10, 1, "00:00.00", "a")], [ps_line(10, 1, "00:01.00", "a")])

    run_script("top-processes")

    assert two_reads.commands == [["/bin/ps", "-axww", "-o", "pid=,ppid=,time=,etime=,rss=,comm="]] * 2


def test_ranked_by_memory_the_biggest_comes_first_and_the_size_is_shown_in_mb_or_gb(two_reads: TwoReads, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    two_reads.reads(
        [ps_line(10, 1, "00:00.00", "busy", rss="1024"), ps_line(20, 1, "00:00.00", "big", rss="3145728"), ps_line(30, 1, "00:00.00", "mid", rss="512000"), ps_line(40, 1, "00:00.00", "odd", rss="-")],
        [ps_line(10, 1, "00:09.00", "busy", rss="1024"), ps_line(20, 1, "00:00.00", "big", rss="3145728"), ps_line(30, 1, "00:00.00", "mid", rss="512000"), ps_line(40, 1, "00:00.00", "odd", rss="-")],
    )

    run_script("top-processes", by="memory")

    lines = shown(capsys)
    assert pids(lines) == ["20", "30", "10", "40"]
    assert [" ".join(line.split()[3:5]) for line in lines[1:-1]] == ["3.0 GB", "500 MB", "1 MB", "0 MB"]


def test_by_cpu_is_the_default_and_any_other_ranking_is_refused(two_reads: TwoReads, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    assert run_script("top-processes", by="disk") == 2

    assert two_reads.commands == []


def test_only_the_process_name_is_shown_and_matched_never_its_arguments(two_reads: TwoReads, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    two_reads.reads(
        [ps_line(10, 1, "00:00.00", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"), ps_line(11, 1, "00:00.00", "/usr/bin/tool")],
        [ps_line(10, 1, "00:01.00", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"), ps_line(11, 1, "00:00.50", "/usr/bin/tool")],
    )

    run_script("top-processes", filter="usr")

    assert pids(shown(capsys)) == []

    two_reads.reads(
        [ps_line(10, 1, "00:00.00", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"), ps_line(11, 1, "00:00.00", "/usr/bin/tool")],
        [ps_line(10, 1, "00:01.00", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"), ps_line(11, 1, "00:00.50", "/usr/bin/tool")],
    )

    run_script("top-processes")

    lines = shown(capsys)
    assert [line.split(None, 6)[6] for line in lines[1:-1]] == ["Google Chrome", "tool"]


def test_a_failing_ps_prints_no_list(monkeypatch: pytest.MonkeyPatch, processes: FakeProcesses, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    def failing(command: list[str], **kwargs: object) -> subprocess.CompletedProcess[str]:
        raise subprocess.CalledProcessError(1, command)

    monkeypatch.setattr(subprocess, "run", failing)
    monkeypatch.setattr(time, "sleep", lambda seconds: None)

    with pytest.raises(subprocess.CalledProcessError):
        run_script("top-processes")

    assert capsys.readouterr().out == ""
