import pytest

import _git

from conftest import Repo, RunScript


EMPTY_TREE = "4b825dc642cb6eb9a060e54bf8d69288fbee4904"


def test_push_stashes_untracked_files_with_a_label(repo: Repo, run_script: RunScript) -> None:
    repo.write("new.txt")

    assert run_script("git-stash-push", message="wip") == 0
    assert repo.git("status", "--porcelain") == ""
    assert "wip" in repo.git("stash", "list")


def test_push_without_a_label(repo: Repo, run_script: RunScript) -> None:
    repo.write("README.md", "changed\n")

    assert run_script("git-stash-push") == 0
    assert repo.git("stash", "list").count("\n") == 1


def test_push_refuses_a_clean_tree(repo: Repo, run_script: RunScript) -> None:
    assert run_script("git-stash-push") == 1
    assert repo.git("stash", "list") == ""


def test_pop_restores_the_stash(repo: Repo, run_script: RunScript) -> None:
    repo.write("new.txt")
    repo.git("stash", "push", "--include-untracked")

    assert run_script("git-stash-pop") == 0
    assert (repo.root / "new.txt").exists()
    assert repo.git("stash", "list") == ""


def test_pop_refuses_a_dirty_tree(repo: Repo, run_script: RunScript) -> None:
    repo.write("new.txt")
    repo.git("stash", "push", "--include-untracked")
    repo.write("README.md", "dirty\n")

    assert run_script("git-stash-pop") == 1
    assert repo.git("stash", "list") != ""


def test_pop_refuses_an_empty_stash(repo: Repo, run_script: RunScript) -> None:
    assert run_script("git-stash-pop") == 1


def test_pop_an_older_entry_by_index(repo: Repo, run_script: RunScript) -> None:
    repo.write("older.txt")
    repo.git("stash", "push", "--include-untracked", "--message", "older")
    repo.write("newer.txt")
    repo.git("stash", "push", "--include-untracked", "--message", "newer")

    assert run_script("git-stash-pop", index="1") == 0
    assert (repo.root / "older.txt").exists()
    assert not (repo.root / "newer.txt").exists()
    assert "newer" in (stash := repo.git("stash", "list")) and "older" not in stash


def test_pop_refuses_a_missing_index(repo: Repo, run_script: RunScript) -> None:
    repo.write("new.txt")
    repo.git("stash", "push", "--include-untracked")

    assert run_script("git-stash-pop", index="1") == 1
    assert repo.git("stash", "list").count("\n") == 1


@pytest.mark.parametrize("index", ["-1", "one", "{0}", ""])
def test_pop_refuses_a_malformed_index(repo: Repo, run_script: RunScript, index: str) -> None:
    repo.write("new.txt")
    repo.git("stash", "push", "--include-untracked")

    assert run_script("git-stash-pop", index=index) != 0
    assert repo.git("stash", "list").count("\n") == 1


def test_pop_conflict_restores_the_tree_and_keeps_the_entry(repo: Repo, run_script: RunScript) -> None:
    repo.write("README.md", "stashed\n")
    repo.write("from-stash.txt")
    repo.git("stash", "push", "--include-untracked")
    repo.commit("README.md", "committed\n")
    head = repo.git("rev-parse", "HEAD")

    assert run_script("git-stash-pop") == 1
    assert repo.git("status", "--porcelain") == ""
    assert repo.git("rev-parse", "HEAD") == head
    assert (repo.root / "README.md").read_text(encoding="utf-8") == "committed\n"
    assert repo.git("stash", "list").count("\n") == 1


def test_pop_conflict_without_untracked_files_restores_the_tree(repo: Repo, run_script: RunScript) -> None:
    repo.write("README.md", "stashed\n")
    repo.git("stash", "push")
    repo.commit("README.md", "committed\n")

    assert run_script("git-stash-pop") == 1
    assert repo.git("status", "--porcelain") == ""
    assert repo.git("stash", "list") != ""


