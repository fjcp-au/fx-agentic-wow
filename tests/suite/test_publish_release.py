import fcntl
import hashlib
import json
import os
import shutil
import subprocess
import sys
import threading
import time

from collections.abc import Iterator
from contextlib      import contextmanager
from pathlib         import Path

import pytest

from conftest import ITEM, Arch, Repo, RunScript


FAKE_GH = """\
#!{python}
import json, os, sys
args = sys.argv[1:]
with open(os.environ["FAKE_GH_LOG"], "a", encoding="utf-8") as log:
    log.write(json.dumps(args) + "\\n")
states = os.environ.get("FAKE_GH_STATE", "missing").split(",")
views = sum(1 for line in open(os.environ["FAKE_GH_LOG"], encoding="utf-8") if "tagName,isDraft,isPrerelease" in line)
state = states[min(max(views, 1), len(states)) - 1]
if args[:3] == ["release", "view", "--repo"]:
    match os.environ.get("FAKE_GH_LATEST", ""):
        case "":      sys.exit(print("release not found", file=sys.stderr) or 1)
        case "error": sys.exit(print("HTTP 502", file=sys.stderr) or 1)
        case latest:  print(json.dumps({{"tagName": latest}}))
elif args[:2] == ["release", "view"] and "tagName,isDraft,isPrerelease" in args:
    flags = {{"exists": (False, False), "draft": (True, False), "draft-pre": (True, True), "prerelease": (False, True)}}
    match state:
        case "exists" | "draft" | "draft-pre" | "prerelease":
            print(json.dumps({{"tagName": args[2], "isDraft": flags[state][0], "isPrerelease": flags[state][1]}}))
        case "missing": sys.exit(print("release not found", file=sys.stderr) or 1)
        case _:         sys.exit(print("HTTP 502", file=sys.stderr) or 1)
elif args[:2] == ["release", "view"]:
    print("https://github.com/owner/name/releases/tag/" + args[2])
elif args[:2] == ["release", "create"] and os.environ.get("FAKE_GH_CREATE_422") and not os.path.exists(os.environ["FAKE_GH_LOG"] + ".422"):
    open(os.environ["FAKE_GH_LOG"] + ".422", "w").close()
    sys.exit(print("HTTP 422: Validation Failed (ReleaseAsset.name already exists)", file=sys.stderr) or 1)
elif os.environ.get("FAKE_GH_FAIL") == args[1]:
    sys.exit(1)
"""


