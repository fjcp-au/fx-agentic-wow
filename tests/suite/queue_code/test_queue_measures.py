"""
Tests for the flow's measures: git history parsing, latency without holds, weekly figures and the kept baseline.
"""

import json
import subprocess
import sys
from datetime import datetime, timedelta
from pathlib  import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent / "release" / "user" / "local-reported-scripts"))

import _backlog as backlog  # noqa: E402
import _queue_measures as measures  # noqa: E402

ORDER = ("code", "review-code", "test")


@pytest.fixture(autouse=True)
def no_git_history() -> None:
    """
    Here the real history function runs, so the shared stand-in is replaced.
    """


def parse(tag: str) -> tuple[str, str] | None:
    queue, _, state = tag.rpartition("-")
    return (queue, state) if queue in ORDER else None


def at(day: int, hour: int = 0) -> datetime:
    return datetime.fromisoformat(f"2026-12-{day:02d}T{hour:02d}:00:00+08:00")


PATCH = """\
@@2026-12-01T10:00:00+08:00
diff --git a/docs/product-backlog/20261201000001-first.md b/docs/product-backlog/20261201000001-first.md
--- /dev/null
+++ b/docs/product-backlog/20261201000001-first.md
+status: todo
+tags: [imp, arch, code-todo]
@@2026-12-02T10:00:00+08:00
diff --git a/docs/product-backlog/20261201000001-first.md b/docs/product-backlog/20261201000001-first.md
--- a/docs/product-backlog/20261201000001-first.md
+++ b/docs/product-backlog/20261201000001-first.md
-tags: [imp, arch, code-todo]
+tags: [imp, arch, needs-human, code-doing]
@@2026-12-03T10:00:00+08:00
diff --git a/docs/product-backlog/20261201000001-first.md b/docs/product-backlog/20261201000001-first.md
deleted file mode 100644
--- a/docs/product-backlog/20261201000001-first.md
+++ /dev/null
-status: done
-tags: [imp, arch]
diff --git a/docs/product-backlog/z_archive/20261201000001-first.md b/docs/product-backlog/z_archive/20261201000001-first.md
--- /dev/null
+++ b/docs/product-backlog/z_archive/20261201000001-first.md
+status: done
+tags: [imp, arch]
"""


def test_a_patch_gives_one_change_per_item_per_commit_and_none_for_a_plain_archive_move() -> None:
    created, moved = measures.changes_from_patch(PATCH)
    assert (created.old_tags, created.new_tags, created.new_status) == (None, ("imp", "arch", "code-todo"), "todo")
    assert (moved.old_tags, moved.new_tags) == (("imp", "arch", "code-todo"), ("imp", "arch", "needs-human", "code-doing"))
    assert len(measures.changes_from_patch(PATCH)) == 2


def test_a_change_survives_its_json_form() -> None:
    [change, _] = measures.changes_from_patch(PATCH)
    assert measures.Change.from_json(change.to_json()) == change


def change(time: datetime, old: tuple[str, ...] | None, new: tuple[str, ...] | None, old_status: str = "todo", new_status: str = "todo") -> measures.Change:
    return measures.Change(time, "1", old, new, old_status, new_status)


def life() -> measures.Life:
    changes = [
        change(at(1), None, ("code-todo",)),
        change(at(2), ("code-todo",), ("code-doing", "needs-human")),
        change(at(3), ("code-doing", "needs-human"), ("code-doing",)),
        change(at(5), ("code-doing",), ("review-code-todo",)),
        change(at(6), ("review-code-todo",), ("code-todo",)),
        change(at(8), ("code-todo",), ("imp",), "doing", "done"),
    ]
    [found] = measures.Flow.from_sources(changes, [], None).lives
    return found


def test_a_life_has_its_moves_its_close_its_holds_and_its_questions() -> None:
    found = life()
    assert [step.target for step in found.steps] == ["filed", "code-todo", "code-doing", "review-code-todo", "code-todo"]
    assert found.closed == at(8) and found.holds == ((at(2), at(3)),) and found.asks == (at(2),)


def test_latency_leaves_out_the_time_held_on_felix() -> None:
    assert life().latency() == timedelta(days=6).total_seconds()


def test_a_send_back_is_a_move_to_an_earlier_stage() -> None:
    [back] = life().backs(ORDER, parse)
    assert (back.source, back.target) == ("review-code-todo", "code-todo")


