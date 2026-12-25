"""
The stage check of the release tools: an item must be at STAGE-doing before the tool runs

Reads arch's backlog and queues.toml with the standard library; the path lookup is a copy of local-reported-scripts/_arch.py, as that folder doesn't ship
"""

import re
import tomllib

from pathlib import Path

from _git import microspace_root


ITEM  = re.compile(r"\d{6}")
NONE  = "none"
STAMP = re.compile(r"\d{14}")
STATE = re.compile(r"-(todo|doing|done)$")


def require_item_in_doing(item: str | None, stage: str, tool: str, *, allow_none: bool) -> None:
    """
    Exit with a refusal naming the threshold unless the item is at <stage>-doing
    """
    if item is None:
        raise SystemExit(f"ERROR: {tool} needs --item, the 6-digit id of the item being released{' (or none)' if allow_none else ''}")

    if item == NONE:
        if allow_none:
            return
        raise SystemExit(f"ERROR: {tool} takes no 'none' item: every {stage} belongs to a backlog item")

    if not ITEM.fullmatch(item):
        raise SystemExit(f"ERROR: --item must be a 6-digit backlog id{' or none' if allow_none else ''}; got {item!r}")

    arch = arch_folder()
    tags = item_tags(arch / "docs" / "product-backlog", item)

    if f"{stage}-doing" not in tags:
        now = next((tag for tag in tags if STATE.search(tag)), "no stage")
        raise SystemExit(f"ERROR: {item} is at {now}, not {stage}-doing; the {stage} queue is {threshold(arch, stage)}; {tool} runs only for an item in {stage}-doing")


def queues_home(base: Path) -> Path:
    """
    The folder that holds the backlog: [queues] home in the macrospace's config.toml (config.local.toml wins); no fallback

    A copy of queues_home in local-reported-scripts/_arch.py: keep the two the same (tests/test_queue_scripts.py checks they agree)
    """
    config = base / ".macrospace"
    for name in ("config.local.toml", "config.toml"):
        try:
            data = tomllib.loads((config / name).read_text(encoding="utf-8"))
        except FileNotFoundError:
            continue
        except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError) as error:
            raise SystemExit(f"ERROR: cannot read {config / name}: {error}") from None
        table = data.get("queues", {})
        if isinstance(table, dict) and isinstance(home := table.get("home"), str) and home:
            return base / home
    raise SystemExit(f"ERROR: [queues] home is not set in {config / 'config.toml'}: the stage check needs the folder that holds the backlog")


def arch_folder() -> Path:
    root = microspace_root()
    base = next((each for each in (root, *root.parents) if (each / ".macrospace").is_dir()), None)
    if base is None:
        raise SystemExit("ERROR: no macrospace above this microspace, so the item's stage can't be read")

    arch = queues_home(base)
    for each in (arch, arch / "docs", arch / "docs" / "product-backlog"):
        if each.is_symlink() or not each.is_dir():
            raise SystemExit(f"ERROR: {each} must be a real folder, not a link or missing")
    return arch


def item_tags(backlog: Path, item: str) -> list[str]:
    found = [each for each in backlog.glob("*.md") if STAMP.fullmatch(each.name.split("-", 1)[0]) and each.name.split("-", 1)[0].endswith(item)]
    if len(found) != 1:
        raise SystemExit(f"ERROR: --item {item} matches {len(found)} backlog items, not one")
    if found[0].is_symlink():
        raise SystemExit(f"ERROR: {found[0]} must be a regular file, not a link")

    match = re.search(r"^tags:\s*\[(.*)\]\s*$", found[0].read_text(encoding="utf-8"), re.MULTILINE)
    if match is None:
        raise SystemExit(f"ERROR: {found[0].name} has no tags line")
    return [tag.strip() for tag in match.group(1).split(",") if tag.strip()]


def threshold(arch: Path, stage: str) -> str:
    """
    The stage's open-for value in words, for the message only; the wording and the default (none) follow Control.gate in arch's _queues.py
    """
    try:
        value = tomllib.loads((arch / "docs" / "queues" / "queues.toml").read_text(encoding="utf-8"))[stage].get("open-for", "none")
    except (OSError, KeyError, tomllib.TOMLDecodeError):
        return "of unknown threshold (queues.toml unreadable)"

    return {"none": "open to every priority", "ubermax": "closed"}.get(value) or ("open for immediate only" if value == "immediate" else f"open for {value} and above")
