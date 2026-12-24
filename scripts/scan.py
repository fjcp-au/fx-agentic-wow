#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.14"
# ///
"""Privacy scan: fail when a file of the repo holds something that must not be public.

- Public list: generic shapes (tokens, keys, home paths, emails), built in below; the pre-push hook and `test.yml` run it
- Private list: one literal per line in a git-ignored file, matched whole-word and ignoring case, except a term with a capital, which matches only as written (names, places, devices, accounts); the hook runs it, GitHub never sees it
- Allow list: `scripts/scan-allow.txt`, lines of `GLOB<TAB>TEXT`; a hit is allowed when its file matches GLOB and its text equals TEXT
- Exit 0: no hit left; exit 1: a hit, or a missing file; exit 2: bad arguments
"""

import argparse
import fnmatch
import re
import subprocess
import sys
from pathlib import Path

PUBLIC_PATTERNS: dict[str, re.Pattern[str]] = {
    "github token": re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{20,}|\bgithub_pat_[A-Za-z0-9_]{20,}"),
    "api key": re.compile(r"\bsk-[A-Za-z0-9_-]{20,}|\bAKIA[0-9A-Z]{16}\b|\bxox[abprs]-[A-Za-z0-9-]{10,}|\bAIza[0-9A-Za-z_-]{30,}"),
    "private key": re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    "home path": re.compile(r"/(?:Users|home)/(?!\*|\.\.\.|<|\$|name\b|user\b|you\b|example\b)[A-Za-z0-9._-]+"),
    "email": re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+\b"),
}

ALLOW_FILE = "scripts/scan-allow.txt"
MAX_BYTES = 2_000_000


def tracked_files(root: Path) -> list[Path]:
    """Files git would commit: tracked and untracked, less the ignored ones."""
    out = subprocess.run(
        ["git", "-C", str(root), "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
        capture_output=True, check=True,
    ).stdout.decode()
    return [root / name for name in out.split("\0") if name and (root / name).is_file()]


def read_text(path: Path) -> str | None:
    """The file's text, or None for a binary or oversized file."""
    try:
        if path.stat().st_size > MAX_BYTES:
            return None
        data = path.read_bytes()
    except OSError:
        return None
    if b"\0" in data:
        return None
    return data.decode("utf-8", errors="replace")


def load_allow(root: Path) -> list[tuple[str, str]]:
    path = root / ALLOW_FILE
    if not path.is_file():
        return []
    entries = []
    for line in path.read_text().splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        glob, _, text = line.partition("\t")
        entries.append((glob.strip(), text.strip()))
    return entries


def load_private(path: Path) -> dict[str, re.Pattern[str]]:
    patterns = {}
    for line in path.read_text().splitlines():
        term = line.strip()
        if term and not term.startswith("#"):
            patterns[f"private: {term}"] = re.compile(rf"(?<![A-Za-z0-9]){re.escape(term)}(?![A-Za-z0-9])", 0 if term != term.lower() else re.IGNORECASE)  # smart case: a term with a capital matches only as written
    return patterns


def scan(root: Path, patterns: dict[str, re.Pattern[str]], allow: list[tuple[str, str]]) -> list[str]:
    hits = []
    for path in tracked_files(root):
        rel = path.relative_to(root).as_posix()
        if rel == ALLOW_FILE or rel.startswith(".microspace/scan-private"):
            continue
        text = read_text(path)
        if text is None:
            continue
        for number, line in enumerate(text.splitlines(), 1):
            for label, pattern in patterns.items():
                for match in pattern.finditer(line):
                    found = match.group(0)
                    if any(fnmatch.fnmatch(rel, glob) and found.lower() == allowed.lower() for glob, allowed in allow):
                        continue
                    hits.append(f"{rel}:{number}: {label}: {found}")
    return hits


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--public", required=True, metavar="ROOT", help="the repo to scan, with the public list")
    parser.add_argument("--private", metavar="FILE", help="the private list; required unless --public-only")
    parser.add_argument("--public-only", action="store_true", help="run the public list alone, as test.yml does")
    args = parser.parse_args()

    root = Path(args.public).resolve()
    patterns = dict(PUBLIC_PATTERNS)
    if not args.public_only:
        if not args.private:
            print("scan: --private FILE is required (or --public-only on GitHub)", file=sys.stderr)
            return 2
        private = Path(args.private)
        if not private.is_file():
            print(f"scan: the private list {private} is missing", file=sys.stderr)
            return 1
        patterns.update(load_private(private))

    hits = scan(root, patterns, load_allow(root))
    for hit in hits:
        print(hit)
    if hits:
        print(f"scan: {len(hits)} hit(s) not on the allow list ({ALLOW_FILE})", file=sys.stderr)
        return 1
    print("scan: clean")
    return 0


if __name__ == "__main__":
    sys.exit(main())
