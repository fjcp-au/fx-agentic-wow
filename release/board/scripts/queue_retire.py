"""
Retire an item's transient agents by command, with no model call and no mail (164855).
The guards are those of the agent-archive tool: only plain names, never a starred agent or the mail recipient, and an active agent is left to the archive's own lock.
"""

import json
import os
import re
import subprocess
import sys
import time
from collections.abc import Callable, Collection, Mapping, Sequence
from pathlib         import Path

type AgentName = str
type Run       = Callable[..., subprocess.CompletedProcess[str]]

PACKAGE_SUFFIX = ".agent"  # a test seam: the sandbox refuses to create *.agent, so tests set it to ".pkg"

PLAIN_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9+._-]*")
ITEM_ID    = re.compile(r"\d{6}")
TIMEOUT    = 50
BY         = "queues"
EARLY      = ("analyst", "investigator", "analysis-reviewer", "designer", "design-reviewer", "arch-reviewer")
BUILT      = ("code-reviewer",)
TESTED     = ("tester", "test-reviewer")
MERGED     = ("engineer",)  # an arch item's engineer merges its own branch after review test, so it stays until publish
PUBLISHED  = ("publisher",)
SANDBOXED  = "Operation not permitted"
WORKTREE   = re.compile(r"bli-(\d{6})(?:-.*)?")

_MICROSPACES: dict[Path, dict[str, Path]] = {}  # one address lookup per root per process: each takes about 1.3 s, often under queues.lock (190029)
BUDGET     = 50
COORDINATOR = "needs the coordinator"
LEFT_TO_HOST = "left to the sweep"
SKIPPED    = frozenset({".git", "tmp", "target", "build", ".build", "node_modules"})
REMOVER    = Path(".microspace") / "reported-scripts" / "git-worktree-remove.py"
REMOVER_FOLDERS = (Path.home() / ".config" / "fx-agents" / "reported-scripts", Path("/opt/homebrew/share/fx-agentic-wow/board/reported-scripts"), Path("/usr/local/share/fx-agentic-wow/board/reported-scripts"))
BRANCH_DELETE = Path.home() / ".config" / "fx-agents" / "reported-scripts" / "git-branch-delete.py"

# 124758: what the queue knows of an item whose worktree is looked at
STATE_OPEN      = "open"
STATE_PUBLISHED = "published"
STATE_FINISHED  = "finished"


def due_roles(stages: Sequence[str], stage: tuple[str, str] | None, finished: bool = False) -> tuple[str, ...] | None:
    """
    The roles whose retire point an item at `stage` has reached, or None for every agent when it is finished (closed, dropped or split).
    A send-back moves the stage back, so it retires nothing that an earlier move had not.
    """
    if finished:
        return None
    if stage is None:
        return ()
    at, state = stages.index(stage[0]), stage[1]

    def reached(name: str, done: bool = False) -> bool:
        return at > stages.index(name) or (at == stages.index(name) and (state == "done" or not done))

    return (
        *(EARLY     if reached("code") else ()),
        *(BUILT     if reached("review-test", done=True) else ()),
        *(TESTED    if reached("publish") else ()),
        *(MERGED    if reached("publish") else ()),
        *(PUBLISHED if reached("install", done=True) else ()),
    )


def retire_item(item: str, codes: Sequence[str], roles: Sequence[str] | None, root: Path, spaces: Mapping[str, Path] | None = None, run: Run = subprocess.run) -> list[str]:
    """
    Retire an item's agents in this microspace and in each repo microspace of `codes` (mail codes, found in `spaces`; `all` is every one), one report line each.
    """
    wanted = [path for code, path in (spaces or {}).items() if "all" in codes or code in codes]
    lines: list[str] = []
    for each in dict.fromkeys([root, *wanted]):
        lines += retire_item_agents(item, each, run, roles)
    return lines


def microspaces(root: Path, run: Run | None = None) -> dict[str, Path]:
    """
    Each microspace's mail code and root, as `fx-macromail addresses` lists them; empty when it can't say.
    With the default runner a non-empty answer is cached per root for the process; a passed `run` bypasses the cache.
    """
    if run is not None:
        return _lookup_microspaces(root, run)
    key = root.resolve()
    if key not in _MICROSPACES and (found := _lookup_microspaces(root, subprocess.run)):
        _MICROSPACES[key] = found
    return dict(_MICROSPACES.get(key, {}))


