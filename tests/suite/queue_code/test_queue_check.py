"""
Tests for queue_check.py.
"""

import fcntl
import json
import os
import shutil
import subprocess
import sys
from collections.abc import Iterator
from contextlib  import contextmanager
from datetime import datetime, timedelta
from pathlib  import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent / "release" / "user" / "local-reported-scripts"))

import _queue_check as queue_check  # noqa: E402
import _queues as queues       # noqa: E402
from test_queues import FIXTURE_CONTROLS, fresh_repos, load, mail, paths, real, run, tags_of, write_item  # noqa: E402,F401


def controls_without(*names: str) -> str:
    # 112945: the stall settings are required, so a test's controls start from the full fixture and drop only the sections it is about
    text = FIXTURE_CONTROLS
    for name in names:
        start = text.index(f"[{name}]\n")
        text  = text[:start] + text[text.index("\n\n", start) + 2:]
    return text


def git(repo: Path, *args: str) -> None:
    env = {**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}
    subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, env=env)


def commit(repo: Path, subject: str, name: str = "src.rs") -> None:
    (repo / name).parent.mkdir(parents=True, exist_ok=True)
    (repo / name).write_text(subject, encoding="utf-8")
    git(repo, "add", ".")
    git(repo, "commit", "-m", subject)


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    folder = tmp_path / "ms" / "miha"
    folder.mkdir(parents=True)
    git(folder, "init", "-b", "main")
    commit(folder, "start")
    git(folder, "tag", "v1")
    return folder


def check(paths: queues.Paths, *repos: Path, ahead: timedelta = timedelta(0), held: bool = False) -> list[str]:
    paths.out.mkdir(exist_ok=True)
    (paths.out / "backlog-board.html").write_text("x", encoding="utf-8")
    lines = queue_check.Check(load(paths), [queue_check.Repo(path) for path in repos], datetime.now().astimezone() + ahead).lines()
    return [line for line in lines if held or not any(breach in line for breach in (queues.HELD_TODO, queues.HELD_DOING))]


def test_a_commit_on_a_branch_not_in_main_means_code_doing(paths: queues.Paths, repo: Path) -> None:
    git(repo, "switch", "-c", "feat/x")
    commit(repo, "Add the thing (000002)")
    git(repo, "switch", "main")
    [line] = check(paths, repo)
    assert line.startswith("000002 ") and "code-todo" in line and "queues.py move 000002 code-doing" in line


def test_a_commit_in_main_not_tagged_means_build_done(paths: queues.Paths, repo: Path) -> None:
    commit(repo, "Fix it (miha-13, 000002)")
    [line] = check(paths, repo)
    assert "queues.py move 000002 build-test-done" in line


def test_a_commit_in_a_release_tag_means_test_done(paths: queues.Paths, repo: Path) -> None:
    commit(repo, "Fix it (000002)")
    git(repo, "tag", "v2")
    [line] = check(paths, repo)
    assert "queues.py move 000002 test-done" in line


def test_an_item_already_at_or_past_the_stage_is_not_listed(paths: queues.Paths, repo: Path) -> None:
    git(repo, "switch", "-c", "feat/x")
    commit(repo, "Add (000001)")
    git(repo, "switch", "main")
    assert check(paths, repo) == []


def test_docs_only_commits_and_unbracketed_ids_are_ignored(paths: queues.Paths, repo: Path) -> None:
    commit(repo, "Docs (000002)", "docs/a.md")
    commit(repo, "Change 000002 in prose", "b.rs")
    commit(repo, "Notes (000002)", "README.md")
    assert check(paths, repo) == []


def test_the_least_advanced_git_fact_wins(paths: queues.Paths, repo: Path) -> None:
    commit(repo, "Old (000002)")
    git(repo, "tag", "v2")
    git(repo, "switch", "-c", "feat/x")
    commit(repo, "More (000002)", "more.rs")
    git(repo, "switch", "main")
    [line] = check(paths, repo)
    assert "queues.py move 000002 code-doing" in line and "test-done" not in line


def test_held_items_get_no_git_facts(paths: queues.Paths, repo: Path) -> None:
    commit(repo, "Work (000004) (000005)")
    [doing] = check(paths, repo, held=True)
    assert doing.startswith("000005") and "held in a doing (waiting on the human)" in doing and "commit" not in doing


def test_a_build_claim_means_code_doing(paths: queues.Paths) -> None:
    paths.builds.write_text('{"claims": [{"item": "000002", "state": "running"}]}', encoding="utf-8")
    [line] = check(paths)
    assert "a build claim names it" in line and "move 000002 code-doing" in line


def test_a_waiting_claim_at_code_doing_should_move_to_code_done(paths: queues.Paths) -> None:
    write_item(paths.backlog, "20261203000031", "Coding", "imp, code-doing")
    paths.builds.write_text('{"claims": [{"item": "000031", "state": "waiting"}]}', encoding="utf-8")
    [line] = [each for each in check(paths) if each.startswith("000031")]
    assert "a build claim waits" in line and "move 000031 code-done" in line


def test_a_held_claim_at_code_doing_is_not_flagged(paths: queues.Paths) -> None:
    write_item(paths.backlog, "20261203000032", "Coding", "imp, code-doing")
    paths.builds.write_text('{"claims": [{"item": "000032", "state": "waiting"}, {"item": "000032", "state": "held"}]}', encoding="utf-8")
    assert not [each for each in check(paths) if each.startswith("000032") and "a build claim waits" in each]


def test_a_waiting_claim_at_code_done_is_not_flagged(paths: queues.Paths) -> None:
    write_item(paths.backlog, "20261203000033", "Coded", "imp, code-done")
    paths.builds.write_text('{"claims": [{"item": "000033", "state": "waiting"}]}', encoding="utf-8")
    assert not [each for each in check(paths) if each.startswith("000033") and "a build claim waits" in each]


def test_a_done_item_that_is_not_waiting_on_felix_should_move_to_the_next_stage(paths: queues.Paths) -> None:
    write_item(paths.backlog, "20261203000011", "Finished", "imp, design-done")
    write_item(paths.backlog, "20261203000012", "Flagged", "imp, design-done, needs-human")
    write_item(paths.backlog, "20261203000013", "Last", "imp, switch-over-done")
    [line] = [each for each in check(paths) if each.startswith("000011")]
    assert "design-done" in line and "done, not waiting on the human" in line and "move 000011 review-design-todo" in line
    assert not [each for each in check(paths) if each.startswith(("000012", "000013"))]


def test_a_flagged_item_in_a_to_do_should_move_to_the_done_before_and_a_paused_one_rests(paths: queues.Paths) -> None:
    write_item(paths.backlog, "20261203000016", "Flagged", "imp, code-todo, needs-human")
    write_item(paths.backlog, "20261203000017", "Paused", "imp, review-design-todo, pause")
    write_item(paths.backlog, "20261203000018", "First", "imp, analyse-todo, needs-human")
    write_item(paths.backlog, "20261203000019", "Held done", "imp, code-done, pause")
    lines = check(paths, held=True)
    [flagged] = [line for line in lines if line.startswith("000016")]
    paused    = [line for line in lines if line.startswith("000017")]
    [first]   = [line for line in lines if line.startswith("000018")]
    assert "code-todo; held in a to do (waiting on the human)" in flagged and "move 000016 review-design-done" in flagged
    assert not paused
    assert "move 000018 review-analysis-done" in first
    assert not [line for line in lines if line.startswith("000019")]


def test_a_held_item_in_a_doing_moves_to_its_own_done_if_waiting_on_felix_or_its_own_to_do_if_paused(paths: queues.Paths) -> None:
    write_item(paths.backlog, "20261203000016", "Flagged", "imp, code-doing, needs-human")
    write_item(paths.backlog, "20261203000017", "Paused", "imp, design-doing, pause")
    lines = check(paths, held=True)
    [flagged] = [line for line in lines if line.startswith("000016")]
    [paused]  = [line for line in lines if line.startswith("000017")]
    assert "code-doing; held in a doing (waiting on the human)" in flagged and "move 000016 code-done" in flagged
    assert "(paused)" in paused and "move 000017 design-todo" in paused


def test_a_held_item_below_the_gate_may_wait_in_its_to_do(paths: queues.Paths) -> None:
    write_item(paths.backlog, "20261203000016", "Low", "imp, analyse-todo, needs-human", priority="low")
    write_item(paths.backlog, "20261203000017", "High", "imp, analyse-todo, needs-human")
    run(paths, "entrance", "analyse", "high")
    lines = check(paths, held=True)
    assert not [line for line in lines if line.startswith("000016")]
    assert [line for line in lines if line.startswith("000017")]
    snap = queues.Snapshot.from_queues(load(paths), "now")
    assert snap.items["20261203000016"].reasons == ("waiting on the human", "below the gate")


