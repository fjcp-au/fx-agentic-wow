"""
Fixtures for testing the safe scripts in-process against throwaway git repos
"""

import ast
import os
import runpy
import functools
import subprocess
import sys

from collections.abc import Callable, Sequence
from dataclasses     import dataclass
from pathlib         import Path

import pytest
import time

# the measures tests write their times in +08:00 and the code reads the machine's zone: pin it
os.environ["TZ"] = "Australia/Perth"
time.tzset()


USER_DIR     = Path(__file__).parent.parent.parent / "release" / "user"
SCRIPTS_DIR  = USER_DIR / "safe-scripts"
REPORTED_DIR = USER_DIR / "reported-scripts"
LOCAL_REPORTED_DIR = USER_DIR / "local-reported-scripts"
UNSAFE_DIR   = USER_DIR / "unsafe-scripts"
MISK_DIR     = Path.home() / "Development" / "fx-agents" / "fx-microskills"  # helpers that stay in misk: _sandbox, _links, _repo_config

sys.path.insert(0, str(SCRIPTS_DIR))
sys.path.append(str(REPORTED_DIR))
sys.path.append(str(UNSAFE_DIR))
for stays in (MISK_DIR / "unsafe-scripts", MISK_DIR / "safe-scripts"):
    sys.path.append(str(stays))

import _git
import _red_alert
try:
    import _sandbox
except ModuleNotFoundError:  # 050001: a public user has no private misk checkout; the tests that need it are skipped
    _sandbox = None


def misk_absent() -> bool:
    try:
        return not MISK_DIR.is_dir()
    except OSError:
        return True


def scripts_needing_misk() -> tuple[str, ...]:
    """
    050001: the stems of the shipped scripts that import a helper (a name with a leading underscore) found nowhere in the package, so it lives only in misk
    """
    dirs   = (SCRIPTS_DIR, REPORTED_DIR, UNSAFE_DIR, LOCAL_REPORTED_DIR)
    shipped = {p.stem for d in dirs if d.is_dir() for p in d.glob("*.py")}
    needing = []
    for d in dirs:
        for path in d.glob("*.py") if d.is_dir() else ():
            for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
                names = [a.name for a in node.names] if isinstance(node, ast.Import) else [node.module or ""] if isinstance(node, ast.ImportFrom) and not node.level else []
                if any((top := n.split(".")[0]).startswith("_") and not top.startswith("__") and top not in shipped for n in names):
                    needing.append(path.stem)
                    break
    return tuple(needing)


NEEDS_MISK = scripts_needing_misk() if misk_absent() else ()

pytest_plugins = ["fake_processes", "queue_code_setup"]

type ExitCode  = int
type RunScript = Callable[..., ExitCode]

MAILING_TESTS = ("queue_code", "test_queue_scripts.py", "test_stage_move.py")

CLT = "/Library/Developer/CommandLineTools"


@pytest.fixture(autouse=True)
def no_ambient_red_alert(monkeypatch: pytest.MonkeyPatch, tmp_path_factory: pytest.TempPathFactory) -> None:
    # 090533: the real record may be on, so no test reads it
    monkeypatch.setattr(sys.modules["_red_alert"], "RECORD", tmp_path_factory.mktemp("red-alert") / "red-alert.toml")


@pytest.fixture(autouse=True)
def developer_dir_for_apple_git(monkeypatch: pytest.MonkeyPatch) -> None:
    """
    102339: in the sandbox /usr/bin/git (Apple's shim) starts xcodebuild on every call, about 3 s,
    unless DEVELOPER_DIR names the Command Line Tools.
    """
    if os.path.isdir(CLT):
        monkeypatch.setenv("DEVELOPER_DIR", CLT)


@pytest.fixture(autouse=True)
def no_ambient_agent(monkeypatch: pytest.MonkeyPatch) -> None:
    # 015748: the role check reads the caller from MICA_AGENT, so a run inside an item agent must not leak in
    monkeypatch.delenv("MICA_AGENT", raising=False)


