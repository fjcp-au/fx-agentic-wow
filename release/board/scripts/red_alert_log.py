"""
The Red Alert log's rows from the audit (090533): maha audits each declaration, retitle and end, and the sweep writes the first columns of `docs/logs/red-alerts.md`.
Tech Lead fills the last two columns; a cell Tech Lead has changed is left alone.
"""

import json
from dataclasses import dataclass, field
from datetime    import datetime
from pathlib     import Path
from typing      import Any, Self
from zoneinfo    import ZoneInfo

KINDS     = ("red-alert-declared", "red-alert-retitled", "red-alert-ended")
OPEN      = "(open)"
HEADER    = ("#", "Declared", "Ended", "Topic", "What was stuck, and why", "Item filed")
DAYS      = 3  # the audit's day files read per sweep, by their UTC date names: about 20 MB a day
WIDTH     = 3  # markdown-tools' least column width
MELBOURNE = ZoneInfo("Australia/Melbourne")


def stamp(when: str) -> str:
    """
    A time as the log writes it: `2026-12-22 20:15+11:00`.
    """
    moment = datetime.fromisoformat(when)
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=MELBOURNE)
    offset = moment.strftime("%z")
    return f"{moment:%Y-%m-%d %H:%M}{offset[:3]}:{offset[3:]}"


@dataclass
class Alert:
    declared: str
    topic:    str
    ended:    str      = OPEN
    topics:   set[str] = field(default_factory=set)  # every topic the audit gave, so a later sweep still finds the cell it wrote

    @classmethod
    def from_entries(cls, entries: list[Any]) -> list[Self]:
        """
        One alert per declaration, in order; a retitle sets the topic and an end sets the time, both matched by `started`.
        A garbled entry is skipped, as a garbled record reads as off.
        """
        alerts: dict[str, Self] = {}
        for entry in sorted((e for e in entries if isinstance(e, dict) and e.get("kind") in KINDS and e.get("started")), key=lambda e: str(e.get("at", ""))):
            try:
                key   = stamp(str(entry["started"]))
                topic = str(entry.get("topic", ""))
                match entry["kind"]:
                    case "red-alert-declared":
                        alerts[key] = cls(key, topic, topics={topic})
                    case "red-alert-retitled" if key in alerts:
                        alerts[key].topic = topic
                        alerts[key].topics.add(topic)
                    case "red-alert-ended" if key in alerts:
                        alerts[key].ended = stamp(str(entry["at"]))
            except (KeyError, ValueError):
                continue
        return list(alerts.values())


def rows(text: str) -> tuple[list[str], list[list[str]], list[str]] | None:
    """
    The lines before the table, its data rows' cells, and the lines after it; None when the text has no table.
    """
    lines = text.split("\n")
    first = next((i for i, line in enumerate(lines) if line.startswith("| #")), None)
    if first is None:
        return None
    last = first + 2
    while last < len(lines) and lines[last].startswith("|"):
        last += 1
    cells = [[cell.strip() for cell in line.strip().strip("|").split("|")] for line in lines[first + 2:last]]
    return lines[:first], cells, lines[last:]


def table(cells: list[list[str]]) -> list[str]:
    widths = [max(WIDTH, *(len(row[i]) for row in [list(HEADER), *cells])) for i in range(len(HEADER))]
    line   = lambda row: "| " + " | ".join(cell.ljust(width) for cell, width in zip(row, widths)) + " |"  # noqa: E731
    return [line(HEADER), "| " + " | ".join("-" * width for width in widths) + " |", *map(line, cells)]


def merge(text: str, alerts: list[Alert]) -> str:
    """
    The log text with the audit's alerts written in: a new row for a declaration with none, Ended and Topic filled only while they are still the audit's own.
    """
    if (found := rows(text)) is None:
        return text
    before, cells, after = found
    was = [list(row) for row in cells]
    for alert in alerts:
        row = next((row for row in cells if row[1] == alert.declared), None)
        if row is None:
            cells.append([str(max((int(r[0]) for r in cells if r[0].isdigit()), default=0) + 1), alert.declared, alert.ended, alert.topic, "", ""])
            continue
        if row[2] == OPEN:
            row[2] = alert.ended
        if row[3] in alert.topics or row[3] == "":
            row[3] = alert.topic
    return text if cells == was else "\n".join([*before, *table(cells), *after])  # a table nothing changed in keeps the writer's own layout


def read_audit(folder: Path) -> list[Any]:
    """
    The Red Alert entries of the audit's last DAYS day files, in file order.
    """
    found: list[Any] = []
    for path in sorted(folder.glob("*.jsonl"))[-DAYS:]:
        for line in path.read_text(encoding="utf-8").splitlines():
            if '"red-alert-' not in line:
                continue
            try:
                found.append(json.loads(line))
            except ValueError:
                continue  # the live day file's last line may be half written
    return found


def sweep(log: Path, folder: Path) -> bool:
    """
    Bring the log up to date with the audit; True when it changed, False when it has no log to change.
    """
    if not log.exists():
        return False
    text    = log.read_text(encoding="utf-8")
    updated = merge(text, Alert.from_entries(read_audit(folder)))
    if updated == text:
        return False
    log.write_text(updated, encoding="utf-8")
    return True
