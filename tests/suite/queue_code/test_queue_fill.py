"""
Tests for queue_fill.py: the board fills a free place in a stage itself (074112).
"""

import json
import shutil
import subprocess
import sys
from dataclasses import replace
from datetime import datetime, timedelta
from pathlib  import Path
from typing   import Any

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent / "release" / "user" / "local-reported-scripts"))

import _backlog as backlog      # noqa: E402
import _queue_fill as queue_fill   # noqa: E402
import _queue_retire as queue_retire  # noqa: E402
import _queue_start as queue_start  # noqa: E402
import _queues as queues       # noqa: E402
from test_queues import load, paths, real, run, write_item  # noqa: E402, F401

STAMP = "202612030001{:02d}"


class Board:
    """
    The fakes of one pass: the start, the mail, the clock, and what each was asked.
    """

    def __init__(self, paths: queues.Paths, tmp: Path) -> None:
        self.paths   = paths
        self.tmp     = tmp
        self.started: list[tuple[str, str, str, str, str]] = []
        self.mails:   list[dict[str, Any]] = []
        self.refuse:  dict[str, Exception] = {}  # a start name to what it raises
        self.mailing  = True
        self.tokens   = 0
        self.token    = "tok"
        self.port     = 1234
        self.spaces   = {"arch": tmp / "arch", "macs": tmp / "macs", "miha": tmp / "miha"}
        self.time     = 0.0
        self.step     = 0.0
        self.today    = datetime(2026, 12, 16, 9, 0).astimezone()
        self.gits:    list[list[str]] = []

    def start(self, name: str, role: str, tier: str, microspace: str, task: str, port: int, token: str) -> tuple[str, str]:
        self.time += self.step
        self.started.append((name, role, tier, microspace, task))
        if name in self.refuse:
            raise self.refuse[name]
        return f"{microspace}/{name}", "ok"

    def send(self, address: str, subject: str, body: str, low: bool = False, cc: tuple[str, ...] = (), timeout: float | None = None, urgent: bool = False) -> bool:
        self.mails.append({"to": address, "subject": subject, "body": body, "cc": cc, "urgent": urgent})
        return self.mailing

    def read_token(self) -> str:
        self.tokens += 1
        if isinstance(self.token, Exception):
            raise self.token
        return self.token

    def read_port(self, root: Path) -> int:
        if isinstance(self.port, Exception):
            raise self.port
        return self.port

    def git(self, argv: list[str], **kwargs: Any) -> subprocess.CompletedProcess[str]:
        self.gits.append(argv)
        return subprocess.CompletedProcess(argv, 1 if "check-ignore" in argv else 0, "info/exclude\n" if "rev-parse" in argv else "", "")

    def fill(self, retry: bool = False) -> queue_fill.Fill:
        return queue_fill.Fill(load(self.paths), retry, self.tmp, self.start, self.send, self.read_token, self.read_port, lambda root: self.spaces, self.git, self.clock, queue_fill.DEADLINE, lambda: self.today)

    def clock(self) -> float:
        return self.time

    def pass_(self, retry: bool = False) -> str:
        return self.fill(retry).run()

    def subjects(self) -> list[str]:
        return [mail["subject"] for mail in self.mails]


@pytest.fixture
def board(paths: queues.Paths, tmp_path: Path) -> Board:
    for each in paths.backlog.glob("2026120300000[1-8]-*.md"):
        each.unlink()
    for code in ("arch", "macs", "miha"):
        (tmp_path / code).mkdir()
    return Board(paths, tmp_path)


def on(paths: queues.Paths, *stages: str, limit: str = "2") -> None:
    assert run(paths, "limits", "on") == 0
    for stage in stages:
        assert run(paths, "limit", stage, limit) == 0
        assert run(paths, "fill", stage, "on") == 0


def tags_of(paths: queues.Paths, ident: str) -> str:
    return next(each for each in load(paths).items if each.id == ident).path.read_text(encoding="utf-8").split("tags: [")[1].split("]")[0]


def test_every_stage_has_a_start() -> None:
    assert set(queues.STAGES) == set(queue_fill.STARTS)


def test_a_pass_starts_up_to_the_free_places_and_moves_the_items(board: Board) -> None:
    for number in range(3):
        write_item(board.paths.backlog, STAMP.format(number), f"Item {number}", "imp, arch, analyse-todo")
    on(board.paths, "analyse")
    assert board.pass_() == ""
    started = sorted(board.started)  # the starts run on a thread pool, so their order is the machine's
    assert [each[0] for each in started] == ["bli-000100-analyst", "bli-000101-analyst"]
    assert "analyse-doing" in tags_of(board.paths, "000100") and "analyse-todo" in tags_of(board.paths, "000102")
    assert started[0][1:4] == ("analyst", "medium", "arch")
    assert board.mails == []


def test_a_pass_leaves_nothing_to_do_when_the_stage_is_full(board: Board) -> None:
    write_item(board.paths.backlog, STAMP.format(0), "Doing", "imp, arch, analyse-doing")
    write_item(board.paths.backlog, STAMP.format(1), "Todo", "imp, arch, analyse-todo")
    on(board.paths, "analyse", limit="1")
    board.pass_()
    assert board.started == []


def test_a_stage_with_limits_off_has_no_cap_and_one_with_fill_off_is_skipped(board: Board) -> None:
    write_item(board.paths.backlog, STAMP.format(0), "Todo", "imp, arch, analyse-todo")
    on(board.paths, "analyse")
    assert run(board.paths, "fill", "analyse", "off") == 0
    board.pass_()
    assert board.started == []
    assert run(board.paths, "fill", "analyse", "on") == 0
    assert run(board.paths, "limits", "off") == 0
    board.pass_()
    assert len(board.started) == 1


def test_an_item_a_build_holds_is_skipped(board: Board, monkeypatch: pytest.MonkeyPatch) -> None:
    write_item(board.paths.backlog, STAMP.format(0), "Todo", "imp, arch, analyse-todo")
    on(board.paths, "analyse")
    monkeypatch.setattr(queues.Queues, "building", lambda self, item: True)
    board.pass_()
    assert board.started == []


def test_a_bug_gets_an_investigator_and_a_crossing_design_a_large_designer(board: Board) -> None:
    write_item(board.paths.backlog, STAMP.format(0), "Bug", "bug, arch, analyse-todo")
    write_item(board.paths.backlog, STAMP.format(1), "Cross", "imp, arch, crossing, design-todo")
    on(board.paths, "analyse", "design")
    board.pass_()
    by_name = {each[0]: each for each in board.started}
    assert by_name["bli-000100-investigator"][1] == "investigator"
    assert by_name["bli-000101-designer"][2] == "large"


def test_the_brief_says_the_item_is_in_doing_and_names_the_item_and_coordinator(board: Board) -> None:
    write_item(board.paths.backlog, STAMP.format(0), "Plain", "imp, arch, design-todo")
    on(board.paths, "design")
    board.pass_()
    task = board.started[0][4]
    assert "design-doing" in task and "never run `stage-move start`" in task and "000100" in task
    assert "stage-move pass 000100" in task and queues.RECIPIENTS["design"] in task


