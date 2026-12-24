# ---
# description: switch to a local branch (git switch; local op, no network). with create, make it from the current HEAD first; a branch that exists only on origin is created tracking origin/<branch>. refuses a tree with modified or staged tracked files (untracked files don't count, but git still refuses a change that would overwrite one) and invalid branch names; never forces. Acts on the checkout you are in (a worktree, or the main checkout), and its first line of output says which.
#
# args:
#   - name:        branch
#     description: the branch to switch to, e.g. feature/x
#     required:    true
#
#   - name:        create
#     description: create the branch from the current HEAD first (refused if it already exists locally or on origin)
#     arg-type:    boolean
#
# when:        you need to change branch, or create a new one from the current HEAD
# timeout:     60
# stdout:      git's switch output, then git status -sb; a refusal is an error (exit 1)
# ---

import sys

from argparse import ArgumentParser

from _git import boolean_arg, branch_name, git, has_ref, require_clean_tree, follow_caller


def main() -> int:
    follow_caller()
    args   = _create_arg_parser().parse_args()
    branch = branch_name(args.branch)
    local  = has_ref(f"refs/heads/{branch}")
    remote = has_ref(f"refs/remotes/origin/{branch}")

    require_clean_tree("switching branches")

    match args.create, local, remote:
        case True,  False, False: git("switch", "--create", branch)
        case True,  _,     _:     return _refuse(f"branch {branch} already exists; switch to it without create")
        case False, True,  _:     git("switch", branch)
        case False, False, True:  git("switch", "--create", branch, "--track", f"origin/{branch}")
        case _:                   return _refuse(f"there is no branch {branch} here or on origin; use create to make it")

    git("status", "-sb")
    return 0


def _refuse(message: str) -> int:
    print(f"ERROR: {message}", file=sys.stderr)
    return 1


def _create_arg_parser() -> ArgumentParser:
    ap = ArgumentParser(description="Switch to a branch, creating it from HEAD if asked")
    ap.add_argument("--branch", required=True,                   help="the branch to switch to")
    ap.add_argument("--create", type=boolean_arg, default=False, help="create it from HEAD first (true or false)")
    return ap


if __name__ == "__main__":
    raise SystemExit(main())
