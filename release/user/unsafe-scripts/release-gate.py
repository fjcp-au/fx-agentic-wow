# ---
# description: "the release gate for a Rust workspace repo; its facts come from the repo's .microspace/release-gate.toml (the repo is the microspace root, whatever the working directory). Plain, it runs inside the sandbox: the tests of the nextest inside-profile. A call with `unsandboxed: true` (the human approves each call) runs on the host: the tests of the outside-profile (those that bind localhost or run compiled binaries), and in full mode both, so the coverage floor covers the whole suite. A repo naming neither profile has not sorted its tests: the plain call refuses, and a call with `unsandboxed: true` runs everything. `quick` (the default, for a daytime release) runs plain nextest on only the packages changed since the last v* tag (and, if the config says so, their dependents), optionally narrowed by a nextest filter, with no coverage; `full` runs the suite under instrumentation and fails below the line-coverage floor: only for the end-of-day regression run arch sends. The retired sandbox-profile and host-profile spellings are still read. Both forms refuse to run when tmp/ or the cargo target directory (the build.target-dir of .cargo/config.toml, else target/) has a link below the repo root, and cargo builds into the path the check resolved. The full output is in tmp/release-gate.log"
#
# args:
#   - name:        mode
#     description: "quick (default): the packages changed since the last v* tag, plain nextest, no coverage; full: the whole workspace under llvm-cov with the coverage floor"
#
#   - name:        filter
#     description: "quick mode only: a nextest filter expression (e.g. 'test(rules)') that narrows the changed packages' tests; with it and no changed package, it applies to the whole workspace"
#
#   - name:        min-lines
#     description: "full mode only: minimum line coverage percentage, integer (default: the repo's config, else 95)"
#     arg-type:    integer
#
# when:        you are cutting a release and the tests must pass first
# timeout:     3600
# stdout:      the verdict naming the mode, what was tested, nextest's totals (and in full mode the coverage totals), every failing test with the first lines of its output, and the full log's path
# ---

import json
import re
import sys

from argparse    import ArgumentParser
from dataclasses import dataclass
from pathlib     import Path
from typing      import Any, Self

sys.path.insert(0, str(Path(__file__).absolute().parent.parent / "safe-scripts"))

from _git          import microspace_root
from _links        import LinkError, cargo_target, walk
from _repo_config  import boolean, load_config, one_of, percentage, texts
from _sandbox      import is_sandboxed
from _test_summary import Log, Run


QUICK    = ["cargo", "nextest", "run"]
METADATA = ["cargo", "metadata", "--no-deps", "--format-version", "1"]
TAG      = ["git", "describe", "--tags", "--abbrev=0", "--match", "v*"]
CLEAN    = ["cargo", "llvm-cov", "clean", "--profraw-only"]
LIST     = ["cargo", "nextest", "list", "--workspace", "--message-format", "json"]
TOOLS    = ["fx-microharness", "--list-tools"]

# how many tests a partition message names before it counts the rest
SHOWN = 10

# the one profile of a repo that has not sorted its tests yet
UNSORTED_PROFILE = "ci"

PROFILE_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]*")
FEATURE_NAME = re.compile(r"[A-Za-z0-9_][A-Za-z0-9_+./-]*")

UNSORTED = "release gate REFUSED: this repo has not sorted its tests: call release-gate with unsandboxed: true, which runs everything as before (its .microspace/release-gate.toml names neither inside-profile nor outside-profile)"

# the Cargo files whose version lines a release commit bumps
VERSIONED    = ("Cargo.toml", "Cargo.lock")
VERSION_LINE = re.compile(r'[+-]version = "[^"]*"')


@dataclass(frozen=True)
class Sibling:
    name:     str
    manifest: str
    features: tuple[str, ...] = ()


def _text(value: Any) -> bool:
    return isinstance(value, str) and bool(value)


def _sibling_table(table: Any) -> bool:
    return (
        isinstance(table, dict)
        and {"name", "manifest"} <= set(table) <= {"name", "manifest", "features"}
        and _text(table["name"])
        and _text(table["manifest"])
        and isinstance(features := table.get("features", []), list)
        and all(isinstance(each, str) and FEATURE_NAME.fullmatch(each) for each in features)
    )


