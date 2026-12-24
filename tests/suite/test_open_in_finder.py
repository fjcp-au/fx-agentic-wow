import subprocess

from pathlib import Path

import pytest

from conftest import RunScript


@pytest.fixture
def world(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    (home := tmp_path / "home").mkdir()
    (macrospace := tmp_path / "macrospace").mkdir()
    (macrospace / ".macrospace").mkdir()
    (macrospace / "repo" / ".microspace").mkdir(parents=True)
    (home / ".local" / "state" / "fx-agents" / "logs").mkdir(parents=True)

    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("MICA_MICROSPACE_ROOT", str(macrospace / "repo"))
    return tmp_path


@pytest.fixture
def opened(monkeypatch: pytest.MonkeyPatch) -> list[list[str]]:
    calls: list[list[str]] = []

    def run(cmd: list[str], **kwargs: object) -> subprocess.CompletedProcess[str]:
        calls.append(cmd)
        return subprocess.CompletedProcess(cmd, 0, stdout="", stderr="")

    monkeypatch.setattr(subprocess, "run", run)
    return calls


def test_opens_a_folder_of_the_macrospace(world: Path, opened: list[list[str]], run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    folder = world / "macrospace" / "repo" / "docs"
    folder.mkdir()

    assert run_script("open-in-finder", path=str(folder)) == 0
    assert len(opened) == 1
    assert opened[0][0] == "/usr/bin/osascript"
    assert opened[0][-1] == str(folder.resolve())
    assert f"opened {folder.resolve()} in Finder" in capsys.readouterr().out


def test_opens_the_logs_under_user_state(world: Path, opened: list[list[str]], run_script: RunScript) -> None:
    logs = world / "home" / ".local" / "state" / "fx-agents" / "logs"

    assert run_script("open-in-finder", path=str(logs)) == 0
    assert [call[-1] for call in opened] == [str(logs.resolve())]


def test_the_path_is_an_argument_never_part_of_the_script_text(world: Path, opened: list[list[str]], run_script: RunScript) -> None:
    folder = world / "macrospace" / "repo" / 'a "quoted" folder'
    folder.mkdir()

    assert run_script("open-in-finder", path=str(folder)) == 0

    argv    = opened[0]
    lines   = [argv[i + 1] for i, token in enumerate(argv) if token == "-e"]
    assert argv[-1] == str(folder.resolve())
    assert not any("quoted" in line for line in lines)
    assert "on run argv" in lines
    assert 'tell application "Finder"' in lines
    assert "make new Finder window to theFolder" in lines
    assert "activate" in lines


def test_a_link_is_resolved_before_the_check(world: Path, opened: list[list[str]], run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    (world / "elsewhere").mkdir()
    (world / "macrospace" / "repo" / "sneaky").symlink_to(world / "elsewhere")

    assert run_script("open-in-finder", path=str(world / "macrospace" / "repo" / "sneaky")) == 1
    assert "outside the macrospace" in capsys.readouterr().err
    assert opened == []


def test_a_link_to_a_folder_inside_is_fine(world: Path, opened: list[list[str]], run_script: RunScript) -> None:
    (world / "macrospace" / "repo" / "real").mkdir()
    (world / "macrospace" / "repo" / "alias").symlink_to(world / "macrospace" / "repo" / "real")

    assert run_script("open-in-finder", path=str(world / "macrospace" / "repo" / "alias")) == 0
    assert opened[0][-1] == str((world / "macrospace" / "repo" / "real").resolve())


def test_refuses_a_folder_outside_every_root(world: Path, opened: list[list[str]], run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    assert run_script("open-in-finder", path=str(world)) == 1
    assert "outside the macrospace" in capsys.readouterr().err
    assert opened == []


def test_refuses_a_folder_under_secrets(world: Path, opened: list[list[str]], run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    (secret := world / "macrospace" / "repo" / "Secrets" / "keys").mkdir(parents=True)

    assert run_script("open-in-finder", path=str(secret)) == 1
    assert "secrets folder" in capsys.readouterr().err
    assert opened == []


def test_refuses_an_app_bundle(world: Path, opened: list[list[str]], run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    (app := world / "macrospace" / "repo" / "Thing.APP").mkdir()

    assert run_script("open-in-finder", path=str(app)) == 1
    assert "bundle" in capsys.readouterr().err
    assert opened == []


def test_refuses_a_folder_holding_an_info_plist(world: Path, opened: list[list[str]], run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    (bundle := world / "macrospace" / "repo" / "plugin").mkdir()
    (bundle / "Contents").mkdir()
    (bundle / "Contents" / "Info.plist").write_text("x", encoding="utf-8")

    assert run_script("open-in-finder", path=str(bundle)) == 1
    assert "bundle" in capsys.readouterr().err
    assert opened == []


def test_refuses_a_file(world: Path, opened: list[list[str]], run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    (file := world / "macrospace" / "repo" / "a.txt").write_text("x", encoding="utf-8")

    assert run_script("open-in-finder", path=str(file)) == 1
    assert "not a folder" in capsys.readouterr().err
    assert opened == []


def test_refuses_a_missing_path(world: Path, opened: list[list[str]], run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    assert run_script("open-in-finder", path=str(world / "macrospace" / "nope")) == 1
    assert "does not exist" in capsys.readouterr().err
    assert opened == []


def test_a_link_loop_is_a_missing_path(world: Path, opened: list[list[str]], run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    (loop := world / "macrospace" / "loop").symlink_to(world / "macrospace" / "loop")

    assert run_script("open-in-finder", path=str(loop)) == 1
    assert "does not exist" in capsys.readouterr().err


def test_without_a_macrospace_only_user_state_is_allowed(world: Path, opened: list[list[str]], run_script: RunScript, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    (lone := world / "lone").mkdir()
    monkeypatch.setenv("MICA_MICROSPACE_ROOT", "/")

    assert run_script("open-in-finder", path=str(lone)) == 1
    assert "outside the macrospace" in capsys.readouterr().err


def test_without_a_microspace_root_only_user_state_is_allowed(world: Path, opened: list[list[str]], run_script: RunScript, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("MICA_MICROSPACE_ROOT")

    assert run_script("open-in-finder", path=str(world / "home" / ".local" / "state" / "fx-agents" / "logs")) == 0


def test_passes_on_a_failure_of_open(world: Path, run_script: RunScript, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    monkeypatch.setattr(subprocess, "run", lambda cmd, **kw: subprocess.CompletedProcess(cmd, 3, stdout="", stderr="boom\n"))

    assert run_script("open-in-finder", path=str(world / "macrospace")) == 3
    captured = capsys.readouterr()
    assert "boom" in captured.err
    assert "opened" not in captured.out


def test_says_when_open_is_not_installed(world: Path, run_script: RunScript, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    def missing(cmd: list[str], **kwargs: object) -> subprocess.CompletedProcess[str]:
        raise FileNotFoundError(cmd[0])

    monkeypatch.setattr(subprocess, "run", missing)

    assert run_script("open-in-finder", path=str(world / "macrospace")) == 127
    assert "not installed" in capsys.readouterr().err
