"""
Untracked files (macromail leaves some in .microspace/mail/ all day) never make the git tools refuse; git itself refuses a
change that would overwrite one, and its message reaches the caller
"""

import pytest

from conftest import Repo, RunScript


MAIL = ".microspace/mail/outbox/note.md"


def leave_mail(repo: Repo) -> None:
    (repo.root / MAIL).parent.mkdir(parents=True)
    repo.write(MAIL, "unsent\n")


def branch_with_file(repo: Repo, name: str, file: str) -> None:
    """
    A branch that adds file, left behind on main with file untracked there, so a change to the branch would overwrite it
    """
    repo.git("switch", "--quiet", "--create", name)
    repo.commit(file, "tracked\n")
    repo.git("switch", "--quiet", "main")
    repo.write(file, "mine\n")


def assert_untouched(repo: Repo, file: str) -> None:
    assert (repo.root / file).read_text(encoding="utf-8") == "mine\n"
    assert repo.git("branch", "--show-current").strip() == "main"


def test_switch_ignores_untracked_files(repo: Repo, run_script: RunScript) -> None:
    repo.git("branch", "feature")
    leave_mail(repo)

    assert run_script("git-switch", branch="feature") == 0
    assert repo.git("branch", "--show-current").strip() == "feature"
    assert (repo.root / MAIL).exists()


def test_switch_leaves_an_untracked_file_it_would_overwrite_to_git(repo: Repo, run_script: RunScript, capfd: pytest.CaptureFixture[str]) -> None:
    branch_with_file(repo, "feature", "clash.txt")

    assert run_script("git-switch", branch="feature") != 0
    assert "would be overwritten" in capfd.readouterr().err
    assert_untouched(repo, "clash.txt")


def test_merge_ff_ignores_untracked_files(repo: Repo, run_script: RunScript) -> None:
    repo.git("switch", "--quiet", "--create", "feature")
    repo.commit("feature.txt")
    repo.git("switch", "--quiet", "main")
    leave_mail(repo)

    assert run_script("git-merge-ff", branch="feature") == 0
    assert (repo.root / "feature.txt").exists()
    assert (repo.root / MAIL).exists()


def test_merge_ff_leaves_an_untracked_file_it_would_overwrite_to_git(repo: Repo, run_script: RunScript, capfd: pytest.CaptureFixture[str]) -> None:
    branch_with_file(repo, "feature", "clash.txt")

    assert run_script("git-merge-ff", branch="feature") != 0
    assert "would be overwritten" in capfd.readouterr().err
    assert_untouched(repo, "clash.txt")


def test_pull_ff_ignores_untracked_files(repo: Repo, clone: Repo, run_script: RunScript) -> None:
    clone.commit("upstream.txt")
    clone.git("push", "--quiet")
    repo.git("fetch", "--quiet")
    leave_mail(repo)

    assert run_script("git-pull-ff") == 0
    assert (repo.root / "upstream.txt").exists()
    assert (repo.root / MAIL).exists()


def test_pull_ff_leaves_an_untracked_file_it_would_overwrite_to_git(repo: Repo, clone: Repo, run_script: RunScript, capfd: pytest.CaptureFixture[str]) -> None:
    clone.commit("clash.txt", "tracked\n")
    clone.git("push", "--quiet")
    repo.git("fetch", "--quiet")
    repo.write("clash.txt", "mine\n")

    assert run_script("git-pull-ff") != 0
    assert "would be overwritten" in capfd.readouterr().err
    assert_untouched(repo, "clash.txt")


def test_revert_ignores_untracked_files(repo: Repo, run_script: RunScript) -> None:
    repo.commit("added.txt")
    leave_mail(repo)

    assert run_script("git-revert", commit="HEAD") == 0
    assert not (repo.root / "added.txt").exists()
    assert (repo.root / MAIL).exists()


def test_stash_pop_ignores_untracked_files(repo: Repo, run_script: RunScript) -> None:
    repo.write("README.md", "stashed\n")
    repo.git("stash", "push", "--quiet")
    leave_mail(repo)

    assert run_script("git-stash-pop") == 0
    assert (repo.root / "README.md").read_text(encoding="utf-8") == "stashed\n"
    assert (repo.root / MAIL).exists()


def test_stash_pop_refuses_an_entry_whose_untracked_files_would_land_on_files_here(repo: Repo, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    repo.write("clash.txt", "stashed\n")
    repo.git("stash", "push", "--quiet", "--include-untracked")
    repo.write("clash.txt", "mine\n")

    assert run_script("git-stash-pop") == 1
    assert "'clash.txt'" in capsys.readouterr().err
    assert (repo.root / "clash.txt").read_text(encoding="utf-8") == "mine\n"
    assert repo.git("stash", "list") != ""


def test_a_failed_pop_removes_only_the_untracked_files_the_pop_made(repo: Repo, run_script: RunScript) -> None:
    repo.write("README.md", "stashed\n")
    repo.write("from-stash.txt")
    repo.git("stash", "push", "--quiet", "--include-untracked")
    repo.commit("README.md", "committed\n")
    leave_mail(repo)

    assert run_script("git-stash-pop") == 1
    assert not (repo.root / "from-stash.txt").exists()
    assert (repo.root / MAIL).exists()
    assert repo.git("stash", "list") != ""


@pytest.mark.parametrize("mode", ["rebase", "merge"])
def test_update_branch_ignores_untracked_files(repo: Repo, run_script: RunScript, mode: str) -> None:
    repo.git("switch", "--quiet", "--create", "feat/x")
    repo.commit("feature.txt")
    repo.git("switch", "--quiet", "main")
    repo.commit("main-moved.txt")
    repo.git("switch", "--quiet", "feat/x")
    leave_mail(repo)

    assert run_script("git-update-branch", mode=mode) == 0
    assert (repo.root / "main-moved.txt").exists()
    assert (repo.root / MAIL).exists()


@pytest.mark.parametrize("mode", ["rebase", "merge"])
def test_update_branch_leaves_an_untracked_file_it_would_overwrite_to_git(repo: Repo, run_script: RunScript, capsys: pytest.CaptureFixture[str], mode: str) -> None:
    repo.git("switch", "--quiet", "--create", "feat/x")
    repo.commit("feature.txt")
    repo.git("switch", "--quiet", "main")
    repo.commit("clash.txt", "tracked\n")
    repo.git("switch", "--quiet", "feat/x")
    repo.write("clash.txt", "mine\n")
    before = repo.git("rev-parse", "HEAD")

    assert run_script("git-update-branch", mode=mode) == 1
    assert "would be overwritten" in capsys.readouterr().err
    assert (repo.root / "clash.txt").read_text(encoding="utf-8") == "mine\n"
    assert repo.git("rev-parse", "HEAD") == before


def test_stash_push_still_sees_untracked_files_but_leaves_the_mail(repo: Repo, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    leave_mail(repo)
    repo.write("scratch.txt")

    assert run_script("git-stash-push") == 0
    assert not (repo.root / "scratch.txt").exists()
    assert (repo.root / MAIL).read_text(encoding="utf-8") == "unsent\n"
    assert repo.git("stash", "list") != ""
    assert MAIL not in repo.git("stash", "show", "--include-untracked", "--name-only")


def test_stash_push_with_only_mail_left_has_nothing_to_stash(repo: Repo, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    leave_mail(repo)

    assert run_script("git-stash-push") == 1
    assert "the macromail folder doesn't count" in capsys.readouterr().err
    assert (repo.root / MAIL).exists()
    assert repo.git("stash", "list") == ""