def _siblings(value: Any) -> tuple[Sibling, ...]:
    if not isinstance(value, list) or not all(_sibling_table(table) for table in value):
        raise ValueError(
            'must be a list of tables, each with a name and a manifest and optionally a list of features, '
            'e.g. [{ name = "the core", manifest = "../fx-core/Cargo.toml", features = ["core/unix-endpoint"] }]'
        )

    return tuple(Sibling(table["name"], table["manifest"], tuple(table.get("features", []))) for table in value)


def _profile(value: Any) -> str:
    if not isinstance(value, str) or not PROFILE_NAME.fullmatch(value):
        raise ValueError("must be a nextest profile name: letters, digits, _, - and ., starting with a letter or digit")

    return value


def _directory(value: Any) -> str:
    if not isinstance(value, str) or not value or Path(value).is_absolute():
        raise ValueError("must be a directory relative to the repo, such as tmp/target")

    return value


def _file(value: Any) -> str:
    if not isinstance(value, str) or not value or Path(value).is_absolute() or ".." in Path(value).parts:
        raise ValueError("must be a file below the repo, such as docs/facility-coverage.md")

    return value


RULES = {
    "min-lines":                     (percentage,                                95),
    "inside-profile":                (_profile,                                  None),
    "outside-profile":               (_profile,                                  None),
    "sandbox-profile":               (_profile,                                  None),  # retired spelling of inside-profile
    "host-profile":                  (_profile,                                  None),  # retired spelling of outside-profile
    "workspace-wide":                (texts,                                     list(VERSIONED)),
    "changes":                       (one_of("working-tree", "committed"),       "working-tree"),
    "untracked":                     (boolean,                                   False),
    "workspace-wide-committed-only": (boolean,                                   False),
    "version-bumps-ignored":         (boolean,                                   False),
    "dependents":                    (one_of("none", "metadata", "nextest-rdeps"), "none"),
    "unowned-changes":               (one_of("ignore", "all"),                   "ignore"),
    "no-test-prefixes":              (texts,                                     []),
    "no-test-suffixes":              (texts,                                     []),
    "filter-substring":              (boolean,                                   False),
    "quick-args":                    (texts,                                     []),
    "full-args":                     (texts,                                     []),
    "require":                       (texts,                                     []),
    "build-first":                   (_siblings,                                 ()),
    "build-first-target-dir":        (_directory,                                "tmp/target"),
    "coverage-file":                 (_file,                                     None),
}


@dataclass(frozen=True)
class Config:
    min_lines:                     int
    inside_profile:                str | None
    outside_profile:               str | None
    workspace_wide:                list[str]
    changes:                       str
    untracked:                     bool
    workspace_wide_committed_only: bool
    version_bumps_ignored:         bool
    dependents:                    str
    unowned_changes:               str
    no_test_prefixes:              list[str]
    no_test_suffixes:              list[str]
    filter_substring:              bool
    quick_args:                    list[str]
    full_args:                     list[str]
    require:                       list[str]
    build_first:                   tuple[Sibling, ...]
    build_first_target_dir:        str
    coverage_file:                 str | None

    @classmethod
    def from_file(cls, root: Path) -> Self:
        values = {key.replace("-", "_"): value for key, value in load_config(root, "release-gate", RULES).items()}

        # a retired spelling is read only where the new one is absent
        for new, old in ("inside_profile", "sandbox_profile"), ("outside_profile", "host_profile"):
            retired = values.pop(old)

            if retired is not None and values[new] is not None and retired != values[new]:
                print(f"warning: {old.replace('_', '-')} ignored: {new.replace('_', '-')} is set", file=sys.stderr)

            values[new] = values[new] if values[new] is not None else retired

        config = cls(**values)

        if config.inside_profile is not None and config.inside_profile == config.outside_profile:
            raise SystemExit(f"ERROR: {root / '.microspace' / 'release-gate.toml'}: inside-profile and outside-profile name the same profile, {config.outside_profile}; each test belongs to one")

        return config

    @property
    def profiles(self) -> tuple[str, ...]:
        return tuple(profile for profile in (self.inside_profile, self.outside_profile) if profile)


