import json
import os
import shutil
import sys
import time

from pathlib import Path

import pytest

from conftest import ITEM, Arch, Repo, RunScript


FAKE = """\
#!{python}
import json, os, sys
args = sys.argv[1:]
with open(os.environ["FAKE_LOG"], "a", encoding="utf-8") as log:
    log.write(json.dumps([os.path.basename(sys.argv[0]), *args]) + "\\n")
if os.path.basename(sys.argv[0]) == "gh":
    tags = open(os.environ["FAKE_TAGS"], encoding="utf-8").read().splitlines()
    if len(tags) > 1:
        open(os.environ["FAKE_TAGS"], "w", encoding="utf-8").write("\\n".join(tags[1:]))
    if tags[0] == "FAIL":
        sys.exit(1)
    print("" if tags[0] == "NONE" else tags[0])
elif "--help" in args:
    print("repos: miha (fx-microharness), misk (fx-microskills)")
else:
    print("fx-microharness: installed 1.70.3 (was 1.70.2): fx-microharness into ~/.cargo/bin")
    sys.exit(int(os.environ.get("FAKE_UV_EXIT", "0")))
"""


@pytest.fixture
def fakes(repo: Repo, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """
    A fake gh and uv on PATH, logging each call; origin a GitHub URL for fx-microharness
    """
    (bin_dir := tmp_path / "bin").mkdir()
    for name in ("gh", "uv"):
        (fake := bin_dir / name).write_text(FAKE.format(python=sys.executable), encoding="utf-8")
        fake.chmod(0o755)
    monkeypatch.setenv("PATH", f"{bin_dir}:{os.environ['PATH']}")
    (installer := Path.home() / ".config" / "fx-agents" / "skills" / "fx-agents-install" / "fx-agents-install.py").parent.mkdir(parents=True, exist_ok=True)
    installer.write_text("", encoding="utf-8")  # stays in misk; the user level loads it
    monkeypatch.setenv("FAKE_LOG", str(log := tmp_path / "calls.log"))
    monkeypatch.setenv("FAKE_TAGS", str(tmp_path / "tags"))
    tags(tmp_path, "v1.70.3")
    repo.git("config", "remote.origin.url", "git@github.com:fjcp-au/fx-microharness.git")
    return log


def tags(tmp_path: Path, *latest: str) -> None:
    """
    What gh says the latest release is, one answer per call; the last one repeats
    """
    (tmp_path / "tags").write_text("\n".join(latest), encoding="utf-8")


def calls(log: Path) -> list[list[str]]:
    return [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()]


@pytest.fixture
def clock(monkeypatch: pytest.MonkeyPatch) -> list[float]:
    """
    A fake clock that each sleep moves on, so waiting takes no time
    """
    now = [0.0]
    monkeypatch.setattr(time, "monotonic", lambda: now[0])
    monkeypatch.setattr(time, "sleep", lambda seconds: now.__setitem__(0, now[0] + seconds))
    return now


def test_installs_the_repos_latest_release(repo: Repo, fakes: Path, run_script: RunScript, capfd: pytest.CaptureFixture[str]) -> None:
    assert run_script("install-release", item="none") == 0

    help_call, install = calls(fakes)
    assert help_call[0] == "uv" and help_call[-1] == "--help"
    assert install[:3] == ["uv", "run", "--script"]
    assert install[3].endswith("skills/fx-agents-install/fx-agents-install.py") and Path(install[3]).is_file()
    assert install[4:] == ["fx-microharness"]
    assert "installed 1.70.3" in capfd.readouterr().out


def test_waits_for_the_version_to_be_the_latest(repo: Repo, fakes: Path, run_script: RunScript, clock: list[float], tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    tags(tmp_path, "v1.70.2", "NONE", "FAIL", "v1.70.3")

    assert run_script("install-release", item="none", version="1.70.3") == 0

    gh_calls = [c for c in calls(fakes) if c[0] == "gh"]
    assert len(gh_calls) == 4
    assert gh_calls[0][1:] == ["release", "view", "--repo", "fjcp-au/fx-microharness", "--json", "tagName", "--jq", ".tagName"]
    assert calls(fakes)[-1][-1] == "fx-microharness"
    assert "v1.70.3 is the latest release of fjcp-au/fx-microharness" in capsys.readouterr().out


def test_gives_up_when_the_version_never_becomes_the_latest(repo: Repo, fakes: Path, run_script: RunScript, clock: list[float], tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    tags(tmp_path, "v1.70.2")

    assert run_script("install-release", item="none", version="1.70.3") == 1

    assert "still isn't the latest release" in capsys.readouterr().err
    assert clock[0] >= 120
    assert not [c for c in calls(fakes) if c[-1] == "fx-microharness"]


@pytest.mark.parametrize("latest", ["v1.71.0", "v1.70.10", "v2.0.0-beta"])
def test_refuses_when_a_newer_release_is_the_latest(repo: Repo, fakes: Path, run_script: RunScript, clock: list[float], tmp_path: Path, latest: str, capsys: pytest.CaptureFixture[str]) -> None:
    tags(tmp_path, latest)

    assert run_script("install-release", item="none", version="1.70.3") == 1
    assert f"is {latest}, newer than v1.70.3" in capsys.readouterr().err
    assert clock[0] == 0


def test_passes_on_the_installers_failure(repo: Repo, fakes: Path, run_script: RunScript, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("FAKE_UV_EXIT", "1")

    assert run_script("install-release", item="none") == 1


def test_refuses_a_repo_not_in_the_catalogue(repo: Repo, fakes: Path, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    repo.git("config", "remote.origin.url", "git@github.com:fjcp-au/fx-agents-arch.git")

    assert run_script("install-release", item="none") == 1
    assert "fjcp-au/fx-agents-arch isn't in fx-agents-install's catalogue" in capsys.readouterr().err
    assert len(calls(fakes)) == 1


def test_refuses_another_owners_repo(repo: Repo, fakes: Path, run_script: RunScript) -> None:
    repo.git("config", "remote.origin.url", "git@github.com:someone/fx-microharness.git")

    assert run_script("install-release", item="none") == 1


def test_refuses_an_origin_not_on_github(repo: Repo, fakes: Path, run_script: RunScript) -> None:
    repo.git("config", "remote.origin.url", "git@gitlab.com:fjcp-au/fx-microharness.git")

    assert run_script("install-release", item="none") == 1
    assert not fakes.exists()


@pytest.mark.parametrize("version", ["v1.70.3", "1.70", "-1", "1.70.3 --all"])
def test_refuses_a_malformed_version(repo: Repo, fakes: Path, run_script: RunScript, version: str) -> None:
    assert run_script("install-release", item="none", version=version) != 0
    assert not fakes.exists()


def test_needs_gh_and_uv(repo: Repo, fakes: Path, run_script: RunScript, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    (git_only := tmp_path / "git-only").mkdir()
    (git_only / "git").symlink_to(str(shutil.which("git", path=os.environ["PATH"].split(":", 1)[1])))
    monkeypatch.setenv("PATH", str(git_only))

    assert run_script("install-release", item="none") == 1


def test_needs_the_installer_beside_it(repo: Repo, fakes: Path, run_script: RunScript, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    is_file = Path.is_file
    monkeypatch.setattr(Path, "is_file", lambda self: self.name != "fx-agents-install.py" and is_file(self))

    assert run_script("install-release", item="none") == 1
    assert "fx-agents-install isn't at" in capsys.readouterr().err


@pytest.mark.parametrize("stage_tag", ["install-todo", "publish-doing", "install-done", "code-doing"])
def test_refuses_an_item_not_in_install_doing_naming_the_threshold(repo: Repo, arch: Arch, fakes: Path, run_script: RunScript, stage_tag: str, capsys: pytest.CaptureFixture[str]) -> None:
    arch.item(stage_tag)

    assert run_script("install-release", item=ITEM) == 1

    err = capsys.readouterr().err
    assert f"{ITEM} is at {stage_tag}, not install-doing" in err
    assert "the install queue is open for immediate only" in err
    assert not fakes.exists()


def test_installs_an_item_in_install_doing(repo: Repo, arch: Arch, fakes: Path, run_script: RunScript) -> None:
    assert run_script("install-release", item=ITEM) == 0
    assert calls(fakes)[-1][-1] == "fx-microharness"


def test_item_none_installs_without_a_stage_check(repo: Repo, fakes: Path, run_script: RunScript) -> None:
    assert run_script("install-release", item="none") == 0


def test_a_missing_item_refuses(repo: Repo, arch: Arch, fakes: Path, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    assert run_script("install-release") == 1
    assert "needs --item" in capsys.readouterr().err
    assert not fakes.exists()


@pytest.mark.parametrize("item", ["12345", "abcdef", "163207x"])
def test_refuses_a_malformed_item(repo: Repo, arch: Arch, fakes: Path, run_script: RunScript, item: str) -> None:
    assert run_script("install-release", item=item) == 1
    assert not fakes.exists()


def test_refuses_an_item_that_is_not_in_the_backlog(repo: Repo, arch: Arch, fakes: Path, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    assert run_script("install-release", item="999999") == 1
    assert "matches 0 backlog items" in capsys.readouterr().err
    assert not fakes.exists()


def test_refuses_without_a_macrospace(repo: Repo, fakes: Path, run_script: RunScript, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    import _stage_gate

    monkeypatch.setattr(_stage_gate, "microspace_root", lambda: Path("/"))

    assert run_script("install-release", item=ITEM) == 1
    assert "no macrospace above" in capsys.readouterr().err


def test_refuses_a_linked_item_file(repo: Repo, arch: Arch, fakes: Path, run_script: RunScript, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    backlog = arch.base / "fx-agents-arch" / "docs" / "product-backlog"
    (elsewhere := tmp_path / "elsewhere").mkdir()
    (elsewhere / "20261212163207-x.md").write_text("tags: [install-doing]\n", encoding="utf-8")
    (backlog / "20261212163207-the-item.md").unlink()
    (backlog / "20261212163207-link.md").symlink_to(elsewhere / "20261212163207-x.md")

    assert run_script("install-release", item=ITEM) == 1
    assert "not a link" in capsys.readouterr().err


def test_refuses_an_item_with_no_tags_line(repo: Repo, arch: Arch, fakes: Path, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    (arch.base / "fx-agents-arch" / "docs" / "product-backlog" / "20261212163207-the-item.md").write_text("# no front matter\n", encoding="utf-8")

    assert run_script("install-release", item=ITEM) == 1
    assert "no tags line" in capsys.readouterr().err


def test_refuses_an_item_with_no_stage_tag(repo: Repo, arch: Arch, fakes: Path, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    (arch.base / "fx-agents-arch" / "docs" / "product-backlog" / "20261212163207-the-item.md").write_text("tags: [bug]\n", encoding="utf-8")

    assert run_script("install-release", item=ITEM) == 1
    assert "is at no stage" in capsys.readouterr().err


@pytest.mark.parametrize(("queues", "words"), [({"install": "none"}, "open to every priority"), ({"install": "ubermax"}, "closed"), ({"install": "immediate"}, "open for immediate only"), ({"install": "top"}, "open for top and above"), ({}, "unknown threshold")])
def test_the_threshold_in_the_message(repo: Repo, arch: Arch, fakes: Path, run_script: RunScript, queues: dict[str, str], words: str, capsys: pytest.CaptureFixture[str]) -> None:
    arch.item("install-todo")
    arch.queues(**queues)

    assert run_script("install-release", item=ITEM) == 1
    assert words in capsys.readouterr().err


def test_refuses_a_missing_backlog_folder(repo: Repo, arch: Arch, fakes: Path, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    shutil.rmtree(arch.base / "fx-agents-arch" / "docs" / "product-backlog")

    assert run_script("install-release", item=ITEM) == 1
    assert "must be a real folder" in capsys.readouterr().err


def test_a_section_with_no_open_for_is_open_to_every_priority(repo: Repo, arch: Arch, fakes: Path, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    arch.item("install-todo")
    (arch.base / "fx-agents-arch" / "docs" / "queues" / "queues.toml").write_text("[install]\nnotify = true\n", encoding="utf-8")

    assert run_script("install-release", item=ITEM) == 1
    assert "open to every priority" in capsys.readouterr().err
