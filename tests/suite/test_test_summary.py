import subprocess
import sys

from pathlib import Path

import pytest

from fake_processes import FIXTURES

from _test_summary import Log, Run


def fixture(name: str, code: int = 1) -> Run:
    return Run(code, (FIXTURES / name).read_text(encoding="utf-8"))


def failing(count: int, status: str = "FAIL", binary: str = "bin") -> Run:
    blocks = "".join(f"        {status} [   0.010s] ({i}/{count}) {binary} t{i}\n  stderr ───\n    thread 't{i}' panicked at a.rs:1:1:\n    why {i}\n\n"
                     for i in range(count))
    return Run(100, f"     Summary [   1.000s] {count} tests run: 0 passed, {count} failed, 0 skipped\n{blocks}error: test run failed\n")


def test_every_failure_is_named_but_only_the_first_few_excerpted() -> None:
    report = failing(12).report()

    assert report[0] == "12 failed:"
    assert report[1:4] == ["FAIL bin t0", "    panicked at a.rs:1:1:", "    why 0"]
    assert [line for line in report if line.startswith("FAIL")] == [f"FAIL bin t{i}" for i in range(10)]
    assert report[-2:] == ["and 2 more, by name (their output is in the log):", "  bin: t10, t11"]
    assert "    why 10" not in report


def block(status: str, name: str, *lines: str) -> str:
    body = "".join(f"    {line}\n" for line in lines)
    return f"        {status} [   0.010s] (1/9) {name}\n  stderr ───\n    thread 't' panicked at lib.rs:659:9:\n{body}\n"


def run_of(*blocks: str) -> Run:
    return Run(100, f"     Summary [   1.000s] {len(blocks)} tests run\n{''.join(blocks)}error: test run failed\n")


def golden(scenario: str, line: str = "+ [WARNING: root]") -> str:
    return block("FAIL", f"mh::scenarios {scenario}", f"golden mismatch: /r/golden/{scenario}.txt (UPDATE_GOLDEN=1 to accept)", line)


def test_failures_with_the_same_output_are_shown_once() -> None:
    report = run_of(golden("answer"), golden("http500"), block("FAIL", "mh::cli_a other", "why"), golden("pin")).report()

    assert report == [
        "4 failed:",
        "FAIL mh::scenarios answer",
        "    panicked at lib.rs:659:9:",
        "    golden mismatch: /r/golden/answer.txt (UPDATE_GOLDEN=1 to accept)",
        "    + [WARNING: root]",
        "  and 2 more with the same output:",
        "    mh::scenarios: http500, pin",
        "FAIL mh::cli_a other",
        "    panicked at lib.rs:659:9:",
        "    why",
    ]


def test_a_different_line_or_status_is_different_output() -> None:
    report = run_of(golden("answer"), golden("check", "+ [WARNING: other]"),
                    block("TIMEOUT", "mh::scenarios slow", "golden mismatch: /r/golden/slow.txt (UPDATE_GOLDEN=1 to accept)",
                          "+ [WARNING: root]")).report()

    assert [line for line in report if not line.startswith(" ")] == \
           ["3 failed:", "FAIL mh::scenarios answer", "FAIL mh::scenarios check", "TIMEOUT mh::scenarios slow"]
    assert not any("same output" in line for line in report)


def test_only_the_first_few_outputs_are_excerpted_and_the_rest_named() -> None:
    blocks = [block("FAIL", f"bin t{i}", f"why {i}") for i in range(10)] + [golden("a"), golden("b")]

    report = run_of(*blocks).report()

    assert report[-2:] == ["and 2 more, by name (their output is in the log):", "  mh::scenarios: a, b"]


def test_the_unexcerpted_name_their_status_unless_it_is_a_plain_fail() -> None:
    report = failing(11, status="TIMEOUT").report()

    assert report[-1] == "  bin: t10 (TIMEOUT)"


def test_a_huge_failure_list_is_cut_at_a_name() -> None:
    report = failing(2000, binary="some::long_binary_name").report()

    assert len("\n".join(report)) < 8200
    assert report[-1].startswith("... the report is cut short here")
    assert report[-2].endswith(tuple(f"t{i}" for i in range(2000)))


def test_no_summary_means_no_failures() -> None:
    assert Run(1, "        FAIL [   0.010s] bin t\n").failures() == []


def test_what_follows_the_failure_list_is_not_a_failures_output() -> None:
    run = Run(100, "     Summary [ 1s] x\n        TIMEOUT [ 1s] (1/1) bin t\n    (test timed out)\n\nerror: test run failed\nstray stderr\nTOTAL 1 2 3\n")

    assert run.failures()[0].excerpt == ["(test timed out)"]


def test_a_failure_without_a_panic_shows_its_last_lines() -> None:
    run = Run(100, "     Summary [ 1s] x\n        FAIL [ 1s] (1/1) bin t\n  stderr ───\n    one\n    two\n")

    assert run.failures()[0].excerpt == ["one", "two"]


def test_without_errors_the_tail_is_shown() -> None:
    run = Run(1, "".join(f"line {i}\n\n" for i in range(20)))

    assert run.report() == [f"line {i}" for i in range(10, 20)]


def test_errors_are_shown_with_the_line_they_point_at() -> None:
    run = fixture("build-error.log")

    assert run.report()[0].startswith("error")
    assert any(line.lstrip().startswith("-->") for line in run.report())


