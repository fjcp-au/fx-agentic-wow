#!/usr/bin/env -S uv run --script
"""
040410: a lasting report of builds per item and stage; read-only on the slot log, moves.jsonl, the audit log and the heat log.
055009: held and heavy minutes are awake time; the sleep helpers copy misk's safe-scripts/build-queue.py `sleep_spans`, `asleep_in`, `asleep` and `_wake_time` (kept equal by test_build_report.py; arch's script cannot import it).
"""

import argparse
import json
import re
import subprocess
import sys
from bisect      import bisect_right
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime    import datetime, timedelta
from pathlib     import Path

import backlog

HERE:        Path             = backlog.DOCS
SLOTS:       Path             = HERE.parent.parent / ".macrospace" / "queues" / "slots.jsonl"
MOVES:       Path             = HERE / "queues" / "moves.jsonl"
AUDIT:       Path             = Path.home() / ".local" / "state" / "fx-agents" / "audit"
THERMAL:     Path             = Path.home() / ".local" / "state" / "fx-agents" / "thermal"
SLEEP_GAP:   int              = 300
DAY_SECONDS: int              = 86400
NO_ITEM:     str              = "no item"
NO_STAGE:    str              = "no stage"
HEAVY:       re.Pattern[str]  = re.compile(r"(?:^|[;&|(]\s*|\bsh -c\s+['\"])(?:\w+=\S*\s+)*(?:cargo\s+(?:build|test|nextest)|swift\s+(?:build|test)|xcodebuild|release-gate)\b", re.MULTILINE)
BLI_AGENT:   re.Pattern[str]  = re.compile(r"bli-(\d{6})-")


@dataclass
class Row:
    slots:   int   = 0
    size_2:  int   = 0
    held:    float = 0.0
    lapsed:  float = 0.0
    heavy:   int   = 0
    minutes: float = 0.0


@dataclass
class Report:
    by_item:  dict[str, Row] = field(default_factory=lambda: defaultdict(Row))
    by_stage: dict[str, Row] = field(default_factory=lambda: defaultdict(Row))
    by_day:   dict[str, Row] = field(default_factory=lambda: defaultdict(Row))

    def to_text(self) -> str:
        lines: list[str] = []
        for title, rows in (("by item", self.by_item), ("by stage", self.by_stage), ("by day", self.by_day)):
            lines += [f"builds {title}: slots (size 2), awake minutes held (lapsed), heavy runs, awake heavy minutes"]
            for key, row in sorted(rows.items(), key=lambda pair: (-pair[1].held - pair[1].minutes, pair[0])):
                lines.append(f"  {key:<24} {row.slots:>4} ({row.size_2:>3}) {row.held:>8.1f} ({row.lapsed:>6.1f}) {row.heavy:>5} {row.minutes:>8.1f}")
            lines.append("")
        return "\n".join(lines)


def read_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [record for line in path.read_text(encoding="utf-8").splitlines() if (record := parse(line)) is not None]


def parse(line: str) -> dict | None:
    try:
        record = json.loads(line)
    except json.JSONDecodeError:
        return None  # the audit log is appended live: its last line may be half written
    return record if isinstance(record, dict) else None


def short(item: str) -> str:
    return item[8:14] if re.fullmatch(r"\d{14}", item) else item


def stage_at(moves: list[dict], item: str, when: datetime) -> str:
    own   = sorted((datetime.fromisoformat(move["time"]), move["to"]) for move in moves if short(move["item"]) == item)
    index = bisect_right([time for time, _ in own], when)
    return own[index - 1][1] if index else NO_STAGE


def holds(slots: list[dict]) -> dict[str, list[tuple[datetime, datetime, str]]]:
    """
    Each holder's holds as (start, end, item): a hold ends at a free or a lapse, and both say how long it ran.
    """
    found: dict[str, list[tuple[datetime, datetime, str]]] = defaultdict(list)
    for event in slots:
        if event["event"] in ("free", "lapse"):
            end = datetime.fromisoformat(event["ts"])
            found[event.get("agent", "")].append((end - timedelta(seconds=event.get("held", 0)), end, short(event.get("item") or NO_ITEM)))
    return found


