# ---
# description: "discard the uncommitted, unstaged changes to the named tracked files, putting back their staged (else committed) content (git restore --worktree; local op, no network). DESTROYS those changes; git's diff stat of what is discarded is printed first. with staged, it only unstages them instead (git restore --staged), leaving the files untouched. each path must be exactly one tracked file: directories, globs, untracked files and paths outside the repo are refused Acts on the checkout you are in (a worktree, or the main checkout), and its first line of output says which."
#
# args:
#   - name:        paths
#     description: the files to restore, relative to the repo root, e.g. ["src/a.py"]
#     required:    true
#     arg-type:    array
#     items:       string
#
#   - name:        staged
#     description: unstage the files instead (their working-tree content is kept)
#     arg-type:    boolean
#
# when:        you need to discard uncommitted changes to a tracked file, or unstage it
# timeout:     60
# stdout:      the diff stat of what is discarded (not with staged), then git status --short; a refused path is an error (exit 1)
# ---

import sys

from argparse import ArgumentParser
from pathlib  import PurePosixPath

from _git import boolean_arg, git, git_out, paths_arg, follow_caller


def main() -> int:
    follow_caller()
    args  = _create_arg_parser().parse_args()
    paths = args.paths

    if not paths:
        return _refuse("name at least one file to restore")

    if odd := [p for p in paths if not _is_plain_relative(p)]:
        return _refuse(f"not a plain path relative to the repo root: {', '.join(map(repr, odd))}")

    tracked = _files("ls-files", "-z") | (_files("ls-tree", "-r", "-z", "--name-only", "HEAD") if args.staged else set())

    if untracked := [p for p in paths if p not in tracked]:
        return _refuse(f"not a tracked file (directories and untracked files are refused): {', '.join(map(repr, untracked))}")

    if args.staged:
        git("--literal-pathspecs", "restore", "--staged", "--", *paths)
    else:
        git("--literal-pathspecs", "diff", "--stat", "--", *paths)
        git("--literal-pathspecs", "restore", "--worktree", "--", *paths)

    git("status", "--short")
    return 0


def _is_plain_relative(path: str) -> bool:
    pure = PurePosixPath(path)
    return pure.as_posix() == path and not pure.is_absolute() and path != "." and ".." not in pure.parts


def _files(*command: str) -> set[str]:
    """
    The repo's file paths a git listing command gives (one exact path per file, never a directory)
    """
    return {p for p in git_out("--literal-pathspecs", *command).split("\0") if p}


def _refuse(message: str) -> int:
    print(f"ERROR: {message}", file=sys.stderr)
    return 1


def _create_arg_parser() -> ArgumentParser:
    ap = ArgumentParser(description="Discard unstaged changes to tracked files, or unstage them")
    ap.add_argument("--paths",  type=paths_arg,   required=True,  help="JSON list of files to restore")
    ap.add_argument("--staged", type=boolean_arg, default=False,  help="unstage instead (true or false)")
    return ap


if __name__ == "__main__":
    raise SystemExit(main())
