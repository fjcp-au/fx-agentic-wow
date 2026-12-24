import json

import pytest

from conftest import Repo, RunScript


def paths(*names: str) -> str:
    return json.dumps(list(names))


def read(repo: Repo, name: str) -> str:
    return (repo.root / name).read_text(encoding="utf-8")


def test_restore_discards_unstaged_changes(repo: Repo, run_script: RunScript) -> None:
    repo.write("README.md", "changed\n")

    assert run_script("git-restore", paths=paths("README.md")) == 0
    assert read(repo, "README.md") == "x\n"
    assert repo.git("status", "--porcelain") == ""


def test_restore_puts_back_the_staged_content(repo: Repo, run_script: RunScript) -> None:
    repo.write("README.md", "staged\n")
    repo.git("add", "README.md")
    repo.write("README.md", "unstaged\n")

    assert run_script("git-restore", paths=paths("README.md")) == 0
    assert read(repo, "README.md") == "staged\n"
    assert repo.git("status", "--porcelain") == "M  README.md\n"


def test_restore_brings_back_a_deleted_file(repo: Repo, run_script: RunScript) -> None:
    (repo.root / "README.md").unlink()

    assert run_script("git-restore", paths="README.md") == 0
    assert read(repo, "README.md") == "x\n"


def test_restore_touches_only_the_named_files(repo: Repo, run_script: RunScript) -> None:
    repo.commit("other.txt")
    repo.write("README.md", "changed\n")
    repo.write("other.txt", "keep\n")
    repo.write("untracked.txt", "keep\n")

    assert run_script("git-restore", paths=paths("README.md")) == 0
    assert read(repo, "other.txt") == "keep\n"
    assert read(repo, "untracked.txt") == "keep\n"


def test_restore_of_several_files_in_a_subdirectory(repo: Repo, run_script: RunScript) -> None:
    (repo.root / "dir").mkdir()
    repo.commit("dir/a.txt")
    repo.commit("dir/b.txt")
    repo.write("dir/a.txt", "changed\n")
    repo.write("dir/b.txt", "changed\n")

    assert run_script("git-restore", paths=paths("dir/a.txt", "dir/b.txt")) == 0
    assert read(repo, "dir/a.txt") == read(repo, "dir/b.txt") == "x\n"


def test_staged_unstages_and_keeps_the_content(repo: Repo, run_script: RunScript) -> None:
    repo.write("README.md", "changed\n")
    repo.git("add", "README.md")

    assert run_script("git-restore", paths=paths("README.md"), staged="true") == 0
    assert read(repo, "README.md") == "changed\n"
    assert repo.git("status", "--porcelain") == " M README.md\n"


def test_staged_unstages_a_new_file(repo: Repo, run_script: RunScript) -> None:
    repo.write("new.txt")
    repo.git("add", "new.txt")

    assert run_script("git-restore", paths=paths("new.txt"), staged="true") == 0
    assert (repo.root / "new.txt").exists()
    assert repo.git("status", "--porcelain") == "?? new.txt\n"


def test_staged_unstages_a_deletion(repo: Repo, run_script: RunScript) -> None:
    repo.git("rm", "--quiet", "README.md")

    assert run_script("git-restore", paths=paths("README.md"), staged="true") == 0
    assert repo.git("status", "--porcelain") == " D README.md\n"


def test_restore_refuses_a_file_deleted_from_the_index(repo: Repo, run_script: RunScript) -> None:
    repo.git("rm", "--quiet", "README.md")

    assert run_script("git-restore", paths=paths("README.md")) == 1
    assert repo.git("status", "--porcelain") == "D  README.md\n"


def test_restore_refuses_an_empty_list(repo: Repo, run_script: RunScript) -> None:
    assert run_script("git-restore", paths="[]") == 1


@pytest.mark.parametrize("path", [".", "/etc/hosts", "../x", "./README.md", "README.md/", "a//README.md", "dir/../README.md"])
def test_restore_refuses_a_path_that_is_not_plain(repo: Repo, run_script: RunScript, path: str) -> None:
    repo.write("README.md", "changed\n")

    assert run_script("git-restore", paths=paths(path)) == 1
    assert read(repo, "README.md") == "changed\n"


@pytest.mark.parametrize("path", ["dir", "*.txt", "dir/*", ":(glob)**", ":/"])
def test_restore_refuses_a_directory_or_a_pattern(repo: Repo, run_script: RunScript, path: str) -> None:
    (repo.root / "dir").mkdir()
    repo.commit("dir/a.txt")
    repo.write("dir/a.txt", "changed\n")

    assert run_script("git-restore", paths=paths(path)) == 1
    assert read(repo, "dir/a.txt") == "changed\n"


def test_restore_refuses_an_untracked_file(repo: Repo, run_script: RunScript) -> None:
    repo.write("new.txt", "keep\n")

    assert run_script("git-restore", paths=paths("new.txt")) == 1
    assert read(repo, "new.txt") == "keep\n"


def test_restore_refuses_the_lot_if_any_path_is_refused(repo: Repo, run_script: RunScript) -> None:
    repo.write("README.md", "changed\n")

    assert run_script("git-restore", paths=paths("README.md", "nowhere.txt")) == 1
    assert read(repo, "README.md") == "changed\n"


@pytest.mark.parametrize("raw", ['["README.md", ""]', '["README.md"', "[1]"])
def test_restore_refuses_a_malformed_list(repo: Repo, run_script: RunScript, raw: str) -> None:
    repo.write("README.md", "changed\n")

    assert run_script("git-restore", paths=raw) != 0
    assert read(repo, "README.md") == "changed\n"