@pytest.fixture(autouse=True)
def fake_fx_macromail(request: pytest.FixtureRequest, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path | None:
    """
    Stands in for `fx-macromail` in subprocess.run for the tests of the queue code, so none posts to the real outbox; what it was sent is in the returned log.
    A test that sets its own PATH, or its own subprocess.run, cannot undo it: the call never reaches a program.
    """
    if not any(part in MAILING_TESTS for part in request.path.parts):
        return None
    log  = tmp_path / "fake-fx-macromail.log"
    real = subprocess.run

    def run(args: Sequence[str], *rest: object, **kwargs: object) -> subprocess.CompletedProcess[str]:
        if not args or Path(str(args[0])).name != "fx-macromail":
            return real(args, *rest, **kwargs)  # type: ignore[call-overload, no-any-return]
        with log.open("a", encoding="utf-8") as handle:
            handle.write(f"{' '.join(map(str, args[1:]))}\n{kwargs.get('input') or ''}")
        return subprocess.CompletedProcess(args, 0, "", "")

    monkeypatch.setattr(subprocess, "run", run)
    return log


@dataclass
class Repo:
    root:   Path
    origin: Path

    def git(self, *args: str) -> str:
        return subprocess.run(["git", *args], cwd=self.root, check=True, text=True, capture_output=True).stdout

    def write(self, name: str, text: str = "x\n") -> Path:
        (path := self.root / name).write_text(text, encoding="utf-8")
        return path

    def commit(self, name: str, text: str = "x\n") -> None:
        self.write(name, text)
        self.git("add", name)
        self.git("commit", "--quiet", "--message", f"add {name}")

    def head_message(self) -> str:
        return self.git("log", "-1", "--format=%B")


@pytest.fixture
def repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Repo:
    # the scripts strip every GIT_* variable, so identity and config come from a throwaway home, as they do for real
    (home := tmp_path / "home").mkdir()
    (home / ".gitconfig").write_text("[user]\n\tname = Test\n\temail = test@example.com\n", encoding="utf-8")
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("XDG_CONFIG_HOME", str(home / ".config"))

    origin = tmp_path / "origin.git"
    root   = tmp_path / "work"
    subprocess.run(["git", "init", "--quiet", "--bare", "--initial-branch=main", origin], check=True)
    subprocess.run(["git", "init", "--quiet",           "--initial-branch=main", root  ], check=True)

    r = Repo(root=root, origin=origin)
    r.git("remote", "add", "origin", str(origin))
    r.commit("README.md")
    r.git("push", "--quiet", "--set-upstream", "origin", "main")

    monkeypatch.setenv("MICA_MICROSPACE_ROOT", str(root))
    return r


@pytest.fixture
def clone(repo: Repo, tmp_path: Path) -> Repo:
    """
    A second working copy of origin, for making upstream changes
    """
    root = tmp_path / "clone"
    subprocess.run(["git", "clone", "--quiet", repo.origin, root], check=True)
    return Repo(root=root, origin=repo.origin)


@pytest.fixture(autouse=True)
def fresh_git_run(monkeypatch: pytest.MonkeyPatch) -> None:
    """
    Each test starts with no repo selected, no MICA_CWD and the working directory it had, which a worktree entered by fchdir changes
    """
    monkeypatch.setattr(_git, "_selected", None)
    monkeypatch.delenv("MICA_CWD", raising=False)
    monkeypatch.chdir(os.getcwd())


@pytest.fixture(autouse=True)
def no_cargo_target_dir(monkeypatch: pytest.MonkeyPatch) -> None:
    """
    The scripts honor a CARGO_TARGET_DIR of the environment as cargo does, so no test starts with the machine's
    """
    monkeypatch.delenv("CARGO_TARGET_DIR", raising=False)


@pytest.fixture(autouse=True)
def sandbox_state(monkeypatch: pytest.MonkeyPatch) -> Callable[[bool], None]:
    """
    Where the scripts that ask _sandbox think they run: on the host unless a test says it is in the sandbox
    """
    def set_state(sandboxed: bool) -> None:
        if _sandbox is not None:
            monkeypatch.setattr(_sandbox, "is_sandboxed", lambda: sandboxed)

    set_state(False)
    return set_state


@pytest.fixture
def run_script(monkeypatch: pytest.MonkeyPatch) -> RunScript:
    def run(name: str, **flags: str) -> ExitCode:
        if (LOCAL_REPORTED_DIR / f"{name}.py").exists():  # 050335: a tool's change runs a fill pass, which a test must never run for real
            monkeypatch.syspath_prepend(str(LOCAL_REPORTED_DIR))
            import _queue_fill
            import _queues
            monkeypatch.setattr(_queues, "FILL_ON_CHANGE", False)
            for each in ("ROOT", "CONFIG", "REPOS"):  # 044934: _arch.point_queues rebinds these for good, so let monkeypatch restore them
                monkeypatch.setattr(_queues, each, getattr(_queues, each))
            monkeypatch.setattr(_queue_fill.Fill, "run", lambda self: run.passes.append("pass") or "")  # type: ignore[attr-defined]
        monkeypatch.setenv("PATH", os.environ["PATH"])  # 044934: _arch.use_fixed_path assigns PATH directly, so let monkeypatch restore it
        path = next(p for d in (SCRIPTS_DIR, UNSAFE_DIR, REPORTED_DIR, LOCAL_REPORTED_DIR) if (p := d / f"{name}.py").exists())
        argv = [str(path), *(token for key, value in flags.items() for token in (f"--{key}", value))]
        monkeypatch.setattr(sys, "argv", argv)

        try:
            runpy.run_path(str(path), run_name="__main__")
        except SystemExit as e:
            match e.code:
                case None:      return 0
                case int(code): return code
                case message:
                    print(message, file=sys.stderr)
                    return 1

        raise AssertionError(f"{name} returned without raising SystemExit")

    run.passes = []  # type: ignore[attr-defined]
    return run


ITEM = "163207"


@dataclass
class Arch:
    base: Path

    def __post_init__(self) -> None:
        (config := self.base / ".macrospace").mkdir(exist_ok=True)
        (config / "config.toml").write_text('[queues]\nhome = "fx-agents-arch"\n', encoding="utf-8")

    def item(self, stage_tag: str, *, tags: str = "bug, misk", item: str = ITEM) -> None:
        (backlog := self.base / "fx-agents-arch" / "docs" / "product-backlog").mkdir(parents=True, exist_ok=True)
        (backlog / f"20261212{item}-the-item.md").write_text(f"---\nstatus: doing\npriority: top\ntags: [{tags}, {stage_tag}]\n---\n\n# The item\n", encoding="utf-8")

    def queues(self, **open_for: str) -> None:
        (queues := self.base / "fx-agents-arch" / "docs" / "queues").mkdir(parents=True, exist_ok=True)
        (queues / "queues.toml").write_text("".join(f'[{stage}]\nopen-for = "{value}"\n\n' for stage, value in open_for.items()), encoding="utf-8")


@pytest.fixture
def arch(repo: Repo) -> Arch:
    """
    A fake macrospace around the throwaway repo, with arch's backlog and queues.toml (install open for immediate only, publish closed)
    """
    (repo.root.parent / ".macrospace").mkdir()
    made = Arch(repo.root.parent)
    made.queues(publish="ubermax", install="immediate")
    made.item("install-doing")
    return made


@functools.cache
def sources(path: object) -> str:
    return Path(str(path)).read_text(encoding="utf-8")


def pytest_collection_modifyitems(items):
    for item in items:
        if NEEDS_MISK and (item.fspath.basename == "test_splits.py" and item.name.startswith("test_the_moved_lines") or any(stem in sources(item.fspath) or stem.replace("-", "_") in sources(item.fspath) for stem in NEEDS_MISK)):
            item.add_marker(pytest.mark.skip(reason="needs the private misk checkout"))
        if "tests/suite/" in str(item.fspath):
            item.add_marker(pytest.mark.suite)
