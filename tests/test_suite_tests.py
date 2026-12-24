"""
Tests of suite-tests.py: refuses a dirty tree, posts the status of the run
"""

import importlib.util
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

SPEC = importlib.util.spec_from_file_location("suite_tests", Path(__file__).parent.parent / "scripts" / "suite-tests.py")
mod  = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(mod)


def fake(monkeypatch, *, dirty: str = "", passed: bool = True) -> list[list[str]]:
    calls: list[list[str]] = []

    def run(command, **kwargs):
        calls.append(command)
        if command[0] == "git":
            out = dirty if command[1] == "status" else "abc123def456\n"
            return SimpleNamespace(stdout=out, returncode=0)
        return SimpleNamespace(stdout="", returncode=0 if passed else 1)

    monkeypatch.setattr(mod.subprocess, "run", run)
    return calls


def main(monkeypatch, *args: str) -> int:
    monkeypatch.setattr(sys, "argv", ["suite-tests.py", *args])
    return mod.main()


def test_dirty_tree_is_refused(monkeypatch, capsys):
    calls = fake(monkeypatch, dirty=" M a.py\n")
    assert main(monkeypatch) == 1
    assert "uncommitted" in capsys.readouterr().err
    assert all(c[0] == "git" for c in calls)


@pytest.mark.parametrize(("passed", "state", "code"), [(True, "success", 0), (False, "failure", 1)])
def test_status_is_posted(monkeypatch, capsys, passed, state, code):
    calls = fake(monkeypatch, passed=passed)
    assert main(monkeypatch) == code
    post = next(c for c in calls if c[0] == "gh")
    assert f"state={state}" in post and "context=suite-tests" in post
    assert post[4].endswith("/statuses/abc123def456")
    assert f"suite-tests {state}" in capsys.readouterr().out


def test_no_post_runs_the_tests_only(monkeypatch):
    calls = fake(monkeypatch)
    assert main(monkeypatch, "--no-post") == 0
    assert not any(c[0] == "gh" for c in calls)
