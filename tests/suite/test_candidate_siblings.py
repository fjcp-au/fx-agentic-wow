import importlib.util
import sys

from pathlib import Path

import pytest

SAFE = Path(__file__).parent.parent.parent / "release" / "board" / "safe-scripts"


def load(name: str):
    spec   = importlib.util.spec_from_file_location(name.replace("-", "_"), SAFE / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def test_the_runner_looks_in_its_own_folder_for_its_siblings() -> None:  # 122607
    runner = load("_candidate-runner")

    assert str(SAFE) in runner.TOOL_FOLDERS
    assert (SAFE / "_candidate_work.py").is_file()


def test_the_supervisor_finds_build_queue_in_the_package(tmp_path: Path) -> None:  # 122607
    supervisor = load("_candidate-supervisor")

    assert Path(supervisor.tool_script(str(tmp_path))).name == "build-queue.py"
    assert (SAFE.parent.parent / "user" / "safe-scripts" / "build-queue.py").is_file()
