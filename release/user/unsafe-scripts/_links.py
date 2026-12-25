"""
Walk a path below the repo root one directory at a time, following no link, so a link planted in an agent-writable
tree is refused and never used; the scripts that write there on the host check with it first
"""

import os
import stat
import tomllib

from pathlib import Path


class LinkError(Exception):
    """
    A link, or a path that is not below the repo, where a plain directory belongs
    """


def walk(root: Path, relative: str) -> Path:
    """
    The path of `relative` below the root's real path, once every directory that exists on the way is opened from the one
    before it with O_NOFOLLOW; a link (or a `..`, which could hide one) raises LinkError naming it; the root itself may
    be reached through a link, and a component that doesn't exist yet ends the walk
    """
    base  = root.resolve()
    parts = [part for part in Path(relative).parts if part != "."]

    if Path(relative).is_absolute() or ".." in parts:
        raise LinkError(f"{relative} is not a path below the repo")

    handle = os.open(base, os.O_RDONLY | os.O_DIRECTORY)

    try:
        for index, part in enumerate(parts):
            try:
                child = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=handle)
            except OSError:
                # not a link (missing, not a directory, no access): the walk ends here, and cargo reports the error itself
                if _is_link(part, handle):
                    raise LinkError(f"{base.joinpath(*parts[: index + 1])} is a link") from None

                break

            os.close(handle)
            handle = child
    finally:
        os.close(handle)

    return base.joinpath(*parts)


def cargo_target(root: Path, default: str | None = None) -> Path | None:
    """
    The checked real path of cargo's target directory, as cargo would choose it: the CARGO_TARGET_DIR of the environment,
    else the build.target-dir of the repo's .cargo/config.toml, else the default; None when there is none, or when it
    lies outside the repo
    """
    configured = os.environ.get("CARGO_TARGET_DIR") or _configured_target(root) or default

    if configured is None:
        return None

    if Path(configured).is_absolute():
        try:
            configured = str(Path(configured).relative_to(root.resolve()))
        except ValueError:
            return None

    return walk(root, configured)


def _configured_target(root: Path) -> str | None:
    for name in ("config.toml", "config"):
        try:
            configured = tomllib.loads((root / ".cargo" / name).read_text(encoding="utf-8")).get("build", {}).get("target-dir")
        except (OSError, tomllib.TOMLDecodeError):
            continue

        if isinstance(configured, str):
            return configured

    return None


def _is_link(name: str, handle: int) -> bool:
    try:
        return stat.S_ISLNK(os.lstat(name, dir_fd=handle).st_mode)
    except OSError:
        return False