def _lookup_microspaces(root: Path, run: Run) -> dict[str, Path]:
    try:
        done = run(["fx-macromail", "addresses", "--microbox", str(root)], cwd=root, env=tool_env(), capture_output=True, text=True, timeout=TIMEOUT)
    except (OSError, subprocess.TimeoutExpired):
        return {}
    found: dict[str, Path] = {}
    for line in done.stdout.splitlines() if done.returncode == 0 else []:
        code, _, path = line.strip().partition(" ")
        if not line[:1].isspace() and path.strip().startswith("/") and Path(path.strip()).is_dir():
            found[code] = Path(path.strip())
    return found


def tool_env() -> dict[str, str]:
    # an installed script's PATH lacks ~/.cargo/bin, where fx-microharness lives (102750)
    path = os.pathsep.join([os.environ.get("PATH", ""), str(Path.home() / ".cargo" / "bin"), str(Path.home() / ".local" / "bin")])
    return {**os.environ, "PATH": path}


def retire_item_agents(item: str, root: Path | None = None, run: Run = subprocess.run, roles: Sequence[str] | None = None) -> list[str]:
    """
    One report line per `bli-ITEM-*` agent of the microspace at `root` (default MICA_MICROSPACE_ROOT) in `roles` (None: all): archived, or refused with the reason.
    A refusal is reported, never raised.
    """
    if not ITEM_ID.fullmatch(item):
        return [f"refused: {item!r} is not a 6-digit item id"]
    root  = root if root is not None else Path(os.environ["MICA_MICROSPACE_ROOT"])
    names = item_agents(item, root, roles)
    if not names:
        return []
    recipient = mail_recipient(root, run)
    if recipient is None:
        return [f"refused: can't read the mail recipient: {name} left alone" for name in names]
    return [retire_one(name, root, recipient, run) for name in names]


def package_folders(root: Path) -> tuple[Path, ...]:
    """
    Where a package may be: `agents/` (new agents, 105016), the root (older ones), then `worktrees/`.
    """
    return (root / "agents", root, root / "worktrees")


def package_path(root: Path, name: AgentName) -> Path:
    """
    The package of `name`: the first of `package_folders` that holds it, else where a new one is made, in `agents/`.
    """
    return next((path for folder in package_folders(root) if (path := folder / f"{name}{PACKAGE_SUFFIX}").is_dir()), root / "agents" / f"{name}{PACKAGE_SUFFIX}")


def item_agents(item: str, root: Path, roles: Sequence[str] | None = None) -> list[AgentName]:
    names = sorted({package.name.removesuffix(PACKAGE_SUFFIX) for folder in package_folders(root) for package in folder.glob(f"bli-{item}-*{PACKAGE_SUFFIX}")})
    return [name for name in names if roles is None or is_role(name, item, roles)]


def is_role(name: AgentName, item: str, roles: Sequence[str]) -> bool:
    """
    `bli-ID-engineer-2` and `bli-ID-miha-publisher` are an engineer and a publisher.
    """
    role = re.sub(r"-\d+$", "", name.removeprefix(f"bli-{item}-"))
    return any(role == each or role.endswith(f"-{each}") for each in roles)


def retire_one(name: AgentName, root: Path, recipient: str, run: Run) -> str:
    if (reason := refusal(name, root, recipient)) is not None:
        return f"refused: {name} is {reason}"
    return archive(name, root, run)


def refusal(name: AgentName, root: Path, recipient: str) -> str | None:
    package = package_path(root, name)
    if not PLAIN_NAME.fullmatch(name):
        return "not a plain agent name"
    if read_json(package / "conversation" / "meta.json").get("starred") is True:
        return "starred (unstar it first)"
    if recipient and read_json(package / "agent.json").get("stamp") == recipient:
        return "the mail recipient"
    return None


def archive(name: AgentName, root: Path, run: Run) -> str:
    argv = ["fx-microharness", "--archive-agent", name, "--by", BY]
    try:
        done = run(argv, cwd=root, env=tool_env(), capture_output=True, text=True, timeout=TIMEOUT)
    except (OSError, subprocess.TimeoutExpired) as error:
        return f"refused: {name}: {error}"
    said = (done.stdout + done.stderr).strip() or f"exit {done.returncode}"
    if done.returncode == 0:
        return f"archived: {name}"
    if SANDBOXED in said:
        return f"left to the sweep: {name} (a sandboxed run can't archive)"
    return f"refused: {name}: {said}"


