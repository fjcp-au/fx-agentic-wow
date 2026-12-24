# ---
# description: "run a repo's own test script (macs `swift-test`, isos `xcode-test`) on the host, from arch, with no prompt. Every run is in the audit trail. The script claims its own build slot."
#
# args:
#   - name:        repo
#     description: "macs or isos"
#     required:    true
#
#   - name:        checkout
#     description: "main, or a worktree's folder name under the repo's worktrees/, e.g. bli-104631-engineer"
#     required:    true
#
#   - name:        args
#     description: "the script's own command line, one word each, e.g. [\"--item\", \"none\", \"--filter\", \"AgentRowTests\"]; never the checkout's flag"
#     arg-type:    array
#     items:       string
#
# when:    you test a macs or isos item from arch and need its tests run
# timeout: 1790
# stdout:  "one line naming the script and the checkout, then the script's own output, and the script's exit code"
# ---
"""
Run another repo's own test script from arch, by a fixed table, with no shell (165213).

The real script claims and frees its own build slot; this tool only picks the checkout and the script.
"""

from __future__ import annotations

import json
import signal
import subprocess
import sys

from argparse        import ArgumentParser, ArgumentTypeError
from collections.abc import Callable
from pathlib         import Path


type Run   = Callable[..., subprocess.CompletedProcess[str]]
type Spawn = Callable[..., subprocess.Popen[bytes]]

TIMEOUT = 25
REFUSED = 2

# repo code -> (script, flag that names the checkout, whether the flag takes the checkout's path, not its name)
TABLE = {
    "macs": ("swift-test", "--root",     True),
    "isos": ("xcode-test", "--worktree", False),
}


class Refused(Exception):
    pass


def words_arg(text: str) -> list[str]:
    try:
        words = json.loads(text)
    except ValueError as e:
        raise ArgumentTypeError(f"args must be a JSON array of strings: {e}") from e
    if not isinstance(words, list) or not all(isinstance(word, str) for word in words):
        raise ArgumentTypeError("args must be a JSON array of strings")
    return words


def arch_root(start: Path | None = None) -> Path:
    """
    The first folder above the script that holds `.microspace/config.toml`: the source and the installed copy both find arch.
    """
    for each in (start or Path(__file__)).resolve().parents:
        if (each / ".microspace" / "config.toml").is_file():
            return each
    raise Refused("arch's root not found above the script")


def find_repo(code: str, root: Path, run: Run = subprocess.run) -> Path:
    """
    The repo's folder, from `fx-macromail addresses`, as scripts/queue_retire.py reads it.
    """
    home = Path.home()
    path = ":".join(["/usr/bin", "/bin", str(home / ".cargo" / "bin"), str(home / ".local" / "bin")])
    try:
        done = run(["fx-macromail", "addresses", "--microbox", str(root)], cwd=root, env={"PATH": path, "HOME": str(home)}, capture_output=True, text=True, timeout=TIMEOUT)
    except (OSError, subprocess.TimeoutExpired) as why:
        raise Refused(f"fx-macromail addresses failed: {why}") from why
    if done.returncode != 0:
        raise Refused("fx-macromail addresses failed")
    for line in done.stdout.splitlines():
        found, _, where = line.strip().partition(" ")
        if not line[:1].isspace() and found == code and where.strip().startswith("/") and Path(where.strip()).is_dir():
            return Path(where.strip())
    raise Refused(f"fx-macromail addresses does not list {code}")


def check(repo: str, checkout: str, words: list[str]) -> None:
    """
    Refuse an argument the table doesn't allow.
    """
    if repo not in TABLE:
        raise Refused(f"repo {repo!r} is not in the table: {', '.join(TABLE)}")
    if checkout != "main" and (not checkout or "/" in checkout or checkout in (".", "..")):
        raise Refused(f"checkout {checkout!r} must be main or one folder name under worktrees/")
    flag = TABLE[repo][1]
    for each in words:
        name = each.split("=", 1)[0]
        if len(name) > 2 and name.startswith("--") and flag.startswith(name):
            raise Refused(f"args must not carry {flag} (or an abbreviation of it): checkout says where")


def command(repo: str, checkout: str, words: list[str], base: Path) -> tuple[list[str], Path]:
    """
    The script's argv and the checkout's folder.
    """
    script, flag, by_path = TABLE[repo]
    folder = base if checkout == "main" else base / "worktrees" / checkout
    if not folder.is_dir():
        raise Refused(f"{folder} is not a folder")
    path = base / ".microspace" / "reported-scripts" / f"{script}.py"
    if path.is_symlink() or not path.is_file():
        raise Refused(f"{path} is not a regular file")
    if checkout == "main":
        extra = [flag, str(base)] if by_path else []
    else:
        extra = [flag, str(folder) if by_path else checkout]
    return [sys.executable, "-E", "-s", str(path), *words, *extra], folder


def waiting(signum: int, frame: object) -> None:
    pass


def run_child(argv: list[str], folder: Path, popen: Spawn = subprocess.Popen) -> int:
    """
    Run the script, keep waiting for it on SIGTERM, SIGINT or SIGHUP (it gets the group's signal too), and return its exit code.
    """
    signals = (signal.SIGTERM, signal.SIGINT, signal.SIGHUP)
    # a handler, not SIG_IGN: an ignored signal stays ignored across exec, a handled one resets to the default
    saved   = {each: signal.signal(each, waiting) for each in signals}
    try:
        with open("/dev/null") as nothing:
            code = popen(argv, cwd=folder, stdin=nothing).wait()
    finally:
        for each, handler in saved.items():
            signal.signal(each, handler)
    return 128 - code if code < 0 else code


def main(argv: list[str] | None = None, run: Run = subprocess.run, popen: Spawn = subprocess.Popen) -> int:
    ap = ArgumentParser(description="run a repo's own test script from arch")
    ap.add_argument("--repo", required=True)
    ap.add_argument("--checkout", required=True)
    ap.add_argument("--args", type=words_arg, default=[])
    args = ap.parse_args(argv)
    try:
        check(args.repo, args.checkout, args.args)
        base          = find_repo(args.repo, arch_root(), run)
        cmd, folder   = command(args.repo, args.checkout, args.args, base)
    except Refused as why:
        print(f"error: {why}", file=sys.stderr)
        return REFUSED
    print(f"{TABLE[args.repo][0]} in {folder}", flush=True)
    return run_child(cmd, folder, popen)


if __name__ == "__main__":
    sys.exit(main())
