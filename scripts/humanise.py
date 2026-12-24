"""
The rule every copy applies: the owner's first name becomes "the human" (see docs/release.md)

- `humanise(text)` returns the text with each name swapped; used by the split test and the drift check
- `uv run python scripts/humanise.py FILE...` rewrites files in place
"""

import re
import sys

from pathlib import Path


NAME     = re.compile(r"\bFelix(?:'s|’s)?\b")
STARTING = re.compile(r"(^|[.?!]\s+|\|\s*|^[\s>#*\-\d.`\"']*)$")


def humanise(text: str) -> str:
    """
    The text with each "Felix" now "the human" ("The human" at a sentence start, "'s" kept); the `Felix.AGNT` fixture becomes `Owner.AGNT`
    """
    return "".join(line_of(line) for line in text.replace("Felix.AGNT", "Owner.AGNT").splitlines(keepends=True))


def line_of(line: str) -> str:
    out, pos = [], 0
    for found in NAME.finditer(line):
        before = line[:found.start()]
        start  = (bool(STARTING.search(before)) and not before.endswith("(")) or before.strip() == ""
        words  = "The human" if start else "the human"
        out.append(line[pos:found.start()] + words + ("'s" if found.group(0) != "Felix" else ""))
        pos = found.end()
    return "".join(out) + line[pos:]


if __name__ == "__main__":
    for name in sys.argv[1:]:
        path = Path(name)
        path.write_text(humanise(path.read_text(encoding="utf-8")), encoding="utf-8")
