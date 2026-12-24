from argparse import ArgumentTypeError

import pytest

import _git

from conftest import Repo


def test_microspace_root_unset_gives_a_helpful_error(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("MICA_MICROSPACE_ROOT", raising=False)

    with pytest.raises(SystemExit, match="MICA_MICROSPACE_ROOT is not set"):
        _git.microspace_root()


def test_git_raises_its_exit_code_on_failure(repo: Repo) -> None:
    with pytest.raises(SystemExit) as e:
        _git.git("no-such-subcommand")

    assert e.value.code != 0


def test_git_out_returns_stdout(repo: Repo) -> None:
    assert _git.git_out("branch", "--show-current").strip() == "main"


def test_git_out_echoes_stderr_and_exits_on_failure(repo: Repo, capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as e:
        _git.git_out("rev-parse", "no-such-ref")

    assert e.value.code != 0
    assert "no-such-ref" in capsys.readouterr().err


def test_git_ok(repo: Repo) -> None:
    assert _git.git_ok("rev-parse", "HEAD")
    assert not _git.git_ok("rev-parse", "no-such-ref")


def test_git_try(repo: Repo) -> None:
    assert _git.git_try("rev-parse", "HEAD")
    assert not _git.git_try("rev-parse", "no-such-ref")


def test_commit_id_resolves_a_rev_to_its_full_hash(repo: Repo) -> None:
    assert _git.commit_id("HEAD") == repo.git("rev-parse", "HEAD").strip()


@pytest.mark.parametrize("rev", ["no-such-ref", "--help", "--output=/tmp/x"])
def test_commit_id_refuses_a_rev_that_names_no_commit(repo: Repo, rev: str) -> None:
    with pytest.raises(SystemExit, match="does not name a commit"):
        _git.commit_id(rev)


@pytest.mark.parametrize("name", ["main", "feature/x", "v1.2"])
def test_branch_name_accepts_a_valid_name(repo: Repo, name: str) -> None:
    assert _git.branch_name(name) == name


@pytest.mark.parametrize("name", ["-x", "-", "HEAD", "a..b", "@{-1}", "a b", "x.lock", ""])
def test_branch_name_refuses_an_invalid_name(repo: Repo, name: str) -> None:
    with pytest.raises(SystemExit, match="is not a valid branch name"):
        _git.branch_name(name)


def test_has_ref(repo: Repo) -> None:
    assert _git.has_ref("refs/heads/main")
    assert not _git.has_ref("refs/heads/nowhere")
    assert not _git.has_ref("--help")


def test_boolean_arg() -> None:
    assert _git.boolean_arg("true") is True
    assert _git.boolean_arg("false") is False

    with pytest.raises(ArgumentTypeError, match="expected true or false"):
        _git.boolean_arg("yes")


def test_clean_tree(repo: Repo) -> None:
    assert _git.is_clean_tree()
    _git.require_clean_tree("testing")

    repo.write("untracked.txt")

    assert not _git.is_clean_tree()
    assert _git.is_clean_tree(untracked=False)
    _git.require_clean_tree("testing")

    repo.write("README.md", "changed\n")

    assert not _git.is_clean_tree(untracked=False)
    with pytest.raises(SystemExit, match="before testing"):
        _git.require_clean_tree("testing")


def test_dirty_overlap(repo: Repo) -> None:
    repo.git("switch", "--quiet", "--create", "feature")
    repo.commit("README.md", "branch\n")
    repo.git("switch", "--quiet", "main")
    repo.write("other.txt")
    repo.git("add", "other.txt")

    assert _git.dirty_overlap("refs/heads/feature") == []
    _git.require_no_overlap("branch feature", "refs/heads/feature")

    repo.write("README.md", "dirty\n")

    assert _git.dirty_overlap("refs/heads/feature") == ["README.md"]
    with pytest.raises(SystemExit, match="README.md"):
        _git.require_no_overlap("branch feature", "refs/heads/feature")


def test_dirty_overlap_sees_a_staged_file_that_matches_head_on_disk(repo: Repo) -> None:
    repo.git("switch", "--quiet", "--create", "feature")
    repo.commit("README.md", "branch\n")
    repo.git("switch", "--quiet", "main")
    repo.write("README.md", "staged\n")
    repo.git("add", "README.md")
    (repo.root / "README.md").write_text(repo.git("show", "HEAD:README.md"), encoding="utf-8")

    assert _git.dirty_overlap("refs/heads/feature") == ["README.md"]


def test_current_branch(repo: Repo) -> None:
    assert _git.current_branch() == "main"

    repo.git("switch", "--quiet", "--detach")

    assert _git.current_branch() == ""


def test_git_result_reports_success_and_output(repo: Repo) -> None:
    ok, output = _git.git_result("rev-parse", "--verify", "HEAD")
    assert ok
    assert output == repo.git("rev-parse", "HEAD").strip()

    ok, output = _git.git_result("rev-parse", "--verify", "--end-of-options", "nowhere")
    assert not ok
    assert output.startswith("fatal:")
