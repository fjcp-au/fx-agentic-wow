import pytest

from conftest import Repo, RunScript


def unchanged(repo: Repo, head: str) -> bool:
    return (
        repo.git("rev-parse", "HEAD") == head
        and repo.git("status", "--porcelain") == ""
        and not (repo.root / ".git" / "REVERT_HEAD").exists()
    )


def test_revert_adds_a_reversing_commit_with_the_trailer(repo: Repo, run_script: RunScript) -> None:
    repo.commit("README.md", "changed\n")
    reverted = repo.git("rev-parse", "HEAD").strip()

    assert run_script("git-revert", commit="HEAD") == 0
    assert (repo.root / "README.md").read_text(encoding="utf-8") == "x\n"
    assert f"This reverts commit {reverted}." in repo.head_message()
    assert repo.head_message().rstrip().endswith("Co-Authored-By: Micah <micah@ai.fjcp.au>")
    assert repo.git("rev-parse", "HEAD~1").strip() == reverted
    assert repo.git("status", "--porcelain") == ""


def test_revert_refuses_a_dirty_tree(repo: Repo, run_script: RunScript) -> None:
    repo.commit("README.md", "changed\n")
    repo.write("README.md", "dirty\n")
    head = repo.git("rev-parse", "HEAD")

    assert run_script("git-revert", commit="HEAD") == 1
    assert repo.git("rev-parse", "HEAD") == head


@pytest.mark.parametrize("rev", ["nonexistent", "--help", "-n"])
def test_revert_refuses_a_rev_that_names_no_commit(repo: Repo, run_script: RunScript, rev: str) -> None:
    head = repo.git("rev-parse", "HEAD")

    assert run_script("git-revert", commit=rev) != 0
    assert unchanged(repo, head)


def test_revert_refuses_a_merge_commit(repo: Repo, run_script: RunScript) -> None:
    repo.git("switch", "--quiet", "--create", "side")
    repo.commit("side.txt")
    repo.git("switch", "--quiet", "main")
    repo.commit("main.txt")
    repo.git("merge", "--quiet", "--no-ff", "--no-edit", "side")
    head = repo.git("rev-parse", "HEAD")

    assert run_script("git-revert", commit="HEAD") == 1
    assert unchanged(repo, head)


def test_revert_aborts_on_a_conflict(repo: Repo, run_script: RunScript) -> None:
    repo.commit("README.md", "first\n")
    repo.commit("README.md", "second\n")
    head = repo.git("rev-parse", "HEAD")

    assert run_script("git-revert", commit="HEAD~1") == 1
    assert unchanged(repo, head)
    assert (repo.root / "README.md").read_text(encoding="utf-8") == "second\n"


def test_revert_aborts_when_it_would_change_nothing(repo: Repo, run_script: RunScript) -> None:
    repo.commit("README.md", "changed\n")
    repo.git("revert", "--no-edit", "HEAD")
    head = repo.git("rev-parse", "HEAD")

    assert run_script("git-revert", commit="HEAD~1") == 1
    assert unchanged(repo, head)
