import threading
import time

from pathlib import Path

import pytest

import _git

from conftest import Repo, RunScript


TRAILER = "Co-Authored-By: Micah <micah@ai.fjcp.au>"


def test_commits_staged_changes_with_trailer(repo: Repo, run_script: RunScript) -> None:
    repo.write("a.txt")
    repo.git("add", "a.txt")

    assert run_script("git-commit", message="Add a") == 0
    assert repo.head_message().splitlines()[0] == "Add a"
    assert TRAILER in repo.head_message()


def test_all_stages_tracked_changes_only(repo: Repo, run_script: RunScript) -> None:
    repo.write("a.txt", "one\n")
    repo.write("gone.txt")
    repo.git("add", "a.txt", "gone.txt")
    repo.git("commit", "--quiet", "--message", "base")
    repo.write("a.txt", "two\n")
    (repo.root / "gone.txt").unlink()
    repo.write("new.txt")
    (repo.root / ".microspace/mail/inbox").mkdir(parents=True)
    repo.write(".microspace/mail/inbox/m.md")

    assert run_script("git-commit", message="Tracked only", all="true") == 0

    assert repo.git("show", "--name-status", "--format=", "HEAD").splitlines() == ["M\ta.txt", "D\tgone.txt"]
    assert repo.git("status", "--porcelain").splitlines() == ["?? .microspace/", "?? new.txt"]


def test_all_with_paths_also_adds_the_named_new_files(repo: Repo, run_script: RunScript) -> None:
    repo.write("a.txt")
    repo.write("b.txt")

    assert run_script("git-commit", message="Add a", all="true", paths='["a.txt"]') == 0
    assert repo.git("status", "--porcelain") == "?? b.txt\n"


def test_paths_stage_only_those_paths(repo: Repo, run_script: RunScript) -> None:
    repo.write("a.txt")
    repo.write("b.txt")
    repo.write("c.txt")

    assert run_script("git-commit", message="Add a and b", paths='["a.txt", "b.txt"]') == 0
    assert repo.git("status", "--porcelain") == "?? c.txt\n"


def test_a_bare_path_is_accepted(repo: Repo, run_script: RunScript) -> None:
    repo.write("a.txt")
    repo.write("b.txt")

    assert run_script("git-commit", message="Add a", paths="a.txt") == 0
    assert repo.git("status", "--porcelain") == "?? b.txt\n"


def test_all_false_with_paths_stages_paths(repo: Repo, run_script: RunScript) -> None:
    repo.write("a.txt")
    repo.write("b.txt")

    assert run_script("git-commit", message="Add a", all="false", paths='["a.txt"]') == 0
    assert repo.git("status", "--porcelain") == "?? b.txt\n"


def test_empty_message_is_refused(repo: Repo, run_script: RunScript) -> None:
    repo.write("a.txt")

    assert run_script("git-commit", message="   ", all="true") == 1
    assert repo.git("status", "--porcelain") == "?? a.txt\n"


@pytest.mark.parametrize("value", ["True", "1", "yes", ""])
def test_all_rejects_non_boolean_text(repo: Repo, run_script: RunScript, value: str) -> None:
    assert run_script("git-commit", message="m", all=value) == 2


@pytest.mark.parametrize("value", ["[not json", '["a.txt", ""]', "[1, 2]", '[]extra'])
def test_paths_rejects_bad_lists(repo: Repo, run_script: RunScript, value: str) -> None:
    assert run_script("git-commit", message="m", paths=value) == 2


def test_nothing_to_commit_fails(repo: Repo, run_script: RunScript) -> None:
    assert run_script("git-commit", message="Nothing") != 0


def test_all_leaves_tracked_mail_moves_unstaged(repo: Repo, run_script: RunScript) -> None:
    (repo.root / ".microspace/mail/inbox").mkdir(parents=True)
    (repo.root / ".microspace/mail/archive").mkdir()
    repo.write("a.txt", "one\n")
    repo.write(".microspace/mail/inbox/m.md")
    repo.write(".microspace/mail/archive/old.md")
    repo.git("add", ".")
    repo.git("commit", "--quiet", "--message", "base")
    repo.write("a.txt", "two\n")
    repo.write(".microspace/mail/archive/old.md", "changed\n")
    (repo.root / ".microspace/mail/inbox/m.md").rename(repo.root / ".microspace/mail/archive/m.md")

    assert run_script("git-commit", message="Not the mail", all="true") == 0

    assert repo.git("show", "--name-status", "--format=", "HEAD").splitlines() == ["M\ta.txt"]
    assert " D .microspace/mail/inbox/m.md" in repo.git("status", "--porcelain")


def test_paths_may_name_mail(repo: Repo, run_script: RunScript) -> None:
    (repo.root / ".microspace/mail").mkdir(parents=True)
    repo.write(".microspace/mail/m.md")

    assert run_script("git-commit", message="Mail", paths='[".microspace/mail"]') == 0