def test_test_done_goes_to_review_test_and_review_test_done_to_publish(paths: queues.Paths) -> None:
    write_item(paths.backlog, "20261203000014", "Tested", "imp, test-done")
    write_item(paths.backlog, "20261203000015", "Reviewed", "imp, review-test-done")
    lines = check(paths)
    assert any(line.startswith("000014") and "move 000014 review-test-todo" in line for line in lines)
    assert any(line.startswith("000015") and "move 000015 regression-todo" in line for line in lines)


def test_a_doing_item_with_no_activity_is_quiet(paths: queues.Paths) -> None:
    [line] = [each for each in check(paths, ahead=timedelta(hours=5)) if each.startswith("000001")]
    assert "quiet 300 minutes: nobody holds it" in line and "queues.py move" not in line


def test_a_plan_note_newer_than_its_last_move_is_not_listed(paths: queues.Paths) -> None:
    # 093539: "news since its last move" only cleared on a move, so it listed what was fine
    write_item(paths.backlog, "20261203000009", "News", "job, code-todo", plan=("2099-01-01 10:00+11:00: done",))
    queues.Moves(paths.moves).append(queues.Move("2026-12-01T10:00:00+11:00", "20261203000009", "code-todo", "code-todo", "t"))
    assert check(paths) == []


def test_twin_ids_are_skipped_quietly(paths: queues.Paths, repo: Path) -> None:
    write_item(paths.backlog, "20261204000002", "Twin", "job, code-todo")
    commit(repo, "Work (000002)")
    assert [line for line in check(paths, repo) if "shared by" not in line] == []


def test_an_item_below_its_stages_entrance_is_not_listed(paths: queues.Paths, repo: Path) -> None:
    # The human, 17:39: an item below its stage's threshold is waiting on purpose, so a branch it once had is not news
    git(repo, "switch", "-c", "feat/x")
    commit(repo, "Add the thing (000002)")
    git(repo, "switch", "main")
    run(paths, "entrance", "code", "immediate")
    assert check(paths, repo) == []


def send_back(paths: queues.Paths, when: str) -> None:
    queues.Moves(paths.moves).append(queues.Move(when, "20261203000002", "review-code-todo", "code-todo", "t"))


def branch_commit(repo: Path) -> None:
    git(repo, "switch", "-c", "feat/x")
    commit(repo, "Add the thing (000002)")
    git(repo, "switch", "main")


def test_a_branch_commit_older_than_the_items_last_send_back_is_not_listed(paths: queues.Paths, repo: Path) -> None:
    branch_commit(repo)
    send_back(paths, "2099-01-01T10:00:00+08:00")
    assert check(paths, repo) == []


def test_a_branch_commit_newer_than_the_items_last_send_back_is_listed(paths: queues.Paths, repo: Path) -> None:
    branch_commit(repo)
    send_back(paths, "2020-01-01T10:00:00+08:00")
    [line] = [line for line in check(paths, repo) if "idle in" not in line]
    assert "queues.py move 000002 code-doing" in line


def test_a_closed_item_whose_commits_are_not_released_is_listed(paths: queues.Paths, repo: Path) -> None:
    commit(repo, "Work (000007)")
    assert any(line.startswith("000007 ") and "closed, not released" in line for line in check(paths, repo))


