import json

import pytest

from conftest import Repo, RunScript


def branches(repo: Repo) -> list[str]:
    return sorted(repo.git("branch", "--format=%(refname:short)").split())


def origin_branches(repo: Repo) -> list[str]:
    return sorted(repo.git("ls-remote", "--heads", "origin").replace("refs/heads/", "").split()[1::2])


def push_branch(repo: Repo, name: str) -> None:
    """
    A branch with one commit on it, pushed to origin, with the repo back on main
    """
    repo.git("switch", "--quiet", "--create", name)
    repo.commit(f"{name.replace('/', '-')}.txt")
    repo.git("push", "--quiet", "origin", name)
    repo.git("switch", "--quiet", "main")


def land_branch(repo: Repo, name: str) -> None:
    """
    A pushed branch that has been fast-forwarded into main, which is pushed too
    """
    push_branch(repo, name)
    repo.git("merge", "--quiet", "--ff-only", name)
    repo.git("push", "--quiet", "origin", "main")


def run(run_script: RunScript, names: list[str] | str, **flags: str) -> int:
    return run_script("git-branch-delete", branches=names if isinstance(names, str) else json.dumps(names), **flags)


def test_deletes_a_landed_branch_locally_and_on_origin(repo: Repo, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    land_branch(repo, "feat/x")

    assert run(run_script, ["feat/x"]) == 0
    assert "ok      feat/x: deleted local and origin" in capsys.readouterr().out
    assert branches(repo) == ["main"]
    assert origin_branches(repo) == ["main"]


def test_takes_a_bare_name_as_one_branch(repo: Repo, run_script: RunScript) -> None:
    land_branch(repo, "feat/x")

    assert run(run_script, "feat/x") == 0
    assert branches(repo) == ["main"]


def test_deletes_a_branch_that_landed_as_a_cherry_pick(repo: Repo, run_script: RunScript) -> None:
    push_branch(repo, "feat/x")
    repo.commit("other.txt")
    repo.git("cherry-pick", "feat/x")
    repo.git("push", "--quiet", "origin", "main")

    assert "feat/x" not in repo.git("branch", "--merged", "main")
    assert run(run_script, ["feat/x"]) == 0
    assert branches(repo) == ["main"]
    assert origin_branches(repo) == ["main"]


def test_remote_false_keeps_the_branch_on_origin(repo: Repo, run_script: RunScript) -> None:
    land_branch(repo, "feat/x")

    assert run(run_script, ["feat/x"], remote="false") == 0
    assert branches(repo) == ["main"]
    assert origin_branches(repo) == ["feat/x", "main"]


def test_deletes_a_branch_that_is_only_on_origin(repo: Repo, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    land_branch(repo, "feat/x")
    repo.git("branch", "--delete", "feat/x")

    assert run(run_script, ["feat/x"]) == 0
    assert "deleted origin" in capsys.readouterr().out
    assert origin_branches(repo) == ["main"]


def test_refuses_main(repo: Repo, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    repo.git("switch", "--quiet", "--create", "feat/x")

    assert run(run_script, ["main"]) == 1
    assert "main is never deleted" in capsys.readouterr().out
    assert "main" in branches(repo)
    assert "main" in origin_branches(repo)


def test_refuses_the_current_branch(repo: Repo, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    land_branch(repo, "feat/x")
    repo.git("switch", "--quiet", "feat/x")

    assert run(run_script, ["feat/x"]) == 1
    assert "it is the current branch" in capsys.readouterr().out
    assert "feat/x" in branches(repo)
    assert "feat/x" in origin_branches(repo)


@pytest.mark.parametrize("name", ["feat/*", "feat/?", "feat/[xy]", "feat\\x"])
def test_refuses_a_glob(repo: Repo, run_script: RunScript, capsys: pytest.CaptureFixture[str], name: str) -> None:
    land_branch(repo, "feat/x")

    assert run(run_script, [name]) == 1
    assert "a glob" in capsys.readouterr().out
    assert "feat/x" in branches(repo)


@pytest.mark.parametrize("name", ["-x", "HEAD", "a..b", "feat/x.lock"])
def test_refuses_an_invalid_name(repo: Repo, run_script: RunScript, capsys: pytest.CaptureFixture[str], name: str) -> None:
    assert run(run_script, [name]) == 1
    assert "not a valid branch name" in capsys.readouterr().out


def test_refuses_a_branch_that_has_not_landed(repo: Repo, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    push_branch(repo, "feat/x")

    assert run(run_script, ["feat/x"]) == 1
    assert "not landed" in capsys.readouterr().out
    assert "feat/x" in branches(repo)
    assert "feat/x" in origin_branches(repo)


def test_refuses_when_origin_has_commits_that_have_not_landed(repo: Repo, clone: Repo, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    land_branch(repo, "feat/x")
    clone.git("fetch", "--quiet", "origin")
    clone.git("switch", "--quiet", "feat/x")
    clone.commit("more.txt")
    clone.git("push", "--quiet", "origin", "feat/x")

    assert run(run_script, ["feat/x"]) == 1
    assert "not landed" in capsys.readouterr().out
    assert "feat/x" in branches(repo)
    assert "feat/x" in origin_branches(repo)


def test_refuses_a_branch_that_does_not_exist(repo: Repo, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    assert run(run_script, ["nowhere"]) == 1
    assert "no such branch here or on origin" in capsys.readouterr().out


def test_reports_a_missing_branch_without_mentioning_origin_when_local_only(repo: Repo, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    assert run(run_script, ["nowhere"], remote="false") == 1
    assert "no such branch here\n" in capsys.readouterr().out


def test_a_refused_branch_does_not_stop_the_others(repo: Repo, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    land_branch(repo, "feat/done")
    push_branch(repo, "feat/open")

    assert run(run_script, ["feat/open", "feat/done", "feat/done"]) == 1

    out = capsys.readouterr().out
    assert "REFUSED feat/open: not landed" in out
    assert out.count("feat/done") == 1
    assert branches(repo) == ["feat/open", "main"]


def test_reports_a_local_delete_that_git_refuses(repo: Repo, run_script: RunScript, tmp_path_factory: pytest.TempPathFactory, capsys: pytest.CaptureFixture[str]) -> None:
    land_branch(repo, "feat/x")
    repo.git("worktree", "add", "--quiet", str(tmp_path_factory.mktemp("wt") / "w"), "feat/x")

    assert run(run_script, ["feat/x"]) == 1
    assert "git branch -D failed" in capsys.readouterr().out
    assert "feat/x" in origin_branches(repo)


def test_reports_an_origin_delete_that_is_refused(repo: Repo, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    land_branch(repo, "feat/x")
    repo.git("config", "--file", str(repo.origin / "config"), "receive.denyDeletes", "true")

    assert run(run_script, ["feat/x"]) == 1
    assert "deleted local, but the delete on origin failed" in capsys.readouterr().out
    assert branches(repo) == ["main"]
    assert "feat/x" in origin_branches(repo)


def test_reports_an_origin_delete_that_is_refused_for_an_origin_only_branch(repo: Repo, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    land_branch(repo, "feat/x")
    repo.git("branch", "--delete", "feat/x")
    repo.git("config", "--file", str(repo.origin / "config"), "receive.denyDeletes", "true")

    assert run(run_script, ["feat/x"]) == 1
    assert "deleted nothing, but the delete on origin failed" in capsys.readouterr().out


def test_goes_on_with_what_it_has_when_origin_cannot_be_fetched(repo: Repo, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    land_branch(repo, "feat/x")
    repo.git("remote", "set-url", "origin", str(repo.origin) + "-gone")

    assert run(run_script, ["feat/x"], remote="false") == 0
    assert "could not fetch origin" in capsys.readouterr().err
    assert branches(repo) == ["main"]


def test_without_an_origin_main_only_the_local_main_counts(repo: Repo, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    push_branch(repo, "feat/open")
    repo.git("remote", "set-url", "origin", str(repo.origin) + "-gone")
    repo.git("update-ref", "-d", "refs/remotes/origin/main")

    assert run(run_script, ["feat/open"], remote="false") == 1
    assert "not landed" in capsys.readouterr().out
    assert "feat/open" in branches(repo)


def test_a_branch_landed_only_in_an_unpushed_main_is_not_deleted_on_origin(repo: Repo, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    push_branch(repo, "feat/x")
    repo.git("merge", "--quiet", "--ff-only", "feat/x")

    assert run(run_script, ["feat/x"]) == 1
    assert "push main first" in capsys.readouterr().out
    assert branches(repo) == ["feat/x", "main"]
    assert origin_branches(repo) == ["feat/x", "main"]


def test_a_branch_landed_only_in_an_unpushed_main_can_go_locally(repo: Repo, run_script: RunScript) -> None:
    push_branch(repo, "feat/x")
    repo.git("merge", "--quiet", "--ff-only", "feat/x")

    assert run(run_script, ["feat/x"], remote="false") == 0
    assert branches(repo) == ["main"]
    assert origin_branches(repo) == ["feat/x", "main"]


def test_a_rebased_branch_landed_only_in_an_unpushed_main_can_go_locally(repo: Repo, run_script: RunScript) -> None:
    push_branch(repo, "feat/x")
    repo.commit("other.txt")
    repo.git("cherry-pick", "feat/x")

    assert run(run_script, ["feat/x"], remote="false") == 0
    assert branches(repo) == ["main"]


def test_a_refusal_names_the_commits_that_are_not_on_main(repo: Repo, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    push_branch(repo, "feat/x")
    repo.git("switch", "--quiet", "feat/x")
    repo.commit("second.txt")
    repo.git("switch", "--quiet", "main")
    repo.git("cherry-pick", "feat/x~1")
    repo.git("push", "--quiet", "origin", "main")
    missing = repo.git("rev-parse", "--short=9", "feat/x").strip()

    assert run(run_script, ["feat/x"], remote="false") == 1
    assert f"missing: {missing}" in capsys.readouterr().out
    assert "feat/x" in branches(repo)


def test_an_origin_branch_is_not_landed_when_there_is_no_origin_main_to_compare(repo: Repo, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    push_branch(repo, "feat/x")
    repo.git("remote", "set-url", "origin", str(repo.origin) + "-gone")
    repo.git("update-ref", "-d", "refs/remotes/origin/main")

    assert run(run_script, ["feat/x"]) == 1
    assert "missing: " in capsys.readouterr().out


def test_a_ref_that_cannot_be_compared_never_counts_the_branch_as_landed(repo: Repo, run_script: RunScript) -> None:
    push_branch(repo, "feat/x")
    repo.commit("other.txt")
    repo.git("cherry-pick", "feat/x")
    repo.git("update-ref", "refs/remotes/origin/main", repo.git("rev-parse", "HEAD^{tree}").strip())

    assert run(run_script, ["feat/x"], remote="false") == 0
    assert branches(repo) == ["main"]


def land_changed(repo: Repo, ref: str, keep: str = "", drop: str = "") -> None:
    """
    Lands a commit on main as a rebase with a conflict fix would: same author, date and subject, but another patch
    """
    repo.git("cherry-pick", "--no-commit", ref)

    if drop:
        repo.git("rm", "--quiet", "--force", drop)

    if keep:
        repo.write(keep, "fixed\n")
        repo.git("add", keep)

    repo.git("commit", "--quiet", "--reuse-message", ref)


def branch_commit(repo: Repo, subject: str, *files: str) -> None:
    for name in files:
        repo.write(name)
        repo.git("add", name)

    repo.git("commit", "--quiet", "--message", subject, "--date", "2020-01-01T00:00:00+00:00")


def pushed_branch(repo: Repo, name: str, *commits: tuple[str, str]) -> None:
    repo.git("switch", "--quiet", "--create", name)

    for subject, files in commits:
        branch_commit(repo, subject, *files.split())

    repo.git("push", "--quiet", "origin", name)
    repo.git("switch", "--quiet", "main")


def test_deletes_a_branch_whose_commits_landed_with_a_conflict_fix(repo: Repo, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    push_branch(repo, "feat/x")
    repo.commit("other.txt")
    land_changed(repo, "feat/x", keep="feat-x.txt")
    repo.git("push", "--quiet", "origin", "main")
    old, new = repo.git("rev-parse", "--short=9", "feat/x").strip(), repo.git("rev-parse", "--short=9", "HEAD").strip()

    assert run(run_script, ["feat/x"]) == 0
    assert f"deleted local and origin (1 commit matched by author and subject: {old} → {new})" in capsys.readouterr().out
    assert branches(repo) == ["main"]
    assert origin_branches(repo) == ["main"]


def test_refuses_when_the_landed_commit_touches_fewer_files(repo: Repo, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    pushed_branch(repo, "feat/x", ("add both", "p.txt q.txt"))
    land_changed(repo, "feat/x", drop="q.txt")
    repo.git("push", "--quiet", "origin", "main")

    assert run(run_script, ["feat/x"]) == 1
    assert "not landed" in capsys.readouterr().out
    assert "feat/x" in branches(repo)


def test_refuses_when_the_author_date_differs(repo: Repo, run_script: RunScript) -> None:
    push_branch(repo, "feat/x")
    land_changed(repo, "feat/x", keep="feat-x.txt")
    repo.git("commit", "--quiet", "--amend", "--no-edit", "--date", "2001-01-01T00:00:00+00:00")
    repo.git("push", "--quiet", "origin", "main")

    assert run(run_script, ["feat/x"]) == 1
    assert "feat/x" in branches(repo)


def test_refuses_when_two_branch_commits_share_a_subject_and_main_has_one(repo: Repo, run_script: RunScript) -> None:
    pushed_branch(repo, "feat/x", ("same", "a.txt"), ("same", "b.txt"))
    land_changed(repo, "feat/x~1", keep="a.txt")
    repo.git("push", "--quiet", "origin", "main")

    assert run(run_script, ["feat/x"]) == 1
    assert "feat/x" in branches(repo)


def test_refuses_when_one_of_two_commits_with_a_subject_landed_as_an_identical_patch(repo: Repo, run_script: RunScript) -> None:
    pushed_branch(repo, "feat/x", ("same", "a.txt"), ("same", "b.txt"))
    repo.git("cherry-pick", "feat/x~1")
    repo.git("push", "--quiet", "origin", "main")

    assert run(run_script, ["feat/x"]) == 1
    assert "feat/x" in branches(repo)


def test_a_stale_local_main_does_not_stop_a_match_on_origin_main(repo: Repo, run_script: RunScript) -> None:
    push_branch(repo, "feat/x")
    land_changed(repo, "feat/x", keep="feat-x.txt")
    repo.git("push", "--quiet", "origin", "main")
    repo.git("reset", "--quiet", "--hard", "HEAD~1")

    assert run(run_script, ["feat/x"], remote="false") == 0
    assert branches(repo) == ["main"]


def test_refuses_a_same_subject_commit_from_before_the_branch_point(repo: Repo, run_script: RunScript) -> None:
    branch_commit(repo, "same", "a.txt")
    repo.git("switch", "--quiet", "--create", "feat/x")
    repo.write("a.txt", "changed\n")
    repo.git("commit", "--quiet", "--all", "--message", "same", "--date", "2020-01-01T00:00:00+00:00")
    repo.git("push", "--quiet", "origin", "feat/x")
    repo.git("switch", "--quiet", "main")
    repo.git("push", "--quiet", "origin", "main")

    assert run(run_script, ["feat/x"]) == 1
    assert "feat/x" in branches(repo)


def test_refuses_a_branch_with_a_merge_commit_even_when_its_commits_match(repo: Repo, run_script: RunScript) -> None:
    push_branch(repo, "feat/x")
    repo.commit("other.txt")
    repo.git("switch", "--quiet", "feat/x")
    repo.git("merge", "--quiet", "--no-edit", "main")
    repo.git("push", "--quiet", "origin", "feat/x")
    repo.git("switch", "--quiet", "main")
    land_changed(repo, "feat/x~1", keep="feat-x.txt")
    repo.git("push", "--quiet", "origin", "main")

    assert run(run_script, ["feat/x"]) == 1
    assert "feat/x" in branches(repo)


def test_matches_a_commit_whose_files_have_spaces_in_their_names(repo: Repo, run_script: RunScript) -> None:
    pushed_branch(repo, "feat/x", ("add spaced", "my file.txt"))
    land_changed(repo, "feat/x", keep="my file.txt")
    repo.git("push", "--quiet", "origin", "main")

    assert run(run_script, ["feat/x"]) == 0
    assert branches(repo) == ["main"]
