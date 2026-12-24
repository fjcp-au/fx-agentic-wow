# ---
# description: "Add a git worktree for an extra engineer in a repo of this macrospace: runs `git worktree add --detach worktrees/NAME main` in the repo, on the host, with no prompt; every run is in the audit trail. The worktree starts detached at main, so main stays free for the lead to land branches; the engineer makes its step branch there. If the repo doesn't ignore `worktrees/`, adds `/worktrees/` to the repo's .git/info/exclude first. Refuses a path outside the macrospace, a path that isn't a repo's top level, a bad name, and a worktree that already exists. For the macrospace's worktree way of working (AGENTS.md, \"Several engineers in one repo\"): only when arch has asked for one."
#
# args:
#   - name:        repo
#     description: the repo's top-level directory, an absolute path inside the macrospace (e.g. /Users/example/Development/fx-agents/fx-macroscope)
#     required:    true
#
#   - name:        name
#     description: the worktree's name, the engineer's agent name (e.g. engineer-3); lower-case letters, digits and dashes
#     required:    true
#
# when:        an extra engineer in a repo needs its own git worktree under worktrees/
# timeout:     120
# stdout:      git's output, then the repo's worktree list
# ---
"""Add a git worktree under a repo's worktrees/, for an extra engineer."""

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
IGNORE_LINE  = "/worktrees/"


class Refusal(Exception): ...


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", required=True)
    parser.add_argument("--name", required=True)
    args = parser.parse_args()
    try:
        request = WorktreeRequest.from_args(args.repo, args.name)
        request.add()
    except Refusal as refusal:
        print(f"ERROR: {refusal}", file=sys.stderr)
        return 2
    except subprocess.CalledProcessError as failure:
        print(f"ERROR: {' '.join(failure.cmd)} failed ({failure.returncode}): {failure.stderr.strip()}", file=sys.stderr)
        return 1
    return 0


@dataclass(frozen=True)
class WorktreeRequest:
    repo: Path
    name: WorktreeName

    @classmethod
    def from_args(cls, repo: str, name: str) -> Self:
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
        return cls(path, name)

    @property
    def worktrees(self) -> Path:
        return self.repo / "worktrees"

    def add(self) -> None:
        if self.worktrees.is_symlink():
            raise Refusal(f"{self.worktrees} is a link")
        if (self.worktrees / self.name).exists() or (self.worktrees / self.name).is_symlink():
            raise Refusal(f"{self.worktrees / self.name} already exists")
        git(self.repo, "rev-parse", "--verify", "--end-of-options", f"refs/heads/{BASE_BRANCH}")
        self.ensure_ignored()
        print(git(self.repo, "worktree", "add", "--detach", "--", f"worktrees/{self.name}", BASE_BRANCH))
        print(git(self.repo, "worktree", "list"))

    def ensure_ignored(self) -> None:
        probe = subprocess.run(["git", "-C", str(self.repo), "check-ignore", "-q", "--", f"worktrees/{self.name}"], capture_output=True, text=True)
        if probe.returncode == 0:
            return
        exclude = Path(git(self.repo, "rev-parse", "--path-format=absolute", "--git-common-dir")) / "info" / "exclude"
        if exclude.is_symlink():
            raise Refusal(f"{exclude} is a link")
        exclude.parent.mkdir(exist_ok=True)
        existing = exclude.read_text(encoding="utf-8") if exclude.exists() else ""
        separator = "" if existing == "" or existing.endswith("\n") else "\n"
        exclude.write_text(f"{existing}{separator}{IGNORE_LINE}\n", encoding="utf-8")
        print(f"added {IGNORE_LINE} to {exclude}")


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
