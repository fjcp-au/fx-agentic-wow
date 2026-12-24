# ---
# description: "fast-forward the current branch to a local branch, e.g. to land a finished feature branch on main (git merge --ff-only; local op, no network). never makes a merge commit: a diverged history is refused and left to the human. with a fx-agents-arch backlog beside the repo, it also refuses a branch whose item has not passed review test (125841): the item is the 6-digit id in the branch name, or `item`, and its stage must be review-test-done or later; a branch with no id, or an id matching other than one item, is refused with what to do next; when the branch names an id, `item` must agree with it; each merge and each review-test refusal is logged to `.git/merge-ff.jsonl` with branch, item, stage and the old and new HEAD; with no backlog nearby it merges as before. allows modified or staged tracked files the branch does not change, and refuses one it does, naming it (untracked files don't count, but git still refuses a change that would overwrite one); refuses a detached HEAD and invalid branch names. Acts on the main checkout, not a worktree."
#
# args:
#   - name:        branch
#     description: the local branch to fast-forward to, e.g. feature/x
#     required:    true
#   - name:        item
#     description: the backlog item's 6-digit id (or the 14-digit one of its file name), when the branch name carries none (it must agree with an id the branch does carry)
#     required:    false
#
# when:        you need to land a finished feature branch on main without a merge commit
# timeout:     60
# stdout:      git's merge output, then git status -sb; a refusal is an error (exit 1)
# ---

import json
import re
import sys

from argparse import ArgumentParser
from datetime import datetime

from _git        import branch_name, git, git_ok, git_out, has_ref, microspace_root, require_no_overlap
from _stage_gate import queues_home

ITEM_ID  = re.compile(r"(?<!\d)((?:\d{8})?\d{6})(?!\d)")
GIVEN_ID = re.compile(r"(?:\d{8})?\d{6}")
NEXT     = "take the item through review test, or name the right item with item (its 6-digit id; the 14-digit id from its file name when two share the 6)"
TAGS     = re.compile(r"^tags: \[(.*)\]$", re.MULTILINE)
PASSED   = ("review-test-done", "human-review", "regression", "build-release", "publish", "install", "switch-over")
STAGES   = ("analyse", "review-analysis", "design", "review-design", "review-arch", "code", "review-code", "build-test", "test", "review-test", *PASSED[1:])
STATES   = ("todo", "doing", "done")


def main() -> int:
    args    = _create_arg_parser().parse_args()
    branch  = branch_name(args.branch)
    current = git_out("branch", "--show-current").strip()

    if not current:
        return _refuse("HEAD is detached; switch to the branch to merge into first")

    if not has_ref(f"refs/heads/{branch}"):
        return _refuse(f"there is no local branch {branch}")

    if not git_ok("merge-base", "--is-ancestor", "HEAD", f"refs/heads/{branch}"):
        return _refuse(f"{current} has commits that {branch} lacks; a fast-forward is impossible, so the human must merge")

    old = git_out("rev-parse", "HEAD").strip()
    tip = git_out("rev-parse", f"refs/heads/{branch}").strip()

    item, stage, why = _review_test_check(branch, args.item)
    if why is not None:
        _log(branch, item, stage, "refused", old, tip)
        return _refuse(why)

    require_no_overlap(f"branch {branch}", f"refs/heads/{branch}")

    git("merge", "--ff-only", f"refs/heads/{branch}")
    _log(branch, item, stage, "merged", old, tip)
    git("status", "-sb")
    return 0


def _review_test_check(branch: str, item: str | None) -> tuple[str, str, str | None]:
    """
    The item, its stage and why the branch may not land (None when it may); the stage comes from the arch repo's backlog, read only
    """
    base = microspace_root().parent
    if not (base / ".macrospace").is_dir():
        print("note: no macrospace around this repo, so no review test check")
        return "none", "none", None

    backlog = queues_home(base) / "docs" / "product-backlog"
    if not backlog.is_dir():
        print(f"note: no backlog at {backlog}, so no review test check")
        return "none", "none", None

    named = ITEM_ID.search(branch)
    if named is None and item is None:
        return "none", "none", f"{branch} names no backlog item (a 6-digit id): rename the branch, or {NEXT}"

    if named is not None:
        if item is not None and item[-6:] != named.group(1)[-6:]:
            return item, "none", f"{branch} names item {named.group(1)} but item is {item}: the two must agree, so use the branch's own item or rename the branch"
        item = max(item or "", named.group(1), key=len)

    if not GIVEN_ID.fullmatch(item):
        return item, "none", f"{item!r} is not an item id: {NEXT}"

    pattern = f"{item}-*.md" if len(item) == 14 else f"????????{item}-*.md"
    if len(files := sorted(backlog.glob(pattern))) != 1:
        listed = ", ".join(str(file) for file in files) or "none"
        return item, "none", f"{len(files)} backlog items match {item} (matches: {listed}): {NEXT}"

    stage = _stage(files[0].read_text(encoding="utf-8"))
    if stage not in PASSED and not any(stage.startswith(f"{name}-") for name in PASSED[1:]):
        return item, stage, f"item {item} ({files[0]}) is at {stage}, not yet past review test: {NEXT}"

    print(f"item {item} is at {stage}: review test passed")
    return item, stage, None


def _log(branch: str, item: str, stage: str, outcome: str, old: str, tip: str) -> None:
    """
    One line per merge or refusal in the repo's git folder, for the check that every merge passed review test
    """
    path = microspace_root() / git_out("rev-parse", "--git-common-dir").strip() / "merge-ff.jsonl"
    line = {"at": datetime.now().astimezone().isoformat(timespec="seconds"), "branch": branch, "item": item, "stage": stage, "outcome": outcome, "from": old, "to": tip}
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(line) + "\n")


def _stage(text: str) -> str:
    """
    The item's queue stage tag, or none
    """
    found = TAGS.search(text)
    tags  = [tag.strip() for tag in found.group(1).split(",")] if found else []
    return next((tag for tag in tags if tag.rpartition("-")[0] in STAGES and tag.rpartition("-")[2] in STATES), "none")


def _refuse(message: str) -> int:
    print(f"ERROR: {message}", file=sys.stderr)
    return 1


def _create_arg_parser() -> ArgumentParser:
    ap = ArgumentParser(description="Fast-forward the current branch to a local branch")
    ap.add_argument("--branch", required=True, help="the local branch to fast-forward to")
    ap.add_argument("--item", help="the backlog item's 6-digit id (or the 14-digit one of its file name), when the branch name carries none (it must agree with one it does)")
    return ap


if __name__ == "__main__":
    raise SystemExit(main())
