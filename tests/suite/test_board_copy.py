"""
Run the queue tests against the board's copy of the queue code (release/board/scripts), under the board's module names

The queue tests live in tests/suite/queue_code and import the installed `_` names; here a mirror of the repo's folder depth is built in tmp_path, the tests are copied into it through `board_text`, and pytest runs there
"""

import importlib.util
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.suite

ROOT  = Path(__file__).resolve().parent.parent.parent
SPEC  = importlib.util.spec_from_file_location("sync_board", ROOT / "scripts" / "sync-board.py")
sync  = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(sync)

NOTES = ROOT / "docs" / "review-notes-0.1.0.md"
QUEUE = "tests/suite/queue_code"
OLD   = '"release" / "user" / "local-reported-scripts"'
NEW   = '"release" / "board" / "scripts"'

# test id (or whole file) -> why the board copy cannot run it; the same names are in the review notes
SKIPPED = {
    "test_queue_check.py::test_an_installed_copy_with_arch_s_stage_list_is_not_flagged":             "reads _backlog.py and _queues.py from a built installed folder",
    "test_queue_check.py::test_an_installed_copy_without_the_build_stage_is_flagged_by_check":       "reads _backlog.py and _queues.py from a built installed folder",
    "test_queue_check.py::test_queues_py_check_passes_the_installed_folder_to_the_check":            "reads _backlog.py and _queues.py from a built installed folder",
    "test_queue_start.py::test_run_as_a_script_exits_with_main":                                     "runs _queue_start.py by its path",
    "test_backlog.py":                                                                               "loads _backlog.py by path",
}


def build_mirror(tmp: Path, edit: bool) -> None:
    suite = tmp / "tests" / "suite"
    (suite / "queue_code").mkdir(parents=True)
    (tmp / "release").mkdir()
    (tmp / "release" / "user").symlink_to(ROOT / "release" / "user")
    if edit:
        shutil.copytree(ROOT / "release" / "board", tmp / "release" / "board")
        target = tmp / "release" / "board" / "scripts" / "queues.py"
        text   = target.read_text(encoding="utf-8")
        line   = 'LIMITS:     str                  = "limits"'
        assert line in text
        target.write_text(text.replace(line, 'LIMITS:     str                  = "limitz"', 1), encoding="utf-8")
    else:
        (tmp / "release" / "board").symlink_to(ROOT / "release" / "board")
    for name in ("conftest.py", "fake_processes.py"):
        shutil.copy(ROOT / "tests" / "suite" / name, suite / name)
    shutil.copy(ROOT / "pyproject.toml", tmp / "pyproject.toml")
    for name in ("fixtures", "snapshots", "gate_configs"):
        if (ROOT / "tests" / "suite" / name).exists():
            (suite / name).symlink_to(ROOT / "tests" / "suite" / name)
    sources = [ROOT / "tests" / "suite" / "queue_code_setup.py", *(ROOT / "tests" / "suite" / "queue_code").glob("*.py")]
    for source in sources:
        target = suite / source.relative_to(ROOT / "tests" / "suite")
        text   = sync.board_text(source.read_text(encoding="utf-8")).replace(OLD, NEW)
        target.write_text(text, encoding="utf-8")


def run_queue_tests(tmp: Path) -> subprocess.CompletedProcess:
    args = [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", QUEUE, "--ignore", f"{QUEUE}/test_backlog.py"]
    for name in SKIPPED:
        if "::" in name:
            file, test = name.split("::")
            args += ["--deselect", f"{QUEUE}/{file}::{test}"]
    return subprocess.run(args, cwd=tmp, capture_output=True, text=True, check=False)


def test_the_skipped_list_matches_the_review_notes() -> None:
    for name, why in SKIPPED.items():
        print(f"not run on the board copy: {name} ({why})")
    section = NOTES.read_text(encoding="utf-8").split("## Tests not run against the board copy", 1)[1].split("\n## ", 1)[0]
    stems   = {name.split("::")[0].removesuffix(".py") for name in SKIPPED}
    named   = {token for token in re.findall(r"`(test_\w+(?:\.py)?)`", section) if token not in stems}
    wanted  = {name.split("::")[-1] for name in SKIPPED}
    assert named == wanted


def test_the_queue_tests_pass_on_the_board_copy(tmp_path: Path) -> None:
    build_mirror(tmp_path, edit=False)
    done = run_queue_tests(tmp_path)
    print(done.stdout[-3000:], done.stderr[-1000:])
    assert done.returncode == 0


def test_the_queue_tests_fail_when_the_board_copy_is_edited_by_hand(tmp_path: Path) -> None:
    build_mirror(tmp_path, edit=True)
    assert run_queue_tests(tmp_path).returncode != 0
