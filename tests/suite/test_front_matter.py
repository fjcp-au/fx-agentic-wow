"""
Every curated script's front matter parses as MICA parses it (PyYAML safe_load semantics), so none is skipped
"""

import re

from pathlib import Path

import pytest
import yaml


REPO    = Path(__file__).parent.parent.parent / "release" / "user"
SCRIPTS = sorted(p for d in ("safe-scripts", "unsafe-scripts", "reported-scripts", "local-reported-scripts") for p in (REPO / d).glob("*.py") if not p.name.startswith("_"))

# fx-microprotocol's scripts.rs: a marker line is "---" behind comment characters; each block line loses one prefix
MARKER = re.compile(r"^\s*[#/ ]*---\s*$")
PREFIX = re.compile(r"^\s*[#/]+[ \t]?")


def front_matter(path: Path) -> str:
    lines  = path.read_text(encoding="utf-8").splitlines()
    starts = [i for i, line in enumerate(lines) if MARKER.match(line)]
    assert len(starts) >= 2, f"{path.name} has no front matter block"
    return "\n".join(PREFIX.sub("", line, count=1) for line in lines[starts[0] + 1 : starts[1]])


def test_there_are_scripts_to_check() -> None:
    assert SCRIPTS


@pytest.mark.parametrize("path", SCRIPTS, ids=lambda p: p.name)
def test_front_matter_is_valid_yaml_with_a_description_and_args(path: Path) -> None:
    meta = yaml.safe_load(front_matter(path))

    assert isinstance(meta, dict), f"{path.name}: front matter is not a mapping"
    assert isinstance(meta.get("description"), str) and meta["description"].strip()
    assert isinstance(meta.get("args"), list)

    for arg in meta["args"]:
        assert isinstance(arg, dict) and re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]*", arg.get("name", "")), arg
        assert isinstance(arg.get("description"), str), arg

    for key in ("stdout", "stdin"):
        assert key not in meta or isinstance(meta[key], str), f"{path.name}: {key} is not a string"


@pytest.mark.parametrize("path", SCRIPTS, ids=lambda p: p.name)
def test_no_script_uses_the_report_key_because_the_reported_tier_does_that_job(path: Path) -> None:
    assert "report" not in yaml.safe_load(front_matter(path))


@pytest.mark.parametrize("name", ["publish-release.py", "install-release.py", "git-push.py", "git-commit.py", "install-binaries.py"])
def test_the_release_scripts_are_in_the_reported_tier(name: str) -> None:
    assert (REPO / "reported-scripts" / name).is_file()
    assert not (REPO / "safe-scripts" / name).exists()


def test_release_gate_is_an_unsafe_script_in_no_other_tier() -> None:
    assert (REPO / "unsafe-scripts" / "release-gate.py").is_file()
    assert not (REPO / "safe-scripts" / "release-gate.py").exists()
    assert not (REPO / "reported-scripts" / "release-gate.py").exists()


def test_no_tool_name_is_curated_in_two_tiers() -> None:
    names = [path.name for path in SCRIPTS]

    assert sorted(name for name in set(names) if names.count(name) > 1) == []
