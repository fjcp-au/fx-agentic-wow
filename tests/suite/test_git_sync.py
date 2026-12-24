import pytest

from conftest import Repo, RunScript


def test_fetch_brings_in_upstream_commits(repo: Repo, clone: Repo, run_script: RunScript) -> None:
    clone.commit("upstream.txt")
    clone.git("push", "--quiet")

    assert run_script("git-fetch") == 0
    assert repo.git("rev-parse", "origin/main") == clone.git("rev-parse", "HEAD")


def test_fetch_fails_without_origin(repo: Repo, run_script: RunScript) -> None:
    repo.git("remote", "remove", "origin")

    assert run_script("git-fetch") != 0


def test_pull_ff_fast_forwards_main(repo: Repo, clone: Repo, run_script: RunScript) -> None:
    clone.commit("upstream.txt")
    clone.git("push", "--quiet")
    repo.git("fetch", "--quiet")

    assert run_script("git-pull-ff") == 0
    assert (repo.root / "upstream.txt").exists()


def test_pull_ff_refuses_a_dirty_file_upstream_changes(repo: Repo, clone: Repo, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    clone.commit("README.md", "upstream\n")
    clone.git("push", "--quiet")
    repo.git("fetch", "--quiet")
    repo.write("README.md", "dirty\n")
    head = repo.git("rev-parse", "HEAD")

    assert run_script("git-pull-ff") == 1
    assert repo.git("rev-parse", "HEAD") == head
    assert (repo.root / "README.md").read_text(encoding="utf-8") == "dirty\n"
    assert "README.md" in capsys.readouterr().err


def test_pull_ff_allows_an_unrelated_dirty_file(repo: Repo, clone: Repo, run_script: RunScript) -> None:
    clone.commit("upstream.txt")
    clone.git("push", "--quiet")
    repo.git("fetch", "--quiet")
    repo.write("README.md", "dirty\n")

    assert run_script("git-pull-ff") == 0
    assert (repo.root / "upstream.txt").exists()
    assert (repo.root / "README.md").read_text(encoding="utf-8") == "dirty\n"


def test_pull_ff_refuses_another_branch(repo: Repo, run_script: RunScript) -> None:
    repo.git("switch", "--quiet", "--create", "feature")

    assert run_script("git-pull-ff") == 1
    assert repo.git("branch", "--show-current").strip() == "feature"


def test_pull_ff_refuses_a_detached_head(repo: Repo, run_script: RunScript) -> None:
    repo.git("switch", "--quiet", "--detach")

    assert run_script("git-pull-ff") == 1


def test_pull_ff_refuses_diverged_history(repo: Repo, clone: Repo, run_script: RunScript) -> None:
    clone.commit("upstream.txt")
    clone.git("push", "--quiet")
    repo.commit("local.txt")
    repo.git("fetch", "--quiet")
    before = repo.git("rev-parse", "HEAD")

    assert run_script("git-pull-ff") == 1
    assert repo.git("rev-parse", "HEAD") == before


def test_push_pushes_branch_and_tags(repo: Repo, run_script: RunScript) -> None:
    repo.commit("a.txt")
    repo.git("tag", "--annotate", "v1.0.0", "--message", "v1.0.0")

    assert run_script("git-push") == 0
    assert repo.git("ls-remote", "origin", "main").split()[0] == repo.git("rev-parse", "HEAD").strip()
    assert "refs/tags/v1.0.0" in repo.git("ls-remote", "--tags", "origin")


def test_push_publishes_a_branch_with_no_upstream(repo: Repo, run_script: RunScript) -> None:
    repo.git("switch", "--quiet", "--create", "feature")
    repo.commit("feature.txt")
    repo.git("tag", "--annotate", "v1.1.0", "--message", "v1.1.0")

    assert run_script("git-push") == 0
    assert repo.git("ls-remote", "origin", "feature").split()[0] == repo.git("rev-parse", "HEAD").strip()
    assert repo.git("rev-parse", "--abbrev-ref", "@{upstream}").strip() == "origin/feature"
    assert "refs/tags/v1.1.0" in repo.git("ls-remote", "--tags", "origin")


def test_push_keeps_an_existing_upstream(repo: Repo, run_script: RunScript) -> None:
    repo.git("config", "push.default", "upstream")
    repo.git("switch", "--quiet", "--create", "feature")
    repo.git("push", "--quiet", "--set-upstream", "origin", "feature:elsewhere")
    repo.commit("feature.txt")

    assert run_script("git-push") == 0
    assert repo.git("rev-parse", "--abbrev-ref", "@{upstream}").strip() == "origin/elsewhere"
    assert repo.git("ls-remote", "origin", "elsewhere").split()[0] == repo.git("rev-parse", "HEAD").strip()
    assert not repo.git("ls-remote", "origin", "refs/heads/feature").strip()


def test_push_fails_on_a_detached_head(repo: Repo, run_script: RunScript) -> None:
    repo.git("switch", "--quiet", "--detach")

    assert run_script("git-push") != 0


def test_push_fails_when_rejected(repo: Repo, clone: Repo, run_script: RunScript) -> None:
    clone.commit("upstream.txt")
    clone.git("push", "--quiet")
    repo.commit("local.txt")

    assert run_script("git-push") != 0
