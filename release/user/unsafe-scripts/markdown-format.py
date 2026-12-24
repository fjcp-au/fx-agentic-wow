# ---
# description: "format a markdown file of this microspace in place: pads each pipe table's columns so they line up, leaving the content unchanged; runs markdown-tools format -i FILE -w, and writes only that file"
#
# args:
#   - name:        path
#     description: "the markdown file, relative to the microspace root or absolute, inside the microspace"
#     required:    true
#
# when:        you have written or edited a markdown file with a table
# timeout:     60
# stdout:      markdown-tools' output, empty on success
# ---

import os
import sys

from argparse import ArgumentParser
from pathlib  import Path

sys.path.insert(0, str(Path(__file__).absolute().parent.parent / "safe-scripts"))

from _run_argv import run_argv


def inside_microspace(raw: str) -> Path:
    """
    The file raw names, resolved, and only if it is a file below the microspace root
    """
    root = Path(os.environ.get("MICA_MICROSPACE_ROOT") or ".").resolve()
    path = (root / raw).resolve()

    if not path.is_relative_to(root):
        raise SystemExit(f"ERROR: {raw} is outside the microspace")

    if not path.is_file():
        raise SystemExit(f"ERROR: {raw} is not a file")

    return path


def main() -> int:
    parser = ArgumentParser(prog="markdown-format")
    parser.add_argument("--path", required=True)
    args = parser.parse_args()

    return run_argv(["markdown-tools", "format", "--input", str(inside_microspace(args.path)), "--in-place"])


if __name__ == "__main__":
    raise SystemExit(main())
