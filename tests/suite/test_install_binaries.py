import shutil

from pathlib import Path

import pytest

from conftest       import RunScript
from fake_processes import FakeProcesses, Reply


@pytest.fixture
def space(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    root = tmp_path / "repo"
    (root / ".microspace").mkdir(parents=True)
    other = tmp_path / "elsewhere"
    other.mkdir()
    (tmp_path / "home" / ".cargo" / "bin").mkdir(parents=True)
    monkeypatch.setenv("MICA_MICROSPACE_ROOT", str(root))
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    monkeypatch.chdir(other)
    return root


def configure(space: Path, text: str) -> None:
    (space / ".microspace" / "install-binaries.toml").write_text(text, encoding="utf-8")


def cargo_bin(space: Path) -> Path:
    return space.parent / "home" / ".cargo" / "bin"


def test_each_crate_is_installed_from_the_repo_root_whatever_the_cwd(space: Path, processes: FakeProcesses, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    configure(space, 'crates = ["crates/one", "crates/two"]\n')

    assert run_script("install-binaries", item="none") == 0

    assert processes.ran("cargo install") == [
        ["cargo", "install", "--locked", "--force", "--path", "crates/one"],
        ["cargo", "install", "--locked", "--force", "--path", "crates/two"],
    ]
    assert processes.cwds[-2:] == [space, space]
    assert capsys.readouterr().out.splitlines() == [
        "$ cargo install --locked --force --path crates/one",
        "$ cargo install --locked --force --path crates/two",
        "Installed --- restart any running session to pick it up",
    ]


def test_the_note_comes_from_the_config(space: Path, processes: FakeProcesses, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    configure(space, 'crates = ["crates/one"]\nnote = "fx-one installed"\n')

    run_script("install-binaries", item="none")

    assert capsys.readouterr().out.splitlines()[-1] == "fx-one installed"


def test_a_failed_install_stops_with_its_exit_code(space: Path, processes: FakeProcesses, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    configure(space, 'crates = ["crates/one", "crates/two"]\nbinary = "fx-one"\n')
    processes.reply("crates/one", Reply(101))

    assert run_script("install-binaries", item="none") == 101

    assert capsys.readouterr().out.splitlines()[-1] == "Install FAILED at crates/one (exit 101)"
    assert len(processes.ran("cargo install")) == 1


def test_the_installed_binary_is_shown_when_the_config_names_it(space: Path, processes: FakeProcesses, run_script: RunScript, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch) -> None:
    configure(space, 'crates = ["crates/one"]\nbinary = "fx-one"\n')
    monkeypatch.setattr(shutil, "which", lambda name: f"/cargo/bin/{name}")

    assert run_script("install-binaries", item="none") == 0

    assert ["/cargo/bin/fx-one", "--version"] in processes.commands
    assert "Installed /cargo/bin/fx-one:" in capsys.readouterr().out.splitlines()


def test_a_binary_that_is_not_on_the_path_fails(space: Path, processes: FakeProcesses, run_script: RunScript, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch) -> None:
    configure(space, 'crates = ["crates/one"]\nbinary = "fx-one"\nnote = "never shown"\n')
    monkeypatch.setattr(shutil, "which", lambda name: None)

    assert run_script("install-binaries", item="none") == 1

    assert capsys.readouterr().out.splitlines()[-1] == "Installed, but fx-one is not on PATH"


def test_retired_binaries_are_removed_including_dangling_symlinks(space: Path, processes: FakeProcesses, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    configure(space, 'crates = ["crates/one"]\nretired = ["old-file", "old-link", "never-there"]\n')
    (cargo_bin(space) / "old-file").write_text("x", encoding="utf-8")
    (cargo_bin(space) / "old-link").symlink_to(cargo_bin(space) / "gone")

    assert run_script("install-binaries", item="none") == 0

    assert not (cargo_bin(space) / "old-file").exists()
    assert not (cargo_bin(space) / "old-link").is_symlink()
    out = capsys.readouterr().out
    assert f"removed the retired {cargo_bin(space) / 'old-file'}" in out
    assert "never-there" not in out


def test_modified_tracked_files_are_refused_unless_allowed(space: Path, processes: FakeProcesses, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    configure(space, 'crates = ["crates/one"]\n')
    processes.reply("git status", Reply(0, " M crates/one/src/main.rs\n"))

    assert run_script("install-binaries", item="none") == 1

    assert "ERROR: the working tree has modified or staged tracked files" in capsys.readouterr().out
    assert not processes.ran("cargo install")
    assert ["git", "status", "--porcelain", "--untracked-files=no"] in processes.commands

    assert run_script("install-binaries", item="none", **{"allow-dirty": "true"}) == 0
    assert processes.ran("cargo install")


def test_a_missing_config_is_a_plain_message(space: Path, processes: FakeProcesses, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    assert run_script("install-binaries", item="none") == 1

    assert f"ERROR: {space / '.microspace' / 'install-binaries.toml'} is missing" in capsys.readouterr().err
    assert processes.commands == []


@pytest.mark.parametrize(
    ("text", "message"),
    [
        ("",                                      "needs crates"),
        ('crates = "crates/one"\n',               "crates must be a list of non-empty strings"),
        ('crates = ["a"]\nbinary = 3\n',          "binary must be a non-empty string"),
        ('crates = ["a"]\nretired = [""]\n',      "retired must be a list of non-empty strings"),
        ('crates = ["a"]\nretired = ["../../.ssh/id_ed25519"]\n', "retired must be plain file names"),
        ('crates = ["a"]\nretired = ["sub/file"]\n',  "retired must be plain file names"),
        ('crates = ["a"]\nretired = ["x", ".."]\n',   "retired must be plain file names"),
        ('crates = ["a"]\nretired = ["."]\n',         "retired must be plain file names"),
        ('crates = ["a"]\nretired = ["a\\\\b"]\n',    "retired must be plain file names"),
        ('crates = ["a"]\nsurprise = 1\n',        "has keys install-binaries doesn't know: surprise"),
    ],
)
def test_a_bad_config_is_named_in_a_plain_message(space: Path, processes: FakeProcesses, run_script: RunScript, capsys: pytest.CaptureFixture[str], text: str, message: str) -> None:
    configure(space, text)

    assert run_script("install-binaries", item="none") == 1

    assert message in capsys.readouterr().err
    assert processes.commands == []


def install_envs(processes: FakeProcesses) -> list[dict[str, str]]:
    return [env for command, env in zip(processes.commands, processes.envs) if command[:2] == ["cargo", "install"]]


def configure_target(space: Path, target_dir: str) -> None:
    (space / ".cargo").mkdir()
    (space / ".cargo" / "config.toml").write_text(f'[build]\ntarget-dir = "{target_dir}"\n', encoding="utf-8")


@pytest.mark.parametrize("inside", [True, False])
def test_a_linked_tmp_is_refused_and_nothing_is_installed(space: Path, processes: FakeProcesses, run_script: RunScript, capsys: pytest.CaptureFixture[str], inside: bool) -> None:
    configure(space, 'crates = ["crates/one"]\n')
    (space / "docs").mkdir()
    (space.parent / "outside").mkdir()
    (space / "tmp").symlink_to(space / "docs" if inside else space.parent / "outside")

    assert run_script("install-binaries", item="none") == 1

    assert capsys.readouterr().out.splitlines() == [f"ERROR: {space.resolve() / 'tmp'} is a link, and cargo install builds there, on the host; remove the link"]
    assert processes.ran("cargo") == []


@pytest.mark.parametrize("inside", [True, False])
def test_a_linked_configured_target_dir_is_refused_and_nothing_is_installed(space: Path, processes: FakeProcesses, run_script: RunScript, capsys: pytest.CaptureFixture[str], inside: bool) -> None:
    configure(space, 'crates = ["crates/one"]\n')
    configure_target(space, "build/out")
    (space / "docs").mkdir()
    (space.parent / "outside").mkdir()
    (space / "build").mkdir()
    (space / "build" / "out").symlink_to(space / "docs" if inside else space.parent / "outside")

    assert run_script("install-binaries", item="none") == 1

    assert f"ERROR: {space.resolve() / 'build' / 'out'} is a link" in capsys.readouterr().out
    assert processes.ran("cargo") == []


def test_the_configured_target_dir_is_the_one_cargo_is_given(space: Path, processes: FakeProcesses, run_script: RunScript) -> None:
    configure(space, 'crates = ["crates/one", "crates/two"]\n')
    configure_target(space, "build/out")

    assert run_script("install-binaries", item="none") == 0

    assert [env["CARGO_TARGET_DIR"] for env in install_envs(processes)] == [str(space.resolve() / "build" / "out")] * 2


def test_without_a_configured_target_dir_cargo_is_left_to_its_own(space: Path, processes: FakeProcesses, run_script: RunScript, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("CARGO_TARGET_DIR", raising=False)
    configure(space, 'crates = ["crates/one"]\n')
    (space / "tmp").mkdir()
    (space / "target").symlink_to(space / "tmp")

    assert run_script("install-binaries", item="none") == 0

    assert install_envs(processes)
    assert all("CARGO_TARGET_DIR" not in env for env in install_envs(processes))


def test_a_target_dir_in_the_environment_is_checked_and_passed_on_resolved(space: Path, processes: FakeProcesses, run_script: RunScript, monkeypatch: pytest.MonkeyPatch) -> None:
    configure(space, 'crates = ["crates/one"]\n')
    monkeypatch.setenv("CARGO_TARGET_DIR", "out/env")

    assert run_script("install-binaries", item="none") == 0

    assert [env["CARGO_TARGET_DIR"] for env in install_envs(processes)] == [str(space.resolve() / "out" / "env")]


def test_a_linked_target_dir_in_the_environment_is_refused(space: Path, processes: FakeProcesses, run_script: RunScript, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch) -> None:
    configure(space, 'crates = ["crates/one"]\n')
    (space.parent / "outside").mkdir()
    (space / "out").symlink_to(space.parent / "outside")
    monkeypatch.setenv("CARGO_TARGET_DIR", "out/env")

    assert run_script("install-binaries", item="none") == 1

    assert f"ERROR: {space.resolve() / 'out'} is a link" in capsys.readouterr().out
    assert processes.ran("cargo") == []
