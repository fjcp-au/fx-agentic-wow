"""
Every file under release/user is misk's current copy (humanised), unless the record names it as edited, merged, split or new
"""

import sys
import tomllib

from pathlib import Path

import pytest


ROOT   = Path(__file__).parent.parent.parent
MISK   = Path.home() / "Development" / "fx-agents" / "fx-microskills"
USER   = ROOT / "release" / "user"
RECORD = tomllib.loads((ROOT / "release" / "copied-from.toml").read_text(encoding="utf-8"))

sys.path.insert(0, str(ROOT / "scripts"))
from humanise import humanise


def files() -> list[Path]:
    return sorted(path.relative_to(USER) for path in USER.rglob("*") if path.is_file() and "__pycache__" not in path.parts and path.name != ".DS_Store")


def recorded_apart() -> set[str]:
    """
    The user/ paths the record says differ from misk's file on purpose
    """
    named = {path for entry in RECORD.get("edited", []) for path in entry["paths"]}
    named |= {entry["path"] for entry in RECORD.get("merged", [])}
    named |= {path for entry in RECORD.get("generated", []) for path in entry["paths"]}
    named |= {entry["part"] for kind in ("split", "sections") for entry in RECORD.get(kind, [])}
    return {Path(path).relative_to("release/user").as_posix() for path in named if path.startswith("release/user/")}


@pytest.mark.skipif(not MISK.is_dir(), reason="needs misk's checkout")
@pytest.mark.parametrize("rel", files(), ids=lambda rel: rel.as_posix())
def test_the_user_file_is_misks_copy_or_recorded_apart(rel: Path) -> None:
    if rel.as_posix() in recorded_apart():
        return
    source = MISK / rel
    assert source.is_file(), f"{rel} has no counterpart in misk and no record says why"
    assert (USER / rel).read_text(encoding="utf-8") == humanise(source.read_text(encoding="utf-8")), f"{rel} differs from misk's copy: carry the change in, or record why it differs"


def test_the_apart_list_names_only_files_that_exist() -> None:
    assert recorded_apart() <= {rel.as_posix() for rel in files()}
