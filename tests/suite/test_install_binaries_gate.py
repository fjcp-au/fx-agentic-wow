from pathlib import Path

import pytest

from conftest       import ITEM, Arch, RunScript
from fake_processes import FakeProcesses


@pytest.fixture
def arch(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Arch:
    """
    A fake macrospace holding the repo, with install open for immediate only and the item at install-doing
    """
    (tmp_path / ".macrospace").mkdir()
    (root := tmp_path / "repo" / ".microspace").mkdir(parents=True)
    (root / "install-binaries.toml").write_text('crates = ["crates/one"]\n', encoding="utf-8")
    (tmp_path / "home" / ".cargo" / "bin").mkdir(parents=True)
    monkeypatch.setenv("MICA_MICROSPACE_ROOT", str(root.parent))
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    monkeypatch.chdir(tmp_path)

    made = Arch(tmp_path)
    made.queues(install="immediate")
    made.item("install-doing")
    return made


@pytest.mark.parametrize("stage_tag", ["install-todo", "code-doing", "install-done"])
def test_refuses_an_item_not_in_install_doing_naming_the_threshold(arch: Arch, processes: FakeProcesses, run_script: RunScript, stage_tag: str, capsys: pytest.CaptureFixture[str]) -> None:
    arch.item(stage_tag)

    assert run_script("install-binaries", item=ITEM) == 1

    err = capsys.readouterr().err
    assert f"{ITEM} is at {stage_tag}, not install-doing" in err
    assert "the install queue is open for immediate only" in err
    assert not processes.ran("cargo install")


def test_a_missing_item_refuses(arch: Arch, processes: FakeProcesses, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    assert run_script("install-binaries") == 1
    assert "needs --item" in capsys.readouterr().err
    assert not processes.ran("cargo install")


def test_installs_an_item_in_install_doing(arch: Arch, processes: FakeProcesses, run_script: RunScript) -> None:
    assert run_script("install-binaries", item=ITEM) == 0
    assert processes.ran("cargo install")


def test_item_none_installs_without_a_stage_check(arch: Arch, processes: FakeProcesses, run_script: RunScript) -> None:
    arch.item("install-todo")

    assert run_script("install-binaries", item="none") == 0
    assert processes.ran("cargo install")
