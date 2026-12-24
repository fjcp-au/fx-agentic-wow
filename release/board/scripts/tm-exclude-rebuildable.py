#!/usr/bin/env -S uv run --script
"""
Leave the rebuildable folders under ~/Development out of Time Machine (item 222117).
Usage: tm-exclude-rebuildable.py [--root DIR] [--apply]
With no flag: print each folder not yet excluded, with its size.
"""

import argparse
import subprocess
import sys
from collections.abc import Callable, Iterator, Sequence
from importlib.util  import module_from_spec, spec_from_file_location
from pathlib         import Path


type Kilobytes = int
type Runner    = Callable[[Sequence[str]], str]

SCRIPT = Path(__file__).with_name("not-in-git.py")
spec   = spec_from_file_location("arch_not_in_git", SCRIPT)
assert spec is not None and spec.loader is not None
nig = module_from_spec(spec)
sys.modules.setdefault("arch_not_in_git", nig)
spec.loader.exec_module(nig)

# worktrees/ holds engineers' uncommitted work, so it stays in the backups.
EXCLUDE_NAMES: frozenset[str] = nig.REBUILDABLE_DIRS - {"worktrees"}
NEVER_ENTER:   frozenset[str] = frozenset({".git", ".microspace", ".macrospace"})


def main(argv: Sequence[str] | None = None, run: Runner | None = None) -> None:
    parser = argparse.ArgumentParser(description="Exclude rebuildable folders from Time Machine")
    parser.add_argument("--root",  type=Path, default=Path.home() / "Development")
    parser.add_argument("--apply", action="store_true", help="run tmutil addexclusion on each folder not yet excluded")
    args   = parser.parse_args(argv)
    run    = run or run_command
    root   = args.root.resolve()
    todo   = [folder for folder in find_folders(root, run, root) if not is_excluded(folder, run)]
    total  = 0
    for folder in todo:
        size   = size_kb(folder, run)
        total += size
        print(f"{size / 1024 / 1024:8.2f} GB  {folder.relative_to(root)}")
        if args.apply:
            run(["tmutil", "addexclusion", str(folder)])
    verb = "excluded" if args.apply else "to exclude"
    print(f"{len(todo)} folders {verb}, {total / 1024 / 1024:.1f} GB")


def find_folders(folder: Path, run: Runner, top: Path) -> Iterator[Path]:
    """
    The rebuildable folders below folder, outermost first; never top itself, nor inside one found.
    """
    for child in sorted(folder.iterdir()):
        if child.is_symlink() or not child.is_dir() or child.name in NEVER_ENTER:
            continue
        if child.name in EXCLUDE_NAMES and wanted(child, run, top):
            yield child
        else:
            yield from find_folders(child, run, top)


def wanted(folder: Path, run: Runner, top: Path) -> bool:
    """
    Inside a repo, only a folder that git ignores; outside every repo, any.
    """
    if not in_repo(folder, top):
        return True
    return bool(run(["git", "-C", str(folder.parent), "check-ignore", f"{folder.name}/.probe"]).strip())


def in_repo(folder: Path, top: Path) -> bool:
    return any((parent / ".git").exists() for parent in folder.parents if parent.is_relative_to(top))


def is_excluded(folder: Path, run: Runner) -> bool:
    return run(["tmutil", "isexcluded", str(folder)]).startswith("[Excluded]")


def size_kb(folder: Path, run: Runner) -> Kilobytes:
    out = run(["du", "-sk", str(folder)]).split()
    return int(out[0]) if out else 0


def run_command(command: Sequence[str]) -> str:
    return subprocess.run(command, capture_output=True, text=True, check=False).stdout


if __name__ == "__main__":  # pragma: no cover
    main()
