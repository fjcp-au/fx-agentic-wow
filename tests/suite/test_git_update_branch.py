import pytest

from conftest import Repo, RunScript


TRAILER = "Co-Authored-By: Micah <micah@ai.fjcp.au>"


def feature_behind_main(repo: Repo, name: str = "feat/x") -> None:
    """
    A branch with its own commit, on a main that has since moved on; the repo is left on the branch
    """
    repo.git("switch", "--quiet", "--create", name)
    repo.commit("feature.txt")
    repo.git("switch", "--quiet", "main")
    repo.commit("main-moved.txt")
    repo.git("switch", "--quiet", name)


def feature_conflicting_with_main(repo: Repo) -> None:
    repo.git("switch", "--quiet", "--create", "feat/x")
    repo.commit("same.txt", "feature\n")
    repo.git("switch", "--quiet", "main")
    repo.commit("same.txt", "main\n")
    repo.git("switch", "--quiet", "feat/x")


def parents(repo: Repo, rev: str = "HEAD") -> list[str]:
    return repo.git("rev-list", "--parents", "-n", "1", rev).split()[1:]


def test_rebase_replays_the_branch_on_main(repo: Repo, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    feature_behind_main(repo)

    assert run_script("git-update-branch", mode="rebase") == 0
    assert "rebased feat/x onto main" in capsys.readouterr().out
    assert parents(repo) == [repo.git("rev-parse", "main").strip()]
    assert (repo.root / "main-moved.txt").exists()
    assert (repo.root / "feature.txt").exists()


def test_merge_brings_main_in_with_a_trailer(repo: Repo, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    feature_behind_main(repo)

    assert run_script("git-update-branch", mode="merge") == 0
    assert "merged main into feat/x" in capsys.readouterr().out
    assert len(parents(repo)) == 2
    assert repo.head_message().startswith("Merge branch 'main' into feat/x")
    assert TRAILER in repo.head_message()


@pytest.mark.parametrize("mode", ["rebase", "merge"])
def test_a_conflict_is_aborted_and_the_branch_is_left_as_it_was(repo: Repo, run_script: RunScript, capsys: pytest.CaptureFixture[str], mode: str) -> None:
    feature_conflicting_with_main(repo)
    before = repo.git("rev-parse", "HEAD")

    assert run_script("git-update-branch", mode=mode) == 1
    assert "I aborted" in capsys.readouterr().err
    assert repo.git("rev-parse", "HEAD") == before
    assert repo.git("status", "--porcelain") == ""
    assert repo.git("branch", "--show-current").strip() == "feat/x"


def test_a_branch_that_already_has_main_is_left_alone(repo: Repo, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    repo.git("switch", "--quiet", "--create", "feat/x")
    repo.commit("feature.txt")
    before = repo.git("rev-parse", "HEAD")

    assert run_script("git-update-branch", mode="rebase") == 0
    assert "already contains main" in capsys.readouterr().out
    assert repo.git("rev-parse", "HEAD") == before


def test_refuses_main(repo: Repo, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    assert run_script("git-update-branch", mode="rebase", push="true") == 1
    assert "never acts on main" in capsys.readouterr().err


def test_refuses_a_detached_head(repo: Repo, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    repo.git("switch", "--quiet", "--detach")

    assert run_script("git-update-branch", mode="merge") == 1
    assert "HEAD is detached" in capsys.readouterr().err


def test_refuses_without_a_local_main(repo: Repo, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    repo.git("switch", "--quiet", "--create", "feat/x")
    repo.git("branch", "--delete", "--force", "main")

    assert run_script("git-update-branch", mode="rebase") == 1
    assert "no local main" in capsys.readouterr().err


@pytest.mark.parametrize("mode", ["rebase", "merge"])
def test_refuses_a_dirty_tree(repo: Repo, run_script: RunScript, capsys: pytest.CaptureFixture[str], mode: str) -> None:
    feature_behind_main(repo)
    before = repo.git("rev-parse", "HEAD")
    repo.write("README.md", "dirty\n")

    assert run_script("git-update-branch", mode=mode) == 1
    assert "working tree is not clean" in capsys.readouterr().err
    assert repo.git("rev-parse", "HEAD") == before


def test_refuses_a_mode_it_does_not_know(repo: Repo, run_script: RunScript) -> None:
    feature_behind_main(repo)

    assert run_script("git-update-branch", mode="reset") == 2


def test_push_forces_with_a_lease_only_that_branch(repo: Repo, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    feature_behind_main(repo)
    repo.git("push", "--quiet", "origin", "feat/x")
    main_on_origin = repo.git("rev-parse", "origin/main")

    assert run_script("git-update-branch", mode="rebase", push="true") == 0
    assert "pushed feat/x to origin with --force-with-lease" in capsys.readouterr().out
    assert repo.git("rev-parse", "refs/remotes/origin/feat/x") == repo.git("rev-parse", "HEAD")
    assert repo.git("ls-remote", "origin", "refs/heads/feat/x").split()[0] == repo.git("rev-parse", "HEAD").strip()
    assert repo.git("ls-remote", "origin", "refs/heads/main").split()[0] == main_on_origin.strip()


def test_push_creates_a_branch_origin_does_not_have_yet(repo: Repo, run_script: RunScript) -> None:
    feature_behind_main(repo)

    assert run_script("git-update-branch", mode="merge", push="true") == 0
    assert repo.git("ls-remote", "origin", "refs/heads/feat/x").split()[0] == repo.git("rev-parse", "HEAD").strip()


def test_push_without_an_update_still_pushes(repo: Repo, run_script: RunScript) -> None:
    repo.git("switch", "--quiet", "--create", "feat/x")
    repo.commit("feature.txt")

    assert run_script("git-update-branch", mode="rebase", push="true") == 0
    assert repo.git("ls-remote", "origin", "refs/heads/feat/x").split()[0] == repo.git("rev-parse", "HEAD").strip()


def test_the_lease_stops_a_push_over_someone_elses_commits(repo: Repo, clone: Repo, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    feature_behind_main(repo)
    repo.git("push", "--quiet", "origin", "feat/x")
    clone.git("fetch", "--quiet", "origin")
    clone.git("switch", "--quiet", "feat/x")
    clone.commit("theirs.txt")
    clone.git("push", "--quiet", "origin", "feat/x")
    theirs = clone.git("rev-parse", "HEAD").strip()

    assert run_script("git-update-branch", mode="rebase", push="true") == 1
    assert "nothing was forced" in capsys.readouterr().err
    assert repo.git("ls-remote", "origin", "refs/heads/feat/x").split()[0] == theirs


def test_a_push_is_refused_when_origin_has_commits_this_branch_lacks(repo: Repo, clone: Repo, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    feature_behind_main(repo)
    repo.git("push", "--quiet", "origin", "feat/x")
    clone.git("fetch", "--quiet", "origin")
    clone.git("switch", "--quiet", "feat/x")
    clone.commit("theirs.txt")
    clone.git("push", "--quiet", "origin", "feat/x")
    theirs = clone.git("rev-parse", "HEAD").strip()
    repo.git("fetch", "--quiet", "origin")
    before = repo.git("rev-parse", "HEAD")

    assert run_script("git-update-branch", mode="rebase", push="true") == 1
    assert "origin has commits on feat/x that this branch lacks" in capsys.readouterr().err
    assert repo.git("rev-parse", "HEAD") == before
    assert repo.git("ls-remote", "origin", "refs/heads/feat/x").split()[0] == theirs


def test_a_failed_abort_is_said_so(repo: Repo, run_script: RunScript, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch) -> None:
    import _git

    feature_conflicting_with_main(repo)
    real = _git.git_ok
    monkeypatch.setattr(_git, "git_ok", lambda *args: False if args[:2] == ("rebase", "--abort") else real(*args))

    assert run_script("git-update-branch", mode="rebase") == 1

    err = capsys.readouterr().err
    assert "could not rebase feat/x onto main, and the abort failed too" in err
    assert "I aborted" not in err
