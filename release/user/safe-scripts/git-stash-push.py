# ---
# description: stash the working tree's uncommitted changes, untracked files included, but never the macromail folder .microspace/mail/ (it stays where it is so a pop never has to un-stage mail) and never anything under a *.agent/ folder (the agents' packages, which only the harness writes, and a stash that took their agent.json left every agent without its name, role and reminders) (git stash push --include-untracked; local op, no network). undo with git-stash-pop. Acts on the checkout you are in (a worktree, or the main checkout), and its first line of output says which.
#
# args:
#   - name:        message
#     description: a label for the stash entry (optional)
#
# when:        you need to set uncommitted work aside
# timeout:     60
# stdout:      git's stash output, then the stash list
# ---

import sys

from argparse import ArgumentParser

from _git import git, git_out, follow_caller


# the macromail folder: agents move messages in and out of it all day, and a stash that took them left them staged after a pop;
# the agent packages: the harness alone writes there, and agent.json may be untracked, so a stash would sweep it all away
LEAVE_OUT = (":(exclude).microspace/mail", ":(exclude,glob)**/*.agent/**")


def main() -> int:
    follow_caller()
    args = _create_arg_parser().parse_args()

    if not git_out("status", "--porcelain", "--untracked-files=all", "--", *LEAVE_OUT).strip():
        print("ERROR: nothing to stash; the working tree is clean (the macromail folder doesn't count)", file=sys.stderr)
        return 1

    git("stash", "push", "--include-untracked", *(["--message", args.message] if args.message else []), "--", *LEAVE_OUT)
    git("stash", "list")
    return 0


def _create_arg_parser() -> ArgumentParser:
    ap = ArgumentParser(description="Stash uncommitted changes, untracked files included")
    ap.add_argument("--message", default=None, help="a label for the stash entry")
    return ap


if __name__ == "__main__":
    raise SystemExit(main())