def mail_recipient(root: Path, run: Run) -> str | None:
    """
    The stamp of the microspace's mail recipient, "" when there is none, None when it can't be read.
    """
    try:
        done = run(["fx-macromail", "recipient"], cwd=root, env=tool_env(), capture_output=True, text=True, timeout=TIMEOUT)
    except (OSError, subprocess.TimeoutExpired):
        return None
    if done.returncode != 0:
        return None
    return done.stdout.split(maxsplit=1)[0] if done.stdout.strip() else ""


def retire_worktrees(root: Path, spaces: Mapping[str, Path], state: Callable[[str], str | None], run: Run = subprocess.run, clock: Callable[[], float] = time.monotonic, started: float | None = None) -> list[str]:
    """
    124758: remove the worktrees of finished work, in arch's `root` and in each repo of `spaces`, one report line each (`left alone` for one that stays).
    `started` is when the whole sweep began, so the budget counts the archiving before it.
    `state` says what an item id stands at: STATE_OPEN, STATE_PUBLISHED, STATE_FINISHED, or None for no item or two.
    A dirty worktree is refused with a COORDINATOR line; no removal starts once BUDGET seconds have passed.
    """
    started = clock() if started is None else started
    return [retire_worktree(repo, name, root, state, run, started, clock) for repo in dict.fromkeys([root, *spaces.values()]) for name in worktree_names(repo, run)]


def worktree_names(repo: Path, run: Run) -> list[str]:
    folder = repo / "worktrees"
    if folder.is_symlink():
        return []
    try:
        done = run(["git", "-C", str(repo), "worktree", "list", "--porcelain"], env=tool_env(), capture_output=True, text=True, timeout=TIMEOUT)
    except (OSError, subprocess.TimeoutExpired):
        return []
    found = (Path(line.removeprefix("worktree ")) for line in done.stdout.splitlines() if line.startswith("worktree ")) if done.returncode == 0 else ()
    return sorted(path.name for path in found if path.parent == folder.resolve() and (folder / path.name).is_dir() and not (folder / path.name).is_symlink())


def item_worktrees(item: str, repos: Sequence[Path], run: Run = subprocess.run) -> list[str]:
    """
    020829: the worktrees an item still has; its backlog file stays in the backlog until they are removed.
    """
    return [f"{repo.name}/worktrees/{name}" for repo in dict.fromkeys(repos) for name in worktree_names(repo, run) if (match := WORKTREE.fullmatch(name)) and match.group(1) == item]


def remover(root: Path) -> Path:
    """
    The microspace's own git-worktree-remove.py if it has one, else the package's (122608)
    """
    own = root / REMOVER

    if own.is_file():
        return own

    here = Path(__file__).resolve().parent.parent / "reported-scripts"

    return next((path for folder in (here, *REMOVER_FOLDERS) if (path := folder / REMOVER.name).is_file()), own)


def retire_worktree(repo: Path, name: str, root: Path, state: Callable[[str], str | None], run: Run, started: float, clock: Callable[[], float]) -> str:
    label = f"{repo.name}/worktrees/{name}"
    if (match := WORKTREE.fullmatch(name)) is None:
        return f"left alone: {label} (no item id)"
    item  = match.group(1)
    where = state(item)
    if where is None:
        return f"left alone: {label} (no one item {item})"
    if where == STATE_OPEN:
        return f"left alone: {label} (item {item} is before publish)"
    if any(is_role(each, item, MERGED) for each in item_agents(item, repo)):
        return f"left alone: {label} (an engineer of item {item} is not archived)"
    worktree = repo / "worktrees" / name
    landed   = on_main(worktree, repo, run)
    if landed is None:
        return f"left alone: {label} (can't compare its head with main)"
    if where == STATE_PUBLISHED and not landed:
        return f"left alone: {label} (not on main: it goes when item {item} closes)"
    if (reason := leftovers(worktree, run)) is not None:
        return f"{label}: {COORDINATOR}: {reason}"
    if clock() - started > BUDGET:
        return f"left to the next sweep: {label} (the time budget)"
    argv = [sys.executable, "-I", str(remover(root)), "--repo", str(repo), "--name", name, *([] if landed else ["--unmerged", "true"])]
    try:
        done = run(argv, env={**tool_env(), "MICA_MICROSPACE_ROOT": str(root)}, capture_output=True, text=True, timeout=TIMEOUT + 10)
    except (OSError, subprocess.TimeoutExpired) as error:
        return f"refused: {label}: {error}"
    if done.returncode == 0:
        return f"removed: {label}" + ("" if landed else " (branch not on main, kept)")
    said = (done.stdout + done.stderr).strip() or f"exit {done.returncode}"
    return f"left to the sweep: {label} (a sandboxed run can't remove)" if SANDBOXED in said else f"refused: {label}: {said}"


