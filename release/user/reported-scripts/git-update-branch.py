# ---
# description: "bring the current branch up to date with the local main, by rebase or merge, optionally pushing it (host). Never acts on main or a detached HEAD; refuses modified or staged tracked files (untracked files don't count); on a conflict it aborts, leaves the branch as it was and says so, and the conflict is the human's to resolve. A merge commit carries the Micah co-author trailer. With push, pushes only that branch, with --force-with-lease, never main. It updates from the local main, so run git-pull-ff first when origin has moved. Use to refresh a feature or fix branch after main has moved, instead of raw git rebase/merge and force-push. Acts on the checkout you are in (a worktree, or the main checkout), and its first line of output says which."
#
# args:
#   - name:        mode
#     description: "rebase (replay the branch's commits on main) or merge (merge main into the branch)"
#     required:    true
#
#   - name:        push
#     description: also push the branch to origin with --force-with-lease (true), or leave it local (false, the default)
#     arg-type:    boolean
#
# when:        a feature or fix branch has fallen behind main and needs main rebased or merged in
# timeout:     300
# stdout:      what it did (rebased, merged, or already up to date), the push if asked, then git status -sb; a conflict or refusal is an error (exit 1)
# ---

import sys

from argparse import ArgumentParser
from pathlib  import Path

sys.path.insert(0, str(Path(__file__).absolute().parent.parent / "safe-scripts"))

from _git import TRAILER, boolean_arg, current_branch, git, git_ok, git_out, git_result, has_ref, require_clean_tree, follow_caller


PROTECTED = "main"


def main() -> int:
    follow_caller()
    args   = _create_arg_parser().parse_args()
    branch = current_branch()

    if not branch:
        return _refuse("HEAD is detached; switch to the branch to update first")

    if branch == PROTECTED:
        return _refuse(f"this never acts on {PROTECTED}; switch to the branch to update first")

    if not has_ref(f"refs/heads/{PROTECTED}"):
        return _refuse(f"there is no local {PROTECTED} to update from")

    require_clean_tree(f"updating {branch}")

    origin_tip = git_out("rev-parse", f"refs/remotes/origin/{branch}").strip() if has_ref(f"refs/remotes/origin/{branch}") else ""

    if args.push and origin_tip and not git_ok("merge-base", "--is-ancestor", origin_tip, "HEAD"):
        return _refuse(f"origin has commits on {branch} that this branch lacks; pull them first (nothing was changed)")

    if git_ok("merge-base", "--is-ancestor", PROTECTED, "HEAD"):
        print(f"{branch} already contains {PROTECTED}")
    elif not _update(args.mode, branch):
        return 1

    if args.push and not _push(branch, origin_tip):
        return 1

    git("status", "-sb")
    return 0


def _update(mode: str, branch: str) -> bool:
    match mode:
        case "rebase":
            ok, output = git_result("rebase", PROTECTED)
            abort      = ("rebase", "--abort")
            done       = f"rebased {branch} onto {PROTECTED}"
            failed     = f"rebase {branch} onto {PROTECTED}"
        case _:
            ok, output = git_result("merge", "--no-edit", "--message", f"Merge branch '{PROTECTED}' into {branch}\n\n{TRAILER}", PROTECTED)
            abort      = ("merge", "--abort")
            done       = f"merged {PROTECTED} into {branch}"
            failed     = f"merge {PROTECTED} into {branch}"

    if ok:
        print(done)
        return True

    if git_ok(*abort):
        print(f"ERROR: could not {failed} (a conflict, usually); I aborted, and {branch} is as it was. Resolve it by hand.\n{output}", file=sys.stderr)
    else:
        print(f"ERROR: could not {failed}, and the abort failed too: the repo may be mid-{mode}; resolve it by hand.\n{output}", file=sys.stderr)

    return False


def _push(branch: str, origin_tip: str) -> bool:
    ref        = f"refs/heads/{branch}"
    ok, output = git_result("push", f"--force-with-lease={ref}:{origin_tip}", "origin", f"{ref}:{ref}")

    if not ok:
        print(f"ERROR: the push of {branch} was refused (the lease failed if someone else pushed to it); nothing was forced.\n{output}", file=sys.stderr)
        return False

    print(f"pushed {branch} to origin with --force-with-lease")
    return True


def _refuse(message: str) -> int:
    print(f"ERROR: {message}", file=sys.stderr)
    return 1


def _create_arg_parser() -> ArgumentParser:
    ap = ArgumentParser(description="Update the current branch from main, by rebase or merge")
    ap.add_argument("--mode", required=True, choices=("rebase", "merge"), help="rebase or merge")
    ap.add_argument("--push", default=False, type=boolean_arg,            help="push the branch with --force-with-lease (true or false)")
    return ap


if __name__ == "__main__":
    raise SystemExit(main())
