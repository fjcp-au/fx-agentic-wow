import json
import os
import subprocess
from datetime import datetime, timedelta, timezone
from pathlib  import Path

import pytest

import sys

sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent / "release" / "user" / "local-reported-scripts"))

import _queue_work as queue_work  # noqa: E402

ZONE = timezone(timedelta(hours=8))
NOON = datetime(2026, 12, 9, 12, 0, tzinfo=ZONE)


def parse(tag: str) -> tuple[str, str] | None:
    name, _, state = tag.rpartition("-")
    return (name, state) if name in ("code", "review-code") and state in queue_work.STATES else None


def minutes(count: int) -> datetime:
    return NOON + timedelta(minutes=count)


def commit(repo: Path, message: str, when: datetime) -> None:
    env = {"GIT_AUTHOR_DATE": when.isoformat(), "GIT_COMMITTER_DATE": when.isoformat(), "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t", "PATH": "/usr/bin:/bin", **({"DEVELOPER_DIR": os.environ["DEVELOPER_DIR"]} if "DEVELOPER_DIR" in os.environ else {})}
    subprocess.run(["git", "-C", str(repo), "commit", "--allow-empty", "-m", message], check=True, capture_output=True, env=env)


@pytest.fixture
def repos(tmp_path: Path) -> Path:
    folder = tmp_path / "repos" / "one"
    folder.mkdir(parents=True)
    subprocess.run(["git", "-C", str(folder), "init", "-b", "main"], check=True, capture_output=True)
    return tmp_path / "repos"


def test_segments_end_at_the_next_move_and_skip_a_move_that_changes_nothing() -> None:
    moves = [(minutes(0), "", "code-todo"), (minutes(5), "code-todo", "code-doing"), (minutes(6), "code-doing", "code-doing"), (minutes(20), "code-doing", "closed")]
    found = queue_work.segments(moves, parse)
    assert [(each.stage, each.state, each.start, each.end) for each in found] == [("code", "todo", minutes(0), minutes(5)), ("code", "doing", minutes(5), minutes(20))]


def test_a_commit_that_touches_only_the_queue_bookkeeping_is_no_work(repos: Path) -> None:
    (repos / "one" / "docs" / "product-backlog").mkdir(parents=True)
    (repos / "one" / "docs" / "product-backlog" / "item.md").write_text("a", encoding="utf-8")
    subprocess.run(["git", "-C", str(repos / "one"), "add", "."], check=True, capture_output=True)
    commit(repos / "one", "verdict on 095811", minutes(1))
    (repos / "one" / "code.py").write_text("b", encoding="utf-8")
    (repos / "one" / "docs" / "product-backlog" / "item.md").write_text("c", encoding="utf-8")
    subprocess.run(["git", "-C", str(repos / "one"), "add", "."], check=True, capture_output=True)
    commit(repos / "one", "the change (095811)", minutes(2))
    assert [each.start for each in queue_work.commits(repos, "095811")] == [minutes(2)]


def test_commits_are_found_by_the_six_digit_id_in_every_repo(repos: Path) -> None:
    commit(repos / "one", "fix it (095811)", minutes(3))
    commit(repos / "one", "another item 1095811", minutes(4))
    commit(repos / "one", "unrelated", minutes(5))
    found = queue_work.commits(repos, "095811")
    assert [each.start for each in found] == [minutes(3)]


def test_held_slots_run_from_the_grant_back_by_the_held_seconds(tmp_path: Path) -> None:
    slots = tmp_path / "slots.jsonl"
    lines = [
        {"ts": minutes(10).isoformat(), "event": "free", "item": "20261209095811", "held": 120},
        {"ts": minutes(12).isoformat(), "event": "free", "item": "20261209000001", "held": 60},
        {"ts": minutes(14).isoformat(), "event": "lapse", "item": "000001,095811", "held": 60},
        {"ts": minutes(15).isoformat(), "event": "claim", "item": "095811"},
    ]
    slots.write_text("\n".join(json.dumps(each) for each in lines) + "\nnot json\n", encoding="utf-8")
    found = queue_work.held_slots(slots, "095811")
    assert [(each.start, each.end) for each in found] == [(minutes(8), minutes(10)), (minutes(13), minutes(14))]


def test_a_missing_slots_file_holds_nothing(tmp_path: Path) -> None:
    assert queue_work.held_slots(tmp_path / "none.jsonl", "095811") == []


def test_the_report_puts_work_in_the_stage_the_item_stood_in() -> None:
    moves = [(minutes(0), "", "code-todo"), (minutes(5), "code-todo", "code-doing"), (minutes(30), "code-doing", "review-code-todo"), (minutes(40), "review-code-todo", "review-code-doing")]
    work  = [queue_work.Activity(minutes(2), minutes(2), "commit"), queue_work.Activity(minutes(10), minutes(10), "commit"), queue_work.Activity(minutes(12), minutes(16), "slot"), queue_work.Activity(minutes(45), minutes(45), "commit")]
    lines = queue_work.report("095811 title", moves, parse, work, minutes(50)).splitlines()
    assert lines[0] == "095811 title"
    assert "code" in lines[2] and "5.0 m" in lines[2] and "25.0 m" in lines[2]
    assert lines[2].endswith(f"{minutes(2).strftime(queue_work.SHOWN)} to {minutes(16).strftime(queue_work.SHOWN)} (14 m): 2 commits, 4 m held")
    assert lines[3].endswith(f"{minutes(45).strftime(queue_work.SHOWN)} to {minutes(45).strftime(queue_work.SHOWN)} (0 m): 1 commit, 0 m held")


def test_a_stage_with_no_work_says_so() -> None:
    lines = queue_work.report("x", [(minutes(0), "", "code-todo")], parse, [], minutes(3)).splitlines()
    assert lines[2].endswith("no commit or build slot found")


def test_an_item_with_no_moves_says_so() -> None:
    assert queue_work.report("x", [], parse, [], minutes(3)) == "x\nno stage moves logged for it"