@dataclass(frozen=True)
class Package:
    name:       str
    directory:  Path
    depends_on: frozenset[str]

    def owns(self, changed: str) -> bool:
        return Path(changed).is_relative_to(self.directory)


@dataclass(frozen=True)
class Selection:
    """
    What a quick run tests: the whole workspace (and why), or the changed packages and what is tested with them
    """
    everything: bool
    why:        str                = ""
    changed:    tuple[str, ...]    = ()
    tested:     tuple[str, ...]    = ()
    total:      int                = 0
    dependents: bool               = False

    @classmethod
    def whole(cls, why: str) -> Self:
        return cls(everything=True, why=why)

    @property
    def nothing(self) -> bool:
        return not self.everything and not self.tested

    def describe(self, tag: str | None) -> str:
        if self.everything:
            return f"the whole workspace ({self.why})"

        return f"{', '.join(self.tested)} (changed since {tag}{', with their dependents' if self.dependents else ''})"


@dataclass(frozen=True)
class Stop:
    """
    A call that runs nothing: what it prints, and its exit code
    """
    message: str
    code:    int


@dataclass(frozen=True)
class Plan:
    """
    What this call runs: the nextest profiles, in order, and whether they are the repo's whole suite (so the coverage floor can be checked)
    """
    profiles: tuple[str, ...]
    whole:    bool
    where:    str  # "inside the sandbox" or "outside the sandbox" for a repo that has sorted its tests, "" for one that has not

    @classmethod
    def choose(cls, config: Config, sandboxed: bool, full: bool) -> Self | Stop:
        named = config.profiles

        if not named:
            return Stop(UNSORTED, 1) if sandboxed else cls((UNSORTED_PROFILE,), whole=True, where="")

        if (own := config.inside_profile if sandboxed else config.outside_profile) is None:
            return Stop(_nothing(sandboxed), 0)

        # only a call outside the sandbox can run both, so its full run covers the whole suite and checks the floor over it
        profiles = named if full and not sandboxed else (own,)

        return cls(profiles, whole=profiles == named, where="inside the sandbox" if sandboxed else "outside the sandbox")

    @property
    def mode_label(self) -> str:
        return f", {self.where}" if self.where else ""

    @property
    def profile_note(self) -> str:
        return f" (nextest profile {', '.join(self.profiles)})" if self.where else ""


def _nothing(sandboxed: bool) -> str:
    if sandboxed:
        return "release gate NOT RUN: nothing to run inside the sandbox: .microspace/release-gate.toml names no inside-profile, so every test of this repo runs outside the sandbox: call release-gate with unsandboxed: true. No tests ran"

    return "release gate NOT RUN: nothing to run outside the sandbox: .microspace/release-gate.toml names no outside-profile, so every test of this repo runs inside the sandbox, with plain release-gate. No tests ran"


def main() -> int:
    args   = _create_arg_parser().parse_args()
    root   = microspace_root()
    config = Config.from_file(root)
    plan   = Plan.choose(config, is_sandboxed(), full=args.mode == "full")

    if isinstance(plan, Stop):
        print(plan.message)
        return plan.code

    try:
        walk(root, "tmp")
        target = cargo_target(root, default="target")
    except LinkError as error:
        print(f"release gate NOT RUN: {error}, and this script writes there, on the host when called with unsandboxed: true; remove the link")
        return 1

    log = Log.from_name("release-gate", root, {} if target is None else {"CARGO_TARGET_DIR": str(target)})

    if (missing := next((path for path in config.require if not (root / path).is_file()), None)) is not None:
        print(f"release gate FAILED: {missing} is not checked out")
        return 1

    match args.mode:
        case "full": return _full(args.min_lines, config, log, plan)
        case _:      return _quick(args.filter, config, log, plan)