def intend(repo: Repo) -> None:
    repo.git("add", "--intent-to-add", ".")


def make_link(repo: Repo, name: str, target: str) -> None:
    (repo.root / name).parent.mkdir(parents=True, exist_ok=True)
    (repo.root / name).symlink_to(target)


@pytest.mark.parametrize("target", ["/etc/passwd", "/", "../elsewhere", "..", "../../x", "docs/../../x", "sub/../.."])
@pytest.mark.parametrize("how", ["all", "paths", "staged"])
def test_a_link_leaving_the_repo_is_refused_unstaged_and_named(repo: Repo, run_script: RunScript, capsys: pytest.CaptureFixture[str], how: str, target: str) -> None:
    make_link(repo, "bad", target)
    repo.write("ordinary.txt")
    head = repo.git("rev-parse", "HEAD")
    if how == "staged":
        repo.git("add", "bad", "ordinary.txt")
    if how == "all":
        intend(repo)
    args = {"all": {"all": "true"}, "paths": {"paths": '["bad", "ordinary.txt"]'}, "staged": {}}[how]

    assert run_script("git-commit", message="Add a link", **args) == 1

    err = capsys.readouterr().err
    assert f"  bad -> {target}" in err
    assert "nothing committed" in err
    assert repo.git("rev-parse", "HEAD") == head
    assert repo.git("diff", "--cached", "--name-only") == {"paths": "", "all": "ordinary.txt\n", "staged": "ordinary.txt\n"}[how]