def test_long_lines_are_clipped() -> None:
    (line,) = Run(1, "x" * 500).report()

    assert len(line) == 200
    assert line.endswith("…")


def test_coverage_is_read_from_the_total_row() -> None:
    run = fixture("llvm-cov-passing.log", 0)

    assert run.coverage_line() == "coverage: lines 66.67% (1 of 3 missed), functions 66.67% (1 of 3 missed), regions 66.67% (4 of 12 missed)"
    assert run.line_coverage() == pytest.approx(66.67, abs=0.01)


def test_coverage_needs_both_the_header_and_the_total() -> None:
    text = fixture("llvm-cov-passing.log").text

    assert Run(0, text.replace("TOTAL", "NOPE")).coverage() == []
    assert Run(0, text.replace("Filename", "Name")).coverage_line() is None


def test_a_mismatched_total_row_is_not_guessed_at() -> None:
    run = Run(0, "Filename   Lines   Missed Lines   Cover\nTOTAL 3 1\n")

    assert run.coverage() == []
    assert run.line_coverage() is None


def test_a_metric_with_nothing_to_cover_is_complete() -> None:
    run = Run(0, "Filename   Lines   Missed Lines   Cover\nTOTAL 0 0 -\n")

    assert run.coverage_line() == "coverage: lines 100.00% (0 of 0 missed)"


def test_no_nextest_summary() -> None:
    assert Run(0, "nothing\n").nextest_summary() is None


def test_a_run_is_logged_from_the_given_root_with_its_output(tmp_path: Path) -> None:
    log = Log.from_name("gate", tmp_path)

    run = log.run([sys.executable, "-c", "import os; print(os.getcwd())"])

    assert log.path == tmp_path / "tmp" / "gate.log"
    assert run.ok
    assert run.lines[1:] == [str(tmp_path.resolve())]
    assert log.path.read_text(encoding="utf-8").startswith(f"$ {sys.executable} -c ")


def test_the_environment_a_run_adds_is_shown_in_the_log(tmp_path: Path) -> None:
    log = Log.from_name("gate", tmp_path)

    run = log.run([sys.executable, "-c", "import os; print(os.environ['PROBE'])"], extra_env={"PROBE": "yes"})

    assert run.lines[1:] == ["yes"]
    assert log.path.read_text(encoding="utf-8").startswith("$ PROBE=yes ")


def test_every_command_runs_without_cargos_incremental_cache(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CARGO_INCREMENTAL", "1")
    log   = Log.from_name("gate", tmp_path)
    probe = [sys.executable, "-c", "import os; print(os.environ['CARGO_INCREMENTAL'])"]

    run       = log.run(probe)
    code, out = log.read(probe)

    assert run.lines[1:] == ["0"]
    assert (code, out)   == (0, "0\n")
    assert log.path.read_text(encoding="utf-8").startswith(f"$ {sys.executable} -c ")


def test_read_returns_standard_output_and_logs_everything(tmp_path: Path) -> None:
    log = Log.from_name("gate", tmp_path)

    code, out = log.read([sys.executable, "-c", "import sys; print('data'); print('noise', file=sys.stderr); sys.exit(3)"])

    assert (code, out) == (3, "data\n")
    assert log.path.read_text(encoding="utf-8").splitlines()[1:] == ["noise", "data"]


def test_a_log_starts_empty_each_time_and_takes_notes(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    Log.from_name("gate", tmp_path).note("first")
    log = Log.from_name("gate", tmp_path)

    assert log.path.read_text(encoding="utf-8") == ""

    log.note("second")
    log.show("verdict", None, "detail")

    assert log.path.read_text(encoding="utf-8") == "second\n"
    assert capsys.readouterr().out.splitlines() == ["verdict", "detail", f"full log: {log.path} (read-file or grep it)"]


def test_a_cargo_command_runs_under_the_priority_prefix_and_the_log_shows_it(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    seen: list[list[str]] = []

    def fake(command: list[str], **_: object) -> subprocess.CompletedProcess[str]:
        seen.append(command)
        return subprocess.CompletedProcess(command, 0)

    monkeypatch.setattr(subprocess, "run", fake)
    log = Log.from_name("gate", tmp_path)

    log.run(["cargo", "build"])
    log.run(["git", "status"])

    assert seen == [["/usr/sbin/taskpolicy", "-c", "utility", "cargo", "build"], ["git", "status"]]
    assert log.path.read_text(encoding="utf-8").startswith("$ /usr/sbin/taskpolicy -c utility cargo build\n")


def test_a_cargo_read_runs_under_the_priority_prefix_and_the_log_shows_it(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    seen: list[list[str]] = []

    def fake(command: list[str], **_: object) -> subprocess.CompletedProcess[str]:
        seen.append(command)
        return subprocess.CompletedProcess(command, 0, stdout="out\n")

    monkeypatch.setattr(subprocess, "run", fake)
    log = Log.from_name("gate", tmp_path)

    log.read(["cargo", "nextest", "list"])

    assert seen == [["/usr/sbin/taskpolicy", "-c", "utility", "cargo", "nextest", "list"]]
    assert log.path.read_text(encoding="utf-8").startswith("$ /usr/sbin/taskpolicy -c utility cargo nextest list\n")
