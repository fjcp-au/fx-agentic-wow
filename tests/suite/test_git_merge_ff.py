import json
from pathlib import Path

import pytest

from conftest import Repo, RunScript


def test_merge_fast_forwards_to_the_branch(repo: Repo, run_script: RunScript) -> None:
    repo.git("switch", "--quiet", "--create", "feature")
    repo.commit("feature.txt")
    tip = repo.git("rev-parse", "HEAD")
    repo.git("switch", "--quiet", "main")

    assert run_script("git-merge-ff", branch="feature") == 0
    assert repo.git("rev-parse", "HEAD") == tip
    assert repo.git("branch", "--show-current").strip() == "main"
    assert repo.git("rev-list", "--merges", "HEAD") == ""


def test_merge_of_a_branch_already_contained_is_a_no_op(repo: Repo, run_script: RunScript) -> None:
    repo.git("branch", "feature")
    head = repo.git("rev-parse", "HEAD")

    assert run_script("git-merge-ff", branch="feature") == 0
    assert repo.git("rev-parse", "HEAD") == head


def test_merge_refuses_a_diverged_history(repo: Repo, run_script: RunScript) -> None:
    repo.git("switch", "--quiet", "--create", "feature")
    repo.commit("feature.txt")
    repo.git("switch", "--quiet", "main")
    repo.commit("main.txt")
    head = repo.git("rev-parse", "HEAD")

    assert run_script("git-merge-ff", branch="feature") == 1
    assert repo.git("rev-parse", "HEAD") == head
    assert repo.git("status", "--porcelain") == ""


@pytest.mark.parametrize("staged", [False, True])
def test_merge_refuses_a_dirty_file_the_branch_changes(repo: Repo, run_script: RunScript, capsys: pytest.CaptureFixture[str], staged: bool) -> None:
    repo.git("switch", "--quiet", "--create", "feature")
    repo.commit("README.md", "branch\n")
    repo.git("switch", "--quiet", "main")
    repo.write("README.md", "dirty\n")
    if staged:
        repo.git("add", "README.md")
    head = repo.git("rev-parse", "HEAD")

    assert run_script("git-merge-ff", branch="feature") == 1
    assert repo.git("rev-parse", "HEAD") == head
    assert (repo.root / "README.md").read_text(encoding="utf-8") == "dirty\n"
    assert "README.md" in capsys.readouterr().err


@pytest.mark.parametrize("staged", [False, True])
def test_merge_allows_a_dirty_file_the_branch_does_not_change(repo: Repo, run_script: RunScript, staged: bool) -> None:
    repo.commit("board.txt", "one\n")
    repo.git("switch", "--quiet", "--create", "feature")
    repo.commit("feature.txt")
    tip = repo.git("rev-parse", "HEAD")
    repo.git("switch", "--quiet", "main")
    repo.write("board.txt", "dirty\n")
    if staged:
        repo.git("add", "board.txt")

    assert run_script("git-merge-ff", branch="feature") == 0
    assert repo.git("rev-parse", "HEAD") == tip
    assert (repo.root / "board.txt").read_text(encoding="utf-8") == "dirty\n"


