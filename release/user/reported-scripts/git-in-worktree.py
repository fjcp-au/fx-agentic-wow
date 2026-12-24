# ---
# description: "run one git operation (commit, add, switch, push, rebase, rebase-continue, rebase-abort or status) inside a registered git worktree of this microspace, at worktrees/<worktree>, with no prompt. The git tools act on the main checkout only, and the sandbox cannot write a worktree's git data, so this is how an agent working in a worktree commits, switches branch, pushes and rebases. Git is pointed at the worktree's folder in the main repo's .git, never at the worktree's own .git, which the sandbox can write. commit stages only the given paths (never everything), commits only them, and adds the Micah co-author trailer; switch can create the branch; rebase goes onto main by default and keeps both sides of docs/feedback-log.md; add stages only the given paths (to mark a conflict resolved), rebase-continue resumes a stopped rebase once they are staged, rebase-abort ends it; push sets origin as the upstream on a branch's first push and never forces. Network op for push (unsandboxed)"
#
# args:
#   - name:        worktree
#     description: "the worktree's name, [a-z][a-z0-9-]{0,39}; it is worktrees/<name> under the microspace root, must be a registered worktree of this repo, and not a link"
#     required:    true
#
#   - name:        op
#     description: "the operation: commit, add, switch, push, rebase, rebase-continue, rebase-abort or status"
#     required:    true
#
#   - name:        message
#     description: "commit: the commit message (the Co-Authored-By trailer is added for you)"
#
#   - name:        paths
#     description: "commit or add: the paths to stage (and commit), relative to the worktree, none leaving it"
#     arg-type:    array
#     items:       string
#
#   - name:        branch
#     description: "switch: the branch to switch to"
#
#   - name:        create
#     description: "switch: create the branch from the current HEAD first"
#     arg-type:    boolean
#
#   - name:        from
#     description: "switch with create: the branch or commit to start the new branch from (default the current HEAD)"
#
#   - name:        onto
#     description: "rebase: the branch to rebase onto (default main)"
#
# when:        you work in a git worktree and need to commit, switch, push, rebase or see status there
# timeout:     120
# stdout:      git's output for the operation, and for commit the new commit's one-line log entry
# ---

import os
import re
import subprocess
import sys
import tempfile

from argparse    import ArgumentParser
from dataclasses import dataclass
from pathlib     import Path

sys.path.insert(0, str(Path(__file__).absolute().parent.parent / "safe-scripts"))

from _git import TRAILER, boolean_arg, microspace_root, paths_arg


NAME = re.compile(r"[a-z][a-z0-9-]{0,39}")
OPS  = ("commit", "add", "switch", "push", "rebase", "rebase-continue", "rebase-abort", "status")

# every rebase keeps both sides of these files' lines, since each branch adds an entry at the top
UNION_ATTRIBUTES = "docs/feedback-log.md merge=union\n"

def main() -> int:
    args = _create_arg_parser().parse_args()
    tree = Worktree.open(args.worktree)

    match args.op:
        case "commit": return tree.commit(args.message, args.paths)
        case "switch": return tree.switch(args.branch, args.create, args.start)
        case "push":   return tree.push()
        case "rebase": return tree.rebase(args.onto)
        case "rebase-abort": return tree.git("rebase", "--abort")
        case "rebase-continue": return tree.rebase_git("--continue")
        case "add": return tree.add(args.paths)
        case _:        return tree.git("status", "--short", "--branch")


