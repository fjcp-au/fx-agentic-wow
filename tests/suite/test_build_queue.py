import json
import os
import re
import runpy
import shutil
import subprocess
import sys
import time
import tomllib

from collections import namedtuple
from collections.abc import Callable
from datetime    import datetime
from pathlib   import Path

import pytest

from conftest import SCRIPTS_DIR


STAMP = "2026-12-06-000538+0800"


class Queue:
    def __init__(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        self.macro = tmp_path / "macro"
        self.mail: list[tuple[str, str]] = []
        self.mail_result: int | type[BaseException] = 0
        self.heat: int | str | type[BaseException] | None = 0
        self.free_gib: float | None = 100.0
        self.disk_reads = 0
        self.ran: list[list[str]] = []
        self.ran_kwargs: list[dict] = []
        self.signals: list[int] = []
        self.spawn_error: type[BaseException] | None = None
        self.command_effect: Callable[[], int] = lambda: 0
        self.monkeypatch = monkeypatch
        self.home        = tmp_path / "home"
        self.thermal     = self.home / ".local" / "state" / "fx-agents" / "thermal"

        self.packages    = True
        self.wake: str | type[Exception] | None = None

        monkeypatch.setenv("HOME", str(self.home))
        monkeypatch.setenv("MICA_QUEUE_AGENT_SUFFIX", ".pkg")
        (self.macro / ".macrospace").mkdir(parents=True)
        (self.home / ".config" / "fx-agents").mkdir(parents=True)
        (self.home / ".config" / "fx-agents" / "macrospace.toml").write_text(f'[build-queue]\nhome = "{self.macro / ".macrospace"}"\n', encoding="utf-8")
        self.repo("misk")
        self.limits("[builds]\nlimit = 2\n")
        self.admitted: str | BaseException | None = None  # what the queues tool prints (or raises); none = every item the backlog holds
        self.admitted_code = 0
        self.queues_calls: list[list[str]] = []
        self.queues_kwargs: list[dict] = []
        self.build_test_limit("5")
        monkeypatch.setattr(subprocess, "run", self._send)
        monkeypatch.setattr(subprocess, "Popen", self._spawn)
        monkeypatch.setattr(shutil, "disk_usage", self._usage)

    def _usage(self, path: Path) -> tuple[int, int, int]:
        assert path == Path("/System/Volumes/Data")
        self.disk_reads += 1

        if self.free_gib is None:
            raise OSError("no such volume")

        return namedtuple("usage", "total used free")(2 ** 40, 0, int(self.free_gib * 2 ** 30))

    def repo(self, code: str) -> Path:
        root = self.macro / f"fx-{code}"
        (root / ".microspace").mkdir(parents=True, exist_ok=True)
        (root / ".microspace" / "config.toml").write_text(f'[mail]\naddress = "{code}"\n', encoding="utf-8")
        return root

    def limits(self, text: str, enforce: bool = True, cooling: bool = True) -> None:
        """
        Write build-queue.toml, enforced and with cooling on unless asked otherwise, and with the required sent-back-grace (034639), as the tests mostly need; a leading [builds] line is dropped
        """
        text = text.removeprefix("[builds]\n")
        text = "sent-back-grace = 300\n" + text if "sent-back-grace" not in text else text
        text = f"cooling = {str(cooling).lower()}\n" + text if "cooling" not in text else text
        text = "enforce = true\n" + text if enforce and "enforce" not in text else text
        (self.macro / ".macrospace" / "queues").mkdir(exist_ok=True)
        (self.macro / ".macrospace" / "queues" / "build-queue.toml").write_text(text, encoding="utf-8")

    def run(self, who: str, *args: str, code: str = "misk") -> int:
        root = self.repo(code)

        if self.packages:
            self.package(root, who)

        self.monkeypatch.setenv("MICA_MICROSPACE_ROOT", str(root))
        self.monkeypatch.setenv("MICA_AGENT", f"{self.stamp(who)}-{who}")
        self.monkeypatch.setattr(sys, "argv", ["build-queue", *self._flags(args)])

        try:
            runpy.run_path(str(SCRIPTS_DIR / "build-queue.py"), run_name="__main__")
        except SystemExit as e:
            if isinstance(e.code, str):
                print(e.code, file=sys.stderr)
            return e.code if isinstance(e.code, int) else (0 if e.code is None else 1)

        raise AssertionError("returned without SystemExit")

    @staticmethod
    def stamp(who: str) -> str:
        """
        Each agent has its own start stamp, as in life; agent a keeps the stamp the older tests name
        """
        return STAMP if who == "a" else f"2026-12-06-0005{10 + sum(map(ord, who)) % 50}+0800"

    def package(self, root: Path, who: str, folder: str = "", stamp: str | None = None) -> Path:
        """
        An agent's package for the gone test: NAME.pkg/agent.json (the sandbox refuses *.agent folders), in the repo or a folder of it
        """
        path = root / folder / f"{who}.pkg"
        path.mkdir(parents=True, exist_ok=True)
        (path / "agent.json").write_text(json.dumps({"stamp": stamp or self.stamp(who), "name": who}), encoding="utf-8")
        return path

    @staticmethod
    def _flags(args: tuple[str, ...]) -> list[str]:
        """
        The way MICA passes arguments: --name value
        """
        command, *rest = args
        item  = ["--item", rest.pop(0)] if rest and not rest[0].startswith("--") else []
        return ["--command", command, *item, *rest]

    def item(self, item: str, tags: str, before: str | None = None, body: str = "") -> None:
        folder = self.macro / "fx-agents-arch" / "docs" / "product-backlog"
        folder.mkdir(parents=True, exist_ok=True)
        line = f"before: {before}\n" if before is not None else ""
        (folder / f"20261206{item}-some-title.md").write_text(f"---\nstatus: todo\n{line}tags: [{tags}]\n---\n\n# Title\n{body}", encoding="utf-8")

    def holders(self) -> list[str]:
        return [each["agent"].split("-", 4)[-1] for each in self.claims() if each["state"] != "waiting"]

    def claims(self) -> list[dict]:
        return json.loads((self.macro / ".macrospace" / "queues" / "builds.json").read_text(encoding="utf-8"))["claims"]

    def events(self) -> list[dict]:
        path = self.macro / ".macrospace" / "queues" / "slots.jsonl"
        return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()] if path.is_file() else []

    def age(self, who: str, field: str, seconds: float) -> None:
        """
        Make the agent's claim older: move its time field back
        """
        path = self.macro / ".macrospace" / "queues" / "builds.json"
        data = json.loads(path.read_text(encoding="utf-8"))

        for each in data["claims"]:
            if each["agent"].endswith(f"-{who}"):
                each[field] -= seconds

        path.write_text(json.dumps(data), encoding="utf-8")

    def thermal_log(self, *rows: tuple[float, int, float]) -> None:
        """
        Write maha's heat log from (minutes ago, level, watts) rows, one file for each day they fall on
        """
        days: dict[str, list[dict]] = {}

        for ago, level, watts in rows:
            when = datetime.fromtimestamp(time.time() - ago * 60).astimezone()
            days.setdefault(str(when.date()), []).append({"at": when.isoformat(timespec="seconds"), "level": level, "watts": watts})

        self.thermal.mkdir(parents=True, exist_ok=True)

        for day, lines in days.items():
            (self.thermal / f"{day}.jsonl").write_text("".join(json.dumps(each) + "\n" for each in lines), encoding="utf-8")

    def steady(self, watts: float, *, then: tuple[tuple[float, int, float], ...] = ()) -> None:
        """
        The last 10 minutes at the given watts and nominal heat, one line a minute, after any older rows
        """
        self.thermal_log(*then, *((ago, 0, watts) for ago in range(9, -1, -1)))

    def log_lines(self) -> list[str]:
        path = self.macro / ".macrospace" / "queues" / "builds.log"
        return path.read_text(encoding="utf-8").splitlines() if path.is_file() else []

    def moves(self, count: int, watts: float) -> tuple[tuple[float, int, float], ...]:
        """
        Rows with `count` moves up to heavy, each after three lines at the given watts, 30 minutes apart, starting an hour back
        """
        base = 60
        return tuple(row for each in range(count) for row in ((base + each * 30 + 3, 0, watts), (base + each * 30 + 2, 0, watts), (base + each * 30 + 1, 0, watts), (base + each * 30, 2, watts + 5)))

    def _spawn(self, cmd: list[str], **kwargs: object) -> "Child":
        if self.spawn_error is not None:
            raise self.spawn_error

        self.ran.append(cmd)
        self.ran_kwargs.append(kwargs)
        return Child(self)

    def build_test_limit(self, limit: str | None, extra: str = "") -> None:
        """
        Write arch's queues.toml with build-test's limit (a TOML value such as 5 or \"none\"), or no file when none is given
        """
        path = self.macro / "fx-agents-arch" / "docs" / "queues" / "queues.toml"
        path.parent.mkdir(parents=True, exist_ok=True)

        if limit is None:
            path.unlink(missing_ok=True)
        else:
            path.write_text(f"[build-test]\nopen-for = \"immediate\"\nlimit = {limit}\n{extra}", encoding="utf-8")

    def _queues(self, cmd: list[str], kwargs: dict) -> subprocess.CompletedProcess[str]:
        self.queues_calls.append(cmd)
        self.queues_kwargs.append(kwargs)

        if isinstance(self.admitted, BaseException):
            raise self.admitted

        if self.admitted is not None:
            return subprocess.CompletedProcess(cmd, self.admitted_code, self.admitted if not self.admitted_code else "", self.admitted if self.admitted_code else "")

        folder = self.macro / "fx-agents-arch" / "docs" / "product-backlog"
        ids    = [path.name[8:14] for path in sorted(folder.glob("*.md")) if re.match(r"\d{14}-", path.name)] if folder.is_dir() else []
        return subprocess.CompletedProcess(cmd, 0, "".join(f"{each}\n" for each in ids), "")

    def _send(self, cmd: list[str], **kwargs: object) -> subprocess.CompletedProcess[str]:
        if cmd[3:5] == ["--command", "next"]:
            return self._queues(cmd, kwargs)

        if cmd[0] == "notifyutil":
            return self._notify(cmd)

        if cmd[0] == "/usr/sbin/sysctl":
            if isinstance(self.wake, type):
                raise self.wake()

            return subprocess.CompletedProcess(cmd, 0 if self.wake is not None else 1, self.wake or "", "")

        assert cmd[0] == "fx-macromail"
        self.mail.append((cmd[cmd.index("--address") + 1], str(kwargs["input"])))
        assert kwargs["timeout"]

        if not kwargs.get("capture_output"):
            print("20261208104117-misk-arch")
            print("note: copied to arch", file=sys.stderr)

        if isinstance(self.mail_result, type):
            raise self.mail_result()

        return subprocess.CompletedProcess(cmd, self.mail_result)


    def _notify(self, cmd: list[str]) -> subprocess.CompletedProcess[str]:
        assert cmd == ["notifyutil", "-g", "com.apple.system.thermalpressurelevel"]

        match self.heat:
            case None:             return subprocess.CompletedProcess(cmd, 1, "", "")
            case int(level):       return subprocess.CompletedProcess(cmd, 0, f"com.apple.system.thermalpressurelevel {level}\n", "")
            case str(text):        return subprocess.CompletedProcess(cmd, 0, text, "")
            case _:                raise self.heat()


class Child:
    def __init__(self, queue: Queue) -> None:
        self.queue = queue

    def wait(self) -> int:
        return self.queue.command_effect()

    def send_signal(self, signum: int) -> None:
        self.queue.signals.append(signum)


