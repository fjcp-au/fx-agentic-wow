import os
import shutil
import time

from collections.abc import Callable, Iterator
from dataclasses     import dataclass
from pathlib         import Path

import pytest

from conftest       import RunScript
from fake_processes import FakeProcesses, Reply


DAY  = 24 * 60 * 60
MEG  = 1_000_000
OLD  = "1111111111111111"
NEW  = "2222222222222222"
MIX  = "3333333333333333"
BIG  = "4444444444444444"
TRI  = "5555555555555555"


@dataclass
class World:
    root: Path

    def repo(self, name: str, config: str | None = 'build.target-dir = "tmp/target"\n') -> Path:
        repo = self.root / name
        (repo / ".git").mkdir(parents=True)
        (repo / "Cargo.toml").write_text("[workspace]\n", encoding="utf-8")
        if config is not None:
            (repo / ".cargo").mkdir()
            (repo / ".cargo" / "config.toml").write_text(config, encoding="utf-8")
        return repo


@pytest.fixture
def world(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> World:
    root = (tmp_path / "macro").resolve()
    (root / ".macrospace").mkdir(parents=True)
    (root / "group" / "here").mkdir(parents=True)
    monkeypatch.setenv("MICA_MICROSPACE_ROOT", str(root / "group" / "here"))
    return World(root)


@pytest.fixture
def agent_packages(monkeypatch: pytest.MonkeyPatch) -> None:
    """
    The sandbox refuses to make a *.agent folder, so a test makes a *.agnt (or *.AGNT) one and the listing of a directory names it *.agent (*.AGENT)
    """
    real = Path.iterdir

    def iterdir(self: Path) -> Iterator[Path]:
        for child in real(self):
            match child.name[-5:]:
                case ".agnt": yield child.with_name(child.name[:-5] + ".agent")
                case ".AGNT": yield child.with_name(child.name[:-5] + ".AGENT")
                case _:       yield child

    monkeypatch.setattr(Path, "iterdir", iterdir)


def listed(path: Path) -> Path:
    """
    The name a directory listing gives a *.agnt or *.AGNT folder (see agent_packages)
    """
    return path.with_name(path.name[:-5] + (".agent" if path.name.endswith(".agnt") else ".AGENT"))


def age(path: Path, days: float) -> None:
    when = time.time() - days * DAY
    for each in [path, *path.rglob("*")]:
        os.utime(each, (when, when), follow_symlinks=False)


def write(path: Path, size: int = 0, days: float = 0) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"x" * size)
    age(path, days)
    return path


def unit(profile: Path, name: str, hash_: str, days: float, size: int = 0) -> list[Path]:
    """
    A compiled crate as cargo lays it out: its artefacts, its fingerprint and its build-script output
    """
    deps        = write(profile / "deps" / f"lib{name}-{hash_}.rlib", size, days)
    dep_info    = write(profile / "deps" / f"{name}-{hash_}.d", 0, days)
    fingerprint = write(profile / ".fingerprint" / f"{name.replace('_', '-')}-{hash_}" / f"lib-{name}.json", 0, days)
    output      = write(profile / "build" / f"{name.replace('_', '-')}-{hash_}" / "out" / "gen.rs", 0, days)
    for directory in (fingerprint.parent, output.parent.parent):
        age(directory, days)
    return [deps, dep_info, fingerprint.parent, output.parent.parent]


def lines(capsys: pytest.CaptureFixture[str]) -> list[str]:
    return capsys.readouterr().out.splitlines()


def processes_running(processes: FakeProcesses, ps: str = "", lsof: str = "") -> None:
    processes.reply("ps -axo", Reply(0, ps))
    processes.reply("lsof", Reply(0, lsof))


