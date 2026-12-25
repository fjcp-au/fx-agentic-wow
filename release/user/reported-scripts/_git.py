"""
git helpers shared by the git-* scripts; every command runs in the one repo selected for the run: the main checkout,
or, for a tool that calls follow_caller(), the checkout the agent is in (the only module that reads MICA_CWD)
"""

from __future__ import annotations

import json
import os
import posixpath
import re
import subprocess
import sys
import time

from argparse        import ArgumentTypeError
from collections.abc import Iterator
from contextlib      import contextmanager
from dataclasses     import dataclass
from pathlib         import Path


TRAILER = "Co-Authored-By: Micah <micah@ai.fjcp.au>"

WORKTREE_NAME = re.compile(r"[a-z][a-z0-9-]{0,39}")

LOCK_WAIT = 30.0

LOCK_HELD = re.compile(r"\.lock'?: File exists|cannot lock ref|Another git process")

GITHUB = re.compile(r"(?:git@github\.com:|ssh://git@github\.com/|https://github\.com/)([\w.-]+/[\w.-]+?)(?:\.git)?/?")


def microspace_root() -> Path:
    try:
        return Path(os.environ["MICA_MICROSPACE_ROOT"])
    except KeyError:
        raise SystemExit(
            "ERROR: MICA_MICROSPACE_ROOT is not set; run this script through MICA, "
            "or set it to the repo's root directory when running it by hand"
        ) from None


@dataclass(frozen=True)
class Repo:
    """
    A checkout git acts on: the main one, run from the root, or a registered worktree, entered with fchdir and addressed
    through its folder in the main repo's .git, so the worktree's own .git (which the sandbox can write) is never read
    """
    top:   Path
    label: str
    admin: Path | None = None

    @classmethod
    def main(cls) -> Repo:
        return cls(microspace_root(), "in the main checkout")

    @classmethod
    def of_caller(cls) -> Repo:
        """
        The checkout MICA_CWD (untrusted text) is in; none set, or the root, or worktrees/ itself, is the main checkout
        """
        root  = microspace_root()
        parts = _caller_parts(root)

        match parts:
            case ["worktrees", name, *below]:
                return cls._worktree(root, name, below)
            case ["worktrees"] | []:
                return cls.main()
            case _:
                _refuse_nested(root, parts)
                return cls.main()

    @classmethod
    def _worktree(cls, root: Path, name: str, below: list[str]) -> Repo:
        if not WORKTREE_NAME.fullmatch(name):
            raise SystemExit(f"ERROR: {name!r} is not a valid worktree name ([a-z][a-z0-9-]{{0,39}})")

        here = _enter(root, name)

        if (admin := _admin_dir(root, here)) is None:
            raise SystemExit(f"ERROR: worktrees/{name} is not a registered worktree of this repo")

        _refuse_nested(Path(), below, shown=f"worktrees/{name}")
        return cls(here, f"in worktrees/{name}", admin)

    def argv(self, args: tuple[str, ...], config: tuple[str, ...] = ()) -> list[str]:
        setting = [part for entry in config for part in ("-c", entry)]
        where   = [f"--git-dir={self.admin}", "--work-tree=."] if self.admin else []

        return ["git", *where, *setting, *args]

    def run(self, args: tuple[str, ...], config: tuple[str, ...] = (), **options) -> subprocess.CompletedProcess:
        # a worktree is the process's working directory already, entered by fd; the main checkout is the root
        return subprocess.run(self.argv(args, config), cwd=None if self.admin else self.top, env=_git_env(), check=False, **options)


_selected: Repo | None = None


def repo() -> Repo:
    return _selected or Repo.main()


def follow_caller() -> Repo:
    """
    Make this run's git helpers act on the checkout the agent is in, and say which, as the first line of output
    """
    global _selected

    _selected = Repo.of_caller()
    print(_selected.label, flush=True)
    return _selected