def _full(min_lines: int | None, config: Config, log: Log, plan: Plan) -> int:
    floor = min_lines if min_lines is not None else config.min_lines

    if (failed := _build_first(config, log, f"{config.build_first_target_dir}/llvm-cov-target")) is not None:
        return failed

    failed, warnings = _check_partition(config, log)

    if failed is not None:
        return failed

    gate = _full_run(config, log, plan, floor)
    log.show(
        _full_verdict(gate, plan, floor),
        f"tested: the whole workspace, under coverage{plan.profile_note}" if plan.whole else f"tested: the {plan.profiles[0]} profile's tests only, under coverage",
        gate.nextest_summary(),
        gate.coverage_line(),
        *([] if gate.ok else _why(gate, floor, plan)),
        *([] if plan.whole or min_lines is None else [f"min-lines {min_lines} not used: this call does not cover the whole suite"]),
        *warnings,
        _tool_hint(config, log),
    )
    return gate.code


def _full_run(config: Config, log: Log, plan: Plan, floor: int) -> Run:
    """
    The coverage run: one command when one profile runs; with two, the earlier ones only collect (--no-report) and the last reports over all of them
    """
    def command(profile: str, *after: str) -> list[str]:
        return ["cargo", "llvm-cov", "nextest", "--workspace", "--profile", profile, *after]

    limit = [f"--fail-under-lines={floor}"] if plan.whole else []
    *earlier, last = plan.profiles

    if not earlier:
        return log.run([*command(last, "--summary-only", *config.full_args), *limit])

    if not (run := log.run(CLEAN)).ok:
        return run

    for profile in earlier:
        if not (run := log.run(command(profile, "--no-report", *config.full_args))).ok:
            return run

    return log.run([*command(last, "--no-clean", "--summary-only", *config.full_args), *limit])


def _full_verdict(gate: Run, plan: Plan, floor: int) -> str:
    if plan.whole:
        return _verdict(f"full{plan.mode_label}", gate, f"line coverage >= {floor}%")

    return _verdict(f"full{plan.mode_label}", gate, "coverage of these tests only, no floor: release-gate with unsandboxed: true and mode=full checks it over the whole suite")


def _quick(filter_: str | None, config: Config, log: Log, plan: Plan) -> int:
    tag       = _last_tag(log)
    selection = _select(tag, config, log)
    label     = f"quick{plan.mode_label}"

    if selection.nothing and not filter_:
        log.show(f"release gate PASSED ({label}; nothing to test): no package changed since {tag} (nor depends on one that did) and no filter was given, so no tests ran")
        return 0

    if (failed := _build_first(config, log, config.build_first_target_dir)) is not None:
        return failed

    failed, warnings = _check_partition(config, log)

    if failed is not None:
        return failed

    expression = _filterset(filter_, config)
    gate       = log.run([*QUICK, "--profile", plan.profiles[0], *config.quick_args, *_scope(selection, config, expression)])
    narrowed   = f", narrowed by the filter {filter_!r}" if filter_ else ""

    log.show(
        _verdict(label, gate, "no coverage floor"),
        f"tested: {'the whole workspace' if selection.nothing else selection.describe(tag)}{narrowed}{plan.profile_note}",
        gate.nextest_summary(),
        *([] if gate.ok else gate.report()),
        *warnings,
        _tool_hint(config, log),
    )
    return gate.code


def _tool_hint(config: Config, log: Log) -> str | None:
    """
    A hint, never a failure: the tools the harness offers (the first word of each line of `fx-microharness --list-tools`) that the coverage file has no row for
    """
    if config.coverage_file is None:
        return None

    try:
        code, out = log.read(TOOLS)
    except OSError:
        code, out = 127, ""

    if code != 0:
        return f"tool coverage not checked: `{' '.join(TOOLS)}` failed"

    try:
        rows = (log.root / config.coverage_file).read_text(encoding="utf-8")
    except OSError:
        return f"tool coverage not checked: {config.coverage_file} can't be read"

    names   = [line.split()[0] for line in out.splitlines() if line.strip()]
    missing = [name for name in names if f"`{name}`" not in rows]

    return f"hint: no row in {config.coverage_file} for {', '.join(missing)}: add one (a tool that needs nothing says so)" if missing else None