@dataclass(frozen=True)
class Worktree:
    """
    A registered worktree: this process's working directory is the worktree, and git is pointed at its folder in the main repo's .git, so the worktree's own .git (which the sandbox can write) is never read
    """
    admin: Path

    @classmethod
    def open(cls, name: str) -> Worktree:
        if not NAME.fullmatch(name):
            raise SystemExit(f"ERROR: {name!r} is not a valid worktree name ([a-z][a-z0-9-]{{0,39}})")

        root = microspace_root()
        here = _enter(root, name)

        if (admin := _admin_dir(root, here)) is None:
            raise SystemExit(f"ERROR: worktrees/{name} is not a registered worktree of this repo")

        return cls(admin)

    def commit(self, message: str | None, paths: list[str]) -> int:
        if not message or not message.strip():
            raise SystemExit("ERROR: commit needs a message")

        if not paths:
            raise SystemExit("ERROR: commit needs paths; this script never stages everything")

        if (code := self.add(paths)) != 0:
            return code

        if (code := self.git("commit", "--message", message, "--trailer", TRAILER, "--", *paths)) != 0:
            return code

        return self.git("log", "--oneline", "-1")

    def add(self, paths: list[str]) -> int:
        if not paths:
            raise SystemExit("ERROR: add needs paths; this script never stages everything")

        for path in paths:
            _check_inside(path)

        return self.git("add", "--", *paths)

    def switch(self, branch: str | None, create: bool, start: str | None) -> int:
        name = self.branch_name(branch)

        if start is not None and not create:
            raise SystemExit("ERROR: from needs create")

        if start is None:
            return self.git("switch", *(["--create"] if create else []), name)

        return self.git("switch", "--create", name, self.commit_id(start))

    def commit_id(self, rev: str) -> str:
        if rev.startswith("-") or not (full := self.out("rev-parse", "--verify", "--quiet", "--end-of-options", f"{rev}^{{commit}}").strip()):
            raise SystemExit(f"ERROR: {rev!r} does not name a commit")

        return full

    def push(self) -> int:
        if not (name := self.out("branch", "--show-current").strip()):
            raise SystemExit("ERROR: HEAD is detached; switch to a branch first")

        if self.ok("rev-parse", "--verify", "--quiet", "@{upstream}"):
            return self.git("push")

        return self.git("push", "--set-upstream", "origin", name)

    def rebase(self, onto: str) -> int:
        name = self.branch_name(onto)

        if not self.ok("rev-parse", "--verify", "--quiet", "--end-of-options", f"{name}^{{commit}}"):
            raise SystemExit(f"ERROR: {name!r} does not name a commit")

        return self.rebase_git(name)

    def rebase_git(self, *args: str) -> int:
        """
        git rebase with the union attributes, and no editor, whatever the environment or config says
        """
        with tempfile.TemporaryDirectory() as folder:
            attributes = Path(folder) / "attributes"
            attributes.write_text(UNION_ATTRIBUTES, encoding="utf-8")

            return self.git("rebase", *args, config=(f"core.attributesFile={attributes}", "core.editor=true"))

    def branch_name(self, name: str | None) -> str:
        if not name or name.startswith("-") or name == "HEAD" or not self.ok("check-ref-format", f"refs/heads/{name}"):
            raise SystemExit(f"ERROR: {name!r} is not a valid branch name")

        return name

    def git(self, *args: str, config: tuple[str, ...] = ()) -> int:
        return subprocess.run(self._argv(args, config), check=False, env=_git_env()).returncode

    def ok(self, *args: str) -> bool:
        return subprocess.run(self._argv(args), check=False, env=_git_env(), capture_output=True).returncode == 0

    def out(self, *args: str) -> str:
        return subprocess.run(self._argv(args), check=False, env=_git_env(), capture_output=True, text=True).stdout

    def _argv(self, args: tuple[str, ...], config: tuple[str, ...] = ()) -> list[str]:
        setting = [part for entry in config for part in ("-c", entry)]

        return ["git", "--literal-pathspecs", f"--git-dir={self.admin}", "--work-tree=.", *setting, *args]


def _enter(root: Path, name: str) -> Path:
    """
    Open worktrees/name without following a link at either step, and make it the working directory, so a later swap of the folder for a link changes nothing
    """
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW

    try:
        parent = os.open(root / "worktrees", flags)

        try:
            fd = os.open(name, flags, dir_fd=parent)
        finally:
            os.close(parent)
    except OSError:
        raise SystemExit(f"ERROR: worktrees/{name} is not a directory of this microspace, or is a link") from None

    try:
        os.fchdir(fd)
    finally:
        os.close(fd)

    return Path(os.getcwd()).resolve()


def _admin_dir(root: Path, here: Path) -> Path | None:
    """
    The folder in the main repo's .git whose gitdir file names this worktree's .git
    """
    for gitdir in sorted((root / ".git" / "worktrees").glob("*/gitdir")):
        if Path(gitdir.read_text(encoding="utf-8").strip()).parent.resolve() == here:
            return gitdir.parent.resolve()

    return None


def _check_inside(path: str) -> None:
    parts = Path(path).parts

    if Path(path).is_absolute() or ".." in parts or not parts:
        raise SystemExit(f"ERROR: {path!r} is not a path inside the worktree")


def _git_env() -> dict[str, str]:
    """
    No GIT_* variable of the caller reaches git, and git never prompts
    """
    return {key: value for key, value in os.environ.items() if not key.startswith("GIT_")} | {"GIT_TERMINAL_PROMPT": "0"}


def _create_arg_parser() -> ArgumentParser:
    ap = ArgumentParser(description="Run one git operation in a registered worktree")
    ap.add_argument("--worktree", required=True,                    help="the worktree's name")
    ap.add_argument("--op",       required=True, choices=OPS,       help="the operation")
    ap.add_argument("--message",                                    help="commit: the message")
    ap.add_argument("--paths",    type=paths_arg,   default=[],     help="commit: JSON list of paths to stage")
    ap.add_argument("--branch",                                     help="switch: the branch")
    ap.add_argument("--create",   type=boolean_arg, default=False,  help="switch: create the branch (true or false)")
    ap.add_argument("--from",     dest="start",                     help="switch with create: the branch or commit to start from")
    ap.add_argument("--onto",                       default="main", help="rebase: the branch to rebase onto")
    return ap


if __name__ == "__main__":
    raise SystemExit(main())