def _caller_parts(root: Path) -> list[str]:
    """
    The parts of MICA_CWD below the root, or none when it is unset; text not lexically under the root is refused
    """
    if not (raw := os.environ.get("MICA_CWD")):
        return []

    try:
        parts = list(Path(raw).relative_to(root).parts)
    except ValueError:
        raise SystemExit(f"ERROR: MICA_CWD ({raw}) is not inside this microspace") from None

    if ".." in parts:
        raise SystemExit(f"ERROR: MICA_CWD ({raw}) is not a plain path inside this microspace")

    return parts


def _refuse_nested(base: Path, parts: list[str], shown: str = "") -> None:
    """
    A folder with its own .git between the caller and the top of the checkout is another repo; lstat only, nothing in it is read
    """
    here = base

    for part in parts:
        here = here / part

        if os.path.lexists(here / ".git"):
            name = "/".join(filter(None, (shown, *parts[: parts.index(part) + 1])))
            raise SystemExit(f"ERROR: {name} is a repo of its own; the git tools act on this microspace's repo and its worktrees only")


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


_extra_env: dict[str, str] = {}


@contextmanager
def private_index(path: Path) -> Iterator[None]:
    """
    Every git command in the block reads and writes this index file, not the checkout's shared one
    """
    _extra_env["GIT_INDEX_FILE"] = str(path)

    try:
        yield
    finally:
        _extra_env.clear()


def _git_env() -> dict[str, str]:
    """
    No GIT_* variable of the caller reaches git (the private index apart), and git never prompts
    """
    return {key: value for key, value in os.environ.items() if not key.startswith("GIT_")} | {"GIT_TERMINAL_PROMPT": "0"} | _extra_env


def git_waiting(*args: str, input: str | None = None) -> bool:
    """
    Run git with its output shown, and while another git command holds a lock it needs, run just this command again for up to LOCK_WAIT seconds; report success
    """
    deadline = time.monotonic() + LOCK_WAIT

    while True:
        result = repo().run(args, text=True, capture_output=True, input=input)

        if result.returncode == 0 or not LOCK_HELD.search(result.stderr) or time.monotonic() >= deadline:
            sys.stdout.write(result.stdout)
            sys.stderr.write(result.stderr)
            return result.returncode == 0

        time.sleep(0.2)


def git(*args: str) -> None:
    if (result := repo().run(args)).returncode != 0:
        raise SystemExit(result.returncode)


def git_out(*args: str) -> str:
    result = repo().run(args, text=True, capture_output=True)

    if result.returncode != 0:
        sys.stderr.write(result.stderr)
        raise SystemExit(result.returncode)

    return result.stdout


def git_try(*args: str) -> bool:
    """
    Run git with its output shown, reporting failure instead of exiting on it
    """
    return repo().run(args).returncode == 0


def git_ok(*args: str) -> bool:
    return repo().run(args, capture_output=True).returncode == 0


def git_result(*args: str) -> tuple[bool, str]:
    """
    Run git capturing its output, and report whether it succeeded along with what it printed (stdout, then stderr)
    """
    result = repo().run(args, text=True, capture_output=True)

    return result.returncode == 0, (result.stdout + result.stderr).strip()


def upstream_args() -> list[str]:
    """
    Only a branch with no upstream gets one; a detached HEAD falls through to a bare push, which git refuses
    """
    if git_ok("rev-parse", "--verify", "--quiet", "@{upstream}"):
        return []

    if branch := git_out("branch", "--show-current").strip():
        return ["--set-upstream", "origin", branch]

    return []


def current_branch() -> str:
    """
    The checked-out branch, or an empty string when HEAD is detached
    """
    return git_out("branch", "--show-current").strip()


def commit_id(rev: str) -> str:
    """
    The full hash of the commit rev names; --end-of-options keeps a rev like --foo from reading as an option
    """
    result = repo().run(("rev-parse", "--verify", "--quiet", "--end-of-options", f"{rev}^{{commit}}"), text=True, capture_output=True)

    if result.returncode != 0:
        raise SystemExit(f"ERROR: {rev!r} does not name a commit")

    return result.stdout.strip()


