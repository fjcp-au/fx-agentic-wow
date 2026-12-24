#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.14"
# ///
"""
Lists every copy whose source has moved on since `release/copied-from.toml` recorded it

Usage: check-drift.py [--suite DIR]   (default: the folder holding the fx-agents repos, ~/Development/fx-agents)
Exit 0 when nothing moved, 1 when something did, 2 when the record or the sources can't be read
"""

import argparse
import hashlib
import subprocess
import sys
import tomllib

from pathlib import Path


ROOT   = Path(__file__).resolve().parent.parent
RECORD = ROOT / "release" / "copied-from.toml"
SKIP   = {".gitkeep", ".DS_Store", "__pycache__"}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.strip().splitlines()[0])
    parser.add_argument("--suite", type=Path, default=Path.home() / "Development" / "fx-agents")
    args = parser.parse_args()
    if not RECORD.is_file() or not args.suite.is_dir():
        print(f"ERROR: need {RECORD} and the suite folder {args.suite}", file=sys.stderr)
        sys.exit(2)
    lines = drift(tomllib.loads(RECORD.read_text(encoding="utf-8")), args.suite, ROOT)
    print("\n".join(lines) if lines else "no drift")
    sys.exit(1 if lines else 0)


def drift(record: dict, suite: Path, root: Path) -> list[str]:
    """
    One line for each copy whose source changed (or went), each tree whose file names differ, and each split whose original changed
    """
    out  = [line for entry in record.get("file", []) if (line := moved(entry, suite))]
    out += [line for entry in record.get("tree", []) if (line := moved(entry, suite))]
    out += [line for entry in record.get("tree", []) for line in names(entry, suite, root)]
    out += [line for entry in record.get("split", []) if (line := changed(suite / entry["source"], entry["sha256"], entry["part"]))]
    for entry in record.get("merged", []):
        out += [line for source, sha in zip(entry["sources"], entry["sha256"], strict=True) if (line := changed(suite / source, sha, entry["path"]))]
    for entry in record.get("sections", []):
        for source, sha in zip(entry["sources"], entry["sha256"], strict=True):
            if line := changed(config_path(source), sha, entry["part"]):
                out.append(line)
    return out


def config_path(name: str) -> Path:
    return Path.home() / ".config" / "fx-agents" / name.removeprefix("user-config/")


def changed(source: Path, sha: str, part: str) -> str:
    try:
        now = hashlib.sha256(source.read_bytes()).hexdigest()
    except OSError:
        return f"source gone:     {source} (for {part})"
    return "" if now == sha else f"source changed:  {source} (for {part})"


def moved(entry: dict, suite: Path) -> str:
    """
    The line for one copied file or tree whose source differs from the recorded commit (or sha256); empty when it does not
    """
    source = suite / entry["source"]
    if not source.exists():
        return f"source gone:     {entry['source']}"
    if "commit" not in entry:
        return changed(source, entry.get("sha256", ""), entry.get("path", ""))
    parts = Path(entry["source"]).parts
    done  = subprocess.run(["git", "-C", str(suite / parts[0]), "diff", "--quiet", entry["commit"], "--", str(Path(*parts[1:]))], capture_output=True)
    match done.returncode:
        case 0:
            return ""
        case 1:
            return f"source changed:  {entry['source']} since {entry['commit']} (copy: {entry.get('path', '')})"
        case _:
            return f"unreadable:     {entry['source']} at {entry['commit']}"


def names(entry: dict, suite: Path, root: Path) -> list[str]:
    """
    Files only on one side of a copied tree (less its `stays` in the source and `added` in the copy), since a tree is edited and its contents can't be compared whole
    """
    one, other = suite / entry["source"], root / entry["path"]
    if not one.is_dir() or not other.is_dir():
        return []
    left  = {p.relative_to(one).as_posix() for p in one.rglob("*") if p.is_file() and not SKIP & set(p.parts)}
    right = {p.relative_to(other).as_posix() for p in other.rglob("*") if p.is_file() and not SKIP & set(p.parts)}
    left  -= set(entry.get("stays", []))
    right -= set(entry.get("added", []))
    return [f"only in source:  {entry['source']}/{name}" for name in sorted(left - right)] + [f"only in copy:    {entry['path']}/{name}" for name in sorted(right - left)]


if __name__ == "__main__":
    main()