def test_a_link_in_a_subdirectory_is_judged_from_there(repo: Repo, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    make_link(repo, "sub/deeper/up", "../../README.md")
    make_link(repo, "sub/out", "../../../x")
    intend(repo)

    assert run_script("git-commit", message="Add links", all="true") == 1

    err = capsys.readouterr().err
    assert "  sub/out -> ../../../x" in err
    assert "sub/deeper/up" not in err


@pytest.mark.parametrize("target", ["README.md", "docs", "./docs", "sub/../README.md", ".", "sub/.."])
def test_a_link_that_stays_inside_the_repo_is_committed(repo: Repo, run_script: RunScript, target: str) -> None:
    make_link(repo, "ok", target)
    intend(repo)

    assert run_script("git-commit", message="Add a link", all="true") == 0
    assert repo.git("ls-tree", "HEAD", "ok").startswith("120000 blob")


def test_a_dangling_link_that_stays_inside_the_repo_is_committed(repo: Repo, run_script: RunScript) -> None:
    make_link(repo, "ok", "not/there/yet")

    assert run_script("git-commit", message="Add a link", paths='["ok"]') == 0


def test_a_retargeted_link_is_refused(repo: Repo, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    make_link(repo, "ok", "README.md")
    intend(repo)
    assert run_script("git-commit", message="Add a link", all="true") == 0
    (repo.root / "ok").unlink()
    (repo.root / "ok").symlink_to("/etc")

    assert run_script("git-commit", message="Retarget", all="true") == 1

    assert "  ok -> /etc" in capsys.readouterr().err
    assert repo.git("cat-file", "-p", "HEAD:ok") == "README.md"


def test_a_deleted_link_and_a_file_replacing_a_link_are_committed(repo: Repo, run_script: RunScript) -> None:
    make_link(repo, "gone", "/etc")
    repo.git("add", "gone")
    repo.git("commit", "--quiet", "--message", "outside link, made without the tool")
    (repo.root / "gone").unlink()
    repo.write("gone", "now a file\n")

    assert run_script("git-commit", message="Replace the link", all="true") == 0
    assert repo.git("ls-tree", "HEAD", "gone").startswith("100644 blob")


def test_a_link_already_committed_and_left_alone_does_not_block_a_commit(repo: Repo, run_script: RunScript) -> None:
    make_link(repo, "old", "/etc")
    repo.git("add", "old")
    repo.git("commit", "--quiet", "--message", "outside link, made without the tool")
    repo.write("a.txt")
    intend(repo)

    assert run_script("git-commit", message="Add a", all="true") == 0


def test_push_publishes_the_commit(repo: Repo, run_script: RunScript) -> None:
    repo.write("a.txt")

    assert run_script("git-commit", message="Add a", paths='["a.txt"]', push="true") == 0
    assert repo.git("ls-remote", "origin", "main").split()[0] == repo.git("rev-parse", "HEAD").strip()


def test_push_sets_the_upstream_of_a_new_branch(repo: Repo, run_script: RunScript) -> None:
    repo.git("switch", "--quiet", "--create", "feature")
    repo.write("a.txt")

    assert run_script("git-commit", message="Add a", paths='["a.txt"]', push="true") == 0
    assert repo.git("rev-parse", "--abbrev-ref", "@{upstream}").strip() == "origin/feature"


def test_no_push_without_the_flag(repo: Repo, run_script: RunScript) -> None:
    before = repo.git("ls-remote", "origin", "main")
    repo.write("a.txt")

    assert run_script("git-commit", message="Add a", paths='["a.txt"]') == 0
    assert repo.git("ls-remote", "origin", "main") == before


def test_push_does_not_send_tags(repo: Repo, run_script: RunScript) -> None:
    repo.git("tag", "--annotate", "v9.9.9", "--message", "v9.9.9")
    repo.write("a.txt")

    assert run_script("git-commit", message="Add a", paths='["a.txt"]', push="true") == 0
    assert "v9.9.9" not in repo.git("ls-remote", "--tags", "origin")


def test_a_rejected_push_fails_but_keeps_the_commit(repo: Repo, clone: Repo, run_script: RunScript) -> None:
    clone.commit("upstream.txt")
    clone.git("push", "--quiet")
    repo.write("a.txt")

    assert run_script("git-commit", message="Add a", paths='["a.txt"]', push="true") != 0
    assert repo.head_message().splitlines()[0] == "Add a"


def test_a_refused_link_is_not_pushed(repo: Repo, run_script: RunScript) -> None:
    before = repo.git("ls-remote", "origin", "main")
    (repo.root / "bad").symlink_to("/etc")

    assert run_script("git-commit", message="Link", paths='["bad"]', push="true") == 1
    assert repo.git("ls-remote", "origin", "main") == before


def lock_for_a_while(path, seconds: float) -> threading.Thread:
    path.write_text("", encoding="utf-8")
    release = threading.Timer(seconds, path.unlink)
    release.start()
    return release


def test_paths_commit_only_those_paths_and_not_what_another_agent_staged(repo: Repo, run_script: RunScript) -> None:
    repo.write("theirs.txt")
    repo.git("add", "theirs.txt")
    repo.write("mine.txt")

    assert run_script("git-commit", message="Mine", paths='["mine.txt"]') == 0

    assert repo.git("show", "--name-only", "--format=", "HEAD") == "mine.txt\n"
    assert repo.git("diff", "--cached", "--name-only") == "theirs.txt\n"
    assert TRAILER in repo.head_message()


def test_a_commit_that_lands_while_this_one_is_built_is_kept(repo: Repo, run_script: RunScript, monkeypatch: pytest.MonkeyPatch) -> None:
    repo.write("mine.txt")
    real, landed = _git.git_result, []

    def racing(*args: str) -> tuple[bool, str]:
        result = real(*args)
        if args[:2] == ("rev-parse", "--verify") and not landed:
            landed.append(True)
            repo.write("other.txt")
            repo.git("add", "other.txt")
            repo.git("commit", "--quiet", "--message", "other agent")
        return result

    monkeypatch.setattr(_git, "git_result", racing)

    assert run_script("git-commit", message="Mine", paths='["mine.txt"]') == 0

    assert {"mine.txt", "other.txt"} <= set(repo.git("ls-tree", "-r", "--name-only", "HEAD").split())
    assert repo.git("log", "--format=%s", "-2").splitlines() == ["Mine", "other agent"]


def test_a_lock_released_within_the_wait_is_waited_out(repo: Repo, run_script: RunScript) -> None:
    repo.write("mine.txt")
    release = lock_for_a_while(repo.root / ".git" / "index.lock", 0.6)

    assert run_script("git-commit", message="Mine", paths='["mine.txt"]') == 0

    release.join()
    assert repo.git("status", "--porcelain") == ""


def test_a_lock_held_past_the_wait_fails_naming_it_and_keeps_the_commit(repo: Repo, run_script: RunScript, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    monkeypatch.setattr(_git, "LOCK_WAIT", 0.3)
    repo.write("mine.txt")
    (repo.root / ".git" / "index.lock").write_text("", encoding="utf-8")

    assert run_script("git-commit", message="Mine", paths='["mine.txt"]') == 1

    err = capsys.readouterr().err
    assert "index.lock" in err
    assert "the commit was made" in err
    assert repo.head_message().splitlines()[0] == "Mine"


def test_a_ref_lock_held_past_the_wait_fails_and_commits_nothing(repo: Repo, run_script: RunScript, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    monkeypatch.setattr(_git, "LOCK_WAIT", 0.3)
    head = repo.git("rev-parse", "HEAD")
    repo.write("mine.txt")
    (repo.root / ".git" / "refs" / "heads" / "main.lock").write_text("", encoding="utf-8")

    assert run_script("git-commit", message="Mine", paths='["mine.txt"]') == 1

    assert "nothing committed" in capsys.readouterr().err
    assert repo.git("rev-parse", "HEAD") == head


def test_a_path_already_committed_is_a_success_that_says_so(repo: Repo, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    repo.commit("a.txt")
    head = repo.git("rev-parse", "HEAD")

    assert run_script("git-commit", message="Again", paths='["a.txt"]') == 0

    assert "nothing left to commit" in capsys.readouterr().out
    assert repo.git("rev-parse", "HEAD") == head


def test_nothing_left_to_commit_still_pushes(repo: Repo, run_script: RunScript) -> None:
    repo.commit("a.txt")

    assert run_script("git-commit", message="Again", paths='["a.txt"]', push="true") == 0
    assert repo.git("ls-remote", "origin", "main").split()[0] == repo.git("rev-parse", "HEAD").strip()


def test_a_named_directory_commits_its_files_and_deletions(repo: Repo, run_script: RunScript) -> None:
    (repo.root / "dir").mkdir()
    repo.commit("dir/gone.txt")
    (repo.root / "dir" / "gone.txt").unlink()
    repo.write("dir/new.txt")
    repo.write("outside.txt")

    assert run_script("git-commit", message="Dir", paths='["dir"]') == 0

    assert repo.git("show", "--no-renames", "--name-status", "--format=", "HEAD").splitlines() == ["D\tdir/gone.txt", "A\tdir/new.txt"]
    assert repo.git("status", "--porcelain") == "?? outside.txt\n"


def test_a_link_inside_a_named_directory_is_refused_and_nothing_is_committed(repo: Repo, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    make_link(repo, "dir/bad", "/etc/passwd")
    repo.write("dir/ok.txt")
    head = repo.git("rev-parse", "HEAD")

    assert run_script("git-commit", message="Dir", paths='["dir"]') == 1

    assert "  dir/bad -> /etc/passwd" in capsys.readouterr().err
    assert repo.git("rev-parse", "HEAD") == head
    assert repo.git("diff", "--cached", "--name-only") == ""


def test_a_path_that_does_not_exist_fails(repo: Repo, run_script: RunScript) -> None:
    head = repo.git("rev-parse", "HEAD")

    assert run_script("git-commit", message="Nope", paths='["missing.txt"]') != 0
    assert repo.git("rev-parse", "HEAD") == head


def test_paths_commit_on_a_branch_with_no_commits_yet(repo: Repo, run_script: RunScript) -> None:
    repo.git("update-ref", "-d", "refs/heads/main")
    repo.write("a.txt")

    assert run_script("git-commit", message="First", paths='["a.txt"]') == 0
    assert repo.git("rev-list", "--count", "HEAD").strip() == "1"


def test_the_trailer_joins_a_trailer_block_already_there(repo: Repo, run_script: RunScript) -> None:
    repo.write("a.txt")

    assert run_script("git-commit", message="Subject\n\nBody\n\nSigned-off-by: Someone <s@example.com>", paths='["a.txt"]') == 0
    assert repo.head_message().rstrip().splitlines()[-2:] == ["Signed-off-by: Someone <s@example.com>", TRAILER]


def test_all_waits_for_a_lock_and_fails_when_it_stays(repo: Repo, run_script: RunScript, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(_git, "LOCK_WAIT", 0.3)
    repo.write("a.txt")
    (repo.root / ".git" / "index.lock").write_text("", encoding="utf-8")

    assert run_script("git-commit", message="x", all="true") == 1


def test_a_missing_path_with_all_fails(repo: Repo, run_script: RunScript) -> None:
    assert run_script("git-commit", message="x", all="true", paths='["missing.txt"]') != 0


def test_the_private_index_is_in_the_git_admin_dir_not_tmpdir(repo: Repo, run_script: RunScript, monkeypatch: pytest.MonkeyPatch, tmp_path) -> None:
    monkeypatch.setenv("TMPDIR", str(tmp_path / "tmpdir"))
    repo.write("mine.txt")
    seen: list[str] = []
    real = _git.private_index

    def watching(path):
        seen.append(str(path))
        return real(path)

    monkeypatch.setattr(_git, "private_index", watching)

    assert run_script("git-commit", message="Mine", paths='["mine.txt"]') == 0

    assert len(seen) == 1
    assert (repo.root / ".git").resolve() in Path(seen[0]).resolve().parents
    assert not list((repo.root / ".git").glob("mica-index-*"))


def test_a_permanent_ref_error_fails_at_once(repo: Repo, run_script: RunScript, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    repo.write("mine.txt")
    real = _git.git_result

    def refusing(*args: str) -> tuple[bool, str]:
        return (False, "error: permission denied") if args[:1] == ("update-ref",) else real(*args)

    monkeypatch.setattr(_git, "git_result", refusing)
    started = time.monotonic()

    assert run_script("git-commit", message="Mine", paths='["mine.txt"]') == 1

    assert time.monotonic() - started < 5
    assert "permission denied" in capsys.readouterr().err
