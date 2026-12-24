# ---
# description: undo a commit by adding a new commit that reverses it, with the Micah co-author trailer (git revert; local op, no network). history is never rewritten. refuses a tree with modified or staged tracked files (untracked files don't count, but git still refuses a change that would overwrite one) and merge commits; on a conflict, or when the revert would change nothing, it aborts and leaves the tree as it was. Acts on the checkout you are in (a worktree, or the main checkout), and its first line of output says which.
#
# args:
#   - name:        commit
#     description: the commit to revert (a hash, or a revision such as HEAD or HEAD~2)
#     required:    true
#
# when:        you need to undo a commit by adding a new commit that reverses it
# timeout:     60
# stdout:      git's revert and commit output, then the new commit's one-line log entry; a refusal or an abort is an error (exit 1)
# ---

import sys

from argparse import ArgumentParser

from _git import TRAILER, commit_id, git, git_out, git_try, require_clean_tree, follow_caller


def main() -> int:
    follow_caller()
    args = _create_arg_parser().parse_args()

    require_clean_tree("reverting a commit")
    commit = commit_id(args.commit)

    if len(git_out("rev-list", "--parents", "--max-count=1", commit).split()) > 2:
        print(f"ERROR: {args.commit} is a merge commit; reverting one is left to the human", file=sys.stderr)
        return 1

    if not (git_try("revert", "--no-commit", commit) and git_try("commit", "--no-edit", "--trailer", TRAILER)):
        git("revert", "--abort")
        print(f"ERROR: reverting {args.commit} conflicted or would change nothing; aborted, and the tree is as it was", file=sys.stderr)
        return 1

    git("log", "--oneline", "-1")
    return 0


def _create_arg_parser() -> ArgumentParser:
    ap = ArgumentParser(description="Revert a commit with a new commit, adding the Micah co-author trailer")
    ap.add_argument("--commit", required=True, help="the commit to revert")
    return ap


if __name__ == "__main__":
    raise SystemExit(main())
