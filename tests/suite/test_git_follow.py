"""
The git tools follow the agent's folder (MICA_CWD, untrusted text): a registered worktree, or the main checkout
"""

import re

from pathlib import Path

import subprocess

import pytest

import _git

from conftest import Repo, RunScript, REPORTED_DIR, SCRIPTS_DIR, UNSAFE_DIR


@pytest.fixture
def tree(repo: Repo) -> Path:
    """
    A registered worktree, worktrees/engineer-2 on its own branch
    """
    (repo.root / "worktrees").mkdir()
    repo.git("worktree", "add", "--quiet", "worktrees/engineer-2", "-b", "feat/two")
    return repo.root / "worktrees" / "engineer-2"


def at(monkeypatch: pytest.MonkeyPatch, repo: Repo, where: str = "") -> None:
    monkeypatch.setenv("MICA_CWD", str(repo.root / where) if where else str(repo.root))


def branch_of(path: Path) -> str:
    return _git_in(path, "branch", "--show-current").strip()


def _git_in(path: Path, *args: str) -> str:
    return subprocess.run(["git", *args], cwd=path, check=True, text=True, capture_output=True).stdout


def commit_args(name: str) -> dict[str, str]:
    return {"message": f"add {name}", "paths": f'["{name}"]'}


def test_a_worktree_is_acted_on_and_named_first(repo: Repo, tree: Path, run_script: RunScript, monkeypatch: pytest.MonkeyPatch, capfd: pytest.CaptureFixture[str]) -> None:
    at(monkeypatch, repo, "worktrees/engineer-2")
    (tree / "w.txt").write_text("w\n", encoding="utf-8")

    assert run_script("git-commit", **commit_args("w.txt")) == 0
    assert capfd.readouterr().out.splitlines()[0] == "in worktrees/engineer-2"
    assert _git_in(tree, "log", "-1", "--format=%s").strip() == "add w.txt"
    assert repo.git("log", "-1", "--format=%s").strip() == "add README.md"


def test_the_right_worktree_is_found_among_several(repo: Repo, tree: Path, run_script: RunScript, monkeypatch: pytest.MonkeyPatch, capfd: pytest.CaptureFixture[str]) -> None:
    repo.git("worktree", "add", "--quiet", "worktrees/engineer-3", "-b", "feat/three")
    at(monkeypatch, repo, "worktrees/engineer-3")

    assert run_script("git-rebase", op="status") == 0
    assert capfd.readouterr().out.splitlines()[:2] == ["in worktrees/engineer-3", "## feat/three"]


def test_a_folder_below_a_worktree_is_that_worktree(repo: Repo, tree: Path, run_script: RunScript, monkeypatch: pytest.MonkeyPatch, capfd: pytest.CaptureFixture[str]) -> None:
    (tree / "docs").mkdir()
    at(monkeypatch, repo, "worktrees/engineer-2/docs")

    assert run_script("git-fetch") == 0
    assert capfd.readouterr().out.splitlines()[0] == "in worktrees/engineer-2"


@pytest.mark.parametrize("where", ["", "worktrees", "docs", "tmp/plain"])
def test_the_root_worktrees_and_other_folders_are_the_main_checkout(repo: Repo, run_script: RunScript, monkeypatch: pytest.MonkeyPatch, capfd: pytest.CaptureFixture[str], where: str) -> None:
    (repo.root / "worktrees").mkdir()
    (repo.root / where).mkdir(parents=True, exist_ok=True)
    at(monkeypatch, repo, where)

    assert run_script("git-fetch") == 0
    assert capfd.readouterr().out.splitlines()[0] == "in the main checkout"


def test_no_mica_cwd_is_the_main_checkout(repo: Repo, run_script: RunScript, capfd: pytest.CaptureFixture[str]) -> None:
    assert run_script("git-fetch") == 0
    assert capfd.readouterr().out.splitlines()[0] == "in the main checkout"


