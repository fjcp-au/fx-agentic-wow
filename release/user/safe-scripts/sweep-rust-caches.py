# ---
# description: "free disk from the cargo build caches of the Rust repos of this macrospace (every directory with a Cargo.toml and a .git, found from the macrospace root, else from this microspace; each repo's worktrees, the real directories one level down in its worktrees/ with a Cargo.toml and a .git, are swept too, each on its own); each repo's target directory is the build.target-dir of its .cargo/config.toml, else target. In each it deletes the incremental caches (debug/incremental, whatever the profile) and llvm-cov-target, which a build or a coverage run recreates, and the compiled crates (a crate's artefacts, its fingerprint and its build-script output) that nothing has accessed or modified for `days` days, as cargo sweep --time does; it keeps the rest, so the next build isn't from scratch, and it never deletes a tree that holds an agent package (a .agent entry, in any case): it keeps it and reports it. A repo with a cargo, rustc, nextest, clippy or rustdoc process running in it (its working directory or its command line is in the repo, as list-processes finds them) is skipped, never swept; the check is made just before each repo, and a repo is skipped (and the exit code is 1) when it can't be made. A repo whose target directory is a link, or not inside the repo, is skipped, and `root` must lie inside the macrospace. Runs only when called; never schedules itself. Reports what each repo freed, and the total; dry-run reports the same without deleting"
#
# args:
#   - name:        days
#     description: "delete compiled crates unused for this many days, integer of 1 or more (default 3); the incremental caches and llvm-cov-target go whatever their age"
#     arg-type:    integer
#
#   - name:        dry-run
#     description: "report what would be freed and delete nothing (true); false (the default) deletes"
#     arg-type:    boolean
#
#   - name:        root
#     description: "a directory to look for repos in, inside the macrospace of this microspace (else inside this microspace); default the macrospace (else the microspace)"
#
# when:        the disk is filling from cargo target directories, or the regression run ends
# timeout:     1800
# stdout:      one line per repo (what it freed, split into incremental, coverage and stale crates; or why it was skipped), then the total; a tree that holds an agent package (a .agent entry) is kept and listed with the package's path; a path that could not be deleted is listed and makes the exit code 1
# ---

import os
import re
import shutil
import subprocess
import time
import tomllib

from argparse        import ArgumentParser, ArgumentTypeError
from collections     import defaultdict
from collections.abc import Iterable, Iterator
from dataclasses     import dataclass, field
from pathlib         import Path
from stat            import S_ISDIR

from _git import boolean_arg, microspace_root


type Bytes = int

CARGO_PROCESSES = frozenset({"cargo", "rustc", "nextest", "cargo-nextest", "cargo-clippy", "clippy-driver", "rustdoc"})
SKIPPED_DIRS    = frozenset({"tmp", "target", "node_modules", "z_archive"})
SEARCH_DEPTH    = 4
COVERAGE_DIR    = "llvm-cov-target"
UNIT_HASH       = re.compile(r"-([0-9a-f]{16})(?=\.|$)")
UNIT_DIRS       = ("deps", ".fingerprint", "build")
DAY             = 24 * 60 * 60


class UnreadableProcesses(Exception):
    """
    A running build can't be ruled out, because the process list or a process's directory can't be read
    """


@dataclass
class Result:
    name:        str
    skipped:     str | None  = None
    unsure:      bool        = False
    incremental: Bytes       = 0
    coverage:    Bytes       = 0
    stale:       Bytes       = 0
    failures:    list[str]   = field(default_factory=list)
    kept:        list[str]   = field(default_factory=list)

    @property
    def freed(self) -> Bytes:
        return self.incremental + self.coverage + self.stale

    def to_line(self, verb: str) -> str:
        if self.skipped:
            return f"{self.name}: skipped, {self.skipped}"
        parts = ", ".join(f"{label} {_size(amount)}" for label, amount in (("incremental", self.incremental), ("coverage", self.coverage), ("stale crates", self.stale)) if amount)
        return f"{self.name}: {verb} {_size(self.freed)}" + (f" ({parts})" if parts else "")


def main() -> int:
    args  = _create_arg_parser().parse_args()
    base  = _search_root()
    root  = Path(args.root).resolve() if args.root else base
    if not root.is_relative_to(base):
        print(f"ERROR: {root} is outside {base}, where this script looks for repos; nothing was swept")
        return 1
    repos = _repos(root)
    verb  = "would free" if args.dry_run else "freed"

    results = [_sweep(repo, root, args.days, args.dry_run) for repo in repos]

    if repos:
        print("\n".join([*(result.to_line(verb) for result in results), f"total: {verb} {_size(sum(result.freed for result in results))}"]))
    else:
        print(f"no Rust repos found under {root}")

    if kept := [each for result in results for each in result.kept]:
        print("\n".join(["kept, a tree holds an agent package:", *kept]))

    failures = [failure for result in results for failure in result.failures]
    if failures:
        print("\n".join(["could not delete:", *failures]))
    return 1 if failures or any(result.unsure for result in results) else 0


