"""
Tests of the privacy scan: shapes found, allow list honored, private list required
"""

import importlib.util
import subprocess
import sys
from pathlib import Path

import pytest

SPEC = importlib.util.spec_from_file_location("scan", Path(__file__).parent.parent / "scripts" / "scan.py")
scan = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(scan)


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    (tmp_path / "scripts").mkdir()
    return tmp_path


def run(repo: Path, *args: str) -> int:
    argv, sys.argv = sys.argv, ["scan.py", "--public", str(repo), *args]
    try:
        return scan.main()
    finally:
        sys.argv = argv


def test_clean_repo_passes(repo):
    (repo / "a.md").write_text("nothing private here\n")
    assert run(repo, "--public-only") == 0


@pytest.mark.parametrize("text", [
    "token ghp_" + "a" * 30,
    "key sk-" + "b" * 30,
    "-----BEGIN RSA PRIVATE KEY-----",
    "path /Users/someone/Development",
    "mail someone@example.com",
])
def test_public_shapes_are_hits(repo, text, capsys):
    (repo / "a.md").write_text(text + "\n")
    assert run(repo, "--public-only") == 1
    assert "a.md:1" in capsys.readouterr().out


def test_placeholder_home_paths_are_not_hits(repo):
    (repo / "a.md").write_text("see /Users/<name>/x and /Users/$USER/y and /Users/*/z\n")
    assert run(repo, "--public-only") == 0


def test_allow_list_allows_exact_text_in_matching_files(repo):
    (repo / "a.md").write_text("mail someone@example.com\n")
    (repo / "scripts" / "scan-allow.txt").write_text("a.md\tsomeone@example.com\n")
    assert run(repo, "--public-only") == 0
    (repo / "b.md").write_text("mail someone@example.com\n")
    assert run(repo, "--public-only") == 1


def test_private_list_is_required(repo, capsys):
    assert run(repo) == 2
    assert run(repo, "--private", str(repo / "missing.txt")) == 1
    assert "missing" in capsys.readouterr().err


def test_private_list_hits_whole_words_ignoring_case(repo):
    private = repo.parent / f"{repo.name}-private.txt"
    private.write_text("# comment\nsecretname\n")
    (repo / "a.md").write_text("a SECRETNAME here\nsecretnames is not a whole word\n")
    assert run(repo, "--private", str(private)) == 1
    (repo / "a.md").write_text("secretnames only\n")
    assert run(repo, "--private", str(private)) == 0


def test_a_private_term_with_a_capital_matches_only_as_written(repo):
    private = repo.parent / f"{repo.name}-private.txt"
    private.write_text("Felix\n")
    (repo / "a.md").write_text("the key \"felix\" and FELIX are data\n")
    assert run(repo, "--private", str(private)) == 0
    (repo / "a.md").write_text("ask Felix\n")
    assert run(repo, "--private", str(private)) == 1


def test_ignored_and_binary_files_are_skipped(repo):
    (repo / ".gitignore").write_text("ignored.md\n")
    (repo / "ignored.md").write_text("someone@example.com\n")
    (repo / "blob.bin").write_bytes(b"\0someone@example.com")
    assert run(repo, "--public-only") == 0