@pytest.mark.parametrize("where", ["../elsewhere", "worktrees/../.."])
def test_text_outside_the_root_or_with_dots_is_refused(repo: Repo, run_script: RunScript, monkeypatch: pytest.MonkeyPatch, capfd: pytest.CaptureFixture[str], where: str) -> None:
    monkeypatch.setenv("MICA_CWD", f"{repo.root}/{where}" if where.startswith("worktrees") else str(repo.root.parent / "elsewhere"))

    assert run_script("git-fetch") == 1
    assert "MICA_CWD" in capfd.readouterr().err


def test_a_value_that_is_not_under_the_root_is_refused(repo: Repo, run_script: RunScript, monkeypatch: pytest.MonkeyPatch, capfd: pytest.CaptureFixture[str]) -> None:
    monkeypatch.setenv("MICA_CWD", "relative/path")

    assert run_script("git-fetch") == 1
    assert "not inside this microspace" in capfd.readouterr().err


@pytest.mark.parametrize("name", ["Bad_Name", "-x", "A", "a" * 41])
def test_a_bad_worktree_name_is_refused(repo: Repo, run_script: RunScript, monkeypatch: pytest.MonkeyPatch, capfd: pytest.CaptureFixture[str], name: str) -> None:
    (repo.root / "worktrees" / name).mkdir(parents=True)
    at(monkeypatch, repo, f"worktrees/{name}")

    assert run_script("git-fetch") == 1
    assert "not a valid worktree name" in capfd.readouterr().err


def test_a_folder_that_is_not_a_registered_worktree_is_refused(repo: Repo, run_script: RunScript, monkeypatch: pytest.MonkeyPatch, capfd: pytest.CaptureFixture[str]) -> None:
    (repo.root / "worktrees" / "ghost").mkdir(parents=True)
    at(monkeypatch, repo, "worktrees/ghost")

    assert run_script("git-fetch") == 1
    assert "not a registered worktree" in capfd.readouterr().err

    at(monkeypatch, repo, "worktrees/missing")

    assert run_script("git-fetch") == 1
    assert "not a directory" in capfd.readouterr().err


def test_a_worktree_swapped_for_a_link_is_refused(repo: Repo, tree: Path, run_script: RunScript, monkeypatch: pytest.MonkeyPatch, capfd: pytest.CaptureFixture[str]) -> None:
    moved = tree.with_name("moved")
    tree.rename(moved)
    tree.symlink_to(moved)
    at(monkeypatch, repo, "worktrees/engineer-2")

    assert run_script("git-fetch") == 1
    assert "or is a link" in capfd.readouterr().err


@pytest.mark.parametrize("where", ["tmp/clone", "tmp/clone/deep"])
def test_a_nested_repo_is_refused_naming_it(repo: Repo, run_script: RunScript, monkeypatch: pytest.MonkeyPatch, capfd: pytest.CaptureFixture[str], where: str) -> None:
    (repo.root / "tmp" / "clone" / ".git").mkdir(parents=True)
    (repo.root / "tmp" / "clone" / "deep").mkdir()
    at(monkeypatch, repo, where)

    assert run_script("git-fetch") == 1
    assert "tmp/clone is a repo of its own" in capfd.readouterr().err


def test_a_nested_repo_inside_a_worktree_is_refused(repo: Repo, tree: Path, run_script: RunScript, monkeypatch: pytest.MonkeyPatch, capfd: pytest.CaptureFixture[str]) -> None:
    (tree / "tmp" / "clone" / ".git").mkdir(parents=True)
    at(monkeypatch, repo, "worktrees/engineer-2/tmp/clone")

    assert run_script("git-fetch") == 1
    assert "worktrees/engineer-2/tmp/clone is a repo of its own" in capfd.readouterr().err


