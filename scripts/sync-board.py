#!/usr/bin/env -S uv run --script
"""
Write the board's copy of the queue code (release/board/scripts, plain module names) from the one reviewed copy (release/user/local-reported-scripts, `_` names)
"""

import argparse
import re
import sys

from pathlib import Path

ROOT    = Path(__file__).resolve().parent.parent
USER    = ROOT / "release" / "user" / "local-reported-scripts"
BOARD   = ROOT / "release" / "board" / "scripts"
MODULES = ("backlog", "build_chart", "queue_archive", "queue_board", "queue_check", "queue_commit", "queue_experiments", "queue_fill",
           "queue_measures", "queue_retire", "queue_stalls", "queue_start", "queue_work", "queues")
NAMES   = "|".join((*MODULES, "build_state"))
# the board's copy sits in arch's scripts/ beside docs/: its backlog and its data are there
BOARD_LINES = {
    'BACKLOG:    Path                 = Path(__file__).resolve().parent / "product-backlog"\n':
    'DOCS:       Path                 = Path(__file__).resolve().parent.parent / "docs"\nBACKLOG:    Path                 = DOCS / "product-backlog"\n',
    'ROOT:       Path                 = Path(__file__).resolve().parent\n': 'ROOT:       Path                 = backlog.DOCS\n',
    'DRAWS: bool                      = (Path(__file__).resolve().parent / "product-backlog").is_dir()\n': 'DRAWS: bool                      = (backlog.DOCS / "product-backlog").is_dir()\n',
}


def board_text(text: str) -> str:
    """
    The same code under the board's names: `import _x as x` becomes `import x`, and `_x.` in strings (monkeypatch targets) loses its underscore
    """
    text = re.sub(rf"^(\s*)import _({NAMES}) +as +\2(\s+#.*)?$", lambda m: f"{m[1]}import {m[2]}{m[3] or ''}", text, flags=re.M)
    text = re.sub(rf"^(\s*)import _({NAMES})(\s+#.*)?$", lambda m: f"{m[1]}import {m[2]}{m[3] or ''}", text, flags=re.M)
    text = re.sub(rf"^(\s*)import _({NAMES}) +as +(\w+)", lambda m: f"{m[1]}import {m[2]} as {m[3]}", text, flags=re.M)
    text = re.sub(rf"^(\s*)from _({NAMES}) import", lambda m: f"{m[1]}from {m[2]} import", text, flags=re.M)
    text = text.replace('("_backlog.py", "_backlog.py", "QUEUE_STAGES"), ("_queues.py", "_queues.py", "QUEUES")', '("_backlog.py", "backlog.py", "QUEUE_STAGES"), ("_queues.py", "queues.py", "QUEUES")')
    text = re.sub(rf"([\"'])_({NAMES})\.(?!py\b|lock|toml)(\w+)", lambda m: f"{m[1]}{m[2]}.{m[3]}", text)
    for old, new in BOARD_LINES.items():
        text = text.replace(old, new)
    return text


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="say which board files differ, write nothing")
    parser.add_argument("--to", type=Path, default=BOARD, help="the folder to write (default: release/board/scripts)")
    args   = parser.parse_args()
    differ = []
    for name in MODULES:
        wanted = board_text((USER / f"_{name}.py").read_text(encoding="utf-8"))
        target = args.to / f"{name}.py"
        if not target.is_file() or target.read_text(encoding="utf-8") != wanted:
            differ.append(target.name)
            if not args.check:
                target.write_text(wanted, encoding="utf-8")
    print(("differ: " if args.check else "written: ") + (", ".join(differ) or "none"))
    return 1 if args.check and differ else 0


if __name__ == "__main__":
    sys.exit(main())
