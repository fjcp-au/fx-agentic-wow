import hashlib
import importlib.util
import subprocess

from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "check-drift.py"
spec   = importlib.util.spec_from_file_location("check_drift", SCRIPT)
mod    = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


def git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@example.com", *args], capture_output=True, text=True, check=True).stdout.strip()


def suite(tmp_path: Path) -> tuple[Path, str]:
    repo = tmp_path / "suite" / "skills"
    repo.mkdir(parents=True)
    git(repo, "init", "-q")
    (repo / "a.md").write_text("one\n")
    (repo / "tests").mkdir()
    (repo / "tests" / "t1.py").write_text("x\n")
    (repo / "tests" / "t2.py").write_text("x\n")
    git(repo, "add", ".")
    git(repo, "commit", "-q", "-m", "first")
    return tmp_path / "suite", git(repo, "rev-parse", "--short", "HEAD")


def test_a_source_that_moved_on_is_listed(tmp_path):
    folder, commit = suite(tmp_path)
    record = {"file": [{"path": "release/a.md", "source": "skills/a.md", "commit": commit}]}
    assert mod.drift(record, folder, tmp_path) == []
    (folder / "skills" / "a.md").write_text("two\n")
    assert mod.drift(record, folder, tmp_path) == [f"source changed:  skills/a.md since {commit} (copy: release/a.md)"]


def test_a_source_that_went_is_listed(tmp_path):
    folder, commit = suite(tmp_path)
    (folder / "skills" / "a.md").unlink()
    assert mod.drift({"file": [{"path": "x", "source": "skills/a.md", "commit": commit}]}, folder, tmp_path) == ["source gone:     skills/a.md"]


def test_a_bad_commit_is_unreadable(tmp_path):
    folder, _ = suite(tmp_path)
    [line] = mod.drift({"file": [{"path": "x", "source": "skills/a.md", "commit": "nonesuch"}]}, folder, tmp_path)
    assert line.startswith("unreadable:")


def test_a_file_outside_git_is_checked_by_its_sha256(tmp_path):
    folder = tmp_path / "suite"
    (folder / ".macrospace").mkdir(parents=True)
    (folder / ".macrospace" / "r.md").write_text("rule\n")
    sha    = hashlib.sha256(b"rule\n").hexdigest()
    record = {"file": [{"path": "release/r.md", "source": ".macrospace/r.md", "sha256": sha}]}
    assert mod.drift(record, folder, tmp_path) == []
    (folder / ".macrospace" / "r.md").write_text("changed\n")
    assert mod.drift(record, folder, tmp_path) == [f"source changed:  {folder}/.macrospace/r.md (for release/r.md)"]


def test_a_tree_lists_files_on_one_side_less_its_stays_and_added(tmp_path):
    folder, commit = suite(tmp_path)
    copy = tmp_path / "copy"
    copy.mkdir()
    (copy / "t1.py").write_text("x\n")
    (copy / "mine.py").write_text("x\n")
    (copy / "extra.py").write_text("x\n")
    entry = {"path": "copy", "source": "skills/tests", "commit": commit, "stays": ["t2.py"], "added": ["mine.py"]}
    assert mod.names(entry, folder, tmp_path) == ["only in copy:    copy/extra.py"]


def test_a_split_or_section_source_that_changed_is_listed(tmp_path, monkeypatch):
    folder = tmp_path / "suite"
    (folder / "skills").mkdir(parents=True)
    (folder / "skills" / "s.md").write_text("whole\n")
    sha    = hashlib.sha256(b"whole\n").hexdigest()
    split  = {"source": "skills/s.md", "sha256": sha, "part": "p.md"}
    assert mod.drift({"split": [split]}, folder, tmp_path) == []
    (folder / "skills" / "s.md").write_text("cut\n")
    assert mod.drift({"split": [split]}, folder, tmp_path) == [f"source changed:  {folder}/skills/s.md (for p.md)"]
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    (tmp_path / ".config" / "fx-agents").mkdir(parents=True)
    (tmp_path / ".config" / "fx-agents" / "AGENTS.md").write_text("mine\n")
    section = {"sources": ["user-config/AGENTS.md"], "sha256": [hashlib.sha256(b"old\n").hexdigest()], "part": "w.md"}
    assert mod.drift({"sections": [section]}, folder, tmp_path) == [f"source changed:  {tmp_path}/.config/fx-agents/AGENTS.md (for w.md)"]


def test_main_exits_2_without_the_suite_folder(tmp_path, monkeypatch, capsys):
    import pytest
    monkeypatch.setattr("sys.argv", ["check-drift", "--suite", str(tmp_path / "none")])
    with pytest.raises(SystemExit) as stop:
        mod.main()
    assert stop.value.code == 2
