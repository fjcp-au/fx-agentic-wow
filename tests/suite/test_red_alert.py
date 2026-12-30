"""
Tests for the Red Alert (090533) in the build queue, the queue code's fill pass and the two copies of the reader.
"""

import runpy
import time
import tomllib

from pathlib import Path

import pytest

import _red_alert

from test_build_queue import Queue, queue  # noqa: F401

TOPIC  = 'topic   = "red alert"\nstarted = "2026-12-22T20:15:00+11:00"\nby      = "felix"\n'
ROOT   = Path(__file__).parent.parent.parent / "release" / "user"


def alert(extra: str = "") -> None:
    _red_alert.RECORD.write_text(TOPIC + extra, encoding="utf-8")


def test_the_two_copies_of_the_reader_are_the_same_bytes() -> None:
    assert (ROOT / "safe-scripts/_red_alert.py").read_bytes() == (ROOT / "local-reported-scripts/_red_alert.py").read_bytes()


def test_no_claim_is_granted_during_an_alert(queue: Queue) -> None:
    queue.limits("[builds]\nlimit = 2\n")
    alert()

    assert queue.run("a", "claim", "1") != 0
    assert queue.claims() == []


def test_set_limit_during_an_alert_refuses_a_non_ascii_digit(queue: Queue) -> None:
    alert()

    assert queue.run("a", "set", "--key", "limit", "--value", "²") != 0
    assert "builds" not in _red_alert.read()


def test_set_limit_during_an_alert_works_when_queues_toml_holds_the_limit(queue: Queue) -> None:
    folder = queue.macro / "fx-agents-arch" / "docs" / "queues"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "queues.toml").write_text("[heavy]\nlimit = 2\n", encoding="utf-8")
    alert()

    assert queue.run("a", "set", "--key", "limit", "--value", "1") == 0
    assert _red_alert.builds() == 1


def test_the_records_builds_is_the_limit_during_an_alert(queue: Queue) -> None:
    queue.limits("[builds]\nlimit = 0\n")
    alert("builds = 1\n")
    queue.run("a", "claim", "1")

    assert [each["state"] for each in queue.claims()] == ["held"]


def test_a_waiting_run_ends_at_once_during_an_alert(queue: Queue, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(time, "sleep", lambda seconds: None)
    queue.limits("[builds]\nlimit = 2\n")
    alert()

    assert queue.run("a", "run", "1", "--", "cargo", "test") != 0
    assert queue.ran == []
    assert queue.claims() == []


def test_set_limit_during_an_alert_writes_builds_and_keeps_the_topic(queue: Queue) -> None:
    queue.limits("[builds]\nlimit = 2\n")
    alert()

    assert queue.run("a", "set", "--key", "limit", "--value", "1") == 0

    record = tomllib.loads(_red_alert.RECORD.read_text(encoding="utf-8"))
    assert record["builds"] == 1
    assert record["topic"] == "red alert"
    assert "limit = 2" in (queue.macro / ".macrospace" / "queues" / "build-queue.toml").read_text(encoding="utf-8")


def test_set_limit_during_an_alert_needs_a_number(queue: Queue) -> None:
    alert()

    assert queue.run("a", "set", "--key", "limit", "--value", "none") != 0
    assert "builds" not in _red_alert.read()


def controls(**fields: object):
    space = runpy.run_path(str(ROOT / "safe-scripts" / "build-queue.py"), run_name="build_queue_for_test")
    return space["Controls"](**{"limit": 2, "entrance": None, "enforce": True, "cooling": True, "sent_back_grace": 300, **fields})


def test_the_alerts_builds_stays_under_the_heat_cap() -> None:
    alert("builds = 3\n")

    assert controls(heat=1).effective == 1
    assert controls().effective == 3


def test_the_alerts_builds_is_zero_while_the_disk_is_low() -> None:
    alert("builds = 3\n")

    assert controls(min_free_gib=10, free_gib=1).effective == 0


def test_set_builds_without_an_alert_writes_nothing() -> None:
    assert _red_alert.set_builds(1) is False
    assert not _red_alert.RECORD.exists()


def test_set_builds_refuses_a_record_it_cannot_write_back_whole() -> None:
    alert("extra = [1, 2]\n")
    before = _red_alert.RECORD.read_text(encoding="utf-8")

    assert _red_alert.set_builds(1) is False
    assert _red_alert.RECORD.read_text(encoding="utf-8") == before


def test_set_builds_writes_every_kind_of_value_back() -> None:
    alert('flag = true\nratio = 1.5\nwhen = 2026-12-22T20:15:00+11:00\nday = 2026-12-22\nclock = 20:15:00\nnote = "café 🚨"\n')

    assert _red_alert.set_builds(2) is True
    record = _red_alert.read()
    assert record is not None and record["builds"] == 2 and record["flag"] is True
    assert record["ratio"] == 1.5 and record["note"] == "café 🚨"
    assert str(record["when"]) == "2026-12-22 20:15:00+11:00" and str(record["day"]) == "2026-12-22" and str(record["clock"]) == "20:15:00"
