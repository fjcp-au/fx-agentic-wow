import pytest

from conftest import Repo, RunScript


def diverge(repo: Repo, name: str = "other.md") -> str:
    """
    A branch and main that both change the same line; the repo is left on the branch, and its head is returned
    """
    repo.commit(name, "old\n")
    repo.git("switch", "--quiet", "--create", "feat/x")
    repo.write(name, "branch\nold\n")
    repo.git("commit", "--quiet", "--all", "--message", "branch")
    head = repo.git("rev-parse", "HEAD")
    repo.git("switch", "--quiet", "main")
    repo.commit(name, "main\nold\n")
    repo.git("switch", "--quiet", "feat/x")
    return head


def test_rebase_goes_onto_main_by_default(repo: Repo, run_script: RunScript) -> None:
    repo.git("switch", "--quiet", "--create", "feat/x")
    repo.commit("f.txt")
    repo.git("switch", "--quiet", "main")
    repo.commit("m.txt")
    repo.git("switch", "--quiet", "feat/x")

    assert run_script("git-rebase", op="rebase") == 0
    assert (repo.root / "m.txt").exists()
    assert repo.git("merge-base", "--is-ancestor", "main", "HEAD") == ""


def test_rebase_onto_a_named_branch_and_refuses_bad_ones(repo: Repo, run_script: RunScript) -> None:
    repo.git("switch", "--quiet", "--create", "other")
    repo.commit("o.txt")
    repo.git("switch", "--quiet", "--create", "feat/x", "main")

    assert run_script("git-rebase", op="rebase", onto="other") == 0
    assert (repo.root / "o.txt").exists()
    assert run_script("git-rebase", op="rebase", onto="nope") == 1
    assert run_script("git-rebase", op="rebase", onto="--root") == 2
    assert run_script("git-rebase", op="rebase", onto="HEAD") == 1
    assert run_script("git-rebase", op="rebase", onto="") == 1


def test_it_refuses_main_and_a_detached_head(repo: Repo, run_script: RunScript, capfd: pytest.CaptureFixture[str]) -> None:
    assert run_script("git-rebase", op="rebase") == 1
    assert "never rebases main" in capfd.readouterr().err

    repo.git("checkout", "--quiet", "--detach")

    assert run_script("git-rebase", op="rebase") == 1
    assert "detached" in capfd.readouterr().err


def test_it_refuses_a_dirty_tree_but_not_untracked_files(repo: Repo, run_script: RunScript) -> None:
    repo.git("switch", "--quiet", "--create", "feat/x")
    repo.write("untracked.txt")

    assert run_script("git-rebase", op="rebase") == 0

    repo.write("README.md", "changed\n")

    assert run_script("git-rebase", op="rebase") == 1


def test_a_conflict_stops_and_lists_the_files(repo: Repo, run_script: RunScript, capfd: pytest.CaptureFixture[str]) -> None:
    diverge(repo)

    assert run_script("git-rebase", op="rebase") == 1
    assert "<<<<<<<" in (repo.root / "other.md").read_text(encoding="utf-8")
    assert "  other.md" in capfd.readouterr().err
    assert run_script("git-rebase", op="rebase") == 1
    assert "already stopped" in capfd.readouterr().err


def test_it_keeps_both_sides_of_the_feedback_log(repo: Repo, run_script: RunScript) -> None:
    (repo.root / "docs").mkdir()
    diverge(repo, "docs/feedback-log.md")

    assert run_script("git-rebase", op="rebase") == 0
    assert sorted((repo.root / "docs/feedback-log.md").read_text(encoding="utf-8").split()) == ["branch", "main", "old"]
    assert not (repo.root / ".gitattributes").exists()


def test_abort_restores_the_branch(repo: Repo, run_script: RunScript) -> None:
    head = diverge(repo)

    assert run_script("git-rebase", op="rebase") == 1
    assert run_script("git-rebase", op="rebase-abort") == 0
    assert repo.git("rev-parse", "HEAD") == head
    assert repo.git("status", "--short") == ""


def test_a_stopped_rebase_resumes_after_add(repo: Repo, run_script: RunScript, capfd: pytest.CaptureFixture[str]) -> None:
    diverge(repo)

    assert run_script("git-rebase", op="rebase") == 1
    assert run_script("git-rebase", op="rebase-continue") == 1
    assert "  other.md" in capfd.readouterr().err

    repo.write("other.md", "resolved\n")

    assert run_script("git-rebase", op="add", paths='["other.md"]') == 0
    assert run_script("git-rebase", op="rebase-continue") == 0
    assert repo.git("status", "--short") == ""
    assert repo.git("log", "-1", "--format=%s") == "branch\n"
    assert repo.git("merge-base", "--is-ancestor", "main", "HEAD") == ""


def test_a_second_commit_that_conflicts_stops_again(repo: Repo, run_script: RunScript, capfd: pytest.CaptureFixture[str]) -> None:
    repo.commit("a.md", "old\n")
    repo.commit("b.md", "old\n")
    repo.git("switch", "--quiet", "--create", "feat/x")
    for name in ("a.md", "b.md"):
        repo.write(name, "branch\n")
        repo.git("commit", "--quiet", "--all", "--message", f"branch {name}")
    repo.git("switch", "--quiet", "main")
    repo.commit("a.md", "main\n")
    repo.commit("b.md", "main\n")
    repo.git("switch", "--quiet", "feat/x")

    assert run_script("git-rebase", op="rebase") == 1
    repo.write("a.md", "resolved\n")
    assert run_script("git-rebase", op="add", paths='["a.md"]') == 0
    capfd.readouterr()

    assert run_script("git-rebase", op="rebase-continue") == 1
    assert "  b.md" in capfd.readouterr().err


def test_continue_and_abort_with_no_rebase_fail(repo: Repo, run_script: RunScript) -> None:
    assert run_script("git-rebase", op="rebase-continue") != 0
    assert run_script("git-rebase", op="rebase-abort") != 0


def test_add_stages_only_the_given_paths_inside_the_repo(repo: Repo, run_script: RunScript) -> None:
    repo.write("a.txt")
    repo.write("b.txt")

    assert run_script("git-rebase", op="add", paths='["a.txt"]') == 0
    assert repo.git("status", "--porcelain") == "A  a.txt\n?? b.txt\n"
    assert run_script("git-rebase", op="add") == 1
    assert run_script("git-rebase", op="add", paths='["../x"]') == 1
    assert run_script("git-rebase", op="add", paths='["/etc/hosts"]') == 1
    assert run_script("git-rebase", op="add", paths='["."]') == 1
    assert run_script("git-rebase", op="add", paths='[""]') == 2


def test_status(repo: Repo, run_script: RunScript, capfd: pytest.CaptureFixture[str]) -> None:
    assert run_script("git-rebase", op="status") == 0
    assert "## main" in capfd.readouterr().out