def retire_branches(repos: Sequence[Path], closed: Collection[str], host: bool, run: Run = subprocess.run) -> list[str]:
    """
    020829: a backstop for a `feat/` or `fix/` branch an engineer left after its item closed: handed to the git-branch-delete script, which checks that it landed on main and deletes it locally, and on origin only from the host (a push is a network call); otherwise kept and listed.
    """
    lines: list[str] = []
    for repo in dict.fromkeys(repos):
        try:
            listed = run(["git", "-C", str(repo), "branch", "--format=%(refname:short)"], env=tool_env(), capture_output=True, text=True, timeout=TIMEOUT)
        except (OSError, subprocess.TimeoutExpired):
            continue
        names = [name for name in listed.stdout.split() if listed.returncode == 0 and name.startswith(("feat/", "fix/")) and {token for token in re.split(r"\D+", name) if len(token) == 6} & set(closed)]
        if names:
            lines += retire_branch(repo, names, host, run)
    return lines


def retire_branch(repo: Path, names: Sequence[str], host: bool, run: Run) -> list[str]:
    """
    One run of the git-branch-delete script for the repo's stray branches; its `ok` and `REFUSED` lines become ours (a refused one is `kept`, for `queues check`).
    """
    label = f"{repo.name} branch"
    if not BRANCH_DELETE.is_file():
        return [f"kept: {label} {', '.join(names)} (the git-branch-delete script is not installed)"]
    argv = [sys.executable, "-I", str(BRANCH_DELETE), "--branches", json.dumps(list(names)), "--remote", "true" if host else "false"]
    try:
        # the script picks its checkout from these two, never from the cwd
        env  = {**{key: value for key, value in tool_env().items() if key != "MICA_CWD"}, "MICA_MICROSPACE_ROOT": str(repo)}
        done = run(argv, cwd=repo, env=env, capture_output=True, text=True, timeout=TIMEOUT + 10)
    except (OSError, subprocess.TimeoutExpired) as error:
        return [f"refused: {label} {', '.join(names)}: {error}"]
    said = [line for line in done.stdout.splitlines() if line.startswith(("ok ", "REFUSED "))]
    if not said:
        return [f"kept: {label} {', '.join(names)} ({(done.stderr or done.stdout).strip() or f'exit {done.returncode}'})"]
    return [f"deleted: {label} {line[3:].strip()}" if line.startswith("ok ") else f"kept: {label} {line.removeprefix('REFUSED ').strip()}" for line in said]


def on_main(worktree: Path, repo: Path, run: Run) -> bool | None:
    """
    Whether the worktree's HEAD is on main; None when it can't be told.
    """
    try:
        head = run(["git", "-C", str(worktree), "rev-parse", "--verify", "HEAD"], capture_output=True, text=True, timeout=TIMEOUT)
        if head.returncode != 0:
            return None
        found = run(["git", "-C", str(repo), "merge-base", "--is-ancestor", head.stdout.strip(), "refs/heads/main"], capture_output=True, text=True, timeout=TIMEOUT)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return {0: True, 1: False}.get(found.returncode)


def leftovers(worktree: Path, run: Run) -> str | None:
    """
    Why the tool must not remove the worktree: an agent's conversation, uncommitted work, or only deletions (a cut-off removal); None when it may go.
    """
    if holds_conversation(worktree):
        return "holds an agent's conversation"
    try:
        done = run(["git", "-C", str(worktree), "status", "--porcelain", "--untracked-files=all"], capture_output=True, text=True, timeout=TIMEOUT)
    except (OSError, subprocess.TimeoutExpired) as error:
        return f"can't read its status: {error}"
    if done.returncode != 0:
        return "can't read its status"
    changes = done.stdout.splitlines()
    if not changes:
        return None
    return "only deletions, likely a cut-off removal" if all(" D" == line[:2] or "D " == line[:2] for line in changes) else "uncommitted changes or untracked files"


def holds_conversation(folder: Path) -> bool:
    """
    Git ignores `*.agent/conversation/`, so a removal would delete it: look for one, as miha's scan walks, skipping build and cache folders.
    """
    try:
        entries = list(folder.iterdir())
    except OSError:
        return False
    for each in entries:
        if each.is_symlink() or not each.is_dir() or each.name in SKIPPED:
            continue
        if each.name == "conversation" and folder.name.endswith(PACKAGE_SUFFIX) or holds_conversation(each):
            return True
    return False


def read_json(path: Path) -> dict[str, object]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}
