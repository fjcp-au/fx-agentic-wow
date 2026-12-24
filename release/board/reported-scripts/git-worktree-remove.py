# ---
# description: "Remove an extra engineer's git worktree from a repo of this macrospace, once its work has landed: runs `git worktree remove worktrees/NAME` in the repo (never --force), on the host, with no prompt; every run is in the audit trail. Refuses a worktree with any uncommitted change or untracked file, and one whose HEAD is not already on main (unlanded commits). Also refuses a path outside the macrospace, a path that isn't a repo's top level, a bad name, a link, and a folder that isn't a registered worktree. With unmerged true it also removes a clean worktree whose HEAD is not on main (its commits stay on its branch). Leaves the worktree's branch alone in both cases: delete a landed branch with git-branch-delete. The partner of git-worktree-add."
#
# args:
#   - name:        repo
#     description: the repo's top-level directory, an absolute path inside the macrospace (e.g. /Users/example/Development/fx-agents/fx-macroscope)
#     required:    true
#
#   - name:        name
#     description: the worktree's name, as given to git-worktree-add (e.g. engineer-3)
#     required:    true
#
#   - name:        unmerged
#     description: remove a clean worktree even when its HEAD is not on main (default false); the branch and its commits stay
#     arg-type:    boolean
#
# when:        an extra engineer's branches have landed on main and its worktree can go
# timeout:     120
# stdout:      git's output, then the repo's worktree list
# ---
"""Remove a landed extra engineer's git worktree from a repo's worktrees/."""

import argparse
import os
import re
import subprocess
import sys

from dataclasses import dataclass
from pathlib     import Path
from typing      import Self


type WorktreeName = str

NAME_PATTERN = re.compile(r"[a-z][a-z0-9-]{0,39}")
BASE_BRANCH  = "main"


class Refusal(Exception): ...


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", required=True)
    parser.add_argument("--name", required=True)
    parser.add_argument("--unmerged", type=boolean_arg, default=False)
    args = parser.parse_args()
    try:
        request = RemovalRequest.from_args(args.repo, args.name, args.unmerged)
        request.remove()
    except Refusal as refusal:
        print(f"ERROR: {refusal}", file=sys.stderr)
        return 2
    except subprocess.CalledProcessError as failure:
        print(f"ERROR: {' '.join(failure.cmd)} failed ({failure.returncode}): {failure.stderr.strip()}", file=sys.stderr)
        return 1
    return 0


@dataclass(frozen=True)
class RemovalRequest:
    repo: Path
    name: WorktreeName
    unmerged: bool = False

    @classmethod
    def from_args(cls, repo: str, name: str, unmerged: bool = False) -> Self:
        if not NAME_PATTERN.fullmatch(name):
            raise Refusal(f"bad worktree name {name!r}: lower-case letters, digits and dashes, starting with a letter")
        path = Path(repo)
        if not path.is_absolute():
            raise Refusal(f"the repo must be an absolute path: {repo!r}")
        path = path.resolve()
        if not path.is_relative_to(macrospace_root()):
            raise Refusal(f"{path} is outside the macrospace")
        if not path.is_dir():
            raise Refusal(f"{path} is not a directory")
        if Path(git(path, "rev-parse", "--show-toplevel")).resolve() != path:
            raise Refusal(f"{path} is not a repo's top level")
        return cls(path, name, unmerged)

    @property
    def worktree(self) -> Path:
        return self.repo / "worktrees" / self.name

    def remove(self) -> None:
        self.check_registered()
        self.check_clean()
        if not self.unmerged:
            self.check_landed()
        print(git(self.repo, "worktree", "remove", "--", f"worktrees/{self.name}"))
        print(f"removed {self.worktree}")
        print(git(self.repo, "worktree", "list"))

    def check_registered(self) -> None:
        if (self.repo / "worktrees").is_symlink() or self.worktree.is_symlink():
            raise Refusal(f"{self.worktree} is, or is under, a link")
        if not self.worktree.is_dir():
            raise Refusal(f"{self.worktree} does not exist")
        listing    = git(self.repo, "worktree", "list", "--porcelain")
        registered = {Path(line.removeprefix("worktree ")).resolve() for line in listing.splitlines() if line.startswith("worktree ")}
        if self.worktree.resolve() not in registered:
            raise Refusal(f"{self.worktree} is not a registered worktree of {self.repo}")

    def check_clean(self) -> None:
        if changes := git(self.worktree, "status", "--porcelain", "--untracked-files=all"):
            raise Refusal(f"{self.worktree} has uncommitted changes or untracked files, so nothing was removed:\n{changes}")

    def check_landed(self) -> None:
        head   = git(self.worktree, "rev-parse", "--verify", "HEAD")
        landed = subprocess.run(["git", "-C", str(self.repo), "merge-base", "--is-ancestor", head, f"refs/heads/{BASE_BRANCH}"],
                                capture_output=True, text=True, timeout=60)
        match landed.returncode:
            case 0: return
            case 1: raise Refusal(f"{self.worktree}'s HEAD ({head[:12]}) is not on {BASE_BRANCH}: land its commits first, so nothing was removed")
            case _: raise Refusal(f"could not compare {head[:12]} with {BASE_BRANCH}: {landed.stderr.strip()}")


def boolean_arg(raw: str) -> bool:
    """
    An argparse type for a boolean argument, which MICA passes as true or false.
    """
    match raw:
        case "true":  return True
        case "false": return False
        case _:       raise argparse.ArgumentTypeError(f"expected true or false, got {raw!r}")


def macrospace_root() -> Path:
    start = Path(os.environ.get("MICA_MICROSPACE_ROOT", "")).resolve()
    for directory in (start, *start.parents):
        if (directory / ".macrospace").is_dir():
            return directory
    raise Refusal("no macrospace found above MICA_MICROSPACE_ROOT")


def git(repo: Path, *arguments: str) -> str:
    result = subprocess.run(["git", "-C", str(repo), *arguments], capture_output=True, text=True, timeout=60, check=True)
    return result.stdout.strip()


if __name__ == "__main__":
    sys.exit(main())
