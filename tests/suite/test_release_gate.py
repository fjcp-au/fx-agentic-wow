import json

from collections.abc import Callable
from pathlib         import Path

import pytest

from conftest       import RunScript
from fake_processes import FakeProcesses, Reply


@pytest.fixture
def space(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """
    A repo root, with the cwd somewhere else: the script must go by MICA_MICROSPACE_ROOT
    """
    root = tmp_path / "repo"
    (root / ".microspace").mkdir(parents=True)
    other = tmp_path / "elsewhere"
    other.mkdir()
    monkeypatch.setenv("MICA_MICROSPACE_ROOT", str(root))
    monkeypatch.chdir(other)
    return root


def configure(space: Path, text: str = "") -> None:
    (space / ".microspace" / "release-gate.toml").write_text(text, encoding="utf-8")


def log_path(space: Path) -> Path:
    return (space / "tmp" / "release-gate.log").resolve()


def workspace(space: Path, processes: FakeProcesses, **packages: list[str]) -> None:
    """
    Each package lives in crates/<name> and depends on the workspace packages listed, plus one outside it
    """
    metadata = {
        "workspace_root": str(space),
        "packages": [
            {
                "name":          name,
                "manifest_path": str(space / "crates" / name / "Cargo.toml"),
                "dependencies":  [{"name": each} for each in [*depends_on, "serde"]],
            }
            for name, depends_on in packages.items()
        ],
    }
    processes.reply("cargo metadata", Reply(0, json.dumps(metadata) + "\n"))


def changes(processes: FakeProcesses, tag: str, *working: str, committed: tuple[str, ...] | None = None, untracked: tuple[str, ...] = ()) -> None:
    processes.reply("git describe", Reply(0, f"{tag}\n"))
    processes.reply(f"git diff --name-only {tag}..HEAD", Reply(0, "".join(f"{path}\n" for path in (working if committed is None else committed))))
    processes.reply("git diff --name-only", Reply(0, "".join(f"{path}\n" for path in working)))
    processes.reply("git ls-files", Reply(0, "".join(f"{path}\n" for path in untracked)))


def nextest(processes: FakeProcesses) -> list[str]:
    return processes.ran("nextest run")[-1]


def quick(*selection: str, before: tuple[str, ...] = (), profile: str = "ci") -> list[str]:
    return ["cargo", "nextest", "run", "--profile", profile, *before, *selection]


def test_a_passing_full_gate_returns_a_short_summary(space: Path, processes: FakeProcesses, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    configure(space)
    processes.reply("llvm-cov nextest", Reply.from_fixture("llvm-cov-passing.log", 0))

    assert run_script("release-gate", mode="full", **{"min-lines": "10"}) == 0

    out = capsys.readouterr().out
    assert out.splitlines() == [
        "release gate PASSED (full; line coverage >= 10%)",
        "tested: the whole workspace, under coverage",
        "Summary [   0.018s] 1 test run: 1 passed, 0 skipped",
        "coverage: lines 66.67% (1 of 3 missed), functions 66.67% (1 of 3 missed), regions 66.67% (4 of 12 missed)",
        f"full log: {log_path(space)} (read-file or grep it)",
    ]
    assert len(out) < 1000


def test_every_command_runs_in_the_repo_root_and_the_full_output_goes_to_the_log(space: Path, processes: FakeProcesses, run_script: RunScript) -> None:
    configure(space)
    processes.reply("llvm-cov nextest", Reply.from_fixture("llvm-cov-passing.log", 0))

    run_script("release-gate", mode="full", **{"min-lines": "10"})

    assert processes.cwds == [space]
    assert processes.commands == [["cargo", "llvm-cov", "nextest", "--workspace", "--profile", "ci", "--summary-only", "--fail-under-lines=10"]]
    assert "PASS [   0.017s] (1/1) probe tests::passes" in log_path(space).read_text(encoding="utf-8")


@pytest.mark.parametrize("mode", ["full", "quick"])
def test_every_command_runs_without_the_incremental_cache(space: Path, processes: FakeProcesses, run_script: RunScript, monkeypatch: pytest.MonkeyPatch, mode: str) -> None:
    monkeypatch.setenv("CARGO_INCREMENTAL", "1")
    configure(space)
    workspace(space, processes, a=[])
    changes(processes, "v1.2.3", "crates/a/src/lib.rs")
    processes.reply("nextest", Reply.from_fixture("llvm-cov-passing.log", 0))

    run_script("release-gate", mode=mode)

    assert any(command[0] == "cargo" for command in processes.commands)
    assert all(env["CARGO_INCREMENTAL"] == "0" for env in processes.envs)


def test_the_full_floor_comes_from_the_config_and_the_argument_beats_it(space: Path, processes: FakeProcesses, run_script: RunScript) -> None:
    configure(space)
    run_script("release-gate", mode="full")
    configure(space, "min-lines = 96\n")
    run_script("release-gate", mode="full")
    run_script("release-gate", mode="full", **{"min-lines": "50"})

    assert [command[-1] for command in processes.commands] == ["--fail-under-lines=95", "--fail-under-lines=96", "--fail-under-lines=50"]


def test_extra_full_arguments_go_before_the_floor(space: Path, processes: FakeProcesses, run_script: RunScript) -> None:
    configure(space, 'full-args = ["--ignore-filename-regex", "testkit"]\n')

    run_script("release-gate", mode="full")

    assert processes.commands[0][-4:] == ["--summary-only", "--ignore-filename-regex", "testkit", "--fail-under-lines=95"]


def test_a_failing_test_is_named_with_its_first_lines(space: Path, processes: FakeProcesses, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    configure(space)
    processes.reply("llvm-cov nextest", Reply.from_fixture("nextest-failing.log", 100))

    assert run_script("release-gate", mode="full") == 100

    assert capsys.readouterr().out.splitlines()[:6] == [
        "release gate FAILED (full; exit 100)",
        "tested: the whole workspace, under coverage",
        "Summary [  30.031s] 4 tests run: 1 passed, 2 failed, 1 timed out, 0 skipped",
        "3 failed:",
        "FAIL probe tests::fails_panic",
        "    panicked at src/lib.rs:5:61:",
    ]


def test_the_coverage_floor_is_named_since_llvm_cov_says_nothing(space: Path, processes: FakeProcesses, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    configure(space)
    processes.reply("llvm-cov nextest", Reply.from_fixture("llvm-cov-below-floor.log", 1))

    assert run_script("release-gate", mode="full") == 1
    assert "line coverage 66.67% is below the 95% floor" in capsys.readouterr().out.splitlines()


def test_quick_is_the_default_and_tests_the_packages_changed_since_the_tag(space: Path, processes: FakeProcesses, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    configure(space)
    workspace(space, processes, a=[], b=["a"], c=[])
    changes(processes, "v1.2.3", "crates/a/src/lib.rs", "docs/x.md")
    processes.reply("nextest run", Reply.from_fixture("llvm-cov-passing.log", 0))

    assert run_script("release-gate") == 0

    assert [command[:3] for command in processes.commands] == [["git", "describe", "--tags"], ["git", "diff", "--name-only"], ["cargo", "metadata", "--no-deps"], ["cargo", "nextest", "run"]]
    assert nextest(processes) == quick("-p", "a")
    assert capsys.readouterr().out.splitlines() == [
        "release gate PASSED (quick; no coverage floor)",
        "tested: a (changed since v1.2.3)",
        "Summary [   0.018s] 1 test run: 1 passed, 0 skipped",
        f"full log: {log_path(space)} (read-file or grep it)",
    ]


def test_dependents_are_followed_transitively_when_the_config_asks(space: Path, processes: FakeProcesses, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    configure(space, 'dependents = "metadata"\n')
    workspace(space, processes, base=[], mid=["base"], top=["mid"], other=[])
    changes(processes, "v1.0.0", "crates/base/src/lib.rs")

    run_script("release-gate")

    assert nextest(processes) == quick("-p", "base", "-p", "mid", "-p", "top")
    assert "tested: base, mid, top (changed since v1.0.0, with their dependents)" in capsys.readouterr().out.splitlines()


def test_a_changed_package_never_pulls_in_what_it_depends_on(space: Path, processes: FakeProcesses, run_script: RunScript) -> None:
    configure(space, 'dependents = "metadata"\n')
    workspace(space, processes, base=[], top=["base"], other=[])
    changes(processes, "v1.0.0", "crates/top/src/lib.rs")

    run_script("release-gate")

    assert nextest(processes) == quick("-p", "top")


def test_without_the_dependents_setting_only_the_changed_packages_run(space: Path, processes: FakeProcesses, run_script: RunScript) -> None:
    configure(space)
    workspace(space, processes, base=[], top=["base"], other=[])
    changes(processes, "v1.0.0", "crates/base/src/lib.rs")

    run_script("release-gate")

    assert nextest(processes) == quick("-p", "base")


def test_when_every_package_is_selected_the_workspace_is_named(space: Path, processes: FakeProcesses, run_script: RunScript) -> None:
    configure(space, 'dependents = "metadata"\n')
    workspace(space, processes, base=[], top=["base"])
    changes(processes, "v1.0.0", "crates/base/src/lib.rs")

    run_script("release-gate")

    assert nextest(processes) == quick("--workspace")


def test_quick_names_a_failing_test(space: Path, processes: FakeProcesses, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    configure(space)
    workspace(space, processes, a=[])
    changes(processes, "v1.0.0", "crates/a/src/lib.rs")
    processes.reply("nextest run", Reply.from_fixture("nextest-failing.log", 100))

    assert run_script("release-gate", mode="quick") == 100

    lines = capsys.readouterr().out.splitlines()
    assert lines[:3] == [
        "release gate FAILED (quick; exit 100)",
        "tested: a (changed since v1.0.0)",
        "Summary [  30.031s] 4 tests run: 1 passed, 2 failed, 1 timed out, 0 skipped",
    ]
    assert "FAIL probe tests::fails_panic" in lines


def test_quick_with_no_changed_package_and_no_filter_runs_no_tests_and_says_so(space: Path, processes: FakeProcesses, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    configure(space)
    workspace(space, processes, a=[])
    changes(processes, "v1.0.0", "README.md", "docs/design.md")

    assert run_script("release-gate") == 0

    assert capsys.readouterr().out.splitlines()[0] == (
        "release gate PASSED (quick; nothing to test): no package changed since v1.0.0 (nor depends on one that did) and no filter was given, so no tests ran"
    )
    assert not processes.ran("nextest")


def test_a_filter_narrows_the_changed_packages(space: Path, processes: FakeProcesses, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    configure(space)
    workspace(space, processes, a=[], b=[])
    changes(processes, "v1.0.0", "crates/b/src/lib.rs")

    run_script("release-gate", filter="test(check_data)")

    assert nextest(processes) == quick("-p", "b", "-E", "test(check_data)")
    assert "tested: b (changed since v1.0.0), narrowed by the filter 'test(check_data)'" in capsys.readouterr().out.splitlines()


def test_a_filter_with_no_changed_package_runs_over_the_workspace(space: Path, processes: FakeProcesses, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    configure(space)
    workspace(space, processes, a=[])
    changes(processes, "v1.0.0", "README.md")

    run_script("release-gate", filter="test(x)")

    assert nextest(processes) == quick("--workspace", "-E", "test(x)")
    assert "tested: the whole workspace, narrowed by the filter 'test(x)'" in capsys.readouterr().out.splitlines()


@pytest.mark.parametrize(("given", "used"), [("serve", "test(~serve)"), ("test(~serve)", "test(~serve)"), ("binary(cli)", "binary(cli)")])
def test_a_plain_filter_is_a_test_name_substring_when_the_config_says_so(space: Path, processes: FakeProcesses, run_script: RunScript, given: str, used: str) -> None:
    configure(space, "filter-substring = true\n")
    workspace(space, processes, a=[])
    changes(processes, "v1.0.0", "crates/a/src/lib.rs")

    run_script("release-gate", filter=given)

    assert nextest(processes)[-2:] == ["-E", used]


def test_a_plain_filter_is_left_alone_by_default(space: Path, processes: FakeProcesses, run_script: RunScript) -> None:
    configure(space)
    workspace(space, processes, a=[])
    changes(processes, "v1.0.0", "crates/a/src/lib.rs")

    run_script("release-gate", filter="serve")

    assert nextest(processes)[-2:] == ["-E", "serve"]


@pytest.mark.parametrize("file", ["Cargo.toml", "Cargo.lock"])
def test_a_workspace_wide_file_tests_every_package(space: Path, processes: FakeProcesses, run_script: RunScript, capsys: pytest.CaptureFixture[str], file: str) -> None:
    configure(space)
    workspace(space, processes, a=[], b=[])
    changes(processes, "v1.0.0", file)

    run_script("release-gate")

    assert nextest(processes) == quick("--workspace")
    assert f"tested: the whole workspace ({file} changed since v1.0.0)" in capsys.readouterr().out.splitlines()


def test_the_workspace_wide_files_are_the_configs_exact_names_and_directories(space: Path, processes: FakeProcesses, run_script: RunScript) -> None:
    configure(space, 'workspace-wide = ["rust-toolchain.toml", ".cargo/"]\n')
    workspace(space, processes, a=[], b=[])

    changes(processes, "v1.0.0", "Cargo.lock", "rust-toolchain")
    run_script("release-gate")
    assert not processes.ran("nextest")

    changes(processes, "v1.0.0", ".cargo/config.toml")
    run_script("release-gate")
    assert nextest(processes) == quick("--workspace")

    processes.commands.clear()
    changes(processes, "v1.0.0", "rust-toolchain.toml")
    run_script("release-gate")
    assert nextest(processes) == quick("--workspace")


def test_with_no_tag_every_package_is_tested_and_nothing_else_is_asked(space: Path, processes: FakeProcesses, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    configure(space)
    processes.reply("git describe", Reply(128, "fatal: No names found\n"))

    run_script("release-gate")

    assert [command[0] for command in processes.commands] == ["git", "cargo"]
    assert nextest(processes) == quick("--workspace")
    assert "tested: the whole workspace (no v* tag to compare with)" in capsys.readouterr().out.splitlines()


def test_a_blank_tag_is_no_tag(space: Path, processes: FakeProcesses, run_script: RunScript) -> None:
    configure(space)
    processes.reply("git describe", Reply(0, "\n"))

    run_script("release-gate")

    assert nextest(processes) == quick("--workspace")


@pytest.mark.parametrize(("changes_setting", "diff_against"), [("committed", "v1.0.0..HEAD"), ("working-tree", "v1.0.0")])
def test_changes_are_the_committed_ones_or_the_working_tree_against_the_tag(space: Path, processes: FakeProcesses, run_script: RunScript, changes_setting: str, diff_against: str) -> None:
    configure(space, f'changes = "{changes_setting}"\n')
    workspace(space, processes, a=[], b=[])
    changes(processes, "v1.0.0", "crates/a/src/lib.rs", committed=("crates/b/src/lib.rs",))

    run_script("release-gate")

    assert ["git", "diff", "--name-only", diff_against] in processes.commands
    assert nextest(processes) == quick("-p", "b" if changes_setting == "committed" else "a")


def test_untracked_files_count_when_the_config_says_so(space: Path, processes: FakeProcesses, run_script: RunScript) -> None:
    configure(space, "untracked = true\n")
    workspace(space, processes, a=[], b=[])
    changes(processes, "v1.0.0", "crates/a/src/lib.rs", untracked=("crates/b/tests/new.rs", "crates/a/src/lib.rs"))

    run_script("release-gate")

    assert ["git", "ls-files", "--others", "--exclude-standard"] in processes.commands
    assert nextest(processes) == quick("--workspace")


def test_untracked_files_are_not_asked_for_by_default(space: Path, processes: FakeProcesses, run_script: RunScript) -> None:
    configure(space)
    workspace(space, processes, a=[], b=[])
    changes(processes, "v1.0.0", "crates/a/src/lib.rs", untracked=("crates/b/tests/new.rs",))

    run_script("release-gate")

    assert not processes.ran("ls-files")
    assert nextest(processes) == quick("-p", "a")


@pytest.mark.parametrize("failing", ["git diff", "git ls-files"])
def test_when_git_cannot_say_what_changed_every_package_is_tested(space: Path, processes: FakeProcesses, run_script: RunScript, capsys: pytest.CaptureFixture[str], failing: str) -> None:
    configure(space, "untracked = true\n")
    workspace(space, processes, a=[], b=[])
    changes(processes, "v1.0.0", "crates/a/src/lib.rs")
    processes.override(failing, Reply(1, "fatal: nope\n"))

    run_script("release-gate")

    assert nextest(processes) == quick("--workspace")
    assert "tested: the whole workspace (git diff failed, so what changed is unknown)" in capsys.readouterr().out.splitlines()


@pytest.mark.parametrize("reply", [Reply(101, "error\n"), Reply(0, "not json\n"), Reply(0, '{"workspace_root": "/x"}\n'), Reply(0, '{"workspace_root": "/x", "packages": 3}\n')])
def test_when_cargo_cannot_say_what_the_packages_are_every_package_is_tested(space: Path, processes: FakeProcesses, run_script: RunScript, capsys: pytest.CaptureFixture[str], reply: Reply) -> None:
    configure(space)
    changes(processes, "v1.0.0", "crates/a/src/lib.rs")
    processes.reply("cargo metadata", reply)

    assert run_script("release-gate") == 0

    assert nextest(processes) == quick("--workspace")
    assert "tested: the whole workspace (cargo metadata failed, so the packages are unknown)" in capsys.readouterr().out.splitlines()


def test_files_that_never_need_a_test_run_are_ignored(space: Path, processes: FakeProcesses, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    configure(space, 'no-test-prefixes = ["docs/", ".microspace/"]\nno-test-suffixes = [".md", ".svg"]\nunowned-changes = "all"\n')
    workspace(space, processes, a=[])
    changes(processes, "v1.0.0", "docs/x.rs", ".microspace/mail/x.txt", "README.md", "crates/a/doc.svg")

    run_script("release-gate")

    assert not processes.ran("nextest")
    assert "no package changed since v1.0.0" in capsys.readouterr().out


def test_a_file_in_no_package_tests_every_package_when_the_config_says_so(space: Path, processes: FakeProcesses, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    configure(space, 'unowned-changes = "all"\nno-test-suffixes = [".md"]\n')
    workspace(space, processes, a=[], b=[])
    changes(processes, "v1.0.0", "crates/a/src/lib.rs", "deny.toml", "README.md")

    run_script("release-gate")

    assert nextest(processes) == quick("--workspace")
    assert "tested: the whole workspace (deny.toml belongs to no package)" in capsys.readouterr().out.splitlines()


def test_a_file_in_no_package_is_ignored_by_default(space: Path, processes: FakeProcesses, run_script: RunScript) -> None:
    configure(space)
    workspace(space, processes, a=[], b=[])
    changes(processes, "v1.0.0", "crates/a/src/lib.rs", "deny.toml")

    run_script("release-gate")

    assert nextest(processes) == quick("-p", "a")


def version_diff(*lines: str) -> Reply:
    return Reply(0, "".join(f"{line}\n" for line in ["--- a/Cargo.toml", "+++ b/Cargo.toml", "@@ -1 +1 @@", *lines]))


@pytest.mark.parametrize(
    ("diff", "wide"),
    [
        (version_diff('-version = "1.0.0"', '+version = "1.0.1"'),                      False),
        (version_diff('-version = "1.0.0"', '+version = "1.0.1"', '+serde = "1"'),     True),
        (version_diff('-version = "1.0.0"', '+version = "1.0.1" # bumped'),            True),
        (Reply(1, "fatal: bad revision\n"),                                           True),
    ],
)
def test_a_version_only_change_to_a_root_cargo_file_is_not_workspace_wide_when_the_config_says_so(
    space: Path, processes: FakeProcesses, run_script: RunScript, diff: Reply, wide: bool
) -> None:
    configure(space, "version-bumps-ignored = true\n")
    workspace(space, processes, a=[], b=[])
    changes(processes, "v1.0.0", "Cargo.toml")
    processes.override("git diff -U0 v1.0.0 -- Cargo.toml", diff)

    run_script("release-gate")

    assert ["git", "diff", "-U0", "v1.0.0", "--", "Cargo.toml"] in processes.commands
    assert bool(processes.ran("nextest")) == wide


def test_version_bumps_count_by_default(space: Path, processes: FakeProcesses, run_script: RunScript) -> None:
    configure(space)
    workspace(space, processes, a=[], b=[])
    changes(processes, "v1.0.0", "Cargo.lock")

    run_script("release-gate")

    assert not processes.ran("-U0")
    assert nextest(processes) == quick("--workspace")


def test_version_bumps_are_ignored_only_in_the_cargo_files(space: Path, processes: FakeProcesses, run_script: RunScript) -> None:
    configure(space, 'version-bumps-ignored = true\nworkspace-wide = ["Cargo.toml", ".cargo/"]\n')
    workspace(space, processes, a=[], b=[])
    changes(processes, "v1.0.0", ".cargo/config.toml")

    run_script("release-gate")

    assert not processes.ran("-U0")
    assert nextest(processes) == quick("--workspace")


def test_a_workspace_wide_file_counts_only_when_committed_if_the_config_says_so(space: Path, processes: FakeProcesses, run_script: RunScript) -> None:
    configure(space, "workspace-wide-committed-only = true\n")
    workspace(space, processes, a=[], b=[])

    changes(processes, "v1.0.0", "Cargo.toml", "crates/a/src/lib.rs", committed=("README.md",))
    run_script("release-gate")
    assert nextest(processes) == quick("-p", "a")

    changes(processes, "v1.0.0", "crates/a/src/lib.rs", committed=("Cargo.lock",))
    run_script("release-gate")
    assert nextest(processes) == quick("--workspace")


def test_when_the_committed_files_cannot_be_listed_the_working_tree_decides(space: Path, processes: FakeProcesses, run_script: RunScript) -> None:
    configure(space, "workspace-wide-committed-only = true\n")
    workspace(space, processes, a=[], b=[])
    changes(processes, "v1.0.0", "Cargo.toml")
    processes.override("v1.0.0..HEAD", Reply(1, "fatal\n"))

    run_script("release-gate")

    assert nextest(processes) == quick("--workspace")


def test_nextest_can_find_the_dependents_itself(space: Path, processes: FakeProcesses, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    configure(space, 'dependents = "nextest-rdeps"\nquick-args = ["--no-tests=pass"]\n')
    workspace(space, processes, a=[], b=["a"], c=[])
    changes(processes, "v1.0.0", "crates/a/src/lib.rs", "crates/c/src/lib.rs")

    run_script("release-gate")

    assert nextest(processes) == quick("--workspace", "-E", "rdeps(=a) | rdeps(=c)", before=("--no-tests=pass",))
    assert "tested: a, c (changed since v1.0.0, with their dependents)" in capsys.readouterr().out.splitlines()


def test_a_filter_narrows_the_packages_nextest_finds(space: Path, processes: FakeProcesses, run_script: RunScript) -> None:
    configure(space, 'dependents = "nextest-rdeps"\n')
    workspace(space, processes, a=[], b=["a"])
    changes(processes, "v1.0.0", "crates/a/src/lib.rs")

    run_script("release-gate", filter="test(token)")

    assert nextest(processes) == quick("--workspace", "-E", "(rdeps(=a)) & (test(token))")


def test_with_nothing_changed_the_filter_alone_applies_to_nextests_workspace(space: Path, processes: FakeProcesses, run_script: RunScript) -> None:
    configure(space, 'dependents = "nextest-rdeps"\n')
    workspace(space, processes, a=[])
    changes(processes, "v1.0.0", "README.md")

    run_script("release-gate", filter="test(token)")

    assert nextest(processes) == quick("--workspace", "-E", "test(token)")


def test_with_nextest_finding_dependents_a_whole_workspace_change_names_no_packages(space: Path, processes: FakeProcesses, run_script: RunScript) -> None:
    configure(space, 'dependents = "nextest-rdeps"\n')
    workspace(space, processes, a=[], b=[])
    changes(processes, "v1.0.0", "Cargo.lock")

    run_script("release-gate")

    assert nextest(processes) == quick("--workspace")


def test_extra_quick_arguments_go_after_the_profile(space: Path, processes: FakeProcesses, run_script: RunScript) -> None:
    configure(space, 'quick-args = ["--show-progress=none"]\n')
    workspace(space, processes, a=[], b=[])
    changes(processes, "v1.0.0", "crates/a/src/lib.rs")

    run_script("release-gate")

    assert nextest(processes) == quick("-p", "a", before=("--show-progress=none",))


def siblings_config(space: Path) -> None:
    configure(space, 'build-first = [{ name = "the core", manifest = "../core/Cargo.toml" }, { name = "the proxy", manifest = "../proxy/Cargo.toml" }]\n')
    for name in ("core", "proxy"):
        (space.parent / name).mkdir()
        (space.parent / name / "Cargo.toml").write_text("[package]\n", encoding="utf-8")


def test_siblings_are_built_first_into_the_workspace_target_dir_for_quick(space: Path, processes: FakeProcesses, run_script: RunScript) -> None:
    siblings_config(space)
    workspace(space, processes, a=[])
    changes(processes, "v1.0.0", "crates/a/src/lib.rs")

    run_script("release-gate")

    builds = processes.ran("cargo build")
    assert builds == [
        ["cargo", "build", "--manifest-path", "../core/Cargo.toml",  "--target-dir", str(space.resolve() / "tmp" / "target")],
        ["cargo", "build", "--manifest-path", "../proxy/Cargo.toml", "--target-dir", str(space.resolve() / "tmp" / "target")],
    ]
    assert processes.commands.index(builds[-1]) < processes.commands.index(nextest(processes))


def test_siblings_are_built_into_the_coverage_target_dir_for_full(space: Path, processes: FakeProcesses, run_script: RunScript) -> None:
    siblings_config(space)
    (space / ".microspace" / "release-gate.toml").write_text(
        (space / ".microspace" / "release-gate.toml").read_text(encoding="utf-8") + 'build-first-target-dir = "target"\n', encoding="utf-8"
    )

    run_script("release-gate", mode="full")

    assert [command[-1] for command in processes.ran("cargo build")] == [str(space.resolve() / "target" / "llvm-cov-target")] * 2
    assert processes.commands[-1][:3] == ["cargo", "llvm-cov", "nextest"]


def features_config(space: Path) -> None:
    siblings_config(space)
    configure(
        space,
        'build-first = [{ name = "the core", manifest = "../core/Cargo.toml", features = ["core/unix-endpoint", "core/extra"] },'
        ' { name = "the proxy", manifest = "../proxy/Cargo.toml", features = [] }]\n',
    )


def test_a_sibling_with_features_is_built_with_them_for_quick(space: Path, processes: FakeProcesses, run_script: RunScript) -> None:
    features_config(space)
    workspace(space, processes, a=[])
    changes(processes, "v1.0.0", "crates/a/src/lib.rs")

    run_script("release-gate")

    assert processes.ran("cargo build") == [
        ["cargo", "build", "--manifest-path", "../core/Cargo.toml",  "--target-dir", str(space.resolve() / "tmp" / "target"), "--features", "core/unix-endpoint,core/extra"],
        ["cargo", "build", "--manifest-path", "../proxy/Cargo.toml", "--target-dir", str(space.resolve() / "tmp" / "target")],
    ]


def test_a_sibling_with_features_is_built_with_them_for_full(space: Path, processes: FakeProcesses, run_script: RunScript) -> None:
    features_config(space)

    run_script("release-gate", mode="full")

    core, proxy = processes.ran("cargo build")
    assert core[-4:] == ["--target-dir", str(space.resolve() / "tmp" / "target" / "llvm-cov-target"), "--features", "core/unix-endpoint,core/extra"]
    assert proxy[-1] == str(space.resolve() / "tmp" / "target" / "llvm-cov-target")


def test_a_sibling_that_does_not_build_stops_the_gate(space: Path, processes: FakeProcesses, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    siblings_config(space)
    processes.reply("../proxy/Cargo.toml", Reply.from_fixture("build-error.log", 101))

    assert run_script("release-gate", mode="full") == 101

    lines = capsys.readouterr().out.splitlines()
    assert lines[0] == "release gate FAILED: the proxy did not build (exit 101)"
    assert lines[1].startswith("error[E0308]")
    assert not processes.ran("llvm-cov nextest")


def test_a_sibling_that_does_not_build_stops_a_quick_gate_too(space: Path, processes: FakeProcesses, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    siblings_config(space)
    workspace(space, processes, a=[])
    changes(processes, "v1.0.0", "crates/a/src/lib.rs")
    processes.reply("../core/Cargo.toml", Reply(101, "error\n"))

    assert run_script("release-gate") == 101

    assert capsys.readouterr().out.splitlines()[0] == "release gate FAILED: the core did not build (exit 101)"
    assert not processes.ran("nextest run")


def test_a_missing_sibling_checkout_is_refused(space: Path, processes: FakeProcesses, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    siblings_config(space)
    (space.parent / "proxy" / "Cargo.toml").unlink()

    assert run_script("release-gate", mode="full") == 1

    assert capsys.readouterr().out == "release gate FAILED: ../proxy/Cargo.toml is not checked out\n"
    assert not processes.ran("llvm-cov nextest")


def test_a_sibling_is_not_built_when_there_is_nothing_to_test(space: Path, processes: FakeProcesses, run_script: RunScript) -> None:
    siblings_config(space)
    workspace(space, processes, a=[])
    changes(processes, "v1.0.0", "README.md")

    run_script("release-gate")

    assert not processes.ran("cargo build")


def test_a_required_checkout_that_is_missing_is_refused_before_anything_runs(space: Path, processes: FakeProcesses, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    configure(space, 'require = ["../protocol/Cargo.toml"]\n')

    assert run_script("release-gate") == 1

    assert capsys.readouterr().out == "release gate FAILED: ../protocol/Cargo.toml is not checked out\n"
    assert processes.commands == []


def test_a_required_checkout_that_is_there_lets_the_gate_run(space: Path, processes: FakeProcesses, run_script: RunScript) -> None:
    configure(space, 'require = ["../protocol/Cargo.toml"]\n')
    (space.parent / "protocol").mkdir()
    (space.parent / "protocol" / "Cargo.toml").write_text("[package]\n", encoding="utf-8")

    assert run_script("release-gate", mode="full") == 0
    assert processes.ran("llvm-cov nextest")


def test_a_missing_config_is_a_plain_message(space: Path, processes: FakeProcesses, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    assert run_script("release-gate") == 1

    assert f"ERROR: {space / '.microspace' / 'release-gate.toml'} is missing" in capsys.readouterr().err
    assert processes.commands == []


@pytest.mark.parametrize(
    ("text", "message"),
    [
        ("min-lines = 101\n",                                        "min-lines must be a whole number from 0 to 100"),
        ('changes = "sometimes"\n',                                  "changes must be one of working-tree, committed"),
        ('workspace-wide = "Cargo.toml"\n',                          "workspace-wide must be a list of non-empty strings"),
        ("untracked = 1\n",                                          "untracked must be true or false"),
        ('build-first = ["x"]\n',                                    "build-first must be a list of tables"),
        ('build-first = [{ name = "x" }]\n',                         "build-first must be a list of tables"),
        ('build-first = [{ name = "x", manifest = "y", features = "f" }]\n', "build-first must be a list of tables"),
        ('build-first = [{ name = "x", manifest = "y", features = [""] }]\n', "build-first must be a list of tables"),
        ('build-first = [{ name = "x", manifest = "y", features = [1] }]\n',  "build-first must be a list of tables"),
        ('build-first = [{ name = "x", manifest = "y", other = 1 }]\n',       "build-first must be a list of tables"),
        ('build-first = [{ name = "x", manifest = "y", features = ["--config=z"] }]\n', "build-first must be a list of tables"),
        ('build-first = [{ name = "x", manifest = "y", features = ["a,b"] }]\n',        "build-first must be a list of tables"),
        ('build-first = [{ name = "x", manifest = "y", features = ["a b"] }]\n',        "build-first must be a list of tables"),
        ('build-first-target-dir = "/tmp/target"\n',                 "build-first-target-dir must be a directory relative to the repo"),
        ('build-first-target-dir = ""\n',                            "build-first-target-dir must be a directory relative to the repo"),
        ('coverage-file = "/etc/passwd"\n',                         "coverage-file must be a file below the repo"),
        ('coverage-file = "../x.md"\n',                             "coverage-file must be a file below the repo"),
        ("surprise = 1\n",                                           "has keys release-gate doesn't know: surprise"),
        ("this is not toml\n",                                       "is not valid TOML"),
    ],
)
def test_a_bad_config_is_named_in_a_plain_message(space: Path, processes: FakeProcesses, run_script: RunScript, capsys: pytest.CaptureFixture[str], text: str, message: str) -> None:
    configure(space, text)

    assert run_script("release-gate") == 1

    assert message in capsys.readouterr().err
    assert processes.commands == []


def test_an_unknown_mode_is_refused(space: Path, processes: FakeProcesses, run_script: RunScript) -> None:
    configure(space)

    assert run_script("release-gate", mode="medium") == 2
    assert processes.commands == []


SORTED = 'inside-profile = "inside"\noutside-profile = "outside"\n'

UNSORTED_REFUSAL = "call release-gate with unsandboxed: true, which runs everything as before"


def suites(*tests: str, status: str = "matches") -> str:
    cases = {name: {"kind": "test", "ignored": False, "filter-match": {"status": status}} for name in tests}
    return json.dumps({"rust-suites": {"probe": {"testcases": cases}}})


def partitioned(processes: FakeProcesses, inside: tuple[str, ...] = ("a",), outside: tuple[str, ...] = ("b",)) -> None:
    """
    What nextest lists for each profile, and for all the tests (the default filters ignored): by default a runs inside the sandbox, b outside it
    """
    processes.override("--message-format json --profile inside", Reply(0, suites(*inside)))
    processes.override("--message-format json --profile outside", Reply(0, suites(*outside)))
    processes.override("--ignore-default-filter", Reply(0, suites(*inside, *outside)))


@pytest.fixture(autouse=True)
def listed(processes: FakeProcesses) -> None:
    partitioned(processes)


def commands(processes: FakeProcesses) -> list[list[str]]:
    """
    Every command but the listing of tests
    """
    return [command for command in processes.commands if command[:3] != ["cargo", "nextest", "list"]]


def changed_a(space: Path, processes: FakeProcesses) -> None:
    workspace(space, processes, a=[], b=[])
    changes(processes, "v1.2.3", "crates/a/src/lib.rs")
    processes.reply("nextest run", Reply.from_fixture("llvm-cov-passing.log", 0))


def test_the_plain_call_refuses_a_repo_that_has_not_sorted_its_tests(space: Path, processes: FakeProcesses, run_script: RunScript, sandbox_state: Callable[[bool], None], capsys: pytest.CaptureFixture[str]) -> None:
    sandbox_state(True)
    configure(space)

    assert run_script("release-gate") == 1
    assert run_script("release-gate", mode="full") == 1

    assert capsys.readouterr().out.count(UNSORTED_REFUSAL) == 2
    assert processes.commands == []
    assert not log_path(space).exists()


def test_the_twin_runs_everything_of_a_repo_that_has_not_sorted_its_tests_as_before(space: Path, processes: FakeProcesses, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    configure(space)
    changed_a(space, processes)

    assert run_script("release-gate") == 0

    assert nextest(processes) == quick("-p", "a")
    assert capsys.readouterr().out.splitlines()[:2] == ["release gate PASSED (quick; no coverage floor)", "tested: a (changed since v1.2.3)"]


def test_the_plain_call_runs_the_inside_profile(space: Path, processes: FakeProcesses, run_script: RunScript, sandbox_state: Callable[[bool], None], capsys: pytest.CaptureFixture[str]) -> None:
    sandbox_state(True)
    configure(space, SORTED)
    changed_a(space, processes)

    assert run_script("release-gate") == 0

    assert nextest(processes) == quick("-p", "a", profile="inside")
    assert capsys.readouterr().out.splitlines()[:2] == ["release gate PASSED (quick, inside the sandbox; no coverage floor)", "tested: a (changed since v1.2.3) (nextest profile inside)"]


def test_the_twin_runs_only_the_outside_profile_in_quick_mode(space: Path, processes: FakeProcesses, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    configure(space, SORTED)
    changed_a(space, processes)

    assert run_script("release-gate", filter="test(x)") == 0

    assert [command[3:5] for command in processes.ran("nextest run")] == [["--profile", "outside"]]
    assert nextest(processes) == quick("-p", "a", "-E", "test(x)", profile="outside")
    assert capsys.readouterr().out.splitlines()[0] == "release gate PASSED (quick, outside the sandbox; no coverage floor)"


def test_a_failing_inside_run_fails_the_call(space: Path, processes: FakeProcesses, run_script: RunScript, sandbox_state: Callable[[bool], None], capsys: pytest.CaptureFixture[str]) -> None:
    sandbox_state(True)
    configure(space, SORTED)
    changed_a(space, processes)
    processes.override("nextest run", Reply.from_fixture("nextest-failing.log", 100))

    assert run_script("release-gate") == 100

    assert capsys.readouterr().out.splitlines()[0] == "release gate FAILED (quick, inside the sandbox; exit 100)"


def test_the_plain_call_says_so_when_the_repo_names_no_inside_profile(space: Path, processes: FakeProcesses, run_script: RunScript, sandbox_state: Callable[[bool], None], capsys: pytest.CaptureFixture[str]) -> None:
    sandbox_state(True)
    configure(space, 'outside-profile = "outside"\n')

    assert run_script("release-gate") == 0
    assert run_script("release-gate", mode="full") == 0

    out = capsys.readouterr().out
    assert out.count("release gate NOT RUN: nothing to run inside the sandbox: .microspace/release-gate.toml names no inside-profile, so every test of this repo runs outside the sandbox") == 2
    assert "call release-gate with unsandboxed: true" in out
    assert processes.commands == []
    assert not log_path(space).exists()


def test_the_twin_says_so_when_the_repo_names_no_outside_profile(space: Path, processes: FakeProcesses, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    configure(space, 'inside-profile = "inside"\n')

    assert run_script("release-gate") == 0
    assert run_script("release-gate", mode="full") == 0

    assert capsys.readouterr().out.count("release gate NOT RUN: nothing to run outside the sandbox: .microspace/release-gate.toml names no outside-profile, so every test of this repo runs inside the sandbox") == 2
    assert processes.commands == []
    assert not log_path(space).exists()


def test_the_twin_runs_both_profiles_in_full_mode_and_checks_the_floor_over_both(space: Path, processes: FakeProcesses, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    configure(space, SORTED + 'full-args = ["--ignore-filename-regex", "testkit"]\n')
    processes.reply("llvm-cov nextest", Reply.from_fixture("llvm-cov-passing.log", 0))

    assert run_script("release-gate", mode="full", **{"min-lines": "10"}) == 0

    assert commands(processes) == [
        ["cargo", "llvm-cov", "clean", "--profraw-only"],
        ["cargo", "llvm-cov", "nextest", "--workspace", "--profile", "inside", "--no-report", "--ignore-filename-regex", "testkit"],
        ["cargo", "llvm-cov", "nextest", "--workspace", "--profile", "outside", "--no-clean", "--summary-only", "--ignore-filename-regex", "testkit", "--fail-under-lines=10"],
    ]
    assert capsys.readouterr().out.splitlines()[:2] == [
        "release gate PASSED (full, outside the sandbox; line coverage >= 10%)",
        "tested: the whole workspace, under coverage (nextest profile inside, outside)",
    ]


def test_the_plain_full_run_measures_its_own_tests_and_checks_no_floor_when_there_are_outside_tests(space: Path, processes: FakeProcesses, run_script: RunScript, sandbox_state: Callable[[bool], None], capsys: pytest.CaptureFixture[str]) -> None:
    sandbox_state(True)
    configure(space, SORTED)
    processes.reply("llvm-cov nextest", Reply.from_fixture("llvm-cov-below-floor.log", 0))

    assert run_script("release-gate", mode="full", **{"min-lines": "99"}) == 0

    assert commands(processes) == [["cargo", "llvm-cov", "nextest", "--workspace", "--profile", "inside", "--summary-only"]]
    lines = capsys.readouterr().out.splitlines()
    assert lines[:2] == [
        "release gate PASSED (full, inside the sandbox; coverage of these tests only, no floor: release-gate with unsandboxed: true and mode=full checks it over the whole suite)",
        "tested: the inside profile's tests only, under coverage",
    ]
    assert "min-lines 99 not used: this call does not cover the whole suite" in lines


def test_the_plain_full_run_says_nothing_of_min_lines_when_none_was_given(space: Path, processes: FakeProcesses, run_script: RunScript, sandbox_state: Callable[[bool], None], capsys: pytest.CaptureFixture[str]) -> None:
    sandbox_state(True)
    configure(space, SORTED)

    run_script("release-gate", mode="full")

    assert not any("min-lines" in line for line in capsys.readouterr().out.splitlines())


def test_a_repo_with_only_an_inside_profile_has_its_floor_checked_by_the_plain_full_run(space: Path, processes: FakeProcesses, run_script: RunScript, sandbox_state: Callable[[bool], None], capsys: pytest.CaptureFixture[str]) -> None:
    sandbox_state(True)
    configure(space, 'inside-profile = "inside"\n')
    partitioned(processes, outside=())
    processes.reply("llvm-cov nextest", Reply.from_fixture("llvm-cov-below-floor.log", 1))

    assert run_script("release-gate", mode="full") == 1

    assert commands(processes) == [["cargo", "llvm-cov", "nextest", "--workspace", "--profile", "inside", "--summary-only", "--fail-under-lines=95"]]
    out = capsys.readouterr().out.splitlines()
    assert out[:2] == ["release gate FAILED (full, inside the sandbox; exit 1)", "tested: the whole workspace, under coverage (nextest profile inside)"]
    assert "line coverage 66.67% is below the 95% floor" in out


def test_a_repo_with_only_an_outside_profile_has_its_floor_checked_by_the_twin(space: Path, processes: FakeProcesses, run_script: RunScript) -> None:
    configure(space, 'outside-profile = "outside"\n')
    partitioned(processes, inside=())

    assert run_script("release-gate", mode="full") == 0

    assert commands(processes) == [["cargo", "llvm-cov", "nextest", "--workspace", "--profile", "outside", "--summary-only", "--fail-under-lines=95"]]


def test_a_failing_first_profile_stops_the_full_run(space: Path, processes: FakeProcesses, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    configure(space, SORTED)
    processes.reply("--profile inside", Reply.from_fixture("nextest-failing.log", 100))

    assert run_script("release-gate", mode="full") == 100

    assert len(commands(processes)) == 2
    assert "--profile inside --no-report" in " ".join(commands(processes)[-1])
    assert capsys.readouterr().out.splitlines()[0] == "release gate FAILED (full, outside the sandbox; exit 100)"


def test_a_failing_clean_stops_the_full_run(space: Path, processes: FakeProcesses, run_script: RunScript) -> None:
    configure(space, SORTED)
    processes.reply("llvm-cov clean", Reply(1, "error: no such command: `llvm-cov`\n"))

    assert run_script("release-gate", mode="full") == 1

    assert commands(processes) == [["cargo", "llvm-cov", "clean", "--profraw-only"]]


def test_the_floor_over_both_profiles_is_named_when_missed(space: Path, processes: FakeProcesses, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    configure(space, SORTED)
    processes.reply("--profile outside", Reply.from_fixture("llvm-cov-below-floor.log", 1))

    assert run_script("release-gate", mode="full") == 1

    assert "line coverage 66.67% is below the 95% floor" in capsys.readouterr().out.splitlines()


def test_a_missing_required_checkout_stops_a_sorted_run_before_any_profile(space: Path, processes: FakeProcesses, run_script: RunScript, sandbox_state: Callable[[bool], None]) -> None:
    sandbox_state(True)
    configure(space, SORTED + 'require = ["Cargo.toml"]\n')

    assert run_script("release-gate") == 1
    assert processes.commands == []


@pytest.mark.parametrize(
    ("text", "message"),
    [
        ('inside-profile = "--evil"\n',                             "inside-profile must be a nextest profile name"),
        ('outside-profile = ""\n',                                  "outside-profile must be a nextest profile name"),
        ("outside-profile = 3\n",                                   "outside-profile must be a nextest profile name"),
        ('inside-profile = "same"\noutside-profile = "same"\n',     "inside-profile and outside-profile name the same profile, same"),
        ('sandbox-profile = "--evil"\n',                            "sandbox-profile must be a nextest profile name"),
        ("host-profile = 3\n",                                      "host-profile must be a nextest profile name"),
        ('sandbox-profile = "same"\nhost-profile = "same"\n',       "inside-profile and outside-profile name the same profile, same"),
        ('inside-profile = "same"\nhost-profile = "same"\n',        "inside-profile and outside-profile name the same profile, same"),
    ],
)
def test_bad_profiles_are_named_in_a_plain_message(space: Path, processes: FakeProcesses, run_script: RunScript, capsys: pytest.CaptureFixture[str], text: str, message: str) -> None:
    configure(space, text)

    assert run_script("release-gate") == 1

    assert message in capsys.readouterr().err
    assert processes.commands == []


def test_a_repo_that_has_not_sorted_its_tests_is_not_checked_for_a_partition(space: Path, processes: FakeProcesses, run_script: RunScript) -> None:
    configure(space)

    run_script("release-gate", mode="full")

    assert processes.ran("nextest list") == []


def test_every_call_of_a_sorted_repo_lists_the_tests_of_each_profile_and_all_of_them(space: Path, processes: FakeProcesses, run_script: RunScript, sandbox_state: Callable[[bool], None]) -> None:
    sandbox_state(True)
    configure(space, SORTED)
    changed_a(space, processes)

    run_script("release-gate")

    base = ["cargo", "nextest", "list", "--workspace", "--message-format", "json"]
    assert [command for command in processes.commands if command[:3] == base[:3]] == [
        [*base, "--profile", "inside", "--ignore-default-filter"],
        [*base, "--profile", "inside"],
        [*base, "--profile", "outside"],
    ]


def test_a_test_in_no_profile_fails_the_call_before_anything_runs(space: Path, processes: FakeProcesses, run_script: RunScript, sandbox_state: Callable[[bool], None], capsys: pytest.CaptureFixture[str]) -> None:
    sandbox_state(True)
    configure(space, SORTED)
    partitioned(processes)
    processes.override("--ignore-default-filter", Reply(0, suites("a", "b", "c")))
    changed_a(space, processes)

    assert run_script("release-gate") == 1

    assert capsys.readouterr().out.splitlines()[:2] == [
        "release gate FAILED: no profile selects these tests, so nothing runs them (1); inside and outside must select every test",
        "  probe c",
    ]
    assert processes.ran("nextest run") == []


def test_a_test_in_no_profile_fails_a_full_run_too(space: Path, processes: FakeProcesses, run_script: RunScript) -> None:
    configure(space, SORTED)
    processes.override("--ignore-default-filter", Reply(0, suites("a", "b", "c")))

    assert run_script("release-gate", mode="full") == 1

    assert commands(processes) == []


def test_one_profile_must_select_every_test_of_the_repo(space: Path, processes: FakeProcesses, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    configure(space, 'outside-profile = "outside"\n')
    partitioned(processes, inside=("a",), outside=("b",))

    assert run_script("release-gate", mode="full") == 1

    assert capsys.readouterr().out.splitlines()[:2] == ["release gate FAILED: no profile selects these tests, so nothing runs them (1); outside must select every test", "  probe a"]


def test_only_the_first_ten_missing_tests_are_named(space: Path, processes: FakeProcesses, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    configure(space, SORTED)
    processes.override("--ignore-default-filter", Reply(0, suites("a", "b", *(f"t{number:02}" for number in range(15)))))

    run_script("release-gate", mode="full")

    lines = capsys.readouterr().out.splitlines()
    assert lines[1:12] == [f"  probe t{number:02}" for number in range(10)] + ["  and 5 more"]


def test_a_test_in_both_profiles_is_a_warning_and_runs_on(space: Path, processes: FakeProcesses, run_script: RunScript, sandbox_state: Callable[[bool], None], capsys: pytest.CaptureFixture[str]) -> None:
    sandbox_state(True)
    configure(space, SORTED)
    partitioned(processes, inside=("a", "b"), outside=("b",))
    changed_a(space, processes)

    assert run_script("release-gate") == 0
    assert run_script("release-gate", mode="full") == 0

    out = capsys.readouterr().out.splitlines()
    assert out.count("warning: these tests are in both profiles and run twice (1)") == 2
    assert out.count("  probe b") == 2
    assert len(processes.ran("nextest run")) == 1


def test_ignored_tests_are_in_no_profile_and_are_no_failure(space: Path, processes: FakeProcesses, run_script: RunScript) -> None:
    configure(space, SORTED)
    ignored = {"c": {"kind": "test", "ignored": True, "filter-match": {"status": "mismatch", "reason": "ignored"}}}
    cases   = {**json.loads(suites("a", "b"))["rust-suites"]["probe"]["testcases"], **ignored}
    processes.override("--ignore-default-filter", Reply(0, json.dumps({"rust-suites": {"probe": {"testcases": cases}}})))

    assert run_script("release-gate", mode="full") == 0


@pytest.mark.parametrize(
    "reply",
    [
        Reply(1, ""),
        Reply(0, ""),
        Reply(0, "[]"),
        Reply(0, json.dumps({"rust-suites": {"probe": {}}})),
        Reply(0, json.dumps({"rust-suites": {"probe": {"testcases": {"a": {}}}}})),
        Reply(0, json.dumps({"rust-suites": {"probe": {"testcases": []}}})),
    ],
)
def test_tests_that_cannot_be_listed_fail_the_call(space: Path, processes: FakeProcesses, run_script: RunScript, capsys: pytest.CaptureFixture[str], reply: Reply) -> None:
    configure(space, SORTED)
    processes.override("--message-format json --profile outside", reply)

    assert run_script("release-gate", mode="full") == 1

    assert capsys.readouterr().out.splitlines()[0] == "release gate FAILED: the tests could not be listed, so whether each belongs to a profile is unknown"
    assert commands(processes) == []


def test_the_retired_spellings_of_the_profile_keys_are_still_read(space: Path, processes: FakeProcesses, run_script: RunScript, sandbox_state: Callable[[bool], None], capsys: pytest.CaptureFixture[str]) -> None:
    configure(space, 'sandbox-profile = "inside"\nhost-profile = "outside"\n')
    changed_a(space, processes)

    sandbox_state(True)
    assert run_script("release-gate") == 0
    sandbox_state(False)
    assert run_script("release-gate") == 0

    assert [command[3:5] for command in processes.ran("nextest run")] == [["--profile", "inside"], ["--profile", "outside"]]
    assert [line for line in capsys.readouterr().out.splitlines() if line.startswith("release gate")] == [
        "release gate PASSED (quick, inside the sandbox; no coverage floor)",
        "release gate PASSED (quick, outside the sandbox; no coverage floor)",
    ]


def test_the_new_profile_keys_win_over_the_retired_ones_when_both_are_given(space: Path, processes: FakeProcesses, run_script: RunScript, sandbox_state: Callable[[bool], None], capsys: pytest.CaptureFixture[str]) -> None:
    configure(space, 'inside-profile = "inside"\noutside-profile = "outside"\nsandbox-profile = "old-inside"\nhost-profile = "old-outside"\n')
    changed_a(space, processes)

    sandbox_state(True)
    assert run_script("release-gate") == 0
    sandbox_state(False)
    assert run_script("release-gate") == 0

    assert [command[3:5] for command in processes.ran("nextest run")] == [["--profile", "inside"], ["--profile", "outside"]]
    err = capsys.readouterr().err
    assert err.count("warning: sandbox-profile ignored: inside-profile is set") == 2
    assert err.count("warning: host-profile ignored: outside-profile is set") == 2


def test_a_retired_key_that_agrees_with_the_new_one_is_not_warned_about(space: Path, processes: FakeProcesses, run_script: RunScript, sandbox_state: Callable[[bool], None], capsys: pytest.CaptureFixture[str]) -> None:
    configure(space, 'inside-profile = "inside"\nsandbox-profile = "inside"\n')
    partitioned(processes, outside=())
    changed_a(space, processes)

    sandbox_state(True)
    assert run_script("release-gate") == 0

    assert "ignored" not in capsys.readouterr().err


def test_a_new_key_and_the_other_retired_one_can_be_mixed(space: Path, processes: FakeProcesses, run_script: RunScript, sandbox_state: Callable[[bool], None]) -> None:
    configure(space, 'inside-profile = "inside"\nhost-profile = "outside"\n')
    changed_a(space, processes)

    sandbox_state(False)
    assert run_script("release-gate") == 0

    assert [command[3:5] for command in processes.ran("nextest run")] == [["--profile", "outside"]]


def link(space: Path, name: str, to: str = "docs") -> None:
    """
    Make <repo>/<name> a link, to a directory inside the repo by default and to one outside it when `to` is "outside"
    """
    target = space.parent / "outside" if to == "outside" else space / to
    target.mkdir(parents=True, exist_ok=True)
    (space / name).parent.mkdir(parents=True, exist_ok=True)
    (space / name).symlink_to(target)


def one_package(space: Path, processes: FakeProcesses) -> None:
    workspace(space, processes, a=[])
    changes(processes, "v1.0.0", "crates/a/src/lib.rs")
    processes.reply("nextest", Reply.from_fixture("llvm-cov-passing.log", 0))


@pytest.mark.parametrize("to", ["docs", "outside"])
@pytest.mark.parametrize("mode", ["quick", "full"])
def test_a_linked_tmp_is_refused_and_nothing_runs(space: Path, processes: FakeProcesses, run_script: RunScript, capsys: pytest.CaptureFixture[str], mode: str, to: str) -> None:
    configure(space)
    one_package(space, processes)
    link(space, "tmp", to)

    assert run_script("release-gate", mode=mode) == 1

    out = capsys.readouterr().out
    assert out.startswith(f"release gate NOT RUN: {space.resolve() / 'tmp'} is a link")
    assert "remove the link" in out
    assert processes.commands == []


@pytest.mark.parametrize("to", ["docs", "outside"])
def test_a_linked_default_target_dir_is_refused_and_nothing_runs(space: Path, processes: FakeProcesses, run_script: RunScript, capsys: pytest.CaptureFixture[str], to: str) -> None:
    configure(space)
    one_package(space, processes)
    link(space, "target", to)

    assert run_script("release-gate") == 1

    assert f"release gate NOT RUN: {space.resolve() / 'target'} is a link" in capsys.readouterr().out
    assert processes.commands == []


def test_a_linked_configured_target_dir_is_refused_and_nothing_runs(space: Path, processes: FakeProcesses, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    configure(space)
    one_package(space, processes)
    (space / ".cargo").mkdir()
    (space / ".cargo" / "config.toml").write_text('[build]\ntarget-dir = "out/build"\n', encoding="utf-8")
    link(space, "out/build", "outside")

    assert run_script("release-gate") == 1

    assert f"release gate NOT RUN: {space.resolve() / 'out' / 'build'} is a link" in capsys.readouterr().out
    assert processes.commands == []


@pytest.mark.parametrize("to", ["docs", "outside"])
def test_a_linked_build_first_target_dir_is_refused_before_any_sibling_builds(space: Path, processes: FakeProcesses, run_script: RunScript, capsys: pytest.CaptureFixture[str], to: str) -> None:
    siblings_config(space)
    one_package(space, processes)
    link(space, "tmp/target", to)

    assert run_script("release-gate") == 1

    out = capsys.readouterr().out
    assert f"release gate NOT RUN: {space.resolve() / 'tmp' / 'target'} is a link" in out
    assert "the siblings are built into it" in out
    assert processes.ran("cargo build") == []
    assert processes.ran("nextest run") == []


def test_a_build_first_target_dir_below_a_link_is_refused_too(space: Path, processes: FakeProcesses, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    siblings_config(space)
    (space / ".microspace" / "release-gate.toml").write_text(
        (space / ".microspace" / "release-gate.toml").read_text(encoding="utf-8") + 'build-first-target-dir = "out/deep"\n', encoding="utf-8"
    )
    one_package(space, processes)
    link(space, "out", "outside")

    assert run_script("release-gate") == 1

    assert f"release gate NOT RUN: {space.resolve() / 'out'} is a link" in capsys.readouterr().out
    assert processes.ran("cargo build") == []


@pytest.mark.parametrize("mode", ["quick", "full"])
def test_an_ordinary_run_builds_into_the_path_the_check_resolved(space: Path, processes: FakeProcesses, run_script: RunScript, mode: str) -> None:
    configure(space)
    one_package(space, processes)
    (space / "tmp").mkdir()

    assert run_script("release-gate", mode=mode) == 0

    assert processes.commands
    assert all(env["CARGO_TARGET_DIR"] == str(space.resolve() / "target") for env in processes.envs)


def test_the_configured_target_dir_is_the_one_cargo_is_given(space: Path, processes: FakeProcesses, run_script: RunScript) -> None:
    configure(space)
    one_package(space, processes)
    (space / ".cargo").mkdir()
    (space / ".cargo" / "config.toml").write_text('[build]\ntarget-dir = "out/build"\n', encoding="utf-8")

    assert run_script("release-gate") == 0

    assert all(env["CARGO_TARGET_DIR"] == str(space.resolve() / "out" / "build") for env in processes.envs)


def test_a_target_dir_outside_the_repo_is_left_to_cargo(space: Path, processes: FakeProcesses, run_script: RunScript, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("CARGO_TARGET_DIR", raising=False)
    configure(space)
    one_package(space, processes)
    (space / ".cargo").mkdir()
    (space / ".cargo" / "config.toml").write_text(f'[build]\ntarget-dir = "{space.parent / "shared"}"\n', encoding="utf-8")

    assert run_script("release-gate") == 0

    assert all("CARGO_TARGET_DIR" not in env for env in processes.envs)


def test_a_target_dir_in_the_environment_is_checked_and_passed_on_resolved(space: Path, processes: FakeProcesses, run_script: RunScript, monkeypatch: pytest.MonkeyPatch) -> None:
    configure(space)
    one_package(space, processes)
    monkeypatch.setenv("CARGO_TARGET_DIR", "out/env")

    assert run_script("release-gate") == 0

    assert all(env["CARGO_TARGET_DIR"] == str(space.resolve() / "out" / "env") for env in processes.envs)


def test_a_linked_target_dir_in_the_environment_is_refused(space: Path, processes: FakeProcesses, run_script: RunScript, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch) -> None:
    configure(space)
    one_package(space, processes)
    link(space, "out", "outside")
    monkeypatch.setenv("CARGO_TARGET_DIR", "out/env")

    assert run_script("release-gate") == 1

    assert f"release gate NOT RUN: {space.resolve() / 'out'} is a link" in capsys.readouterr().out
    assert processes.commands == []


def coverage(space: Path, processes: FakeProcesses, tools: str, rows: str | None = "| `a`, `b` | skill | x |\n") -> None:
    configure(space, 'coverage-file = "docs/coverage.md"\n')
    one_package(space, processes)
    processes.reply("--list-tools", Reply(0, tools))

    if rows is not None:
        (space / "docs").mkdir()
        (space / "docs" / "coverage.md").write_text(rows, encoding="utf-8")


@pytest.mark.parametrize("mode", ["quick", "full"])
def test_a_tool_with_no_row_is_a_hint_and_the_gate_still_passes(space: Path, processes: FakeProcesses, run_script: RunScript, capsys: pytest.CaptureFixture[str], mode: str) -> None:
    coverage(space, processes, "a                        either   approve-unsandboxed\nnew-tool                 inside   none\nb                        either   none\nother\n")

    assert run_script("release-gate", mode=mode, **{"min-lines": "10"}) == 0

    out = capsys.readouterr().out.splitlines()
    assert out[0].startswith("release gate PASSED")
    assert "hint: no row in docs/coverage.md for new-tool, other: add one (a tool that needs nothing says so)" in out


def test_no_hint_when_every_tool_has_a_row(space: Path, processes: FakeProcesses, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    coverage(space, processes, "a\nb\n\n")

    assert run_script("release-gate") == 0

    assert not any(line.startswith("hint:") for line in capsys.readouterr().out.splitlines())


def test_without_a_coverage_file_the_tools_are_not_listed(space: Path, processes: FakeProcesses, run_script: RunScript) -> None:
    configure(space)
    one_package(space, processes)

    assert run_script("release-gate") == 0

    assert processes.ran("--list-tools") == []


@pytest.mark.parametrize("failing", ["exit", "missing"])
def test_a_tool_list_that_cannot_be_read_is_said_and_never_fails_the_gate(space: Path, processes: FakeProcesses, run_script: RunScript, capsys: pytest.CaptureFixture[str], failing: str) -> None:
    def vanished() -> None:
        raise FileNotFoundError("fx-microharness")

    coverage(space, processes, "")
    processes.override("--list-tools", Reply(1) if failing == "exit" else Reply(effect=vanished))

    assert run_script("release-gate") == 0

    assert "tool coverage not checked: `fx-microharness --list-tools` failed" in capsys.readouterr().out


def test_a_missing_coverage_file_is_said_and_never_fails_the_gate(space: Path, processes: FakeProcesses, run_script: RunScript, capsys: pytest.CaptureFixture[str]) -> None:
    coverage(space, processes, "a\n", rows=None)

    assert run_script("release-gate") == 0

    assert "tool coverage not checked: docs/coverage.md can't be read" in capsys.readouterr().out