def _check_partition(config: Config, log: Log) -> tuple[int | None, list[str]]:
    """
    Every test belongs to exactly one named profile: one that none selects never runs (a failure), one that two select runs twice (a warning); (an exit code or None, warnings)
    """
    if not config.profiles:
        return None, []

    everything = _listed(log, [*LIST, "--profile", config.profiles[0], "--ignore-default-filter"])
    each       = [_listed(log, [*LIST, "--profile", profile]) for profile in config.profiles]

    if everything is None or any(tests is None for tests in each):
        log.show("release gate FAILED: the tests could not be listed, so whether each belongs to a profile is unknown")
        return 1, []

    chosen  = [tests for tests in each if tests is not None]
    missing = sorted(everything.difference(*chosen))
    twice   = sorted({test for index, tests in enumerate(chosen) for other in chosen[index + 1:] for test in tests & other})

    if missing:
        names = " and ".join(config.profiles)
        log.show(
            f"release gate FAILED: no profile selects these tests, so nothing runs them ({len(missing)}); {names} must select every test",
            *_named(missing),
        )
        return 1, []

    return None, ([f"warning: these tests are in both profiles and run twice ({len(twice)})", *_named(twice)] if twice else [])


def _listed(log: Log, command: list[str]) -> set[str] | None:
    """
    The tests nextest lists as selected (binary and name), or None when it can't list them; ignored tests are never selected
    """
    code, out = log.read(command)

    try:
        return {
            f"{suite} {name}"
            for suite, body in json.loads(out)["rust-suites"].items()
            for name, case in body["testcases"].items()
            if case["filter-match"]["status"] == "matches"
        } if code == 0 else None
    except (ValueError, KeyError, TypeError, AttributeError):
        return None


def _named(tests: list[str]) -> list[str]:
    return [*(f"  {test}" for test in tests[:SHOWN]), *([f"  and {len(tests) - SHOWN} more"] if len(tests) > SHOWN else [])]


def _filterset(filter_: str | None, config: Config) -> str | None:
    if filter_ and config.filter_substring and "(" not in filter_:
        return f"test(~{filter_})"

    return filter_


def _scope(selection: Selection, config: Config, expression: str | None) -> list[str]:
    """
    The nextest arguments choosing the tests: the packages (or the workspace) and one filter expression, since two -E would be a union
    """
    if config.dependents == "nextest-rdeps" and selection.changed and not selection.everything:
        # rdeps includes the package itself, so a changed library also tests what depends on it
        changed = " | ".join(f"rdeps(={name})" for name in selection.changed)
        return ["--workspace", "-E", f"({changed}) & ({expression})" if expression else changed]

    filter_ = ["-E", expression] if expression else []

    if selection.everything or selection.nothing or len(selection.tested) == selection.total:
        return ["--workspace", *filter_]

    return [*(arg for name in selection.tested for arg in ("-p", name)), *filter_]


def _build_first(config: Config, log: Log, target_dir: str) -> int | None:
    for sibling in config.build_first:
        if not (log.root / sibling.manifest).is_file():
            print(f"release gate FAILED: {sibling.manifest} is not checked out")
            return 1

        try:
            checked = walk(log.root, target_dir)
        except LinkError as error:
            print(f"release gate NOT RUN: {error}, and the siblings are built into it; remove the link")
            return 1

        features = ["--features", ",".join(sibling.features)] if sibling.features else []
        build    = log.run(["cargo", "build", "--manifest-path", sibling.manifest, "--target-dir", str(checked), *features])

        if not build.ok:
            log.show(f"release gate FAILED: {sibling.name} did not build (exit {build.code})", *build.report())
            return build.code

    return None


def _last_tag(log: Log) -> str | None:
    code, out = log.read(TAG)
    return out.strip() or None if code == 0 else None


def _select(tag: str | None, config: Config, log: Log) -> Selection:
    if tag is None:
        return Selection.whole("no v* tag to compare with")

    if (files := _changed_files(tag, config, log)) is None:
        return Selection.whole("git diff failed, so what changed is unknown")

    if (packages := _packages(log)) is None:
        return Selection.whole("cargo metadata failed, so the packages are unknown")

    files = [file for file in files if not file.startswith(tuple(config.no_test_prefixes)) and not file.endswith(tuple(config.no_test_suffixes))]

    if (wide := _workspace_wide(tag, files, config, log)) is not None:
        return Selection.whole(f"{wide} changed since {tag}")

    changed = {package.name for package in packages if any(package.owns(file) for file in files)}

    if config.unowned_changes == "all" and (stray := next((file for file in files if not any(package.owns(file) for package in packages)), None)) is not None:
        return Selection.whole(f"{stray} belongs to no package")

    tested = _with_dependents(changed, packages) if config.dependents == "metadata" else changed
    names  = [package.name for package in packages]

    return Selection(
        everything = False,
        changed    = tuple(name for name in names if name in changed),
        tested     = tuple(name for name in names if name in tested),
        total      = len(packages),
        dependents = config.dependents != "none",
    )