@pytest.fixture
def gh(repo: Repo, arch: Arch, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """
    A fake gh on PATH, logging each call; a GitHub origin URL, and a pushed tag v1.4.0
    """
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    (fake := bin_dir / "gh").write_text(FAKE_GH.format(python=sys.executable), encoding="utf-8")
    fake.chmod(0o755)
    monkeypatch.setenv("PATH", f"{bin_dir}:{os.environ['PATH']}")
    monkeypatch.setenv("FAKE_GH_LOG", str(log := tmp_path / "gh.log"))

    arch.item("publish-doing")
    point_origin(repo, "git@github.com:owner/name.git")
    tag_and_push(repo, "v1.4.0")
    return log


def point_origin(repo: Repo, url: str) -> None:
    """
    Give origin a remote-looking URL, which insteadOf maps back to the bare repo
    """
    repo.git("config", "remote.origin.url", url)
    repo.git("config", "--add", f"url.{repo.origin}.insteadOf", url)


def tag_and_push(repo: Repo, tag: str) -> None:
    repo.git("tag", "--annotate", tag, "--message", f"{tag}: things")
    repo.git("push", "--quiet", "origin", tag)


def assets(repo: Repo, *names: str) -> Path:
    (directory := repo.root / "tmp" / "release").mkdir(parents=True)
    for name in names:
        (directory / name).write_text(f"{name}\n", encoding="utf-8")
    return directory


def calls(log: Path) -> list[list[str]]:
    return [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()]


def test_creates_a_release_with_the_files_and_their_sums(repo: Repo, gh: Path, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    directory = assets(repo, "b.tar.gz", "a.zip")

    assert run_script("publish-release", item=ITEM, version="1.4.0", assets="tmp/release", notes="New things") == 0

    sums = (directory / "SHA256SUMS").read_text(encoding="utf-8").splitlines()
    assert [line.split("  ")[1] for line in sums] == ["a.zip", "b.tar.gz"]

    create = calls(gh)[1]
    assert create[:3] == ["release", "create", "v1.4.0"]
    assert ["--repo", "owner/name"] == create[3:5]
    assert "--verify-tag" in create
    assert create[create.index("--notes") + 1] == "New things"
    assert create[create.index("--") + 1:] == [str(directory / n) for n in ("a.zip", "b.tar.gz", "SHA256SUMS")]
    assert "created the release v1.4.0 of owner/name" in capsys.readouterr().out


def test_reruns_the_create_once_when_gh_deleted_its_draft_after_a_422(repo: Repo, gh: Path, run_script: RunScript, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    monkeypatch.setenv("FAKE_GH_CREATE_422", "1")
    assets(repo, "a.zip")

    assert run_script("publish-release", item=ITEM, version="1.4.0", assets="tmp/release") == 0
    assert [c[1] for c in calls(gh)] == ["view", "create", "view", "create", "view"]
    captured = capsys.readouterr()
    assert "deleted the draft of v1.4.0 (HTTP 422)" in captured.out
    assert "created the release v1.4.0 of owner/name" in captured.out
    assert "ReleaseAsset.name already exists" in captured.err


def test_uploads_to_the_draft_found_after_a_422(repo: Repo, gh: Path, run_script: RunScript, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    monkeypatch.setenv("FAKE_GH_CREATE_422", "1")
    monkeypatch.setenv("FAKE_GH_STATE", "missing,draft-pre")
    assets(repo, "a.zip")

    assert run_script("publish-release", item=ITEM, version="1.4.0", assets="tmp/release") == 0
    assert [c[1] for c in calls(gh)] == ["view", "create", "view", "upload", "edit", "view"]
    assert "published it, as a pre-release" in capsys.readouterr().out


def test_stops_after_a_second_failure(repo: Repo, gh: Path, run_script: RunScript, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("FAKE_GH_CREATE_422", "1")
    monkeypatch.setenv("FAKE_GH_FAIL", "create")
    assets(repo, "a.zip")

    assert run_script("publish-release", item=ITEM, version="1.4.0", assets="tmp/release") == 1
    assert [c[1] for c in calls(gh)] == ["view", "create", "view", "create"]


def test_does_not_rerun_a_create_that_failed_for_another_reason(repo: Repo, gh: Path, run_script: RunScript, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("FAKE_GH_FAIL", "create")
    assets(repo, "a.zip")

    assert run_script("publish-release", item=ITEM, version="1.4.0", assets="tmp/release") == 1
    assert [c[1] for c in calls(gh)] == ["view", "create"]


def test_the_sums_match_shasum(repo: Repo, gh: Path, run_script: RunScript) -> None:
    directory = assets(repo, "a.zip")
    assert run_script("publish-release", item=ITEM, version="1.4.0", assets="tmp/release") == 0

    shasum = subprocess.run(["shasum", "-a", "256", "a.zip"], cwd=directory, check=True, text=True, capture_output=True).stdout
    assert (directory / "SHA256SUMS").read_text(encoding="utf-8") == shasum


def test_uses_the_tag_annotation_without_notes(repo: Repo, gh: Path, run_script: RunScript) -> None:
    assets(repo, "a.zip")

    assert run_script("publish-release", item=ITEM, version="1.4.0", assets="tmp/release") == 0
    create = calls(gh)[1]
    assert create[create.index("--notes") + 1] == "v1.4.0: things"
    assert "--notes-from-tag" not in create


def test_uses_the_tag_name_for_a_lightweight_tag_without_a_message(repo: Repo, gh: Path, run_script: RunScript) -> None:
    repo.git("commit", "--quiet", "--allow-empty", "--allow-empty-message", "--message", "")
    repo.git("tag", "v1.6.0")
    repo.git("push", "--quiet", "origin", "v1.6.0")
    assets(repo, "a.zip")

    assert run_script("publish-release", item=ITEM, version="1.6.0", assets="tmp/release") == 0
    create = calls(gh)[1]
    assert create[create.index("--notes") + 1] == "v1.6.0"


def test_uploads_to_an_existing_release(repo: Repo, gh: Path, run_script: RunScript, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    monkeypatch.setenv("FAKE_GH_STATE", "exists")
    assets(repo, "a.zip")

    assert run_script("publish-release", item=ITEM, version="1.4.0", assets="tmp/release", notes="ignored") == 0

    upload = calls(gh)[1]
    assert upload[:3] == ["release", "upload", "v1.4.0"]
    assert "--clobber" in upload
    assert "--notes" not in upload
    assert "updated the release v1.4.0" in capsys.readouterr().out
    assert not [c for c in calls(gh) if c[:2] == ["release", "edit"]]


@pytest.mark.parametrize("state", ["exists", "prerelease"])
def test_leaves_a_published_release_as_it_is(repo: Repo, gh: Path, run_script: RunScript, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], state: str) -> None:
    monkeypatch.setenv("FAKE_GH_STATE", state)
    assets(repo, "a.zip")

    assert run_script("publish-release", item=ITEM, version="1.4.0", assets="tmp/release") == 0
    assert "draft" not in capsys.readouterr().out
    assert [c[1] for c in calls(gh)] == ["view", "upload", "view"]


def test_publishes_a_draft_release_and_marks_it_latest(repo: Repo, gh: Path, run_script: RunScript, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    monkeypatch.setenv("FAKE_GH_STATE", "draft")
    assets(repo, "a.zip")

    assert run_script("publish-release", item=ITEM, version="1.4.0", assets="tmp/release", notes="ignored") == 0

    made = calls(gh)
    assert [c[1] for c in made] == ["view", "upload", "view", "edit", "view"]
    assert made[3] == ["release", "edit", "v1.4.0", "--repo", "owner/name", "--draft=false", "--latest"]

    out = capsys.readouterr().out
    assert "updated the release v1.4.0" in out
    assert "v1.4.0 was a draft: published it, and marked it latest" in out


def edit_call(gh: Path) -> list[str]:
    return next(c for c in calls(gh) if c[:2] == ["release", "edit"])


@pytest.mark.parametrize("latest", ["v1.3.0", "v1.4.0-rc.1", "v0.9.9"])
def test_a_draft_newer_than_the_latest_is_marked_latest(repo: Repo, gh: Path, run_script: RunScript, monkeypatch: pytest.MonkeyPatch, latest: str) -> None:
    monkeypatch.setenv("FAKE_GH_STATE", "draft")
    monkeypatch.setenv("FAKE_GH_LATEST", latest)
    assets(repo, "a.zip")

    assert run_script("publish-release", item=ITEM, version="1.4.0", assets="tmp/release") == 0
    assert "--latest" in edit_call(gh)


def test_a_draft_older_than_the_latest_is_published_without_moving_latest(repo: Repo, gh: Path, run_script: RunScript, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    monkeypatch.setenv("FAKE_GH_STATE", "draft")
    monkeypatch.setenv("FAKE_GH_LATEST", "v1.5.0")
    assets(repo, "a.zip")

    assert run_script("publish-release", item=ITEM, version="1.4.0", assets="tmp/release") == 0
    assert edit_call(gh) == ["release", "edit", "v1.4.0", "--repo", "owner/name", "--draft=false"]
    assert "published it, not marked latest: v1.5.0 is newer" in capsys.readouterr().out


def test_a_draft_is_not_marked_latest_when_the_latest_cannot_be_compared(repo: Repo, gh: Path, run_script: RunScript, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    monkeypatch.setenv("FAKE_GH_STATE", "draft")
    monkeypatch.setenv("FAKE_GH_LATEST", "nightly")
    assets(repo, "a.zip")

    assert run_script("publish-release", item=ITEM, version="1.4.0", assets="tmp/release") == 0
    assert "--latest" not in edit_call(gh)
    assert "couldn't compare it with the latest release nightly" in capsys.readouterr().out


def test_stops_when_the_latest_release_cannot_be_read(repo: Repo, gh: Path, run_script: RunScript, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("FAKE_GH_STATE", "draft")
    monkeypatch.setenv("FAKE_GH_LATEST", "error")
    assets(repo, "a.zip")

    assert run_script("publish-release", item=ITEM, version="1.4.0", assets="tmp/release") == 1
    assert [c[1] for c in calls(gh)] == ["view", "upload", "view"]


def test_does_not_publish_a_draft_whose_upload_failed(repo: Repo, gh: Path, run_script: RunScript, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("FAKE_GH_STATE", "draft")
    monkeypatch.setenv("FAKE_GH_FAIL", "upload")
    assets(repo, "a.zip")

    assert run_script("publish-release", item=ITEM, version="1.4.0", assets="tmp/release") == 1
    assert [c[1] for c in calls(gh)] == ["view", "upload"]


def test_publishes_a_draft_pre_release_without_marking_it_latest(repo: Repo, gh: Path, run_script: RunScript, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    monkeypatch.setenv("FAKE_GH_STATE", "draft-pre")
    assets(repo, "a.zip")

    assert run_script("publish-release", item=ITEM, version="1.4.0", assets="tmp/release") == 0
    assert [c[1] for c in calls(gh)] == ["view", "upload", "edit", "view"]
    assert edit_call(gh) == ["release", "edit", "v1.4.0", "--repo", "owner/name", "--draft=false"]
    assert "published it, as a pre-release (not marked latest)" in capsys.readouterr().out


def test_a_draft_with_a_pre_release_version_is_not_marked_latest(repo: Repo, gh: Path, run_script: RunScript, monkeypatch: pytest.MonkeyPatch) -> None:
    tag_and_push(repo, "v1.5.0-rc.1")
    monkeypatch.setenv("FAKE_GH_STATE", "draft")
    assets(repo, "a.zip")

    assert run_script("publish-release", item=ITEM, version="1.5.0-rc.1", assets="tmp/release") == 0
    assert "--latest" not in edit_call(gh)


def test_stops_when_the_draft_cannot_be_published(repo: Repo, gh: Path, run_script: RunScript, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("FAKE_GH_STATE", "draft")
    monkeypatch.setenv("FAKE_GH_FAIL", "edit")
    assets(repo, "a.zip")

    assert run_script("publish-release", item=ITEM, version="1.4.0", assets="tmp/release") == 1
    assert [c[1] for c in calls(gh)] == ["view", "upload", "view", "edit"]


def test_stops_when_gh_fails(repo: Repo, gh: Path, run_script: RunScript, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("FAKE_GH_FAIL", "create")
    assets(repo, "a.zip")

    assert run_script("publish-release", item=ITEM, version="1.4.0", assets="tmp/release") == 1
    assert len(calls(gh)) == 2


def test_stops_when_it_cannot_tell_whether_the_release_exists(repo: Repo, gh: Path, run_script: RunScript, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("FAKE_GH_STATE", "error")
    assets(repo, "a.zip")

    assert run_script("publish-release", item=ITEM, version="1.4.0", assets="tmp/release") == 1
    assert len(calls(gh)) == 1


@pytest.mark.parametrize("version", ["v1.4.0", "1.4", "-1.4.0", "1.4.0; rm"])
def test_refuses_a_malformed_version(repo: Repo, gh: Path, run_script: RunScript, version: str) -> None:
    assets(repo, "a.zip")

    assert run_script("publish-release", item=ITEM, version=version, assets="tmp/release") != 0
    assert not gh.exists()


def test_refuses_a_missing_tag(repo: Repo, gh: Path, run_script: RunScript) -> None:
    assets(repo, "a.zip")

    assert run_script("publish-release", item=ITEM, version="9.9.9", assets="tmp/release") == 1
    assert not gh.exists()


def test_refuses_a_tag_that_is_not_pushed(repo: Repo, gh: Path, run_script: RunScript) -> None:
    repo.git("tag", "--annotate", "v1.5.0", "--message", "v1.5.0")
    assets(repo, "a.zip")

    assert run_script("publish-release", item=ITEM, version="1.5.0", assets="tmp/release") == 1
    assert not gh.exists()


def test_refuses_a_tag_pushed_differently(repo: Repo, gh: Path, run_script: RunScript) -> None:
    repo.git("tag", "--delete", "v1.4.0")
    repo.commit("later.txt")
    repo.git("tag", "--annotate", "v1.4.0", "--message", "moved")
    assets(repo, "a.zip")

    assert run_script("publish-release", item=ITEM, version="1.4.0", assets="tmp/release") == 1


def test_refuses_an_origin_not_on_github(repo: Repo, gh: Path, run_script: RunScript) -> None:
    point_origin(repo, "git@gitlab.com:owner/name.git")
    assets(repo, "a.zip")

    assert run_script("publish-release", item=ITEM, version="1.4.0", assets="tmp/release") == 1
    assert not gh.exists()


@pytest.mark.parametrize("url", ["https://github.com/owner/name.git", "https://github.com/owner/name", "ssh://git@github.com/owner/name.git"])
def test_reads_each_form_of_github_url(repo: Repo, gh: Path, run_script: RunScript, url: str) -> None:
    point_origin(repo, url)
    assets(repo, "a.zip")

    assert run_script("publish-release", item=ITEM, version="1.4.0", assets="tmp/release") == 0
    assert calls(gh)[0][3:5] == ["--repo", "owner/name"]


@pytest.mark.parametrize("path", ["..", "/etc", ".", "tmp/../.."])
def test_refuses_a_directory_outside_the_microspace(repo: Repo, gh: Path, run_script: RunScript, path: str) -> None:
    assert run_script("publish-release", item=ITEM, version="1.4.0", assets=path) == 1
    assert not gh.exists()


def test_refuses_a_hidden_directory(repo: Repo, gh: Path, run_script: RunScript) -> None:
    (hidden := repo.root / ".secrets").mkdir()
    (hidden / "key").write_text("k", encoding="utf-8")

    assert run_script("publish-release", item=ITEM, version="1.4.0", assets=".secrets") == 1
    assert not gh.exists()


def test_refuses_a_missing_directory(repo: Repo, gh: Path, run_script: RunScript) -> None:
    assert run_script("publish-release", item=ITEM, version="1.4.0", assets="tmp/nothing") == 1


def test_refuses_an_empty_directory(repo: Repo, gh: Path, run_script: RunScript) -> None:
    directory = assets(repo)
    (directory / "SHA256SUMS").write_text("stale\n", encoding="utf-8")

    assert run_script("publish-release", item=ITEM, version="1.4.0", assets="tmp/release") == 1
    assert not gh.exists()


@pytest.mark.parametrize("odd", ["subdir", "link", ".hidden"])
def test_refuses_anything_but_regular_files(repo: Repo, gh: Path, run_script: RunScript, odd: str) -> None:
    directory = assets(repo, "a.zip")
    match odd:
        case "subdir":  (directory / odd).mkdir()
        case "link":    (directory / odd).symlink_to("/etc/hosts")
        case ".hidden": (directory / odd).write_text("x", encoding="utf-8")

    assert run_script("publish-release", item=ITEM, version="1.4.0", assets="tmp/release") == 1
    assert not gh.exists()


def test_needs_gh(repo: Repo, gh: Path, run_script: RunScript, monkeypatch: pytest.MonkeyPatch) -> None:
    (git_only := gh.parent / "git-only").mkdir()
    (git_only / "git").symlink_to(str(shutil.which("git", path=os.environ["PATH"].split(":", 1)[1])))
    monkeypatch.setenv("PATH", str(git_only))
    assets(repo, "a.zip")

    assert run_script("publish-release", item=ITEM, version="1.4.0", assets="tmp/release") == 1


FORMULA = """\
class Name < Formula
  homepage "https://github.com/owner/name"
  version "1.3.0"
  url "https://github.com/owner/name/releases/download/v#{version}/name-#{version}.tar.gz",
      using: Strategy
  sha256 "%s"
end
"""

CASK = """\
cask "name" do
  version "1.3.0"
  sha256 "%s"

  url "https://github.com/owner/name/releases/download/v#{version}/Name-#{version}.zip"
  homepage "https://github.com/owner/name"
end
"""

OTHER = FORMULA.replace("owner/name", "owner/other")

OLD_SHA = "0" * 64


def sha_of(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def make_tap(tmp_path: Path, files: dict[str, str], where: str = "tap") -> Path:
    """
    A tap checkout with an origin, holding the given files by their paths in the tap
    """
    origin = tmp_path / "tap-origin.git"
    tap    = tmp_path / where
    subprocess.run(["git", "init", "--quiet", "--bare", "--initial-branch=main", origin], check=True)
    subprocess.run(["git", "init", "--quiet", "--initial-branch=main", tap], check=True)

    def git(*args: str) -> None:
        subprocess.run(["git", "-C", str(tap), *args], check=True, capture_output=True)

    git("remote", "add", "origin", str(origin))

    for relative, text in files.items():
        (path := tap / relative).parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    git("add", "--all")
    git("commit", "--quiet", "--allow-empty", "--message", "the tap")
    git("push", "--quiet", "--set-upstream", "origin", "main")
    return tap


def tap_log(tap: Path) -> str:
    return subprocess.run(["git", "-C", str(tap), "log", "--format=%s%n%b", "origin/main"], check=True, text=True, capture_output=True).stdout


@pytest.fixture(autouse=True)
def no_tap(monkeypatch: pytest.MonkeyPatch) -> None:
    """
    Keep every test away from the real tap, which sits above this checkout
    """
    monkeypatch.setenv("FX_HOMEBREW_TAP", "")


@pytest.fixture
def tap(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    tap = make_tap(tmp_path, {"Formula/name.rb": FORMULA % OLD_SHA, "Casks/name.rb": CASK % OLD_SHA, "Formula/other.rb": OTHER % OLD_SHA})
    monkeypatch.setenv("FX_HOMEBREW_TAP", str(tap))
    return tap


def test_updates_the_formulae_and_casks_of_the_repo_and_pushes(repo: Repo, gh: Path, tap: Path, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    assets(repo, "name-1.4.0.tar.gz", "Name-1.4.0.zip", "unrelated.txt")

    assert run_script("publish-release", item=ITEM, version="1.4.0", assets="tmp/release") == 0

    formula = (tap / "Formula" / "name.rb").read_text(encoding="utf-8")
    cask    = (tap / "Casks" / "name.rb").read_text(encoding="utf-8")
    assert 'version "1.4.0"' in formula
    assert f'sha256 "{sha_of("name-1.4.0.tar.gz\n")}"' in formula
    assert 'version "1.4.0"' in cask
    assert f'sha256 "{sha_of("Name-1.4.0.zip\n")}"' in cask
    assert (tap / "Formula" / "other.rb").read_text(encoding="utf-8") == OTHER % OLD_SHA

    assert tap_log(tap).startswith("name 1.4.0\nCo-Authored-By: Micah <micah@ai.fjcp.au>")
    assert "updated the tap: name.rb, name.rb to 1.4.0" in capsys.readouterr().out


def test_leaves_the_tap_alone_when_it_already_holds_the_release(repo: Repo, gh: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    current = FORMULA.replace("1.3.0", "1.4.0") % sha_of("name-1.4.0.tar.gz\n")
    tap     = make_tap(tmp_path, {"Formula/name.rb": current})
    monkeypatch.setenv("FX_HOMEBREW_TAP", str(tap))
    assets(repo, "name-1.4.0.tar.gz")

    assert run_script("publish-release", item=ITEM, version="1.4.0", assets="tmp/release") == 0
    assert "name 1.4.0" not in tap_log(tap)
    assert "the tap already holds 1.4.0 of owner/name" in capsys.readouterr().out


def test_leaves_the_tap_alone_for_a_repo_it_has_nothing_for(repo: Repo, gh: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    monkeypatch.setenv("FX_HOMEBREW_TAP", str(make_tap(tmp_path, {"Formula/other.rb": OTHER % OLD_SHA})))
    assets(repo, "a.zip")

    assert run_script("publish-release", item=ITEM, version="1.4.0", assets="tmp/release") == 0
    assert "the tap has nothing for owner/name" in capsys.readouterr().out


def test_leaves_the_tap_alone_for_a_pre_release(repo: Repo, gh: Path, tap: Path, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    tag_and_push(repo, "v1.5.0-rc.1")
    assets(repo, "name-1.5.0-rc.1.tar.gz")

    assert run_script("publish-release", item=ITEM, version="1.5.0-rc.1", assets="tmp/release") == 0
    assert (tap / "Formula" / "name.rb").read_text(encoding="utf-8") == FORMULA % OLD_SHA
    assert "is a pre-release" in capsys.readouterr().out


def test_leaves_the_tap_alone_for_a_release_flagged_as_a_pre_release(repo: Repo, gh: Path, tap: Path, run_script: RunScript, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    monkeypatch.setenv("FAKE_GH_STATE", "draft-pre")
    assets(repo, "name-1.4.0.tar.gz")

    assert run_script("publish-release", item=ITEM, version="1.4.0", assets="tmp/release") == 0
    assert (tap / "Formula" / "name.rb").read_text(encoding="utf-8") == FORMULA % OLD_SHA
    assert "is a pre-release" in capsys.readouterr().out


def test_skips_the_tap_when_told_there_is_none(repo: Repo, gh: Path, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    assets(repo, "a.zip")

    assert run_script("publish-release", item=ITEM, version="1.4.0", assets="tmp/release") == 0
    assert "no homebrew tap found" in capsys.readouterr().out


@pytest.mark.parametrize("where", ["homebrew-tap", "tools/homebrew-tap"])
def test_finds_the_tap_above_the_microspace(repo: Repo, gh: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, run_script: RunScript, where: str) -> None:
    monkeypatch.delenv("FX_HOMEBREW_TAP")
    (tmp_path / "tools").mkdir()
    tap = make_tap(tmp_path, {"Formula/name.rb": FORMULA % OLD_SHA}, where)
    assets(repo, "name-1.4.0.tar.gz")

    assert run_script("publish-release", item=ITEM, version="1.4.0", assets="tmp/release") == 0
    assert 'version "1.4.0"' in (tap / "Formula" / "name.rb").read_text(encoding="utf-8")


def test_refuses_a_tap_override_that_is_not_a_checkout(repo: Repo, gh: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, run_script: RunScript) -> None:
    monkeypatch.setenv("FX_HOMEBREW_TAP", str(tmp_path))
    assets(repo, "a.zip")

    assert run_script("publish-release", item=ITEM, version="1.4.0", assets="tmp/release") == 1
    assert len(calls(gh)) == 3


def test_stops_for_an_asset_the_release_does_not_hold(repo: Repo, gh: Path, tap: Path, run_script: RunScript) -> None:
    assets(repo, "name-1.4.0.tar.gz")

    assert run_script("publish-release", item=ITEM, version="1.4.0", assets="tmp/release") == 1
    assert (tap / "Formula" / "name.rb").read_text(encoding="utf-8") == FORMULA % OLD_SHA
    assert (tap / "Casks" / "name.rb").read_text(encoding="utf-8") == CASK % OLD_SHA


def test_stops_for_a_formula_with_no_url(repo: Repo, gh: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, run_script: RunScript) -> None:
    monkeypatch.setenv("FX_HOMEBREW_TAP", str(make_tap(tmp_path, {"Formula/name.rb": 'homepage "https://github.com/owner/name"\n'})))
    assets(repo, "a.zip")

    assert run_script("publish-release", item=ITEM, version="1.4.0", assets="tmp/release") == 1


def test_stops_for_a_tap_with_uncommitted_changes(repo: Repo, gh: Path, tap: Path, run_script: RunScript) -> None:
    (tap / "Formula" / "other.rb").write_text("edited\n", encoding="utf-8")
    assets(repo, "name-1.4.0.tar.gz", "Name-1.4.0.zip")

    assert run_script("publish-release", item=ITEM, version="1.4.0", assets="tmp/release") == 1
    assert (tap / "Formula" / "name.rb").read_text(encoding="utf-8") == FORMULA % OLD_SHA


def test_stops_when_the_tap_cannot_be_updated(repo: Repo, gh: Path, tap: Path, run_script: RunScript) -> None:
    subprocess.run(["git", "-C", str(tap), "remote", "set-url", "origin", str(tap / "nowhere")], check=True)
    assets(repo, "name-1.4.0.tar.gz", "Name-1.4.0.zip")

    assert run_script("publish-release", item=ITEM, version="1.4.0", assets="tmp/release") == 1


@contextmanager
def holding_lock(tap: Path) -> Iterator[None]:
    """
    Stand in for another run of publish-release that is using the tap
    """
    with (tap / ".git" / "publish-release.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        yield
        fcntl.flock(lock, fcntl.LOCK_UN)


def commit_elsewhere(tmp_path: Path, name: str, text: str) -> Path:
    """
    A second clone of the tap's origin with one commit made in it, ready to push
    """
    other = tmp_path / name
    subprocess.run(["git", "clone", "--quiet", str(tmp_path / "tap-origin.git"), other], check=True, capture_output=True)
    (other / "Formula" / "other.rb").write_text(text, encoding="utf-8")
    subprocess.run(["git", "-C", str(other), "commit", "--quiet", "--all", "--message", name], check=True)
    return other


def test_waits_for_another_run_to_finish_with_the_tap(repo: Repo, gh: Path, tap: Path, tmp_path: Path, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    other   = commit_elsewhere(tmp_path, "the other run", OTHER.replace("1.3.0", "9.9.9") % OLD_SHA)
    holding = threading.Event()
    assets(repo, "name-1.4.0.tar.gz", "Name-1.4.0.zip")

    def the_other_run() -> None:
        with holding_lock(tap):
            holding.set()
            time.sleep(0.5)
            subprocess.run(["git", "-C", str(other), "push", "--quiet", "origin", "HEAD:main"], check=True)

    thread = threading.Thread(target=the_other_run)
    thread.start()
    holding.wait()

    assert run_script("publish-release", item=ITEM, version="1.4.0", assets="tmp/release") == 0
    thread.join()

    assert "waiting for another release to finish with the tap" in capsys.readouterr().out
    assert 'version "1.4.0"' in (tap / "Formula" / "name.rb").read_text(encoding="utf-8")
    assert 'version "9.9.9"' in (tap / "Formula" / "other.rb").read_text(encoding="utf-8")
    assert "name 1.4.0" in tap_log(tap)
    assert "the other run" in tap_log(tap)


def test_gives_up_waiting_for_the_lock(repo: Repo, gh: Path, tap: Path, monkeypatch: pytest.MonkeyPatch, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    monkeypatch.setenv("FX_HOMEBREW_TAP_WAIT", "0.3")
    assets(repo, "name-1.4.0.tar.gz", "Name-1.4.0.zip")

    with holding_lock(tap):
        assert run_script("publish-release", item=ITEM, version="1.4.0", assets="tmp/release") == 1

    assert "waiting for another release" in capsys.readouterr().out
    assert (tap / "Formula" / "name.rb").read_text(encoding="utf-8") == FORMULA % OLD_SHA


def test_redoes_the_update_when_another_machine_pushed_first(repo: Repo, gh: Path, tap: Path, tmp_path: Path, run_script: RunScript) -> None:
    other = commit_elsewhere(tmp_path, "another machine", OTHER.replace("1.3.0", "9.9.9") % OLD_SHA)
    hook  = tap / ".git" / "hooks" / "pre-push"
    hook.write_text(f"#!/bin/sh\nunset GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE\nif [ ! -e '{tmp_path}/pushed' ]; then\n  touch '{tmp_path}/pushed'\n  git -C '{other}' push --quiet origin HEAD:main\nfi\n", encoding="utf-8")
    hook.chmod(0o755)
    assets(repo, "name-1.4.0.tar.gz", "Name-1.4.0.zip")

    assert run_script("publish-release", item=ITEM, version="1.4.0", assets="tmp/release") == 0

    assert 'version "1.4.0"' in (tap / "Formula" / "name.rb").read_text(encoding="utf-8")
    assert 'version "9.9.9"' in (tap / "Formula" / "other.rb").read_text(encoding="utf-8")
    assert tap_log(tap).count("name 1.4.0") == 1
    assert "another machine" in tap_log(tap)


def test_stops_when_every_push_is_refused(repo: Repo, gh: Path, tap: Path, run_script: RunScript) -> None:
    hook = tap / ".git" / "hooks" / "pre-push"
    hook.write_text("#!/bin/sh\nexit 1\n", encoding="utf-8")
    hook.chmod(0o755)
    assets(repo, "name-1.4.0.tar.gz", "Name-1.4.0.zip")

    assert run_script("publish-release", item=ITEM, version="1.4.0", assets="tmp/release") == 1
    assert (tap / "Formula" / "name.rb").read_text(encoding="utf-8") == FORMULA % OLD_SHA
    assert "name 1.4.0" not in tap_log(tap)


def test_the_tap_option_names_the_tap_and_beats_the_variable(repo: Repo, gh: Path, tap: Path, monkeypatch: pytest.MonkeyPatch, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    monkeypatch.setenv("FX_HOMEBREW_TAP", "")
    assets(repo, "name-1.4.0.tar.gz", "Name-1.4.0.zip")

    assert run_script("publish-release", item=ITEM, version="1.4.0", assets="tmp/release", tap=str(tap)) == 0
    assert 'version "1.4.0"' in (tap / "Formula" / "name.rb").read_text(encoding="utf-8")
    assert "deprecated" not in capsys.readouterr().err


def test_an_empty_tap_option_means_no_tap(repo: Repo, gh: Path, tap: Path, run_script: RunScript) -> None:
    assets(repo, "name-1.4.0.tar.gz")

    assert run_script("publish-release", item=ITEM, version="1.4.0", assets="tmp/release", tap="") == 0
    assert 'version "1.4.0"' not in (tap / "Formula" / "name.rb").read_text(encoding="utf-8")


def test_the_old_variable_still_works_with_one_deprecation_line(repo: Repo, gh: Path, tap: Path, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    assets(repo, "name-1.4.0.tar.gz", "Name-1.4.0.zip")

    assert run_script("publish-release", item=ITEM, version="1.4.0", assets="tmp/release") == 0
    assert capsys.readouterr().err.count("FX_HOMEBREW_TAP is deprecated: pass the tap option instead") == 1


def test_the_tap_wait_option_sets_the_wait(repo: Repo, gh: Path, tap: Path, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    assets(repo, "name-1.4.0.tar.gz", "Name-1.4.0.zip")

    with holding_lock(tap):
        assert run_script("publish-release", item=ITEM, version="1.4.0", assets="tmp/release", **{"tap-wait": "0.3"}) == 1

    assert "FX_HOMEBREW_TAP_WAIT" not in capsys.readouterr().err


@pytest.mark.parametrize("stage_tag", ["publish-todo", "publish-done", "install-doing", "code-doing"])
def test_refuses_an_item_not_in_publish_doing_naming_the_threshold(repo: Repo, arch: Arch, gh: Path, run_script: RunScript, stage_tag: str, capsys: pytest.CaptureFixture[str]) -> None:
    assets(repo, "a.tar.gz")
    arch.item(stage_tag)

    assert run_script("publish-release", item=ITEM, version="1.4.0", assets="tmp/release") == 1

    err = capsys.readouterr().err
    assert f"{ITEM} is at {stage_tag}, not publish-doing" in err
    assert "the publish queue is closed" in err
    assert not gh.exists()


def test_a_missing_item_refuses(repo: Repo, gh: Path, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    assets(repo, "a.tar.gz")

    assert run_script("publish-release", version="1.4.0", assets="tmp/release") == 1
    assert "needs --item" in capsys.readouterr().err
    assert not gh.exists()


def test_item_none_never_publishes(repo: Repo, gh: Path, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    assets(repo, "a.tar.gz")

    assert run_script("publish-release", item="none", version="1.4.0", assets="tmp/release") == 1
    assert "takes no 'none' item" in capsys.readouterr().err
    assert not gh.exists()
