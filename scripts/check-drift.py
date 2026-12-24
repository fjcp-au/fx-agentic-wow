#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.14"
# ///
"""
Lists every file where the release content and the live file it replaces differ, until the switch-over

Usage: check-drift.py [--arch DIR] [--macrospace DIR]   (default: fx-agents-arch beside this repo, and the .macrospace beside it)
Exit 0 when nothing differs, 1 when something does
"""
import argparse
import sys
from pathlib import Path

ROOT    = Path(__file__).resolve().parent.parent
CONTENT = ROOT / "release"
SKIP    = {".gitkeep", ".DS_Store", "MEMORY.md"}  # role memory is written live, so it is never released


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.strip().splitlines()[0])
    parser.add_argument("--arch", type=Path)
    parser.add_argument("--macrospace", type=Path)
    args = parser.parse_args()
    arch  = args.arch or find_arch()
    macro = args.macrospace or arch.parent / ".macrospace"
    lines = drift(CONTENT, arch, macro)
    print("\n".join(lines) if lines else "no drift")
    sys.exit(1 if lines else 0)


def find_arch() -> Path:
    for folder in ROOT.parents:
        if (folder / "fx-agents-arch").is_dir():
            return folder / "fx-agents-arch"
    raise SystemExit("ERROR: no fx-agents-arch beside this repo; pass --arch")


def pairs(arch: Path, macro: Path) -> list[tuple[str, Path]]:
    """
    Each release path (a file or a folder) and the live path it replaces
    """
    return [
        ("AGENTS.md",              macro / "AGENTS.md"),
        ("roles",                  macro / "roles"),
        ("rules",                  macro / "rules"),
        ("arch/roles",             arch / ".microspace" / "roles"),
        ("arch/skills",            arch / ".microspace" / "skills"),
        ("docs/ways-of-working.md", arch / "docs" / "ways-of-working.md"),
    ]


def files(path: Path) -> dict[str, Path]:
    if path.is_file():
        return {"": path}
    if not path.is_dir():
        return {}
    return {
        p.relative_to(path).as_posix(): p for p in sorted(path.rglob("*"))
        if p.is_file() and p.name not in SKIP
    }


def compare(one: Path, other: Path) -> str:
    try:
        return "" if one.read_bytes() == other.read_bytes() else "differs:"
    except OSError:
        return "unreadable:"


def drift(content: Path, arch: Path, macro: Path) -> list[str]:
    """
    One line for each file that differs, or is missing on one side
    """
    out = []
    for name, live in pairs(arch, macro):
        released = files(content / name)
        current  = files(live)
        for rel in sorted(released.keys() | current.keys()):
            label = f"{name}/{rel}".rstrip("/")
            if rel not in current:
                out.append(f"only in release: {label}")
            elif rel not in released:
                out.append(f"only live:       {label}")
            elif (verdict := compare(released[rel], current[rel])):
                out.append(f"{verdict:<17}{label}")
    return out


if __name__ == "__main__":
    main()