def sleep_spans(first: float, last: float, now: float, folder: Path | None = None) -> list[tuple[float, float]]:
    """
    The sleeps touching first to last: gaps of over SLEEP_GAP in the heat log, and the open end up to the last wake.
    """
    folder = folder or THERMAL
    day    = datetime.fromtimestamp(first).date() - timedelta(days=1)
    stop   = datetime.fromtimestamp(last).date() + timedelta(days=1)
    times  = []
    while day <= stop:
        path = folder / f"{day}.jsonl"
        for text in path.read_text(encoding="utf-8", errors="replace").splitlines() if path.is_file() else []:
            try:
                times.append(datetime.fromisoformat(json.loads(text)["at"]).timestamp())
            except (ValueError, KeyError, TypeError):
                continue
        day += timedelta(days=1)
    times.sort()
    spans = [(one, two) for one, two in zip(times, times[1:]) if two - one > SLEEP_GAP]
    if times and now - times[-1] > SLEEP_GAP and now - last < DAY_SECONDS and (wake := _wake_time()) is not None and wake > times[-1]:
        spans.append((times[-1], min(wake, now)))
    return spans


def asleep_in(spans: list[tuple[float, float]], start: float, end: float) -> float:
    return sum(max(0.0, min(end, stop) - max(start, begin)) for begin, stop in spans)


def asleep(start: float, end: float, now: float | None = None, folder: Path | None = None) -> float:
    return asleep_in(sleep_spans(start, end, end if now is None else now, folder), start, end)


def _wake_time() -> float | None:
    try:
        out = subprocess.run(["/usr/sbin/sysctl", "-n", "kern.waketime"], capture_output=True, text=True, timeout=5).stdout
    except (OSError, subprocess.SubprocessError):
        return None
    return float(found.group(1)) if (found := re.search(r"sec = (\d+)", out)) else None


def build_report(slots: list[dict], moves: list[dict], audit: list[dict], since: datetime) -> Report:
    report = Report()
    now    = datetime.now().timestamp()
    spans  = sleep_spans(since.timestamp(), now, now)
    for event in slots:
        when = datetime.fromisoformat(event["ts"])
        if when < since or event["event"] not in ("grant", "free", "lapse"):
            continue
        item  = short(event.get("item") or NO_ITEM)
        held  = event.get("held", 0)
        # a hold counts toward the stage it was granted in
        stage = stage_at(moves, item, when - timedelta(seconds=held) if event["event"] != "grant" else when)
        for row in (report.by_item[item], report.by_stage[stage], report.by_day[when.date().isoformat()]):
            if event["event"] == "grant":
                row.slots  += 1
                row.size_2 += event.get("size") == 2
            else:
                awake       = held - asleep_in(spans, when.timestamp() - held, when.timestamp())
                row.held   += awake / 60
                row.lapsed += awake / 60 if event["event"] == "lapse" else 0
    held_by = holds(slots)
    for call in audit:
        when    = datetime.fromisoformat(call["at"])
        command = str(call.get("args", {}).get("command", "")) if call.get("tool") == "run-shell" else call.get("tool", "")
        if when < since or call.get("kind") != "tool-call" or not HEAVY.search(command):
            continue
        item  = agent.group(1) if (agent := BLI_AGENT.search(call.get("agent", ""))) else holding(held_by, call.get("conversation", ""), when)
        # only a duration marked "clock":"wall" counts sleep (191031); an older one already leaves it out
        seconds = call.get("duration_ms", 0) / 1000
        seconds -= asleep_in(spans, when.timestamp() - seconds, when.timestamp()) if call.get("clock") == "wall" else 0
        for row in (report.by_item[item], report.by_stage[stage_at(moves, item, when)], report.by_day[when.date().isoformat()]):
            row.heavy   += 1
            row.minutes += seconds / 60
    return report


def holding(held_by: dict[str, list[tuple[datetime, datetime, str]]], conversation: str, when: datetime) -> str:
    """
    The item of the slot a standing agent held when it ran: its conversation names the slot's holder.
    """
    return next((item for start, end, item in held_by.get(conversation, []) if start <= when <= end), NO_ITEM)


def read_audit(folder: Path, since: datetime) -> list[dict]:
    days  = {(since + timedelta(days=offset)).date() for offset in range(-1, (datetime.now(since.tzinfo) - since).days + 2)}
    names = {f"{day.isoformat()}.jsonl" for day in days}
    return [call for path in sorted(folder.glob("*.jsonl")) if path.name in names for call in read_jsonl(path)]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="builds per item and stage, from the slot log, the moves and the audit log (read only)")
    parser.add_argument("--days", type=int, default=7, help="how many days back")
    args   = parser.parse_args(argv)
    since  = datetime.now().astimezone() - timedelta(days=args.days)
    print(build_report(read_jsonl(SLOTS), read_jsonl(MOVES), read_audit(AUDIT, since), since).to_text())
    return 0


if __name__ == "__main__":
    sys.exit(main())