def test_merge_refuses_a_dirty_file_the_branch_renames(repo: Repo, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    repo.commit("old.txt", "one\n")
    repo.git("switch", "--quiet", "--create", "feature")
    repo.git("mv", "old.txt", "new.txt")
    repo.git("commit", "--quiet", "--message", "rename")
    repo.git("switch", "--quiet", "main")
    repo.write("old.txt", "dirty\n")

    assert run_script("git-merge-ff", branch="feature") == 1
    assert "old.txt" in capsys.readouterr().err


def test_merge_refuses_a_detached_head(repo: Repo, run_script: RunScript) -> None:
    repo.git("branch", "feature")
    repo.git("switch", "--quiet", "--detach")

    assert run_script("git-merge-ff", branch="feature") == 1


def test_merge_refuses_a_missing_branch(repo: Repo, clone: Repo, run_script: RunScript) -> None:
    clone.git("push", "--quiet", "origin", "main:remote-only")
    repo.git("fetch", "--quiet", "origin")

    assert run_script("git-merge-ff", branch="remote-only") == 1


@pytest.mark.parametrize("branch", ["-x", "HEAD", "a..b", "origin/main@{1}"])
def test_merge_refuses_an_invalid_branch_name(repo: Repo, run_script: RunScript, branch: str) -> None:
    head = repo.git("rev-parse", "HEAD")

    assert run_script("git-merge-ff", branch=branch) != 0
    assert repo.git("rev-parse", "HEAD") == head


def backlog(repo: Repo, ident: str, tags: str, stamp: str = "20261213") -> Path:
    folder = repo.root.parent / "fx-agents-arch" / "docs" / "product-backlog"
    folder.mkdir(parents=True, exist_ok=True)
    (repo.root.parent / ".macrospace").mkdir(exist_ok=True)
    (repo.root.parent / ".macrospace" / "config.toml").write_text('[queues]\nhome = "fx-agents-arch"\n', encoding="utf-8")
    (path := folder / f"{stamp}{ident}-an-item.md").write_text(f"---\nstatus: doing\ntags: [{tags}]\n---\n\n# An item\n", encoding="utf-8")
    return path


def feature(repo: Repo, name: str) -> str:
    repo.git("switch", "--quiet", "--create", name)
    repo.commit("feature.txt")
    tip = repo.git("rev-parse", "HEAD").strip()
    repo.git("switch", "--quiet", "main")
    return tip


@pytest.mark.parametrize("tags", ["imp, misk, review-test-done", "imp, misk, human-review-todo", "imp, misk, regression-todo", "imp, misk, build-release-todo", "imp, install-doing", "enh, switch-over-done"])
def test_merge_lands_a_branch_whose_item_has_passed_review_test(repo: Repo, run_script: RunScript, tags: str) -> None:
    backlog(repo, "125841", tags)
    tip = feature(repo, "imp/125841-merge-check")

    assert run_script("git-merge-ff", branch="imp/125841-merge-check") == 0
    assert repo.git("rev-parse", "HEAD").strip() == tip


@pytest.mark.parametrize("tags", ["imp, misk, review-test-doing", "imp, code-doing", "imp, misk, publish-xx", "imp, misk", "imp, misk, review-arch-doing"])
def test_merge_refuses_a_branch_whose_item_has_not_passed_review_test(repo: Repo, run_script: RunScript, tags: str) -> None:
    backlog(repo, "125841", tags)
    feature(repo, "imp/125841-merge-check")
    head = repo.git("rev-parse", "HEAD")

    assert run_script("git-merge-ff", branch="imp/125841-merge-check") == 1
    assert repo.git("rev-parse", "HEAD") == head


def test_merge_refuses_an_item_with_no_tags_line(repo: Repo, run_script: RunScript) -> None:
    backlog(repo, "125841", "review-test-done").write_text("# no front matter\n", encoding="utf-8")
    feature(repo, "imp/125841-merge-check")

    assert run_script("git-merge-ff", branch="imp/125841-merge-check") == 1


def test_merge_refuses_a_branch_that_names_no_item(repo: Repo, run_script: RunScript) -> None:
    backlog(repo, "125841", "review-test-done")
    feature(repo, "feature")
    head = repo.git("rev-parse", "HEAD")

    assert run_script("git-merge-ff", branch="feature") == 1
    assert repo.git("rev-parse", "HEAD") == head


def test_merge_takes_the_item_from_the_argument(repo: Repo, run_script: RunScript) -> None:
    backlog(repo, "125841", "review-test-done")
    tip = feature(repo, "feature")

    assert run_script("git-merge-ff", branch="feature", item="125841") == 0
    assert repo.git("rev-parse", "HEAD").strip() == tip


@pytest.mark.parametrize("item", ["12584", "1258411", "abcdef", "999999"])
def test_merge_refuses_an_item_that_is_not_one_backlog_item(repo: Repo, run_script: RunScript, item: str) -> None:
    backlog(repo, "125841", "review-test-done")
    feature(repo, "feature")

    assert run_script("git-merge-ff", branch="feature", item=item) == 1


def test_merge_refuses_two_items_with_one_id(repo: Repo, run_script: RunScript) -> None:
    backlog(repo, "125841", "review-test-done")
    backlog(repo, "125841", "review-test-done", stamp="20261201")
    feature(repo, "imp/125841-x")

    assert run_script("git-merge-ff", branch="imp/125841-x") == 1


def test_merge_lists_two_matches_and_takes_the_long_id(repo: Repo, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    backlog(repo, "125841", "review-test-done")
    backlog(repo, "125841", "code-doing", stamp="20261201")
    tip = feature(repo, "imp/125841-x")

    assert run_script("git-merge-ff", branch="imp/125841-x") == 1
    err = capsys.readouterr().err
    assert "2 backlog items match 125841" in err and "20261201125841-an-item.md" in err and "20261213125841-an-item.md" in err and "item" in err

    assert run_script("git-merge-ff", branch="imp/125841-x", item="20261213125841") == 0
    assert repo.git("rev-parse", "HEAD").strip() == tip


def test_a_refusal_says_the_item_file_and_what_to_do(repo: Repo, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    backlog(repo, "125841", "code-doing")
    feature(repo, "imp/125841-x")

    assert run_script("git-merge-ff", branch="imp/125841-x") == 1
    err = capsys.readouterr().err
    assert "20261213125841-an-item.md" in err and "code-doing" in err and "review test" in err


def test_every_merge_and_refusal_is_logged_with_branch_item_and_stage(repo: Repo, run_script: RunScript) -> None:
    path = backlog(repo, "125841", "code-doing")
    feature(repo, "imp/125841-x")

    assert run_script("git-merge-ff", branch="imp/125841-x") == 1
    path.write_text("---\ntags: [review-test-done]\n---\n", encoding="utf-8")
    assert run_script("git-merge-ff", branch="imp/125841-x") == 0

    lines = [json.loads(line) for line in (repo.root / ".git" / "merge-ff.jsonl").read_text(encoding="utf-8").splitlines()]
    assert [(line["branch"], line["item"], line["stage"], line["outcome"]) for line in lines] == [
        ("imp/125841-x", "125841", "code-doing", "refused"),
        ("imp/125841-x", "125841", "review-test-done", "merged"),
    ]
    assert all("at" in line for line in lines)


def test_merge_refuses_an_item_that_disagrees_with_the_branch_id(repo: Repo, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    backlog(repo, "000001", "review-test-done", stamp="20261201")
    backlog(repo, "125841", "code-doing")
    feature(repo, "imp/125841-x")
    head = repo.git("rev-parse", "HEAD")

    assert run_script("git-merge-ff", branch="imp/125841-x", item="000001") == 1
    assert "must agree" in capsys.readouterr().err
    assert repo.git("rev-parse", "HEAD") == head


def test_merge_takes_a_branch_named_with_the_14_digit_id(repo: Repo, run_script: RunScript) -> None:
    backlog(repo, "125841", "review-test-done")
    backlog(repo, "125841", "code-doing", stamp="20261201")
    feature(repo, "imp/20261213125841-x")

    assert run_script("git-merge-ff", branch="imp/20261213125841-x") == 0
    assert run_script("git-merge-ff", branch="imp/20261213125841-x", item="125841") == 0


def test_the_id_must_sit_at_the_start_of_the_file_name_stamp(repo: Repo, run_script: RunScript) -> None:
    folder = backlog(repo, "000002", "review-test-done").parent
    (folder / "20261213000003-sidebar-125841-tests.md").write_text("---\ntags: [review-test-done]\n---\n", encoding="utf-8")
    feature(repo, "imp/125841-x")

    assert run_script("git-merge-ff", branch="imp/125841-x") == 1


def test_the_log_holds_the_old_head_and_the_new_tip(repo: Repo, run_script: RunScript) -> None:
    backlog(repo, "125841", "review-test-done")
    tip = feature(repo, "imp/125841-x")
    old = repo.git("rev-parse", "HEAD").strip()

    assert run_script("git-merge-ff", branch="imp/125841-x") == 0

    line = json.loads((repo.root / ".git" / "merge-ff.jsonl").read_text(encoding="utf-8").splitlines()[-1])
    assert (line["from"], line["to"]) == (old, tip)


def test_the_stage_check_needs_queues_home_and_reads_the_local_file_first(tmp_path: Path) -> None:
    import _stage_gate

    (config := tmp_path / ".macrospace").mkdir()
    with pytest.raises(SystemExit, match=r"\[queues\] home is not set"):
        _stage_gate.queues_home(tmp_path)

    (config / "config.toml").write_text('[queues]\nhome = "fx-agents-arch"\n', encoding="utf-8")
    assert _stage_gate.queues_home(tmp_path) == tmp_path / "fx-agents-arch"

    (config / "config.local.toml").write_text('[queues]\nhome = "fx-agentic-wow"\n', encoding="utf-8")
    assert _stage_gate.queues_home(tmp_path) == tmp_path / "fx-agentic-wow"

    (config / "config.local.toml").write_text("[queues\n", encoding="utf-8")
    with pytest.raises(SystemExit, match="cannot read"):
        _stage_gate.queues_home(tmp_path)


def test_merge_notes_a_repo_with_no_macrospace_and_lands_the_branch(repo: Repo, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    tip = feature(repo, "imp/125841-no-macro")

    assert run_script("git-merge-ff", branch="imp/125841-no-macro") == 0
    assert repo.git("rev-parse", "HEAD").strip() == tip
    assert "no macrospace around this repo" in capsys.readouterr().out
