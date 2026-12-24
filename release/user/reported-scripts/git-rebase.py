# ---
# description: "rebase the current branch of the checkout you are in (a worktree, or the main checkout) onto main (or another local branch), finish or abort a stopped rebase, stage a resolved file, or show the status, with no prompt (host). The git-update-branch tool aborts on a conflict; this one stops and lists the conflicted files, so you fix them with edit-file, stage them with op add, and resume with op rebase-continue. rebase refuses main itself, a detached HEAD, and modified or staged tracked files (untracked files don't count); it keeps both sides of docs/feedback-log.md (a temporary merge=union attributes file, nothing written in the repo). add stages only the given paths (never everything). rebase-continue resumes once they are staged (core.editor=true, no editor); with push true it then pushes the rewritten branch with --force-with-lease, never main (network op); rebase-abort ends the rebase and restores the branch. It never commits anything but what the rebase replays, and git-push never forces, so push is the way to publish a rebased branch. Its first line of output says which checkout it acted on."
#
# args:
#   - name:        op
#     description: "the operation: rebase, add, rebase-continue, rebase-abort or status"
#     required:    true
#
#   - name:        onto
#     description: "rebase: the local branch to rebase onto (default main)"
#
#   - name:        push
#     description: "rebase-continue: once the rebase finishes, push the branch with --force-with-lease (never main)"
#     arg-type:    boolean
#
#   - name:        paths
#     description: "add: the paths to stage, relative to the repo root, none leaving it"
#     arg-type:    array
#     items:       string
#
# when:        you must rebase a branch onto main here, resolve a conflict, or finish or abort the rebase
# timeout:     120
# stdout:      git's output; when a rebase stops on a conflict, the conflicted files and the next steps (an error, exit 1)
# ---

import sys
import tempfile

from argparse import ArgumentParser
from pathlib  import Path

sys.path.insert(0, str(Path(__file__).absolute().parent.parent / "safe-scripts"))

from _git import boolean_arg, follow_caller, git_ok, git_out, is_clean_tree, paths_arg, repo


OPS       = ("rebase", "add", "rebase-continue", "rebase-abort", "status")
PROTECTED = "main"

# each branch adds an entry at the top of this log, so a rebase keeps both sides
UNION_ATTRIBUTES = "docs/feedback-log.md merge=union\n"


def main() -> int:
    follow_caller()
    args = _create_arg_parser().parse_args()

    match args.op:
        case "rebase":          return rebase(args.onto)
        case "add":             return add(args.paths)
        case "rebase-continue": return resume(args.push)
        case "rebase-abort":    return git("rebase", "--abort")
        case _:                 return git("status", "--short", "--branch")


def rebase(onto: str) -> int:
    if _rebasing():
        return refuse("a rebase is already stopped here; finish it with rebase-continue, or end it with rebase-abort")

    if not (branch := git_out("branch", "--show-current").strip()):
        return refuse("HEAD is detached; switch to the branch to rebase first")

    if branch == PROTECTED:
        return refuse(f"this never rebases {PROTECTED}; switch to the branch to rebase first")

    if not _valid_branch(onto) or not git_ok("rev-parse", "--verify", "--quiet", "--end-of-options", f"refs/heads/{onto}^{{commit}}"):
        return refuse(f"{onto!r} is not a local branch")

    if not is_clean_tree(untracked=False):
        return refuse(f"the working tree is not clean (tracked files are modified or staged; untracked files don't count); commit or discard them before rebasing {branch}")

    return rebase_git(onto)


def resume(push: bool) -> int:
    branch = git_out("branch", "--show-current").strip() if not _rebasing() else _rebased_branch()

    if push and branch in ("", PROTECTED):
        return refuse(f"push never goes to {PROTECTED} or a detached HEAD; nothing was resumed")

    if (code := rebase_git("--continue")) != 0 or not push:
        return code

    return git("push", "--force-with-lease", "origin", f"refs/heads/{branch}:refs/heads/{branch}")


def add(paths: list[str]) -> int:
    if not paths:
        return refuse("add needs paths; this script never stages everything")

    for path in paths:
        parts = Path(path).parts

        if Path(path).is_absolute() or ".." in parts or not parts:
            return refuse(f"{path!r} is not a path inside the repo")

    return git("--literal-pathspecs", "add", "--", *paths)


def rebase_git(*args: str) -> int:
    """
    git rebase with the union attributes and no editor; a stop on a conflict lists the files to resolve
    """
    with tempfile.TemporaryDirectory() as folder:
        attributes = Path(folder) / "attributes"
        attributes.write_text(UNION_ATTRIBUTES, encoding="utf-8")

        code = git("rebase", *args, config=(f"core.attributesFile={attributes}", "core.editor=true"))

    if code != 0 and _rebasing():
        _report_stop()

    return code


def _report_stop() -> None:
    files = git_out("diff", "--name-only", "--diff-filter=U").splitlines()

    print("ERROR: the rebase has stopped and is still in progress.", file=sys.stderr)
    print("Conflicted files:\n" + "\n".join(f"  {name}" for name in files), file=sys.stderr)
    print("Fix each with edit-file, stage it with op add and its path, then run op rebase-continue; or end it with op rebase-abort.", file=sys.stderr)


def _rebasing() -> bool:
    return any(_git_path(name).exists() for name in ("rebase-merge", "rebase-apply"))


def _rebased_branch() -> str:
    """
    The branch a stopped rebase is rewriting, from the head-name git keeps for it
    """
    heads = (_git_path(name) / "head-name" for name in ("rebase-merge", "rebase-apply"))

    names = (head.read_text(encoding="utf-8").strip() for head in heads if head.exists())

    return next((name.removeprefix("refs/heads/") for name in names if name.startswith("refs/heads/")), "")


def _git_path(name: str) -> Path:
    return repo().top / git_out("rev-parse", "--git-path", name).strip()


def _valid_branch(name: str) -> bool:
    return not name.startswith("-") and name != "HEAD" and git_ok("check-ref-format", f"refs/heads/{name}")


def refuse(message: str) -> int:
    print(f"ERROR: {message}", file=sys.stderr)
    return 1


def git(*args: str, config: tuple[str, ...] = ()) -> int:
    return repo().run(args, config).returncode


def _create_arg_parser() -> ArgumentParser:
    ap = ArgumentParser(description="Rebase in the checkout the agent is in, with continue and abort")
    ap.add_argument("--op",    required=True, choices=OPS,       help="the operation")
    ap.add_argument("--onto",                 default=PROTECTED, help="rebase: the branch to rebase onto")
    ap.add_argument("--paths", type=paths_arg, default=[],       help="add: JSON list of paths to stage")
    ap.add_argument("--push",  type=boolean_arg, default=False,  help="rebase-continue: push the branch with --force-with-lease when done")
    return ap


if __name__ == "__main__":
    raise SystemExit(main())
