"""
The Red Alert record (090533): the file the human's `/red-alert` writes, read and written by the Python scripts.
This is the one home; misk keeps two copies (`local-reported-scripts/` and `safe-scripts/`), so change it only with them.
The Rust side is mitp's `microprotocol::red_alert`; its `docs/red-alert.md` holds the fixture record, which arch's test copies.
"""

import fcntl
import json
import os
import pwd
import tempfile
import tomllib
from datetime import date, datetime, time
from pathlib import Path
from typing  import Any

RECORD = Path(pwd.getpwuid(os.getuid()).pw_dir) / ".local/state/fx-agents/red-alert.toml"  # the home is from the password database, never from HOME, which an agent sets in its own shell
LOCK   = "red-alert.lock"


def read(path: Path | None = None) -> dict[str, Any] | None:
    """
    The record, or None when the alert is off: a missing, unreadable or garbled file, or an empty topic.
    """
    try:
        record = tomllib.loads((path or RECORD).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    topic = record.get("topic")
    return record if isinstance(topic, str) and topic.strip() else None


def on(path: Path | None = None) -> bool:
    return read(path) is not None


def builds(path: Path | None = None) -> int | None:
    """
    The build limit the human set during the alert, or None when there is none (or no alert).
    """
    record = read(path)
    value  = None if record is None else record.get("builds")
    return value if type(value) is int and value >= 0 else None


def set_builds(limit: int, path: Path | None = None) -> bool:
    """
    Write `builds` into the record, keeping every other field, under the writers' lock; False when no alert is on.
    """
    path = path or RECORD
    with path.with_name(LOCK).open("a", encoding="utf-8") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX)
        record = read(path)
        if record is None:
            return False
        record["builds"] = limit
        try:
            text = "".join(f"{key} = {toml_value(value)}\n" for key, value in record.items())
        except TypeError:
            return False  # a value this writer can't write back whole: refuse, never drop it
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=path.parent, delete=False) as out:
            out.write(text)
        os.replace(out.name, path)
    return True


def toml_value(value: Any) -> str:
    """
    One value as TOML; a table or list raises TypeError, since the record has none.
    """
    match value:
        case bool():                    return "true" if value else "false"
        case int() | float():           return repr(value)
        case str():                     return json.dumps(value, ensure_ascii=False)
        case datetime() | date() | time(): return value.isoformat()
    raise TypeError(type(value).__name__)