def test_pop_conflict_with_an_empty_untracked_parent_never_cleans(
    repo: Repo, run_script: RunScript, monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo.write("README.md", "stashed\n")
    repo.git("stash", "push")
    untracked = repo.git("commit-tree", EMPTY_TREE, "-m", "untracked").strip()
    entry     = repo.git(
        "commit-tree", repo.git("rev-parse", "stash@{0}^{tree}").strip(),
        "-p", "stash@{0}^1", "-p", "stash@{0}^2", "-p", untracked, "-m", "WIP",
    ).strip()
    repo.git("stash", "drop", "--quiet")
    repo.git("stash", "store", "--message", "WIP", entry)
    repo.commit("README.md", "committed\n")

    calls: list[tuple[str, ...]] = []
    real = _git.git
    monkeypatch.setattr(_git, "git", lambda *args: (calls.append(args), real(*args))[1])

    assert run_script("git-stash-pop") == 1
    assert not [c for c in calls if "clean" in c]
    assert repo.git("status", "--porcelain") == ""
    assert repo.git("stash", "list").count("\n") == 1


def test_pop_conflict_leaves_ignored_files_alone(repo: Repo, run_script: RunScript) -> None:
    repo.commit(".gitignore", "*.log\n")
    repo.write("README.md", "stashed\n")
    repo.git("stash", "push")
    repo.commit("README.md", "committed\n")
    repo.write("keep.log")

    assert run_script("git-stash-pop") == 1
    assert (repo.root / "keep.log").exists()


def make_folder(repo: Repo, name: str) -> None:
    """
    The sandbox forbids creating a *.agent folder, so these tests skip there and run where the folder can be made
    """
    try:
        (repo.root / name).mkdir(parents=True)
    except PermissionError:
        pytest.skip("the sandbox forbids creating a *.agent folder")


def test_push_leaves_every_agent_package_where_it_is(repo: Repo, run_script: RunScript) -> None:
    for folder in ("a.agent", "deep/er/b.agent", "z_archive/c.agent/conversation"):
        make_folder(repo, folder)

    repo.write("a.agent/agent.json")
    repo.write("deep/er/b.agent/agent.json")
    repo.write("z_archive/c.agent/conversation/history.json")
    repo.write("new.txt")

    assert run_script("git-stash-push") == 0
    assert not (repo.root / "new.txt").exists()
    assert (repo.root / "a.agent/agent.json").exists()
    assert (repo.root / "deep/er/b.agent/agent.json").exists()
    assert (repo.root / "z_archive/c.agent/conversation/history.json").exists()
    assert repo.git("ls-tree", "-r", "--name-only", "stash@{0}^3").strip() == "new.txt"


def test_push_refuses_a_tree_whose_only_changes_are_agent_packages(repo: Repo, run_script: RunScript) -> None:
    make_folder(repo, "a.agent")
    repo.write("a.agent/agent.json")

    assert run_script("git-stash-push") == 1
    assert repo.git("stash", "list") == ""
    assert (repo.root / "a.agent/agent.json").exists()


def test_a_refused_pop_says_what_the_entry_holds(repo: Repo, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    for name in ("one.txt", "two.txt", "three.txt", "four.txt", "five.txt", "six.txt"):
        repo.write(name)

    repo.write("README.md", "stashed\n")
    repo.git("stash", "push", "--include-untracked")
    repo.write("one.txt", "mine\n")

    assert run_script("git-stash-pop") == 1
    err = capsys.readouterr().err
    assert "the entry is kept" in err
    assert "holds 1 tracked file: README.md" in err
    assert "holds 6 untracked files: " in err
    assert ", ..." in err


def test_a_conflicting_pop_says_what_the_entry_holds(repo: Repo, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    repo.write("README.md", "stashed\n")
    repo.git("stash", "push")
    repo.commit("README.md", "committed\n")

    assert run_script("git-stash-pop") == 1
    assert "holds 1 tracked file: README.md" in capsys.readouterr().err
