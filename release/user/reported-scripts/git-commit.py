# ---
# description: commit changes with the Micah co-author trailer; with paths and no all, it commits only those paths, built in a private index, so another agent's staged files are never taken and a commit that lands meanwhile is kept (nothing left to commit is a success); with all, or with nothing named, it stages as git add does and commits what is staged; it waits up to 30 s for a git lock another command holds, and never deletes one. With push, then push the branch to origin as git-push does (network op, so this script is reported). the sandbox keeps .git/ read-only, so this is the way the AI commits. It refuses a link, new or changed, whose target is absolute or leaves the repo (it names the link and unstages it); a link that stays inside the repo is fine. Acts on the checkout you are in (a worktree, or the main checkout), and its first line of output says which.
#
# args:
#   - name:        message
#     description: the commit message (subject line, optional body); the Co-Authored-By trailer is added for you
#     required:    true
#
#   - name:        all
#     description: first stage changes to tracked files (git add --update), never new files or .microspace/mail/ (name those in paths)
#     arg-type:    boolean
#
#   - name:        paths
#     description: commit only these files and directories (new files too), from a private index; with all as well, they are staged first and everything staged is committed
#     arg-type:    array
#     items:       string
#
#   - name:        push
#     description: after the commit, push the branch to origin (setting its upstream if none), tags not included; a refused push leaves the commit made and fails
#     arg-type:    boolean
#
# when:        you have finished a change and want to commit it
# timeout:     120
# stdout:      git's commit summary, then the new commit's one-line log entry, then the push output when push is true
# ---

import sys

from argparse import ArgumentParser
from pathlib  import Path

sys.path.insert(0, str(Path(__file__).absolute().parent.parent / "safe-scripts"))

import os
import re
import time

import _git

from _git import TRAILER, boolean_arg, git, git_ok, git_out, git_result, git_waiting, paths_arg, private_index, staged_links_leaving_repo, follow_caller, upstream_args


TRAILER_LINE = re.compile(r"[A-Za-z][A-Za-z-]*: \S")


def main() -> int:
    follow_caller()
    args = _create_arg_parser().parse_args()

    if not args.message.strip():
        print("ERROR: the commit message is empty", file=sys.stderr)
        return 1

    done = commit_only(args.message, args.paths) if args.paths and not args.all else commit_staged(args.message, args.all, args.paths)

    if done != 0:
        return done

    if args.push:
        git("push", *upstream_args())

    return 0


def commit_staged(message: str, everything: bool, paths: list[str]) -> int:
    if everything and not git_waiting("add", "--update", "--", ":/", ":(exclude,top).microspace/mail"):
        return 1

    if paths and not git_waiting("add", "--", *paths):
        return 1

    if leaving := staged_links_leaving_repo():
        git_ok("--literal-pathspecs", "reset", "--quiet", "--", *leaving)
        refuse_links(leaving, "unstaged now")
        return 1

    if not git_waiting("commit", "--message", message, "--trailer", TRAILER):
        return 1

    git("log", "--oneline", "-1")
    return 0


def commit_only(message: str, paths: list[str]) -> int:
    """
    Build the commit in a private index from HEAD plus the named paths, then move the branch from the HEAD it was built on; if HEAD moved, or a lock is held, build again from the new HEAD, within the wait
    """
    index = Path(git_out("rev-parse", "--absolute-git-dir").strip()) / f"mica-index-{os.getpid()}"

    try:
        done = build_and_move(message, paths, index)
    finally:
        index.unlink(missing_ok=True)
        index.with_name(index.name + ".lock").unlink(missing_ok=True)

    if done is not None:
        return done

    if not git_waiting("reset", "--quiet", "--", *paths):
        print("ERROR: the commit was made, but the shared index could not be updated for the named paths (run git reset -- on them)", file=sys.stderr)
        return 1

    git("log", "--oneline", "-1")
    return 0


def build_and_move(message: str, paths: list[str], index: Path) -> int | None:
    """
    None once the commit is made; otherwise the exit code that ends the run

    The private index lives in the git admin dir, which the sandbox keeps read-only, so no agent can swap it between the link check and write-tree
    """
    deadline = time.monotonic() + _git.LOCK_WAIT

    while True:
        old = head()

        with private_index(index):
            if not git_waiting("read-tree", *([old] if old else ["--empty"])) or not git_waiting("add", "--", *paths):
                return 1

            if leaving := staged_links_leaving_repo():
                refuse_links(leaving, "nothing was staged in the shared index")
                return 1

            tree = git_out("write-tree").strip()

        if tree == (git_out("rev-parse", f"{old}^{{tree}}").strip() if old else git_out("hash-object", "-t", "tree", "/dev/null").strip()):
            print("nothing left to commit: the named paths are already as committed")
            return 0

        new = git_out("commit-tree", tree, *(["-p", old] if old else []), "-m", with_trailer(message)).strip()
        ok, problem = git_result("update-ref", "-m", f"commit: {message.splitlines()[0]}", "HEAD", new, old or "0" * 40)

        if ok:
            return None

        if not _git.LOCK_HELD.search(problem) and head() == old:
            print(f"ERROR: nothing committed: {problem}", file=sys.stderr)
            return 1

        if time.monotonic() >= deadline:
            print(f"ERROR: nothing committed: HEAD did not stay put or is locked for {_git.LOCK_WAIT:g} s: {problem}", file=sys.stderr)
            return 1

        time.sleep(0.2)


def head() -> str:
    ok, found = git_result("rev-parse", "--verify", "--quiet", "HEAD")
    return found if ok else ""


def with_trailer(message: str) -> str:
    body       = message.rstrip()
    last_block = body.split("\n\n")[-1].splitlines()
    joins      = len(body.split("\n\n")) > 1 and all(TRAILER_LINE.match(line) for line in last_block)

    return f"{body}\n{TRAILER}\n" if joins else f"{body}\n\n{TRAILER}\n"


def refuse_links(leaving: dict[str, str], where: str) -> None:
    print(f"ERROR: nothing committed: a link with a target that is absolute or leaves the repo is not committed through this tool ({where}):", file=sys.stderr)
    print(*(f"  {path} -> {target}" for path, target in leaving.items()), sep="\n", file=sys.stderr)


def _create_arg_parser() -> ArgumentParser:
    ap = ArgumentParser(description="Stage and commit, adding the Micah co-author trailer")
    ap.add_argument("--message", required=True,                   help="the commit message")
    ap.add_argument("--all",     type=boolean_arg, default=False, help="git add --update first: tracked files only (true or false)")
    ap.add_argument("--paths",   type=paths_arg,   default=[],    help="JSON list of paths to git add first")
    ap.add_argument("--push",    type=boolean_arg, default=False, help="push the branch to origin after the commit (true or false)")
    return ap


if __name__ == "__main__":
    raise SystemExit(main())