def branch_name(name: str) -> str:
    """
    The name, if it is a valid local branch name; check-ref-format alone allows a leading - and HEAD
    """
    if name.startswith("-") or name == "HEAD" or not git_ok("check-ref-format", f"refs/heads/{name}"):
        raise SystemExit(f"ERROR: {name!r} is not a valid branch name")

    return name


def github_repo() -> str:
    """
    origin's GitHub repo as owner/name, from the configured URL (git remote get-url would apply insteadOf rewrites)
    """
    url = git_out("config", "--get", "remote.origin.url").strip()

    if not (match := GITHUB.fullmatch(url)):
        raise SystemExit(f"ERROR: origin ({url}) is not a GitHub repo")

    return match.group(1)


def has_ref(ref: str) -> bool:
    return git_ok("rev-parse", "--verify", "--quiet", "--end-of-options", ref)


def boolean_arg(raw: str) -> bool:
    """
    An argparse type for a boolean argument, which MICA passes as true or false
    """
    match raw:
        case "true":  return True
        case "false": return False
        case _:       raise ArgumentTypeError(f"expected true or false, got {raw!r}")


def paths_arg(raw: str) -> list[str]:
    """
    An argparse type for a list of paths, which MICA passes as JSON text; a bare string is one path
    """
    if not raw.startswith("["):
        return [raw]

    try:
        value = json.loads(raw)
    except json.JSONDecodeError as e:
        raise ArgumentTypeError(f"not a valid JSON list ({e})") from None

    if not all(isinstance(p, str) and p for p in value):
        raise ArgumentTypeError("expected a list of non-empty strings")

    return value


def staged_links_leaving_repo() -> dict[str, str]:
    """
    The links the index adds or changes against HEAD whose target is absolute or leaves the repo, each by path with its target; a link that stays inside the repo is fine
    """
    records = git_out("diff", "--cached", "--raw", "-z", "--no-renames", "--no-abbrev").split("\0")
    leaving = {}

    for meta, path in zip(records[0::2], records[1::2]):
        _, new_mode, _, new_id, _ = meta.split()

        if new_mode == "120000" and _leaves_repo(path, target := git_out("cat-file", "blob", new_id)):
            leaving[path] = target

    return leaving


def _leaves_repo(path: str, target: str) -> bool:
    if posixpath.isabs(target):
        return True

    resolved = posixpath.normpath(posixpath.join(posixpath.dirname(path), target))
    return resolved == ".." or resolved.startswith("../")


def is_clean_tree(untracked: bool = True) -> bool:
    """
    Whether nothing is modified or staged, and, unless untracked is false, nothing is untracked either
    """
    return not git_out("status", "--porcelain", f"--untracked-files={'all' if untracked else 'no'}").strip()


def require_clean_tree(action: str) -> None:
    """
    Refuse when a tracked file is modified or staged; untracked files don't count (macromail leaves some in the tree all
    day), and git itself refuses a switch, merge or rebase that would overwrite one, with its own message
    """
    if not is_clean_tree(untracked=False):
        raise SystemExit(f"ERROR: the working tree is not clean (tracked files are modified or staged; untracked files don't count); resolve local changes before {action}")


def dirty_overlap(ref: str) -> list[str]:
    """
    The tracked files that are modified or staged now and that ref changes relative to HEAD (call it once HEAD is an ancestor of ref)
    """
    tip      = commit_id(ref)
    dirty    = set(git_out("diff", "--name-only", "--no-renames", "-z", "HEAD", "--").split("\0"))
    dirty   |= set(git_out("diff", "--cached", "--name-only", "--no-renames", "-z", "HEAD", "--").split("\0"))
    incoming = set(git_out("diff", "--name-only", "--no-renames", "-z", "HEAD", tip, "--").split("\0"))

    return sorted((dirty & incoming) - {""})


def require_no_overlap(action: str, ref: str) -> None:
    """
    Refuse when a file modified or staged here is also changed by the incoming commits; git leaves the other dirty files alone
    """
    if files := dirty_overlap(ref):
        raise SystemExit(f"ERROR: these files are modified or staged here and {action} also changes them: {', '.join(files)}. Their owner commits them first, or tell arch/tech-lead. Never stash or reset in this checkout.")