def _search_root() -> Path:
    here = microspace_root().resolve()
    return next((each for each in (here, *here.parents) if (each / ".macrospace").is_dir()), here)


def _repos(root: Path, depth: int = SEARCH_DEPTH) -> list[Path]:
    """
    The Rust repos at or under root, each followed by its worktrees; not looking inside a repo otherwise, or into hidden and build directories
    """
    if _is_checkout(root):
        return [root, *_worktrees(root)]
    if depth == 0:
        return []
    return [repo for child in _subdirectories(root) for repo in _repos(child, depth - 1)]


def _is_checkout(path: Path) -> bool:
    return (path / "Cargo.toml").is_file() and (path / ".git").exists()


def _subdirectories(path: Path) -> list[Path]:
    return [child for child in _children(path) if child.is_dir() and not child.is_symlink() and not child.name.startswith(".") and child.name not in SKIPPED_DIRS]


def _worktrees(repo: Path) -> list[Path]:
    """
    The checkouts in repo/worktrees, one level down, as real directories only (a link is never entered)
    """
    folder = repo / "worktrees"
    return [child for child in _subdirectories(folder) if _is_checkout(child)] if folder.is_dir() and not folder.is_symlink() else []


def _is_busy(repo: Path) -> bool:
    running = _cargo_processes()
    cwds    = _working_directories([pid for pid, _ in running])
    return any(_is_in(repo, args, cwds.get(pid)) for pid, args in running)


def _cargo_processes() -> list[tuple[int, str]]:
    try:
        out = subprocess.run(["ps", "-axo", "pid=,args="], check=True, text=True, capture_output=True).stdout
    except (OSError, subprocess.CalledProcessError) as error:
        raise UnreadableProcesses("the process list could not be read") from error
    rows = (parts for line in out.splitlines() if len(parts := line.split(None, 1)) == 2)
    return [(int(pid), args) for pid, args in rows if pid.isdigit() and int(pid) != os.getpid() and Path(args.split()[0]).name in CARGO_PROCESSES]


def _working_directories(pids: list[int]) -> dict[int, Path]:
    """
    Where each process runs, from lsof; a process that is still there but whose directory lsof can't give is an error, since a plain cargo test has no path in its command line
    """
    if not pids:
        return {}
    try:
        out = subprocess.run(["lsof", "-a", "-d", "cwd", "-Fpn", "-p", ",".join(map(str, pids))], check=False, text=True, capture_output=True).stdout
    except OSError as error:
        raise UnreadableProcesses("lsof could not be run") from error

    cwds: dict[int, Path] = {}
    pid = 0
    for line in out.splitlines():
        match line[:1]:
            case "p" if line[1:].isdigit(): pid = int(line[1:])
            case "n":                       cwds[pid] = Path(line[1:])

    if unseen := [each for each in pids if each not in cwds and _is_alive(each)]:
        raise UnreadableProcesses(f"the working directory of process {unseen[0]} could not be read")
    return cwds


def _is_alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def _is_in(repo: Path, args: str, cwd: Path | None) -> bool:
    return str(repo) in args or (cwd is not None and cwd.is_relative_to(repo))


def _sweep(repo: Path, root: Path, days: int, dry_run: bool) -> Result:
    result = Result(str(repo.relative_to(root)) if repo != root else repo.name)
    target = _target_dir(repo)

    try:
        result.skipped = _why_not(repo, target)
    except UnreadableProcesses as error:
        result.skipped = f"{error}, so a running build can't be ruled out"
        result.unsure  = True

    if result.skipped is None:
        real               = target.resolve()
        result.coverage    = _remove_all([real / COVERAGE_DIR], dry_run, result)
        result.incremental = _remove_all(_incremental_dirs(real), dry_run, result)
        result.stale       = _remove_all(_stale_paths(real, time.time() - days * DAY), dry_run, result)

    return result


def _why_not(repo: Path, target: Path) -> str | None:
    """
    Why a repo is not swept, if it is not; the target is agent-writable config, so it must be a real directory inside the repo, and the busy check comes last, just before the deletes
    """
    real = target.resolve()
    home = repo.resolve()
    if target.is_symlink() or not real.is_relative_to(home) or real == home:
        return f"its target directory {target} is a link, or not a directory inside the repo"
    if not real.is_dir():
        return f"no build cache at {target}"
    return "cargo is running in it" if _is_busy(repo) else None


