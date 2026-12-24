"""
Shared by the queue scripts: the fixed PATH, and the arch repo's data paths found from the microspace.
"""

import os
import sys
import tomllib

from pathlib import Path

sys.path.insert(0, str(Path(__file__).absolute().parent))

import _queues


class Refused(Exception):
    pass


def fill_on_change() -> None:
    """
    050335: the host tool scripts call this before they dispatch, so a change they make runs one fill pass; the sandboxed watcher never does, as a pass there can't read the Keychain.
    """
    _queues.FILL_ON_CHANGE = True


def run_refusing(function) -> None:
    try:
        raise SystemExit(function())
    except Refused as e:
        print(f"ERROR: {e}", file=sys.stderr)
        raise SystemExit(1) from None


def use_fixed_path() -> None:
    os.environ["PATH"] = f"{Path.home() / '.local' / 'bin'}:/usr/bin:/bin"


def microspace_root() -> Path:
    return Path(os.environ.get("MICA_MICROSPACE_ROOT") or Path.cwd()).absolute()


def macrospace(root: Path) -> Path:
    base = next((each for each in (root, *root.parents) if (each / ".macrospace").is_dir()), None)
    if base is None:
        raise Refused("no macrospace above this microspace: it needs a .macrospace/")
    return base


def queues_home(base: Path) -> Path:
    """
    The folder that holds the backlog, from [queues] home in the macrospace's config.toml (config.local.toml wins); refused when neither sets it
    """
    config = base / ".macrospace"
    for name in ("config.local.toml", "config.toml"):
        try:
            data = tomllib.loads((config / name).read_text(encoding="utf-8"))
        except FileNotFoundError:
            continue
        except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError) as error:
            raise Refused(f"cannot read {config / name}: {error}") from None
        table = data.get("queues", {})
        if isinstance(table, dict) and isinstance(home := table.get("home"), str) and home:
            return base / home
    raise Refused(f"[queues] home is not set in {config / 'config.toml'}: the queue tools need the folder that holds the backlog")


def build_queue_home() -> Path:
    """
    The macrospace config folder of the laptop's one build queue: [build-queue] home of the user's macrospace.local.toml or macrospace.toml; no fallback

    A copy of _config_dir in safe-scripts/build-queue.py: keep the two the same (tests/test_queue_scripts.py checks they agree)
    """
    folder = Path.home() / ".config" / "fx-agents"
    for name in ("macrospace.local.toml", "macrospace.toml"):
        try:
            data = tomllib.loads((folder / name).read_text(encoding="utf-8"))
        except FileNotFoundError:
            continue
        except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError) as error:
            raise Refused(f"cannot read {folder / name}: {error}") from None
        table = data.get("build-queue", {})
        if isinstance(table, dict) and isinstance(home := table.get("home"), str) and home:
            return Path(home).expanduser()
    raise Refused(f"[build-queue] home is not set in {folder / 'macrospace.toml'}: the build queue needs the macrospace config folder it lives in")


def arch_paths(base: Path) -> _queues.Paths:
    home = queues_home(base)
    docs = home / "docs"
    for each in (home, docs, docs / "product-backlog", docs / "queues", build_queue_home() / "queues"):
        if each.is_symlink() or (each.exists() and not each.is_dir()):
            raise Refused(f"{each} must be a real folder, not a link")
    if not (docs / "product-backlog").is_dir():
        raise Refused(f"no backlog at {docs / 'product-backlog'}")
    return _queues.Paths(docs / "product-backlog", docs / "queues" / "queues.toml", docs / "queues", build_queue_home() / "queues" / "builds.json")


def check_files(paths: _queues.Paths, item: Path | None = None) -> None:
    """
    Refuse before any write when a file the queue code writes is a link, or not a regular file, or the item is not directly in the backlog
    """
    names = [paths.controls, paths.out / "moves.jsonl", paths.out / "experiments.jsonl"]
    for stem in ("backlog-board.html", "backlog-queues.svg", "backlog-queues.html"):
        names += [paths.out / stem, paths.out / f".{stem}.tmp"]
    names += [each for each in paths.out.glob("*.json")] + [each for each in paths.out.glob(".*.json.tmp")] + list(paths.out.glob(".experiments.jsonl.*.tmp")) if paths.out.is_dir() else []
    names += list(paths.backlog.glob("*.md"))
    if item is not None:
        names.append(item)
        if item.resolve().parent != paths.backlog.resolve():
            raise Refused(f"{item} is not directly in the backlog {paths.backlog}")
    for each in names:
        if each.is_symlink() or (each.exists() and not each.is_file()):
            raise Refused(f"{each} must be a regular file, not a link")


def point_queues(base: Path) -> None:
    """
    Aim the copied queues code at the arch repo's data, as the copy sits in the macrospace's config: its mail is sent from the arch repo, and its catch-up reads the repos above it
    """
    _queues.ROOT   = queues_home(base) / "docs"
    _queues.CONFIG = build_queue_home()
    _queues.REPOS  = base


def run_queues(command: str, args: list[str]) -> int:
    """
    Run one command of the copied queues CLI on the arch repo's data; the caller has already checked the command is allowed
    """
    use_fixed_path()
    base  = macrospace(microspace_root())
    paths = arch_paths(base)
    point_queues(base)
    check_files(paths)
    flags = ["--backlog", str(paths.backlog), "--controls", str(paths.controls), "--out", str(paths.out), "--builds", str(paths.builds), "--repos", str(base)]
    return _queues.main([*flags, command, *args])
