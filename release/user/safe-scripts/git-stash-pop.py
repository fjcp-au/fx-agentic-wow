# ---
# description: re-apply a stash entry and drop it (git stash pop; local op, no network). refuses a tree with modified or staged tracked files (untracked files don't count) and an entry whose untracked files would land on files already here; on a conflict it puts the tree back as it was and git keeps the entry, so nothing is lost. Acts on the checkout you are in (a worktree, or the main checkout), and its first line of output says which.
#
# args:
#   - name:        index
#     description: which entry to pop, as listed by git stash list (stash@{index}); default the newest entry made on the current branch (a repo's stash list is shared by all its worktrees, so entry 0 may be another's); an explicit index pops any entry
#     arg-type:    integer
#
# when:        you need to re-apply and drop a stashed set of changes
# timeout:     60
# stdout:      git's stash-pop output; a dirty tree, a missing entry or a conflict is an error (exit 1)
# ---

import os
import sys

from argparse import ArgumentParser, ArgumentTypeError

from _git import current_branch, follow_caller, git, git_ok, git_out, git_try, repo, require_clean_tree


def main() -> int:
    follow_caller()
    args = _create_arg_parser().parse_args()

    require_clean_tree("popping a stash")

    if (index := args.index if args.index is not None else _newest_on_branch()) is None:
        print(f"ERROR: there is no stash entry made on branch {current_branch() or '(detached HEAD)'}; give an index to pop another", file=sys.stderr)
        return 1

    entry = f"stash@{{{index}}}"

    if not git_ok("rev-parse", "--verify", "--quiet", f"refs/{entry}"):
        print(f"ERROR: there is no stash entry {entry}", file=sys.stderr)
        return 1

    if clashes := [p for p in _untracked_names(entry) if os.path.lexists(repo().top / p)]:
        print(f"ERROR: {entry} holds untracked files that would overwrite files here: {', '.join(map(repr, clashes))}; nothing was changed; the entry is kept\n{_holds(entry)}", file=sys.stderr)
        return 1

    if not git_try("stash", "pop", entry):
        _restore_clean_tree(entry)
        print(f"ERROR: popping {entry} conflicted; the tree is back as it was, and the entry is kept\n{_holds(entry)}", file=sys.stderr)
        return 1

    return 0


def _newest_on_branch() -> int | None:
    """
    The newest entry whose subject (On <branch>: or WIP on <branch>:) names the current branch; none for a detached HEAD
    """
    if not (branch := current_branch()):
        return None

    for index, subject in enumerate(git_out("stash", "list", "--format=%gs").splitlines()):
        made_on = subject.removeprefix("WIP").removeprefix(" ").removeprefix("on ").removeprefix("On ")

        if made_on != subject and made_on.partition(":")[0] == branch:
            return index

    return None


def _holds(entry: str) -> str:
    """
    What a kept entry still holds, so a failed pop says what is safe in it: its changed tracked files and its untracked ones
    """
    tracked   = [p for p in git_out("diff", "--name-only", f"{entry}^1", entry).splitlines() if p]
    untracked = _untracked_names(entry)

    return "\n".join(
        f"  {entry} holds {len(names)} {kind} file{'' if len(names) == 1 else 's'}: {', '.join(names[:5])}{', ...' if len(names) > 5 else ''}"
        for kind, names in (("tracked", tracked), ("untracked", untracked)) if names
    )


def _restore_clean_tree(entry: str) -> None:
    """
    No tracked file was modified before the pop, so a hard reset drops only what the pop applied; none of the entry's
    untracked files (its third parent) was here before it (main checks), so removing them by name drops only what the
    pop created, and the user's other untracked files are not touched; all of it is still in the entry
    """
    git("reset", "--hard", "--quiet")

    # with no pathspec git clean would clean every untracked file, not none
    if untracked := _untracked_names(entry):
        git("--literal-pathspecs", "clean", "--force", "--quiet", "--", *untracked)


def _untracked_names(entry: str) -> list[str]:
    """
    The paths of the untracked files the entry holds, which git keeps in its third parent
    """
    if not git_ok("rev-parse", "--verify", "--quiet", f"{entry}^3"):
        return []

    return [p for p in git_out("ls-tree", "-r", "-z", "--name-only", f"{entry}^3").split("\0") if p]


def _index(raw: str) -> int:
    if not raw.isdigit():
        raise ArgumentTypeError(f"expected a stash index (0 or more), got {raw!r}")

    return int(raw)


def _create_arg_parser() -> ArgumentParser:
    ap = ArgumentParser(description="Pop a stash entry onto a clean tree")
    ap.add_argument("--index", type=_index, default=None, help="the entry to pop (stash@{index}); default the newest on the current branch")
    return ap


if __name__ == "__main__":
    raise SystemExit(main())