def test_the_worktrees_own_git_file_is_never_read(repo: Repo, tree: Path, run_script: RunScript, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    marker = tmp_path / "ran"
    fake   = tmp_path / "fake.git"

    fake.mkdir()
    (fake / "config").write_text(f"[core]\n\trepositoryformatversion = 0\n\tfsmonitor = touch {marker}\n", encoding="utf-8")
    (fake / "HEAD").write_text("ref: refs/heads/main\n", encoding="utf-8")
    (tree / ".git").write_text(f"gitdir: {fake}\n", encoding="utf-8")
    (tree / "w.txt").write_text("w\n", encoding="utf-8")
    at(monkeypatch, repo, "worktrees/engineer-2")

    assert run_script("git-commit", **commit_args("w.txt")) == 0
    assert not marker.exists()
    assert _git_in(tree.parent.parent / ".git" / "worktrees" / "engineer-2", "log", "-1", "--format=%s").strip() == "add w.txt"


def test_git_variables_of_the_caller_do_not_reach_git(repo: Repo, tree: Path, run_script: RunScript, monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capfd: pytest.CaptureFixture[str]) -> None:
    monkeypatch.setenv("GIT_DIR", str(tmp_path / "elsewhere"))
    monkeypatch.setenv("GIT_WORK_TREE", str(tmp_path))
    at(monkeypatch, repo, "worktrees/engineer-2")
    (tree / "w.txt").write_text("w\n", encoding="utf-8")

    assert run_script("git-commit", **commit_args("w.txt")) == 0

    monkeypatch.delenv("GIT_DIR")
    monkeypatch.delenv("GIT_WORK_TREE")

    assert _git_in(tree, "log", "-1", "--format=%s").strip() == "add w.txt"
    assert branch_of(tree) == "feat/two"


def test_main_stays_main_when_a_following_tool_runs_in_a_worktree(repo: Repo, tree: Path, run_script: RunScript, monkeypatch: pytest.MonkeyPatch) -> None:
    at(monkeypatch, repo, "worktrees/engineer-2")

    assert run_script("git-switch", branch="feat/three", create="true") == 0
    assert branch_of(tree) == "feat/three"
    assert branch_of(repo.root) == "main"


def test_push_from_a_worktree_publishes_its_branch(repo: Repo, tree: Path, run_script: RunScript, monkeypatch: pytest.MonkeyPatch) -> None:
    at(monkeypatch, repo, "worktrees/engineer-2")

    assert run_script("git-push") == 0
    assert "feat/two" in repo.git("ls-remote", "--heads", str(repo.origin))


def test_stash_pop_takes_the_newest_entry_of_the_current_branch(repo: Repo, tree: Path, run_script: RunScript, monkeypatch: pytest.MonkeyPatch, capfd: pytest.CaptureFixture[str]) -> None:
    (tree / "README.md").write_text("theirs\n", encoding="utf-8")
    _git_in(tree, "stash", "push", "--quiet")
    repo.write("README.md", "mine\n")
    repo.git("stash", "push", "--quiet")
    at(monkeypatch, repo, "worktrees/engineer-2")

    assert run_script("git-stash-pop") == 0
    assert (tree / "README.md").read_text(encoding="utf-8") == "theirs\n"
    assert repo.git("stash", "list").splitlines() == ["stash@{0}: WIP on main: " + repo.git("log", "-1", "--format=%h %s").strip()]


def test_stash_pop_with_no_entry_for_the_branch_or_a_detached_head_refuses(repo: Repo, run_script: RunScript, capfd: pytest.CaptureFixture[str]) -> None:
    repo.write("README.md", "mine\n")
    repo.git("stash", "push", "--quiet")
    repo.git("switch", "--quiet", "--create", "feat/other")

    assert run_script("git-stash-pop") == 1
    assert "no stash entry made on branch feat/other" in capfd.readouterr().err

    repo.git("checkout", "--quiet", "--detach")

    assert run_script("git-stash-pop") == 1
    assert "(detached HEAD)" in capfd.readouterr().err
    assert run_script("git-stash-pop", index="0") == 0


def test_stash_pop_matches_a_wip_subject_and_not_a_look_alike(repo: Repo, run_script: RunScript) -> None:
    repo.write("README.md", "first\n")
    repo.git("stash", "push", "--quiet", "--message", "main: sneaky")
    repo.write("README.md", "second\n")
    repo.git("stash", "push", "--quiet")

    assert run_script("git-stash-pop") == 0
    assert (repo.root / "README.md").read_text(encoding="utf-8") == "second\n"


def test_rebase_continue_can_push_the_rewritten_branch(repo: Repo, tree: Path, run_script: RunScript, monkeypatch: pytest.MonkeyPatch) -> None:
    repo.commit("other.md", "old\n")
    _git_in(tree, "rebase", "--quiet", "main")
    (tree / "other.md").write_text("branch\nold\n", encoding="utf-8")
    _git_in(tree, "commit", "--quiet", "--all", "--message", "branch")
    repo.write("other.md", "main\nold\n")
    repo.git("commit", "--quiet", "--all", "--message", "main change")
    at(monkeypatch, repo, "worktrees/engineer-2")

    assert run_script("git-push") == 0
    assert run_script("git-rebase", op="rebase") == 1

    (tree / "other.md").write_text("both\n", encoding="utf-8")

    assert run_script("git-rebase", op="add", paths='["other.md"]') == 0
    assert run_script("git-rebase", op="rebase-continue", push="true") == 0
    assert repo.git("rev-parse", "feat/two") == repo.git("ls-remote", "--heads", str(repo.origin), "feat/two").split()[0] + "\n"


def test_push_on_continue_is_refused_for_main_and_a_detached_head(repo: Repo, run_script: RunScript, capfd: pytest.CaptureFixture[str]) -> None:
    assert run_script("git-rebase", op="rebase-continue", push="true") == 1
    assert "never goes to main" in capfd.readouterr().err

    repo.git("checkout", "--quiet", "--detach")

    assert run_script("git-rebase", op="rebase-continue", push="true") == 1


def test_continue_without_push_just_resumes(repo: Repo, run_script: RunScript) -> None:
    assert run_script("git-rebase", op="rebase-continue") != 0


def test_a_stopped_rebase_is_found_in_a_worktree(repo: Repo, tree: Path, run_script: RunScript, monkeypatch: pytest.MonkeyPatch, capfd: pytest.CaptureFixture[str]) -> None:
    repo.commit("other.md", "old\n")
    _git_in(tree, "rebase", "--quiet", "main")
    (tree / "other.md").write_text("branch\nold\n", encoding="utf-8")
    _git_in(tree, "commit", "--quiet", "--all", "--message", "branch")
    repo.write("other.md", "main\nold\n")
    repo.git("commit", "--quiet", "--all", "--message", "main change")
    at(monkeypatch, repo, "worktrees/engineer-2")

    assert run_script("git-rebase", op="rebase") == 1
    assert run_script("git-rebase", op="rebase") == 1
    assert "already stopped" in capfd.readouterr().err
    assert run_script("git-rebase", op="rebase-abort") == 0
    assert run_script("git-rebase", op="rebase-continue", push="true") != 0


def test_git_dir_and_bad_helpers_of_a_repo_object(repo: Repo, tree: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    assert _git.repo().label == "in the main checkout"
    assert _git.Repo.main().argv(("status",)) == ["git", "status"]
    assert _git.Repo.main().argv(("status",), ("a=b",)) == ["git", "-c", "a=b", "status"]

    at(monkeypatch, repo, "worktrees/engineer-2")
    worktree = _git.follow_caller()

    assert _git.repo() is worktree
    assert worktree.argv(("status",))[:3] == ["git", f"--git-dir={worktree.admin}", "--work-tree=."]
    assert Path.cwd().resolve() == tree.resolve()


def test_only_the_git_module_reads_mica_cwd() -> None:
    readers = sorted(
        path.name
        for folder in (SCRIPTS_DIR, REPORTED_DIR, UNSAFE_DIR)
        for path in folder.glob("*.py")
        if re.search(r"MICA_CWD", path.read_text(encoding="utf-8")) and path.resolve().name != "_git.py"
    )

    assert readers == []