@pytest.fixture
def queue(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Queue:
    return Queue(tmp_path, monkeypatch)


def test_a_claim_with_room_goes(queue: Queue, capsys: pytest.CaptureFixture[str]) -> None:
    assert queue.run("engineer", "claim", "051737") == 0
    assert capsys.readouterr().out == "go\n"
    assert queue.claims()[0]["state"] == "held"
    assert queue.claims()[0]["address"] == "misk/engineer"


def test_a_claim_without_room_waits_and_says_to_end_the_turn(queue: Queue, capsys: pytest.CaptureFixture[str]) -> None:
    queue.run("a", "claim", "1", "--size", "2")
    capsys.readouterr()

    assert queue.run("b", "claim", "2") == 0
    out = capsys.readouterr().out
    assert "waiting" in out and "end your turn: mail wakes you" in out


def test_the_same_agent_claiming_twice_keeps_one_claim(queue: Queue) -> None:
    queue.run("a", "claim", "1")
    queue.run("a", "claim", "2")

    assert len(queue.claims()) == 1


def test_two_light_builds_fit_under_the_default_limit(queue: Queue) -> None:
    queue.run("a", "claim", "1")
    queue.run("b", "claim", "2")
    queue.run("c", "claim", "3")

    assert [each["state"] for each in queue.claims()] == ["held", "held", "waiting"]


def test_free_grants_the_waiting_claim_and_mails_it(queue: Queue, capsys: pytest.CaptureFixture[str]) -> None:
    queue.run("a", "claim", "1", "--size", "2")
    queue.run("b", "claim", "2", code="isos")
    capsys.readouterr()

    assert queue.run("a", "free") == 0

    assert [each["state"] for each in queue.claims()] == ["held"]
    assert queue.mail[0][0] == "isos/b"
    assert "your build slot is free: go" in queue.mail[0][1]
    assert "already yours" in queue.mail[0][1]
    assert "granted isos/b" in capsys.readouterr().out


def test_equal_priorities_go_to_the_item_further_through_the_stages(queue: Queue) -> None:
    queue.item("2", "enh, misk, build-test-todo")
    queue.item("3", "enh, misk, test-todo")
    queue.item("4", "enh, misk, build-release-todo")
    queue.run("a", "claim", "1", "--size", "2")
    queue.run("early", "claim", "2", "--size", "2")
    queue.run("mid",   "claim", "3", "--size", "2")
    queue.run("late",  "claim", "4", "--size", "2")
    queue.run("a", "free")

    held = [each["agent"].split("-", 4)[-1] for each in queue.claims() if each["state"] != "waiting"]
    assert held == ["late"]

    queue.run("late", "free")
    held = [each["agent"].split("-", 4)[-1] for each in queue.claims() if each["state"] != "waiting"]
    assert held == ["mid"]


def test_todo_doing_and_done_of_one_stage_rank_alike_and_time_decides_080247(queue: Queue) -> None:
    queue.item("2", "enh, misk, build-test-todo")
    queue.item("3", "enh, misk, build-test-doing")
    queue.item("4", "enh, misk, build-test-done")
    queue.run("a", "claim", "1", "--size", "2")
    queue.run("early", "claim", "2", "--size", "2")
    queue.run("mid",   "claim", "3", "--size", "2")
    queue.run("late",  "claim", "4", "--size", "2")
    queue.run("a", "free")

    assert [each["agent"].split("-", 4)[-1] for each in queue.claims() if each["state"] != "waiting"] == ["early"]


def test_a_batch_is_granted_ahead_of_an_older_single_of_the_same_priority_and_stage_080247(queue: Queue) -> None:
    for ident in "2345":
        queue.item(ident, "enh, misk, build-test-todo")
    queue.item("6", "enh, misk, build-test-doing")
    queue.run("a", "claim", "1", "--size", "2")
    queue.run("single", "claim", "6", "--size", "2")
    queue.run("batch", "claim", "2", "--size", "2", "--also", "3,4,5")
    queue.run("a", "free")

    assert [each["agent"].split("-", 4)[-1] for each in queue.claims() if each["state"] != "waiting"] == ["batch"]


def test_a_higher_priority_single_still_beats_a_batch_080247(queue: Queue) -> None:
    for ident in "234":
        queue.item(ident, "enh, misk, build-test-todo")
    queue.run("a", "claim", "1", "--size", "2")
    queue.run("batch", "claim", "2", "--size", "2", "--also", "3", "--priority", "low")
    queue.run("single", "claim", "4", "--size", "2", "--priority", "high")
    queue.run("a", "free")

    assert [each["agent"].split("-", 4)[-1] for each in queue.claims() if each["state"] != "waiting"] == ["single"]


def test_a_later_stage_single_still_beats_a_batch_080247(queue: Queue) -> None:
    queue.item("2", "enh, misk, build-test-todo")
    queue.item("3", "enh, misk, build-test-todo")
    queue.item("4", "enh, misk, test-todo")
    queue.run("a", "claim", "1", "--size", "2")
    queue.run("batch", "claim", "2", "--size", "2", "--also", "3")
    queue.run("single", "claim", "4", "--size", "2")
    queue.run("a", "free")

    assert [each["agent"].split("-", 4)[-1] for each in queue.claims() if each["state"] != "waiting"] == ["single"]


def test_the_larger_of_two_batches_goes_first_then_the_older_080247(queue: Queue) -> None:
    for ident in "23456789":
        queue.item(ident, "enh, misk, build-test-todo")
    queue.run("a", "claim", "1", "--size", "2")
    queue.run("small", "claim", "2", "--size", "2", "--also", "3")
    queue.run("big", "claim", "4", "--size", "2", "--also", "5,6")
    queue.run("big2", "claim", "7", "--size", "2", "--also", "8,9")
    queue.run("a", "free")

    assert [each["agent"].split("-", 4)[-1] for each in queue.claims() if each["state"] != "waiting"] == ["big"]


def test_a_single_is_not_granted_past_a_waiting_batch_080247(queue: Queue) -> None:
    queue.item("2", "enh, misk, build-test-todo")
    queue.item("3", "enh, misk, build-test-todo")
    queue.run("a", "claim", "1")
    queue.run("batch", "claim", "2", "--size", "2", "--also", "3", "--priority", "high")
    queue.run("light", "claim", "4", "--priority", "low")

    assert [each["state"] for each in queue.claims()] == ["held", "waiting", "waiting"]


def test_the_build_stage_sits_between_review_code_and_test(queue: Queue) -> None:
    queue.item("2", "enh, misk, review-code-done")
    queue.item("3", "enh, misk, build-todo")
    queue.item("4", "enh, misk, test-todo")
    queue.run("a", "claim", "1", "--size", "2")
    queue.run("early", "claim", "2", "--size", "2")
    queue.run("mid",   "claim", "3", "--size", "2")
    queue.run("late",  "claim", "4", "--size", "2")
    queue.run("a", "free")

    held = [each["agent"].split("-", 4)[-1] for each in queue.claims() if each["state"] != "waiting"]
    assert held == ["late"]

    queue.run("late", "free")
    held = [each["agent"].split("-", 4)[-1] for each in queue.claims() if each["state"] != "waiting"]
    assert held == ["mid"]


def test_priority_still_beats_the_stage(queue: Queue) -> None:
    queue.item("3", "enh, misk, build-test-done")
    queue.run("a", "claim", "1", "--size", "2")
    queue.run("high", "claim", "2", "--size", "2", "--priority", "top")
    queue.run("far",  "claim", "3", "--size", "2")
    queue.run("a", "free")

    assert [each["agent"].split("-", 4)[-1] for each in queue.claims() if each["state"] != "waiting"] == ["high"]


def test_at_equal_priority_the_first_claim_goes_first_whatever_its_size(queue: Queue) -> None:
    queue.item("2", "enh, misk, build-test-doing")
    queue.item("3", "enh, misk, build-test-doing")
    queue.run("a", "claim", "1", "--size", "2")
    queue.run("big",   "claim", "2", "--size", "2")
    queue.run("small", "claim", "3", "--size", "1")
    queue.run("a", "free")

    assert queue.holders() == ["big"]


def test_at_equal_priority_the_first_claim_goes_first_whatever_its_minutes(queue: Queue) -> None:
    queue.item("2", "enh, misk, build-test-doing")
    queue.item("3", "enh, misk, build-test-doing")
    queue.run("a", "claim", "1", "--size", "2")
    queue.run("slow",  "claim", "2", "--size", "2", "--minutes", "20")
    queue.run("quick", "claim", "3", "--size", "2", "--minutes", "10")
    queue.run("a", "free")

    assert queue.holders() == ["slow"]


def test_the_stage_still_breaks_a_tie_in_priority(queue: Queue) -> None:
    queue.item("2", "enh, misk, build-test-doing")
    queue.item("3", "enh, misk, test-todo")
    queue.run("a", "claim", "1", "--size", "2")
    queue.run("early", "claim", "2", "--size", "2", "--minutes", "10")
    queue.run("late",  "claim", "3", "--size", "2", "--minutes", "10")
    queue.run("a", "free")

    assert queue.holders() == ["late"]


def test_an_item_that_goes_before_another_is_granted_first_even_against_priority_size_and_stage(queue: Queue) -> None:
    queue.item("2", "enh, misk, build-test-done")
    queue.item("3", "bug, misk, build-todo", before="[2]")
    queue.run("a", "claim", "1", "--size", "2")
    queue.run("run", "claim", "2", "--size", "1", "--priority", "immediate", "--minutes", "5")
    queue.run("fix", "claim", "3", "--size", "2", "--priority", "low", "--minutes", "60")
    queue.run("a", "free")

    assert queue.holders() == ["fix"]


@pytest.mark.parametrize(("early", "late"), [
    ("review-code-done", "build-test-todo"),
    ("review-test-doing", "build-release-todo"),
    ("review-code-done", "build-todo"),
])
def test_a_claim_for_the_further_stage_is_granted_first_among_equals_by_the_new_stage_names(queue: Queue, early: str, late: str) -> None:
    queue.item("2", f"enh, misk, {early}")
    queue.item("3", f"enh, misk, {late}")
    queue.run("a", "claim", "1", "--size", "2")
    queue.run("old", "claim", "2", "--size", "2")
    queue.run("new", "claim", "3", "--size", "2")
    queue.run("a", "free")

    assert queue.holders() == ["new"]


def test_a_chain_of_before_lists_is_granted_in_order(queue: Queue) -> None:
    queue.item("2", "enh, misk, build-test-done")
    queue.item("3", "enh, misk, build-test-todo", before="[2]")
    queue.item("4", "enh, misk, review-code-done", before="[3]")
    queue.run("a", "claim", "1", "--size", "2")
    queue.run("last",  "claim", "2", "--size", "2")
    queue.run("mid",   "claim", "3", "--size", "2")
    queue.run("first", "claim", "4", "--size", "2")
    queue.run("a", "free")
    order = [queue.holders()]
    queue.run("first", "free")
    order.append(queue.holders())
    queue.run("mid", "free")
    order.append(queue.holders())

    assert order == [["first"], ["mid"], ["last"]]


def test_the_before_list_may_hold_several_ids_without_brackets(queue: Queue) -> None:
    queue.item("2", "enh, misk, build-test-done")
    queue.item("3", "enh, misk, build-test-done")
    queue.item("4", "enh, misk, review-code-done", before="7, 3")
    queue.run("a", "claim", "1", "--size", "2")
    queue.run("other", "claim", "2", "--size", "2", "--priority", "low")
    queue.run("named", "claim", "3", "--size", "2")
    queue.run("going", "claim", "4", "--size", "2")
    queue.run("a", "free")

    assert queue.holders() == ["going"]


def test_a_claim_with_several_items_goes_before_what_any_of_them_names(queue: Queue) -> None:
    queue.item("2", "enh, misk, build-test-done")
    queue.item("3", "enh, misk, review-code-done")
    queue.item("4", "enh, misk, review-code-done", before="[2]")
    queue.run("a", "claim", "1", "--size", "2")
    queue.run("other", "claim", "2", "--size", "2")
    queue.run("batch", "claim", "3,4", "--size", "2")
    queue.run("a", "free")

    assert queue.holders() == ["batch"]


def test_a_before_line_outside_the_front_matter_counts_for_nothing(queue: Queue) -> None:
    queue.item("2", "enh, misk, build-test-done")
    queue.item("3", "enh, misk, review-code-done", body="\nbefore: [2]\n")
    queue.run("a", "claim", "1", "--size", "2")
    queue.run("other", "claim", "2", "--size", "2")
    queue.run("body",  "claim", "3", "--size", "2")
    queue.run("a", "free")

    assert queue.holders() == ["other"]


def test_two_items_that_name_each_other_do_not_stop_the_queue(queue: Queue) -> None:
    queue.item("2", "enh, misk, build-test-done", before="[3]")
    queue.item("3", "enh, misk, review-code-done", before="[2]")
    queue.run("a", "claim", "1", "--size", "2")
    queue.run("one", "claim", "2", "--size", "2")
    queue.run("two", "claim", "3", "--size", "2")

    assert queue.run("a", "free") == 0
    assert queue.holders() == ["one"]


def test_a_claim_that_goes_before_another_lifts_nothing_above_an_unrelated_higher_priority(queue: Queue) -> None:
    queue.item("2", "enh, misk, build-test-done")
    queue.item("3", "bug, misk, build-test-todo", before="[2]")
    queue.run("a", "claim", "1", "--size", "2")
    queue.run("unrelated", "claim", "5", "--size", "2", "--priority", "top")
    queue.run("later",     "claim", "2", "--size", "2")
    queue.run("first",     "claim", "3", "--size", "2", "--priority", "low")
    queue.run("a", "free")
    order = [queue.holders()]
    queue.run("unrelated", "claim", "5", "--size", "2")
    queue.run("unrelated", "free")
    order.append(queue.holders())

    assert order == [["unrelated"], ["first"]]


def test_a_chain_of_top_claims_does_not_pass_a_waiting_immediate_claim(queue: Queue) -> None:
    queue.item("2", "bug, misk, build-todo")
    queue.item("3", "bug, misk, build-todo", before="[2]")
    queue.run("a", "claim", "1", "--size", "2", "--priority", "high")
    queue.run("later", "claim", "2", "--size", "2", "--priority", "top")
    queue.run("first", "claim", "3", "--size", "2", "--priority", "top")
    queue.run("imm",   "claim", "4", "--size", "2", "--priority", "immediate")
    queue.run("a", "free")

    assert queue.holders() == ["imm"]


def test_a_before_list_may_name_the_full_id_of_the_item(queue: Queue) -> None:
    queue.item("123456", "enh, misk, build-test-done")
    queue.item("3", "bug, misk, build-test-todo", before="[20261206123456]")
    queue.run("a", "claim", "1", "--size", "2")
    queue.run("later", "claim", "123456", "--size", "2")
    queue.run("first", "claim", "3", "--size", "2", "--priority", "low")
    queue.run("a", "free")

    assert queue.holders() == ["first"]


def test_the_ahead_count_follows_the_order_of_the_grants(queue: Queue, capsys: pytest.CaptureFixture[str]) -> None:
    queue.item("2", "enh, misk, build-test-done")
    queue.item("3", "bug, misk, build-test-todo", before="[2]")
    queue.run("a", "claim", "1", "--size", "2")
    queue.run("later", "claim", "2", "--size", "2")
    capsys.readouterr()
    queue.run("first", "claim", "3", "--size", "2")

    assert "waiting (0 ahead)" in capsys.readouterr().out
    queue.run("later", "claim", "2", "--size", "2")
    assert "waiting (1 ahead)" in capsys.readouterr().out


def test_an_item_with_no_file_or_stage_tag_counts_as_the_earliest_stage(queue: Queue) -> None:
    queue.item("3", "enh, misk")
    queue.item("4", "enh, misk, bogus-todo")
    (queue.macro / "fx-agents-arch" / "docs" / "product-backlog" / "202612065-no-tags.md").write_text("# Title\n", encoding="utf-8")
    queue.run("a", "claim", "1", "--size", "2")
    queue.run("nofile", "claim", "2", "--size", "2")
    queue.run("notag",  "claim", "3", "--size", "2")
    queue.run("bogus",  "claim", "4", "--size", "2")
    queue.run("bare",   "claim", "5", "--size", "2")
    queue.run("a", "free")

    assert [each["agent"].split("-", 4)[-1] for each in queue.claims() if each["state"] != "waiting"] == ["nofile"]


def test_a_backlog_file_that_cannot_be_read_counts_as_the_earliest_stage(queue: Queue) -> None:
    folder = queue.macro / "fx-agents-arch" / "docs" / "product-backlog"
    folder.mkdir(parents=True)
    (folder / "202612063-binary.md").write_bytes(b"\xff\xfe tags: [code-done]")
    (folder / "202612064-folder.md").mkdir()
    queue.item("5", "enh, misk, review-code-done")
    queue.run("a", "claim", "1", "--size", "2")
    queue.run("binary", "claim", "3", "--size", "2")
    queue.run("folder", "claim", "4", "--size", "2")
    queue.run("real",   "claim", "5", "--size", "2")
    queue.run("a", "free")

    assert [each["agent"].split("-", 4)[-1] for each in queue.claims() if each["state"] != "waiting"] == ["real"]


def test_an_item_id_that_is_not_digits_is_not_looked_up(queue: Queue) -> None:
    assert queue.run("a", "claim", "/tmp/*") == 0
    assert queue.run("b", "claim", "[x**") == 0
    assert [each["state"] for each in queue.claims()] == ["held", "held"]


def test_the_same_id_on_two_dates_goes_by_the_furthest_file(queue: Queue) -> None:
    folder = queue.macro / "fx-agents-arch" / "docs" / "product-backlog"
    queue.item("6", "enh, misk, build-test-done")
    (folder / "202611056-older.md").write_text("tags: [enh, code-todo]\n", encoding="utf-8")
    queue.item("7", "enh, misk, review-code-done")
    queue.run("a", "claim", "1", "--size", "2")
    queue.run("six",   "claim", "6", "--size", "2")
    queue.run("seven", "claim", "7", "--size", "2")
    queue.run("a", "free")

    assert [each["agent"].split("-", 4)[-1] for each in queue.claims() if each["state"] != "waiting"] == ["six"]


def test_a_build_for_several_items_goes_by_the_furthest(queue: Queue) -> None:
    queue.item("3", "enh, misk, review-code-done")
    queue.item("4", "enh, misk, build-test-done")
    queue.run("a", "claim", "1", "--size", "2")
    queue.run("one",  "claim", "2", "--size", "2")
    queue.run("many", "claim", "none", "--size", "2", "--also", "3,4")
    queue.run("a", "free")

    assert [each["agent"].split("-", 4)[-1] for each in queue.claims() if each["state"] != "waiting"] == ["many"]


def test_show_follows_a_stage_that_moved_since_the_claim(queue: Queue, capsys: pytest.CaptureFixture[str]) -> None:
    queue.item("2", "enh, misk, build-test-todo")
    queue.item("3", "enh, misk, build-test-todo")
    queue.run("a", "claim", "1", "--size", "2")
    queue.run("x", "claim", "2", "--size", "2")
    queue.run("y", "claim", "3", "--size", "2")
    queue.item("3", "enh, misk, test-todo")
    capsys.readouterr()
    queue.run("a", "show")

    lines = [line for line in capsys.readouterr().out.splitlines() if line.startswith("waiting")]
    assert [line.split()[3] for line in lines] == ["3", "2"]


def test_waiting_claims_are_granted_by_priority_then_time(queue: Queue) -> None:
    queue.run("a", "claim", "1", "--size", "2")
    queue.run("low",  "claim", "2", "--priority", "low")
    queue.run("top",  "claim", "3", "--priority", "top")
    queue.run("top2", "claim", "4", "--priority", "top")

    queue.run("a", "free")

    held = {each["agent"].split("-", 4)[-1] for each in queue.claims() if each["state"] != "waiting"}
    assert held == {"top", "top2"}


def test_a_light_claim_backfills_past_a_waiting_heavy_claim_under_15_minutes(queue: Queue) -> None:
    queue.run("a", "claim", "1")
    queue.run("heavy", "claim", "2", "--size", "2", "--priority", "high")
    queue.run("light", "claim", "3", "--priority", "low")

    assert [each["state"] for each in queue.claims()] == ["held", "waiting", "held"]


def test_a_waiting_heavy_claim_holds_back_the_ones_behind_it_after_15_minutes(queue: Queue) -> None:
    queue.run("a", "claim", "1")
    queue.run("heavy", "claim", "2", "--size", "2", "--priority", "high")
    queue.age("heavy", "time", 16 * 60)
    queue.run("light", "claim", "3", "--priority", "low")

    assert [each["state"] for each in queue.claims()] == ["held", "waiting", "waiting"]


def test_nothing_passes_a_waiting_immediate_heavy_claim(queue: Queue) -> None:
    queue.run("a", "claim", "1")
    queue.run("heavy", "claim", "2", "--size", "2", "--priority", "immediate")
    queue.run("light", "claim", "3", "--priority", "low")

    assert [each["state"] for each in queue.claims()] == ["held", "waiting", "waiting"]


def test_a_claim_for_none_ranks_high(queue: Queue) -> None:
    queue.run("a", "claim", "1", "--size", "2")
    queue.run("low",  "claim", "2", "--priority", "medium")
    queue.run("none", "claim", "none")

    assert queue.claims()[2]["priority"] == "high"

    queue.run("a", "free")
    assert {each["agent"].endswith("none") for each in queue.claims() if each["state"] != "waiting"} == {True, False}


def test_a_closed_entrance_keeps_low_items_waiting(queue: Queue) -> None:
    queue.limits('[builds]\nlimit = 2\nentrance = "low"\n')
    queue.run("a", "claim", "1", "--priority", "low")
    queue.run("b", "claim", "2", "--priority", "medium")

    assert [each["state"] for each in queue.claims()] == ["waiting", "held"]


def test_the_limit_is_read_from_build_queue_toml(queue: Queue) -> None:
    queue.limits("[builds]\nlimit = 1\n")
    queue.run("a", "claim", "1")
    queue.run("b", "claim", "2")

    assert [each["state"] for each in queue.claims()] == ["held", "waiting"]


def test_no_limit_grants_everything(queue: Queue) -> None:
    queue.limits('[builds]\nlimit = "none"\n')

    for who in "abcd":
        queue.run(who, "claim", who, "--size", "2")

    assert {each["state"] for each in queue.claims()} == {"held"}


def test_a_heavy_claim_still_runs_alone_under_a_limit_of_one(queue: Queue) -> None:
    queue.limits("[builds]\nlimit = 1\n")
    queue.run("a", "claim", "1", "--size", "2")

    assert queue.claims()[0]["state"] == "held"


def test_a_limit_of_zero_grants_no_claim(queue: Queue) -> None:
    queue.limits("[builds]\nlimit = 0\n")
    queue.run("a", "claim", "1")
    queue.run("b", "claim", "2", "--size", "2")

    assert [each["state"] for each in queue.claims()] == ["waiting", "waiting"]


def test_a_claim_with_a_field_from_another_version_is_still_read(queue: Queue) -> None:
    queue.run("a", "claim", "1")
    path = queue.macro / ".macrospace" / "queues" / "builds.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    data["claims"][0]["from_a_newer_version"] = True
    path.write_text(json.dumps(data), encoding="utf-8")

    assert queue.run("b", "claim", "2") == 0
    assert [each["item"] for each in queue.claims()] == ["1", "2"]
    assert all("from_a_newer_version" not in each for each in queue.claims())


def test_a_bad_entrance_is_refused(queue: Queue) -> None:
    queue.limits('[builds]\nentrance = "sideways"\n')

    assert queue.run("a", "claim", "1") == 1


def test_an_unknown_command_is_refused(queue: Queue) -> None:
    assert queue.run("a", "nonsense") == 2


def test_free_without_a_claim_says_so(queue: Queue, capsys: pytest.CaptureFixture[str]) -> None:
    assert queue.run("a", "free") == 0
    assert "you hold no claim" in capsys.readouterr().out


def test_show_lists_claims_with_ages(queue: Queue, capsys: pytest.CaptureFixture[str]) -> None:
    assert queue.run("a", "show") == 0
    assert "no claims" in capsys.readouterr().out

    queue.run("a", "claim", "051737", "--size", "2")
    queue.run("b", "claim", "2")
    capsys.readouterr()
    queue.run("a", "show")

    out = capsys.readouterr().out
    assert "limit 2" in out
    assert "held" in out and "waiting" in out and "misk/a" in out and "051737" in out
    assert "queue rules: build-queue rules" in out and "grant order" not in out


def test_rules_prints_the_grant_order_and_the_queue_rules(queue: Queue, capsys: pytest.CaptureFixture[str]) -> None:
    assert queue.run("a", "rules") == 0

    out = capsys.readouterr().out
    assert out.startswith("queue rules:\n") and "grant order" in out and "no heat reading means no heat cap" in out


def test_claim_needs_an_item_a_valid_priority_and_size(queue: Queue) -> None:
    assert queue.run("a", "claim") == 1
    assert queue.run("a", "claim", "1", "--size", "x") == 2
    assert queue.run("a", "claim", "1", "--priority", "urgentish") == 1
    assert queue.run("a", "claim", "1", "--size", "3") == 1


def test_it_refuses_without_a_build_queue_home(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("MICA_AGENT", "2026-12-06-000538+0800-a")
    monkeypatch.setattr(sys, "argv", ["build-queue", "--command", "show"])

    with pytest.raises(SystemExit, match=r"\[build-queue\] home is not set in .*macrospace\.toml"):
        runpy.run_path(str(SCRIPTS_DIR / "build-queue.py"), run_name="__main__")


def test_the_local_file_sets_the_build_queue_home_and_a_bad_file_is_refused(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    (folder := tmp_path / ".config" / "fx-agents").mkdir(parents=True)
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("MICA_AGENT", "2026-12-06-000538+0800-a")
    monkeypatch.setattr(sys, "argv", ["build-queue", "--command", "show"])
    (folder / "macrospace.toml").write_text('[build-queue]\nhome = "~/there/.macrospace"\n', encoding="utf-8")
    (folder / "macrospace.local.toml").write_text("[build-queue\n", encoding="utf-8")

    with pytest.raises(SystemExit, match="cannot read"):
        runpy.run_path(str(SCRIPTS_DIR / "build-queue.py"), run_name="__main__")

    (folder / "macrospace.local.toml").write_text('[build-queue]\nhome = "~/local/.macrospace"\n', encoding="utf-8")
    space = runpy.run_path(str(SCRIPTS_DIR / "build-queue.py"), run_name="not_main")
    assert space["_config_dir"]() == tmp_path / "local" / ".macrospace"


def test_it_refuses_without_an_agent(queue: Queue, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("MICA_MICROSPACE_ROOT", str(queue.repo("misk")))
    monkeypatch.delenv("MICA_AGENT", raising=False)
    monkeypatch.setattr(sys, "argv", ["build-queue", "--command", "claim", "--item", "1"])

    with pytest.raises(SystemExit, match="MICA_AGENT"):
        runpy.run_path(str(SCRIPTS_DIR / "build-queue.py"), run_name="__main__")


def test_ages_are_shown_in_minutes_and_hours(queue: Queue, capsys: pytest.CaptureFixture[str]) -> None:
    queue.run("a", "claim", "1")
    path = queue.macro / ".macrospace" / "queues" / "builds.json"
    state = json.loads(path.read_text(encoding="utf-8"))
    state["claims"][0]["time"] -= 7500
    path.write_text(json.dumps(state), encoding="utf-8")
    capsys.readouterr()

    queue.run("a", "show")

    assert "2h05m" in capsys.readouterr().out


def test_a_grant_made_by_a_claim_is_mailed(queue: Queue) -> None:
    queue.limits('[builds]\nlimit = 2\nentrance = "medium"\n')
    queue.run("w", "claim", "1", "--priority", "medium", code="isos")
    queue.limits("[builds]\nlimit = 2\n")

    queue.run("b", "claim", "2")

    assert [address for address, _ in queue.mail] == ["isos/w"]


def test_free_drops_only_the_callers_claim(queue: Queue) -> None:
    queue.run("a", "claim", "1")
    queue.run("b", "claim", "2")

    queue.run("b", "free")

    assert [each["address"] for each in queue.claims()] == ["misk/a"]


def test_free_has_no_agent_option(queue: Queue) -> None:
    assert queue.run("a", "free", "--agent", "misk/b") == 2


class Hung(subprocess.TimeoutExpired):
    def __init__(self) -> None:
        super().__init__("fx-macromail", 15)


@pytest.mark.parametrize("result", [1, OSError, Hung])
def test_a_failed_mail_is_reported_and_the_state_kept(queue: Queue, capsys: pytest.CaptureFixture[str], result: int | type[BaseException]) -> None:
    queue.run("a", "claim", "1", "--size", "2")
    queue.run("b", "claim", "2", code="isos")
    capsys.readouterr()
    queue.mail_result = result

    assert queue.run("a", "free") == 0
    assert "ERROR: could not mail isos/b" in capsys.readouterr().err
    assert queue.claims()[0]["state"] == "held"


def test_a_claim_held_at_the_entrance_says_so(queue: Queue, capsys: pytest.CaptureFixture[str]) -> None:
    queue.limits('[builds]\nentrance = "low"\n')

    queue.run("a", "claim", "1", "--priority", "low")

    assert "held at the entrance (closed at low)" in capsys.readouterr().out


def test_a_second_claim_for_another_item_says_which_it_holds(queue: Queue, capsys: pytest.CaptureFixture[str]) -> None:
    queue.run("a", "claim", "1")
    capsys.readouterr()

    queue.run("a", "claim", "2")

    assert "you already hold a claim for item 1: go" in capsys.readouterr().out


@pytest.mark.parametrize(("agent", "name"), [
    ("2026-12-06-000538-0500-engineer",    "engineer"),
    ("2026-12-06-000538+0800-reading-news", "reading-news"),
])
def test_the_address_takes_the_name_after_the_stamp(queue: Queue, monkeypatch: pytest.MonkeyPatch, agent: str, name: str) -> None:
    monkeypatch.setenv("MICA_MICROSPACE_ROOT", str(queue.repo("misk")))
    monkeypatch.setenv("MICA_AGENT", agent)
    monkeypatch.setattr(sys, "argv", ["build-queue", "--command", "claim", "--item", "2"])

    with pytest.raises(SystemExit):
        runpy.run_path(str(SCRIPTS_DIR / "build-queue.py"), run_name="__main__")

    assert queue.claims()[0]["address"] == f"misk/{name}"


def test_an_agent_with_no_name_is_refused(queue: Queue, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("MICA_MICROSPACE_ROOT", str(queue.repo("misk")))
    monkeypatch.setenv("MICA_AGENT", "2026-12-06-000538+0800")
    monkeypatch.setattr(sys, "argv", ["build-queue", "--command", "claim", "--item", "1"])

    with pytest.raises(SystemExit, match="cannot find an agent name"):
        runpy.run_path(str(SCRIPTS_DIR / "build-queue.py"), run_name="__main__")


@pytest.mark.parametrize("limit", ['"two"', "-1", "true"])
def test_a_bad_limit_is_refused(queue: Queue, limit: str) -> None:
    queue.limits(f"[builds]\nlimit = {limit}\n")

    assert queue.run("a", "claim", "1") == 1


def age(queue: Queue, who: str, seconds: float) -> None:
    path  = queue.macro / ".macrospace" / "queues" / "builds.json"
    state = json.loads(path.read_text(encoding="utf-8"))

    for each in state["claims"]:
        if each["agent"].endswith(f"-{who}"):
            each["since"] -= seconds

    path.write_text(json.dumps(state), encoding="utf-8")


def test_a_waiting_caller_claiming_again_keeps_waiting(queue: Queue, capsys: pytest.CaptureFixture[str]) -> None:
    queue.run("a", "claim", "1", "--size", "2")
    queue.run("b", "claim", "2")
    capsys.readouterr()

    queue.run("b", "claim", "2")

    assert "waiting" in capsys.readouterr().out


def test_claims_are_held_and_freed_while_not_enforced(queue: Queue, capsys: pytest.CaptureFixture[str]) -> None:
    queue.limits("[builds]\nenforce = false\n")

    assert queue.run("a", "claim", "1", "--size", "2") == 0
    assert "go (the build queue is not enforced yet)" in capsys.readouterr().out
    assert queue.holders() == ["a"]

    assert queue.run("a", "free") == 0
    assert queue.claims() == []


def test_a_claim_never_waits_while_not_enforced(queue: Queue, capsys: pytest.CaptureFixture[str]) -> None:
    queue.limits("limit = 1\nentrance = \"low\"\n", enforce=False)

    for who in "abc":
        assert queue.run(who, "claim", "1", "--size", "2", "--priority", "low") == 0

    assert queue.holders() == ["a", "b", "c"]
    assert capsys.readouterr().out.count("go (the build queue is not enforced yet)") == 3


def test_show_lists_a_claim_held_while_not_enforced(queue: Queue, capsys: pytest.CaptureFixture[str]) -> None:
    queue.limits("limit = 2\n", enforce=False)
    queue.run("a", "claim", "1")
    capsys.readouterr()
    queue.run("b", "show")

    assert "not enforced, slots in use 1" in capsys.readouterr().out


def test_a_claim_records_the_command_it_runs(queue: Queue) -> None:
    queue.run("a", "claim", "1", "--run", "cargo nextest run")
    queue.run("a", "free")

    assert queue.claims() == []
    claim_events = [each for each in queue.events() if "agent" in each]

    assert claim_events and all(each["run"] == "cargo nextest run" for each in claim_events)


def test_a_claim_made_again_keeps_or_replaces_its_command(queue: Queue) -> None:
    queue.run("a", "claim", "1", "--run", "one")
    queue.run("a", "claim", "1")

    assert queue.claims()[0]["run"] == "one"

    queue.run("a", "claim", "1", "--run", "two")

    assert queue.claims()[0]["run"] == "two"


def test_a_command_is_cut_at_80_characters(queue: Queue) -> None:
    queue.run("a", "claim", "1", "--run", "x" * 100)

    assert queue.claims()[0]["run"] == "x" * 80

    queue.run("a", "claim", "1", "--run", "y" * 100)

    assert queue.claims()[0]["run"] == "y" * 80


def test_a_claim_not_enforced_ignores_a_closed_entrance_and_the_heat(queue: Queue, capsys: pytest.CaptureFixture[str]) -> None:
    queue.limits("limit = 0\nentrance = \"none\"\n", enforce=False)

    assert queue.run("a", "claim", "1", "--priority", "high") == 0
    assert capsys.readouterr().out.startswith("go (the build queue is not enforced yet)")


def test_a_claim_held_while_not_enforced_lapses_and_logs_it(queue: Queue) -> None:
    queue.limits("limit = 2\n", enforce=False)
    queue.run("a", "claim", "1", "--minutes", "10")
    queue.age("a", "since", 61 * 60)
    queue.age("a", "took", 61 * 60)
    queue.run("b", "show")

    assert [each["event"] for each in queue.events()] == ["claim", "grant", "take", "lapse"]
    assert queue.claims() == []


def test_events_carry_no_command_when_none_is_given(queue: Queue) -> None:
    queue.run("a", "claim", "1")

    assert all("run" not in each for each in queue.events())


def test_no_controls_file_is_an_error_and_enforce_off_means_not_enforced(queue: Queue, capsys: pytest.CaptureFixture[str]) -> None:
    controls_file(queue).unlink()
    assert queue.run("a", "claim", "1") == 1
    assert "no sent-back-grace" in capsys.readouterr().err

    queue.limits("x = 1\n", enforce=False)
    queue.run("a", "show")
    assert "not enforced" in capsys.readouterr().out


def test_a_toml_syntax_error_is_an_error_line(queue: Queue) -> None:
    queue.limits("[builds\nlimit = ")

    assert queue.run("a", "claim", "1") == 1


def test_mail_goes_out_after_the_lock_is_released(queue: Queue, monkeypatch: pytest.MonkeyPatch) -> None:
    import fcntl

    queue.run("a", "claim", "1", "--size", "2")
    queue.run("b", "claim", "2", code="isos")
    locked = []
    send   = subprocess.run

    def probe(cmd: list[str], **kwargs: object) -> subprocess.CompletedProcess[str]:
        if cmd[0] == "fx-macromail":
            with open(queue.macro / ".macrospace" / "queues" / "builds.lock", "w") as lock:
                try:
                    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    locked.append(False)
                except BlockingIOError:
                    locked.append(True)

        return send(cmd, **kwargs)

    monkeypatch.setattr(subprocess, "run", probe)
    queue.run("a", "free")

    assert locked == [False]


def test_free_matches_the_caller_by_agent_not_address(queue: Queue) -> None:
    queue.run("a", "claim", "1")
    queue.run("a", "claim", "1", code="isos")

    queue.run("a", "free", code="isos")

    assert queue.claims() == []


def test_enforce_must_be_true_or_false(queue: Queue) -> None:
    queue.limits('[builds]\nenforce = "yes"\n')

    assert queue.run("a", "claim", "1") == 1


def test_a_claim_that_also_mails_another_agent_prints_go_first_and_nothing_from_the_mailer(queue: Queue, capsys: pytest.CaptureFixture[str]) -> None:
    queue.run("a", "claim", "1", "--size", "2")
    queue.run("b", "claim", "2")
    age(queue, "a", 61 * 60)
    capsys.readouterr()

    queue.run("c", "claim", "3", "--pid", str(os.getpid()))
    captured = capsys.readouterr()

    assert [address for address, _ in queue.mail] == ["misk/b"]
    assert captured.out.splitlines()[0] == "go"
    assert "20261208104117" not in captured.out + captured.err
    assert "copied to arch" not in captured.out + captured.err


def test_a_granted_claim_is_held_for_its_agent_and_its_next_claim_renews_it(queue: Queue, capsys: pytest.CaptureFixture[str]) -> None:
    queue.run("a", "claim", "1", "--size", "2")
    queue.run("b", "claim", "2")
    queue.run("a", "free")
    assert (queue.claims()[0]["state"], queue.claims()[0]["auto"]) == ("held", True)
    capsys.readouterr()

    queue.run("b", "claim", "2", "--minutes", "45")

    assert capsys.readouterr().out == "go\n"
    assert (queue.claims()[0]["state"], queue.claims()[0]["auto"], queue.claims()[0]["minutes"]) == ("held", False, 45)


def test_a_granted_claim_the_agent_never_builds_lapses_after_its_minutes(queue: Queue) -> None:
    queue.run("a", "claim", "1", "--size", "2")
    queue.run("b", "claim", "2", "--size", "2")
    queue.run("c", "claim", "3", "--size", "2")
    queue.run("a", "free")
    age(queue, "b", 61 * 60)
    queue.mail.clear()

    queue.run("x", "show")

    states = {each["agent"].rsplit("-", 1)[-1]: each["state"] for each in queue.claims()}
    assert states == {"c": "held"}
    assert [address for address, _ in queue.mail] == ["misk/c"]


def test_a_waiting_claim_holds_no_pid_and_survives_its_script_exiting(queue: Queue, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    monkeypatch.setattr("os.kill", lambda pid, signal: (_ for _ in ()).throw(ProcessLookupError))
    queue.run("a", "claim", "1", "--size", "2")
    queue.run("b", "claim", "2", "--pid", "4242")
    out = capsys.readouterr().out
    assert "waiting" in out
    assert queue.claims()[1]["pid"] is None

    queue.run("x", "show")
    assert len(queue.claims()) == 2

    queue.run("a", "free")
    assert queue.claims()[0]["state"] == "held"
    assert queue.mail[0][0] == "misk/b"


def test_a_script_takes_a_granted_claim_and_it_ends_with_its_process(queue: Queue, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    alive = {4242: True}

    def kill(pid: int, signal: int) -> None:
        if not alive[pid]:
            raise ProcessLookupError

    monkeypatch.setattr("os.kill", kill)
    queue.run("a", "claim", "1", "--size", "2")
    queue.run("b", "claim", "2")
    queue.run("a", "free")
    capsys.readouterr()

    queue.run("b", "claim", "2", "--pid", "4242")

    assert capsys.readouterr().out == "go\n"
    assert queue.claims()[0]["state"] == "held" and queue.claims()[0]["pid"] == 4242

    alive[4242] = False
    queue.run("x", "show")
    assert queue.claims() == []


def test_a_script_finding_a_hand_claim_leaves_it_and_says_so(queue: Queue, capsys: pytest.CaptureFixture[str]) -> None:
    queue.run("a", "claim", "1", "--minutes", "45")
    capsys.readouterr()

    queue.run("a", "claim", "1", "--pid", "4242")

    assert capsys.readouterr().out == "go (your hand claim)\n"
    assert queue.claims()[0]["pid"] is None and queue.claims()[0]["minutes"] == 45


def test_a_script_claim_at_once_records_its_pid(queue: Queue, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("os.kill", lambda pid, signal: None)
    queue.run("a", "claim", "1", "--pid", "7")
    queue.run("a", "claim", "1", "--pid", "8")

    assert queue.claims()[0]["pid"] == 8


def test_enforce_defaults_to_false_in_a_builds_section(queue: Queue, capsys: pytest.CaptureFixture[str]) -> None:
    queue.limits("[builds]\nlimit = 2\n", enforce=False)

    queue.run("a", "claim", "1")

    assert "not enforced" in capsys.readouterr().out


def test_a_hand_claim_that_is_too_small_is_raised_for_a_heavy_script(queue: Queue, capsys: pytest.CaptureFixture[str]) -> None:
    queue.run("a", "claim", "1")
    capsys.readouterr()

    queue.run("a", "claim", "1", "--size", "2", "--pid", "4242")

    assert capsys.readouterr().out == "go (your hand claim)\n"
    assert queue.claims()[0]["size"] == 2 and queue.claims()[0]["state"] == "held"


def test_a_reclaim_with_a_bad_size_or_priority_is_refused(queue: Queue) -> None:
    queue.run("a", "claim", "1")

    assert queue.run("a", "claim", "1", "--size", "3") == 1
    assert queue.run("a", "claim", "1", "--priority", "sideways") == 1
    assert queue.claims()[0]["size"] == 1


def test_a_hand_claim_that_cannot_be_raised_waits(queue: Queue, capsys: pytest.CaptureFixture[str]) -> None:
    queue.run("a", "claim", "1")
    queue.run("b", "claim", "2")
    capsys.readouterr()

    queue.run("a", "claim", "1", "--size", "2", "--pid", "4242")

    assert "waiting" in capsys.readouterr().out
    assert queue.claims()[0]["state"] == "waiting" and queue.claims()[0]["pid"] is None


def test_a_hand_claim_is_renewed_and_keeps_its_minutes(queue: Queue) -> None:
    queue.run("a", "claim", "1", "--minutes", "45")
    age(queue, "a", 1000)

    queue.run("a", "claim", "1", "--pid", "4242")

    claim = queue.claims()[0]
    assert claim["minutes"] == 45 and time.time() - claim["since"] < 60


def test_a_failed_mail_on_claim_keeps_the_exit_zero(queue: Queue) -> None:
    queue.limits("[builds]\nlimit = 2\nentrance = \"medium\"\n")
    queue.run("w", "claim", "1", "--priority", "medium", code="isos")
    queue.limits("[builds]\nlimit = 2\n")
    queue.mail_result = OSError

    assert queue.run("b", "claim", "2") == 0


def test_a_grant_found_by_show_is_mailed_to_the_caller(queue: Queue) -> None:
    queue.limits('[builds]\nlimit = 2\nentrance = "medium"\n')
    queue.run("w", "claim", "1", "--priority", "medium", code="isos")
    queue.limits("[builds]\nlimit = 2\n")

    queue.run("w", "show", code="isos")

    assert [address for address, _ in queue.mail] == ["isos/w"]


def test_a_hand_claim_lapses_after_a_fixed_hour_whatever_minutes_it_asks_and_claiming_renews_it(queue: Queue) -> None:
    queue.run("a", "claim", "1", "--minutes", "5")
    age(queue, "a", 40 * 60)
    queue.run("a", "claim", "1", "--minutes", "5")
    age(queue, "a", 40 * 60)
    queue.run("x", "show")
    assert len(queue.claims()) == 1

    age(queue, "a", 40 * 60)
    queue.run("x", "show")
    assert queue.claims() == []


def test_a_script_claim_is_dropped_when_its_process_is_gone(queue: Queue, monkeypatch: pytest.MonkeyPatch) -> None:
    alive = {4242: True}

    def kill(pid: int, signal: int) -> None:
        if pid == 99:
            raise PermissionError
        if not alive.get(pid, False):
            raise ProcessLookupError

    monkeypatch.setattr("os.kill", kill)
    queue.run("a", "claim", "1", "--pid", "4242")
    queue.run("b", "claim", "2", "--pid", "99")
    queue.run("x", "show")
    assert len(queue.claims()) == 2

    alive[4242] = False
    queue.run("x", "show")
    assert [each["pid"] for each in queue.claims()] == [99]


def controls_file(queue: Queue) -> Path:
    return queue.macro / ".macrospace" / "queues" / "build-queue.toml"


def test_set_limit_and_enforce_are_written_to_build_queue_toml(queue: Queue, capsys: pytest.CaptureFixture[str]) -> None:
    queue.limits("limit = 2\nentrance = \"low\"\n", enforce=False)

    assert queue.run("a", "set", "--key", "limit", "--value", "3") == 0
    assert queue.run("a", "set", "--key", "enforce", "--value", "on") == 0
    assert "enforce is now on" in capsys.readouterr().out
    assert tomllib.loads(controls_file(queue).read_text(encoding="utf-8")) == {"limit": 3, "enforce": True, "cooling": True, "sent-back-grace": 300, "entrance": "low"}

    queue.run("a", "set", "--key", "limit", "--value", "none")
    queue.run("a", "set", "--key", "enforce", "--value", "off")
    log = (queue.macro / ".macrospace" / "queues" / "builds.log").read_text(encoding="utf-8")
    assert "misk/a set limit to 3" in log and "misk/a set enforce to off" in log
    assert tomllib.loads(controls_file(queue).read_text(encoding="utf-8")) == {"limit": "none", "enforce": False, "cooling": True, "sent-back-grace": 300, "entrance": "low"}


@pytest.mark.parametrize(("key", "value"), [("limit", "many"), ("limit", "-1"), ("enforce", "maybe"), ("cooling", "maybe"), ("speed", "1")])
def test_set_refuses_a_bad_key_or_value(queue: Queue, key: str, value: str) -> None:
    assert queue.run("a", "set", "--key", key, "--value", value) == 1


def test_set_with_a_heavy_table_says_felix_removes_it_and_writes_nothing(queue: Queue, capsys: pytest.CaptureFixture[str]) -> None:
    queue.limits("limit = 2\n")
    write_queues(queue, "[heavy]\nlimit = 1\n")
    before = controls_file(queue).read_text(encoding="utf-8")

    assert queue.run("a", "set", "--key", "limit", "--value", "3") == 1
    assert "queues.toml [heavy], which no tool writes: the human removes that table" in capsys.readouterr().err
    assert controls_file(queue).read_text(encoding="utf-8") == before


def test_set_without_a_file_refuses_and_makes_none_034639(queue: Queue) -> None:
    controls_file(queue).unlink()

    assert queue.run("a", "set", "--key", "enforce", "--value", "on") == 1
    assert not controls_file(queue).exists()


def test_raising_the_limit_grants_and_mails_the_waiting_claims(queue: Queue) -> None:
    queue.limits("limit = 1\n")
    queue.run("a", "claim", "1")
    queue.run("w", "claim", "2", code="isos")
    assert queue.mail == []

    queue.run("a", "set", "--key", "limit", "--value", "2")

    assert [address for address, _ in queue.mail] == ["isos/w"]


def test_show_says_how_each_claim_ends(queue: Queue, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    monkeypatch.setattr("os.kill", lambda pid, signal: None)
    queue.run("a", "claim", "1", "--pid", "7")
    queue.run("b", "claim", "2", "--minutes", "45")
    capsys.readouterr()

    queue.run("x", "show")

    out = capsys.readouterr().out
    assert "pid 7" in out and "hand" in out and "45m" not in out


def test_a_claim_takes_several_ids_in_item_and_keeps_them_in_items(queue: Queue) -> None:
    queue.run("a", "claim", "040532,074108,031428")

    claim = queue.claims()[0]
    assert claim["item"] == "040532"
    assert claim["items"] == ["040532", "074108", "031428"]


def test_also_adds_more_ids_without_repeating_one(queue: Queue) -> None:
    queue.run("a", "claim", "040532", "--also", "074108, 031428,040532")

    assert queue.claims()[0]["items"] == ["040532", "074108", "031428"]


def test_a_single_item_has_one_id_in_items_and_none_has_no_ids(queue: Queue) -> None:
    queue.run("a", "claim", "051737")
    queue.run("b", "claim", "none")

    assert queue.claims()[0]["items"] == ["051737"]
    assert queue.claims()[1]["items"] == []
    assert queue.claims()[1]["item"] == "none"


def test_a_claim_in_the_old_format_without_items_still_works(queue: Queue, capsys: pytest.CaptureFixture[str]) -> None:
    queue.run("a", "claim", "1")
    path = queue.macro / ".macrospace" / "queues" / "builds.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    del data["claims"][0]["items"]
    path.write_text(json.dumps(data), encoding="utf-8")
    capsys.readouterr()

    assert queue.run("a", "show") == 0
    assert "item 1 " in capsys.readouterr().out
    assert queue.run("a", "claim", "1") == 0


def test_show_lists_every_item_of_a_claim(queue: Queue, capsys: pytest.CaptureFixture[str]) -> None:
    queue.run("a", "claim", "040532", "--also", "074108,031428")
    capsys.readouterr()
    queue.run("a", "show")

    assert "item 040532,074108,031428" in capsys.readouterr().out


def test_claiming_again_renews_the_items_of_the_batch(queue: Queue) -> None:
    queue.run("a", "claim", "040532")
    queue.run("a", "claim", "040532", "--also", "074108")

    assert len(queue.claims()) == 1
    assert queue.claims()[0]["items"] == ["040532", "074108"]


def test_the_go_mail_names_every_item(queue: Queue) -> None:
    queue.run("a", "claim", "1", "--size", "2")
    queue.run("b", "claim", "040532", "--also", "074108")
    queue.run("a", "free")

    assert "Item 040532,074108" in queue.mail[0][1]
    assert "build-queue claim 040532,074108" in queue.mail[0][1]


def test_none_with_also_ids_is_a_claim_for_those_items_at_the_given_priority(queue: Queue) -> None:
    queue.run("a", "claim", "none", "--also", "091124", "--priority", "low")
    queue.run("b", "claim", "none,091124", "--priority", "low")
    queue.run("c", "claim", "none", "--priority", "low")

    assert [each["priority"] for each in queue.claims()] == ["low", "low", "high"]
    assert queue.claims()[0]["items"] == ["091124"]


def test_the_same_ids_in_another_order_are_the_same_claim(queue: Queue, capsys: pytest.CaptureFixture[str]) -> None:
    queue.run("a", "claim", "1,2")
    capsys.readouterr()
    queue.run("a", "claim", "2,1")

    assert capsys.readouterr().out == "go\n"
    assert queue.claims()[0]["items"] == ["2", "1"]


def test_other_ids_are_another_claim_and_say_which_is_held(queue: Queue, capsys: pytest.CaptureFixture[str]) -> None:
    queue.run("a", "claim", "1,2")
    capsys.readouterr()
    queue.run("a", "claim", "1,3")

    assert capsys.readouterr().out.startswith("you already hold a claim for item 1,2: ")
    assert queue.claims()[0]["items"] == ["1", "2"]


HOT = "waiting (the Mac is hot: thermal pressure {level}); end your turn: mail wakes you when the Mac cools and your slot is free"


def test_a_moderate_heat_allows_one_slot(queue: Queue, capsys: pytest.CaptureFixture[str]) -> None:
    queue.heat = 1
    queue.run("a", "claim", "1")
    capsys.readouterr()

    assert queue.run("b", "claim", "2") == 0
    assert capsys.readouterr().out.strip() == HOT.format(level="moderate")
    assert [each["state"] for each in queue.claims()] == ["held", "waiting"]


@pytest.mark.parametrize(("level", "name"), [(2, "heavy"), (3, "trapping"), (4, "sleeping")])
def test_a_heavy_heat_grants_nothing(queue: Queue, capsys: pytest.CaptureFixture[str], level: int, name: str) -> None:
    queue.heat = level
    queue.run("a", "claim", "1", "--size", "2")

    assert capsys.readouterr().out.strip() == HOT.format(level=name)
    assert queue.claims()[0]["state"] == "waiting"
    assert queue.mail == []


def test_a_heavy_claim_runs_alone_under_a_moderate_heat(queue: Queue, capsys: pytest.CaptureFixture[str]) -> None:
    queue.heat = 1
    queue.run("a", "claim", "1", "--size", "2")

    assert capsys.readouterr().out == "go\n"


def test_the_heat_caps_no_limit_too(queue: Queue, capsys: pytest.CaptureFixture[str]) -> None:
    queue.limits('[builds]\nlimit = "none"\n')
    queue.heat = 2
    queue.run("a", "claim", "1")

    assert capsys.readouterr().out.strip() == HOT.format(level="heavy")


def test_a_cooler_mac_does_not_loosen_felixs_limit(queue: Queue) -> None:
    queue.limits("[builds]\nlimit = 1\n")
    queue.heat = 0
    queue.run("a", "claim", "1")
    queue.run("b", "claim", "2")

    assert [each["state"] for each in queue.claims()] == ["held", "waiting"]


def test_a_limit_of_zero_is_not_the_heat(queue: Queue, capsys: pytest.CaptureFixture[str]) -> None:
    queue.limits("[builds]\nlimit = 0\n")
    queue.run("a", "claim", "1")

    assert "the Mac is hot" not in capsys.readouterr().out
    assert queue.mail == []


def test_a_claim_waiting_only_on_slots_gets_the_usual_answer(queue: Queue, capsys: pytest.CaptureFixture[str]) -> None:
    queue.run("a", "claim", "1", "--size", "2")
    capsys.readouterr()
    queue.run("b", "claim", "2")

    assert "end your turn: mail wakes you" in capsys.readouterr().out


def test_a_hot_mac_mails_no_retry_and_the_claim_stays_waiting(queue: Queue, capsys: pytest.CaptureFixture[str]) -> None:
    queue.run("a", "claim", "1", "--size", "2")
    queue.run("b", "claim", "2")
    queue.run("c", "claim", "3")
    queue.heat = 2
    capsys.readouterr()

    queue.run("a", "free")
    queue.run("z", "tick")

    assert queue.mail == []
    assert capsys.readouterr().out == ""
    assert [each["state"] for each in queue.claims()] == ["waiting", "waiting"]


def test_a_tick_grants_a_claim_the_heat_held_back_once_the_mac_cools_and_wakes_its_agent(queue: Queue, capsys: pytest.CaptureFixture[str]) -> None:
    queue.heat = 2
    queue.run("a", "claim", "1")
    queue.heat = 0
    capsys.readouterr()

    assert queue.run("z", "tick") == 0

    assert queue.claims()[0]["state"] == "held"
    assert [address for address, _ in queue.mail] == ["misk/a"]
    assert "granted misk/a (item 1)" in capsys.readouterr().out


def test_a_tick_grants_the_slot_of_a_lapsed_hand_claim(queue: Queue) -> None:
    queue.run("a", "claim", "1", "--size", "2")
    queue.run("b", "claim", "2")
    age(queue, "a", 61 * 60)

    queue.run("z", "tick")

    assert queue.holders() == ["b"]
    assert [address for address, _ in queue.mail] == ["misk/b"]
    assert [each["event"] for each in queue.events() if each["event"] == "lapse"] == ["lapse"]


def test_a_set_run_hot_mails_no_claim(queue: Queue) -> None:
    queue.run("a", "claim", "1", "--size", "2")
    queue.run("b", "claim", "2")
    queue.heat = 2
    queue.run("a", "free")
    queue.mail.clear()
    queue.run("a", "claim", "1", "--size", "2")
    queue.run("z", "set", "--key", "limit", "--value", "3")

    assert queue.mail == []


def test_claiming_again_takes_the_slot_once_it_cools(queue: Queue, capsys: pytest.CaptureFixture[str]) -> None:
    queue.heat = 2
    queue.run("a", "claim", "1")
    queue.heat = 1
    capsys.readouterr()

    assert queue.run("a", "claim", "1") == 0
    assert capsys.readouterr().out == "go\n"
    assert queue.claims()[0]["state"] == "held"


def test_claiming_again_while_still_hot_gets_the_hot_answer_again(queue: Queue, capsys: pytest.CaptureFixture[str]) -> None:
    queue.heat = 2
    queue.run("a", "claim", "1")
    capsys.readouterr()
    queue.run("a", "claim", "1")

    assert capsys.readouterr().out.strip() == HOT.format(level="heavy")
    assert queue.mail == []


def test_a_cooling_mac_grants_and_mails_the_others_on_a_claim(queue: Queue) -> None:
    queue.heat = 2
    queue.run("a", "claim", "1")
    queue.run("b", "claim", "2")
    queue.heat = 0
    queue.run("c", "claim", "3")

    assert sorted(address for address, _ in queue.mail) == ["misk/a", "misk/b"]


@pytest.mark.parametrize(("heat", "shown"), [(0, "limit 2 (heat: nominal),"), (1, "limit 2 (heat: moderate, 1),"), (2, "limit 2 (heat: heavy, 0),"), (None, "limit 2 (heat: no reading),")])
def test_show_prints_the_heat_and_the_capped_limit(queue: Queue, capsys: pytest.CaptureFixture[str], heat: int | None, shown: str) -> None:
    queue.heat = heat
    queue.run("a", "show")

    assert shown in capsys.readouterr().out


@pytest.mark.parametrize("heat", [None, "", "no number here\n", OSError, subprocess.TimeoutExpired])
def test_no_reading_means_no_cap(queue: Queue, capsys: pytest.CaptureFixture[str], heat: object) -> None:
    queue.heat = heat

    if heat is subprocess.TimeoutExpired:
        queue.heat = lambda: subprocess.TimeoutExpired("notifyutil", 5)

    queue.run("a", "claim", "1", "--size", "2")

    assert capsys.readouterr().out == "go\n"


def test_an_unenforced_queue_neither_reads_nor_shows_the_heat(queue: Queue, capsys: pytest.CaptureFixture[str]) -> None:
    queue.limits("[builds]\nlimit = 2\n", enforce=False)
    queue.heat = OSError
    queue.run("a", "show")

    assert "heat" not in capsys.readouterr().out


def kinds(queue: Queue) -> list[str]:
    return [each["event"] for each in queue.events() if each["event"] != "heat"]


def test_a_claim_granted_at_once_logs_a_claim_a_grant_and_a_take(queue: Queue) -> None:
    queue.run("a", "claim", "1", "--priority", "high")
    events = queue.events()

    assert [each["event"] for each in events] == ["heat", "claim", "grant", "take"]
    assert events[1] | {"ts": ""} == {"ts": "", "event": "claim", "agent": "2026-12-06-000538+0800-a", "repo": "fx-misk", "item": "1", "size": 1, "priority": "high", "minutes": 30}
    assert events[2]["wait"] == 0 and events[3]["idle"] == 0


def test_a_waiting_claim_logs_once_then_its_grant_take_and_the_free(queue: Queue) -> None:
    queue.run("a", "claim", "1", "--size", "2")
    queue.run("b", "claim", "2")
    queue.run("b", "claim", "2")
    queue.age("b", "time", 120)

    assert kinds(queue) == ["claim", "grant", "take", "claim"]

    queue.run("a", "free")

    assert kinds(queue)[4:] == ["free", "grant", "take"]
    assert queue.events()[-3]["held"] >= 0 and queue.events()[-2]["wait"] >= 120
    assert queue.events()[-1]["idle"] == 0


def test_a_free_without_a_claim_logs_nothing(queue: Queue) -> None:
    queue.run("a", "free")

    assert kinds(queue) == []


def test_a_held_claim_that_runs_out_of_minutes_logs_a_lapse_with_its_held_time(queue: Queue) -> None:
    queue.run("a", "claim", "1", "--minutes", "10")
    queue.age("a", "since", 61 * 60)
    queue.age("a", "took", 61 * 60)
    queue.run("b", "show")

    lapse = queue.events()[-1]
    assert lapse["event"] == "lapse" and lapse["held"] >= 3660 and lapse["minutes"] == 10


def test_a_script_claim_logs_no_minutes(queue: Queue) -> None:
    queue.run("a", "claim", "1", "--pid", str(os.getpid()))
    queue.run("a", "free")

    assert queue.events()[-1]["minutes"] is None and queue.events()[-1]["held"] >= 0


def test_the_heat_is_logged_when_it_changes(queue: Queue) -> None:
    queue.run("a", "show")
    queue.run("a", "show")
    queue.heat = 1
    queue.run("a", "show")
    queue.run("a", "show")

    heat = [each for each in queue.events() if each["event"] == "heat"]
    assert [(each["level"], each["cap"], each["limit"]) for each in heat] == [(0, None, 2), (1, 1, 1)]


def test_an_unreadable_heat_is_logged_once(queue: Queue) -> None:
    queue.heat = None
    queue.run("a", "show")
    queue.run("a", "show")

    assert [each["level"] for each in queue.events()] == [None]


def test_the_slot_log_is_written_while_the_queue_is_not_enforced(queue: Queue) -> None:
    queue.limits("limit = 2\n", enforce=False)
    queue.run("a", "claim", "1")
    queue.run("a", "free")

    assert [each["event"] for each in queue.events()] == ["claim", "grant", "take", "free"]


def test_the_slot_log_keeps_14_days(queue: Queue) -> None:
    queue.run("a", "claim", "1")
    path = queue.macro / ".macrospace" / "queues" / "slots.jsonl"
    old  = json.dumps({"ts": "2020-01-01T00:00:00+00:00", "event": "claim", "repo": "fx-old"})
    path.write_text(old + "\n" + path.read_text(encoding="utf-8"), encoding="utf-8")
    queue.run("a", "show")

    assert queue.events()
    assert all(each["ts"] > "2021" for each in queue.events())


def test_report_says_when_there_is_no_log(queue: Queue, capsys: pytest.CaptureFixture[str]) -> None:
    queue.limits("limit = 2\n", enforce=False)

    assert queue.run("a", "report") == 0
    assert capsys.readouterr().out == "no slot events in the last 7 days\n"


def test_report_groups_the_waits_idles_and_holds_by_repo_and_by_item(queue: Queue, capsys: pytest.CaptureFixture[str]) -> None:
    queue.run("a", "claim", "1", "--size", "2", "--minutes", "10")
    queue.run("b", "claim", "2", code="mits")
    queue.age("b", "time", 120)
    queue.run("a", "free")
    queue.age("b", "took", 300)
    queue.run("b", "free", code="mits")
    capsys.readouterr()

    assert queue.run("z", "report") == 0
    out = capsys.readouterr().out

    assert "by repo" in out and "the heat is counted only from calls that saw it" in out
    assert any(line.startswith("fx-misk") and "0.0m/0.0m" in line for line in out.splitlines())
    assert any(line.startswith("fx-mits") and " 2.0m/2.0m" in line and "0.0m/0.0m" in line and "5.0m/5.0m" in line for line in out.splitlines())
    assert out.rstrip().endswith("heat: 0.0 hours at cap 1, 0.0 hours at cap 0")

    assert queue.run("z", "report", "--by", "item", "--days", "1") == 0
    by_item = capsys.readouterr().out

    assert "by item" in by_item and any(line.startswith("1 ") for line in by_item.splitlines()) and any(line.startswith("2 ") for line in by_item.splitlines())


def test_report_counts_the_hours_at_each_heat_cap(queue: Queue, capsys: pytest.CaptureFixture[str]) -> None:
    queue.run("a", "show")
    capsys.readouterr()

    def stamp(hours: float) -> str:
        return datetime.fromtimestamp(time.time() - hours * 3600).astimezone().isoformat(timespec="seconds")

    rows = [{"ts": stamp(4), "event": "heat", "level": 1, "cap": 1, "limit": 1}, {"ts": stamp(3), "event": "heat", "level": 2, "cap": 0, "limit": 0}, {"ts": stamp(1), "event": "heat", "level": 0, "cap": None, "limit": 2}, {"ts": stamp(1), "event": "claim", "repo": "fx-misk", "item": "1"}]
    (queue.macro / ".macrospace" / "queues" / "slots.jsonl").write_text("".join(json.dumps(each) + "\n" for each in rows), encoding="utf-8")

    queue.run("a", "report")

    assert "heat: 1.0 hours at cap 1, 2.0 hours at cap 0" in capsys.readouterr().out


def beat(queue: Queue, *minutes_ago: float) -> None:
    queue.thermal_log(*((ago, 0, 5.0) for ago in minutes_ago))


def test_sleep_spans_are_gaps_of_over_five_minutes_in_the_heat_log(queue: Queue) -> None:
    mod = runpy.run_path(str(SCRIPTS_DIR / "build-queue.py"))
    now = time.time()
    beat(queue, 100, 99, 60, 59, 2)
    spans = mod["sleep_spans"](now - 6000, now, now)

    assert [round((two - one) / 60) for one, two in spans] == [39, 57]
    assert mod["asleep_in"](spans, now - 3600, now) == pytest.approx(57 * 60, abs=2)
    assert mod["asleep"](now - 7200, now - 3000, folder=queue.thermal) == pytest.approx(48 * 60, abs=2)


def test_the_open_end_counts_as_sleep_only_up_to_the_last_wake(queue: Queue) -> None:
    mod = runpy.run_path(str(SCRIPTS_DIR / "build-queue.py"))
    now = time.time()
    beat(queue, 60, 59)
    one = mod["sleep_spans"]

    queue.wake = None
    assert len(one(now - 7200, now, now)) == 0

    queue.wake = f"{{ sec = {int(now - 30 * 60)}, usec = 0 }} Thu"
    assert [round((b - a) / 60) for a, b in one(now - 7200, now, now)] == [29]

    queue.wake = f"{{ sec = {int(now - 90 * 60)}, usec = 0 }} Thu"
    assert one(now - 7200, now, now) == []

    queue.wake = "garbage"
    assert one(now - 7200, now, now) == []

    queue.wake = OSError
    assert one(now - 7200, now, now) == []


def test_the_open_end_is_not_known_when_now_is_over_a_day_past_the_window(queue: Queue) -> None:
    mod = runpy.run_path(str(SCRIPTS_DIR / "build-queue.py"))
    now = time.time()
    beat(queue, 25 * 60, 25 * 60 - 1)
    queue.wake = f"{{ sec = {int(now - 3600)}, usec = 0 }} Thu"

    assert mod["sleep_spans"](now - 26 * 3600, now - 26 * 3600, now) == []


def test_a_span_older_than_the_heat_log_and_a_bad_line_are_no_sleep(queue: Queue) -> None:
    mod = runpy.run_path(str(SCRIPTS_DIR / "build-queue.py"))
    now = time.time()
    beat(queue, 10, 9)
    day = next(queue.thermal.glob("*.jsonl"))
    day.write_text("not json\n" + day.read_text(encoding="utf-8"), encoding="utf-8")

    assert mod["sleep_spans"](now - 30 * 86400, now - 29 * 86400, now) == []
    assert mod["asleep"](now - 20 * 60, now, folder=queue.thermal / "none") == 0
    assert mod["sleep_spans"](now - 3600, now, now) == []


def test_report_leaves_the_sleep_out_of_wait_idle_and_held(queue: Queue, capsys: pytest.CaptureFixture[str]) -> None:
    queue.run("a", "show")
    now = time.time()
    beat(queue, 100, 99, 40, 39, 1)  # sleeps: 99 to 40 and 39 to 1 minutes ago

    def stamp(minutes: float) -> str:
        return datetime.fromtimestamp(now - minutes * 60).astimezone().isoformat(timespec="seconds")

    rows = [
        {"ts": stamp(30), "event": "grant", "repo": "fx-misk", "item": "1", "wait": 80 * 60},
        {"ts": stamp(30), "event": "take", "repo": "fx-misk", "item": "1", "idle": 80 * 60},
        {"ts": stamp(30), "event": "free", "repo": "fx-misk", "item": "1", "held": 80 * 60, "minutes": 160},
        {"ts": stamp(200), "event": "heat", "level": 1, "cap": 1, "limit": 1},
    ]
    (queue.macro / ".macrospace" / "queues" / "slots.jsonl").write_text("".join(json.dumps(each) + "\n" for each in rows), encoding="utf-8")
    capsys.readouterr()
    queue.run("z", "report")
    out = capsys.readouterr().out

    assert "awake time" in out
    line = next(each for each in out.splitlines() if each.startswith("fx-misk"))
    assert line.count("12.0m/12.0m") == 3
    assert "heat: 1.7 hours at cap 1" in out


def test_report_with_no_heat_log_counts_clock_time(queue: Queue, capsys: pytest.CaptureFixture[str]) -> None:
    queue.run("a", "show")
    stamp = datetime.fromtimestamp(time.time() - 60).astimezone().isoformat(timespec="seconds")
    row   = {"ts": stamp, "event": "grant", "repo": "fx-misk", "item": "1", "wait": 3000}
    (queue.macro / ".macrospace" / "queues" / "slots.jsonl").write_text(json.dumps(row) + "\n", encoding="utf-8")
    capsys.readouterr()
    queue.run("z", "report")

    assert "50.0m/50.0m" in capsys.readouterr().out


def write_queues(queue: Queue, text: str) -> None:
    folder = queue.macro / "fx-agents-arch" / "docs" / "queues"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "queues.toml").write_text(text, encoding="utf-8")


def states(queue: Queue) -> dict[str, str]:
    return {each["agent"].split("-", 4)[-1]: each["state"] for each in queue.claims()}


def test_heavy_in_queues_toml_sets_the_limit_over_the_old_file(queue: Queue) -> None:
    queue.limits("limit = 2\n")
    write_queues(queue, "[heavy]\nlimit = 1\nenforce = true\n")

    queue.run("a", "claim", "1")
    queue.run("b", "claim", "2")

    assert states(queue) == {"a": "held", "b": "waiting"}


def test_queues_toml_without_heavy_falls_back_to_the_old_file(queue: Queue) -> None:
    queue.limits("limit = 1\n")
    write_queues(queue, "[build]\nlimit = 5\n")

    queue.run("a", "claim", "1")
    queue.run("b", "claim", "2")

    assert states(queue) == {"a": "held", "b": "waiting"}


def test_heavy_enforce_comes_from_heavy_not_the_old_file(queue: Queue, capsys: pytest.CaptureFixture[str]) -> None:
    queue.limits("limit = 1\nenforce = true\n")
    write_queues(queue, "[heavy]\nlimit = 1\nenforce = false\n")

    queue.run("a", "claim", "1")

    assert capsys.readouterr().out.startswith("go (the build queue is not enforced yet)")


def test_a_heavy_table_without_enforce_keeps_the_old_files_enforce(queue: Queue) -> None:
    queue.limits("limit = 2\nenforce = true\n")
    write_queues(queue, '[heavy]\nlimit = 1\nopen-for = "none"\n')

    queue.run("a", "claim", "1")
    queue.run("b", "claim", "2")

    assert states(queue) == {"a": "held", "b": "waiting"}


def test_a_queues_toml_that_cannot_be_parsed_is_refused(queue: Queue) -> None:
    write_queues(queue, "[heavy\nlimit = \n")

    assert queue.run("a", "claim", "1") == 1
    assert queue.events() == []


def test_a_heavy_that_is_not_a_table_is_refused(queue: Queue) -> None:
    write_queues(queue, "heavy = 3\n")

    assert queue.run("a", "claim", "1") == 1
    assert queue.events() == []


def test_a_heavy_table_without_enforce_is_not_enforced_when_the_old_file_is_not(queue: Queue, capsys: pytest.CaptureFixture[str]) -> None:
    queue.limits("limit = 2\n", enforce=False)
    write_queues(queue, "[heavy]\nlimit = 1\n")

    queue.run("a", "claim", "1")

    assert capsys.readouterr().out.startswith("go (the build queue is not enforced yet)")


def test_heavy_open_for_lets_in_that_priority_and_above(queue: Queue) -> None:
    write_queues(queue, '[heavy]\nenforce = true\nopen-for = "high"\n')

    queue.run("a", "claim", "1", "--priority", "medium")
    queue.run("b", "claim", "2", "--priority", "high")

    assert states(queue) == {"a": "waiting", "b": "held"}


@pytest.mark.parametrize("word", ["closed", "ubermax"])
def test_heavy_open_for_closed_lets_nothing_in(queue: Queue, word: str) -> None:
    write_queues(queue, f'[heavy]\nenforce = true\nopen-for = "{word}"\n')

    queue.run("a", "claim", "1", "--priority", "immediate")

    assert states(queue) == {"a": "waiting"}


def test_heavy_open_for_none_is_open(queue: Queue) -> None:
    write_queues(queue, '[heavy]\nenforce = true\nopen-for = "none"\n')

    queue.run("a", "claim", "1", "--priority", "none")

    assert states(queue) == {"a": "held"}


def test_heavy_with_an_unknown_open_for_is_refused(queue: Queue, capsys: pytest.CaptureFixture[str]) -> None:
    write_queues(queue, '[heavy]\nenforce = true\nopen-for = "sometimes"\n')

    assert queue.run("a", "claim", "1") != 0


def test_set_is_refused_while_heavy_holds_the_limit(queue: Queue) -> None:
    write_queues(queue, "[heavy]\nenforce = true\n")

    assert queue.run("a", "set", "--key", "limit", "--value", "1") == 1


def test_check_says_ok_with_no_claim(queue: Queue, capsys: pytest.CaptureFixture[str]) -> None:
    assert queue.run("a", "check") == 0
    assert capsys.readouterr().out == "ok\n"


def test_check_says_ok_for_a_held_claim_nobody_waits_on(queue: Queue, capsys: pytest.CaptureFixture[str]) -> None:
    queue.run("a", "claim", "1")
    capsys.readouterr()

    queue.run("a", "check")

    assert capsys.readouterr().out == "ok\n"


def fill(queue: Queue) -> None:
    """
    a (high) and b (low) hold both slots; c, immediate, waits for one and has waited 3 minutes
    """
    queue.run("a", "claim", "1", "--priority", "high")
    queue.run("b", "claim", "2", "--priority", "low")
    queue.run("c", "claim", "3", "--priority", "immediate")
    queue.age("c", "time", 180)
    queue.mail.clear()


def test_an_immediate_claim_that_waited_under_two_minutes_asks_nobody(queue: Queue) -> None:
    queue.run("a", "claim", "1", "--priority", "high")
    queue.run("b", "claim", "2", "--priority", "low")
    queue.run("c", "claim", "3", "--priority", "immediate")
    queue.age("c", "time", 100)

    queue.run("d", "show")

    assert queue.mail == [] and all(each["yield_for"] is None for each in queue.claims())


def test_after_two_minutes_the_lowest_priority_holder_is_asked_to_yield(queue: Queue, capsys: pytest.CaptureFixture[str]) -> None:
    fill(queue)

    queue.run("d", "show")

    flagged = {each["agent"].split("-", 4)[-1]: each["yield_for"] for each in queue.claims()}
    assert flagged["b"].endswith("-c") and flagged["a"] is None and flagged["c"] is None
    assert [address for address, _ in queue.mail] == ["misk/b"]
    assert "yield" in queue.mail[0][1] and "3" in queue.mail[0][1]


def test_a_holder_is_asked_once_per_immediate_claim(queue: Queue) -> None:
    fill(queue)

    queue.run("d", "show")
    queue.run("d", "show")

    assert len(queue.mail) == 1


def test_the_ask_is_logged(queue: Queue) -> None:
    fill(queue)

    queue.run("d", "show")

    log = (queue.macro / ".macrospace" / "queues" / "builds.log").read_text(encoding="utf-8")
    assert "asked misk/b" in log and "yield for immediate item 3" in log


def test_check_says_yield_to_a_flagged_holder_and_ok_to_the_others(queue: Queue, capsys: pytest.CaptureFixture[str]) -> None:
    fill(queue)
    queue.run("d", "show")
    capsys.readouterr()

    queue.run("b", "check")
    queue.run("a", "check")

    assert capsys.readouterr().out == "yield\nok\n"


def test_check_itself_asks_when_the_time_has_come(queue: Queue, capsys: pytest.CaptureFixture[str]) -> None:
    fill(queue)
    capsys.readouterr()

    queue.run("b", "check")

    assert capsys.readouterr().out.splitlines()[0] == "yield"


def test_more_holders_are_asked_while_the_claim_still_does_not_fit(queue: Queue) -> None:
    queue.run("a", "claim", "1", "--priority", "high")
    queue.run("b", "claim", "2", "--priority", "low")
    queue.run("c", "claim", "3", "--priority", "immediate", "--size", "2")
    queue.age("c", "time", 180)
    queue.mail.clear()

    queue.run("d", "show")

    assert sorted(address for address, _ in queue.mail) == ["misk/a", "misk/b"]


def test_nobody_yields_to_an_equal_immediate_holder(queue: Queue) -> None:
    queue.run("a", "claim", "1", "--priority", "immediate", "--size", "2")
    queue.run("c", "claim", "3", "--priority", "immediate")
    queue.age("c", "time", 180)
    queue.mail.clear()

    queue.run("d", "show")

    assert queue.mail == [] and all(each["yield_for"] is None for each in queue.claims())


def test_nobody_yields_when_their_release_would_not_make_it_fit(queue: Queue) -> None:
    queue.run("a", "claim", "1", "--priority", "low")
    queue.run("b", "claim", "2", "--priority", "immediate")
    queue.run("c", "claim", "3", "--priority", "immediate", "--size", "2")
    queue.age("c", "time", 180)
    queue.mail.clear()

    queue.run("d", "show")

    assert queue.mail == []


def test_nothing_yields_under_a_limit_of_zero(queue: Queue) -> None:
    fill(queue)
    queue.limits("limit = 0\n")

    queue.run("d", "show")

    assert queue.mail == []


def test_the_flag_goes_when_the_immediate_claim_does(queue: Queue, capsys: pytest.CaptureFixture[str]) -> None:
    fill(queue)
    queue.run("d", "show")
    queue.run("c", "free")
    queue.run("d", "show")
    capsys.readouterr()

    queue.run("b", "check")

    assert capsys.readouterr().out == "ok\n"


def test_a_flagged_holders_free_keeps_its_place_and_passes_the_slot(queue: Queue, capsys: pytest.CaptureFixture[str]) -> None:
    fill(queue)
    queue.run("d", "show")
    before = next(each["time"] for each in queue.claims() if each["agent"].endswith("-b"))
    queue.mail.clear()
    capsys.readouterr()

    queue.run("b", "free")

    assert "your place in line is kept" in capsys.readouterr().out
    assert states(queue) == {"a": "held", "b": "waiting", "c": "held"}
    assert next(each["time"] for each in queue.claims() if each["agent"].endswith("-b")) == before
    assert [address for address, _ in queue.mail] == ["misk/c"]


def test_a_free_by_an_unflagged_holder_drops_the_claim(queue: Queue) -> None:
    queue.run("a", "claim", "1")
    queue.run("a", "free")

    assert queue.claims() == []


def test_a_yielded_claim_goes_again_when_the_slot_is_free(queue: Queue, capsys: pytest.CaptureFixture[str]) -> None:
    fill(queue)
    queue.run("d", "show")
    queue.run("b", "free")
    queue.run("c", "claim", "3", "--priority", "immediate")
    queue.run("c", "free")
    expire_reservations(queue)
    capsys.readouterr()

    queue.run("b", "claim", "2", "--priority", "low")

    assert capsys.readouterr().out == "go\n"
    assert states(queue)["b"] == "held"


def test_not_enforced_check_says_ok_and_nothing_yields(queue: Queue, capsys: pytest.CaptureFixture[str]) -> None:
    queue.limits("limit = 2\n", enforce=False)

    queue.run("a", "check")

    assert capsys.readouterr().out == "ok\n" and queue.mail == []


@pytest.mark.parametrize("bad", ['{"ts": "2026-12-07T10:00:0', "not json", "[1, 2]", '"text"', '{"event": "claim"}', '{"ts": "yesterday", "event": "claim"}', '{"ts": 5, "event": "claim"}', '{"ts": "2026-12-07T10:00:00+08:00"}'])
def test_a_bad_line_in_the_slot_log_is_skipped(queue: Queue, capsys: pytest.CaptureFixture[str], bad: str) -> None:
    queue.run("a", "claim", "1")
    queue.run("a", "free")
    path = queue.macro / ".macrospace" / "queues" / "slots.jsonl"
    path.write_text(bad + "\n" + path.read_text(encoding="utf-8"), encoding="utf-8")
    capsys.readouterr()

    assert queue.run("b", "claim", "2") == 0
    assert queue.run("b", "free") == 0
    assert queue.run("b", "report") == 0
    assert "claims" in capsys.readouterr().out


def expire_reservations(queue: Queue) -> None:
    path  = queue.macro / ".macrospace" / "queues" / "builds.json"
    state = json.loads(path.read_text(encoding="utf-8"))

    for each in state["reserved"]:
        each["until"] -= 61

    path.write_text(json.dumps(state), encoding="utf-8")


def immediate(queue: Queue, who: str = "imm", *flags: str) -> int:
    return queue.run(who, "claim", "9", "--size", "2", "--priority", "immediate", *flags)


def test_an_immediate_agent_keeps_the_slot_between_its_own_runs(queue: Queue) -> None:
    immediate(queue, "imm", "--pid", str(os.getpid()))
    queue.run("top", "claim", "2", "--size", "2", "--priority", "top")
    queue.run("imm", "free")

    assert queue.holders() == []

    immediate(queue, "imm", "--pid", str(os.getpid()))

    assert queue.holders() == ["imm"]
    assert [each["event"] for each in queue.events() if each["event"] in ("reserve", "unreserve")] == ["reserve", "unreserve"]


def test_the_reservation_lapses_after_60_seconds_and_the_waiting_claim_is_granted(queue: Queue) -> None:
    immediate(queue, "imm", "--pid", str(os.getpid()))
    queue.run("top", "claim", "2", "--size", "2", "--priority", "top")
    queue.run("imm", "free")
    path  = queue.macro / ".macrospace" / "queues" / "builds.json"
    state = json.loads(path.read_text(encoding="utf-8"))
    state["reserved"][0]["until"] -= 61
    path.write_text(json.dumps(state), encoding="utf-8")
    queue.run("other", "show")

    assert queue.holders() == ["top"]
    assert [each["why"] for each in queue.events() if each["event"] == "unreserve"] == ["expired"]


def test_a_reservation_holds_back_only_what_it_needs(queue: Queue) -> None:
    queue.run("imm", "claim", "9", "--size", "1", "--priority", "immediate", "--pid", str(os.getpid()))
    queue.run("imm", "free")
    queue.run("light", "claim", "2", "--size", "1")
    queue.run("heavy", "claim", "3", "--size", "2", "--priority", "top")

    assert queue.holders() == ["light"]


def test_show_lists_a_reservation(queue: Queue, capsys: pytest.CaptureFixture[str]) -> None:
    immediate(queue, "imm", "--pid", str(os.getpid()))
    queue.run("imm", "free")
    capsys.readouterr()
    queue.run("a", "show")

    assert "reserved" in capsys.readouterr().out


def test_a_non_immediate_free_reserves_nothing(queue: Queue) -> None:
    queue.run("a", "claim", "1", "--size", "2", "--priority", "top")
    queue.run("a", "free")

    assert "reserve" not in kinds(queue)


def test_a_taken_grant_is_not_withdrawn_for_an_immediate_claim_which_asks_its_holder_to_yield_instead(queue: Queue) -> None:
    queue.run("holder", "claim", "1", "--size", "2", "--priority", "high")
    queue.run("top", "claim", "2", "--size", "2", "--priority", "top")
    queue.run("holder", "free")
    immediate(queue)

    assert queue.holders() == ["top"]
    assert "withdraw" not in kinds(queue)


def test_claiming_again_with_a_higher_priority_raises_the_claim_and_logs_it(queue: Queue) -> None:
    queue.run("holder", "claim", "1", "--size", "2", "--priority", "high")
    queue.run("imm", "claim", "9", "--size", "2", "--priority", "medium")
    queue.run("imm", "claim", "9", "--size", "2", "--priority", "immediate")
    queue.run("holder", "free")

    assert queue.holders() == ["imm"]
    assert [each.get("was") for each in queue.events() if each["event"] == "reclaim"] == ["medium"]


def test_claiming_again_without_a_priority_keeps_the_claims_own(queue: Queue) -> None:
    queue.run("holder", "claim", "1", "--size", "2", "--priority", "high")
    queue.run("imm", "claim", "9", "--size", "2", "--priority", "immediate")
    queue.run("imm", "claim", "9", "--size", "2")

    assert [each["priority"] for each in queue.claims() if each["agent"].endswith("-imm")] == ["immediate"]
    assert "reclaim" not in kinds(queue)


def test_a_new_claim_without_a_priority_is_medium(queue: Queue) -> None:
    queue.run("a", "claim", "1", "--size", "2")

    assert queue.claims()[0]["priority"] == "medium"


def test_a_new_claim_without_a_priority_takes_its_items_priority(queue: Queue) -> None:
    queue.item("123456", "imp, misk, build-test-doing", body="priority: immediate\n")
    queue.run("a", "claim", "123456", "--size", "2")

    assert queue.claims()[0]["priority"] == "immediate"


def test_claiming_again_for_another_item_does_not_change_the_priority(queue: Queue) -> None:
    queue.run("a", "claim", "1", "--size", "2", "--priority", "low")
    queue.run("a", "claim", "2", "--size", "2", "--priority", "top")

    assert queue.claims()[0]["priority"] == "low"


def test_a_hand_claim_raised_in_size_is_logged(queue: Queue) -> None:
    queue.run("a", "claim", "1", "--size", "1")
    queue.run("a", "claim", "1", "--size", "2")

    assert [each.get("was_size") for each in queue.events() if each["event"] == "reclaim"] == [1]


NEAR = "waiting (the Mac is near its power budget: {watts} W of {budget} W); end your turn: mail wakes you when the load falls and your slot is free"


def test_a_build_under_the_watt_budget_is_granted(queue: Queue) -> None:
    queue.steady(5)
    queue.run("a", "claim", "1")
    queue.run("b", "claim", "2")

    assert [each["state"] for each in queue.claims()] == ["held", "held"]


def test_a_build_over_the_watt_budget_waits_with_the_watts_answer(queue: Queue, capsys: pytest.CaptureFixture[str]) -> None:
    queue.steady(28)
    queue.run("a", "claim", "1")
    capsys.readouterr()

    assert queue.run("b", "claim", "2") == 0
    assert capsys.readouterr().out == NEAR.format(watts="28.0", budget="32.0") + "\n"
    assert [each["state"] for each in queue.claims()] == ["held", "waiting"]


def test_the_first_build_is_granted_whatever_the_watts(queue: Queue, capsys: pytest.CaptureFixture[str]) -> None:
    queue.steady(30)

    assert queue.run("a", "claim", "1") == 0
    assert capsys.readouterr().out == "go\n"


def test_a_light_build_leaves_room_for_another_but_a_heavy_one_does_not(queue: Queue) -> None:
    queue.limits("limit = 4\n")
    queue.steady(17)
    queue.run("a", "claim", "1")
    queue.run("b", "claim", "2")
    assert queue.holders() == ["a", "b"]

    queue.run("a", "free")
    queue.run("b", "free")
    queue.run("c", "claim", "3", "--size", "2")
    queue.run("d", "claim", "4")

    assert queue.holders() == ["c"]


def test_the_guess_for_a_new_build_fades_over_three_minutes(queue: Queue) -> None:
    queue.steady(28)
    queue.run("a", "claim", "1")
    queue.run("b", "claim", "2")
    assert queue.holders() == ["a"]

    queue.age("a", "granted_at", 60)
    queue.run("z", "tick")
    assert queue.holders() == ["a"]

    queue.age("a", "granted_at", 200)
    queue.run("z", "tick")

    assert queue.holders() == ["a", "b"]


def test_claiming_again_leaves_the_time_of_the_grant_alone(queue: Queue) -> None:
    queue.run("a", "claim", "1")
    first = queue.claims()[0]["granted_at"]
    queue.run("a", "claim", "1")

    assert first > 0
    assert queue.claims()[0]["granted_at"] == first


def test_a_tick_grants_the_waiting_claim_when_the_watts_fall_and_wakes_its_agent(queue: Queue) -> None:
    queue.steady(28)
    queue.run("a", "claim", "1")
    queue.run("b", "claim", "2", code="isos")
    assert queue.mail == []

    queue.steady(5)
    queue.run("z", "tick")

    assert queue.holders() == ["a", "b"]
    assert queue.mail[0][0] == "isos/b"


def test_the_heat_answers_before_the_watts(queue: Queue, capsys: pytest.CaptureFixture[str]) -> None:
    queue.steady(30)
    queue.heat = 2
    queue.run("a", "claim", "1")

    assert capsys.readouterr().out == HOT.format(level="heavy") + "\n"


@pytest.mark.parametrize("rows", [
    [(0, 0, 30)],
    [(ago, 0, 30) for ago in range(20, 7, -1)],
    [],
], ids=["too few lines", "last line stale", "no lines"])
def test_a_thin_or_stale_log_gives_no_watt_check(queue: Queue, rows: list[tuple[float, int, float]]) -> None:
    queue.thermal_log(*rows)
    queue.run("a", "claim", "1")
    queue.run("b", "claim", "2")

    assert queue.holders() == ["a", "b"]


def test_a_queue_not_enforced_ignores_the_watts(queue: Queue) -> None:
    queue.limits("enforce = false\n", enforce=False)
    queue.steady(30)
    queue.run("a", "claim", "1")
    queue.run("b", "claim", "2")

    assert queue.holders() == ["a", "b"]


def test_lines_of_the_log_that_do_not_parse_are_skipped(queue: Queue, capsys: pytest.CaptureFixture[str]) -> None:
    queue.steady(28)
    day = next(queue.thermal.glob("*.jsonl"))
    day.write_text("not json\n{}\n" + '{"at": "x", "level": 0, "watts": 1}\n' + '{"at": "2026-12-11T10:00:00+08:00", "level": 0, "watts": true}\n' + day.read_text(encoding="utf-8"), encoding="utf-8")
    queue.run("a", "claim", "1")
    capsys.readouterr()
    queue.run("b", "claim", "2")

    assert capsys.readouterr().out == NEAR.format(watts="28.0", budget="32.0") + "\n"


def test_with_cooling_off_the_budget_is_16_watts_and_holds_a_claim_at_20(queue: Queue, capsys: pytest.CaptureFixture[str]) -> None:
    queue.limits("limit = 2\n", cooling=False)
    queue.steady(12)
    queue.run("a", "claim", "1")
    capsys.readouterr()
    queue.steady(20)

    assert queue.run("b", "claim", "2") == 0
    assert capsys.readouterr().out == NEAR.format(watts="20.0", budget="16.0") + "\n"
    assert [each["state"] for each in queue.claims()] == ["held", "waiting"]


def test_with_cooling_on_the_same_20_watts_is_granted(queue: Queue) -> None:
    queue.steady(12)
    queue.run("a", "claim", "1")
    queue.steady(20)
    queue.run("b", "claim", "2")

    assert [each["state"] for each in queue.claims()] == ["held", "held"]


def test_moderate_heat_allows_one_slot_cooled_and_none_uncooled(queue: Queue) -> None:
    queue.heat = 1
    queue.limits("limit = 2\n", cooling=False)
    queue.run("a", "claim", "1")
    assert [each["state"] for each in queue.claims()] == ["waiting"]
    queue.run("a", "free")

    queue.limits("limit = 2\n", cooling=True)
    queue.run("a", "claim", "1")
    assert [each["state"] for each in queue.claims()] == ["held"]


def test_an_absent_cooling_key_means_off(queue: Queue, capsys: pytest.CaptureFixture[str]) -> None:
    queue.limits("limit = 2\nenforce = true\n", cooling=False)
    controls_file(queue).write_text("limit = 2\nenforce = true\nsent-back-grace = 300\n", encoding="utf-8")
    queue.run("z", "show")

    assert "budget 16.0 W (cooling off)\n" in capsys.readouterr().out


def test_a_cooling_key_that_is_not_a_boolean_is_an_error(queue: Queue, capsys: pytest.CaptureFixture[str]) -> None:
    queue.limits("cooling = \"yes\"\n")

    assert queue.run("a", "claim", "1") == 1
    assert "cooling is true or false" in capsys.readouterr().err


def test_set_cooling_changes_the_file_and_logs_who_set_it(queue: Queue, capsys: pytest.CaptureFixture[str]) -> None:
    assert queue.run("a", "set", "--key", "cooling", "--value", "off") == 0
    assert "cooling is now off" in capsys.readouterr().out
    assert tomllib.loads(controls_file(queue).read_text(encoding="utf-8"))["cooling"] is False
    assert "misk/a set cooling to off" in (queue.macro / ".macrospace" / "queues" / "builds.log").read_text(encoding="utf-8")

    queue.run("z", "show")
    assert "budget 16.0 W (cooling off)\n" in capsys.readouterr().out


def test_cooling_is_read_from_the_heavy_table_when_it_has_one(queue: Queue, capsys: pytest.CaptureFixture[str]) -> None:
    queue.limits("cooling = false\n")
    write_queues(queue, "[heavy]\nlimit = 2\nenforce = true\ncooling = true\n")
    queue.run("z", "show")

    assert "budget 32.0 W (cooling on)\n" in capsys.readouterr().out


def test_show_prints_the_watts_and_the_cooling_budget(queue: Queue, capsys: pytest.CaptureFixture[str]) -> None:
    queue.steady(11.2)
    queue.run("z", "show")

    assert "watts 11.2 (3 min), budget 32.0 W (cooling on)\n" in capsys.readouterr().out


def test_two_lines_a_minute_apart_in_the_window_give_a_watt_check(queue: Queue) -> None:
    queue.thermal_log((61 / 60 + 0.5, 0, 30), (0, 0, 30))
    queue.run("a", "claim", "1")
    queue.run("b", "claim", "2")

    assert queue.holders() == ["a"]


def test_the_watts_mean_ignores_readings_older_than_three_minutes(queue: Queue, capsys: pytest.CaptureFixture[str]) -> None:
    queue.thermal_log(*((ago, 0, 90.0) for ago in range(9, 3, -1)), *((ago, 0, 11.2) for ago in range(2, -1, -1)))
    queue.run("z", "show")

    assert "watts 11.2 (3 min)" in capsys.readouterr().out


def test_show_says_when_there_is_no_watts_reading(queue: Queue, capsys: pytest.CaptureFixture[str]) -> None:
    queue.run("z", "show")

    assert "watts: no reading, budget 32.0 W (cooling on)\n" in capsys.readouterr().out


def test_an_unenforced_queue_shows_no_watts(queue: Queue, capsys: pytest.CaptureFixture[str]) -> None:
    queue.limits("enforce = false\n", enforce=False)
    queue.run("z", "show")

    assert "watts" not in capsys.readouterr().out


def test_moves_to_heavy_do_not_change_the_budget(queue: Queue, capsys: pytest.CaptureFixture[str]) -> None:
    queue.steady(5, then=queue.moves(12, 16))
    queue.run("z", "show")

    assert "budget 32.0 W (cooling on)\n" in capsys.readouterr().out


def test_only_today_and_yesterday_of_the_thermal_log_are_read(tmp_path: Path) -> None:
    draw   = runpy.run_path(str(SCRIPTS_DIR / "build-queue.py"))["Draw"]
    now    = datetime(2026, 12, 13, 0, 1).astimezone()
    folder = tmp_path / "thermal"
    folder.mkdir()

    def write(day: str, *stamps: datetime) -> None:
        (folder / f"{day}.jsonl").write_text("".join(json.dumps({"at": each.isoformat(timespec="seconds"), "watts": 10.0}) + "\n" for each in stamps), encoding="utf-8")

    write("2026-12-12", *(datetime(2026, 12, 12, 23, 55 + each).astimezone() for each in range(5)))
    write("2026-12-13", datetime(2026, 12, 13, 0, 0).astimezone())
    write("2026-12-11", *(datetime(2026, 12, 13, 0, each).astimezone() for each in range(4)))

    assert draw.from_path(folder, now.timestamp(), True).watts == 10.0
    (folder / "2026-12-12.jsonl").unlink()
    assert draw.from_path(folder, now.timestamp(), True).watts is None


def test_every_claim_grant_and_free_is_recorded_with_the_watts_and_heat(queue: Queue) -> None:
    queue.limits("limit = 4\n")
    queue.steady(20)
    queue.run("a", "claim", "1", "--size", "2")
    queue.run("b", "claim", "2")
    queue.run("a", "free")

    lines = queue.log_lines()
    assert [each.split()[1] for each in lines] == ["claim", "grant", "claim", "hot", "free", "grant"]
    assert lines[0].endswith("priority=medium in_use=2 watts=20.0 budget=32.0 heat=0")
    assert "agent=2026-12-06-000538+0800-a item=1 size=2" in lines[0]
    assert lines[3].endswith("why=watts")


def test_a_hot_answer_from_the_heat_is_recorded_with_its_cause(queue: Queue) -> None:
    queue.run("a", "claim", "1")
    queue.heat = 2
    queue.run("b", "claim", "2")

    assert queue.log_lines()[-1].endswith("watts=none budget=32.0 heat=2 why=heat")


def test_a_claim_whose_minutes_ran_out_is_recorded_as_dropped(queue: Queue) -> None:
    queue.run("a", "claim", "1")
    queue.age("a", "since", 3600 * 5)
    queue.run("z", "tick")

    assert [each for each in queue.log_lines() if " drop " in each][0].endswith("why=minutes")


def test_a_claim_whose_process_is_gone_is_recorded_as_dropped(queue: Queue) -> None:
    queue.run("a", "claim", "1", "--pid", "99999999")
    queue.run("z", "tick")

    assert [each for each in queue.log_lines() if " drop " in each][0].endswith("why=gone")


def test_a_run_with_nothing_to_record_writes_no_log(queue: Queue) -> None:
    queue.run("z", "tick")

    assert queue.log_lines() == []


def floor(queue: Queue, gib: str = "20", enforce: bool = True) -> None:
    queue.limits(f"limit = 2\nmin-free-gib = {gib}\n", enforce=enforce)


def test_a_claim_waits_while_the_disk_is_below_the_floor(queue: Queue, capsys: pytest.CaptureFixture[str]) -> None:
    floor(queue)
    queue.free_gib = 14

    assert queue.run("a", "claim", "1") == 0

    out = capsys.readouterr().out
    assert out.startswith("waiting (the disk is low: 14 GiB free, floor 20 GiB; run sweep-rust-caches with days 1)")
    assert "mail wakes you when the disk has space and your slot is free" in out
    assert states(queue) == {"a": "waiting"}
    assert queue.mail == []


@pytest.mark.parametrize("free", [20, 20.5, 100])
def test_a_claim_is_granted_at_or_above_the_floor(queue: Queue, capsys: pytest.CaptureFixture[str], free: float) -> None:
    floor(queue)
    queue.free_gib = free
    queue.run("a", "claim", "1")

    assert capsys.readouterr().out.startswith("go")


def test_a_running_build_carries_on_when_the_disk_falls(queue: Queue) -> None:
    floor(queue)
    queue.run("a", "claim", "1")
    queue.free_gib = 5
    queue.run("b", "claim", "2")

    assert states(queue) == {"a": "held", "b": "waiting"}


def test_the_tick_grants_a_waiting_claim_when_space_is_back(queue: Queue) -> None:
    floor(queue)
    queue.free_gib = 5
    queue.run("a", "claim", "1")
    queue.run("z", "tick")

    assert states(queue) == {"a": "waiting"}

    queue.free_gib = 30
    queue.run("z", "tick")

    assert states(queue) == {"a": "held"}
    assert [address for address, _ in queue.mail] == ["arch/coord-code", "misk/a"]


def test_the_tick_mails_coord_code_once_for_each_low_spell(queue: Queue, capsys: pytest.CaptureFixture[str]) -> None:
    floor(queue)
    queue.free_gib = 14
    queue.run("a", "claim", "1")
    queue.run("z", "tick")
    queue.run("z", "tick")

    address, body = queue.mail[0]
    assert address == "arch/coord-code" and len(queue.mail) == 1
    assert "subject: the disk is low: sweep" in body
    assert "14 GiB free, below the build queue's floor of 20 GiB" in body
    assert "misk/a (item 1)" in body and "sweep-rust-caches with days 1" in body
    assert "told arch/coord-code the disk is low" in capsys.readouterr().out

    queue.free_gib = 30
    queue.run("z", "tick")
    queue.free_gib = 10
    queue.run("z", "tick")

    assert [address for address, _ in queue.mail].count("arch/coord-code") == 2


def test_a_low_disk_with_no_waiting_claim_is_still_mailed(queue: Queue) -> None:
    floor(queue)
    queue.free_gib = 14
    queue.run("z", "tick")

    assert "Waiting claims: none yet." in queue.mail[0][1]


def test_only_the_tick_mails_about_the_disk(queue: Queue) -> None:
    floor(queue)
    queue.free_gib = 14
    queue.run("a", "claim", "1")
    queue.run("a", "show")

    assert queue.mail == []


def test_a_spell_is_not_mailed_again_while_the_volume_cannot_be_read(queue: Queue) -> None:
    floor(queue)
    queue.free_gib = 14
    queue.run("z", "tick")
    queue.free_gib = None
    queue.run("z", "tick")
    queue.free_gib = 14
    queue.run("z", "tick")

    assert len(queue.mail) == 1


def test_a_failed_disk_mail_is_reported_and_the_exit_stays_zero(queue: Queue, capsys: pytest.CaptureFixture[str]) -> None:
    floor(queue)
    queue.free_gib = 14
    queue.mail_result = 1

    assert queue.run("z", "tick") == 0
    assert "ERROR: could not mail arch/coord-code" in capsys.readouterr().err


def test_the_disk_is_not_checked_while_the_queue_is_not_enforced(queue: Queue, capsys: pytest.CaptureFixture[str]) -> None:
    floor(queue, enforce=False)
    queue.free_gib = 1
    queue.run("a", "claim", "1")

    assert "go (the build queue is not enforced yet)" in capsys.readouterr().out
    assert queue.disk_reads == 0


def test_no_floor_means_the_disk_is_never_read(queue: Queue, capsys: pytest.CaptureFixture[str]) -> None:
    queue.free_gib = 1
    queue.run("a", "claim", "1")

    assert capsys.readouterr().out.startswith("go")
    assert queue.disk_reads == 0


@pytest.mark.parametrize("text", ['"none"', "false"])
def test_a_floor_of_none_or_a_bad_floor_is_handled(queue: Queue, capsys: pytest.CaptureFixture[str], text: str) -> None:
    floor(queue, text)
    queue.free_gib = 1
    code = queue.run("a", "claim", "1")

    if text == "false":
        assert code != 0
    else:
        assert code == 0 and capsys.readouterr().out.startswith("go")


def test_an_unreadable_volume_means_no_cap(queue: Queue, capsys: pytest.CaptureFixture[str]) -> None:
    floor(queue)
    queue.free_gib = None
    queue.run("a", "claim", "1")

    assert capsys.readouterr().out.startswith("go")


def test_the_answer_names_the_heat_and_the_disk_when_both_hold(queue: Queue, capsys: pytest.CaptureFixture[str]) -> None:
    floor(queue)
    queue.free_gib = 14
    queue.heat = 2
    queue.run("a", "claim", "1")

    out = capsys.readouterr().out
    assert "the Mac is hot: thermal pressure heavy, and the disk is low: 14 GiB free" in out
    assert "mail wakes you when the Mac cools, the disk has space and your slot is free" in out


def test_the_heat_alone_gets_the_heat_answer_when_the_disk_has_space(queue: Queue, capsys: pytest.CaptureFixture[str]) -> None:
    floor(queue)
    queue.heat = 2
    queue.run("a", "claim", "1")

    assert "waiting (the Mac is hot: thermal pressure heavy); end your turn" in capsys.readouterr().out


def test_a_moderate_heat_with_a_low_disk_names_the_disk_only_for_a_claim_the_heat_lets_in(queue: Queue, capsys: pytest.CaptureFixture[str]) -> None:
    floor(queue)
    queue.heat = 1
    queue.free_gib = 14
    queue.run("a", "claim", "1")

    assert "waiting (the disk is low" in capsys.readouterr().out


@pytest.mark.parametrize(("free", "shown"), [(14, "(heat: nominal; disk: 14 GiB free, floor 20, 0)"), (30, "(heat: nominal; disk: 30 GiB free, floor 20)"), (None, "(heat: nominal; disk: no reading, floor 20)")])
def test_show_prints_the_disk_beside_the_heat(queue: Queue, capsys: pytest.CaptureFixture[str], free: float | None, shown: str) -> None:
    floor(queue)
    queue.free_gib = free
    queue.run("a", "show")

    assert shown in capsys.readouterr().out


def test_show_prints_no_disk_without_a_floor(queue: Queue, capsys: pytest.CaptureFixture[str]) -> None:
    queue.run("a", "show")

    assert "limit 2 (heat: nominal)," in capsys.readouterr().out


def test_a_floor_in_heavy_of_queues_toml_is_read(queue: Queue, capsys: pytest.CaptureFixture[str]) -> None:
    write_queues(queue, "[heavy]\nlimit = 2\nenforce = true\nmin-free-gib = 20\n")
    queue.free_gib = 14
    queue.run("a", "claim", "1")

    assert capsys.readouterr().out.startswith("waiting (the disk is low")


def test_set_min_free_gib_sets_changes_and_clears_the_floor(queue: Queue) -> None:
    queue.limits("limit = 2\n", enforce=True)

    assert queue.run("a", "set", "--key", "min-free-gib", "--value", "25") == 0
    assert tomllib.loads(controls_file(queue).read_text(encoding="utf-8")) == {"limit": 2, "enforce": True, "cooling": True, "sent-back-grace": 300, "min-free-gib": 25}
    assert queue.run("a", "set", "--key", "min-free-gib", "--value", "22.5") == 0
    assert tomllib.loads(controls_file(queue).read_text(encoding="utf-8"))["min-free-gib"] == 22.5
    assert queue.run("a", "set", "--key", "min-free-gib", "--value", "none") == 0
    assert "min-free-gib" not in tomllib.loads(controls_file(queue).read_text(encoding="utf-8"))
    log = (queue.macro / ".macrospace" / "queues" / "builds.log").read_text(encoding="utf-8")
    assert "misk/a set min-free-gib to 25" in log and "misk/a set min-free-gib to none" in log


@pytest.mark.parametrize("value", ["lots", "-1", "1e3", "", "1.2.3"])
def test_set_min_free_gib_refuses_a_bad_value(queue: Queue, value: str) -> None:
    queue.limits("limit = 2\nmin-free-gib = 10\n", enforce=True)

    assert queue.run("a", "set", "--key", "min-free-gib", "--value", value) == 1
    assert tomllib.loads(controls_file(queue).read_text(encoding="utf-8"))["min-free-gib"] == 10


def test_set_keeps_the_floor(queue: Queue) -> None:
    floor(queue, "12.5")
    queue.run("a", "set", "--key", "limit", "--value", "3")

    assert tomllib.loads(controls_file(queue).read_text(encoding="utf-8")) == {"limit": 3, "enforce": True, "cooling": True, "sent-back-grace": 300, "min-free-gib": 12.5}


def test_the_disk_turning_low_and_recovering_is_logged_once_each(queue: Queue) -> None:
    floor(queue)
    queue.run("z", "tick")
    queue.free_gib = 5
    queue.run("z", "tick")
    queue.run("z", "tick")
    queue.free_gib = 30
    queue.run("z", "tick")
    queue.run("z", "tick")

    disk = [each for each in queue.events() if each["event"] == "disk"]
    assert [each["low"] for each in disk] == [True, False]
    assert disk[0]["free_gib"] == 5 and disk[0]["floor_gib"] == 20


def test_a_hot_answer_from_the_disk_is_recorded_with_its_cause(queue: Queue) -> None:
    floor(queue)
    queue.free_gib = 5
    queue.run("a", "claim", "1")
    queue.heat = 2
    queue.run("b", "claim", "2")

    lines = [each for each in queue.log_lines() if " hot " in each]
    assert lines[0].endswith("why=disk") and lines[1].endswith("why=heat,disk")


def coord_mail(queue: Queue) -> list[str]:
    return [body for address, body in queue.mail if address == "arch/coord-code"]


def drop_package(queue: Queue, who: str) -> None:
    shutil.rmtree(queue.macro / "fx-misk" / f"{who}.pkg")
    queue.packages = False


def test_the_yield_mail_says_to_finish_the_current_run(queue: Queue) -> None:
    queue.run("a", "claim", "1", "--size", "2")
    queue.run("b", "claim", "2", "--priority", "immediate")
    queue.age("b", "time", 130)
    queue.run("z", "tick")

    body = dict(queue.mail)["misk/a"]
    assert "Finish your current run" in body and "safe point" not in body


def test_a_tick_drops_a_hand_claim_whose_agent_is_gone(queue: Queue) -> None:
    queue.run("a", "claim", "1")
    drop_package(queue, "a")
    queue.run("z", "tick")

    assert queue.holders() == []
    assert [each["why"] for each in queue.events() if each["event"] == "lapse"] == ["agent-gone"]
    assert any("drop" in each and "why=agent-gone" in each for each in queue.log_lines())


@pytest.mark.parametrize("folder, name", [("worktrees", "a"), ("worktrees/agents", "a"), ("agents", "a"), ("", "renamed")])
def test_a_claim_whose_package_is_in_worktrees_agents_or_renamed_stays(queue: Queue, folder: str, name: str) -> None:
    queue.run("a", "claim", "1")
    drop_package(queue, "a")
    queue.package(queue.macro / "fx-misk", name, folder, queue.stamp("a"))
    queue.run("z", "tick")

    assert queue.holders() == ["a"]


def test_a_claim_whose_only_package_has_another_stamp_drops(queue: Queue) -> None:
    queue.run("a", "claim", "1")
    drop_package(queue, "a")
    queue.package(queue.macro / "fx-misk", "a", stamp="2026-01-01-000000+0000")
    queue.run("z", "tick")

    assert queue.holders() == []


def test_a_waiting_claim_whose_agent_is_gone_drops_and_is_never_granted(queue: Queue) -> None:
    queue.run("a", "claim", "1", "--size", "2")
    queue.run("b", "claim", "2", "--size", "2")
    drop_package(queue, "b")
    queue.run("z", "tick")

    assert queue.holders() == ["a"]
    assert [each["agent"].endswith("-a") for each in queue.claims()] == [True]


def test_a_claim_with_a_live_pid_stays_without_a_package(queue: Queue) -> None:
    queue.run("a", "claim", "1", "--pid", str(os.getpid()))
    drop_package(queue, "a")
    queue.run("z", "tick")

    assert queue.holders() == ["a"]


@pytest.mark.parametrize("text", ["{", "[]"])
def test_a_claim_stays_when_a_package_file_cannot_be_read(queue: Queue, text: str) -> None:
    queue.run("a", "claim", "1")
    drop_package(queue, "a")
    (queue.package(queue.macro / "fx-misk", "other") / "agent.json").write_text(text, encoding="utf-8")
    queue.run("z", "tick")

    assert queue.holders() == ["a"]


def test_a_claim_is_never_gone_for_no_microspace_or_a_name_with_no_stamp(queue: Queue) -> None:
    module = runpy.run_path(str(SCRIPTS_DIR / "build-queue.py"), run_name="build_queue_module")
    make   = lambda agent: module["Claim"](agent, "misk/a", "1", "fx-misk", 1, "medium", 0, "held", 0, 30)

    assert module["_agent_gone"](make(f"{STAMP}-a"), queue.macro) is True
    assert module["_agent_gone"](make("a"), queue.macro) is False
    assert module["_agent_gone"](make(f"{STAMP}-a"), queue.macro / "nowhere") is False


def jam(queue: Queue, waited: float = 400, held_for: float = 400) -> None:
    queue.run("a", "claim", "1", "--size", "2")
    queue.run("b", "claim", "2", "--priority", "immediate")
    queue.age("b", "time", waited)
    queue.age("a", "granted_at", held_for)


def test_a_jam_is_mailed_at_5_minutes_and_again_at_15(queue: Queue, capsys: pytest.CaptureFixture[str]) -> None:
    jam(queue, waited=299)
    queue.run("z", "tick")
    assert coord_mail(queue) == []

    queue.age("b", "time", 2)
    queue.run("z", "tick")
    body = coord_mail(queue)[0]
    assert "subject: the build queue is jammed" in body
    assert "misk/b (item 2, size 1)" in body and "misk/a (item 1), size 2, a hand claim, held" in body
    assert "The limit in force is 2, with 0 free." in body
    assert "told arch/coord-code the build queue is jammed" in capsys.readouterr().out

    queue.age("b", "time", 60)
    queue.run("z", "tick")
    assert len(coord_mail(queue)) == 1

    path = queue.macro / ".macrospace" / "queues" / "builds.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    data["jam_mailed"] -= 600
    path.write_text(json.dumps(data), encoding="utf-8")
    queue.run("z", "tick")
    assert len(coord_mail(queue)) == 2


def test_no_jam_is_mailed_while_a_slot_was_just_granted(queue: Queue) -> None:
    jam(queue, held_for=60)
    queue.run("z", "tick")

    assert coord_mail(queue) == []


def test_no_jam_is_mailed_while_only_scripts_hold_slots(queue: Queue) -> None:
    queue.run("c", "claim", "3", "--size", "2", "--pid", str(os.getpid()))
    queue.run("d", "claim", "4", "--priority", "immediate")
    queue.age("c", "granted_at", 400)
    queue.age("d", "time", 400)
    queue.run("z", "tick")

    assert queue.holders() == ["c"]
    assert coord_mail(queue) == []


def test_the_jam_flag_is_cleared_when_the_queue_moves_again(queue: Queue) -> None:
    jam(queue)
    queue.run("z", "tick")
    queue.run("a", "free")
    queue.run("z", "tick")

    path = queue.macro / ".macrospace" / "queues" / "builds.json"
    assert json.loads(path.read_text(encoding="utf-8"))["jam_mailed"] == 0


def test_a_claim_held_back_by_heat_is_no_jam(queue: Queue) -> None:
    queue.run("a", "claim", "1")
    queue.heat = 2
    queue.run("b", "claim", "2", "--priority", "immediate")
    queue.age("b", "time", 400)
    queue.age("a", "granted_at", 400)
    queue.run("z", "tick")

    assert coord_mail(queue) == []


def test_the_replay_of_the_16_03_jam_clears_at_the_next_tick(queue: Queue) -> None:
    queue.run("e2", "claim", "9")

    for who, item, size in (("h", "8", "2"), ("p", "7", "2"), ("t1", "6", "1"), ("t2", "5", "1"), ("t3", "4", "1")):
        queue.run(who, "claim", item, "--size", size, "--priority", "immediate")
        queue.age(who, "time", 400)

    queue.age("e2", "granted_at", 3120)
    drop_package(queue, "e2")
    queue.run("z", "tick")

    assert queue.holders() == ["h"]
    assert [address for address, _ in queue.mail].count("misk/h") == 1
    assert coord_mail(queue) == []


def test_the_replay_with_the_package_present_mails_the_jam(queue: Queue) -> None:
    queue.run("e2", "claim", "9")
    queue.run("h", "claim", "8", "--size", "2", "--priority", "immediate")
    queue.run("t1", "claim", "6", "--priority", "immediate")
    queue.age("h", "time", 400)
    queue.age("t1", "time", 400)
    queue.age("e2", "granted_at", 3120)
    queue.age("e2", "since", 3120)
    queue.age("e2", "took", 3120)
    queue.run("z", "tick")

    assert queue.holders() == ["e2"]
    assert "misk/e2 (item 9), size 1, a hand claim, held 52m" in coord_mail(queue)[0]


@pytest.mark.parametrize("tag", ["analyse-todo", "code-todo", "code-doing", "code-done", "review-code-doing", "review-test-doing", "publish-doing", "install-todo", "switch-over-doing", "review-arch-doing"])
def test_a_claim_for_an_item_outside_the_build_stages_is_refused_naming_the_stage(queue: Queue, capsys: pytest.CaptureFixture[str], tag: str) -> None:
    queue.item("2", f"enh, misk, {tag}")
    queue.run("a", "claim", "none", "--size", "2")
    capsys.readouterr()

    assert queue.run("b", "claim", "2", "--size", "1") == 1

    err = capsys.readouterr().err
    assert f"item 2 is in {tag}: builds and test runs happen only in build-test, test and build-release" in err
    assert "none" not in err
    assert queue.holders() == ["a"] and len(queue.claims()) == 1


def test_a_test_claim_for_an_item_in_the_test_stage_is_granted_unless_it_is_no_build(queue: Queue, capsys: pytest.CaptureFixture[str]) -> None:
    queue.item("2", "enh, misk, test-doing")
    queue.item("3", "enh, misk, no-build, test-doing")
    queue.item("4", "enh, misk, no-build, build-test-doing")

    assert queue.run("a", "claim", "2", "--size", "1") == 0
    capsys.readouterr()
    assert queue.run("b", "claim", "3", "--size", "1") == 1
    assert "item 3 is tagged no-build: nothing to compile: run with no slot" in capsys.readouterr().err
    assert queue.holders() == ["a"]
    assert queue.run("c", "claim", "4", "--size", "1") == 0


def test_the_no_build_tag_here_is_the_one_arch_uses() -> None:
    import sys
    sys.path.insert(0, str(Path(__file__).parent.parent.parent / "release" / "user" / "local-reported-scripts"))
    import _backlog

    assert f'NO_BUILD        = "{_backlog.NO_BUILD}"' in (Path(__file__).parent.parent.parent / "release" / "user" / "safe-scripts" / "build-queue.py").read_text(encoding="utf-8")


@pytest.mark.parametrize("tag", ["review-code-done", "test-todo", "test-doing", "build-test-todo", "build-test-doing", "build-release-doing", "regression-todo", "regression-doing", "bug, needs-human, build-test-doing"])
def test_a_claim_for_an_item_in_a_build_stage_is_granted(queue: Queue, tag: str) -> None:
    queue.item("2", f"enh, misk, {tag}")

    assert queue.run("a", "claim", "2", "--size", "1") == 0
    assert queue.holders() == ["a"]


def test_a_claim_for_none_a_missing_file_or_no_stage_tag_is_granted(queue: Queue) -> None:
    queue.item("3", "enh, misk")

    assert queue.run("a", "claim", "none", "--size", "1") == 0
    assert queue.run("b", "claim", "2", "--size", "1") == 0
    assert queue.run("c", "claim", "3", "--size", "1") == 0


def test_a_parent_is_judged_by_its_furthest_child(queue: Queue) -> None:
    queue.item("2", "enh, misk, code-todo")
    queue.item("3", "enh, misk, code-todo, parent-2")
    queue.item("4", "enh, misk, build-release-todo, parent-2")

    assert queue.run("a", "claim", "2", "--size", "1") == 0


def test_a_parent_in_publish_with_a_child_in_build_test_is_granted(queue: Queue) -> None:
    queue.item("2", "enh, misk, publish-doing")
    queue.item("3", "enh, misk, build-test-doing, parent-2")

    assert queue.run("a", "claim", "2", "--size", "1") == 0


def test_a_parent_with_no_stage_tag_and_no_allowed_child_is_refused(queue: Queue, capsys: pytest.CaptureFixture[str]) -> None:
    queue.item("2", "enh, misk")
    queue.item("3", "enh, misk, review-code-doing, parent-2")

    assert queue.run("a", "claim", "2", "--size", "1") == 1
    assert "item 2 is in review-code-doing" in capsys.readouterr().err


def test_a_parent_whose_children_are_all_in_code_is_refused(queue: Queue, capsys: pytest.CaptureFixture[str]) -> None:
    queue.item("2", "enh, misk, code-todo")
    queue.item("3", "enh, misk, code-doing, parent-2")
    queue.item("4", "enh, misk, code-todo, parent-2")
    (queue.macro / "fx-agents-arch" / "docs" / "product-backlog" / "202612065-binary.md").write_bytes(b"\xff\xfe tags: [parent-2]")

    assert queue.run("a", "claim", "2", "--size", "1") == 1
    assert "item 2 is in code-todo" in capsys.readouterr().err


def test_a_batch_with_one_item_in_code_is_refused(queue: Queue, capsys: pytest.CaptureFixture[str]) -> None:
    queue.item("3", "enh, misk, code-doing")
    queue.item("4", "enh, misk, review-test-todo")

    assert queue.run("a", "claim", "4", "--size", "1", "--also", "3") == 1
    assert "item 4 is in review-test-todo" in capsys.readouterr().err


def test_a_held_claim_whose_item_goes_back_to_code_is_refused_on_renewal_and_stays_held(queue: Queue, capsys: pytest.CaptureFixture[str]) -> None:
    queue.item("2", "enh, misk, review-code-done")
    queue.run("a", "claim", "2", "--size", "1")
    queue.item("2", "enh, misk, code-todo")

    assert queue.run("a", "claim", "2", "--size", "1") == 1
    assert queue.holders() == ["a"]


def test_a_claim_for_an_item_in_code_is_granted_while_not_enforced(queue: Queue) -> None:
    queue.limits("limit = 2\n", enforce=False)
    queue.item("2", "enh, misk, code-doing")

    assert queue.run("a", "claim", "2", "--size", "1") == 0
    assert queue.holders() == ["a"]


def test_a_parent_claimed_by_its_full_stamp_is_judged_by_its_children(queue: Queue, capsys: pytest.CaptureFixture[str]) -> None:
    queue.item("123456", "enh, misk, code-todo")
    queue.item("123457", "enh, misk, code-todo, parent-123456")
    queue.item("123458", "enh, misk, build-release-todo, parent-123456")

    assert queue.run("a", "claim", "20261206123456", "--size", "1") == 0

    queue.run("a", "free")
    queue.item("123458", "enh, misk, code-doing, parent-123456")

    assert queue.run("a", "claim", "20261206123456", "--size", "1") == 1
    assert "is in code-todo" in capsys.readouterr().err


def test_a_refusal_is_logged_with_the_agent_the_items_and_the_stage(queue: Queue) -> None:
    queue.item("2", "enh, misk, review-code-doing")
    queue.item("3", "enh, misk, review-test-todo")

    assert queue.run("a", "claim", "3", "--size", "1", "--also", "2") == 1

    lines = [each for each in queue.log_lines() if " refused " in each]
    assert len(lines) == 1
    assert lines[0].endswith("-a items 3,2: item 3 is in review-test-todo")


def test_the_names_the_arch_rules_test_reads_stay_importable_and_agree_with_the_rules_text() -> None:
    # the patterns are the misk patterns of the rows in fx-agents-arch tests/test_build_queue_rules.py, which wins if they differ
    names = runpy.run_path(str(SCRIPTS_DIR / "build-queue.py"))
    rules = names["RULES"]

    assert names["BACKFILL_SECONDS"] % 60 == 0
    assert names["YIELD_SECONDS"] % 60 == 0
    assert int(re.search(r"first (\d+) minutes after a heavy", rules).group(1)) == names["BACKFILL_SECONDS"] // 60
    assert int(re.search(r"immediate claim that has waited (\d+) minutes", rules).group(1)) == names["YIELD_SECONDS"] // 60
    assert int(re.search(r"lapses after (?:a fixed )?(\d+)(?: awake)? minutes", rules).group(1)) == names["LAPSE_MINUTES"]


def _held_claim(space: dict, ago: float) -> tuple[object, float]:
    now = 1_000_000.0
    return space["Claim"]("a", "misk/a", "1", "misk", 1, "medium", now - ago, "held", now - ago, 60), now


def _space() -> dict:
    copy = runpy.run_path(str(SCRIPTS_DIR / "build-queue.py"), run_name="not_main")
    return copy["Claim"].is_gone.__globals__  # run_path returns a copy; the methods look names up in the original


def test_a_held_claim_across_a_sleep_under_60_awake_minutes_stays_held() -> None:
    space = _space()
    space["asleep"] = lambda start, end, now=None, folder=None: 3 * 3600.0
    claim, now = _held_claim(space, 4 * 3600)
    assert not claim.is_gone(now)


def test_a_held_claim_past_60_awake_minutes_lapses() -> None:
    space = _space()
    space["asleep"] = lambda start, end, now=None, folder=None: 3600.0
    claim, now = _held_claim(space, 3 * 3600)
    assert claim.is_gone(now)


def test_with_no_sleep_found_a_claim_lapses_at_60_wall_clock_minutes() -> None:
    space = _space()
    claim, now = _held_claim(space, 3601)
    assert claim.is_gone(now)
    claim, now = _held_claim(space, 3000)
    assert not claim.is_gone(now)


def test_a_claim_under_an_hour_old_never_reads_the_sleep() -> None:
    space = _space()

    def boom(*args: object, **more: object) -> float:
        raise AssertionError("read the heat log")

    space["asleep"] = boom
    claim, now = _held_claim(space, 3000)
    assert not claim.is_gone(now)


def test_a_sweep_keeps_a_claim_held_across_a_sleep_that_leaves_under_60_awake_minutes(queue: Queue) -> None:
    queue.run("a", "claim", "1")
    age(queue, "a", 210 * 60)
    beat(queue, 215, 214, 33, 29, 25, 21, 17, 13, 9, 5, 1)

    queue.run("x", "show")

    assert len(queue.claims()) == 1


def test_a_sweep_lapses_a_claim_past_60_awake_minutes_across_a_sleep(queue: Queue) -> None:
    queue.run("a", "claim", "1")
    age(queue, "a", 210 * 60)
    beat(queue, 215, 214, *range(154, 0, -4))

    queue.run("x", "show")

    assert queue.claims() == []


def test_a_sweep_keeps_a_claim_made_in_the_gap_just_before_the_wake_line(queue: Queue) -> None:
    queue.run("a", "claim", "1")
    age(queue, "a", 70 * 60)
    beat(queue, 75, 15, 11, 7, 3)

    queue.run("x", "show")

    assert len(queue.claims()) == 1
def put_stop(queue: Queue, who: str, by: str | None = None, state: str = "stopped", at: str = "2020-01-01 00:00:00+00:00", repo: str = "fx-misk") -> None:
    stamp = queue.stamp(who)
    mark  = {"microspace": repo, "stamp": stamp, "stop": {"state": state, "by": by or f"misk/{stamp}", "at": at}}
    path  = queue.macro / ".macrospace" / "harness.local.json"
    marks = json.loads(path.read_text(encoding="utf-8"))["stops"] if path.is_file() else []
    path.write_text(json.dumps({"stops": [*marks, mark]}), encoding="utf-8")


def dropped_by_stop(queue: Queue) -> list[str]:
    return [each["agent"][-1] for each in queue.events() if each["event"] == "lapse" and each.get("why") == "stopped"]


def test_a_tick_drops_a_self_stopped_agents_waiting_claim_and_mails_it(queue: Queue) -> None:
    queue.run("a", "claim", "1", "--size", "2")
    queue.run("b", "claim", "2", "--size", "2")
    put_stop(queue, "b")
    queue.run("z", "tick")

    assert queue.holders() == ["a"]
    assert [each["agent"][-1] for each in queue.claims()] == ["a"]
    assert dropped_by_stop(queue) == ["b"]
    assert any("drop" in each and "why=stopped" in each for each in queue.log_lines())
    assert [address for address, body in queue.mail if "was dropped" in body] == ["misk/b"]


def test_a_slot_granted_after_the_self_stop_is_dropped_and_goes_on(queue: Queue) -> None:
    queue.run("a", "claim", "1", "--size", "2")
    queue.run("b", "claim", "2", "--size", "2")
    queue.run("c", "claim", "3", "--size", "2")
    queue.run("a", "free")
    put_stop(queue, "b")
    queue.run("z", "tick")

    assert queue.holders() == ["c"]
    assert dropped_by_stop(queue) == ["b"]
    assert [address for address, body in queue.mail if "was dropped" in body] == ["misk/b"]


def test_a_slot_taken_by_claiming_again_stays_after_the_self_stop(queue: Queue) -> None:
    queue.run("a", "claim", "1", "--size", "2")
    queue.run("b", "claim", "2", "--size", "2")
    queue.run("a", "free")
    queue.run("b", "claim", "2", "--size", "2")
    put_stop(queue, "b")
    queue.run("z", "tick")

    assert queue.holders() == ["b"]
    assert dropped_by_stop(queue) == []


def test_a_refused_call_still_mails_the_agent_whose_claim_it_dropped(queue: Queue) -> None:
    queue.run("a", "claim", "1", "--size", "2")
    queue.run("b", "claim", "2", "--size", "2")
    put_stop(queue, "b")
    queue.item("3", "enh, misk, review-code-doing")

    assert queue.run("c", "claim", "3") == 1
    assert [address for address, body in queue.mail if "was dropped" in body] == ["misk/b"]


def test_a_slot_granted_before_the_self_stop_stays(queue: Queue) -> None:
    queue.run("a", "claim", "1", "--size", "2")
    queue.run("b", "claim", "2", "--size", "2")
    queue.run("a", "free")
    put_stop(queue, "b", at="2999-01-01 00:00:00+00:00")
    queue.run("z", "tick")

    assert queue.holders() == ["b"]


def test_a_started_build_is_never_cut_off_by_a_stop(queue: Queue) -> None:
    queue.run("a", "claim", "1")
    queue.run("b", "claim", "2", "--pid", str(os.getpid()))
    put_stop(queue, "a")
    put_stop(queue, "b")
    queue.run("z", "tick")

    assert queue.holders() == ["a", "b"]
    assert dropped_by_stop(queue) == []


@pytest.mark.parametrize("by, state", [("felix", "stopped"), ("misk/2026-01-01-000000+0000", "stopped"), (None, "pending")])
def test_a_stop_by_another_or_a_pending_stop_keeps_the_claim(queue: Queue, by: str | None, state: str) -> None:
    queue.run("a", "claim", "1", "--size", "2")
    queue.run("b", "claim", "2", "--size", "2")
    put_stop(queue, "b", by=by, state=state)
    queue.run("z", "tick")

    assert [each["agent"][-1] for each in queue.claims()] == ["a", "b"]


def test_a_stop_of_another_agent_or_microspace_keeps_the_claim(queue: Queue) -> None:
    queue.run("a", "claim", "1", "--size", "2")
    queue.run("b", "claim", "2", "--size", "2")
    put_stop(queue, "c")
    put_stop(queue, "b", repo="fx-other")
    queue.run("z", "tick")

    assert [each["agent"][-1] for each in queue.claims()] == ["a", "b"]


@pytest.mark.parametrize("text", [None, "{", "[]", '{"stops": 3}', '{"stops": [{"microspace": "fx-misk"}]}', '{"stops": [{"microspace": "fx-misk", "stamp": "2026-12-06-000510+0800", "stop": {}}]}'])
def test_an_unknown_stop_file_drops_nothing(queue: Queue, text: str | None) -> None:
    queue.run("a", "claim", "1", "--size", "2")
    queue.run("b", "claim", "2", "--size", "2")

    if text is not None:
        (queue.macro / ".macrospace" / "harness.local.json").write_text(text, encoding="utf-8")

    queue.run("z", "tick")

    assert [each["agent"][-1] for each in queue.claims()] == ["a", "b"]


def test_an_unreadable_stop_time_keeps_a_granted_claim(queue: Queue) -> None:
    queue.run("a", "claim", "1", "--size", "2")
    queue.run("b", "claim", "2", "--size", "2")
    queue.run("a", "free")
    put_stop(queue, "b", at="not a time")
    queue.run("z", "tick")

    assert queue.holders() == ["b"]


def test_a_failed_drop_mail_is_reported_and_the_claim_still_drops(queue: Queue, capsys: pytest.CaptureFixture[str]) -> None:
    queue.run("a", "claim", "1", "--size", "2")
    queue.run("b", "claim", "2", "--size", "2")
    put_stop(queue, "b")
    queue.mail_result = 1
    capsys.readouterr()
    queue.run("z", "tick")

    assert "ERROR: could not mail misk/b" in capsys.readouterr().err
    assert [each["agent"][-1] for each in queue.claims()] == ["a"]


def test_a_top_release_claim_is_granted_before_an_older_immediate_test_claim(queue: Queue) -> None:
    queue.item("2", "enh, misk, build-release-todo")
    queue.run("a", "claim", "1", "--size", "2")
    queue.run("test", "claim", "3", "--priority", "immediate", "--size", "2")
    queue.run("rel",  "claim", "2", "--priority", "top", "--size", "2")
    queue.run("a", "free")

    assert states(queue) == {"test": "waiting", "rel": "held"}


def test_inside_the_release_band_priority_then_stage_then_age_order_the_claims(queue: Queue) -> None:
    queue.item("2", "enh, misk, build-release-todo")
    queue.item("3", "enh, misk, build-release-done")
    queue.item("4", "enh, misk, build-release-doing")
    queue.run("a", "claim", "1", "--size", "2")
    queue.run("low",  "claim", "2", "--priority", "low", "--size", "2")
    queue.run("far",  "claim", "3", "--priority", "top", "--size", "2")
    queue.run("near", "claim", "4", "--priority", "top", "--size", "2")
    queue.run("a", "free")
    assert states(queue)["far"] == "held"

    queue.run("far", "free")
    assert states(queue)["near"] == "held"

    queue.run("near", "free")
    assert states(queue)["low"] == "held"


def test_a_heavy_release_claim_is_not_passed_by_a_light_test_claim_but_a_heavy_test_claim_is(queue: Queue) -> None:
    queue.item("2", "enh, misk, build-release-todo")
    queue.run("a", "claim", "1")
    queue.run("rel", "claim", "2", "--size", "2", "--priority", "high")
    queue.run("light", "claim", "3", "--priority", "low")

    assert states(queue) == {"a": "held", "rel": "waiting", "light": "waiting"}

    queue.run("rel", "free")
    queue.run("light", "free")
    queue.run("test", "claim", "4", "--size", "2", "--priority", "high")
    queue.run("light2", "claim", "5", "--priority", "low")

    assert states(queue)["light2"] == "held"


def test_a_test_claim_that_waited_two_minutes_never_asks_a_held_release_build_to_yield(queue: Queue) -> None:
    queue.item("1", "enh, misk, build-release-doing")
    queue.item("2", "enh, misk, build-release-doing")
    queue.run("a", "claim", "1", "--priority", "top")
    queue.run("b", "claim", "2", "--priority", "low")
    queue.run("c", "claim", "3", "--priority", "immediate")
    queue.age("c", "time", 180)
    queue.mail.clear()

    queue.run("d", "show")

    assert queue.mail == [] and all(each["yield_for"] is None for each in queue.claims())


def test_a_test_claim_still_asks_a_held_test_build_to_yield_beside_a_release_holder(queue: Queue) -> None:
    queue.item("1", "enh, misk, build-release-doing")
    queue.run("a", "claim", "1", "--priority", "low")
    queue.run("b", "claim", "2", "--priority", "low")
    queue.run("c", "claim", "3", "--priority", "immediate")
    queue.age("c", "time", 180)
    queue.mail.clear()

    queue.run("d", "show")

    assert [address for address, _ in queue.mail] == ["misk/b"]


def test_an_immediate_test_claim_asks_nobody_while_a_release_claim_waits_ahead_of_it(queue: Queue) -> None:
    queue.item("2", "enh, misk, build-release-todo")
    queue.run("a", "claim", "1", "--priority", "high")
    queue.run("b", "claim", "4", "--priority", "low")
    queue.run("rel", "claim", "2", "--priority", "top")
    queue.run("c", "claim", "3", "--priority", "immediate")
    queue.age("c", "time", 180)
    queue.mail.clear()

    queue.run("d", "show")

    assert queue.mail == []


def test_an_immediate_release_claim_asks_a_held_top_release_build_to_yield(queue: Queue) -> None:
    queue.item("1", "enh, misk, build-release-doing")
    queue.item("2", "enh, misk, build-release-doing")
    queue.item("3", "enh, misk, build-release-doing")
    queue.run("a", "claim", "1", "--priority", "immediate")
    queue.run("b", "claim", "2", "--priority", "top")
    queue.run("c", "claim", "3", "--priority", "immediate")
    queue.age("c", "time", 180)
    queue.mail.clear()

    queue.run("d", "show")

    assert [address for address, _ in queue.mail] == ["misk/b"]


def test_a_claim_changes_band_when_its_item_moves_to_build_release(queue: Queue) -> None:
    queue.item("2", "enh, misk, build-test-done")
    queue.run("a", "claim", "1", "--size", "2")
    queue.run("rel",  "claim", "2", "--priority", "low", "--size", "2")
    queue.run("test", "claim", "3", "--priority", "top", "--size", "2")
    queue.item("2", "enh, misk, build-release-todo")
    queue.run("a", "free")

    assert states(queue)["rel"] == "held"


def test_a_claim_for_none_stays_in_the_test_band(queue: Queue) -> None:
    queue.item("2", "enh, misk, build-release-todo")
    queue.run("a", "claim", "1", "--size", "2")
    queue.run("none", "claim", "none", "--priority", "immediate", "--size", "2")
    queue.run("rel", "claim", "2", "--priority", "low", "--size", "2")
    queue.run("a", "free")

    assert states(queue)["rel"] == "held"


def test_a_hand_claims_go_names_the_priority_prefix_on_stderr_only(queue: Queue, capsys: pytest.CaptureFixture[str]) -> None:
    queue.run("a", "claim", "1")

    shown = capsys.readouterr()

    assert shown.out == "go\n"
    assert "start your build as: /usr/sbin/taskpolicy -c utility CMD" in shown.err


def test_a_waiting_answer_names_no_prefix(queue: Queue, capsys: pytest.CaptureFixture[str]) -> None:
    queue.run("a", "claim", "1", "--size", "2")
    queue.run("b", "claim", "2")
    capsys.readouterr()

    queue.run("c", "claim", "3", "--size", "2")

    assert "taskpolicy" not in capsys.readouterr().err


def test_the_grant_mail_names_the_priority_prefix(queue: Queue) -> None:
    queue.run("a", "claim", "1", "--size", "2")
    queue.run("b", "claim", "2", code="isos")
    queue.run("a", "free")

    assert "/usr/sbin/taskpolicy -c utility CMD" in queue.mail[0][1]



def iso(seconds: float) -> str:
    return datetime.fromtimestamp(seconds).astimezone().isoformat(timespec="seconds")


def mark(queue: Queue, item: str, ago: float, target: str = "code-todo") -> None:
    """
    034639: the queue tool's send-back mark for the item, `ago` seconds old
    """
    folder = queue.macro / "fx-agents-arch" / "docs" / "queues" / "sent-back"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / item).write_text(f"{iso(time.time() - ago)} {target}\n", encoding="utf-8")


def sent_back(queue: Queue, capsys: pytest.CaptureFixture[str], who: str, *args: str) -> tuple[int, str, str]:
    capsys.readouterr()
    code = queue.run(who, "sent-back", *args)
    out, err = capsys.readouterr()
    return code, out.splitlines()[0] if out else "", err


def test_sent_back_takes_the_item_from_a_bli_name_never_a_stamp_and_a_lead_gets_no_034639(queue: Queue, capsys: pytest.CaptureFixture[str]) -> None:
    mark(queue, "032439", 60)
    mark(queue, "000538", 60)
    hour_ago = iso(time.time() - 3600)

    assert sent_back(queue, capsys, "bli-032439-x", "--since", hour_ago)[:2] == (0, "yes")
    assert sent_back(queue, capsys, "a", "--since", hour_ago)[:2] == (0, "no")  # a's stamp is 2026-12-06-000538+0800
    assert sent_back(queue, capsys, "wow-lead", "--since", hour_ago)[:2] == (0, "no")
    assert sent_back(queue, capsys, "wow-lead", "032439", "--since", hour_ago)[:2] == (0, "yes")


def test_sent_back_is_yes_only_for_a_mark_newer_than_since_034639(queue: Queue, capsys: pytest.CaptureFixture[str]) -> None:
    mark(queue, "032439", 600)

    assert sent_back(queue, capsys, "bli-032439-x", "--since", iso(time.time() - 60))[:2] == (0, "no")
    assert sent_back(queue, capsys, "bli-032439-x", "--since", iso(time.time() - 3600))[:2] == (0, "yes")
    assert sent_back(queue, capsys, "bli-032439-x", "--since", time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(time.time() - 3600)))[:2] == (0, "yes")
    assert sent_back(queue, capsys, "bli-032440-x", "--since", iso(time.time() - 3600))[:2] == (0, "no")


def test_sent_back_is_no_while_another_item_of_the_claim_was_not_sent_back_034639(queue: Queue, capsys: pytest.CaptureFixture[str]) -> None:
    queue.item("032439", "build-test-todo")
    queue.item("032440", "build-test-todo")
    queue.run("bli-032439-x", "claim", "032439", "--also", "032440")
    mark(queue, "032439", 10)
    hour_ago = iso(time.time() - 3600)

    assert sent_back(queue, capsys, "bli-032439-x", "--since", hour_ago)[:2] == (0, "no")
    mark(queue, "032440", 10)
    assert sent_back(queue, capsys, "bli-032439-x", "--since", hour_ago)[:2] == (0, "yes")


@pytest.mark.parametrize("since", ["yesterday", "2026-12-30T15:00:00", ""])
def test_sent_back_refuses_a_bad_time_034639(queue: Queue, capsys: pytest.CaptureFixture[str], since: str) -> None:
    code, out, err = sent_back(queue, capsys, "bli-032439-x", *(["--since", since] if since else []))

    assert code == 1 and out == "" and "ERROR: sent-back needs --since" in err


def test_sent_back_refuses_an_unreadable_mark_and_reads_no_folder_as_no_marks_034639(queue: Queue, capsys: pytest.CaptureFixture[str]) -> None:
    hour_ago = iso(time.time() - 3600)
    assert sent_back(queue, capsys, "bli-032439-x", "--since", hour_ago)[:2] == (0, "no")

    folder = queue.macro / "fx-agents-arch" / "docs" / "queues" / "sent-back"
    folder.mkdir(parents=True)
    (folder / "032439").write_text("not a time\n", encoding="utf-8")
    code, _, err = sent_back(queue, capsys, "bli-032439-x", "--since", hour_ago)
    assert code == 1 and "ERROR: the send-back mark" in err and "not a time" not in err

    (folder / "032439").unlink()
    (folder / "032439").symlink_to(folder / "elsewhere")
    code, _, err = sent_back(queue, capsys, "bli-032439-x", "--since", hour_ago)
    assert code == 1 and "ERROR: cannot read the send-back mark" in err

    (folder / "032439").unlink()
    (folder / "032439").mkdir()
    code, _, err = sent_back(queue, capsys, "bli-032439-x", "--since", hour_ago)
    assert code == 1 and "is not a regular file" in err


def sent_back_lapses(queue: Queue) -> list[str]:
    return [each["item"] for each in queue.events() if each["event"] == "lapse" and each.get("why") == "sent-back"]


def test_the_sweep_drops_a_sent_back_claim_at_the_grace_and_not_before_034639(queue: Queue) -> None:
    queue.item("000004", "build-test-todo")
    queue.run("b", "claim", "000004")
    queue.age("b", "time", 1000)
    mark(queue, "000004", 200)
    queue.run("c", "show")
    assert queue.holders() == ["b"] and sent_back_lapses(queue) == []

    mark(queue, "000004", 300)
    queue.run("c", "show")
    assert queue.holders() == [] and sent_back_lapses(queue) == ["000004"]


def test_the_sweep_keeps_a_claim_made_after_the_mark_and_one_with_an_unmarked_item_034639(queue: Queue) -> None:
    for item in ("000004", "000005", "000006"):
        queue.item(item, "build-test-todo")
    mark(queue, "000004", 400)
    queue.run("b", "claim", "000004")
    queue.run("d", "claim", "000005", "--also", "000006")
    queue.age("d", "time", 1000)
    mark(queue, "000005", 400)
    queue.run("c", "show")

    assert sorted(queue.holders()) == ["b", "d"] and sent_back_lapses(queue) == []


def test_the_sweep_drops_a_hand_claim_of_an_item_with_no_pid_and_keeps_item_none_034639(queue: Queue) -> None:
    queue.item("000004", "build-test-todo")
    queue.run("b", "claim", "000004")
    queue.run("d", "claim", "none")
    queue.age("b", "time", 1000)
    queue.age("d", "time", 1000)
    mark(queue, "000004", 400)
    mark(queue, "none", 400)
    queue.run("c", "show")

    assert queue.holders() == ["d"]


def test_the_sweep_keeps_a_claim_whose_mark_cannot_be_read_034639(queue: Queue) -> None:
    queue.item("000004", "build-test-todo")
    queue.run("b", "claim", "000004")
    queue.age("b", "time", 1000)
    folder = queue.macro / "fx-agents-arch" / "docs" / "queues" / "sent-back"
    folder.mkdir(parents=True)
    (folder / "000004").write_text("garbage\n", encoding="utf-8")
    queue.run("c", "show")

    assert queue.holders() == ["b"]


def test_set_limit_keeps_sent_back_grace_034639(queue: Queue) -> None:
    queue.limits("[builds]\nlimit = 2\nsent-back-grace = 120\n")
    assert queue.run("a", "set", "--key", "limit", "--value", "3") == 0

    text = (queue.macro / ".macrospace" / "queues" / "build-queue.toml").read_text(encoding="utf-8")
    assert "limit = 3" in text and "sent-back-grace = 120" in text


@pytest.mark.parametrize("line, said", [("", "no sent-back-grace"), ('sent-back-grace = "300"\n', "bad sent-back-grace '300'"), ("sent-back-grace = -1\n", "bad sent-back-grace -1"), ("sent-back-grace = true\n", "bad sent-back-grace True")])
def test_a_missing_or_bad_sent_back_grace_refuses_naming_it_034639(queue: Queue, capsys: pytest.CaptureFixture[str], line: str, said: str) -> None:
    (queue.macro / ".macrospace" / "queues" / "build-queue.toml").write_text(f"limit = 2\nenforce = true\n{line}", encoding="utf-8")
    capsys.readouterr()

    assert queue.run("a", "show") == 1
    err = capsys.readouterr().err
    assert said in err and "build-queue.toml" in err


def test_the_queue_tools_mark_is_read_by_sent_back_at_the_place_each_side_really_uses_034639(queue: Queue, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.syspath_prepend(str(Path(__file__).parent.parent.parent / "release" / "user" / "local-reported-scripts"))
    import _queues

    board = Path(__file__).parent.parent.parent / "release" / "board" / "scripts"
    assert 'DOCS:       Path                 = Path(__file__).resolve().parent.parent / "docs"' in (board / "backlog.py").read_text(encoding="utf-8")
    assert "ROOT:       Path                 = backlog.DOCS" in (board / "queues.py").read_text(encoding="utf-8")

    def written_by_the_queue_tool(out: Path) -> None:
        folder = out.parent / "product-backlog"
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "20261230032439-x.md").write_text("---\ncreated: x\nstatus: todo\npriority: high\ntags: [imp, arch, test-doing]\n---\n\n# x\n", encoding="utf-8")
        tool = _queues.Queues.from_paths(_queues.Paths(folder, out.parent / "queues.toml", out, out / "builds.json"))
        tool._mark_sent_back(tool._find("032439"), "code-todo")

    hour_ago = iso(time.time() - 3600)
    arch     = queue.macro / "fx-agents-arch"

    written_by_the_queue_tool(arch / "scripts" / ".." / "elsewhere" / "queues")
    assert sent_back(queue, capsys, "bli-032439-x", "--since", hour_ago)[:2] == (0, "no")

    written_by_the_queue_tool(arch / "docs" / "queues")  # the board's ROOT, scripts/../docs, and point_queues' queues home / docs, for the arch repo
    assert sent_back(queue, capsys, "bli-032439-x", "--since", hour_ago)[:2] == (0, "yes")
