"""
Tests for git-worktree-remove.py, against throwaway repos in a throwaway macrospace.
"""

import runpy
import subprocess
import sys

from pathlib import Path

import pytest


SCRIPT = Path(__file__).with_name("git-worktree-remove.py")


def git(repo: Path, *arguments: str) -> str:
    """
    Run git in a test repo.
    """
    return subprocess.run(["git", "-C", str(repo), *arguments], capture_output=True, text=True, check=True).stdout.strip()


@pytest.fixture
def macrospace(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """
    A macrospace holding one microspace, the repo.
    """
    (tmp_path / ".macrospace").mkdir()
    repo = tmp_path / "repo"
    repo.mkdir()
    git(repo, "init", "-q", "-b", "main")
    git(repo, "config", "user.email", "t@example.com")
    git(repo, "config", "user.name", "T")
    (repo / "a.txt").write_text("a\n", encoding="utf-8")
    git(repo, "add", "a.txt")
    git(repo, "commit", "-q", "-m", "first")
    (repo / ".git" / "info").mkdir(exist_ok=True)
    (repo / ".git" / "info" / "exclude").write_text("/worktrees/\n", encoding="utf-8")
    git(repo, "worktree", "add", "-q", "--detach", "worktrees/eng", "main")
    monkeypatch.setenv("MICA_MICROSPACE_ROOT", str(repo))
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(tmp_path))
    return tmp_path


def run(capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch, repo: str, name: str, *extra: str) -> tuple[int, str, str]:
    """
    Run the script in-process and return its exit code, stdout and stderr.
    """
    monkeypatch.setattr(sys, "argv", [str(SCRIPT), f"--repo={repo}", f"--name={name}", *extra])
    with pytest.raises(SystemExit) as exit_:
        runpy.run_path(str(SCRIPT), run_name="__main__")
    out, err = capsys.readouterr()
    return int(exit_.value.code or 0), out, err


def test_removes_a_clean_landed_worktree(macrospace: Path, capsys, monkeypatch) -> None:
    repo = macrospace / "repo"
    code, out, _ = run(capsys, monkeypatch, str(repo), "eng")
    assert code == 0
    assert "removed" in out
    assert not (repo / "worktrees" / "eng").exists()


def test_removes_one_whose_branch_has_landed(macrospace: Path, capsys, monkeypatch) -> None:
    repo, worktree = macrospace / "repo", macrospace / "repo" / "worktrees" / "eng"
    git(worktree, "switch", "-q", "-c", "step")
    (worktree / "b.txt").write_text("b\n", encoding="utf-8")
    git(worktree, "add", "b.txt")
    git(worktree, "commit", "-q", "-m", "step")
    git(repo, "merge", "-q", "--ff-only", "step")
    code, _, _ = run(capsys, monkeypatch, str(repo), "eng")
    assert code == 0
    assert not worktree.exists()


@pytest.mark.parametrize("change", ["modified", "untracked", "staged"])
def test_refuses_uncommitted_work(macrospace: Path, capsys, monkeypatch, change: str) -> None:
    worktree = macrospace / "repo" / "worktrees" / "eng"
    match change:
        case "modified":  (worktree / "a.txt").write_text("changed\n", encoding="utf-8")
        case "untracked": (worktree / "new.txt").write_text("new\n", encoding="utf-8")
        case "staged":
            (worktree / "c.txt").write_text("c\n", encoding="utf-8")
            git(worktree, "add", "c.txt")
    code, _, err = run(capsys, monkeypatch, str(macrospace / "repo"), "eng")
    assert code == 2
    assert "uncommitted" in err
    assert worktree.exists()


def test_refuses_unlanded_commits(macrospace: Path, capsys, monkeypatch) -> None:
    worktree = macrospace / "repo" / "worktrees" / "eng"
    git(worktree, "switch", "-q", "-c", "step")
    (worktree / "b.txt").write_text("b\n", encoding="utf-8")
    git(worktree, "add", "b.txt")
    git(worktree, "commit", "-q", "-m", "step")
    code, _, err = run(capsys, monkeypatch, str(macrospace / "repo"), "eng")
    assert code == 2
    assert "not on main" in err
    assert worktree.exists()


def commit_unlanded(worktree: Path) -> None:
    git(worktree, "switch", "-q", "-c", "step")
    (worktree / "b.txt").write_text("b\n", encoding="utf-8")
    git(worktree, "add", "b.txt")
    git(worktree, "commit", "-q", "-m", "step")


