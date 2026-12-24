import pytest

from conftest import Repo, RunScript


def current_branch(repo: Repo) -> str:
    return repo.git("branch", "--show-current").strip()


def test_create_makes_a_branch_from_head_and_switches_to_it(repo: Repo, run_script: RunScript) -> None:
    head = repo.git("rev-parse", "HEAD")

    assert run_script("git-switch", branch="feature/x", create="true") == 0
    assert current_branch(repo) == "feature/x"
    assert repo.git("rev-parse", "HEAD") == head


def test_create_refuses_a_branch_that_exists_locally(repo: Repo, run_script: RunScript) -> None:
    repo.git("branch", "feature")

    assert run_script("git-switch", branch="feature", create="true") == 1
    assert current_branch(repo) == "main"


def test_create_refuses_a_branch_that_exists_on_origin(repo: Repo, clone: Repo, run_script: RunScript) -> None:
    clone.git("push", "--quiet", "origin", "main:feature")
    repo.git("fetch", "--quiet", "origin")

    assert run_script("git-switch", branch="feature", create="true") == 1
    assert current_branch(repo) == "main"


def test_switch_to_an_existing_local_branch(repo: Repo, run_script: RunScript) -> None:
    repo.git("branch", "feature")

    assert run_script("git-switch", branch="feature") == 0
    assert current_branch(repo) == "feature"


def test_switch_to_a_branch_only_on_origin_tracks_it(repo: Repo, clone: Repo, run_script: RunScript) -> None:
    clone.git("switch", "--quiet", "--create", "feature")
    clone.commit("feature.txt")
    clone.git("push", "--quiet", "origin", "feature")
    repo.git("fetch", "--quiet", "origin")

    assert run_script("git-switch", branch="feature", create="false") == 0
    assert current_branch(repo) == "feature"
    assert repo.git("rev-parse", "--abbrev-ref", "feature@{upstream}").strip() == "origin/feature"
    assert (repo.root / "feature.txt").exists()


def test_switch_refuses_a_missing_branch(repo: Repo, run_script: RunScript) -> None:
    assert run_script("git-switch", branch="nowhere") == 1
    assert current_branch(repo) == "main"


def test_switch_refuses_a_dirty_tree(repo: Repo, run_script: RunScript) -> None:
    repo.git("branch", "feature")
    repo.write("README.md", "dirty\n")

    assert run_script("git-switch", branch="feature") == 1
    assert current_branch(repo) == "main"


@pytest.mark.parametrize("branch", ["-x", "HEAD", "a..b", "@{-1}", "a b", "x.lock"])
def test_switch_refuses_an_invalid_branch_name(repo: Repo, run_script: RunScript, branch: str) -> None:
    assert run_script("git-switch", branch=branch, create="true") != 0
    assert current_branch(repo) == "main"
    assert repo.git("branch", "--list").strip() == "* main"


def test_switch_refuses_a_malformed_create(repo: Repo, run_script: RunScript) -> None:
    assert run_script("git-switch", branch="feature", create="yes") != 0
    assert current_branch(repo) == "main"
