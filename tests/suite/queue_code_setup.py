"""
Shared setup for the tests in tests/queue_code (a plugin, since two conftest.py files clash): no redraw after a move and no git read for the flow's measures unless a test asks.
"""

import sys

from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent.parent / "release" / "user" / "local-reported-scripts"))

import _queue_commit as queue_commit  # noqa: E402
import _queue_measures as queue_measures  # noqa: E402
import _queues as queues  # noqa: E402


@pytest.fixture(autouse=True)
def mail_log(request: pytest.FixtureRequest, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    if "queue_code" not in request.path.parts:
        return
    monkeypatch.setattr(queues, "MAIL_FAILURES", str(tmp_path / "mail-failures.log"))


@pytest.fixture(autouse=True)
def drawing_copy(request: pytest.FixtureRequest, monkeypatch: pytest.MonkeyPatch) -> None:
    # 052127: arch's tests run beside the backlog, so DRAWS is true there; misk's copy has none beside it, so these tests make it draw
    if "queue_code" not in request.path.parts:
        return
    monkeypatch.setattr(queues, "DRAWS", True)


@pytest.fixture(autouse=True)
def no_redraw_after_a_move(request: pytest.FixtureRequest, monkeypatch: pytest.MonkeyPatch) -> None:
    if "queue_code" not in request.path.parts:
        return
    monkeypatch.setattr(queues, "DRAW_AFTER_MOVE", False)


@pytest.fixture(autouse=True)
def no_retire_after_a_move(request: pytest.FixtureRequest, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(queues, "RETIRE_AFTER_MOVE", False)
    if request.path.name != "test_queue_retire.py":
        monkeypatch.setattr(queues.queue_retire, "microspaces", lambda root, run=None: {})


@pytest.fixture(autouse=True)
def no_git_history(request: pytest.FixtureRequest, monkeypatch: pytest.MonkeyPatch) -> None:
    if "queue_code" not in request.path.parts:
        return
    monkeypatch.setattr(queue_measures, "history", lambda cache, repo, write: [])


@pytest.fixture(autouse=True)
def no_commit_of_queue_changes(monkeypatch: pytest.MonkeyPatch) -> None:
    """
    022345: the queue tool commits its own changes; a test turns that on only in a repository of its own.
    """
    monkeypatch.setattr(queue_commit, "ENABLED", False)
