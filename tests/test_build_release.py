import importlib.util
import os
import tarfile
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "build-release.py"
spec   = importlib.util.spec_from_file_location("build_release", SCRIPT)
mod    = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


def content(tmp_path: Path) -> Path:
    folder = tmp_path / "release"
    (folder / "rules").mkdir(parents=True, exist_ok=True)
    (folder / "rules" / "a-rules.md").write_text("a\n")
    return folder


def names(asset: Path) -> list[str]:
    with tarfile.open(asset) as tar:
        return tar.getnames()


def test_asset_holds_version_and_content(tmp_path):
    asset = mod.build("1.2.3", tmp_path / "out", content(tmp_path), tmp_path / "nobin")
    assert asset.name == "fx-agentic-wow-1.2.3.tar.gz"
    with tarfile.open(asset) as tar:
        assert tar.getnames() == ["VERSION", "rules/a-rules.md"]
        assert tar.extractfile("VERSION").read() == b"1.2.3\n"


def test_entries_are_relative_with_fixed_mode_time_and_owner(tmp_path):
    asset = mod.build("1.2.3", tmp_path / "out", content(tmp_path), tmp_path / "nobin")
    with tarfile.open(asset) as tar:
        for info in tar.getmembers():
            assert not info.name.startswith("/") and ".." not in info.name.split("/")
            assert (info.mode, info.mtime, info.uid, info.gid) == (0o644, 0, 0, 0)


def test_same_bytes_whatever_the_file_times_and_folder(tmp_path):
    folder = content(tmp_path)
    one = mod.build("1.2.3", tmp_path / "o1", folder, tmp_path / "nobin").read_bytes()
    os.utime(folder / "rules" / "a-rules.md", (1_000_000, 1_000_000))
    two = mod.build("1.2.3", tmp_path / "o2", folder, tmp_path / "nobin").read_bytes()
    assert one == two


def test_links_are_left_out(tmp_path):
    folder = content(tmp_path)
    (folder / "file-link.md").symlink_to(folder / "rules" / "a-rules.md")
    other = tmp_path / "other"
    other.mkdir()
    (other / "b.md").write_text("b\n")
    (folder / "folder-link").symlink_to(other)
    assert names(mod.build("1.2.3", tmp_path / "out", folder, tmp_path / "nobin")) == ["VERSION", "rules/a-rules.md"]


def test_hidden_files_and_folders_are_left_out(tmp_path):
    folder = content(tmp_path)
    (folder / ".DS_Store").write_text("x")
    (folder / "rules" / ".gitkeep").write_text("")
    (folder / ".hidden").mkdir()
    (folder / ".hidden" / "c.md").write_text("c\n")
    assert names(mod.build("1.2.3", tmp_path / "out", folder, tmp_path / "nobin")) == ["VERSION", "rules/a-rules.md"]


@pytest.mark.parametrize("bad", ["1.2", "v1.2.3", "x"])
def test_bad_version_refused(tmp_path, bad):
    with pytest.raises(SystemExit):
        mod.build(bad, tmp_path / "out", content(tmp_path), tmp_path / "nobin")


def test_empty_content_refused(tmp_path):
    (tmp_path / "empty").mkdir()
    with pytest.raises(SystemExit):
        mod.build("1.2.3", tmp_path / "out", tmp_path / "empty", tmp_path / "nobin")


def test_main_builds_to_the_out_folder(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr("sys.argv", ["build-release.py", "1.2.3", "--out", str(tmp_path / "out")])
    mod.main()
    assert (tmp_path / "out" / "fx-agentic-wow-1.2.3.tar.gz").is_file()
    assert capsys.readouterr().out.strip().endswith("fx-agentic-wow-1.2.3.tar.gz")


def test_real_content_builds_with_the_rules(tmp_path):
    built = names(mod.build("1.2.3", tmp_path / "out"))
    assert "macrospace/rules/documents-rules.md" in built
    assert "bin/build-queue" in built and "bin/fx-queues" in built


def test_bin_files_are_executable(tmp_path):
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    (bin_dir / "tool").write_text("#!/bin/sh\n")
    with tarfile.open(mod.build("1.2.3", tmp_path / "out", content(tmp_path), bin_dir)) as tar:
        assert tar.getmember("bin/tool").mode == 0o755