def git_calls(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    asked: list[str] = []
    real  = queue_check.Repo.git
    monkeypatch.setattr(queue_check.Repo, "git", lambda self, *args: asked.append(args[0]) or real(self, *args))
    return asked


def test_git_answers_are_kept_until_a_repo_refs_change(paths: queues.Paths, repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    commit(repo, "Fix it (000002)")
    asked = git_calls(monkeypatch)
    first = check(paths, repo)
    assert "log" in asked
    asked.clear()
    assert check(paths, repo) == first and asked == ["for-each-ref"]
    commit(repo, "More (000003)")
    asked.clear()
    assert any(line.startswith("000003 ") for line in check(paths, repo)) and "log" in asked


def test_an_unreadable_git_cache_is_ignored(paths: queues.Paths, repo: Path) -> None:
    commit(repo, "Fix it (000002)")
    paths.out.mkdir(exist_ok=True)
    for text in ("not json", "[]", '{"x": 1}'):
        (paths.out / queue_check.GIT_CACHE).write_text(text, encoding="utf-8")
        assert any("build-test-done" in line for line in check(paths, repo))


def test_a_stale_board_means_the_board_loop_stopped(paths: queues.Paths) -> None:
    assert any(line.startswith("the board loop has stopped") for line in check(paths, ahead=timedelta(minutes=11)))


def test_a_missing_board_is_said(paths: queues.Paths) -> None:
    assert queue_check.Check(load(paths), [], datetime.now().astimezone()).lines()[0].startswith("the board has not been drawn")


def test_repos_under_skips_arch_and_untagged_repos(repo: Path) -> None:
    arch = repo.parent / "arch"
    arch.mkdir()
    git(arch, "init", "-b", "main")
    commit(arch, "x")
    git(arch, "tag", "v1")
    bare = repo.parent / "bare"
    bare.mkdir()
    git(bare, "init", "-b", "main")
    (repo.parent / "plain").mkdir()
    assert [each.path.name for each in queue_check.repos_under(repo.parent, arch)] == ["miha"]


def test_rank_orders_stage_then_state() -> None:
    assert queue_check.rank("code", "done") < queue_check.rank("review-code", "todo") < queue_check.rank("review-code", "done") < queue_check.rank("build-test", "todo") < queue_check.rank("build-test", "done") < queue_check.rank("test", "todo")


@pytest.mark.parametrize("line, expected", [("2026-12-06 10:00+11:00: x", True), ("2026-12-06: x", True), ("2026-12-06 10:00Z: x", True), ("no date", False)])
def test_note_time(line: str, expected: bool) -> None:
    assert (queue_check.note_time(line) is not None) is expected


def test_the_check_command_prints_lines_and_a_footer_follows_other_commands(paths: queues.Paths, repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    commit(repo, "Fix (000002)")
    base = ["--backlog", str(paths.backlog), "--controls", str(paths.controls), "--out", str(paths.out), "--builds", str(paths.builds)]
    assert queues.main([*base, "--repos", str(repo.parent), "check"]) == 0
    assert "move 000002 build-test-done" in capsys.readouterr().out
    paths.out.mkdir(exist_ok=True)
    (paths.out / "check.txt").write_text("a\nb\n", encoding="utf-8")
    queues.main([*base, "needs-human"])
    assert capsys.readouterr().out.rstrip().endswith("2 items look behind: queues.py check")


def test_a_small_item_in_a_stage_it_skips_is_listed_with_where_it_should_be(paths: queues.Paths) -> None:
    write_item(paths.backlog, "20261203000031", "In design", "imp, small, miha, design-todo")
    write_item(paths.backlog, "20261203000032", "In review test", "imp, small, miha, review-test-doing")
    write_item(paths.backlog, "20261203000033", "In code", "imp, small, miha, code-todo")
    write_item(paths.backlog, "20261203000035", "In human review", "imp, small, miha, human-review-todo")
    write_item(paths.backlog, "20261203000034", "Not small", "imp, miha, design-todo")
    lines = check(paths)
    assert any(line.startswith("000031") and "small item in design-todo" in line and "move 000031 code-todo" in line for line in lines)
    assert any(line.startswith("000032") and "small item in review-test-doing" in line and "move 000032 regression-todo" in line for line in lines)
    assert any(line.startswith("000035") and "small item in human-review-todo" in line and "move 000035 regression-todo" in line for line in lines)
    assert not [line for line in lines if line.startswith(("000033", "000034"))]


def test_a_small_item_with_two_repos_or_a_parent_should_go_back_to_full(paths: queues.Paths) -> None:
    write_item(paths.backlog, "20261203000035", "Two repos", "imp, small, miha, macs, code-todo")
    write_item(paths.backlog, "20261203000036", "A child", "imp, small, miha, parent-20261203000001, code-todo")
    write_item(paths.backlog, "20261203000037", "Every repo", "imp, small, all, code-todo")
    lines = check(paths)
    for number in ("000035", "000036", "000037"):
        assert any(line.startswith(number) and "small item" in line and f"queues.py size {number} full" in line for line in lines)


def test_a_small_item_at_test_done_goes_to_publish_not_review_test(paths: queues.Paths) -> None:
    write_item(paths.backlog, "20261203000038", "Small tested", "imp, small, miha, test-done")
    write_item(paths.backlog, "20261203000039", "Full tested", "imp, miha, test-done")
    lines = check(paths)
    assert any(line.startswith("000038") and "move 000038 regression-todo" in line for line in lines)
    assert any(line.startswith("000039") and "move 000039 review-test-todo" in line for line in lines)


def installed_copy(folder: Path, stages: str, queues_line: str) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    arch = Path(queues.__file__).parent
    backlog_text = (arch / "_backlog.py").read_text(encoding="utf-8").replace(queue_check.assignment(arch / "_backlog.py", "QUEUE_STAGES"), stages)
    queues_text  = (arch / "_queues.py").read_text(encoding="utf-8").replace(queue_check.assignment(arch / "_queues.py", "QUEUES"), queues_line)
    (folder / "_backlog.py").write_text(backlog_text, encoding="utf-8")
    (folder / "_queues.py").write_text(queues_text, encoding="utf-8")
    return folder


def drift(paths: queues.Paths, installed: Path | None) -> list[str]:
    paths.out.mkdir(exist_ok=True)
    (paths.out / "backlog-board.html").write_text("x", encoding="utf-8")
    return [line for line in queue_check.Check(load(paths), [], installed=installed).lines() if "installed" in line]


def test_an_installed_copy_with_arch_s_stage_list_is_not_flagged(paths: queues.Paths, tmp_path: Path) -> None:
    arch   = Path(queues.__file__).parent
    stages = queue_check.assignment(arch / "_backlog.py", "QUEUE_STAGES")
    same   = installed_copy(tmp_path / "same", stages, queue_check.assignment(arch / "_queues.py", "QUEUES"))
    assert drift(paths, same) == [] and drift(paths, None) == [] and drift(paths, tmp_path / "absent") == []


def test_an_installed_copy_without_the_build_stage_is_flagged_by_check(paths: queues.Paths, tmp_path: Path) -> None:
    arch  = Path(queues.__file__).parent
    old   = queue_check.assignment(arch / "_backlog.py", "QUEUE_STAGES").replace('"build-test", ', "")
    assert old != queue_check.assignment(arch / "_backlog.py", "QUEUE_STAGES")
    stale = installed_copy(tmp_path / "stale", old, queue_check.assignment(arch / "_queues.py", "QUEUES") + " + ('build-queue',)")
    lines = drift(paths, stale)
    assert len(lines) == 2 and "_backlog.py" in lines[0] and "QUEUE_STAGES" in lines[0] and "_queues.py" in lines[1] and "resync" in lines[1]


def test_queues_py_check_passes_the_installed_folder_to_the_check(paths: queues.Paths, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    arch = Path(queues.__file__).parent
    monkeypatch.setattr(queues, "INSTALLED", installed_copy(tmp_path / "stale", "()", queue_check.assignment(arch / "_queues.py", "QUEUES")))
    paths.out.mkdir(exist_ok=True)
    (tmp_path / "ms").mkdir()
    (paths.out / "backlog-board.html").write_text("x", encoding="utf-8")
    assert run(paths, "--repos", str(tmp_path / "ms"), "check") == 0
    assert "the installed _backlog.py has a different QUEUE_STAGES" in capsys.readouterr().out


def hand_line(paths: queues.Paths, by: str, switched: bool) -> list[str]:
    if switched:
        paths.controls.write_text(FIXTURE_CONTROLS.replace("[code]\n", '[code]\nopen-for = "none"\nlimit = "none"\nnotify = true\n'), encoding="utf-8")
    queues.Moves(paths.moves).append(queues.Move("2026-12-07T10:00:00+08:00", "20261203000001", "code-todo", "code-doing", "x", by))
    return [each for each in check(paths) if each.startswith("000001")]


@pytest.mark.parametrize("by, switched", [(queues.BY_MOVE, True), (queues.BY_STAGE_MOVE, True), (queues.BY_MOVE, False)])
def test_a_doing_item_is_never_flagged_for_how_it_was_started(paths: queues.Paths, by: str, switched: bool) -> None:
    # 093539: how an item was started needs no one's action, so check doesn't list it
    assert not any("started by hand" in line for line in hand_line(paths, by, switched))


# 093539: the sweep sets the stages that facts prove, forward only, and is quiet when all is well

GIT_DIR: str = str(Path(shutil.which("git") or "/usr/bin/git").parent)


@pytest.fixture
def moving(real: None, monkeypatch: pytest.MonkeyPatch) -> None:
    # real narrows PATH to /usr/bin, whose git is Xcode's shim and takes seconds a call in the sandbox
    monkeypatch.setenv("PATH", f"{GIT_DIR}:{os.environ['PATH']}")


def sweep(paths: queues.Paths, repo: Path, capsys: pytest.CaptureFixture[str]) -> str:
    capsys.readouterr()
    assert run(paths, "--repos", str(repo.parent), "sweep") == 0
    return capsys.readouterr().out


def stage(paths: queues.Paths, ident: str) -> tuple[str, str] | None:
    return queues.stage_of(next(item.tags for item in load(paths).items if item.full_id.endswith(ident)))


def swept(paths: queues.Paths) -> list[tuple[str, str, str]]:
    return [(move.item[8:], move.source, move.target) for move in queues.Moves(paths.moves).read() if move.by == queues.BY_SWEEP]


def test_a_fresh_branch_commit_sets_code_doing_with_the_fact_in_the_plan(paths: queues.Paths, repo: Path, moving: None, capsys: pytest.CaptureFixture[str]) -> None:
    branch_commit(repo)
    assert "000002" not in sweep(paths, repo, capsys)
    assert swept(paths) == [("000002", "code-todo", "code-doing")]
    assert "sweep: a commit on a branch not in main names it" in next(item for item in load(paths).items if item.id == "000002").path.read_text(encoding="utf-8")


def test_a_branch_commit_older_than_the_items_arrival_in_its_state_moves_nothing(paths: queues.Paths, repo: Path, moving: None, capsys: pytest.CaptureFixture[str]) -> None:
    # a parked branch is not live work, whether the item was sent back or only moved
    branch_commit(repo)
    queues.Moves(paths.moves).append(queues.Move("2099-01-01T10:00:00+08:00", "20261203000002", "design-done", "code-todo", "t"))
    sweep(paths, repo, capsys)
    assert swept(paths) == []


def test_a_push_is_not_an_arrival_so_an_older_branch_commit_still_moves_the_item(paths: queues.Paths, repo: Path, moving: None, capsys: pytest.CaptureFixture[str]) -> None:
    branch_commit(repo)
    queues.Moves(paths.moves).append(queues.Move("2099-01-01T10:00:00+08:00", "20261203000002", "code-todo", "code-todo", "t", queues.BY_PUSH))
    sweep(paths, repo, capsys)
    assert swept(paths) == [("000002", "code-todo", "code-doing")]


def test_a_push_is_not_activity_so_a_quiet_doing_item_is_still_flagged(paths: queues.Paths) -> None:
    pushed = datetime.now().astimezone() + timedelta(minutes=55)
    queues.Moves(paths.moves).append(queues.Move(pushed.isoformat(timespec="seconds"), "20261203000001", "code-doing", "code-doing", "t", queues.BY_PUSH))
    assert any("quiet" in line for line in check(paths, ahead=timedelta(hours=5)) if line.startswith("000001"))


def test_a_doing_item_is_quiet_sooner_the_higher_its_priority(paths: queues.Paths) -> None:
    # 010429: top 10 minutes, low 60; a held build claim counts as activity, a waiting one does not
    write_item(paths.backlog, "20261203000041", "Top", "imp, miha, code-doing", status="doing", priority="top")
    write_item(paths.backlog, "20261203000042", "Low", "imp, miha, code-doing", status="doing", priority="low")
    lines = check(paths, ahead=timedelta(minutes=20))
    assert any(line.startswith("000041") and "quiet 20 minutes" in line for line in lines)
    assert not any(line.startswith("000042") for line in lines)
    paths.builds.write_text(json.dumps({"claims": [{"item": "000041", "state": "held"}]}), encoding="utf-8")
    assert not any(line.startswith("000041") for line in check(paths, ahead=timedelta(minutes=20)))
    paths.builds.write_text(json.dumps({"claims": [{"item": "000041", "state": "waiting"}]}), encoding="utf-8")
    assert any(line.startswith("000041") and "waits on a build slot" in line for line in check(paths, ahead=timedelta(minutes=20)))


def three_slots(paths: queues.Paths, stage: str) -> list[str]:
    write_item(paths.backlog, "20261203000043", "Loop", f"imp, miha, {stage}-doing", status="doing", priority="top")
    now   = datetime.now().astimezone()
    spans = [{"event": "free", "item": "000043", "held": 60, "ts": (now + timedelta(minutes=gap)).isoformat()} for gap in (1, 2, 3)]
    (paths.builds.parent / "slots.jsonl").write_text("\n".join(json.dumps(span) for span in spans), encoding="utf-8")
    return [each for each in check(paths) if each.startswith("000043")]


def test_three_build_slots_held_with_no_note_since_is_a_loop(paths: queues.Paths) -> None:
    [line] = three_slots(paths, "build-test")
    assert "3 build slots held with no note since" in line and "queues.py move 000043 code-todo" in line


def test_a_commit_between_the_grants_still_gives_the_loop_line(paths: queues.Paths, repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    now = datetime.now().astimezone()
    monkeypatch.setenv("GIT_COMMITTER_DATE", (now + timedelta(seconds=90)).isoformat())
    git(repo, "switch", "-c", "feat/x")
    commit(repo, "Fix (000043)")
    git(repo, "switch", "main")
    write_item(paths.backlog, "20261203000043", "Loop", "imp, miha, build-test-doing", status="doing", priority="top")
    (paths.builds.parent / "slots.jsonl").write_text("\n".join(json.dumps({"event": "free", "item": "000043", "held": 60, "ts": (now + timedelta(minutes=gap)).isoformat()}) for gap in (1, 2, 3)), encoding="utf-8")
    assert any("3 build slots held" in line for line in check(paths, repo) if line.startswith("000043"))


def test_three_build_slots_in_code_doing_are_no_loop(paths: queues.Paths) -> None:
    assert not any("build slots held" in line for line in three_slots(paths, "code"))


def test_a_branch_commit_older_than_the_fresh_window_moves_nothing(paths: queues.Paths, repo: Path, moving: None, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch) -> None:
    branch_commit(repo)
    monkeypatch.setattr(queue_check, "FRESH_FOR", timedelta(0))
    sweep(paths, repo, capsys)
    assert swept(paths) == []


def test_a_branch_commit_moves_no_item_below_its_stages_entrance_or_held(paths: queues.Paths, repo: Path, moving: None, capsys: pytest.CaptureFixture[str]) -> None:
    write_item(paths.backlog, "20261203000020", "Paused", "job, code-todo, pause", priority="immediate")
    git(repo, "switch", "-c", "feat/x")
    commit(repo, "Add the thing (000002, 000020)")
    git(repo, "switch", "main")
    run(paths, "entrance", "code", "immediate")
    sweep(paths, repo, capsys)
    assert swept(paths) == []


def test_a_fact_is_applied_only_where_it_was_found_and_as_far_as_the_stage_admits(paths: queues.Paths, moving: None) -> None:
    # the facts are read outside the lock, so an item may have moved, or its stage filled, before they are applied
    run(paths, "limits", "on")
    run(paths, "limit", "code", "0")
    load(paths).apply_facts([("20261203000002", "code-todo", "code-doing", "x"), ("20261203000003", "design-todo", "review-code-done", "y")])
    assert swept(paths) == []


def test_a_merge_into_main_sets_review_code_done_and_leaves_an_item_past_it(paths: queues.Paths, repo: Path, moving: None, capsys: pytest.CaptureFixture[str]) -> None:
    write_item(paths.backlog, "20261203000021", "Past", "job, build-test-todo")
    write_item(paths.backlog, "20261203000022", "Early", "job, design-doing")
    commit(repo, "Fix it (000002, 000021, 000022)")
    sweep(paths, repo, capsys)
    assert swept(paths) == [("000002", "code-todo", "review-code-done")]
    assert stage(paths, "000021") == ("build-test", "todo") and stage(paths, "000022") == ("design", "doing")


def test_a_twin_id_matches_only_by_its_full_id(paths: queues.Paths, repo: Path, moving: None, capsys: pytest.CaptureFixture[str]) -> None:
    write_item(paths.backlog, "20261204000002", "Twin", "job, code-todo")
    commit(repo, "Fix it (000002)")
    sweep(paths, repo, capsys)
    assert swept(paths) == []
    commit(repo, "Fix the twin (20261204000002)", name="other.rs")
    queue_check.repos_under.cache_clear()  # 180426: the repo changed within one process
    sweep(paths, repo, capsys)
    assert [(move.item, move.target) for move in queues.Moves(paths.moves).read() if move.by == queues.BY_SWEEP] == [("20261204000002", "review-code-done")]


@pytest.mark.parametrize("at, moved", [("review-code-done", True), ("build-test-todo", True), ("code-doing", False), ("build-test-done", False)])
def test_a_held_build_slot_sets_build_doing_only_after_the_code_review(paths: queues.Paths, repo: Path, moving: None, capsys: pytest.CaptureFixture[str], at: str, moved: bool) -> None:
    write_item(paths.backlog, "20261203000023", "Built", f"job, {at}")
    paths.builds.write_text(json.dumps({"claims": [{"item": "000023", "state": "held"}, {"item": "000002", "state": "waiting"}]}), encoding="utf-8")
    sweep(paths, repo, capsys)
    assert swept(paths) == ([("000023", at, "build-test-doing")] if moved else [])


def test_a_held_slot_moves_a_test_item_nowhere(paths: queues.Paths, repo: Path, moving: None, capsys: pytest.CaptureFixture[str]) -> None:
    write_item(paths.backlog, "20261203000024", "Light", "job, test-todo")
    paths.builds.write_text(json.dumps({"claims": [{"item": "000024", "state": "held"}]}), encoding="utf-8")
    sweep(paths, repo, capsys)
    assert swept(paths) == []


def test_a_held_slot_moves_a_release_item_to_its_own_doing(paths: queues.Paths, repo: Path, moving: None, capsys: pytest.CaptureFixture[str]) -> None:
    write_item(paths.backlog, "20261203000024", "Heavy", "job, build-release-todo")
    paths.builds.write_text(json.dumps({"claims": [{"item": "000024", "state": "held"}]}), encoding="utf-8")
    sweep(paths, repo, capsys)
    assert swept(paths) == [("000024", "build-release-todo", "build-release-doing")]


def test_a_held_slot_kept_from_before_a_send_back_moves_nothing(paths: queues.Paths, repo: Path, moving: None, capsys: pytest.CaptureFixture[str]) -> None:
    write_item(paths.backlog, "20261203000025", "Sent back", "job, build-test-todo")
    arrived = datetime.now().astimezone() - timedelta(minutes=5)
    queues.Moves(paths.moves).append(queues.Move(arrived.isoformat(), "20261203000025", "code-doing", "build-test-todo", "x/bli"))
    paths.builds.write_text(json.dumps({"claims": [{"item": "000025", "state": "held", "time": (arrived - timedelta(minutes=30)).timestamp()}]}), encoding="utf-8")
    sweep(paths, repo, capsys)
    assert swept(paths) == []


def test_the_back_move_runs_before_the_forward_one_so_a_granted_item_is_not_held_behind_a_stuck_one(paths: queues.Paths, repo: Path, moving: None, capsys: pytest.CaptureFixture[str]) -> None:
    write_item(paths.backlog, "20261203000027", "Stuck", "job, build-test-doing")
    write_item(paths.backlog, "20261203000028", "Granted", "job, build-test-todo")
    entered = datetime.now().astimezone() - timedelta(minutes=90)
    queues.Moves(paths.moves).append(queues.Move(entered.isoformat(), "20261203000027", "build-test-todo", "build-test-doing", "x/bli"))
    paths.builds.write_text(json.dumps({"claims": [{"item": "000028", "state": "held", "time": datetime.now().timestamp()}]}), encoding="utf-8")
    assert run(paths, "limits", "on") == 0 and run(paths, "limit", "build-test", "1") == 0
    sweep(paths, repo, capsys)
    assert swept(paths) == [("000027", "build-test-doing", "build-test-todo"), ("000028", "build-test-todo", "build-test-doing")]


@pytest.mark.parametrize("minutes, claim, moved", [(90, "", True), (30, "", False), (90, "held", False)])
def test_a_heavy_item_in_doing_with_no_slot_goes_back_to_todo_after_an_hour(paths: queues.Paths, repo: Path, moving: None, capsys: pytest.CaptureFixture[str], minutes: int, claim: str, moved: bool) -> None:
    write_item(paths.backlog, "20261203000026", "Stuck", "job, build-test-doing")
    entered = datetime.now().astimezone() - timedelta(minutes=minutes)
    queues.Moves(paths.moves).append(queues.Move(entered.isoformat(), "20261203000026", "build-test-todo", "build-test-doing", "x/bli"))
    if claim:
        paths.builds.write_text(json.dumps({"claims": [{"item": "000026", "state": claim, "time": entered.timestamp() - 600}]}), encoding="utf-8")
    sweep(paths, repo, capsys)
    assert swept(paths) == ([("000026", "build-test-doing", "build-test-todo")] if moved else [])


def test_the_sweep_prints_a_problem_once_and_again_only_when_it_changes(paths: queues.Paths, repo: Path, moving: None, capsys: pytest.CaptureFixture[str]) -> None:
    sweep(paths, repo, capsys)  # the fixture's held items each give a line, once
    assert sweep(paths, repo, capsys) == ""
    write_item(paths.backlog, "20261203000024", "Wide", "job, code-todo, small, miha, macs")
    first = sweep(paths, repo, capsys)
    assert "000024 slug: small item with more than one repo" in first
    assert sweep(paths, repo, capsys) == ""
    write_item(paths.backlog, "20261203000024", "Wide", "job, code-todo, small, miha, macs, parent-000001")
    assert "more than one repo and a parent" in sweep(paths, repo, capsys)


def test_the_sweep_writes_its_heartbeat_and_the_check_and_draws_nothing(paths: queues.Paths, repo: Path, moving: None, capsys: pytest.CaptureFixture[str]) -> None:
    write_item(paths.backlog, "20261203000024", "Wide", "job, code-todo, small, miha, macs")
    sweep(paths, repo, capsys)
    beat = json.loads((paths.out / "sweep.json").read_text(encoding="utf-8"))
    ready = sum(len(load(paths).startable(each)) for each in queues.STAGES)
    assert beat["idle"] == ready > 0 and beat["repos"] == str(repo.parent)
    assert datetime.now().astimezone() - datetime.fromisoformat(beat["time"]) < timedelta(minutes=1)
    assert any("000024" in line for line in beat["problems"])
    assert "000024" in (paths.out / queues.CHECK_FILE).read_text(encoding="utf-8")
    assert not (paths.out / "backlog-queues.svg").exists() and not (paths.out / "backlog-board.html").exists()  # 103504: the board loop draws


# 093539: when the loop dies, read-only commands say so, and locked writes catch up and tell coord-code once

def beat(paths: queues.Paths, repo: Path, minutes: int) -> None:
    paths.out.mkdir(exist_ok=True)
    when = datetime.now().astimezone() - timedelta(minutes=minutes)
    (paths.out / queues.SWEEP_FILE).write_text(json.dumps({"time": when.isoformat(timespec="seconds"), "repos": str(repo.parent)}), encoding="utf-8")


@pytest.mark.parametrize("command", [("show",), ("next", "code"), ("waits",), ("check",)])
def test_a_read_only_command_says_when_the_sweep_loop_is_down(paths: queues.Paths, repo: Path, capsys: pytest.CaptureFixture[str], command: tuple[str, ...]) -> None:
    beat(paths, repo, 3)
    run(paths, "--repos", str(repo.parent), *command)
    stamp = datetime.fromisoformat(json.loads((paths.out / queues.SWEEP_FILE).read_text(encoding="utf-8"))["time"])
    assert f"the sweep loop is down since {stamp:%H:%M}" in capsys.readouterr().out
    assert not (paths.out / queues.NOTICES_FILE).exists()


def test_a_read_only_command_is_quiet_while_the_loop_beats_or_before_it_ever_ran(paths: queues.Paths, repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    run(paths, "show")
    beat(paths, repo, 1)
    run(paths, "show")
    assert "sweep loop" not in capsys.readouterr().out


def test_a_locked_write_with_the_loop_down_applies_the_facts_and_tells_coord_code_once(paths: queues.Paths, repo: Path, moving: None, mail: list[tuple[str, str, str]], capsys: pytest.CaptureFixture[str]) -> None:
    branch_commit(repo)
    beat(paths, repo, 3)
    run(paths, "notify", "code", "off")
    assert swept(paths) == [("000002", "code-todo", "code-doing")]
    assert "the sweep loop is down since" in capsys.readouterr().out
    run(paths, "notify", "code", "off")
    assert [(address, subject[:28]) for address, subject, _ in mail] == [("arch/coord-code", "the sweep loop is down since")]
    assert "The board and the chart" in mail[0][2]


def test_a_locked_write_with_the_loop_beating_leaves_the_facts_to_it(paths: queues.Paths, repo: Path, moving: None, mail: list[tuple[str, str, str]]) -> None:
    branch_commit(repo)
    beat(paths, repo, 1)
    run(paths, "notify", "code", "off")
    assert swept(paths) == [] and mail == []


def test_a_failed_mail_to_coord_code_is_tried_again_at_the_next_write(paths: queues.Paths, repo: Path, moving: None, monkeypatch: pytest.MonkeyPatch) -> None:
    sent: list[str] = []
    monkeypatch.setattr(queues, "send_mail", lambda address, subject, body, **kwargs: False)
    beat(paths, repo, 3)
    run(paths, "notify", "code", "off")
    monkeypatch.setattr(queues, "send_mail", lambda address, subject, body, **kwargs: sent.append(address) or True)
    run(paths, "notify", "code", "off")
    run(paths, "notify", "code", "off")
    assert sent == ["arch/coord-code"]


def test_each_outage_is_told_once(paths: queues.Paths, repo: Path, moving: None, mail: list[tuple[str, str, str]], capsys: pytest.CaptureFixture[str]) -> None:
    beat(paths, repo, 3)
    run(paths, "notify", "code", "off")
    sweep(paths, repo, capsys)
    beat_file = paths.out / queues.SWEEP_FILE
    data = json.loads(beat_file.read_text(encoding="utf-8"))
    data["time"] = (datetime.fromisoformat(data["time"]) - timedelta(minutes=5)).isoformat(timespec="seconds")
    beat_file.write_text(json.dumps(data), encoding="utf-8")
    run(paths, "notify", "code", "off")
    assert [address for address, _, _ in mail] == ["arch/coord-code", "arch/coord-code"]


def learn(paths: queues.Paths, stage: str, minutes: int, count: int = 10) -> None:
    # past items that each waited `minutes` in the stage's todo before they were started
    moves = queues.Moves(paths.moves)
    for number in range(count):
        item = f"20261201{number:06d}"
        moves.append(queues.Move("2026-12-01T10:00:00+08:00", item, "", f"{stage}-todo", "x"))
        moves.append(queues.Move(f"2026-12-01T{10 + minutes // 60}:{minutes % 60:02d}:00+08:00", item, f"{stage}-todo", f"{stage}-doing", "x"))


def test_check_flags_an_item_idle_in_a_todo_well_over_what_that_todo_usually_takes(paths: queues.Paths) -> None:
    # 102206, 124402: build-test-todo items that sat after their reviews passed were reported as "nothing looks behind"
    write_item(paths.backlog, "20261210000091", "Waits", "bug, miha, build-test-todo", priority="immediate")
    learn(paths, "build-test", 10)
    idle = lambda minutes: [line for line in check(paths, ahead=timedelta(minutes=minutes)) if "idle in" in line and line.startswith("000091")]
    assert not idle(15)
    [line] = idle(21)
    assert line.startswith("000091 ") and "idle in build-test-todo" in line and "queues.py next build" in line


def test_check_lists_a_hand_off_even_with_too_little_history(paths: queues.Paths) -> None:
    write_item(paths.backlog, "20261210000091", "Waits", "bug, miha, build-test-todo", priority="immediate")
    learn(paths, "build-test", 10, count=9)
    assert [line for line in check(paths, ahead=timedelta(days=30)) if "idle in build-test-todo" in line]  # 081311: a hand-off uses fixed spans


def test_a_notice_is_sent_with_a_path_that_finds_fx_microharness(monkeypatch: pytest.MonkeyPatch) -> None:
    # 102750: an installed script's fixed PATH lacked ~/.cargo/bin, so fx-macromail could not list the conversations and every notice failed
    seen: dict[str, str] = {}

    def run(*args: object, **kwargs: dict[str, str]) -> subprocess.CompletedProcess[str]:
        seen.update(kwargs["env"])  # type: ignore[arg-type]
        return subprocess.CompletedProcess(args, 0)

    monkeypatch.setenv("PATH", "/usr/bin:/bin")
    monkeypatch.setattr(queues.subprocess, "run", run)
    assert queues.send_mail("arch/coord-code", "subject", "body")
    assert str(Path.home() / ".cargo" / "bin") in seen["PATH"].split(os.pathsep)


def test_a_doing_item_with_no_stage_tag_is_flagged(paths: queues.Paths) -> None:
    write_item(paths.backlog, "20261203000031", "Hand noted", "imp", status="doing")
    write_item(paths.backlog, "20261203000032", "Staged", "imp, code-doing", status="doing")
    write_item(paths.backlog, "20261203000033", "Not started", "imp")
    [line] = [each for each in check(paths) if "no stage tag" in each]
    assert line.startswith("20261203000031 ") and "queues.py move 20261203000031 STAGE" in line


def test_a_release_that_names_an_item_does_not_move_it(paths: queues.Paths, repo: Path, moving: None, capsys: pytest.CaptureFixture[str]) -> None:
    commit(repo, "Release 1.215.3 (000002)")
    commit(repo, "v1.215.4 (000002)", name="other.rs")
    sweep(paths, repo, capsys)
    assert swept(paths) == []


def test_a_subject_that_only_starts_with_release_is_no_release(paths: queues.Paths, repo: Path, moving: None, capsys: pytest.CaptureFixture[str]) -> None:
    commit(repo, "release-gate: fix it (000002)")
    sweep(paths, repo, capsys)
    assert swept(paths) == [("000002", "code-todo", "review-code-done")]


def test_an_item_sent_back_by_a_review_waits_for_its_review_whatever_main_holds(paths: queues.Paths, repo: Path, moving: None, capsys: pytest.CaptureFixture[str]) -> None:
    queues.Moves(paths.moves).append(queues.Move("2026-12-01T10:00:00+08:00", "20261203000002", "review-test-todo", "code-todo", "t"))
    commit(repo, "Rework it (000002)")
    sweep(paths, repo, capsys)
    assert swept(paths) == []


def test_two_open_items_with_one_6_digit_id_are_flagged(paths: queues.Paths) -> None:
    write_item(paths.backlog, "20261204000031", "Twin one", "imp")
    write_item(paths.backlog, "20261205000031", "Twin two", "imp")
    write_item(paths.backlog, "20261205000032", "Closed twin", "imp", status="done")
    write_item(paths.backlog, "20261206000032", "Open", "imp")
    [line] = [each for each in check(paths) if "shared by" in each]
    assert line.startswith("000031: shared by 2 open items") and "queues.py new" in line


def test_quiet_leaves_out_the_shared_ids_that_existed_before_the_fix(paths: queues.Paths) -> None:
    write_item(paths.backlog, "20261204000031", "Twin one", "imp")
    write_item(paths.backlog, "20261205000031", "Twin two", "imp")
    check_ = queue_check.Check(load(paths), [])
    assert [line for line in check_.lines(quiet=True) if "shared by" in line] == []
    assert [line for line in check_.lines() if "shared by" in line]
    write_item(paths.backlog, "20261212000033", "New one", "imp")
    write_item(paths.backlog, "20261213000033", "New twin", "imp")
    [line] = [each for each in queue_check.Check(load(paths), []).lines(quiet=True) if "shared by" in each]
    assert line.startswith("000033: shared by 2")


def test_quiet_cut_off_is_a_utc_stamp_so_a_pair_filed_this_afternoon_shows(paths: queues.Paths) -> None:
    write_item(paths.backlog, "20261211053900", "Before one", "imp")
    write_item(paths.backlog, "20261210053900", "Before two", "imp")
    assert [line for line in queue_check.Check(load(paths), []).lines(quiet=True) if "shared by" in line] == []
    write_item(paths.backlog, "20261211054100", "After one", "imp")
    write_item(paths.backlog, "20261210054100", "After two", "imp")
    [line] = [each for each in queue_check.Check(load(paths), []).lines(quiet=True) if "shared by" in each]
    assert line.startswith("054100: shared by 2")


def test_check_lists_each_item_found_resting_in_an_off_stage_and_passes_off_to_the_column_rule(paths: queues.Paths) -> None:
    assert run(paths, "active", "code", "off") == 0
    write_item(paths.backlog, "20261203000040", "Stale", "imp, code-todo")
    write_item(paths.backlog, "20261203000041", "Held", "imp, code-done, needs-human")
    lines = check(paths, held=True)
    assert any(line.startswith("000040 ") and "code is off" in line and "queues.py sweep" in line for line in lines)
    assert not any(line.startswith("000041 ") and "queues.py sweep" in line for line in lines)
    assert sum(line.startswith("000040 ") for line in lines) == 1
    assert not any("000005 " in line and "code is off" in line for line in lines)


def test_the_sweep_passes_on_an_item_left_in_an_off_stage(paths: queues.Paths, repo: Path, moving: None, capsys: pytest.CaptureFixture[str]) -> None:
    assert run(paths, "active", "code", "off") == 0
    write_item(paths.backlog, "20261203000040", "Stale", "imp, code-todo")
    sweep(paths, repo, capsys)
    assert stage(paths, "000040") == ("review-code", "todo")


def test_check_says_a_parent_has_repos_without_a_child_and_gives_no_move(paths: queues.Paths, tmp_path: Path) -> None:
    write_item(paths.backlog, "20261203000020", "Parent", "enh, scki, macs, isos, code-doing")
    write_item(paths.backlog, "20261203000021", "Kid", "enh, scki, parent-000020, switch-over-done")
    lines = queue_check.Check.from_queues(load(paths), tmp_path, tmp_path).lines()
    assert not any("queues.py move 000020" in line for line in lines)
    assert any(line.startswith("000020") and "macs, isos have no child yet" in line and "queues.py split 000020" in line for line in lines)


# 161442: a problem whose text carries a rising age is the same problem, so the sweep prints it once

def beat_lines(paths: queues.Paths, repo: Path, *lines: str) -> str:
    paths.out.mkdir(exist_ok=True)
    return queues.Heartbeat.beat(load(paths), repo, list(lines))


def test_an_idle_item_is_printed_once_as_its_age_rises(paths: queues.Paths, repo: Path) -> None:
    idle = "000002 slug: idle in code-todo for {} minutes (high), nobody on it → queues.py next code, and start it"
    assert "for 75 minutes" in beat_lines(paths, repo, idle.format(75))
    assert beat_lines(paths, repo, idle.format(76)) == ""
    assert beat_lines(paths, repo, idle.format(1500)) == ""


def test_a_stopped_board_loop_is_printed_once_as_the_board_ages(paths: queues.Paths, repo: Path) -> None:
    stopped = "the board loop has stopped: the board is {} minutes old: check the board-draw row of services.toml"
    assert "is 31 minutes old" in beat_lines(paths, repo, stopped.format(31))
    assert beat_lines(paths, repo, stopped.format(32)) == ""


def test_an_idle_item_prints_again_when_its_queue_changes_or_it_goes_idle_again(paths: queues.Paths, repo: Path) -> None:
    idle = "000002 slug: idle in {}-todo for {} minutes (high), nobody on it"
    beat_lines(paths, repo, idle.format("code", 75))
    assert "idle in build-test-todo" in beat_lines(paths, repo, idle.format("build-test", 5))
    assert beat_lines(paths, repo, "other problem") == "other problem\n"
    assert "idle in build-test-todo" in beat_lines(paths, repo, idle.format("build-test", 9))


def test_problem_key_strips_only_ages() -> None:
    assert queues.problem_key("x idle in code-todo for 75 minutes (high)") == queues.problem_key("x idle in code-todo for 76 minutes (high)")
    assert queues.problem_key("x idle in code-todo for 75 minutes (high)") != queues.problem_key("x idle in code-todo for 75 minutes (top)")


def test_a_missing_regression_section_is_reported(paths: queues.Paths) -> None:
    paths.controls.write_text(controls_without("regression"), encoding="utf-8")
    assert any("no [regression] section" in line for line in check(paths))
    paths.controls.write_text(FIXTURE_CONTROLS, encoding="utf-8")
    assert not any("no [regression] section" in line for line in check(paths))


def test_a_missing_human_review_section_reads_as_off_and_the_advice_keeps_it_off_031430(paths: queues.Paths) -> None:
    paths.controls.write_text(controls_without("human-review"), encoding="utf-8")
    [line] = [line for line in check(paths) if "no [human-review] section" in line]
    assert "reads as off" in line and "active = false" in line and "entrance" not in line
    paths.controls.write_text(FIXTURE_CONTROLS, encoding="utf-8")
    assert not any("no [human-review] section" in line for line in check(paths))


# 061451: a busy queue lock never stops the sweep's heartbeat, and a finished move never reports a lock error

@contextmanager
def lock_held_elsewhere(paths: queues.Paths, monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    monkeypatch.setattr(queues, "LOCK_WAIT", 0.1)
    paths.out.mkdir(exist_ok=True)
    with (paths.out / queues.LOCK_FILE).open("a", encoding="utf-8") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX)
        yield


def test_a_lost_lock_wait_skips_only_the_sweeps_writes(paths: queues.Paths, repo: Path, moving: None, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    branch_commit(repo)
    with lock_held_elsewhere(paths, monkeypatch):
        out = sweep(paths, repo, capsys)
    assert "the sweep skipped setting stages from facts" in out and "another move holds" in out
    assert swept(paths) == []
    assert json.loads((paths.out / queues.SWEEP_FILE).read_text(encoding="utf-8"))["time"]
    assert (paths.out / queues.CHECK_FILE).exists() and not (paths.out / "backlog-queues.svg").exists()
    assert "the sweep skipped" not in sweep(paths, repo, capsys)
    assert swept(paths) == [("000002", "code-todo", "code-doing")]


def test_a_sweep_that_keeps_losing_the_lock_prints_its_line_once(paths: queues.Paths, repo: Path, moving: None, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    with lock_held_elsewhere(paths, monkeypatch):
        first  = sweep(paths, repo, capsys)
        second = sweep(paths, repo, capsys)
    assert "the sweep skipped" in first and "the sweep skipped" not in second


def test_the_sweeps_writes_wait_once_and_settle_once(paths: queues.Paths, repo: Path, moving: None, monkeypatch: pytest.MonkeyPatch) -> None:
    settled: list[int] = []
    original = queues.Queues.settle
    monkeypatch.setattr(queues.Queues, "settle", lambda self: settled.append(1) or original(self))
    load(paths).sweep_writes([])
    assert settled == [1]


def test_the_sweep_runs_no_catch_up_when_the_heartbeat_is_old(paths: queues.Paths, repo: Path, moving: None, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    caught: list[int] = []
    monkeypatch.setattr(queues.Queues, "catch_up", lambda self: caught.append(1) or [])
    beat(paths, repo, 3)
    sweep(paths, repo, capsys)
    assert caught == []


def test_a_move_that_went_through_reports_what_a_busy_lock_left_owed(paths: queues.Paths, repo: Path, moving: None, monkeypatch: pytest.MonkeyPatch) -> None:
    beat(paths, repo, 3)
    with lock_held_elsewhere(paths, monkeypatch):
        lines = load(paths).catch_up()
    assert any(line.startswith("the move went through; setting stages from facts is still owed") for line in lines)
    assert any(line.startswith("the move went through; telling arch/coord-code the sweep loop is down is still owed") for line in lines)


def test_a_write_whose_catch_up_loses_the_lock_still_exits_zero(paths: queues.Paths, repo: Path, moving: None, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    beat(paths, repo, 3)
    monkeypatch.setattr(queues.Queues, "apply_facts", lambda self, due: (_ for _ in ()).throw(queues.QueueError("another move holds it")))
    monkeypatch.setattr(queues.Queues, "_tell_down", lambda self, file, since, name="sweep": (_ for _ in ()).throw(queues.QueueError("another move holds it")))
    capsys.readouterr()
    assert run(paths, "notify", "code", "off") == 0
    assert "the move went through; setting stages from facts is still owed" in capsys.readouterr().out


# 180426: each answer is computed once per process

def test_the_children_index_gives_the_answers_the_scan_gave(paths: queues.Paths) -> None:
    write_item(paths.backlog, "20261203000031", "Parent", "job, code-todo")
    write_item(paths.backlog, "20261203000032", "Kid one", "job, code-todo, parent-000031")
    write_item(paths.backlog, "20261203000033", "Kid two", "job, code-todo, parent-000031, parent-000031")
    write_item(paths.backlog, "20261203000034", "Kid closed", "job, parent-000031", status="done")
    write_item(paths.backlog, "20261204000031", "Twin parent", "job, code-todo")
    loaded = load(paths)

    def scan(parent: queues.backlog.Item) -> list[str]:
        return [each.full_id for each in loaded.items if each.is_open and f"{queues.PARENT}{parent.id}" in each.tags]

    for each in loaded.items:
        assert [kid.full_id for kid in loaded.children_of(each)] == scan(each)
        assert loaded.is_parent(each) == bool(scan(each))
    assert [kid.id for kid in loaded.children_of(next(each for each in loaded.items if each.full_id == "20261203000031"))] == ["000032", "000033"]


def test_install_refusal_reads_each_log_once_per_repo_whatever_the_item_count(paths: queues.Paths, repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    for number in range(40, 46):
        write_item(paths.backlog, f"2026120300{number:04d}", f"Item {number}", "job, miha, code-todo")
    git(repo, "switch", "-c", "feat/x")
    commit(repo, "Work on it (000040)")
    git(repo, "switch", "main")
    commit(repo, "Other (000041)")
    other = repo.parent / "macs"
    other.mkdir()
    git(other, "init", "-b", "main")
    commit(other, "start")
    git(other, "tag", "v1")
    calls: list[tuple[str, ...]] = []
    original = queue_check.Repo.git
    monkeypatch.setattr(queue_check.Repo, "git", lambda self, *args: calls.append(args) or original(self, *args))
    loaded = load(paths)
    reasons = {each.id: queue_check.install_refusal(loaded, each, repo.parent, paths.out) for each in loaded.items if each.is_open}
    assert "not merged" in reasons["000040"] and "not released" in reasons["000041"] and reasons["000042"].startswith("not published")
    assert sum(1 for args in calls if args[0] == "log") == 4  # two per repo, whatever the item count
    assert sum(1 for args in calls if args[0] == "cherry") == 1


def test_a_branch_commit_older_than_the_last_send_back_is_still_skipped(repo: Path, paths: queues.Paths) -> None:
    write_item(paths.backlog, "20261203000050", "Old", "job, miha, code-todo")
    git(repo, "switch", "-c", "feat/old")
    commit(repo, "Old work (000050)")
    git(repo, "switch", "main")
    item = next(each for each in load(paths).items if each.id == "000050")
    later = datetime.now().astimezone() + timedelta(hours=1)
    assert queue_check.Repo(repo).unmerged_for(item, None) != ""
    assert queue_check.Repo(repo).unmerged_for(item, later) == ""


def test_the_lock_file_is_empty_once_the_lock_is_released(tmp_path: Path) -> None:
    path = tmp_path / "queues.lock"
    with queues.Lock(path, by="test"):
        assert "by=test" in path.read_text(encoding="utf-8")
    assert path.read_text(encoding="utf-8") == ""


def test_the_sweeps_heartbeat_holds_the_time_each_step_took(paths: queues.Paths, repo: Path, moving: None, capsys: pytest.CaptureFixture[str]) -> None:
    sweep(paths, repo, capsys)
    took = json.loads((paths.out / "sweep.json").read_text(encoding="utf-8"))["took"]
    steps = ["facts", "writes", "check"]
    assert all(step in took for step in steps) and "total" in took
    assert took["total"] >= sum(took[step] for step in steps) - 0.5
    assert queues.Heartbeat.from_path(paths.out / "sweep.json").took == took


def test_a_waiting_item_in_a_doing_is_named_as_waiting_and_moves_to_its_to_do(paths: queues.Paths) -> None:
    write_item(paths.backlog, "20261203000016", "Waits", "imp, arch, code-doing, waits-on-000017")
    write_item(paths.backlog, "20261203000017", "Target", "imp, arch, code-todo")
    [line] = [each for each in check(paths, held=True) if each.startswith("000016")]
    assert "held in a doing (waiting on another item)" in line and "move 000016 code-todo" in line


def test_a_by_hand_item_idle_in_a_todo_says_it_waits_and_names_wait_on_113414(paths: queues.Paths) -> None:
    write_item(paths.backlog, "20261210000091", "Waits", "bug, miha, by-hand, build-test-todo", priority="immediate")
    learn(paths, "build-test", 10)
    [line] = [each for each in check(paths, ahead=timedelta(minutes=21)) if each.startswith("000091")]
    assert "by-hand for" in line and "wait-on 000091" in line and "nobody on it" not in line


def test_what_the_archive_could_not_do_is_listed_and_names_the_release_coordinator(paths: queues.Paths) -> None:
    paths.out.mkdir(exist_ok=True)
    queue_check.queue_archive.write_problems(paths.out, ["kept: macs branch feat/000001-a: not landed", "skipped: links in a.md (changed while read)"])
    lines = [line for line in check(paths) if line.startswith("archive:")]
    assert lines == ["archive: kept: macs branch feat/000001-a: not landed → tell arch/coord-release", "archive: skipped: links in a.md (changed while read) → tell arch/coord-release"]
    queue_check.queue_archive.write_problems(paths.out, [])
    assert not any(line.startswith("archive:") for line in check(paths))

@pytest.fixture
def branched(tmp_path: Path, paths: queues.Paths) -> Path:
    # 160846: arch itself, with no tag, holds a branch named for item 000070 that main lacks
    folder = tmp_path / "arch"
    folder.mkdir()
    git(folder, "init", "-b", "main")
    commit(folder, "start")
    git(folder, "switch", "-c", "fix/000070-the-fix")
    commit(folder, "The fix (000070)")
    git(folder, "switch", "main")
    write_item(paths.backlog, "20261203000070", "Fixed", "bug, arch, publish-done")
    return folder


def test_a_branch_named_for_the_item_that_main_lacks_refuses_even_in_untagged_arch_160846(paths: queues.Paths, branched: Path, tmp_path: Path) -> None:
    loaded = load(paths)
    item = next(each for each in loaded.items if each.id == "000070")
    why = queue_check.branch_refusal(loaded, item, tmp_path)
    assert "not merged: arch branch fix/000070-the-fix" in why and "--merged arch:fix/000070-the-fix" in why
    assert queue_check.install_refusal(loaded, item, tmp_path, tmp_path / "none") == why


def test_a_branch_older_than_the_last_move_back_is_still_refused_160846(paths: queues.Paths, branched: Path, tmp_path: Path) -> None:
    queues.Moves(paths.moves).append(queues.Move("2099-01-01T10:00:00+08:00", "20261203000070", "review-code-todo", "code-todo", "t"))
    loaded = load(paths)
    item = next(each for each in loaded.items if each.id == "000070")
    assert "not merged: arch branch fix/000070-the-fix" in queue_check.branch_refusal(loaded, item, tmp_path)


def test_a_merged_branch_and_a_branch_of_another_id_are_not_refused_160846(paths: queues.Paths, branched: Path, tmp_path: Path) -> None:
    git(branched, "switch", "-c", "fix/0000701-other")
    commit(branched, "Other (0000701)")
    git(branched, "switch", "main")
    git(branched, "merge", "--ff-only", "fix/000070-the-fix")
    item = next(each for each in load(paths).items if each.id == "000070")
    assert queue_check.branch_refusal(load(paths), item, tmp_path) == ""


def test_a_full_id_in_a_branch_name_counts_160846(paths: queues.Paths, branched: Path, tmp_path: Path) -> None:
    git(branched, "branch", "-m", "fix/000070-the-fix", "fix/20261203000070-the-fix")
    loaded = load(paths)
    item = next(each for each in loaded.items if each.id == "000070")
    assert "fix/20261203000070-the-fix" in queue_check.branch_refusal(loaded, item, tmp_path)


def test_a_move_past_build_release_refuses_with_and_without_force_160846(paths: queues.Paths, branched: Path, real: None, mail: list[tuple[str, str, str]]) -> None:
    for force in (False, True):
        with pytest.raises(queues.QueueError, match="not merged: arch branch fix/000070-the-fix"):
            load(paths).move("000070", "install-todo", "why", force)
    assert "publish-done" in tags_of(paths, "000070")


def test_close_refuses_an_unmerged_branch_and_drop_does_not_160846(paths: queues.Paths, branched: Path, real: None, mail: list[tuple[str, str, str]]) -> None:
    with pytest.raises(queues.QueueError, match="not merged"):
        load(paths).close("000070")
    assert "dropped" in load(paths).drop("000070")


def test_going_live_refuses_before_the_move_so_the_item_is_not_left_open_160846(paths: queues.Paths, branched: Path, real: None, mail: list[tuple[str, str, str]]) -> None:
    with pytest.raises(queues.QueueError, match="not merged"):
        load(paths).move("000070", queues.LIVE)
    assert "publish-done" in tags_of(paths, "000070")


def test_merged_needs_a_note_and_a_branch_of_the_item_160846(paths: queues.Paths, branched: Path, real: None, mail: list[tuple[str, str, str]]) -> None:
    with pytest.raises(queues.QueueError, match="--merged needs a --note"):
        load(paths).move("000070", "install-todo", "", False, ["fix/000070-the-fix"])
    with pytest.raises(queues.QueueError, match="no local branch named for 000070"):
        load(paths).move("000070", "install-todo", "on main", False, ["fix/typo"])
    assert "publish-done" in tags_of(paths, "000070")


def test_merged_passes_the_logged_tip_and_a_later_commit_refuses_again_160846(paths: queues.Paths, branched: Path, real: None, mail: list[tuple[str, str, str]]) -> None:
    tip = queue_check.Repo(branched).heads["fix/000070-the-fix"]
    load(paths).move("000070", "install-todo", "its work is on main", True, ["fix/000070-the-fix"])
    assert "install-todo" in tags_of(paths, "000070")
    [logged] = [move for move in load(paths).moves.of(next(each.full_id for each in load(paths).items if each.id == "000070")) if move.reason.startswith("merged ")]
    assert logged.reason == f"merged arch:fix/000070-the-fix@{tip}: its work is on main" and logged.by == queues.BY_FORCE
    git(branched, "switch", "fix/000070-the-fix")
    commit(branched, "More (000070)", "more.rs")
    git(branched, "switch", "main")
    queue_check.repos_under.cache_clear()
    item = next(each for each in load(paths).items if each.id == "000070")
    assert "holds commits main lacks" in queue_check.branch_refusal(load(paths), item, branched.parent)
    with pytest.raises(queues.QueueError, match="not merged"):
        load(paths).close("000070")


def test_close_with_merged_logs_the_override_and_closes_160846(paths: queues.Paths, branched: Path, real: None, mail: list[tuple[str, str, str]]) -> None:
    load(paths).close("000070", "squash-merged", ["fix/000070-the-fix"])
    item = next(each for each in load(paths).items if each.id == "000070")
    assert item.status == "done"
    assert any(move.reason.startswith("merged arch:fix/000070-the-fix@") for move in load(paths).moves.of(item.full_id))


def test_a_parent_and_a_twin_id_are_not_refused_160846(paths: queues.Paths, branched: Path, tmp_path: Path) -> None:
    write_item(paths.backlog, "20261203000071", "Kid", "bug, arch, parent-000070, code-todo")
    loaded = load(paths)
    parent = next(each for each in loaded.items if each.id == "000070")
    assert queue_check.branch_refusal(loaded, parent, tmp_path) == ""
    (paths.backlog / "20261203000071-slug.md").unlink()
    write_item(paths.backlog, "20260101000070", "Twin", "bug, arch, publish-done")
    loaded = load(paths)
    assert queue_check.branch_refusal(loaded, next(each for each in loaded.items if each.full_id == "20261203000070"), tmp_path) == ""


def test_an_override_in_one_repo_does_not_pass_the_same_branch_in_another_160846(paths: queues.Paths, branched: Path, tmp_path: Path, real: None, mail: list[tuple[str, str, str]]) -> None:
    other = tmp_path / "miha"
    other.mkdir()
    git(other, "init", "-b", "main")
    commit(other, "start")
    git(other, "tag", "v1")
    git(other, "switch", "-c", "fix/000070-the-fix")
    commit(other, "The fix (000070)", "other.rs")
    git(other, "switch", "main")
    git(branched, "merge", "--ff-only", "fix/000070-the-fix")
    queue_check.repos_under.cache_clear()
    with pytest.raises(queues.QueueError, match="not merged: miha branch fix/000070-the-fix"):
        load(paths).move("000070", "install-todo", "work is on main", True, ["arch:fix/000070-the-fix"])
    with pytest.raises(queues.QueueError, match="a branch of 2 repos"):
        load(paths).move("000070", "install-todo", "work is on main", True, ["fix/000070-the-fix"])
    assert "publish-done" in tags_of(paths, "000070")