def test_an_open_hold_ends_when_the_item_closes_and_a_life_without_a_close_has_no_latency() -> None:
    open_ = [change(at(1), None, ("code-todo", backlog.PAUSE)), change(at(4), ("code-todo", backlog.PAUSE), ("imp",), "todo", "done")]
    [found] = measures.Flow.from_sources(open_, [], None).lives
    assert found.holds == ((at(1), at(4)),) and found.latency() == 0.0
    [unclosed] = measures.Flow.from_sources([change(at(1), None, ("code-todo",))], [], None).lives
    assert unclosed.latency() is None
    held = measures.Flow.from_sources([change(at(1), None, ("code-todo", "needs-human"))], [], None).lives[0]
    assert held.holds == ((at(1), at(1)),)


def test_the_log_rules_after_the_cutoff_and_git_before_it() -> None:
    changes = [change(at(1), None, ("code-todo",)), change(at(9), ("code-todo",), ("review-code-todo",))]
    moves   = [(at(9), "1", "code-todo", "test-todo"), (at(10), "1", "test-todo", "closed"), (at(11), "1", "x", "dropped"), (at(12), "1", "same", "same"), (at(2), "1", "old", "ignored")]
    [found] = measures.Flow.from_sources(changes, moves, at(5)).lives
    assert [step.target for step in found.steps] == ["filed", "code-todo", "test-todo"] and found.closed == at(10)


def test_weeks_count_releases_latency_spread_send_backs_and_questions() -> None:
    flow = measures.Flow.from_sources([
        change(at(7), None, ("code-todo",)),
        change(at(7, 1), ("code-todo",), ("review-code-todo", "needs-human")),
        change(at(8), ("review-code-todo", "needs-human"), ("code-todo",)),
        change(at(9), ("code-todo",), ("imp",), "doing", "done"),
    ], [], None)
    [week] = measures.weeks(flow, ORDER, parse, at(14), None)
    assert (week.released, week.backs, week.asks, week.source) == (1, 1, 1, "git")
    assert week.per_hour == pytest.approx(1 / week.hours) and week.asks_each == 1
    assert week.median == week.p90 and week.steadiness == pytest.approx(2.449, abs=0.001)


def test_a_parent_is_no_release_of_its_own() -> None:
    changes = [
        measures.Change(at(1), "20261201000001", None, ("code-todo", "parent-000002"), "", "todo"),
        measures.Change(at(2), "20261201000001", ("code-todo", "parent-000002"), ("imp",), "todo", "done"),
        measures.Change(at(1), "20261201000002", None, ("code-todo",), "", "todo"),
        measures.Change(at(2), "20261201000002", ("code-todo",), ("imp",), "todo", "done"),
    ]
    assert [life.item for life in measures.Flow.from_sources(changes, [], None).lives] == ["20261201000001"]


def test_weeks_before_stage_tags_and_questions_were_recorded_show_no_count_not_zero() -> None:
    flow = measures.Flow.from_sources([
        measures.Change(at(1), "1", None, ("imp",), "", "todo"),
        measures.Change(at(2), "1", ("imp",), ("imp",), "todo", "done"),
        change(at(9), None, ("code-todo", "needs-human")),
    ], [], None)
    early, late = measures.weeks(flow, ORDER, parse, at(14), None)
    assert (early.backs, early.asks, early.asks_each) == (None, None, None) and early.released == 1
    assert (late.backs, late.asks) == (0, 1)
    assert measures.report([early]).splitlines()[1].split()[6:8] == ["-", "-"]


def test_the_current_week_counts_only_the_days_up_to_now() -> None:
    flow = measures.Flow.from_sources([change(at(7), None, ("code-todo",)), change(at(8), ("code-todo",), ("imp",), "todo", "done")], [], None)
    [week] = measures.weeks(flow, ORDER, parse, at(9), None)
    assert week.steadiness == pytest.approx(1.0)
    assert measures.weeks(flow, ORDER, parse, at(7), None)[0].steadiness is None


def test_the_report_has_a_row_per_week_and_says_when_there_is_nothing() -> None:
    assert measures.report([]) == "no moves recorded yet"
    row = measures.Week(at(7), 100.0, 0, None, None, None, 0, 0, "log")
    assert measures.report([row]).splitlines()[1].split() == ["2026-12-07", "0", "0.000", "-", "-", "-", "0", "-", "log"]


def git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@t", *args], capture_output=True, text=True, check=True).stdout