def _target_dir(repo: Path) -> Path:
    for name in ("config.toml", "config"):
        try:
            configured = tomllib.loads((repo / ".cargo" / name).read_text(encoding="utf-8")).get("build", {}).get("target-dir")
        except (OSError, tomllib.TOMLDecodeError):
            continue
        if isinstance(configured, str):
            return repo / configured
    return repo / "target"


def _incremental_dirs(target: Path) -> list[Path]:
    """
    target/<profile>/incremental and target/<triple>/<profile>/incremental, looked for only inside real directories, so no link on the way leads out of the target
    """
    firsts  = [first for first in _children(target) if first.name != COVERAGE_DIR and _is_real_dir(first)]
    parents = [parent for first in firsts for parent in (first, *(second for second in _children(first) if _is_real_dir(second)))]
    return [path for parent in parents if _lstat(path := parent / "incremental") is not None]


def _is_real_dir(path: Path) -> bool:
    return path.is_dir() and not path.is_symlink()


def _stale_paths(target: Path, cutoff: float) -> Iterator[Path]:
    for profile in _profiles(target):
        for paths in _units(profile).values():
            if all(_last_used(path) < cutoff for path in paths):
                yield from paths


def _profiles(target: Path) -> Iterator[Path]:
    """
    The directories holding compiled crates: target/debug, and target/<triple>/debug
    """
    for first in _children(target):
        if first.name == COVERAGE_DIR or not first.is_dir() or first.is_symlink():
            continue
        if _is_profile(first):
            yield first
        else:
            yield from (second for second in _children(first) if second.is_dir() and not second.is_symlink() and _is_profile(second))


def _is_profile(path: Path) -> bool:
    return any((path / name).is_dir() for name in UNIT_DIRS)


def _units(profile: Path) -> dict[str, list[Path]]:
    """
    Each compiled crate's paths, grouped by the hash cargo puts in their names
    """
    units: dict[str, list[Path]] = defaultdict(list)
    for sub in UNIT_DIRS:
        for entry in _children(profile / sub):
            if hashes := UNIT_HASH.findall(entry.name):
                units[hashes[-1]].append(entry)
    return units


def _last_used(path: Path) -> float:
    """
    A file's last access or change; a directory's last change only, since merely listing it (as this script does) moves its access time
    """
    return max((stat.st_mtime if S_ISDIR(stat.st_mode) else max(stat.st_atime, stat.st_mtime) for each in _walk(path) if (stat := _lstat(each))), default=0.0)


def _remove_all(paths: Iterable[Path], dry_run: bool, result: Result) -> Bytes:
    return sum(_remove(path, dry_run, result) for path in paths)


def _remove(path: Path, dry_run: bool, result: Result) -> Bytes:
    if _lstat(path) is None:
        return 0
    if path.parent.resolve() != path.parent:
        result.failures.append(f"{path}: a link on the way to it")
        return 0
    if package := _package_in(path):
        result.kept.append(f"{path}: holds {package}")
        return 0
    size = sum(stat.st_blocks * 512 for each in _walk(path) if (stat := _lstat(each)))

    if dry_run:
        return size
    try:
        if path.is_dir() and not path.is_symlink():
            shutil.rmtree(path)
        else:
            path.unlink()
    except OSError as error:
        result.failures.append(f"{path}: {error.strerror}")
        return 0
    return size


def _package_in(path: Path) -> Path | None:
    """
    An agent's package (a *.agent entry, in any case) at or under path, never looking through a link: deleting it would lose the agent's history for good
    """
    return next((each for each in _walk(path) if each.name.lower().endswith(".agent")), None)


def _walk(path: Path) -> Iterator[Path]:
    yield path
    if path.is_dir() and not path.is_symlink():
        for child in _children(path):
            yield from _walk(child)


def _children(path: Path) -> list[Path]:
    try:
        return sorted(path.iterdir())
    except OSError:
        return []


def _lstat(path: Path) -> os.stat_result | None:
    try:
        return path.lstat()
    except OSError:
        return None


def _size(amount: Bytes) -> str:
    units = ["B", "KB", "MB", "GB"]
    value = float(amount)
    while value >= 1000 and len(units) > 1:
        value /= 1000
        units.pop(0)
    return f"{value:.0f} B" if units[0] == "B" else f"{value:.1f} {units[0]}"


def _days(raw: str) -> int:
    if not raw.isdigit() or int(raw) < 1:
        raise ArgumentTypeError(f"expected a whole number of days, 1 or more, got {raw!r}")
    return int(raw)


def _create_arg_parser() -> ArgumentParser:
    parser = ArgumentParser(description="Sweep the cargo build caches of the Rust repos of a macrospace")
    parser.add_argument("--days",    type=_days,       default=3)
    parser.add_argument("--dry-run", type=boolean_arg, default=False)
    parser.add_argument("--root")
    return parser


if __name__ == "__main__":
    raise SystemExit(main())