def _with_dependents(changed: set[str], packages: list[Package]) -> set[str]:
    # a dependent's tests use what it depends on, dev-dependencies included, and so on up the chain
    affected = set(changed)

    while grown := {package.name for package in packages if package.depends_on & affected} - affected:
        affected |= grown

    return affected


def _changed_files(tag: str, config: Config, log: Log) -> list[str] | None:
    """
    The files changed since the tag: committed ones, or the working tree against it, and the untracked files when asked; None when git fails
    """
    runs = [["git", "diff", "--name-only", f"{tag}..HEAD" if config.changes == "committed" else tag]]

    if config.untracked:
        runs.append(["git", "ls-files", "--others", "--exclude-standard"])

    outputs = [log.read(command) for command in runs]

    if any(code != 0 for code, _ in outputs):
        return None

    return sorted({line for _, out in outputs for line in out.splitlines() if line})


def _workspace_wide(tag: str, files: list[str], config: Config, log: Log) -> str | None:
    """
    The first changed file that tests every package, if any; a version-only change to Cargo.toml or Cargo.lock doesn't count when the repo says so
    """
    if config.workspace_wide_committed_only:
        code, out = log.read(["git", "diff", "--name-only", f"{tag}..HEAD"])
        files     = [line for line in out.splitlines() if line] if code == 0 else files

    for file in files:
        if any(file == entry or (entry.endswith("/") and file.startswith(entry)) for entry in config.workspace_wide):
            if not (config.version_bumps_ignored and file in VERSIONED) or _beyond_version_lines(tag, file, log):
                return file

    return None


def _beyond_version_lines(tag: str, file: str, log: Log) -> bool:
    """
    Whether the file changed by more than version lines (a dependency pin can change any package); a failing diff counts as changed
    """
    code, out = log.read(["git", "diff", "-U0", tag, "--", file])
    lines     = [line for line in out.splitlines() if line[:1] in "+-" and not line.startswith(("+++", "---"))]
    return code != 0 or any(not VERSION_LINE.fullmatch(line) for line in lines)


def _packages(log: Log) -> list[Package] | None:
    """
    The workspace packages as cargo sees them, or None when cargo can't say
    """
    code, out = log.read(METADATA)

    if code != 0:
        return None

    try:
        metadata = json.loads(out)
        root     = Path(metadata["workspace_root"])
        names    = frozenset(each["name"] for each in metadata["packages"])

        return [
            Package(each["name"], Path(each["manifest_path"]).parent.relative_to(root), frozenset(dep["name"] for dep in each["dependencies"]) & names)
            for each in metadata["packages"]
        ]
    except (ValueError, KeyError, TypeError):
        return None


def _verdict(mode: str, gate: Run, note: str) -> str:
    return f"release gate PASSED ({mode}; {note})" if gate.ok else f"release gate FAILED ({mode}; exit {gate.code})"


def _why(gate: Run, min_lines: int, plan: Plan) -> list[str]:
    # llvm-cov fails the floor with no message of its own, so name it here
    if plan.whole and not gate.failures() and (lines := gate.line_coverage()) is not None and lines < min_lines:
        return [f"line coverage {lines:.2f}% is below the {min_lines}% floor"]

    return gate.report()


def _create_arg_parser() -> ArgumentParser:
    parser = ArgumentParser(description="Run the release gate: quick (the changed packages) or full (the suite + coverage floor)")
    parser.add_argument("--mode",      choices=("quick", "full"), default="quick", help="quick (default) or full")
    parser.add_argument("--filter",    default=None,                               help="quick mode: a nextest filter expression")
    parser.add_argument("--min-lines", type=int, default=None,                     help="full mode: minimum line coverage percentage")
    return parser


if __name__ == "__main__":
    raise SystemExit(main())