def test_stale_crates_incremental_caches_and_the_coverage_build_go_and_the_rest_stays(world: World, processes: FakeProcesses, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    repo   = world.repo("group/a")
    target = repo / "tmp" / "target"
    debug  = target / "debug"

    stale = unit(debug, "old", OLD, days=10, size=MEG)
    fresh = unit(debug, "new", NEW, days=0,  size=MEG)
    mixed = unit(debug, "mix", MIX, days=10, size=MEG)
    age(mixed[2], 0)

    write(debug / "incremental" / "old-x" / "data", MEG, days=0)
    write(target / "aarch64-apple-darwin" / "debug" / "incremental" / "y" / "data", 0, days=0)
    triple = unit(target / "aarch64-apple-darwin" / "debug", "tri", TRI, days=10)
    write(target / "llvm-cov-target" / "debug" / "incremental" / "z" / "data", 0)
    covered = unit(target / "llvm-cov-target" / "debug", "cov", BIG, days=10, size=MEG)
    write(debug / "keep-this-binary", 0, days=10)
    write(debug / "deps" / "no-hash-in-its-name.txt", 0, days=10)

    assert run_script("sweep-rust-caches", days="3") == 0

    assert (debug / "deps" / "no-hash-in-its-name.txt").exists()

    assert not any(path.exists() for path in [*stale, *triple])
    assert all(path.exists() for path in [*fresh, *mixed])
    assert (debug / "keep-this-binary").exists()
    assert not (debug / "incremental").exists()
    assert not (target / "aarch64-apple-darwin" / "debug" / "incremental").exists()
    assert not (target / "llvm-cov-target").exists()
    assert not any(path.exists() for path in covered)
    assert lines(capsys) == [
        "group/a: freed 3.0 MB (incremental 1.0 MB, coverage 1.0 MB, stale crates 1.0 MB)",
        "total: freed 3.0 MB",
    ]


def test_dry_run_reports_what_would_go_and_deletes_nothing(world: World, processes: FakeProcesses, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    target = world.repo("group/a") / "tmp" / "target"
    stale  = unit(target / "debug", "old", OLD, days=10, size=MEG)
    write(target / "debug" / "incremental" / "x", MEG)
    write(target / "llvm-cov-target" / "debug" / "deps" / "f", MEG)

    assert run_script("sweep-rust-caches", **{"dry-run": "true"}) == 0

    assert all(path.exists() for path in stale)
    assert (target / "debug" / "incremental" / "x").exists()
    assert (target / "llvm-cov-target" / "debug" / "deps" / "f").exists()
    assert lines(capsys) == [
        "group/a: would free 3.0 MB (incremental 1.0 MB, coverage 1.0 MB, stale crates 1.0 MB)",
        "total: would free 3.0 MB",
    ]


def test_the_days_say_how_long_a_crate_may_go_unused(world: World, processes: FakeProcesses, run_script: RunScript) -> None:
    debug = world.repo("group/a") / "tmp" / "target" / "debug"
    kept  = unit(debug, "week", OLD, days=5)
    gone  = unit(debug, "month", NEW, days=40)

    assert run_script("sweep-rust-caches", days="20") == 0

    assert all(path.exists() for path in kept)
    assert not any(path.exists() for path in gone)


def test_the_default_is_three_days(world: World, processes: FakeProcesses, run_script: RunScript) -> None:
    debug = world.repo("group/a") / "tmp" / "target" / "debug"
    two   = unit(debug, "two", OLD, days=2)
    four  = unit(debug, "four", NEW, days=4)

    assert run_script("sweep-rust-caches") == 0

    assert all(path.exists() for path in two)
    assert not any(path.exists() for path in four)


@pytest.mark.parametrize("raw", ["0", "-1", "soon", "1.5"])
def test_days_must_be_a_whole_number_of_one_or_more(world: World, processes: FakeProcesses, run_script: RunScript, capsys: pytest.CaptureFixture[str], raw: str) -> None:
    assert run_script("sweep-rust-caches", days=raw) == 2

    assert "expected a whole number of days, 1 or more" in capsys.readouterr().err


def test_a_repo_with_a_build_running_in_it_is_skipped_and_the_others_are_swept(world: World, processes: FakeProcesses, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    busy   = world.repo("group/a")
    quiet  = world.repo("group/b")
    in_a   = unit(busy  / "tmp" / "target" / "debug", "old", OLD, days=10)
    in_b   = unit(quiet / "tmp" / "target" / "debug", "old", OLD, days=10)
    processes_running(
        processes,
        ps   = f"  4242 /Users/example/.cargo/bin/cargo build\n  4243 /usr/bin/vim notes\n   11 notcargo\n      bad line\n x /Users/example/.cargo/bin/cargo\n{os.getpid():>7} cargo test\n",
        lsof = f"p4242\nn{busy / 'crates'}\np4243\nn/elsewhere\nstray\npx\nn/ignored\n",
    )

    assert run_script("sweep-rust-caches") == 0

    assert all(path.exists() for path in in_a)
    assert not any(path.exists() for path in in_b)
    assert lines(capsys) == [
        "group/a: skipped, cargo is running in it",
        "group/b: freed 0 B",
        "total: freed 0 B",
    ]


def test_a_build_is_found_by_its_command_line_when_it_runs_in_another_directory(world: World, processes: FakeProcesses, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    repo = world.repo("group/a")
    kept = unit(repo / "tmp" / "target" / "debug", "old", OLD, days=10)
    processes_running(processes, ps=f"  4242 /rust/bin/rustc --out-dir {repo}/tmp/target/debug/deps\n", lsof="p4242\nn/elsewhere\n")

    assert run_script("sweep-rust-caches") == 0

    assert all(path.exists() for path in kept)
    assert lines(capsys)[0] == "group/a: skipped, cargo is running in it"


def test_a_missing_lsof_sweeps_nothing_since_a_plain_cargo_test_has_no_path_in_its_command_line(world: World, processes: FakeProcesses, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    repo = world.repo("group/a")
    kept = unit(repo / "tmp" / "target" / "debug", "old", OLD, days=10)

    def missing() -> None:
        raise FileNotFoundError("lsof")

    processes.reply("ps -axo", Reply(0, "  4242 /Users/example/.cargo/bin/cargo test\n"))
    processes.reply("lsof", Reply(0, effect=missing))

    assert run_script("sweep-rust-caches") == 1

    assert all(path.exists() for path in kept)
    assert lines(capsys)[0] == "group/a: skipped, lsof could not be run, so a running build can't be ruled out"


def test_a_running_cargo_whose_directory_lsof_does_not_give_sweeps_nothing_and_one_that_has_gone_is_ignored(world: World, processes: FakeProcesses, run_script: RunScript, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch) -> None:
    kept = unit(world.repo("group/a") / "tmp" / "target" / "debug", "old", OLD, days=10)
    alive: dict[int, type[Exception] | None] = {4242: None, 4243: ProcessLookupError, 4244: PermissionError}

    def kill(pid: int, signal: int) -> None:
        if alive[pid]:
            raise alive[pid]

    monkeypatch.setattr(os, "kill", kill)

    processes_running(processes, ps="  4243 cargo build\n", lsof="")
    assert run_script("sweep-rust-caches") == 0
    assert not any(path.exists() for path in kept)
    lines(capsys)

    kept = unit(world.repo("group/b") / "tmp" / "target" / "debug", "old", OLD, days=10)
    for ps, why in ("  4242 cargo test\n", "process 4242"), ("  4244 cargo test\n", "process 4244"):
        processes_running(processes, ps=ps, lsof="")
        assert run_script("sweep-rust-caches") == 1
        assert lines(capsys)[1] == f"group/b: skipped, the working directory of {why} could not be read, so a running build can't be ruled out"
        assert all(path.exists() for path in kept)


def test_a_process_list_that_cannot_be_read_sweeps_nothing(world: World, processes: FakeProcesses, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    kept = unit(world.repo("group/a") / "tmp" / "target" / "debug", "old", OLD, days=10)

    def broken() -> None:
        raise FileNotFoundError("ps")

    processes.reply("ps -axo", Reply(0, effect=broken))

    assert run_script("sweep-rust-caches") == 1

    assert all(path.exists() for path in kept)
    assert lines(capsys)[0] == "group/a: skipped, the process list could not be read, so a running build can't be ruled out"


def test_the_busy_check_comes_just_before_each_repo_is_swept(world: World, processes: FakeProcesses, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    first  = unit(world.repo("group/a") / "tmp" / "target" / "debug", "old", OLD, days=10)
    second = unit(world.repo("group/b") / "tmp" / "target" / "debug", "old", OLD, days=10)
    world.repo("group/c")
    asked  = []

    def start_a_build() -> None:
        asked.append(1)

    processes.reply("ps -axo", Reply(0, "  4242 cargo build\n", effect=start_a_build))
    processes.reply("lsof", Reply(0, f"p4242\nn{world.root / 'group' / 'b'}\n"))

    assert run_script("sweep-rust-caches") == 0

    assert len(asked) == 2
    assert not any(path.exists() for path in first)
    assert all(path.exists() for path in second)
    assert lines(capsys)[:2] == ["group/a: freed 0 B", "group/b: skipped, cargo is running in it"]


def test_clippy_and_rustdoc_count_as_builds(world: World, processes: FakeProcesses, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    repo = world.repo("group/a")
    kept = unit(repo / "tmp" / "target" / "debug", "old", OLD, days=10)
    processes_running(processes, ps="  1 /x/cargo-clippy\n  2 /x/clippy-driver\n  3 /x/rustdoc\n", lsof=f"p1\nn{repo}\np2\nn/x\np3\nn/x\n")

    assert run_script("sweep-rust-caches") == 0

    assert all(path.exists() for path in kept)


def test_the_target_directory_is_the_one_cargo_is_configured_with(world: World, processes: FakeProcesses, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    default   = world.repo("group/default", config=None)
    named     = world.repo("group/named",   config='[build]\ntarget-dir = "out/cache"\n')
    old_style = world.repo("group/older",   config=None)
    broken    = world.repo("group/broken",  config="[build\n")
    other     = world.repo("group/other",   config="[build]\ntarget-dir = 7\n")
    write(old_style / ".cargo" / "config", 0).write_text('[build]\ntarget-dir = "legacy"\n', encoding="utf-8")

    targets = [default / "target", named / "out" / "cache", old_style / "legacy", broken / "target", other / "target"]
    stale   = [path for target in targets for path in unit(target / "debug", "old", OLD, days=10)]

    assert run_script("sweep-rust-caches") == 0

    assert not any(path.exists() for path in stale)
    assert [line.split(":")[0] for line in lines(capsys)[:-1]] == ["group/broken", "group/default", "group/named", "group/older", "group/other"]


def test_a_repo_with_no_cache_is_skipped(world: World, processes: FakeProcesses, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    world.repo("group/empty")

    assert run_script("sweep-rust-caches") == 0

    assert lines(capsys) == [
        f"group/empty: skipped, no build cache at {world.root / 'group' / 'empty' / 'tmp' / 'target'}",
        "total: freed 0 B",
    ]


def test_a_target_directory_that_is_the_repo_or_outside_it_or_a_link_is_never_swept(world: World, processes: FakeProcesses, run_script: RunScript, capsys: pytest.CaptureFixture[str], tmp_path: Path) -> None:
    elsewhere = (tmp_path / "elsewhere").resolve()
    precious  = [path for target in (elsewhere, world.root / "group" / "sibling") for path in (*unit(target / "debug", "old", OLD, days=10), write(target / "debug" / "incremental" / "x", 0), write(target / "llvm-cov-target" / "y", 0))]
    escaping  = {
        "group/dot":      ".",
        "group/dotdot":   "..",
        "group/sibling2": "../sibling",
        "group/absolute": str(elsewhere),
        "group/sneaky":   "tmp/../../sibling",
        "group/linked":   "tmp/linked",
        "group/via-link": "tmp/dir-link/target",
    }
    repos = {name: world.repo(name, config=f'build.target-dir = "{target}"\n') for name, target in escaping.items()}
    write(repos["group/dot"] / "src" / "main.rs", 0)
    (repos["group/linked"] / "tmp").mkdir()
    (repos["group/linked"] / "tmp" / "linked").symlink_to(elsewhere)
    (repos["group/via-link"] / "tmp").mkdir()
    (repos["group/via-link"] / "tmp" / "dir-link").symlink_to(elsewhere.parent)

    assert run_script("sweep-rust-caches") == 0

    assert all(path.exists() for path in precious)
    assert (repos["group/dot"] / "src" / "main.rs").exists()
    out = lines(capsys)[:-1]
    assert [line.split(":")[0] for line in out] == sorted(escaping)
    assert all("skipped, its target directory" in line and "is a link, or not a directory inside the repo" in line for line in out)


def test_repos_are_found_by_a_cargo_toml_and_a_git_directory_and_not_inside_each_other_or_in_hidden_and_build_directories(world: World, processes: FakeProcesses, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    world.repo("top", config=None)
    world.repo("one/two/three/deep", config=None)
    world.repo("one/two/three/four/too-deep", config=None)
    world.repo("top/tmp/inner", config=None)
    world.repo("top/nested", config=None)
    world.repo(".hidden/repo", config=None)
    world.repo("node_modules/pkg", config=None)
    world.repo("z_archive/old", config=None)
    (world.root / "no-git").mkdir()
    (world.root / "no-git" / "Cargo.toml").write_text("", encoding="utf-8")
    (world.root / "a-file").write_text("", encoding="utf-8")
    (world.root / "link").symlink_to(world.root / "top")

    assert run_script("sweep-rust-caches", **{"dry-run": "true"}) == 0

    assert [line.split(":")[0] for line in lines(capsys)[:-1]] == ["one/two/three/deep", "top"]


def test_a_root_argument_names_where_to_look_and_no_repo_is_said_so(world: World, processes: FakeProcesses, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    repo = world.repo("elsewhere/only")
    gone = unit(repo / "tmp" / "target" / "debug", "old", OLD, days=10)

    assert run_script("sweep-rust-caches", root=str(world.root / "elsewhere")) == 0
    assert lines(capsys) == ["only: freed 0 B", "total: freed 0 B"]
    assert not any(path.exists() for path in gone)

    assert run_script("sweep-rust-caches", root=str(world.root / "group")) == 0
    assert lines(capsys) == [f"no Rust repos found under {world.root / 'group'}"]


def test_a_repo_that_is_the_root_is_named_by_its_directory(world: World, processes: FakeProcesses, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    repo = world.repo("solo")

    assert run_script("sweep-rust-caches", root=str(repo)) == 0
    assert lines(capsys) == ["solo: skipped, no build cache at " + str(repo / "tmp" / "target"), "total: freed 0 B"]


def test_without_a_macrospace_the_microspace_itself_is_searched(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, processes: FakeProcesses, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    repo = World((tmp_path / "plain").resolve()).repo("sub/r", config=None)
    monkeypatch.setenv("MICA_MICROSPACE_ROOT", str(tmp_path / "plain" / "sub"))

    # tmp_path lies inside this checkout's own macrospace, which must not be swept by a test
    real = Path.is_dir
    monkeypatch.setattr(Path, "is_dir", lambda self: False if self.name == ".macrospace" else real(self))

    assert run_script("sweep-rust-caches") == 0
    assert lines(capsys)[0] == f"r: skipped, no build cache at {repo / 'target'}"


def test_what_cannot_be_deleted_is_listed_and_fails_the_run(world: World, processes: FakeProcesses, run_script: RunScript, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    target = world.repo("group/a") / "tmp" / "target"
    write(target / "debug" / "incremental" / "x", MEG)
    stale = unit(target / "debug", "old", OLD, days=10)

    def refuse(path: Path, *rest: object) -> None:
        raise PermissionError(13, "Permission denied")

    monkeypatch.setattr(shutil, "rmtree", refuse)
    monkeypatch.setattr(Path, "unlink", refuse)

    assert run_script("sweep-rust-caches") == 1

    out = lines(capsys)
    assert out[0] == "group/a: freed 0 B"
    assert out[2] == "could not delete:"
    assert f"{target / 'debug' / 'incremental'}: Permission denied" in out
    assert f"{stale[0]}: Permission denied" in out
    assert all(path.exists() for path in stale)


def test_a_tree_holding_an_agent_package_is_kept_and_reported_and_the_rest_is_swept(agent_packages: None, world: World, processes: FakeProcesses, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    target   = world.repo("group/a") / "tmp" / "target"
    debug    = target / "debug"
    old      = write(debug / "incremental" / "x" / "data", MEG)
    stale    = unit(debug, "old", OLD, days=10)
    held     = unit(debug, "held", MIX, days=10)
    inside   = write(held[3] / "moved" / "Owner.AGNT" / "agent.json", 5, days=10)
    coverage = write(target / "llvm-cov-target" / "docs" / "y.agnt" / "agent.json", 5)
    age(held[3], 10)

    assert run_script("sweep-rust-caches") == 0

    assert not old.exists()
    assert not any(path.exists() for path in stale)
    assert inside.exists()
    assert coverage.exists()
    assert lines(capsys) == [
        "group/a: freed 1.0 MB (incremental 1.0 MB)",
        "total: freed 1.0 MB",
        "kept, a tree holds an agent package:",
        f"{target / 'llvm-cov-target'}: holds {listed(coverage.parent)}",
        f"{held[3]}: holds {listed(inside.parent)}",
    ]


def test_an_agent_package_behind_a_link_is_not_looked_into(agent_packages: None, world: World, processes: FakeProcesses, run_script: RunScript, capsys: pytest.CaptureFixture[str], tmp_path: Path) -> None:
    target  = world.repo("group/a") / "tmp" / "target"
    outside = write(tmp_path / "elsewhere" / "p.agnt" / "agent.json", 5)
    (target / "debug" / "incremental").mkdir(parents=True)
    (target / "debug" / "incremental" / "link").symlink_to(outside.parent.parent)

    assert run_script("sweep-rust-caches") == 0

    assert not (target / "debug" / "incremental").exists()
    assert outside.exists()
    assert "kept" not in capsys.readouterr().out


def test_a_symlink_in_a_cache_is_removed_and_never_followed(world: World, processes: FakeProcesses, run_script: RunScript, tmp_path: Path) -> None:
    debug   = world.repo("group/a") / "tmp" / "target" / "debug"
    outside = tmp_path / "outside"
    write(outside / "precious", 0)
    (debug / "deps").mkdir(parents=True)
    (debug / ".fingerprint").mkdir()
    (debug / "deps" / f"libold-{OLD}.dylib").symlink_to(outside)
    (debug / "incremental").symlink_to(outside)
    age(debug / "deps" / f"libold-{OLD}.dylib", 10)

    assert run_script("sweep-rust-caches") == 0

    assert (outside / "precious").exists()
    assert not (debug / "deps" / f"libold-{OLD}.dylib").is_symlink()
    assert not (debug / "incremental").is_symlink()


def test_a_symlinked_profile_directory_is_not_swept(world: World, processes: FakeProcesses, run_script: RunScript, tmp_path: Path) -> None:
    target  = world.repo("group/a") / "tmp" / "target"
    outside = tmp_path / "outside" / "debug"
    stale   = unit(outside, "old", OLD, days=10)
    target.mkdir(parents=True)
    (target / "debug").symlink_to(outside)
    (target / "plain-file").write_text("", encoding="utf-8")

    assert run_script("sweep-rust-caches") == 0

    assert all(path.exists() for path in stale)


def test_no_link_on_the_way_leads_a_delete_out_of_the_target(world: World, processes: FakeProcesses, run_script: RunScript, capsys: pytest.CaptureFixture[str], tmp_path: Path) -> None:
    target  = world.repo("group/a") / "tmp" / "target"
    outside = tmp_path / "outside"
    kept    = [
        *unit(outside / "debug", "old", OLD, days=10),
        write(outside / "debug" / "incremental" / "x", 0),
        write(outside / "debug" / "incremental" / "x", 0).parent,
        write(outside / "triple" / "debug" / "incremental" / "x", 0),
        write(outside / "deps" / f"libold-{BIG}.rlib", 0, days=10),
    ]
    (target / "real").mkdir(parents=True)
    (target / "debug").symlink_to(outside / "debug")
    (target / "real" / "debug").symlink_to(outside / "debug")
    (target / "triple").symlink_to(outside / "triple")
    (target / "mixed" / "debug").mkdir(parents=True)
    (target / "mixed" / "debug" / ".fingerprint").mkdir()
    (target / "mixed" / "debug" / "deps").symlink_to(outside / "deps")

    assert run_script("sweep-rust-caches") == 1

    assert all(path.exists() for path in kept)
    assert lines(capsys)[-2:] == ["could not delete:", f"{target / 'mixed' / 'debug' / 'deps' / f'libold-{BIG}.rlib'}: a link on the way to it"]


def test_a_crate_whose_files_are_untouched_is_stale_however_its_directories_were_read(world: World, processes: FakeProcesses, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    debug = world.repo("group/a") / "tmp" / "target" / "debug"
    stale = unit(debug, "old", OLD, days=10)
    used  = unit(debug, "new", NEW, days=10)
    long_ago = time.time() - 10 * DAY
    for directory in (stale[2], stale[3], used[2], used[3], debug / "deps", debug / ".fingerprint", debug / "build"):
        os.utime(directory, (time.time(), long_ago))
    os.utime(used[0], (time.time(), long_ago))

    for dry_run in ("true", "true", "false"):
        assert run_script("sweep-rust-caches", **{"dry-run": dry_run}) == 0
        capsys.readouterr()

    assert not any(path.exists() for path in stale)
    assert all(path.exists() for path in used)


def test_a_root_outside_the_macrospace_is_refused(world: World, processes: FakeProcesses, run_script: RunScript, capsys: pytest.CaptureFixture[str], tmp_path: Path) -> None:
    kept = unit(world.repo("group/a") / "tmp" / "target" / "debug", "old", OLD, days=10)

    for root in (tmp_path, world.root.parent, "/"):
        assert run_script("sweep-rust-caches", root=str(root)) == 1
        assert lines(capsys) == [f"ERROR: {Path(root).resolve()} is outside {world.root}, where this script looks for repos; nothing was swept"]

    assert all(path.exists() for path in kept)


def test_the_sizes_read_in_bytes_kilobytes_megabytes_and_gigabytes(world: World, processes: FakeProcesses, run_script: RunScript, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch) -> None:
    target = world.repo("group/a") / "tmp" / "target"
    write(target / "debug" / "incremental" / "x", 20_000)

    assert run_script("sweep-rust-caches", **{"dry-run": "true"}) == 0
    assert lines(capsys)[0] == "group/a: would free 20.5 KB (incremental 20.5 KB)"

    class Huge:
        st_blocks = 3_000_000_000 // 512
        st_atime  = 0.0
        st_mtime  = 0.0

    real = Path.lstat
    monkeypatch.setattr(Path, "lstat", lambda self: Huge() if self.name == "x" else real(self))

    assert run_script("sweep-rust-caches", **{"dry-run": "true"}) == 0
    assert lines(capsys)[0].startswith("group/a: would free 3.0 GB")


def test_a_repos_worktrees_are_swept_each_on_its_own_and_other_directories_in_worktrees_are_not(world: World, processes: FakeProcesses, run_script: RunScript, capsys: pytest.CaptureFixture[str], tmp_path: Path) -> None:
    repo  = world.repo("group/a")
    one   = world.repo("group/a/worktrees/w1")
    two   = world.repo("group/a/worktrees/w2")
    world.repo("group/a/worktrees/z_archive/old")
    world.repo("group/a/worktrees/.hidden")
    (repo / "worktrees" / "empty").mkdir()
    (repo / "worktrees" / "a-file").write_text("", encoding="utf-8")
    (repo / "worktrees" / "link").symlink_to(one)
    old = {each: unit(each / "tmp" / "target" / "debug", "old", OLD, days=10, size=MEG) for each in (repo, one, two)}
    processes_running(processes)

    assert run_script("sweep-rust-caches", **{"dry-run": "true"}) == 0

    assert lines(capsys) == [
        "group/a: would free 1.0 MB (stale crates 1.0 MB)",
        "group/a/worktrees/w1: would free 1.0 MB (stale crates 1.0 MB)",
        "group/a/worktrees/w2: would free 1.0 MB (stale crates 1.0 MB)",
        "total: would free 3.0 MB",
    ]
    assert all(path.exists() for paths in old.values() for path in paths)

    assert run_script("sweep-rust-caches") == 0

    assert not any(path.exists() for paths in old.values() for path in paths)


def test_a_worktrees_folder_that_is_a_link_is_not_entered(world: World, processes: FakeProcesses, run_script: RunScript, capsys: pytest.CaptureFixture[str], tmp_path: Path) -> None:
    repo    = world.repo("group/a")
    outside = tmp_path / "elsewhere"
    (outside / "w1").mkdir(parents=True)
    (outside / "w1" / "Cargo.toml").write_text("", encoding="utf-8")
    (outside / "w1" / ".git").write_text("", encoding="utf-8")
    (repo / "worktrees").symlink_to(outside)
    processes_running(processes)

    assert run_script("sweep-rust-caches", **{"dry-run": "true"}) == 0

    assert [line.split(":")[0] for line in lines(capsys)[:-1]] == ["group/a"]


def test_a_build_in_one_worktree_skips_it_and_its_repo_and_not_the_other_worktrees(world: World, processes: FakeProcesses, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    repo = world.repo("group/a")
    one  = world.repo("group/a/worktrees/w1")
    two  = world.repo("group/a/worktrees/w2")
    kept = unit(one / "tmp" / "target" / "debug", "old", OLD, days=10) + unit(repo / "tmp" / "target" / "debug", "old", OLD, days=10)
    gone = unit(two / "tmp" / "target" / "debug", "old", OLD, days=10)
    processes_running(processes, ps="  4242 /Users/example/.cargo/bin/cargo build\n", lsof=f"p4242\nn{one / 'src'}\n")

    assert run_script("sweep-rust-caches") == 0

    assert all(path.exists() for path in kept)
    assert not any(path.exists() for path in gone)
    assert lines(capsys) == [
        "group/a: skipped, cargo is running in it",
        "group/a/worktrees/w1: skipped, cargo is running in it",
        "group/a/worktrees/w2: freed 0 B",
        "total: freed 0 B",
    ]


def test_a_build_in_the_main_repo_leaves_its_worktrees_to_be_swept(world: World, processes: FakeProcesses, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    repo = world.repo("group/a")
    one  = world.repo("group/a/worktrees/w1")
    gone = unit(one / "tmp" / "target" / "debug", "old", OLD, days=10)
    unit(repo / "tmp" / "target" / "debug", "old", OLD, days=10)
    processes_running(processes, ps="  4242 /Users/example/.cargo/bin/cargo build\n", lsof=f"p4242\nn{repo / 'src'}\n")

    assert run_script("sweep-rust-caches") == 0

    assert not any(path.exists() for path in gone)
    assert lines(capsys)[0] == "group/a: skipped, cargo is running in it"
