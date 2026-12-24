"""
Tests for 012720: an item reaches install only once its code is merged and its release published.
"""

import sys
from pathlib import Path

import pytest


sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent / "release" / "user" / "local-reported-scripts"))

import _queues as queues       # noqa: E402
import _queue_check as queue_check  # noqa: E402
import test_queue_check  # noqa: E402
from test_queue_check import check, commit, repo  # noqa: E402,F401
from test_queues import load, paths, real, run, switch, tags_of, write_item  # noqa: E402,F401

ID = "000020"


def git(repo: Path, *args: str) -> str:
    # 180426: repo logs are memoised per process, so a tag made mid-test needs a fresh read
    queue_check.repos_under.cache_clear()
    result = test_queue_check.git(repo, *args)
    queue_check.repos_under.cache_clear()
    return result


@pytest.fixture(autouse=True)
def repos_folder(paths: queues.Paths, repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(queues, "REPOS", repo.parent)


def item(paths: queues.Paths, tags: str = "imp, miha, publish-done") -> None:
    write_item(paths.backlog, f"20261203{ID}", "Gated", tags)


def published(paths: queues.Paths, time: str = "2099-01-01T00:00:00+00:00") -> None:
    queues.Moves(paths.moves).append(queues.Move(time, f"20261203{ID}", "publish-doing", "publish-done", "x", queues.BY_STAGE_MOVE))


def test_a_branch_commit_not_in_main_refuses_install(paths: queues.Paths, repo: Path) -> None:
    item(paths)
    published(paths)
    git(repo, "switch", "-c", "feat/x")
    commit(repo, f"{ID}: the change")
    git(repo, "switch", "main")
    with pytest.raises(queues.Refused, match="not merged: miha branch feat/x holds `000020: the change`"):
        load(paths).move(ID, "install-todo")
    assert "publish-done" in tags_of(paths, ID)


def test_a_branch_whose_patch_is_in_main_does_not_refuse(paths: queues.Paths, repo: Path) -> None:
    item(paths)
    published(paths)
    git(repo, "switch", "-c", "feat/x")
    commit(repo, f"{ID}: the change")
    git(repo, "switch", "main")
    git(repo, "cherry-pick", "feat/x")
    git(repo, "tag", "v2")
    assert "install-todo" in load(paths).move(ID, "install-todo")


def test_a_commit_in_main_with_no_tag_refuses_and_a_tag_lets_it_through(paths: queues.Paths, repo: Path) -> None:
    item(paths)
    published(paths)
    commit(repo, f"fix (miha-1) {ID} in main")
    with pytest.raises(queues.Refused, match="not released"):
        load(paths).move(ID, "install-doing")
    git(repo, "tag", "v2")
    assert "install-doing" in load(paths)._move(ID, "install-doing", queues.BY_BATCH)


def test_an_id_in_another_items_commit_subject_counts(paths: queues.Paths, repo: Path) -> None:
    item(paths)
    published(paths)
    commit(repo, f"112327: builds on {ID}")
    with pytest.raises(queues.Refused, match="not released"):
        load(paths).move(ID, "install-todo")


def test_code_with_no_publish_pass_after_the_last_send_back_refuses(paths: queues.Paths) -> None:
    item(paths)
    with pytest.raises(queues.Refused, match="not published"):
        load(paths).move(ID, "install-todo")
    published(paths, "2000-01-01T00:00:00+00:00")
    queues.Moves(paths.moves).append(queues.Move("2001-01-01T00:00:00+00:00", f"20261203{ID}", "review-code-doing", "code-todo", "x", queues.BY_STAGE_MOVE))
    with pytest.raises(queues.Refused, match="not published"):
        load(paths).move(ID, "install-todo")
    published(paths)
    assert "install-todo" in load(paths).move(ID, "install-todo")


def test_an_arch_only_item_needs_no_publish_pass(paths: queues.Paths) -> None:
    item(paths, "imp, arch, publish-done")
    assert "install-todo" in load(paths).move(ID, "install-todo")


def test_force_needs_a_note_and_is_logged_under_its_own_name(paths: queues.Paths) -> None:
    item(paths)
    with pytest.raises(queues.QueueError, match="--force needs a --note"):
        load(paths).move(ID, "install-todo", "", True)
    assert "install-todo" in load(paths).move(ID, "install-todo", "release is out", True)
    assert [move.by for move in queues.Moves(paths.moves).read() if move.target == "install-todo"] == ["force"]


def test_advance_and_the_sweep_skip_a_refused_item_and_check_says_why(paths: queues.Paths, real: None) -> None:
    item(paths)
    write_item(paths.backlog, "20261203000021", "Fine", "imp, arch, publish-done")
    switch(paths, "publish", word="advance")
    assert run(paths, "sweep") == 0
    assert "publish-done" in tags_of(paths, ID) and "install-todo" in tags_of(paths, "000021")
    assert any("install waits: not published" in line for line in check(paths) if line.startswith(ID))


def test_starting_install_checks_the_gate_again(paths: queues.Paths, repo: Path) -> None:
    item(paths, "imp, miha, install-todo")
    published(paths)
    commit(repo, f"{ID}: a late fix")
    with pytest.raises(queues.Refused, match="not released"):
        load(paths).move(ID, "install-doing")
    git(repo, "tag", "v2")
    assert "install-doing" in load(paths)._move(ID, "install-doing", queues.BY_BATCH)


def test_the_sweep_names_an_item_it_leaves_when_publish_is_off(paths: queues.Paths, repo: Path, real: None) -> None:
    item(paths, "imp, miha, publish-todo")
    commit(repo, f"{ID}: in main")
    assert run(paths, "active", "publish", "off") == 0
    assert "publish-todo" in tags_of(paths, ID)
    assert "000020: stays: not released" in load(paths).pass_over_off()


def test_an_advance_past_an_off_install_is_gated_too(paths: queues.Paths, real: None) -> None:
    item(paths)
    assert run(paths, "active", "install", "off") == 0
    switch(paths, "publish", word="advance")
    assert run(paths, "sweep") == 0
    assert "publish-done" in tags_of(paths, ID)


def test_a_hand_move_past_install_is_refused_but_install_doing_to_done_is_not(paths: queues.Paths) -> None:
    item(paths, "imp, miha, publish-todo")
    for target in ("install-done", "switch-over-todo"):
        with pytest.raises(queues.Refused, match="not published"):
            load(paths).move(ID, target)
    write_item(paths.backlog, "20261203000022", "Installing", "imp, miha, install-doing")
    assert "install-done" in load(paths).move("000022", "install-done")


def test_with_publish_off_the_pass_is_waived_but_an_untagged_commit_still_refuses(paths: queues.Paths, repo: Path, real: None) -> None:
    item(paths, "imp, miha, build-release-done")
    assert run(paths, "active", "publish", "off") == 0
    commit(repo, f"{ID}: in main")
    with pytest.raises(queues.Refused, match="not released"):
        load(paths).move(ID, "install-todo")
    git(repo, "tag", "v2")
    assert "install-todo" in load(paths).move(ID, "install-todo")


def test_a_branch_commit_older_than_the_last_send_back_is_ignored(paths: queues.Paths, repo: Path) -> None:
    item(paths)
    git(repo, "switch", "-c", "feat/x")
    commit(repo, f"{ID}: the sent back work")
    git(repo, "switch", "main")
    queues.Moves(paths.moves).append(queues.Move("2098-01-01T00:00:00+00:00", f"20261203{ID}", "review-code-doing", "code-todo", "x", queues.BY_STAGE_MOVE))
    published(paths)
    assert "install-todo" in load(paths).move(ID, "install-todo")


def test_a_docs_only_commit_passes(paths: queues.Paths, repo: Path) -> None:
    item(paths)
    published(paths)
    commit(repo, f"{ID}: notes", "docs/notes.md")
    assert "install-todo" in load(paths).move(ID, "install-todo")


def second(paths: queues.Paths, tags: str = "imp, miha, publish-done") -> None:
    write_item(paths.backlog, "20261203000021", "Gated too", tags)
    queues.Moves(paths.moves).append(queues.Move("2099-01-01T00:00:00+00:00", "20261203000021", "publish-doing", "publish-done", "x", queues.BY_STAGE_MOVE))


def test_two_published_items_advance_start_and_pass_install_together(paths: queues.Paths, real: None) -> None:
    item(paths)
    second(paths)
    published(paths)
    switch(paths, "publish", word="advance")
    assert run(paths, "sweep") == 0
    assert all("install-todo" in tags_of(paths, ident) for ident in (ID, "000021"))
    out = load(paths).batch("install", "start").splitlines()
    assert sorted(line.split(":")[0] for line in out) == [ID, "000021"]
    load(paths).batch("install", "pass")
    assert all("install-done" in tags_of(paths, ident) or "switch-over-todo" in tags_of(paths, ident) for ident in (ID, "000021"))


def test_a_forced_pass_owes_coord_release_one_notice_with_the_reason(paths: queues.Paths, real: None) -> None:
    item(paths)
    notices = queues.Notices(paths.out / "notices.jsonl")
    load(paths)._owe()
    owed = notices.owed()
    assert [(each.item, each.at, each.to) for each in owed] == [(f"20261203{ID}", "publish-done", "arch/coord-release")]
    load(paths)._owe()
    assert len(notices.owed()) == 1
    subject, ask = load(paths)._wording("publish", "done", "arch/coord-release", load(paths)._find(ID))
    assert subject == "publish-done: install gate holds it" and "not published" in ask and "stage-move" in ask


def test_batch_install_start_leaves_a_refused_item_and_names_why(paths: queues.Paths, real: None) -> None:
    item(paths)
    published(paths)
    write_item(paths.backlog, "20261203000021", "Forced", "imp, miha, install-todo")
    load(paths).move(ID, "install-todo")
    out = load(paths).batch("install", "start")
    assert "000021 stays in install-todo: " in out and "not published" in out
    assert "install-doing" in tags_of(paths, ID) and "install-todo" in tags_of(paths, "000021")


def test_batch_install_start_with_only_refused_items_says_nothing_to_start(paths: queues.Paths, real: None) -> None:
    write_item(paths.backlog, "20261203000021", "Forced", "imp, miha, install-todo")
    assert load(paths).batch("install", "start").startswith("nothing to start\n000021 stays in install-todo")


def test_a_missing_install_section_reads_as_none_with_batch_on(paths: queues.Paths) -> None:
    control = load(paths).controls.queues["install"]
    assert control.batch and control.notify and control.advance
    assert queues.SECTION_DEFAULTS["install"]["open-for"] == "none"


def test_the_advice_for_a_missing_install_section_says_open_for_none(paths: queues.Paths) -> None:
    import _queue_check as queue_check
    paths.controls.write_text('[regression]\nopen-for = "ubermax"\nbatch = true\n', encoding="utf-8")
    [line] = [each for each in queue_check.Check(load(paths), [])._section_lines() if "[install]" in each]
    assert line.startswith("queues.toml has no [install] section: it reads as open") and 'open-for = "none", batch = true' in line and "closed" not in line


def test_a_hand_start_at_install_says_it_moves_as_one_run(paths: queues.Paths, real: None) -> None:
    item(paths, "imp, miha, install-todo")
    published(paths)
    with pytest.raises(queues.QueueError, match="install moves as one run"):
        load(paths).start(ID)


def test_a_batch_stage_notice_says_to_run_the_batch(paths: queues.Paths) -> None:
    for stage in ("install", "regression"):
        _, ask = load(paths)._wording(stage, "todo", "arch/coord-release", None)  # type: ignore[arg-type]
        assert ask == f"run `queues.py batch {stage} start`"


def test_a_failed_install_goes_back_and_the_pass_moves_only_the_rest(paths: queues.Paths, real: None) -> None:
    item(paths, "imp, miha, install-doing")
    write_item(paths.backlog, "20261203000021", "Fails", "imp, miha, install-doing")
    assert "install-todo" in load(paths).move("000021", "install-todo", "failed install", force=True)
    load(paths).batch("install", "pass")
    assert "install-todo" in tags_of(paths, "000021") and "install-doing" not in tags_of(paths, ID)


def test_batch_install_start_holds_an_item_whose_branch_is_unmerged_and_moves_the_rest_160846(paths: queues.Paths, repo: Path, real: None) -> None:
    item(paths)
    published(paths)
    load(paths).move(ID, "install-todo")
    write_item(paths.backlog, "20261203000021", "Unmerged", "imp, arch, install-todo")
    git(repo, "switch", "-c", "fix/000021-x")
    commit(repo, "Work (000021)", "x.rs")
    git(repo, "switch", "main")
    out = load(paths).batch("install", "start")
    assert "000021 stays in install-todo: not merged" in out
    assert "install-doing" in tags_of(paths, ID) and "install-todo" in tags_of(paths, "000021")
