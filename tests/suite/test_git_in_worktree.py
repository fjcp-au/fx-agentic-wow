import subprocess

from pathlib import Path

import pytest

from conftest import Repo, RunScript


TRAILER = "Co-Authored-By: Micah <micah@ai.fjcp.au>"


@pytest.fixture(autouse=True)
def keep_cwd(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """
    The script changes into the worktree; the test's own directory comes back afterwards
    """
    monkeypatch.chdir(tmp_path)


@pytest.fixture
def tree(repo: Repo) -> Path:
    repo.git("config", "user.name", "Test")
    repo.git("config", "user.email", "test@example.com")
    (repo.root / "worktrees").mkdir()
    path = repo.root / "worktrees" / "wt"
    repo.git("worktree", "add", "--quiet", "-b", "feat/wt", str(path))
    return path


def plant_fake_git_dir(tree: Path, marker: Path) -> None:
    """
    Replace the worktree's .git with a folder whose config would run a command for status, commit, switch and rebase
    """
    (tree / ".git").unlink()
    (fake := tree / ".git").mkdir()
    (fake / "HEAD").write_text("ref: refs/heads/main\n", encoding="utf-8")
    (fake / "objects").mkdir()
    (fake / "refs").mkdir()
    (fake / "hooks").mkdir()
    hook = fake / "hooks" / "pre-commit"
    hook.write_text(f"#!/bin/sh\ntouch {marker}\n", encoding="utf-8")
    hook.chmod(0o755)
    (fake / "config").write_text(
        f"[core]\n\trepositoryformatversion = 0\n\tfsmonitor = touch {marker}\n\thooksPath = {fake / 'hooks'}\n",
        encoding="utf-8",
    )


def wt_git(tree: Path, *args: str) -> str:
    return subprocess.run(["git", *args], cwd=tree, check=True, text=True, capture_output=True).stdout


def test_commit_runs_in_the_worktree_with_trailer(repo: Repo, tree: Path, run_script: RunScript) -> None:
    (tree / "a.txt").write_text("x\n", encoding="utf-8")
    (tree / "b.txt").write_text("x\n", encoding="utf-8")
    main_head = repo.git("rev-parse", "HEAD")

    assert run_script("git-in-worktree", worktree="wt", op="commit", message="Add a", paths='["a.txt"]') == 0
    assert TRAILER in wt_git(tree, "log", "-1", "--format=%B")
    assert wt_git(tree, "status", "--porcelain") == "?? b.txt\n"
    assert repo.git("rev-parse", "HEAD") == main_head


@pytest.mark.parametrize("op", ["status", "commit", "switch", "rebase"])
def test_a_planted_git_folder_in_the_worktree_is_never_used(repo: Repo, tree: Path, run_script: RunScript, tmp_path: Path, op: str) -> None:
    marker = tmp_path / "ran"
    (tree / "a.txt").write_text("x\n", encoding="utf-8")
    plant_fake_git_dir(tree, marker)
    extra = {"commit": {"message": "m", "paths": '["a.txt"]'}, "switch": {"branch": "feat/wt"}, "rebase": {}, "status": {}}[op]

    assert run_script("git-in-worktree", worktree="wt", op=op, **extra) == 0
    assert not marker.exists()


def test_commit_takes_only_the_named_paths_even_if_others_are_staged(repo: Repo, tree: Path, run_script: RunScript) -> None:
    (tree / "a.txt").write_text("x\n", encoding="utf-8")
    (tree / "b.txt").write_text("x\n", encoding="utf-8")
    wt_git(tree, "add", "b.txt")

    assert run_script("git-in-worktree", worktree="wt", op="commit", message="Add a", paths='["a.txt"]') == 0
    assert wt_git(tree, "show", "--name-only", "--format=", "HEAD") == "a.txt\n"
    assert wt_git(tree, "status", "--porcelain") == "A  b.txt\n"


def test_git_variables_of_the_caller_do_not_reach_git(repo: Repo, tree: Path, run_script: RunScript, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("GIT_DIR", str(tmp_path / "elsewhere"))
    monkeypatch.setenv("GIT_WORK_TREE", str(tmp_path))

    assert run_script("git-in-worktree", worktree="wt", op="status") == 0


def test_a_worktrees_folder_that_is_a_link_is_refused(repo: Repo, tree: Path, run_script: RunScript, tmp_path: Path) -> None:
    real = repo.root / "real-worktrees"
    (repo.root / "worktrees").rename(real)
    (repo.root / "worktrees").symlink_to(real)

    assert run_script("git-in-worktree", worktree="wt", op="status") == 1


def test_commit_refuses_no_paths_and_no_message(repo: Repo, tree: Path, run_script: RunScript) -> None:
    (tree / "a.txt").write_text("x\n", encoding="utf-8")

    assert run_script("git-in-worktree", worktree="wt", op="commit", message="m") == 1
    assert run_script("git-in-worktree", worktree="wt", op="commit", message=" ", paths='["a.txt"]') == 1
    assert run_script("git-in-worktree", worktree="wt", op="commit", paths='["a.txt"]') == 1


def test_commit_fails_for_a_missing_path_and_for_nothing_to_commit(repo: Repo, tree: Path, run_script: RunScript) -> None:
    assert run_script("git-in-worktree", worktree="wt", op="commit", message="m", paths='["nope.txt"]') != 0
    assert run_script("git-in-worktree", worktree="wt", op="commit", message="m", paths='["README.md"]') != 0


@pytest.mark.parametrize("path", ["/etc/passwd", "../x", "a/../../x"])
def test_commit_refuses_paths_leaving_the_worktree(repo: Repo, tree: Path, run_script: RunScript, path: str) -> None:
    assert run_script("git-in-worktree", worktree="wt", op="commit", message="m", paths=f'["{path}"]') == 1


def test_switch_creates_and_switches(repo: Repo, tree: Path, run_script: RunScript) -> None:
    assert run_script("git-in-worktree", worktree="wt", op="switch", branch="fix/y", create="true") == 0
    assert wt_git(tree, "branch", "--show-current").strip() == "fix/y"
    assert run_script("git-in-worktree", worktree="wt", op="switch", branch="feat/wt") == 0
    assert wt_git(tree, "branch", "--show-current").strip() == "feat/wt"


def test_switch_create_can_start_from_main(repo: Repo, tree: Path, run_script: RunScript) -> None:
    repo.commit("m.txt")

    assert run_script("git-in-worktree", worktree="wt", op="switch", branch="fix/y", create="true", **{"from": "main"}) == 0
    assert wt_git(tree, "rev-parse", "HEAD") == repo.git("rev-parse", "main")


def test_switch_create_can_start_from_a_commit(repo: Repo, tree: Path, run_script: RunScript) -> None:
    first = repo.git("rev-parse", "HEAD").strip()
    repo.commit("m.txt")

    assert run_script("git-in-worktree", worktree="wt", op="switch", branch="fix/y", create="true", **{"from": first}) == 0
    assert wt_git(tree, "rev-parse", "HEAD").strip() == first


@pytest.mark.parametrize("start", ["--detach", "-x", "nope", ""])
def test_switch_refuses_a_bad_start(repo: Repo, tree: Path, run_script: RunScript, start: str) -> None:
    assert run_script("git-in-worktree", worktree="wt", op="switch", branch="fix/y", create="true", **{"from": start}) in (1, 2)
    assert wt_git(tree, "branch", "--show-current").strip() == "feat/wt"


def test_a_start_needs_create(repo: Repo, tree: Path, run_script: RunScript) -> None:
    assert run_script("git-in-worktree", worktree="wt", op="switch", branch="feat/wt", **{"from": "main"}) == 1


@pytest.mark.parametrize("branch", ["--detach", "-x", "HEAD", "a b", ""])
def test_switch_refuses_bad_branch_names(repo: Repo, tree: Path, run_script: RunScript, branch: str) -> None:
    assert run_script("git-in-worktree", worktree="wt", op="switch", branch=branch) in (1, 2)


def test_push_sets_the_upstream_then_pushes_plainly(repo: Repo, tree: Path, run_script: RunScript) -> None:
    assert run_script("git-in-worktree", worktree="wt", op="push") == 0
    assert "feat/wt" in repo.git("ls-remote", "--heads", "origin")
    assert wt_git(tree, "rev-parse", "--abbrev-ref", "@{upstream}").strip() == "origin/feat/wt"

    (tree / "a.txt").write_text("x\n", encoding="utf-8")
    assert run_script("git-in-worktree", worktree="wt", op="commit", message="Add a", paths='["a.txt"]') == 0
    assert run_script("git-in-worktree", worktree="wt", op="push") == 0
    assert wt_git(tree, "rev-parse", "HEAD") == wt_git(tree, "rev-parse", "origin/feat/wt")


def test_push_never_forces(repo: Repo, tree: Path, run_script: RunScript, clone: Repo) -> None:
    assert run_script("git-in-worktree", worktree="wt", op="push") == 0
    clone.git("fetch", "--quiet")
    clone.git("switch", "--quiet", "feat/wt")
    clone.commit("c.txt")
    clone.git("push", "--quiet")

    (tree / "a.txt").write_text("x\n", encoding="utf-8")
    assert run_script("git-in-worktree", worktree="wt", op="commit", message="Add a", paths='["a.txt"]') == 0
    assert run_script("git-in-worktree", worktree="wt", op="push") != 0


def test_push_refuses_a_detached_head(repo: Repo, tree: Path, run_script: RunScript) -> None:
    wt_git(tree, "checkout", "--quiet", "--detach")
    assert run_script("git-in-worktree", worktree="wt", op="push") == 1


def test_rebase_goes_onto_main_by_default(repo: Repo, tree: Path, run_script: RunScript) -> None:
    repo.commit("m.txt")

    assert run_script("git-in-worktree", worktree="wt", op="rebase") == 0
    assert (tree / "m.txt").exists()


def diverge(repo: Repo, tree: Path, name: str) -> None:
    repo.commit(name, "old\n")
    wt_git(tree, "merge", "--ff-only", "main")
    repo.commit(name, "main\nold\n")
    (tree / name).parent.mkdir(parents=True, exist_ok=True)
    (tree / name).write_text("branch\nold\n", encoding="utf-8")
    wt_git(tree, "commit", "--quiet", "--all", "--message", "branch")


def test_rebase_keeps_both_sides_of_the_feedback_log(repo: Repo, tree: Path, run_script: RunScript) -> None:
    (repo.root / "docs").mkdir()
    (tree / "docs").mkdir()
    diverge(repo, tree, "docs/feedback-log.md")

    assert run_script("git-in-worktree", worktree="wt", op="rebase") == 0
    assert sorted((tree / "docs/feedback-log.md").read_text(encoding="utf-8").split()) == ["branch", "main", "old"]
    assert not (repo.root / ".gitattributes").exists()


def test_any_other_conflict_still_stops_the_rebase(repo: Repo, tree: Path, run_script: RunScript) -> None:
    diverge(repo, tree, "other.md")

    assert run_script("git-in-worktree", worktree="wt", op="rebase") != 0
    assert "<<<<<<<" in (tree / "other.md").read_text(encoding="utf-8")


def test_rebase_abort_ends_a_stopped_rebase_and_restores_the_branch(repo: Repo, tree: Path, run_script: RunScript) -> None:
    diverge(repo, tree, "other.md")
    before = wt_git(tree, "rev-parse", "HEAD")

    assert run_script("git-in-worktree", worktree="wt", op="rebase") != 0
    assert run_script("git-in-worktree", worktree="wt", op="rebase-abort") == 0
    assert wt_git(tree, "rev-parse", "HEAD") == before
    assert wt_git(tree, "status", "--short") == ""


def test_a_stopped_rebase_resumes_after_add(repo: Repo, tree: Path, run_script: RunScript) -> None:
    diverge(repo, tree, "other.md")

    assert run_script("git-in-worktree", worktree="wt", op="rebase") != 0
    assert run_script("git-in-worktree", worktree="wt", op="rebase-continue") != 0

    (tree / "other.md").write_text("resolved\n", encoding="utf-8")

    assert run_script("git-in-worktree", worktree="wt", op="add", paths='["other.md"]') == 0
    assert run_script("git-in-worktree", worktree="wt", op="rebase-continue") == 0
    assert wt_git(tree, "status", "--short") == ""
    assert (tree / "other.md").read_text(encoding="utf-8") == "resolved\n"
    assert wt_git(tree, "log", "-1", "--format=%s") == "branch\n"
    assert wt_git(tree, "merge-base", "--is-ancestor", "main", "HEAD") == ""


def test_rebase_continue_with_no_rebase_stopped_fails(repo: Repo, tree: Path, run_script: RunScript) -> None:
    assert run_script("git-in-worktree", worktree="wt", op="rebase-continue") != 0


def test_add_stages_only_the_named_paths(repo: Repo, tree: Path, run_script: RunScript) -> None:
    (tree / "a.txt").write_text("a\n", encoding="utf-8")
    (tree / "b.txt").write_text("b\n", encoding="utf-8")

    assert run_script("git-in-worktree", worktree="wt", op="add", paths='["a.txt"]') == 0
    assert wt_git(tree, "diff", "--cached", "--name-only") == "a.txt\n"


@pytest.mark.parametrize("path", ["../x", "/etc/passwd", "a/../../x"])
def test_add_refuses_paths_leaving_the_worktree(repo: Repo, tree: Path, run_script: RunScript, path: str) -> None:
    assert run_script("git-in-worktree", worktree="wt", op="add", paths=f'["{path}"]') == 1


def test_add_refuses_no_paths_and_paths_through_a_link(repo: Repo, tree: Path, run_script: RunScript, tmp_path: Path) -> None:
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "f.txt").write_text("x\n", encoding="utf-8")
    (tree / "lnk").symlink_to(outside)

    assert run_script("git-in-worktree", worktree="wt", op="add") == 1
    assert run_script("git-in-worktree", worktree="wt", op="add", paths='["lnk/f.txt"]') != 0
    assert wt_git(tree, "diff", "--cached", "--name-only") == ""


def test_rebase_abort_with_no_rebase_stopped_fails(repo: Repo, tree: Path, run_script: RunScript) -> None:
    assert run_script("git-in-worktree", worktree="wt", op="rebase-abort") != 0


def test_rebase_onto_a_named_branch_and_refuses_bad_ones(repo: Repo, tree: Path, run_script: RunScript) -> None:
    repo.git("branch", "other")

    assert run_script("git-in-worktree", worktree="wt", op="rebase", onto="other") == 0
    assert run_script("git-in-worktree", worktree="wt", op="rebase", onto="nope") == 1
    assert run_script("git-in-worktree", worktree="wt", op="rebase", onto="--root") in (1, 2)


def test_status_shows_the_worktree(repo: Repo, tree: Path, run_script: RunScript, capfd: pytest.CaptureFixture[str]) -> None:
    (tree / "a.txt").write_text("x\n", encoding="utf-8")

    assert run_script("git-in-worktree", worktree="wt", op="status") == 0
    out = capfd.readouterr().out
    assert "feat/wt" in out
    assert "a.txt" in out


@pytest.mark.parametrize("name", ["", "Wt", "-x", "a_b", "a/b", "..", "a" * 41, "1a"])
def test_bad_worktree_names_are_refused(repo: Repo, tree: Path, run_script: RunScript, name: str) -> None:
    assert run_script("git-in-worktree", worktree=name, op="status") in (1, 2)


def test_a_directory_that_is_not_a_registered_worktree_is_refused(repo: Repo, tree: Path, run_script: RunScript) -> None:
    (repo.root / "worktrees" / "plain").mkdir()
    assert run_script("git-in-worktree", worktree="plain", op="status") == 1


def test_a_missing_worktree_is_refused(repo: Repo, tree: Path, run_script: RunScript) -> None:
    assert run_script("git-in-worktree", worktree="ghost", op="status") == 1


def test_a_link_to_a_worktree_is_refused(repo: Repo, tree: Path, run_script: RunScript) -> None:
    (repo.root / "worktrees" / "alias").symlink_to(tree)
    assert run_script("git-in-worktree", worktree="alias", op="status") == 1


def test_unknown_ops_are_refused(repo: Repo, tree: Path, run_script: RunScript) -> None:
    assert run_script("git-in-worktree", worktree="wt", op="reset") == 2


def test_a_failing_registry_listing_is_reported(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, run_script: RunScript) -> None:
    (tmp_path / "worktrees" / "wt").mkdir(parents=True)
    monkeypatch.setenv("MICA_MICROSPACE_ROOT", str(tmp_path))
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(tmp_path.parent))

    assert run_script("git-in-worktree", worktree="wt", op="status") != 0
