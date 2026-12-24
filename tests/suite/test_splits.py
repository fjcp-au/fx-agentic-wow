"""
Each split file: the moved lines are exactly the recorded lines of misk's original, so no line is lost or twice
"""

import hashlib
import sys
import tomllib

from pathlib import Path

import pytest


ROOT   = Path(__file__).parent.parent.parent
MISK   = Path.home() / "Development" / "fx-agents"
SPLITS = tomllib.loads((ROOT / "release" / "copied-from.toml").read_text(encoding="utf-8")).get("split", [])

sys.path.insert(0, str(ROOT / "scripts"))
from humanise import humanise


def test_the_splits_are_recorded() -> None:
    assert {Path(split["part"]).name for split in SPLITS} >= {"tool-practice-rules.md"}
    assert len(SPLITS) >= 3


@pytest.mark.parametrize("split", SPLITS, ids=lambda split: Path(split["part"]).parent.name + "/" + Path(split["part"]).name)
def test_the_moved_lines_are_the_originals(split: dict) -> None:
    original = (MISK / split["source"]).read_text(encoding="utf-8")
    assert hashlib.sha256(original.encode()).hexdigest() == split["sha256"], "misk's original changed: carry the change into the part and move the record on"
    first, last = (int(number) for number in split["moves"].split("-"))
    moved = "".join(original.splitlines(keepends=True)[first - 1:last]).strip("\n") + "\n"
    part  = "".join((ROOT / split["part"]).read_text(encoding="utf-8").splitlines(keepends=True)[split["header"]:])
    assert part == humanise(moved)