def move(repo: Path, tag: str, name: str = "20261201000000-a.md") -> None:
    file = repo / "docs" / "product-backlog" / name
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(f"---\ntags: [{tag}]\n---\n", encoding="utf-8")
    git(repo, "add", "-A")
    git(repo, "commit", "-m", tag)


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    git(tmp_path, "init", "-q", "-b", "main")
    move(tmp_path, "code-todo")
    return tmp_path


def write(path: Path, text: str) -> None:
    path.write_text(text, encoding="utf-8")


def test_a_second_draw_reads_only_the_new_commits_and_equals_a_full_scan(repo: Path, tmp_path_factory: pytest.TempPathFactory, monkeypatch: pytest.MonkeyPatch) -> None:
    cache = tmp_path_factory.mktemp("c") / "cache.json"
    asked: list[str] = []
    real = measures.changes_from_git
    monkeypatch.setattr(measures, "changes_from_git", lambda where, revisions: asked.append(revisions) or real(where, revisions))
    first = measures.history(cache, repo, write)
    first_id = git(repo, "rev-parse", "HEAD").strip()
    move(repo, "code-doing")
    second_id = git(repo, "rev-parse", "HEAD").strip()
    second = measures.history(cache, repo, write)
    assert asked == [first_id, f"{first_id}..{second_id}"]
    assert len(first) == 1 and second[:1] == first and second == measures.changes_from_git(repo, "HEAD") and len(second) == 2
    assert json.loads(cache.read_text(encoding="utf-8"))["head"] == git(repo, "rev-parse", "HEAD").strip()


def test_an_unchanged_head_writes_nothing(repo: Path, tmp_path_factory: pytest.TempPathFactory) -> None:
    cache = tmp_path_factory.mktemp("c") / "cache.json"
    measures.history(cache, repo, write)
    stamp = cache.stat().st_mtime_ns
    measures.history(cache, repo, lambda path, text: pytest.fail("written"))
    assert cache.stat().st_mtime_ns == stamp


def test_a_rewritten_history_is_scanned_in_full(repo: Path, tmp_path_factory: pytest.TempPathFactory) -> None:
    cache = tmp_path_factory.mktemp("c") / "cache.json"
    move(repo, "code-doing")
    measures.history(cache, repo, write)
    git(repo, "reset", "-q", "--hard", "HEAD~1")
    move(repo, "test-todo")
    assert measures.history(cache, repo, write) == measures.changes_from_git(repo, "HEAD")


def test_an_unknown_cached_commit_is_scanned_in_full(repo: Path, tmp_path_factory: pytest.TempPathFactory) -> None:
    cache = tmp_path_factory.mktemp("c") / "cache.json"
    write(cache, json.dumps({"head": "0" * 40, "changes": []}))
    assert len(measures.history(cache, repo, write)) == 1


@pytest.mark.parametrize("text", ["{torn", "{}", '{"cutoff": "x", "changes": []}', '{"head": 1, "changes": 5}'])
def test_an_unreadable_or_old_cache_is_rebuilt(repo: Path, tmp_path_factory: pytest.TempPathFactory, text: str) -> None:
    cache = tmp_path_factory.mktemp("c") / "cache.json"
    write(cache, text)
    assert len(measures.history(cache, repo, write)) == 1


def test_a_merge_commit_gives_the_same_changes_both_ways(repo: Path, tmp_path_factory: pytest.TempPathFactory) -> None:
    cache = tmp_path_factory.mktemp("c") / "cache.json"
    measures.history(cache, repo, write)
    git(repo, "switch", "-q", "-c", "side")
    move(repo, "code-doing", "20261202000000-b.md")
    git(repo, "switch", "-q", "main")
    move(repo, "test-todo")
    git(repo, "merge", "-q", "--no-ff", "side", "-m", "merge")
    assert sorted(measures.history(cache, repo, write), key=repr) == sorted(measures.changes_from_git(repo, "HEAD"), key=repr)


def test_git_is_asked_for_the_item_files_in_the_revisions(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    seen: list[list[str]] = []

    class Done:
        stdout = PATCH

    monkeypatch.setattr(measures.subprocess, "run", lambda command, **kwargs: seen.append(command) or Done())
    assert len(measures.changes_from_git(tmp_path, "a..b")) == 2
    assert "a..b" in seen[0] and seen[0][-2:] == ["--", "docs/product-backlog"]