def test_unmerged_removes_a_clean_worktree_and_keeps_its_branch(macrospace: Path, capsys, monkeypatch) -> None:
    repo, worktree = macrospace / "repo", macrospace / "repo" / "worktrees" / "eng"
    commit_unlanded(worktree)
    code, _, _ = run(capsys, monkeypatch, str(repo), "eng", "--unmerged", "true")
    assert code == 0
    assert not worktree.exists()
    assert "step" in git(repo, "branch", "--list", "step")


def test_unmerged_still_refuses_a_dirty_worktree(macrospace: Path, capsys, monkeypatch) -> None:
    worktree = macrospace / "repo" / "worktrees" / "eng"
    commit_unlanded(worktree)
    (worktree / "new.txt").write_text("new\n", encoding="utf-8")
    code, _, err = run(capsys, monkeypatch, str(macrospace / "repo"), "eng", "--unmerged", "true")
    assert code == 2
    assert "uncommitted" in err
    assert worktree.exists()


@pytest.mark.parametrize(("given", "code"), [("false", 2), ("maybe", 2)])
def test_unmerged_false_or_bad_keeps_the_landed_check(macrospace: Path, capsys, monkeypatch, given: str, code: int) -> None:
    worktree = macrospace / "repo" / "worktrees" / "eng"
    commit_unlanded(worktree)
    got, _, err = run(capsys, monkeypatch, str(macrospace / "repo"), "eng", "--unmerged", given)
    assert got == code and worktree.exists()


def test_refuses_when_the_comparison_fails(macrospace: Path, capsys, monkeypatch) -> None:
    repo = macrospace / "repo"
    git(repo, "switch", "-q", "-c", "other")
    git(repo, "branch", "-q", "-D", "main")
    code, _, err = run(capsys, monkeypatch, str(repo), "eng")
    assert code == 2
    assert "could not compare" in err


@pytest.mark.parametrize(("name", "expected"), [("Bad", "bad worktree name"), ("-x", "bad worktree name"), ("absent", "does not exist")])
def test_refuses_bad_or_missing_names(macrospace: Path, capsys, monkeypatch, name: str, expected: str) -> None:
    code, _, err = run(capsys, monkeypatch, str(macrospace / "repo"), name)
    assert code == 2
    assert expected in err


def test_refuses_a_folder_that_is_not_a_worktree(macrospace: Path, capsys, monkeypatch) -> None:
    (macrospace / "repo" / "worktrees" / "plain").mkdir()
    code, _, err = run(capsys, monkeypatch, str(macrospace / "repo"), "plain")
    assert code == 2
    assert "not a registered worktree" in err


def test_refuses_a_link(macrospace: Path, capsys, monkeypatch) -> None:
    (macrospace / "repo" / "worktrees" / "alias").symlink_to(macrospace / "repo" / "worktrees" / "eng")
    code, _, err = run(capsys, monkeypatch, str(macrospace / "repo"), "alias")
    assert code == 2
    assert "link" in err


def test_refuses_a_relative_repo(macrospace: Path, capsys, monkeypatch) -> None:
    code, _, err = run(capsys, monkeypatch, "repo", "eng")
    assert code == 2
    assert "absolute path" in err


def test_refuses_a_repo_outside_the_macrospace(macrospace: Path, tmp_path_factory, capsys, monkeypatch) -> None:
    code, _, err = run(capsys, monkeypatch, str(tmp_path_factory.mktemp("elsewhere")), "eng")
    assert code == 2
    assert "outside the macrospace" in err


def test_refuses_a_path_that_is_not_a_directory(macrospace: Path, capsys, monkeypatch) -> None:
    code, _, err = run(capsys, monkeypatch, str(macrospace / "repo" / "a.txt"), "eng")
    assert code == 2
    assert "not a directory" in err


def test_refuses_a_subfolder_of_a_repo(macrospace: Path, capsys, monkeypatch) -> None:
    (macrospace / "repo" / "sub").mkdir()
    code, _, err = run(capsys, monkeypatch, str(macrospace / "repo" / "sub"), "eng")
    assert code == 2
    assert "top level" in err


def test_reports_a_git_failure(macrospace: Path, capsys, monkeypatch) -> None:
    plain = macrospace / "plain"
    plain.mkdir()
    code, _, err = run(capsys, monkeypatch, str(plain), "eng")
    assert code == 1
    assert "rev-parse" in err


def test_refuses_without_a_macrospace(tmp_path: Path, capsys, monkeypatch) -> None:
    monkeypatch.setenv("MICA_MICROSPACE_ROOT", "/")
    code, _, err = run(capsys, monkeypatch, str(tmp_path), "eng")
    assert code == 2
    assert "no macrospace" in err
