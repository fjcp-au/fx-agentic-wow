import json
import subprocess
import time

import pytest

from conftest import RunScript


RUNTIME = "com.apple.CoreSimulator.SimRuntime.iOS-26-0"
LISTING = {
    "devices": {
        "com.apple.CoreSimulator.SimRuntime.watchOS-12-0": [{"udid": "W", "name": "Apple Watch", "isAvailable": True}],
        "com.apple.CoreSimulator.SimRuntime.iOS-27-0": [{"udid": "PAD27", "name": "iPad Air", "isAvailable": True}],
        "com.apple.CoreSimulator.SimRuntime.iOS-25-0": [{"udid": "OLD", "name": "iPhone 16", "isAvailable": True}],
        RUNTIME: [
            {"udid": "GONE", "name": "iPhone 15", "isAvailable": False},
            {"udid": "PAD",  "name": "iPad Pro",  "isAvailable": True},
            {"udid": "UDID", "name": "iPhone 17", "isAvailable": True},
        ],
    }
}
RUNNING = "123\t0\tcom.apple.SpringBoard\n"


class Simctl:
    def __init__(self) -> None:
        self.calls:   list[list[str]] = []
        self.sleeps:  list[float]     = []
        self.results: dict[str, subprocess.CompletedProcess[str] | BaseException | list[subprocess.CompletedProcess[str]]] = {}

    def sequence(self, key: str, *stdouts: str) -> None:
        self.results[key] = [subprocess.CompletedProcess([], 0, stdout=out, stderr="") for out in stdouts]

    def answer(self, key: str, stdout: str = "", returncode: int = 0, stderr: str = "") -> None:
        self.results[key] = subprocess.CompletedProcess([], returncode, stdout=stdout, stderr=stderr)

    def __call__(self, cmd: list[str], **kwargs: object) -> subprocess.CompletedProcess[str]:
        assert cmd[:2] == ["xcrun", "simctl"], cmd
        self.calls.append(cmd)
        result = self.results.get(f"{cmd[2]} {cmd[3]}") or self.results.get(cmd[2], subprocess.CompletedProcess(cmd, 0, stdout="", stderr=""))

        if isinstance(result, BaseException):
            raise result

        if isinstance(result, list):
            return result.pop(0)

        return result

    def verbs(self) -> list[str]:
        return [call[2] for call in self.calls]


@pytest.fixture
def simctl(monkeypatch: pytest.MonkeyPatch) -> Simctl:
    fake = Simctl()
    fake.answer("list", json.dumps(LISTING))
    fake.answer("spawn", RUNNING)
    monkeypatch.setattr(subprocess, "run", fake)
    monkeypatch.setattr(time, "sleep", lambda seconds: fake.sleeps.append(seconds))
    return fake


def test_repairs_and_test_boots(simctl: Simctl, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    assert run_script("sim-repair") == 0
    assert simctl.verbs() == ["shutdown", "runtime", "list", "boot", "bootstatus", "spawn", "spawn", "shutdown"]
    assert simctl.sleeps == [10]
    assert simctl.calls[1][3:] == ["dyld_shared_cache", "update", "--all", "--force"]
    assert simctl.calls[3][-1] == "UDID"
    assert "OK: iPhone 17" in capsys.readouterr().out


def test_stops_when_the_shutdown_fails(simctl: Simctl, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    simctl.answer("shutdown", returncode=1, stderr="boom")

    assert run_script("sim-repair") == 1
    assert simctl.verbs() == ["shutdown"]
    assert "ERROR: shut down every simulator failed (exit 1): boom" in capsys.readouterr().err


def test_stops_when_the_cache_rebuild_fails(simctl: Simctl, run_script: RunScript) -> None:
    simctl.answer("runtime", returncode=2, stdout="bad")

    assert run_script("sim-repair") == 1
    assert simctl.verbs() == ["shutdown", "runtime"]


def test_fails_when_no_iphone_is_available(simctl: Simctl, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    simctl.answer("list", json.dumps({"devices": {}}))

    assert run_script("sim-repair") == 1
    assert "no available iPhone simulator" in capsys.readouterr().err


def test_fails_and_shuts_down_when_springboard_is_not_running(simctl: Simctl, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    simctl.answer("spawn", "-\t1\tcom.apple.SpringBoard\n")

    assert run_script("sim-repair") == 1
    assert simctl.verbs()[-1] == "shutdown"
    assert "SpringBoard is not staying up" in capsys.readouterr().err


def test_fails_when_springboard_restarts_between_the_samples(simctl: Simctl, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    simctl.sequence("spawn", "123\t0\tcom.apple.SpringBoard\n", "456\t0\tcom.apple.SpringBoard\n")

    assert run_script("sim-repair") == 1
    assert "pids 123, 456" in capsys.readouterr().err


def test_fails_when_the_process_list_cannot_be_read(simctl: Simctl, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    simctl.answer("spawn", returncode=3, stderr="no device")

    assert run_script("sim-repair") == 1
    err = capsys.readouterr().err
    assert "cannot list the test simulator's processes (exit 3)" in err
    assert "SpringBoard" not in err
    assert simctl.verbs()[-1] == "shutdown"


def test_fails_when_the_test_simulator_will_not_shut_down(simctl: Simctl, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    simctl.answer("shutdown UDID", returncode=1, stderr="stuck")

    assert run_script("sim-repair") == 1
    captured = capsys.readouterr()
    assert "the test simulator did not shut down (exit 1): stuck" in captured.err
    assert "OK" not in captured.out


def test_fails_when_the_boot_does_not_finish(simctl: Simctl, run_script: RunScript) -> None:
    simctl.answer("bootstatus", returncode=1, stderr="crashed")

    assert run_script("sim-repair") == 1
    assert simctl.verbs() == ["shutdown", "runtime", "list", "boot", "bootstatus", "shutdown"]


def test_fails_on_a_timeout(simctl: Simctl, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    simctl.results["shutdown"] = subprocess.TimeoutExpired("xcrun", 1)

    assert run_script("sim-repair") == 1
    assert "did not finish" in capsys.readouterr().err


def test_fails_when_xcrun_is_missing(simctl: Simctl, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    simctl.results["shutdown"] = FileNotFoundError("xcrun")

    assert run_script("sim-repair") == 1
    assert "cannot run xcrun simctl shutdown all" in capsys.readouterr().err
