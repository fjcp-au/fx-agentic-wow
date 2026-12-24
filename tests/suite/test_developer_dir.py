"""
102339: tests that call Apple's git must not start xcodebuild each time.
"""

import os
import subprocess
import time

import pytest

CLT = "/Library/Developer/CommandLineTools"

needs_clt = pytest.mark.skipif(not os.path.isdir(CLT), reason="no Command Line Tools folder")


@needs_clt
def test_the_fixture_sets_developer_dir() -> None:
    assert os.environ["DEVELOPER_DIR"] == CLT


@needs_clt
def test_apples_git_is_fast_with_the_fixture() -> None:
    env   = {"PATH": "/usr/bin:/bin", "DEVELOPER_DIR": os.environ["DEVELOPER_DIR"]}
    start = time.monotonic()
    subprocess.run(["/usr/bin/git", "--version"], env=env, capture_output=True, check=True)
    assert time.monotonic() - start < 1.0
