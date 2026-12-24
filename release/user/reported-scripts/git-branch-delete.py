# ---
# description: "delete branches that have landed, locally and on origin (network op, host). Landed: the tip is an ancestor of main or origin/main, or git cherry against one of them (origin/main only, for a delete on origin) shows no patch missing there (a rebased or cherry-picked landing), or every remaining commit has one on main since the branch point with the same author, author date and subject, touching at least the same files (a rebase that resolved conflicts; the output names each match). Refuses main, the current branch, globs, invalid names and any branch not landed, and goes on with the rest; each branch's result is reported. It fetches origin first, deletes locally with git branch -D only after the check, and on origin only that branch, with a lease on the tip it checked. Use after a branch has been merged into main, instead of git branch -d/-D and git push origin --delete. Acts on the checkout you are in (a worktree, or the main checkout), and its first line of output says which."
#
# args:
#   - name:        branches
#     description: 'the branch names to delete, a list such as ["fix/x", "feat/y"]; a bare name is one branch; no globs'
#     required:    true
#     arg-type:    array
#     items:       string
#
#   - name:        remote
#     description: also delete each branch on origin (true, the default) or only locally (false)
#     arg-type:    boolean
#
# when:        a branch has landed on main and must be deleted, locally and on origin
# timeout:     120
# stdout:      "one line per branch: deleted (where), or refused or failed with the reason; exit 1 if any branch was refused or failed"
# ---

import re
import sys

from argparse  import ArgumentParser
from functools import cache
from pathlib   import Path

sys.path.insert(0, str(Path(__file__).absolute().parent.parent / "safe-scripts"))

from _git import boolean_arg, current_branch, git_ok, git_out, git_result, git_try, has_ref, paths_arg, follow_caller


PROTECTED = "main"
GLOB      = re.compile(r"[*?\[\\]")
ORIGIN_MAIN = "refs/remotes/origin/main"
MAIN_REFS   = ("refs/heads/main", ORIGIN_MAIN)


def main() -> int:
    follow_caller()
    args    = _create_arg_parser().parse_args()
    names   = list(dict.fromkeys(args.branches))
    current = current_branch()

    if not git_try("fetch", "--quiet", "--prune", "origin"):
        print("WARNING: could not fetch origin; checking against the refs already here", file=sys.stderr)

    results = [(name, *_delete(name, current, args.remote)) for name in names]

    for name, ok, message in results:
        print(f"{'ok     ' if ok else 'REFUSED'} {name}: {message}")

    return 0 if all(ok for _, ok, _ in results) else 1


def _delete(name: str, current: str, remote: bool) -> tuple[bool, str]:
    if (reason := _refusal(name, current)):
        return False, reason

    local_tip  = _tip(f"refs/heads/{name}")
    origin_tip = _tip(f"refs/remotes/origin/{name}") if remote else ""

    if not (local_tip or origin_tip):
        return False, "no such branch here" + (" or on origin" if remote else "")

    # a branch about to go from origin must be in origin/main, or the landing would have no copy off this machine
    refs  = (ORIGIN_MAIN,) if origin_tip else MAIN_REFS
    where = f"origin/{PROTECTED} (push {PROTECTED} first)" if origin_tip else f"{PROTECTED} or origin/{PROTECTED}"

    matches: dict[str, str] = {}

    for tip in filter(None, (local_tip, origin_tip)):
        missing, pairs = _missing(tip, refs)

        if missing:
            return False, f"not landed: {tip[:9]} has commits that are not in {where}; missing: {' '.join(missing)}"

        matches.update(pairs)

    deleted: list[str] = []

    if local_tip:
        ok, output = git_result("branch", "-D", name)

        if not ok:
            return False, f"git branch -D failed: {output}"

        deleted.append("local")

    if origin_tip:
        ok, output = git_result("push", "--quiet", f"--force-with-lease=refs/heads/{name}:{origin_tip}", "origin", f":refs/heads/{name}")

        if not ok:
            return False, f"deleted {' and '.join(deleted) or 'nothing'}, but the delete on origin failed: {output}"

        deleted.append("origin")

    return True, "deleted " + " and ".join(deleted) + _matched_note(matches)


def _matched_note(matches: dict[str, str]) -> str:
    if not matches:
        return ""

    pairs = ", ".join(f"{branch[:9]} → {landed[:9]}" for branch, landed in matches.items())
    return f" ({len(matches)} commit{'s' * (len(matches) != 1)} matched by author and subject: {pairs})"


def _refusal(name: str, current: str) -> str:
    if GLOB.search(name):
        return "a glob, not a branch name"

    if name.startswith("-") or name == "HEAD" or not git_ok("check-ref-format", f"refs/heads/{name}"):
        return "not a valid branch name"

    if name == PROTECTED:
        return f"{PROTECTED} is never deleted"

    if name == current:
        return "it is the current branch"

    return ""


def _tip(ref: str) -> str:
    return git_out("rev-parse", ref).strip() if has_ref(ref) else ""


def _missing(tip: str, refs: tuple[str, ...]) -> tuple[list[str], dict[str, str]]:
    """
    Nothing missing when one single ref holds the whole branch, even rebased (with the commits matched by author, if any); else the commits missing from the first ref that could be compared
    """
    present = [ref for ref in refs if has_ref(ref)]

    if any(git_ok("merge-base", "--is-ancestor", tip, ref) for ref in present):
        return [], {}

    compared = {ref: plus for ref in present if (plus := _cherry_plus(ref, tip)) is not None}

    if any(not plus for plus in compared.values()):
        return [], {}

    for ref, plus in compared.items():
        if (pairs := _match_by_author(ref, tip, plus)) is not None:
            return [], pairs

    return ([plus[:9] for plus in next(iter(compared.values()))] if compared else [tip[:9]]), {}


def _cherry_plus(ref: str, tip: str) -> list[str] | None:
    ok, output = git_result("cherry", ref, tip)
    return [line[2:] for line in output.splitlines() if line.startswith("+")] if ok else None


def _match_by_author(ref: str, tip: str, unmatched: list[str]) -> dict[str, str] | None:
    """
    Each unmatched commit of the branch paired one to one with a commit of ref since the branch point (a patch on no branch commit) that a rebase left with the same author, date and subject and at least the same files; None when any has none
    """
    if git_out("rev-list", "--merges", f"{ref}..{tip}").strip():
        return None

    candidates = _cherry_plus(tip, ref) or []
    pairs: dict[str, str] = {}

    for commit in unmatched:
        identity, files = _identity(commit), _files(commit)
        found = next((c for c in candidates if _identity(c) == identity and files <= _files(c)), None)

        if found is None:
            return None

        candidates.remove(found)
        pairs[commit] = found

    return pairs


@cache
def _identity(commit: str) -> str:
    return git_out("log", "-1", "--format=%ae%x00%at%x00%s", commit)


@cache
def _files(commit: str) -> frozenset[str]:
    return frozenset(filter(None, git_out("diff-tree", "-z", "--no-commit-id", "--name-only", "-r", commit).split("\0")))


def _create_arg_parser() -> ArgumentParser:
    ap = ArgumentParser(description="Delete landed branches, locally and on origin")
    ap.add_argument("--branches", required=True, type=paths_arg,   help="the branches to delete: a JSON list, or one name")
    ap.add_argument("--remote",   default=True,  type=boolean_arg, help="also delete on origin (true or false)")
    return ap


if __name__ == "__main__":
    raise SystemExit(main())