@pytest.fixture
def filing(board: Board, monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """
    053826: `split` files its children through pbl-tools, which the tests lack; this writes each child as an item file instead.
    """
    filed: list[str] = []

    def file_child(self: queues.Queues, title: str, priority: str, tags: str) -> Path:
        stamp = f"2026120300{900 + len(filed):04d}"
        filed.append(stamp[-6:])
        write_item(board.paths.backlog, stamp, title, tags.replace(" ", ", "), priority=priority)
        return board.paths.backlog / f"{stamp}-slug.md"

    monkeypatch.setattr(queues.Queues, "_file_child", file_child)
    return filed


def test_a_repo_stage_fills_an_item_of_one_repo(board: Board) -> None:
    write_item(board.paths.backlog, STAMP.format(0), "Sole", "imp, macs, code-todo")
    write_item(board.paths.backlog, STAMP.format(1), "Sole and wow", "imp, miha, wow, code-todo")
    on(board.paths, "code")
    board.pass_()
    assert sorted((each[0], each[3]) for each in board.started) == [("bli-000100-engineer", "macs"), ("bli-000101-engineer", "miha")]
    assert any(argv[:4] == ["git", "-C", str(board.tmp / "macs"), "worktree"] and "worktrees/bli-000100-engineer" in argv for argv in board.gits)


def test_an_item_of_several_repos_is_split_and_each_child_started_in_the_same_pass(board: Board, filing: list[str]) -> None:
    write_item(board.paths.backlog, STAMP.format(0), "Several", "imp, macs, miha, code-todo")
    on(board.paths, "code")
    assert board.pass_() == ""
    assert len(filing) == 2
    assert sorted((each[0], each[3]) for each in board.started) == [(f"bli-{filing[0]}-engineer", "macs"), (f"bli-{filing[1]}-engineer", "miha")]
    first = next(board.paths.backlog.glob(f"*{filing[0]}-slug.md")).read_text(encoding="utf-8")
    assert "Siblings: [" in first and "(miha)" in first and "Code reviewer: read the siblings' branches" in first
    assert "parent-000100" in first
    assert "Child (macs): [" in next(board.paths.backlog.glob("*000100-slug.md")).read_text(encoding="utf-8")


def test_a_child_at_code_is_started(board: Board) -> None:
    write_item(board.paths.backlog, STAMP.format(0), "Parent", "imp, macs, miha, code-todo")
    write_item(board.paths.backlog, STAMP.format(1), "Child", "imp, macs, parent-000100, code-todo")
    on(board.paths, "code")
    board.pass_()
    assert [(each[0], each[3]) for each in board.started] == [("bli-000101-engineer", "macs")]


def test_an_item_tagged_all_is_neither_split_nor_started(board: Board, filing: list[str]) -> None:
    write_item(board.paths.backlog, STAMP.format(0), "Everywhere", "imp, all, macs, code-todo")
    on(board.paths, "code")
    board.pass_()
    assert board.started == [] and filing == []


def test_an_item_tagged_by_hand_is_neither_split_nor_started(board: Board, filing: list[str]) -> None:
    write_item(board.paths.backlog, STAMP.format(0), "Joined", "imp, by-hand, macs, miha, code-todo")
    write_item(board.paths.backlog, STAMP.format(1), "Held", "imp, by-hand, macs, code-todo")
    on(board.paths, "code")
    board.pass_()
    assert board.started == [] and filing == []


def held_mails(board: Board) -> list[dict[str, Any]]:
    return [mail for mail in board.mails if "by-hand item" in mail["subject"] and "free place" in mail["subject"]]


def test_a_by_hand_item_at_the_head_with_a_free_place_mails_coord_code_once_and_the_item_below_starts(board: Board) -> None:
    write_item(board.paths.backlog, STAMP.format(0), "Head", "imp, by-hand, macs, code-todo", priority="immediate")
    write_item(board.paths.backlog, STAMP.format(1), "Below", "imp, macs, code-todo")
    on(board.paths, "code")
    board.pass_()
    assert [each[0] for each in board.started] == ["bli-000101-engineer"]
    [mail] = held_mails(board)
    assert mail["to"] == queues.RECIPIENTS["code"] and not mail["urgent"] and "stage-move start ID" in mail["body"] and "000100" in mail["body"] and "--force" not in mail["body"]
    board.pass_()
    assert len(held_mails(board)) == 1


def test_a_by_hand_item_gets_no_mail_when_the_stage_is_full_or_a_start_takes_the_last_place(board: Board) -> None:
    write_item(board.paths.backlog, STAMP.format(0), "Doing", "imp, macs, code-doing")
    write_item(board.paths.backlog, STAMP.format(1), "Start", "imp, macs, code-todo", priority="immediate")
    write_item(board.paths.backlog, STAMP.format(2), "Held", "imp, by-hand, macs, code-todo")
    on(board.paths, "code")
    board.pass_()
    assert held_mails(board) == []


def test_with_no_cap_a_by_hand_item_is_mailed(board: Board) -> None:
    write_item(board.paths.backlog, STAMP.format(0), "Held", "imp, by-hand, macs, code-todo")
    on(board.paths, "code")
    assert run(board.paths, "limits", "off") == 0
    board.pass_()
    assert len(held_mails(board)) == 1


def test_a_stage_full_of_doing_items_gives_a_by_hand_item_no_mail(board: Board) -> None:
    write_item(board.paths.backlog, STAMP.format(0), "Doing", "imp, macs, code-doing")
    write_item(board.paths.backlog, STAMP.format(1), "Held", "imp, by-hand, macs, code-todo")
    on(board.paths, "code", limit="1")
    board.pass_()
    assert held_mails(board) == []


def test_no_mail_for_an_unsplit_item(board: Board) -> None:
    write_item(board.paths.backlog, STAMP.format(0), "Unsplit", "imp, macs, miha, code-todo")
    on(board.paths, "code", limit="3")
    board.pass_()
    assert held_mails(board) == []


def test_a_building_by_hand_item_gets_no_mail_but_the_same_set_up_without_building_does(board: Board, monkeypatch: pytest.MonkeyPatch) -> None:
    write_item(board.paths.backlog, STAMP.format(0), "Held", "imp, by-hand, macs, code-todo")
    on(board.paths, "code")
    monkeypatch.setattr(queues.Queues, "building", lambda self, item: True)
    board.pass_()
    assert held_mails(board) == []
    monkeypatch.undo()
    board.pass_()
    assert len(held_mails(board)) == 1


def save_record(board: Board, ident: str, **fields: Any) -> None:
    item = next(each for each in load(board.paths).items if each.id == ident)
    queue_fill.State({item.full_id: queue_fill.Record("code", "", **fields)}).to_path(board.paths.out / queue_fill.STATE_FILE)


def test_a_by_hand_item_out_of_tries_gets_no_mail(board: Board) -> None:
    write_item(board.paths.backlog, STAMP.format(0), "Held", "imp, by-hand, macs, code-todo")
    on(board.paths, "code")
    save_record(board, "000100", tries=queue_fill.TRIES)
    board.pass_()
    assert held_mails(board) == []


def test_a_by_hand_item_whose_failed_start_was_mailed_still_gets_its_notice(board: Board) -> None:
    write_item(board.paths.backlog, STAMP.format(0), "Held", "imp, by-hand, macs, code-todo")
    on(board.paths, "code")
    save_record(board, "000100", tries=1, mailed=True)
    board.pass_()
    assert len(held_mails(board)) == 1


def test_a_by_hand_item_below_a_start_that_takes_the_only_place_gets_no_mail(board: Board) -> None:
    write_item(board.paths.backlog, STAMP.format(0), "Start", "imp, macs, code-todo", priority="immediate")
    write_item(board.paths.backlog, STAMP.format(1), "Held", "imp, by-hand, macs, code-todo")
    on(board.paths, "code", limit="1")
    board.pass_()
    assert held_mails(board) == []


def test_the_mail_is_sent_after_the_lock_is_released(board: Board) -> None:
    write_item(board.paths.backlog, STAMP.format(0), "Held", "imp, by-hand, macs, code-todo")
    on(board.paths, "code")
    fill  = board.fill()
    state = {}

    def send(address: str, subject: str, body: str, **kwargs: Any) -> bool:
        with fill.queues.lock():  # would hang if pick() still held it
            state["free"] = True
        return True

    fill.mail = send
    fill.one_pass()
    assert state == {"free": True}


def test_by_hand_keeps_its_place_in_the_tag_order() -> None:
    assert backlog.order_tags(["macs", "code-todo", "by-hand", "crossing", "imp"]) == ["imp", "crossing", "by-hand", "macs", "code-todo"]


def test_an_item_of_several_repos_at_review_code_is_not_started(board: Board, filing: list[str]) -> None:
    write_item(board.paths.backlog, STAMP.format(0), "Several", "imp, macs, miha, review-code-todo")
    on(board.paths, "review-code")
    board.pass_()
    assert board.started == [] and filing == []


def test_nothing_is_split_when_fill_is_off_for_code(board: Board, filing: list[str]) -> None:
    write_item(board.paths.backlog, STAMP.format(0), "Several", "imp, macs, miha, code-todo")
    on(board.paths, "code")
    assert run(board.paths, "fill", "code", "off") == 0
    board.pass_()
    assert board.started == [] and filing == []


@pytest.mark.parametrize("error", [queues.QueueError, backlog.BacklogError])
def test_a_split_that_fails_is_a_line_and_the_other_picks_still_start(board: Board, monkeypatch: pytest.MonkeyPatch, error: type[Exception]) -> None:
    write_item(board.paths.backlog, STAMP.format(0), "Several", "imp, macs, miha, code-todo")
    write_item(board.paths.backlog, STAMP.format(1), "Sole", "imp, macs, code-todo")

    def refuse(self: queues.Queues, ident: str, repos: Any) -> str:
        raise error("no pbl-tools")

    monkeypatch.setattr(queues.Queues, "split", refuse)
    on(board.paths, "code")
    out = board.pass_()
    assert out == "000100: not split (no pbl-tools); retry with queues.py split 000100 macs miha, or start it by hand or tag it by-hand\n"
    assert [each[0] for each in board.started] == ["bli-000101-engineer"]


def test_an_item_that_left_code_todo_before_its_split_is_left_alone(board: Board, monkeypatch: pytest.MonkeyPatch, filing: list[str]) -> None:
    write_item(board.paths.backlog, STAMP.format(0), "Several", "imp, macs, miha, code-todo")
    on(board.paths, "code")
    fill = board.fill()
    real_reloaded = queues.Queues.reloaded
    calls = []

    def reloaded(self: queues.Queues) -> queues.Queues:
        calls.append(1)
        fresh = real_reloaded(self)
        if len(calls) == 2:
            (board.paths.backlog / f"{STAMP.format(0)}-slug.md").write_text((board.paths.backlog / f"{STAMP.format(0)}-slug.md").read_text(encoding="utf-8").replace("code-todo", "code-doing"), encoding="utf-8")
            return real_reloaded(self)
        return fresh

    monkeypatch.setattr(queues.Queues, "reloaded", reloaded)
    lines: list[str] = []
    fill.divide(lines)
    assert filing == [] and lines == []


def test_the_engineers_worktree_is_kept_when_it_exists(board: Board) -> None:
    write_item(board.paths.backlog, STAMP.format(0), "Sole", "imp, macs, code-todo")
    (board.tmp / "macs" / "worktrees" / "bli-000100-engineer").mkdir(parents=True)
    on(board.paths, "code")
    board.pass_()
    assert board.gits == [] and len(board.started) == 1


def test_a_worktree_gets_the_exclude_line_in_a_real_repo(board: Board) -> None:
    repo = board.tmp / "macs"
    for argv in (["git", "init", "-q", "-b", "main"], ["git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "--allow-empty", "-m", "x"]):
        subprocess.run(argv, cwd=repo, check=True, capture_output=True)
    write_item(board.paths.backlog, STAMP.format(0), "Sole", "imp, macs, code-todo")
    on(board.paths, "code")
    fill = board.fill()
    fill.git = None
    assert fill.run() == ""
    assert "/worktrees/" in (repo / ".git" / "info" / "exclude").read_text(encoding="utf-8")
    assert (repo / "worktrees" / "bli-000100-engineer").is_dir()


def test_a_worktree_failure_counts_a_try_and_mails_the_coordinator_once(board: Board) -> None:
    write_item(board.paths.backlog, STAMP.format(0), "Sole", "imp, macs, code-todo")
    on(board.paths, "code")
    board.git = lambda argv, **kwargs: subprocess.CompletedProcess(argv, 128, "", "fatal: no main")  # type: ignore[method-assign, assignment]
    for _ in range(5):
        board.pass_()
    assert board.started == [] and board.subjects() == ["000100 code: fill could not start its agent"]
    assert board.mails[0]["urgent"] and board.mails[0]["to"] == queues.RECIPIENTS["code"]


def test_a_taken_name_with_no_pending_record_mails_the_brief_and_moves(board: Board) -> None:
    write_item(board.paths.backlog, STAMP.format(0), "Todo", "imp, arch, design-todo")
    on(board.paths, "design")
    board.refuse["bli-000100-designer"] = queue_start.Refused("taken", "name-taken")
    board.pass_()
    assert "design-doing" in tags_of(board.paths, "000100")
    assert board.mails[0]["to"] == "arch/bli-000100-designer" and board.mails[0]["cc"] == (queues.RECIPIENTS["design"],)
    assert board.mails[0]["subject"] == "000100 design: new round, the board has moved it to doing"
    assert board.mails[0]["body"].split("\n")[0] == f"New round: the board moved 000100 to design-doing at {board.today.isoformat(timespec='seconds')}. Any verdict you gave this item earlier is out of date. Do this stage's work again from the item's current state." and "verdict you gave this item earlier is out of date" in board.mails[0]["body"]


def test_a_heavy_stage_brief_says_wait_for_a_slot_and_never_doing(board: Board) -> None:
    write_item(board.paths.backlog, STAMP.format(0), "Todo", "imp, arch, build-release-todo")
    on(board.paths, "build-release")
    board.refuse["bli-000100-publisher"] = queue_start.Refused("taken", "name-taken")
    board.pass_()
    mails = [mail for mail in board.mails if mail["to"] == "arch/bli-000100-publisher"]
    assert mails and mails[0]["body"].split("\n")[0].startswith(f"New round: the board told you to wait for a slot in build-release-todo at {board.today.isoformat(timespec='seconds')}. Any verdict")
    assert "build-release-doing" not in mails[0]["body"].split("\n")[0] and "told it to wait for a slot in todo" in mails[0]["subject"]


def test_a_taken_name_with_a_pending_record_only_moves(board: Board) -> None:
    write_item(board.paths.backlog, STAMP.format(0), "Todo", "imp, arch, design-todo")
    on(board.paths, "design")
    board.refuse["bli-000100-designer"] = queue_start.Refused("timed out", queue_start.TIMED_OUT)
    board.pass_()
    assert "design-todo" in tags_of(board.paths, "000100")
    board.refuse["bli-000100-designer"] = queue_start.Refused("taken", "name-taken")
    board.pass_()
    assert "design-doing" in tags_of(board.paths, "000100")
    [mail] = board.mails
    assert mail["to"] == "arch/bli-000100-designer" and mail["cc"] == (queues.RECIPIENTS["design"],)
    assert mail["body"].startswith("The board has moved 000100 to design-doing; if you are already on it, carry on.") and "New round" not in mail["body"] and "out of date" not in mail["body"]


def test_a_timeout_keeps_the_start_pending_and_counts_no_try(board: Board) -> None:
    write_item(board.paths.backlog, STAMP.format(0), "Todo", "imp, arch, design-todo")
    on(board.paths, "design")
    board.refuse["bli-000100-designer"] = queue_start.Refused("504", queue_start.TIMED_OUT)
    for _ in range(5):
        board.pass_()
    state = queue_fill.State.from_path(board.paths.out / queue_fill.STATE_FILE)
    assert state.items["20261203000100"].pending and state.items["20261203000100"].tries == 0 and board.mails == []


def test_a_per_item_refusal_counts_tries_up_to_the_limit_and_mails_once(board: Board) -> None:
    write_item(board.paths.backlog, STAMP.format(0), "Todo", "imp, arch, design-todo")
    on(board.paths, "design")
    board.refuse["bli-000100-designer"] = queue_start.Refused("bad provider", "bad-provider")
    for _ in range(6):
        board.pass_()
    assert len(board.started) == queue_fill.TRIES
    assert board.subjects() == ["000100 design: fill could not start its agent"]
    assert queue_fill.State.from_path(board.paths.out / queue_fill.STATE_FILE).items["20261203000100"].tries == queue_fill.TRIES


def test_a_move_of_the_item_resets_its_tries(board: Board) -> None:
    write_item(board.paths.backlog, STAMP.format(0), "Todo", "imp, arch, design-todo")
    on(board.paths, "design")
    board.refuse["bli-000100-designer"] = queue_start.Refused("bad", "bad-model")
    for _ in range(3):
        board.pass_()
    assert queue_fill.State.from_path(board.paths.out / queue_fill.STATE_FILE).items["20261203000100"].tries == 3
    board.refuse.clear()
    board.pass_()
    assert len(board.started) == 3
    load(board.paths).start("000100")
    board.pass_()
    assert queue_fill.State.from_path(board.paths.out / queue_fill.STATE_FILE).items == {}


def test_an_outage_is_mailed_once_to_each_coordinator_and_ended_once(board: Board) -> None:
    write_item(board.paths.backlog, STAMP.format(0), "Todo", "imp, arch, design-todo")
    on(board.paths, "design")
    board.port = queue_start.Refused("no port", queue_start.NO_PORT)
    for _ in range(3):
        board.pass_()
    assert board.subjects() == ["fill: the board can't start agents (no-port)"] and board.mails[0]["urgent"]
    assert queue_fill.State.from_path(board.paths.out / queue_fill.STATE_FILE).items["20261203000100"].tries == 0
    board.port = 1234
    board.pass_()
    board.pass_()
    assert board.subjects()[1:] == ["fill works again"]


def test_a_shared_refusal_from_a_start_ends_the_pass_and_counts_no_try(board: Board) -> None:
    for number in range(2):
        write_item(board.paths.backlog, STAMP.format(number), f"Item {number}", "imp, arch, design-todo")
    on(board.paths, "design", limit="1")
    board.refuse["bli-000100-designer"] = queue_start.Refused("refused", queue_start.NO_STREAM)
    board.pass_()
    assert board.subjects() == ["fill: the board can't start agents (no-stream)"]
    assert all(record.tries == 0 for record in queue_fill.State.from_path(board.paths.out / queue_fill.STATE_FILE).items.values())


def test_a_keychain_failure_is_checked_at_most_hourly_and_retry_forces_it(board: Board) -> None:
    write_item(board.paths.backlog, STAMP.format(0), "Todo", "imp, arch, design-todo")
    on(board.paths, "design")
    board.token = queue_start.Refused("no token", queue_start.NO_TOKEN)  # type: ignore[assignment]
    board.pass_()
    board.pass_()
    assert board.tokens == 1
    board.pass_(retry=True)
    assert board.tokens == 2
    board.today += timedelta(hours=2)
    board.pass_()
    assert board.tokens == 3 and len(board.subjects()) == 1


def test_an_empty_microspace_map_is_a_shared_outage_with_no_tries(board: Board) -> None:
    write_item(board.paths.backlog, STAMP.format(0), "Sole", "imp, macs, code-todo")
    on(board.paths, "code")
    board.spaces = {}
    board.pass_()
    assert board.started == [] and board.subjects() == ["fill: the board can't start agents (no-map)"]
    assert queue_fill.State.from_path(board.paths.out / queue_fill.STATE_FILE).items["20261203000100"].tries == 0


def test_a_full_microspace_is_skipped_for_the_pass_with_no_try_and_one_mail(board: Board) -> None:
    for number, code in enumerate(("macs", "macs", "miha")):
        write_item(board.paths.backlog, STAMP.format(number), f"Item {number}", f"imp, {code}, code-todo")
    on(board.paths, "code", limit="3")
    board.refuse["bli-000100-engineer"] = queue_start.Refused("full", "microspace-full")
    board.refuse["bli-000101-engineer"] = queue_start.Refused("full", "microspace-full")
    board.pass_()
    board.pass_()
    assert "code-doing" in tags_of(board.paths, "000102")
    assert sum(subject == "fill: macs refuses starts" for subject in board.subjects()) == 1
    assert all(record.tries == 0 for record in queue_fill.State.from_path(board.paths.out / queue_fill.STATE_FILE).items.values())


def test_no_start_begins_after_the_deadline_and_the_rest_wait_with_no_try(board: Board) -> None:
    for number in range(3):
        write_item(board.paths.backlog, STAMP.format(number), f"Item {number}", "imp, arch, design-todo")
    on(board.paths, "design", limit="3")
    board.time = queue_fill.DEADLINE + 1
    board.pass_()
    assert board.started == [] and "design-todo" in tags_of(board.paths, "000102")
    assert all(record.tries == 0 for record in queue_fill.State.from_path(board.paths.out / queue_fill.STATE_FILE).items.values())


def test_a_move_refused_after_a_start_mails_the_new_agent_to_stop_and_the_coordinator(board: Board, monkeypatch: pytest.MonkeyPatch) -> None:
    write_item(board.paths.backlog, STAMP.format(0), "Todo", "imp, arch, design-todo")
    on(board.paths, "design")

    def refuse(self: queues.Queues, ident: str, note: str = "", by: str = "") -> str:
        raise queues.QueueError("the stage is full")

    monkeypatch.setattr(queues.Queues, "start", refuse)
    board.pass_()
    assert [mail["to"] for mail in board.mails] == ["arch/bli-000100-designer", queues.RECIPIENTS["design"]]


def test_a_failed_mail_is_the_only_thing_a_pass_prints(board: Board) -> None:
    write_item(board.paths.backlog, STAMP.format(0), "Todo", "imp, arch, design-todo")
    on(board.paths, "design")
    board.port = queue_start.Refused("no port", queue_start.NO_PORT)
    board.mailing = False
    assert "mail to" in board.pass_()


def test_the_review_brief_names_the_doer_from_the_plan(board: Board) -> None:
    write_item(board.paths.backlog, STAMP.format(0), "Todo", "imp, arch, review-design-todo", plan=("designed by arch/bli-000100-designer",))
    on(board.paths, "review-design")
    board.pass_()
    assert "arch/bli-000100-designer" in board.started[0][4] and board.started[0][2] == "large"


def test_the_state_file_is_dropped_for_an_item_that_moved_on(board: Board) -> None:
    write_item(board.paths.backlog, STAMP.format(0), "Todo", "imp, arch, design-todo")
    on(board.paths, "design")
    board.refuse["bli-000100-designer"] = queue_start.Refused("504", queue_start.TIMED_OUT)
    board.pass_()
    load(board.paths).start("000100")
    board.refuse.clear()
    board.pass_()
    assert queue_fill.State.from_path(board.paths.out / queue_fill.STATE_FILE).items == {}


def test_a_broken_state_file_reads_as_empty(tmp_path: Path) -> None:
    path = tmp_path / "fill.json"
    path.write_text("{not json", encoding="utf-8")
    assert queue_fill.State.from_path(path) == queue_fill.State()


def test_each_stage_fills_its_own_doing_while_the_next_todo_is_full_232238(board: Board) -> None:
    write_item(board.paths.backlog, STAMP.format(0), "Review", "imp, macs, review-code-todo")
    write_item(board.paths.backlog, STAMP.format(1), "Code", "imp, macs, code-todo")
    on(board.paths, "code", "review-code", limit="1")
    board.pass_()
    assert sorted(each[0] for each in board.started) == ["bli-000100-code-reviewer", "bli-000101-engineer"]
    assert "review-code-doing" in tags_of(board.paths, "000100") and "code-doing" in tags_of(board.paths, "000101")


def test_a_heavy_stage_place_is_held_by_the_item_in_doing(board: Board) -> None:
    write_item(board.paths.backlog, STAMP.format(0), "Building", "imp, macs, build-test-doing")
    write_item(board.paths.backlog, STAMP.format(1), "Waiting", "imp, macs, build-test-todo")
    board.paths.builds.write_text(json.dumps({"claims": [{"item": "000100", "state": "waiting"}]}), encoding="utf-8")
    on(board.paths, "build-test", limit="1")
    board.pass_()
    assert board.started == []


@pytest.mark.parametrize("retry", [False, True])
def test_a_sandboxed_pass_refuses_and_writes_nothing(board: Board, monkeypatch: pytest.MonkeyPatch, retry: bool) -> None:
    write_item(board.paths.backlog, STAMP.format(0), "Todo", "imp, arch, design-todo")
    on(board.paths, "design")
    monkeypatch.setattr(queue_start, "sandboxed", lambda: True)
    state  = board.paths.out / queue_fill.STATE_FILE
    before = state.read_text(encoding="utf-8") if state.exists() else None
    with pytest.raises(queues.QueueError, match="sandbox"):
        queue_fill.Fill(load(board.paths), retry, board.tmp, board.start, board.send).run()
    assert (state.read_text(encoding="utf-8") if state.exists() else None) == before
    assert board.mails == [] and board.started == []


def test_a_host_pass_starts_agents_after_a_sandboxed_refusal(board: Board, monkeypatch: pytest.MonkeyPatch) -> None:
    write_item(board.paths.backlog, STAMP.format(0), "Todo", "imp, arch, design-todo")
    on(board.paths, "design")
    monkeypatch.setattr(queue_start, "sandboxed", lambda: True)
    with pytest.raises(queues.QueueError):
        queue_fill.Fill(load(board.paths), False, board.tmp, board.start, board.send).run()
    monkeypatch.setattr(queue_start, "sandboxed", lambda: False)
    board.pass_()
    assert board.started != []


def test_a_host_keychain_failure_is_still_recorded(board: Board, monkeypatch: pytest.MonkeyPatch) -> None:
    write_item(board.paths.backlog, STAMP.format(0), "Todo", "imp, arch, design-todo")
    on(board.paths, "design")
    monkeypatch.setattr(queue_start, "sandboxed", lambda: False)
    board.token = queue_start.Refused("no token", queue_start.NO_TOKEN)  # type: ignore[assignment]
    board.pass_()
    assert board.subjects() == ["fill: the board can't start agents (no-token)"]


def test_a_token_hook_skips_the_sandbox_guard(board: Board, monkeypatch: pytest.MonkeyPatch) -> None:
    write_item(board.paths.backlog, STAMP.format(0), "Todo", "imp, arch, design-todo")
    on(board.paths, "design")
    monkeypatch.setattr(queue_start, "sandboxed", lambda: True)
    board.pass_()
    assert board.started != []


def test_sandboxed_answers_a_bool() -> None:
    assert isinstance(queue_start.sandboxed(), bool)


def test_a_pass_with_nothing_to_do_prints_nothing_and_exits_0(paths: queues.Paths, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(queue_start, "sandboxed", lambda: False)
    assert run(paths, "fill") == 0
    assert capsys.readouterr().out == ""


def test_no_start_begins_when_the_worktree_step_passes_the_deadline(board: Board) -> None:
    write_item(board.paths.backlog, STAMP.format(0), "Sole", "imp, macs, code-todo")
    on(board.paths, "code")

    plain = board.git

    def slow(argv: list[str], **kwargs: Any) -> subprocess.CompletedProcess[str]:
        board.time = queue_fill.DEADLINE + 1
        return plain(argv)

    board.git = slow  # type: ignore[method-assign, assignment]
    board.pass_()
    assert board.started == [] and "code-todo" in tags_of(board.paths, "000100")
    assert all(record.tries == 0 for record in queue_fill.State.from_path(board.paths.out / queue_fill.STATE_FILE).items.values())


def test_a_taken_name_whose_move_is_refused_briefs_nobody(board: Board, monkeypatch: pytest.MonkeyPatch) -> None:
    write_item(board.paths.backlog, STAMP.format(0), "Todo", "imp, arch, design-todo")
    on(board.paths, "design")
    board.refuse["bli-000100-designer"] = queue_start.Refused("taken", "name-taken")

    def refuse(self: queues.Queues, ident: str, note: str = "", by: str = "") -> str:
        raise queues.QueueError("the stage is full")

    monkeypatch.setattr(queues.Queues, "start", refuse)
    board.pass_()
    assert [mail["to"] for mail in board.mails] == [queues.RECIPIENTS["design"]]


def test_a_second_run_while_a_pass_holds_the_lock_says_so_and_does_nothing(board: Board) -> None:
    import fcntl
    write_item(board.paths.backlog, STAMP.format(0), "Todo", "imp, arch, design-todo")
    on(board.paths, "design")
    board.paths.out.mkdir(parents=True, exist_ok=True)
    with (board.paths.out / queue_fill.PASS_LOCK).open("a", encoding="utf-8") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        assert board.pass_() == "a pass is running\n"
    assert board.started == [] and "design-todo" in tags_of(board.paths, "000100")
    assert board.pass_() == "" and len(board.started) == 1


def test_a_failed_spell_mail_is_reported(board: Board) -> None:
    write_item(board.paths.backlog, STAMP.format(0), "Sole", "imp, macs, code-todo")
    on(board.paths, "code")
    board.refuse["bli-000100-engineer"] = queue_start.Refused("full", "microspace-full")
    board.mailing = False
    assert "mail to" in board.pass_()


def test_a_review_start_is_not_judged_by_the_fill_callers_moves(board: Board, monkeypatch: pytest.MonkeyPatch) -> None:
    write_item(board.paths.backlog, STAMP.format(0), "Todo", "imp, arch, review-design-todo")
    on(board.paths, "review-design")
    load(board.paths).moves.append(queues.Move("2026-12-17T12:00:00+08:00", "20261203000100", "design-todo", "design-doing", "2026-12-12-223501+0800-coord-code", queues.BY_FILL))
    monkeypatch.setenv("MICA_AGENT", "2026-12-12-223501+0800-coord-code")
    board.pass_()
    assert [each[0] for each in board.started] == ["bli-000100-design-reviewer"] and "review-design-doing" in tags_of(board.paths, "000100")


def test_a_review_pick_whose_agent_did_the_work_starts_nothing_and_counts_a_try(board: Board, monkeypatch: pytest.MonkeyPatch) -> None:
    # 015748: no item agent of a review role counts as a doer any more, so the doer is made by hand
    monkeypatch.setattr(queues, "role_ok", lambda role, queue: True)
    write_item(board.paths.backlog, STAMP.format(0), "Todo", "imp, arch, review-design-todo")
    on(board.paths, "review-design")
    load(board.paths).moves.append(queues.Move("2026-12-17T12:00:00+08:00", "20261203000100", "design-todo", "design-doing", "2026-12-12-223501+0800-bli-000100-design-reviewer", queues.BY_STAGE_MOVE))
    board.pass_()
    assert board.started == [] and "review-design-todo" in tags_of(board.paths, "000100")
    assert board.subjects() == ["000100 review-design: fill could not start its agent"] and board.mails[0]["urgent"]


def test_a_refused_lock_leaves_the_marker_for_the_holder(board: Board) -> None:
    import fcntl
    board.paths.out.mkdir(parents=True, exist_ok=True)
    with (board.paths.out / queue_fill.PASS_LOCK).open("a", encoding="utf-8") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        assert board.pass_() == "a pass is running\n"
    assert (board.paths.out / queue_fill.AGAIN).exists()


def test_the_holder_runs_once_more_when_the_marker_is_there_after_its_release(board: Board, monkeypatch: pytest.MonkeyPatch) -> None:
    runs: list[int] = []

    def one(self: queue_fill.Fill) -> str:
        runs.append(1)
        if len(runs) == 1:  # a caller finds the lock held and leaves the marker
            (self.path.with_name(queue_fill.AGAIN)).write_text("", encoding="utf-8")
        return ""

    monkeypatch.setattr(queue_fill.Fill, "one_pass", one)
    assert board.pass_(retry=True) == "" and len(runs) == 2
    assert not (board.paths.out / queue_fill.AGAIN).exists() and not queues.FILLING


def test_no_pass_begins_after_the_deadline_and_the_marker_stays(board: Board, monkeypatch: pytest.MonkeyPatch) -> None:
    runs: list[int] = []

    def one(self: queue_fill.Fill) -> str:
        runs.append(1)
        board.time = queue_fill.DEADLINE + 1
        self.path.with_name(queue_fill.AGAIN).write_text("", encoding="utf-8")
        return ""

    monkeypatch.setattr(queue_fill.Fill, "one_pass", one)
    board.pass_()
    assert len(runs) == 1 and (board.paths.out / queue_fill.AGAIN).exists()


def test_no_pass_begins_when_the_deadline_is_already_past_and_the_marker_stays(board: Board, monkeypatch: pytest.MonkeyPatch) -> None:
    runs: list[int] = []
    monkeypatch.setattr(queue_fill.Fill, "one_pass", lambda self: runs.append(1) or "")
    board.time = queue_fill.DEADLINE + 1
    assert board.pass_() == ""
    assert runs == [] and (board.paths.out / queue_fill.AGAIN).exists()


def test_the_default_deadline_counts_from_the_process_start(board: Board) -> None:
    fill = board.fill()
    fill.deadline = None
    assert fill.limit == queues.STARTED + queue_fill.DEADLINE


AGENT_STAGES = ("review-test", "build-release", "publish")


def test_a_ready_item_at_review_test_build_release_and_publish_gets_its_agent(board: Board) -> None:
    for number, stage in enumerate(AGENT_STAGES):
        write_item(board.paths.backlog, STAMP.format(number), f"Item {number}", f"imp, arch, {stage}-todo")
    on(board.paths, *AGENT_STAGES)
    board.pass_()
    assert sorted(each[:3] for each in board.started) == sorted([("bli-000100-test-reviewer", "test-reviewer", ""), ("bli-000101-publisher", "publisher", ""), ("bli-000102-publisher", "publisher", "")])
    assert all(f"{stage}-{'todo' if stage == 'build-release' else 'doing'}" in tags_of(board.paths, f"00010{number}") for number, stage in enumerate(AGENT_STAGES))


def test_a_build_release_start_mails_the_coordinator_a_copy_and_the_others_mail_none(board: Board) -> None:
    for number, stage in enumerate(AGENT_STAGES):
        write_item(board.paths.backlog, STAMP.format(number), f"Item {number}", f"imp, arch, {stage}-todo")
    on(board.paths, *AGENT_STAGES)
    board.pass_()
    assert [(mail["to"], mail["subject"]) for mail in board.mails] == [("arch/coord-release", "000101 build-release: the board has started arch/bli-000101-publisher")]
    assert "build its release" in board.mails[0]["body"]


def test_a_build_release_start_never_moves_the_item_so_no_move_can_fail(board: Board, monkeypatch: pytest.MonkeyPatch) -> None:
    write_item(board.paths.backlog, STAMP.format(0), "Todo", "imp, arch, build-release-todo")
    on(board.paths, "build-release")

    def refuse(self: queues.Queues, *args: Any, **kwargs: Any) -> str:
        raise queues.QueueError("no")

    monkeypatch.setattr(queues.Queues, "start", refuse)
    board.pass_()
    assert board.subjects() == ["000100 build-release: the board has started arch/bli-000100-publisher"] and "build-release-todo" in tags_of(board.paths, "000100")


def test_a_build_release_start_that_timed_out_sends_its_copy_once_when_next_taken(board: Board) -> None:
    write_item(board.paths.backlog, STAMP.format(0), "Todo", "imp, arch, build-release-todo")
    on(board.paths, "build-release")
    board.refuse["bli-000100-publisher"] = queue_start.Refused("504", queue_start.TIMED_OUT)
    board.pass_()
    board.refuse["bli-000100-publisher"] = queue_start.Refused("taken", "name-taken")
    board.pass_()
    assert [mail["to"] for mail in board.mails] == ["arch/bli-000100-publisher", "arch/coord-release"] and "build-release-todo" in tags_of(board.paths, "000100")
    assert board.mails[0]["body"].startswith("The board has told you to wait for a slot in build-release-todo; if you are already on it, carry on.") and board.mails[0]["cc"] == (queues.RECIPIENTS["build-release"],)
    assert board.mails[1]["subject"] == "000100 build-release: the board has started arch/bli-000100-publisher"


def test_an_existing_publisher_is_briefed_at_publish(board: Board) -> None:
    write_item(board.paths.backlog, STAMP.format(0), "Todo", "imp, arch, publish-todo")
    on(board.paths, "publish")
    board.refuse["bli-000100-publisher"] = queue_start.Refused("taken", "name-taken")
    board.pass_()
    assert board.mails[0]["to"] == "arch/bli-000100-publisher" and board.mails[0]["cc"] == ("arch/coord-release",)


def open_install(board: Board, *numbers: int) -> None:
    for number in numbers:
        write_item(board.paths.backlog, STAMP.format(number), f"Item {number}", "imp, arch, install-todo")
    assert run(board.paths, "entrance", "install", "high") == 0
    on(board.paths, "install")


def test_install_runs_one_batch_start_briefs_the_coordinator_once_and_starts_nobody(board: Board, monkeypatch: pytest.MonkeyPatch) -> None:
    open_install(board, 0, 1, 2)
    monkeypatch.setattr(queues.Queues, "install_refusal", lambda self, item, merged=None: "not published" if item.id == "000102" else "")
    board.pass_()
    assert board.started == [] and board.tokens == 0
    assert "install-doing" in tags_of(board.paths, "000100") and "install-doing" in tags_of(board.paths, "000101") and "install-todo" in tags_of(board.paths, "000102")
    assert [(mail["to"], mail["subject"], mail["cc"]) for mail in board.mails] == [("arch/coord-release", "install: the board has moved the run to install-doing", ())]
    assert "queues.py batch install pass" in board.mails[0]["body"]
    board.pass_()
    assert len(board.mails) == 1


def test_a_standing_pick_needs_no_keychain_and_an_outage_stays_untouched(board: Board, monkeypatch: pytest.MonkeyPatch) -> None:
    open_install(board, 0)
    monkeypatch.setattr(queues.Queues, "install_refusal", lambda self, item, merged=None: "")
    board.token = queue_start.Refused("no token", queue_start.NO_TOKEN)  # type: ignore[assignment]
    state = queue_fill.State(outage=queue_fill.Outage(queue_start.NO_TOKEN, "2026-12-16T08:00:00+11:00", board.today.isoformat(), ("arch/coord-release",)))
    state.to_path(board.paths.out / queue_fill.STATE_FILE)
    board.pass_()
    assert board.tokens == 0 and "install-doing" in tags_of(board.paths, "000100")
    assert board.subjects() == ["install: the board has moved the run to install-doing"]
    assert queue_fill.State.from_path(board.paths.out / queue_fill.STATE_FILE).outage is not None


def test_a_mixed_pass_moves_the_standing_item_and_leaves_the_agent_item_with_the_outage(board: Board, monkeypatch: pytest.MonkeyPatch) -> None:
    open_install(board, 0)
    monkeypatch.setattr(queues.Queues, "install_refusal", lambda self, item, merged=None: "")
    write_item(board.paths.backlog, STAMP.format(1), "Other", "imp, arch, analyse-todo")
    on(board.paths, "analyse")
    board.token = queue_start.Refused("no token", queue_start.NO_TOKEN)  # type: ignore[assignment]
    board.pass_()
    assert "install-doing" in tags_of(board.paths, "000100")
    assert "analyse-todo" in tags_of(board.paths, "000101") and board.started == []
    assert queue_fill.State.from_path(board.paths.out / queue_fill.STATE_FILE).outage is not None


def test_a_standing_item_stage_moves_the_item_and_briefs_its_coordinator(board: Board) -> None:
    write_item(board.paths.backlog, STAMP.format(0), "Todo", "imp, arch, switch-over-todo")
    on(board.paths, "switch-over")
    board.pass_()
    assert board.started == [] and "switch-over-doing" in tags_of(board.paths, "000100")
    assert board.subjects() == ["switch-over: the board has moved 000100 Todo to switch-over-doing"]


def test_a_standing_move_that_fails_is_mailed_to_the_coordinator_once(board: Board, monkeypatch: pytest.MonkeyPatch) -> None:
    write_item(board.paths.backlog, STAMP.format(0), "Todo", "imp, arch, switch-over-todo")
    on(board.paths, "switch-over")

    def refuse(self: queues.Queues, *args: Any, **kwargs: Any) -> str:
        raise queues.QueueError("no")

    monkeypatch.setattr(queues.Queues, "start", refuse)
    board.pass_()
    assert [(mail["to"], mail["subject"]) for mail in board.mails] == [("arch/coord-release", "000100 switch-over: fill could not move the item")]


def test_a_batch_that_moves_nothing_is_mailed_as_a_failed_move(board: Board, monkeypatch: pytest.MonkeyPatch) -> None:
    open_install(board, 0)
    monkeypatch.setattr(queues.Queues, "install_refusal", lambda self, item, merged=None: "")
    monkeypatch.setattr(queues.Queues, "batch", lambda self, *args, **kwargs: "nothing to start")
    board.pass_()
    assert board.subjects() == ["000100 install: fill could not move the item"]


def test_a_standing_pick_after_the_deadline_stays_in_todo(board: Board) -> None:
    write_item(board.paths.backlog, STAMP.format(0), "Todo", "imp, arch, switch-over-todo")
    on(board.paths, "switch-over")
    board.time = queue_fill.DEADLINE + 1
    board.pass_()
    assert "switch-over-todo" in tags_of(board.paths, "000100") and board.mails == []


def test_a_stage_with_no_limit_fills_every_ready_item(board: Board) -> None:
    for number in range(4):
        write_item(board.paths.backlog, STAMP.format(number), f"Item {number}", "imp, arch, analyse-todo")
    assert run(board.paths, "limits", "on") == 0
    assert run(board.paths, "fill", "analyse", "on") == 0
    board.pass_()
    assert len(board.started) == 4


def test_switch_over_human_review_and_regression_accept_fill_on_and_fill_nothing_with_no_items(board: Board) -> None:
    for stage in ("switch-over", "human-review", "regression"):
        assert run(board.paths, "fill", stage, "on") == 0
    assert board.pass_() == "" and board.mails == [] and board.started == []


REPO_ROOT       = Path(__file__).resolve().parent.parent
SHARED_ROLES    = {"", "coding", "review"}


def test_board_starts_analysis_reviewers_with_their_own_role() -> None:
    assert queue_fill.STARTS["review-analysis"].role == "analysis-reviewer"


def test_pausing_the_item_in_a_full_stage_frees_its_place_for_the_next_item(board: Board, real: None) -> None:
    write_item(board.paths.backlog, STAMP.format(0), "Working", "imp, arch, analyse-doing")
    write_item(board.paths.backlog, STAMP.format(1), "Next", "imp, arch, analyse-todo")
    on(board.paths, "analyse", limit="1")
    board.pass_()
    assert board.started == []
    load(board.paths).pause("000100", False)
    assert "analyse-todo" in tags_of(board.paths, "000100") and "pause" in tags_of(board.paths, "000100")
    board.pass_()
    assert [each[0] for each in board.started] == ["bli-000101-analyst"]
    assert "analyse-doing" in tags_of(board.paths, "000101") and "analyse-todo" in tags_of(board.paths, "000100")


# 011247: one engineer for a bundle

def bundle_on(board: Board, size: int = 3, wait: int = 30, limit: str = "5") -> None:
    on(board.paths, "build-test", limit=limit)
    controls = queues.Controls.from_path(board.paths.controls)
    control  = controls.queues["build-test"]
    controls.queues["build-test"] = replace(control, extra={**control.extra, "bundle": size, "bundle-wait": wait})
    controls.to_path(board.paths.controls)


def moved_in(board: Board, number: int, minutes: float) -> None:
    when = (board.today - timedelta(minutes=minutes)).isoformat(timespec="seconds")
    queues.Moves(board.paths.moves).append(queues.Move(when, f"2026120300{number:04d}", "code-done", "build-test-todo", "x/bli", "stage-move"))


def tagged(board: Board, count: int, repo: str = "macs") -> None:
    for number in range(count):
        write_item(board.paths.backlog, STAMP.format(number), f"Item {number}", f"imp, bundle, {repo}, build-test-todo")


def test_a_full_bundle_starts_one_engineer_and_moves_every_member(board: Board) -> None:
    tagged(board, 3)
    bundle_on(board)
    board.pass_()
    assert [each[0] for each in board.started] == ["bli-000100-engineer"]
    assert all("build-test-todo" in tags_of(board.paths, f"00010{number}") for number in range(3))
    task = board.started[0][4]
    assert "leads a bundle" in task and "000101 Item 1" in task and "000102 Item 2" in task
    assert board.mails == []
    assert "bundle of 000100" not in next(each for each in load(board.paths).items if each.id == "000101").path.read_text(encoding="utf-8")


def test_a_bundle_waits_for_company_then_starts_after_the_wait(board: Board) -> None:
    tagged(board, 2)
    bundle_on(board)
    for number in range(2):
        moved_in(board, 100 + number, 5)
    board.pass_()
    assert board.started == [] and "build-test-todo" in tags_of(board.paths, "000100")
    for number in range(2):
        moved_in(board, 100 + number, 40)
    board.pass_()
    assert [each[0] for each in board.started] == ["bli-000100-engineer"] and "build-test-todo" in tags_of(board.paths, "000101")


def test_a_bundle_never_waits_while_a_later_untagged_item_takes_a_place(board: Board) -> None:
    write_item(board.paths.backlog, STAMP.format(0), "Tagged", "imp, bundle, macs, build-test-todo", priority="high")
    write_item(board.paths.backlog, STAMP.format(1), "Plain", "imp, macs, build-test-todo", priority="low")
    bundle_on(board)
    board.pass_()
    assert sorted(each[0] for each in board.started) == ["bli-000100-engineer", "bli-000101-engineer"]


def test_a_short_tagged_group_never_waits_while_a_later_full_tagged_group_of_another_repo_starts(board: Board) -> None:
    write_item(board.paths.backlog, STAMP.format(0), "Short", "imp, bundle, macs, build-test-todo", priority="high")
    for number in range(1, 4):
        write_item(board.paths.backlog, STAMP.format(number), f"Full {number}", "imp, bundle, miha, build-test-todo", priority="low")
    bundle_on(board)
    board.pass_()
    assert sorted(each[0] for each in board.started) == ["bli-000100-engineer", "bli-000101-engineer"]
    assert all("build-test-todo" in tags_of(board.paths, f"00010{number}") for number in range(4))


def test_a_bundle_takes_one_repo_and_no_more_than_the_free_places(board: Board) -> None:
    tagged(board, 3)
    write_item(board.paths.backlog, STAMP.format(5), "Other repo", "imp, bundle, miha, build-test-todo")
    bundle_on(board, size=6, wait=0, limit="2")
    board.pass_()
    assert [each[0] for each in board.started] == ["bli-000100-engineer"]
    assert "build-test-todo" in tags_of(board.paths, "000101") and "build-test-todo" in tags_of(board.paths, "000102") and "build-test-todo" in tags_of(board.paths, "000105")


def test_a_timed_out_bundle_starts_once_and_picks_no_member_alone(board: Board) -> None:
    tagged(board, 3)
    bundle_on(board)
    board.refuse["bli-000100-engineer"] = queue_start.Refused("504", queue_start.TIMED_OUT)
    board.pass_()
    state = queue_fill.State.from_path(board.paths.out / queue_fill.STATE_FILE)
    assert state.items["20261203000100"].pending and len(state.items["20261203000100"].members) == 2 and "20261203000101" not in state.items
    board.refuse["bli-000100-engineer"] = queue_start.Refused("taken", "name-taken")
    board.pass_()
    assert [each[0] for each in board.started] == ["bli-000100-engineer"] * 2
    assert all("build-test-todo" in tags_of(board.paths, f"00010{number}") for number in range(3))


def bundled_code(board: Board, count: int) -> None:
    for number in range(count):
        write_item(board.paths.backlog, STAMP.format(number), f"Item {number}", "imp, bundle, macs, code-todo")
    on(board.paths, "code", limit="5")
    controls = queues.Controls.from_path(board.paths.controls)
    control  = controls.queues["code"]
    controls.queues["code"] = replace(control, extra={**control.extra, "bundle": count, "bundle-wait": 0})
    controls.to_path(board.paths.controls)


def test_a_bundle_at_a_stage_that_moves_its_members_moves_each_one(board: Board) -> None:
    bundled_code(board, 2)
    board.pass_()
    assert [each[0] for each in board.started] == ["bli-000100-engineer"]
    assert all("code-doing" in tags_of(board.paths, f"00010{number}") for number in range(2))


def test_a_refused_member_move_at_such_a_stage_is_one_mail_to_the_coordinator(board: Board, monkeypatch: pytest.MonkeyPatch) -> None:
    bundled_code(board, 2)
    real_start = queues.Queues.start
    monkeypatch.setattr(queues.Queues, "start", lambda self, ident, note="", by="stage-move": (_ for _ in ()).throw(queues.QueueError("busy")) if ident.endswith("101") else real_start(self, ident, note, by))
    board.pass_()
    [mail] = board.mails
    assert mail["to"] == queues.RECIPIENTS["code"] and "bundle member" in mail["subject"] and "stand down" not in mail["subject"]


def test_a_heavy_start_makes_no_move_and_keeps_a_started_record_that_holds_a_place(board: Board) -> None:
    tagged(board, 1)
    on(board.paths, "build-test", limit="1")
    board.pass_()
    board.pass_()
    state = queue_fill.State.from_path(board.paths.out / queue_fill.STATE_FILE)
    assert [each[0] for each in board.started] == ["bli-000100-engineer"] and state.items["20261203000100"].started and not state.items["20261203000100"].pending
    assert "build-test-todo" in tags_of(board.paths, "000100") and load(board.paths).places_taken("build-test", started={"20261203000100"}) == 1
    assert queue_fill.Record.from_json(state.items["20261203000100"].to_json()).started


def test_size_one_starts_each_tagged_item_alone(board: Board) -> None:
    tagged(board, 2)
    on(board.paths, "build-test")
    board.pass_()
    assert sorted(each[0] for each in board.started) == ["bli-000100-engineer", "bli-000101-engineer"]


def test_a_record_keeps_its_members_in_json_and_omits_none() -> None:
    assert queue_fill.Record.from_json({"stage": "x", "key": "k", "members": ["a"]}).members == ("a",)
    assert "members" not in queue_fill.Record("x", "k").to_json()


@pytest.mark.parametrize("line", ["bundle = 0", "bundle = true", 'bundle = "x"', "bundle-wait = -1", "bundle-wait = false"])
def test_a_bad_bundle_setting_fails_loudly(paths: queues.Paths, line: str) -> None:
    paths.controls.write_text(f"[build-test]\n{line}\n", encoding="utf-8")
    with pytest.raises(queues.QueueError):
        queues.Controls.from_path(paths.controls)


def test_bundle_sorts_after_small() -> None:
    assert backlog.order_tags(["bundle", "crossing", "small", "imp"]) == ["imp", "small", "bundle", "crossing"]


# 082129: an agent that stopped itself is gone, and its item gets a numbered agent

class Stops:
    """
    The agent packages that exist (names) and the ones maha says stopped themselves; `reads` counts the stop reads.
    """

    def __init__(self, board: Board, monkeypatch: pytest.MonkeyPatch, names: set[str], stopped: set[str]) -> None:
        self.board   = board
        self.names   = names
        self.stopped = stopped
        self.reads   = 0
        monkeypatch.setattr("_queue_retire.item_agents", lambda item, root, roles=None: sorted(name for name in self.names if name.startswith(f"bli-{item}-")))
        monkeypatch.setattr("_queue_stalls.package_in", lambda root, who: None)
        monkeypatch.setattr("_queue_retire.microspaces", lambda root: {"macs": board.tmp / "macs"})

    def read(self, port: int, token: str, location: str, code: str) -> set[Path]:
        self.reads += 1
        roots = (self.board.tmp, self.board.tmp / "macs", self.board.paths.backlog.parents[1])
        return {queue_retire.package_path(root, name).resolve() for root in roots for name in self.stopped}

    def pass_(self) -> queue_fill.Fill:
        fill       = self.board.fill()
        fill.root  = self.board.paths.backlog.parents[1]
        fill.stops = self.read
        fill.run()
        return fill


def stopped_doing(board: Board, who: str = "bli-000100-designer", stage: str = "design-doing") -> None:
    write_item(board.paths.backlog, STAMP.format(0), "Todo", f"imp, arch, {stage}")
    when = (board.today - timedelta(minutes=10)).isoformat(timespec="seconds")
    queues.Moves(board.paths.moves).append(queues.Move(when, "20261203000100", "design-todo", stage, f"2026-12-10-100000+0800-{who}", "stage-move"))
    on(board.paths, "design")


def moves_to(board: Board, target: str) -> list[queues.Move]:
    return [move for move in queues.Moves(board.paths.moves).read() if move.target == target]


def test_082129_a_self_stopped_agent_s_item_goes_back_and_a_numbered_agent_starts_in_the_same_pass(board: Board, monkeypatch: pytest.MonkeyPatch) -> None:
    stopped_doing(board)
    stops = Stops(board, monkeypatch, {"bli-000100-designer"}, {"bli-000100-designer"})
    stops.pass_()
    assert [each[0] for each in board.started] == ["bli-000100-designer-2"]
    assert "design-doing" in tags_of(board.paths, "000100")
    assert [move.by for move in moves_to(board, "design-todo")] == [queues.BY_FILL]
    assert [(mail["to"], mail["subject"]) for mail in board.mails] == [("arch/bli-000100-designer", "000100 design: stand down")]
    assert "arch/bli-000100-designer-2 has this item now" in board.mails[0]["body"]
    assert board.tokens == 1 and stops.reads == 1


def test_082129_a_second_stopped_agent_gives_the_next_number(board: Board, monkeypatch: pytest.MonkeyPatch) -> None:
    stopped_doing(board, "bli-000100-designer-2")
    stops = Stops(board, monkeypatch, {"bli-000100-designer", "bli-000100-designer-2"}, {"bli-000100-designer", "bli-000100-designer-2"})
    stops.pass_()
    assert [each[0] for each in board.started] == ["bli-000100-designer-3"]


def test_082129_a_stop_by_someone_else_leaves_the_item_in_doing(board: Board, monkeypatch: pytest.MonkeyPatch) -> None:
    stopped_doing(board)
    stops = Stops(board, monkeypatch, {"bli-000100-designer"}, set())
    stops.pass_()
    assert board.started == [] and "design-doing" in tags_of(board.paths, "000100") and moves_to(board, "design-todo") == []


def test_082129_a_live_numbered_agent_keeps_the_item(board: Board, monkeypatch: pytest.MonkeyPatch) -> None:
    stopped_doing(board)
    Stops(board, monkeypatch, {"bli-000100-designer", "bli-000100-designer-2"}, {"bli-000100-designer"}).pass_()
    assert board.started == [] and moves_to(board, "design-todo") == []


def test_082129_a_stage_with_fill_off_and_a_by_hand_code_item_are_not_judged(board: Board, monkeypatch: pytest.MonkeyPatch) -> None:
    stopped_doing(board)
    assert run(board.paths, "fill", "design", "off") == 0
    stops = Stops(board, monkeypatch, {"bli-000100-designer"}, {"bli-000100-designer"})
    stops.pass_()
    assert moves_to(board, "design-todo") == []  # 112945: a stage with fill off is read too (to tell its agent), but its item is never put back by the gone rule


def test_082129_the_read_is_tried_at_most_every_five_minutes_and_never_in_an_outage(board: Board, monkeypatch: pytest.MonkeyPatch) -> None:
    stopped_doing(board)
    stops = Stops(board, monkeypatch, {"bli-000100-designer"}, set())
    stops.pass_()
    stops.pass_()
    assert stops.reads == 1
    board.today += timedelta(minutes=6)
    stops.pass_()
    assert stops.reads == 2
    state = queue_fill.State.from_path(board.paths.out / queue_fill.STATE_FILE)
    state.stops_read = ""
    state.outage     = queue_fill.Outage("no-port", "2026-12-16T08:00:00+08:00", "2026-12-16T08:00:00+08:00")
    state.to_path(board.paths.out / queue_fill.STATE_FILE)
    stops.pass_()
    assert stops.reads == 2


def test_082129_a_failed_keychain_read_is_one_read_moves_nothing_and_writes_no_outage(board: Board, monkeypatch: pytest.MonkeyPatch) -> None:
    stopped_doing(board)
    board.token = queue_start.Refused("no token", queue_start.NO_TOKEN)
    stops = Stops(board, monkeypatch, {"bli-000100-designer"}, {"bli-000100-designer"})
    stops.pass_()
    state = queue_fill.State.from_path(board.paths.out / queue_fill.STATE_FILE)
    assert board.tokens == 1 and stops.reads == 0 and state.outage is None and state.stops_read
    assert moves_to(board, "design-todo") == []


def test_082129_a_failed_keychain_read_with_picks_raises_the_outage_after_one_read(board: Board, monkeypatch: pytest.MonkeyPatch) -> None:
    stopped_doing(board)
    write_item(board.paths.backlog, STAMP.format(1), "Next", "imp, arch, design-todo")
    board.token = queue_start.Refused("no token", queue_start.NO_TOKEN)
    stops = Stops(board, monkeypatch, {"bli-000100-designer"}, {"bli-000100-designer"})
    stops.pass_()
    assert board.tokens == 1 and queue_fill.State.from_path(board.paths.out / queue_fill.STATE_FILE).outage is not None


def test_082129_a_send_back_whose_holder_is_inactive_briefs_the_highest_numbered_one(board: Board, monkeypatch: pytest.MonkeyPatch) -> None:
    write_item(board.paths.backlog, STAMP.format(0), "Todo", "imp, arch, design-todo")
    on(board.paths, "design")
    stops = Stops(board, monkeypatch, {"bli-000100-designer", "bli-000100-designer-2"}, {"bli-000100-designer"})
    board.refuse["bli-000100-designer-2"] = queue_start.Refused("taken", "name-taken")
    stops.pass_()
    assert [each[0] for each in board.started] == ["bli-000100-designer-2"]
    assert board.mails[0]["to"] == "arch/bli-000100-designer-2"


def test_082129_a_send_back_whose_holder_stopped_itself_gets_a_numbered_agent(board: Board, monkeypatch: pytest.MonkeyPatch) -> None:
    write_item(board.paths.backlog, STAMP.format(0), "Todo", "imp, arch, design-todo")
    on(board.paths, "design")
    Stops(board, monkeypatch, {"bli-000100-designer"}, {"bli-000100-designer"}).pass_()
    assert [each[0] for each in board.started] == ["bli-000100-designer-2"]


def test_082129_a_numbered_doer_in_the_plan_is_named(board: Board) -> None:
    write_item(board.paths.backlog, STAMP.format(0), "Done", "imp, arch, review-design-todo", plan=("written by arch/bli-000100-designer, then arch/bli-000100-designer-2",))
    [item] = [each for each in load(board.paths).items if each.id == "000100"]
    assert queue_fill.Fill.doer(item, "review-design", "arch") == "arch/bli-000100-designer-2"


def test_082129_after_the_numbered_agent_starts_the_next_pass_moves_nothing(board: Board, monkeypatch: pytest.MonkeyPatch) -> None:
    stopped_doing(board)
    stops = Stops(board, monkeypatch, {"bli-000100-designer"}, {"bli-000100-designer"})
    stops.pass_()
    stops.names.add("bli-000100-designer-2")
    board.today += timedelta(minutes=6)
    stops.pass_()
    assert len(board.started) == 1 and len(moves_to(board, "design-todo")) == 1


def test_082129_a_refused_stream_in_the_stops_read_raises_the_outage_and_moves_nothing(board: Board, monkeypatch: pytest.MonkeyPatch) -> None:
    stopped_doing(board)
    stops = Stops(board, monkeypatch, {"bli-000100-designer"}, {"bli-000100-designer"})

    def refuse(port: int, token: str, location: str, code: str) -> set[Path]:
        raise queue_start.Refused("maha answered 401", queue_start.NO_STREAM)

    fill       = board.fill()
    fill.stops = refuse
    fill.run()
    state = queue_fill.State.from_path(board.paths.out / queue_fill.STATE_FILE)
    assert state.outage is not None and state.outage.kind == queue_start.NO_STREAM
    assert moves_to(board, "design-todo") == [] and stops.reads == 0


def test_082129_a_send_back_is_read_once_per_microspace_the_pass_has_not_read(board: Board, monkeypatch: pytest.MonkeyPatch) -> None:
    stopped_doing(board)
    write_item(board.paths.backlog, STAMP.format(1), "Back", "imp, arch, design-todo")
    on(board.paths, "design")
    stops = Stops(board, monkeypatch, {"bli-000100-designer", "bli-000101-designer"}, {"bli-000100-designer"})
    fill       = board.fill()
    fill.root  = board.paths.backlog.parents[1]
    fill.stops = stops.read
    fill.run()
    assert stops.reads == 1
    assert sorted(each[0] for each in board.started) == ["bli-000100-designer-2", "bli-000101-designer"]


def test_082129_a_send_back_in_a_repo_microspace_is_read_too_and_its_stopped_holder_replaced(board: Board, monkeypatch: pytest.MonkeyPatch) -> None:
    stopped_doing(board)
    write_item(board.paths.backlog, STAMP.format(1), "Back", "imp, macs, code-todo")
    on(board.paths, "design", "code")
    stops = Stops(board, monkeypatch, {"bli-000100-designer", "bli-000101-engineer"}, {"bli-000100-designer", "bli-000101-engineer"})
    fill       = board.fill()
    fill.root  = board.paths.backlog.parents[1]
    fill.stops = stops.read
    fill.run()
    assert stops.reads == 2
    assert sorted(each[0] for each in board.started) == ["bli-000100-designer-2", "bli-000101-engineer-2"]


def test_a_by_hand_item_is_mentioned_again_after_fifty_minutes_in_one_mail_listing_every_item_due(board: Board) -> None:
    write_item(board.paths.backlog, STAMP.format(0), "Head", "imp, by-hand, macs, code-todo", priority="immediate")
    write_item(board.paths.backlog, STAMP.format(1), "Next", "imp, by-hand, macs, code-todo")
    on(board.paths, "code", limit="5")
    board.pass_()
    [mail] = held_mails(board)
    assert "000100" in mail["body"] and "000101" in mail["body"] and "wait-on" in mail["body"]
    board.today += timedelta(minutes=30)
    board.pass_()
    assert len(held_mails(board)) == 1
    board.today += timedelta(minutes=21)
    board.pass_()
    assert len(held_mails(board)) == 2


def test_an_old_true_held_flag_reads_as_told_now() -> None:
    assert queue_fill.Record.from_json({"stage": "code", "key": "", "held": True}).held
    assert queue_fill.Record.from_json({"stage": "code", "key": ""}).held == ""


def test_the_pass_log_lists_each_skipped_item_with_its_reason_and_skips_a_repeat_within_fifteen_minutes(board: Board) -> None:
    write_item(board.paths.backlog, STAMP.format(0), "Held", "imp, by-hand, macs, code-todo")
    on(board.paths, "code")
    log = board.paths.out / queue_fill.LOG_FILE
    board.pass_()
    assert "code free=2 started=[] skipped=[000100:by-hand]" in log.read_text(encoding="utf-8")
    board.today += timedelta(minutes=10)
    board.pass_()
    assert len(log.read_text(encoding="utf-8").splitlines()) == 1
    board.today += timedelta(minutes=10)
    board.pass_()
    assert len(log.read_text(encoding="utf-8").splitlines()) == 2


def test_the_pass_log_keeps_its_last_lines(board: Board) -> None:
    log = board.paths.out / queue_fill.LOG_FILE
    log.parent.mkdir(parents=True, exist_ok=True)
    log.write_text("".join(f"2026-12-16T08:00:00+08:00 line {n}\n" for n in range(queue_fill.LOG_KEEP + 5)), encoding="utf-8")
    on(board.paths, "code")
    board.pass_()
    lines = log.read_text(encoding="utf-8").splitlines()
    assert len(lines) == queue_fill.LOG_KEEP and lines[-1].split(" ", 1)[1].startswith("pass ")


def test_the_pass_log_reads_an_unparsable_last_line_as_old(board: Board) -> None:
    log = board.paths.out / queue_fill.LOG_FILE
    log.parent.mkdir(parents=True, exist_ok=True)
    log.write_text("garbage line\n", encoding="utf-8")
    on(board.paths, "code")
    board.pass_()
    assert len(log.read_text(encoding="utf-8").splitlines()) == 2


def test_the_pass_log_names_a_claim_and_used_tries_as_reasons(board: Board, monkeypatch: pytest.MonkeyPatch) -> None:
    write_item(board.paths.backlog, STAMP.format(0), "Building", "imp, macs, code-todo")
    write_item(board.paths.backlog, STAMP.format(1), "Tried", "imp, macs, code-todo")
    on(board.paths, "code")
    save_record(board, "000101", tries=queue_fill.TRIES)
    monkeypatch.setattr(queues.Queues, "building", lambda self, item: item.id == "000100")
    board.pass_()
    text = (board.paths.out / queue_fill.LOG_FILE).read_text(encoding="utf-8")
    assert "000100:claim" in text and "000101:tries used" in text


def test_the_build_test_brief_carries_the_pin_sentence() -> None:
    assert "move a pin" in queue_fill.WAITING_BRIEF


# 021024: a started record that stays unanswered for REHAND_AFTER is cleared, and the item is handed on again

def waiting_engineer(board: Board, monkeypatch: pytest.MonkeyPatch, stopped: set[str] | None = None) -> Stops:
    tagged(board, 1)
    on(board.paths, "build-test", limit="1")
    stops = Stops(board, monkeypatch, {"bli-000100-engineer"}, stopped or set())
    stops.pass_()
    return stops


def later(board: Board, minutes: int) -> None:
    board.today += timedelta(minutes=minutes)


def record_of(board: Board) -> queue_fill.Record:
    return queue_fill.State.from_path(board.paths.out / queue_fill.STATE_FILE).items["20261203000100"]


def test_021024_a_started_record_older_than_the_lead_is_handed_on_again(board: Board, monkeypatch: pytest.MonkeyPatch) -> None:
    stops = waiting_engineer(board, monkeypatch)
    later(board, 11)
    stops.pass_()
    assert len(board.started) == 2 and record_of(board).tries == 1 and record_of(board).started


def test_021024_a_younger_record_is_kept_and_the_skip_says_its_age(board: Board, monkeypatch: pytest.MonkeyPatch) -> None:
    stops = waiting_engineer(board, monkeypatch)
    later(board, 9)
    stops.pass_()
    assert len(board.started) == 1 and record_of(board).tries == 0
    assert "000100:started 9m ago" in (board.paths.out / queue_fill.LOG_FILE).read_text(encoding="utf-8")


def test_021024_an_old_true_record_expires_only_after_the_lead_from_the_first_pass(board: Board, monkeypatch: pytest.MonkeyPatch) -> None:
    stops = waiting_engineer(board, monkeypatch)
    path  = board.paths.out / queue_fill.STATE_FILE
    data  = json.loads(path.read_text(encoding="utf-8"))
    data["items"]["20261203000100"]["started"] = True
    path.write_text(json.dumps(data), encoding="utf-8")
    board.today = datetime.now().astimezone()  # an old `true` reads as started when this pass loads it
    stops.pass_()
    assert len(board.started) == 1 and record_of(board).started
    later(board, 11)
    stops.pass_()
    assert len(board.started) == 2


def test_021024_a_held_claim_keeps_the_record(board: Board, monkeypatch: pytest.MonkeyPatch) -> None:
    stops = waiting_engineer(board, monkeypatch)
    board.paths.builds.write_text(json.dumps({"claims": [{"item": "000100", "state": "waiting"}]}), encoding="utf-8")
    later(board, 11)
    stops.pass_()
    assert len(board.started) == 1 and record_of(board).tries == 0 and record_of(board).started


def test_021024_the_last_hand_on_mails_the_coordinator_once_and_leaves_the_item(board: Board, monkeypatch: pytest.MonkeyPatch) -> None:
    stops = waiting_engineer(board, monkeypatch)
    for _ in range(5):
        later(board, 11)
        stops.pass_()
    assert len(board.started) == queue_fill.TRIES
    assert [(mail["to"], mail["subject"]) for mail in board.mails if "no claim" in mail["subject"]] == [(queues.RECIPIENTS["build-test"], "000100 build-test: the board handed it on 3 times, no claim")]
    assert record_of(board).mailed


def test_021024_a_stopped_engineer_gets_a_numbered_replacement(board: Board, monkeypatch: pytest.MonkeyPatch) -> None:
    stops = waiting_engineer(board, monkeypatch)
    stops.stopped = {"bli-000100-engineer"}
    later(board, 11)
    stops.pass_()
    assert [each[0] for each in board.started] == ["bli-000100-engineer", "bli-000100-engineer-2"]
    assert [mail["subject"] for mail in board.mails] == ["000100 build-test: stand down"]


def test_021024_a_start_clears_an_earlier_failure_so_the_limit_mail_can_follow(board: Board, monkeypatch: pytest.MonkeyPatch) -> None:
    stops = waiting_engineer(board, monkeypatch)
    path  = board.paths.out / queue_fill.STATE_FILE
    data  = json.loads(path.read_text(encoding="utf-8"))
    data["items"]["20261203000100"].update(mailed=True, refused="x", started="")
    path.write_text(json.dumps(data), encoding="utf-8")
    stops.pass_()
    assert not record_of(board).mailed and not record_of(board).refused


def test_021024_an_item_that_waits_on_another_is_not_handed_on(board: Board, monkeypatch: pytest.MonkeyPatch) -> None:
    stops = waiting_engineer(board, monkeypatch)
    write_item(board.paths.backlog, STAMP.format(1), "Other", "imp, macs, build-test-todo")
    assert run(board.paths, "wait-on", "000100", "000101") == 0
    later(board, 11)
    stops.pass_()
    assert [each[0] for each in board.started if "000100" in each[0]] == ["bli-000100-engineer"] and record_of(board).tries == 0


def test_021024_an_expired_record_with_no_free_place_is_cleared_once_and_counts_one_try(board: Board, monkeypatch: pytest.MonkeyPatch) -> None:
    stops = waiting_engineer(board, monkeypatch)
    write_item(board.paths.backlog, STAMP.format(1), "Other", "imp, macs, build-test-todo")
    later(board, 11)
    path = board.paths.out / queue_fill.STATE_FILE
    data = json.loads(path.read_text(encoding="utf-8"))
    data["items"]["20261203000101"] = queue_fill.Record("build-test", "", started=board.today.isoformat(timespec="seconds")).to_json()  # holds the one place
    path.write_text(json.dumps(data), encoding="utf-8")
    stops.pass_()
    later(board, 1)
    stops.pass_()
    assert len(board.started) == 1 and record_of(board).tries == 1 and not record_of(board).started


def test_021024_no_bundle_member_is_handed_on_while_the_leader_s_claim_names_it(board: Board, monkeypatch: pytest.MonkeyPatch) -> None:
    tagged(board, 2)
    bundle_on(board, 2)
    stops = Stops(board, monkeypatch, {"bli-000100-engineer"}, set())
    stops.pass_()
    board.paths.builds.write_text(json.dumps({"claims": [{"item": "000100", "state": "waiting", "items": ["000101"]}]}), encoding="utf-8")
    later(board, 11)
    stops.pass_()
    assert [each[0] for each in board.started] == ["bli-000100-engineer"]
    assert record_of(board).started and record_of(board).tries == 0


# 112945: an item with nobody on it

class Listing(Stops):
    """
    The agent packages that exist and what maha's listing says of each: a `queue_start.Presence` by name; an agent not named is not listed.
    """

    def __init__(self, board: Board, monkeypatch: pytest.MonkeyPatch, presence: dict[str, queue_start.Presence], unlisted: frozenset[str] = frozenset()) -> None:
        super().__init__(board, monkeypatch, set(presence) | set(unlisted), set())
        self.presence = presence

    def listed(self, port: int, token: str, location: str, code: str) -> dict[Path, queue_start.Presence]:
        self.reads += 1
        roots = (self.board.tmp, self.board.tmp / "macs", self.board.paths.backlog.parents[1])
        return {queue_retire.package_path(root, name).resolve(): each for root in roots for name, each in self.presence.items()}

    def pass_(self) -> queue_fill.Fill:
        fill       = self.board.fill()
        fill.root  = self.board.paths.backlog.parents[1]
        fill.reads = self.listed
        fill.run()
        return fill


GONE = queue_start.Presence(live=False, last_active=0)


def doing_designs(board: Board, count: int, minutes: int = 10, priorities: tuple[str, ...] = ()) -> None:
    for number in range(count):
        write_item(board.paths.backlog, STAMP.format(number), "Todo", "imp, arch, design-doing", priority=priorities[number] if number < len(priorities) else "high")
        when = (board.today - timedelta(minutes=minutes)).isoformat(timespec="seconds")
        queues.Moves(board.paths.moves).append(queues.Move(when, f"202612030001{number:02d}", "design-todo", "design-doing", f"2026-12-10-100000+0800-bli-0001{number:02d}-designer", "stage-move"))
    on(board.paths, "design")


def flags(board: Board) -> list[dict[str, Any]]:
    path = board.paths.out / queues.STALLS_FILE
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()] if path.exists() else []


def test_112945_no_session_and_no_stop_puts_the_item_back_and_the_same_agent_is_started(board: Board, monkeypatch: pytest.MonkeyPatch) -> None:
    doing_designs(board, 1)
    Listing(board, monkeypatch, {"bli-000100-designer": GONE}).pass_()
    back = moves_to(board, "design-todo")
    assert [move.by for move in back] == [queues.BY_FILL] and "nobody on it: bli-000100-designer has had no session for 10 minutes" in back[0].reason
    assert [each[0] for each in board.started] == ["bli-000100-designer"]


def test_112945_the_second_time_in_a_stage_starts_a_numbered_agent(board: Board, monkeypatch: pytest.MonkeyPatch) -> None:
    doing_designs(board, 1)
    earlier = (board.today - timedelta(minutes=40)).isoformat(timespec="seconds")
    queues.Moves(board.paths.moves).append(queues.Move(earlier, "20261203000100", "design-doing", "design-todo", "x", queues.BY_FILL, "fill: nobody on it: bli-000100-designer has had no session for 7 minutes"))
    Listing(board, monkeypatch, {"bli-000100-designer": GONE}).pass_()
    assert [each[0] for each in board.started] == ["bli-000100-designer-2"]


def test_112945_a_session_on_the_item_or_an_unlisted_agent_means_somebody_is_on_it(board: Board, monkeypatch: pytest.MonkeyPatch) -> None:
    doing_designs(board, 1)
    Listing(board, monkeypatch, {"bli-000100-designer": queue_start.Presence(live=True)}).pass_()
    assert moves_to(board, "design-todo") == [] and flags(board) == []
    board.today += timedelta(minutes=6)
    Listing(board, monkeypatch, {}, frozenset({"bli-000100-designer"})).pass_()
    assert moves_to(board, "design-todo") == [] and flags(board) == []


def test_112945_a_stage_with_fill_off_mails_the_agent_once_and_the_coordinator_at_tell_after(board: Board, monkeypatch: pytest.MonkeyPatch) -> None:
    doing_designs(board, 1)
    assert run(board.paths, "fill", "design", "off") == 0
    listing = Listing(board, monkeypatch, {"bli-000100-designer": GONE})
    listing.pass_()
    assert moves_to(board, "design-todo") == [] and [(mail["to"], mail["subject"]) for mail in board.mails] == [("arch/bli-000100-designer", "000100 nobody is on it in design-doing")]
    assert [(row["level"], row["to"]) for row in flags(board)] == [("nobody-wake", "arch/bli-000100-designer")]
    board.today += timedelta(minutes=6)
    listing.pass_()
    assert len(board.mails) == 1
    board.today += timedelta(minutes=10)
    listing.pass_()
    assert [(mail["to"], mail["subject"]) for mail in board.mails][1:] == [(queues.RECIPIENTS["design"], "000100 nobody is on it in design-doing")]
    assert [row["level"] for row in flags(board)] == ["nobody-wake", "nobody-told"]


def test_112945_a_stop_by_felix_is_one_mail_to_flow_lead(board: Board, monkeypatch: pytest.MonkeyPatch) -> None:
    doing_designs(board, 1)
    Listing(board, monkeypatch, {"bli-000100-designer": queue_start.Presence(stopped_by="felix")}).pass_()
    assert moves_to(board, "design-todo") == [] and [mail["to"] for mail in board.mails] == ["wow/flow-lead"]
    assert [row["level"] for row in flags(board)] == ["nobody-felix"]


def test_112945_a_stop_by_another_agent_is_one_mail_to_the_coordinator_and_the_item_stays(board: Board, monkeypatch: pytest.MonkeyPatch) -> None:
    doing_designs(board, 1)
    Listing(board, monkeypatch, {"bli-000100-designer": queue_start.Presence(stopped_by="arch/coord-code")}).pass_()
    assert moves_to(board, "design-todo") == [] and [mail["to"] for mail in board.mails] == [queues.RECIPIENTS["design"]]
    assert [row["level"] for row in flags(board)] == ["nobody-stop"]


def test_112945_a_red_alert_stop_is_a_pass_log_line_only(board: Board, monkeypatch: pytest.MonkeyPatch) -> None:
    doing_designs(board, 1)
    Listing(board, monkeypatch, {"bli-000100-designer": queue_start.Presence(stopped_by="felix", stop_cause="red-alert")}).pass_()
    assert moves_to(board, "design-todo") == [] and board.mails == [] and flags(board) == []
    assert "stopped for a red alert, left alone" in (board.paths.out / queue_fill.LOG_FILE).read_text(encoding="utf-8")


def test_112945_before_act_after_nothing_happens(board: Board, monkeypatch: pytest.MonkeyPatch) -> None:
    doing_designs(board, 1, minutes=3)
    Listing(board, monkeypatch, {"bli-000100-designer": GONE}).pass_()
    assert moves_to(board, "design-todo") == [] and board.mails == []


def test_112945_at_most_act_per_pass_agents_are_woken_and_the_log_says_how_many_wait(board: Board, monkeypatch: pytest.MonkeyPatch) -> None:
    doing_designs(board, 4, priorities=("low", "high", "high", "high"))
    assert run(board.paths, "fill", "design", "off") == 0
    Listing(board, monkeypatch, {f"bli-0001{number:02d}-designer": GONE for number in range(4)}).pass_()
    assert sorted(mail["to"] for mail in board.mails) == [f"arch/bli-0001{number:02d}-designer" for number in (1, 2, 3)]
    assert "1 held back" in (board.paths.out / queue_fill.LOG_FILE).read_text(encoding="utf-8")


def test_112945_a_standing_stage_s_coordinator_is_woken_and_flow_lead_told(board: Board, monkeypatch: pytest.MonkeyPatch) -> None:
    write_item(board.paths.backlog, STAMP.format(0), "Todo", "imp, arch, install-doing")
    when = (board.today - timedelta(minutes=25)).isoformat(timespec="seconds")
    queues.Moves(board.paths.moves).append(queues.Move(when, "20261203000100", "install-todo", "install-doing", "2026-12-10-100000+0800-coord-release", "stage-move"))
    on(board.paths, "install")
    coordinator = queues.RECIPIENTS["install"].partition("/")[2]
    package = queue_retire.package_path(board.paths.backlog.parents[1], coordinator)
    package.mkdir(parents=True)
    try:
        Listing(board, monkeypatch, {coordinator: GONE}).pass_()
        assert [mail["to"] for mail in board.mails] == [queues.RECIPIENTS["install"], "wow/flow-lead"] and moves_to(board, "install-todo") == []
    finally:
        shutil.rmtree(package)


def test_112945_the_first_brief_after_a_wake_back_says_how_long_the_agent_had_no_session(board: Board, monkeypatch: pytest.MonkeyPatch) -> None:
    doing_designs(board, 1)
    Listing(board, monkeypatch, {"bli-000100-designer": GONE}).pass_()
    task = board.started[0][4]  # the task text itself: str() of the tuple escapes the apostrophe in the wait line
    assert "You had no session for 10 minutes" in task and queue_fill.WAIT_LINE.format(id="000100") in task


def test_112945_a_wake_mail_carries_the_wait_line(board: Board, monkeypatch: pytest.MonkeyPatch) -> None:
    doing_designs(board, 1)
    assert run(board.paths, "fill", "design", "off") == 0
    Listing(board, monkeypatch, {"bli-000100-designer": GONE}).pass_()
    assert queue_fill.WAIT_LINE.format(id="000100") in board.mails[0]["body"]


def test_112945_a_newer_session_end_sends_no_second_wake_mail_for_the_same_stay(board: Board, monkeypatch: pytest.MonkeyPatch) -> None:
    doing_designs(board, 1)
    assert run(board.paths, "fill", "design", "off") == 0
    Listing(board, monkeypatch, {"bli-000100-designer": GONE}).pass_()
    board.today += timedelta(minutes=6)
    newer = queue_start.Presence(live=False, last_active=int((board.today - timedelta(minutes=6)).timestamp()))
    Listing(board, monkeypatch, {"bli-000100-designer": newer}).pass_()
    assert len(board.mails) == 1 and [row["level"] for row in flags(board)] == ["nobody-wake"]


def test_112945_a_stop_by_felix_is_not_mailed_again_on_the_next_pass(board: Board, monkeypatch: pytest.MonkeyPatch) -> None:
    doing_designs(board, 1)
    listing = Listing(board, monkeypatch, {"bli-000100-designer": queue_start.Presence(stopped_by="felix")})
    listing.pass_()
    board.today += timedelta(minutes=6)
    listing.pass_()
    assert [mail["to"] for mail in board.mails] == ["wow/flow-lead"]


def test_112945_a_stage_with_fill_off_and_no_agent_package_is_told_to_the_coordinator_at_tell_after(board: Board, monkeypatch: pytest.MonkeyPatch) -> None:
    doing_designs(board, 1)
    assert run(board.paths, "fill", "design", "off") == 0
    listing = Listing(board, monkeypatch, {})
    listing.pass_()
    assert board.mails == []
    board.today += timedelta(minutes=16)
    listing.pass_()
    assert [(mail["to"], mail["subject"]) for mail in board.mails] == [(queues.RECIPIENTS["design"], "000100 nobody is on it in design-doing")]
    assert [row["level"] for row in flags(board)] == ["nobody-told"]


def test_112945_a_stage_with_fill_off_and_every_agent_stopped_by_itself_is_told_at_tell_after(board: Board, monkeypatch: pytest.MonkeyPatch) -> None:
    doing_designs(board, 1)
    assert run(board.paths, "fill", "design", "off") == 0
    listing = Listing(board, monkeypatch, {"bli-000100-designer": queue_start.Presence(stopped_by="bli-000100-designer", self_stop=True)})
    listing.pass_()
    assert board.mails == []
    board.today += timedelta(minutes=16)
    listing.pass_()
    assert [row["level"] for row in flags(board)] == ["nobody-told"]


def test_112945_a_stop_by_another_agent_on_a_standing_stage_is_told_to_flow_lead(board: Board, monkeypatch: pytest.MonkeyPatch) -> None:
    write_item(board.paths.backlog, STAMP.format(0), "Todo", "imp, arch, install-doing")
    when = (board.today - timedelta(minutes=25)).isoformat(timespec="seconds")
    queues.Moves(board.paths.moves).append(queues.Move(when, "20261203000100", "install-todo", "install-doing", "2026-12-10-100000+0800-coord-release", "stage-move"))
    on(board.paths, "install")
    coordinator = queues.RECIPIENTS["install"].partition("/")[2]
    package = queue_retire.package_path(board.paths.backlog.parents[1], coordinator)
    package.mkdir(parents=True)
    try:
        Listing(board, monkeypatch, {coordinator: queue_start.Presence(stopped_by="arch/coord-code")}).pass_()
        assert [mail["to"] for mail in board.mails] == ["wow/flow-lead"]
        assert [(row["level"], row["to"]) for row in flags(board)] == [("nobody-stop", "wow/flow-lead")]
    finally:
        shutil.rmtree(package)


def test_112945_the_numbered_agent_starts_with_a_stand_down_mail_to_the_old_one(board: Board, monkeypatch: pytest.MonkeyPatch) -> None:
    doing_designs(board, 1)
    earlier = (board.today - timedelta(minutes=40)).isoformat(timespec="seconds")
    queues.Moves(board.paths.moves).append(queues.Move(earlier, "20261203000100", "design-doing", "design-todo", "x", queues.BY_FILL, "fill: nobody on it: bli-000100-designer has had no session for 7 minutes"))
    Listing(board, monkeypatch, {"bli-000100-designer": GONE}).pass_()
    assert [(mail["to"], mail["subject"]) for mail in board.mails] == [("arch/bli-000100-designer", "000100 design: stand down")]
    assert "arch/bli-000100-designer-2 has this item now" in board.mails[0]["body"]


def test_112945_a_paused_item_with_nobody_on_it_is_left_alone(board: Board, monkeypatch: pytest.MonkeyPatch) -> None:
    doing_designs(board, 1)
    write_item(board.paths.backlog, STAMP.format(0), "Todo", "imp, arch, pause, design-doing")
    Listing(board, monkeypatch, {"bli-000100-designer": GONE}).pass_()
    assert moves_to(board, "design-todo") == [] and board.mails == [] and board.started == []
