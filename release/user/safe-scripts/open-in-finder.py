# ---
# description: "open a folder in Finder for the human (asks Finder through /usr/bin/osascript to make a new window on the folder and come to the front, on the host, no approval; a window shows a bundle's contents and never launches it). The first run brings up macOS's one-time prompt to allow controlling Finder. Give `path` as an absolute path (a relative one resolves against the script's working directory). It must be an existing folder, inside this macrospace or under ~/.local/state/fx-agents/ (the logs, say) once links are resolved. Refuses a path under a folder named secrets, a bundle (a .app, or a folder holding Contents/Info.plist, which Finder would launch), a file and a missing path. Opens a window only; reads and changes nothing."
#
# args:
#   - name:        path
#     description: "the absolute path of an existing folder inside the macrospace or under ~/.local/state/fx-agents/"
#     required:    true
#
# when:        you want to show the human a folder in Finder, with no approval
# timeout:     30
# stdout:      a line saying which folder was opened
# ---

"""
Open a folder of the macrospace, or of the user-state folder, in Finder
"""

from __future__ import annotations

import os
import subprocess
import sys

from argparse import ArgumentParser
from pathlib  import Path


OSASCRIPT = "/usr/bin/osascript"

# the path arrives as an argument, never as part of the script text
APPLESCRIPT = (
    "on run argv",
    "set theFolder to POSIX file (item 1 of argv) as alias",
    'tell application "Finder"',
    "make new Finder window to theFolder",
    "activate",
    "end tell",
    "end run",
)


def main() -> int:
    args = _create_arg_parser().parse_args()

    try:
        folder = checked_folder(args.path)
    except Refused as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 1

    try:
        done = subprocess.run(osascript_argv(folder), capture_output=True, text=True, check=False)
    except FileNotFoundError:
        print(f"ERROR: {OSASCRIPT} is not installed", file=sys.stderr)
        return 127

    sys.stderr.write(done.stderr)

    if done.returncode == 0:
        print(f"opened {folder} in Finder")

    return done.returncode


def osascript_argv(folder: Path) -> list[str]:
    return [OSASCRIPT, *(token for line in APPLESCRIPT for token in ("-e", line)), str(folder)]


class Refused(Exception):
    pass


def checked_folder(text: str) -> Path:
    """
    The resolved folder, or Refused saying why it may not be opened
    """
    try:
        folder = Path(text).resolve(strict=True)
    except (OSError, RuntimeError):
        raise Refused(f"{text} does not exist") from None

    if not folder.is_dir():
        raise Refused(f"{folder} is not a folder")

    if not any(folder.is_relative_to(root) for root in allowed_roots()):
        raise Refused(f"{folder} is outside the macrospace and the user-state folder")

    if any(part.lower() == "secrets" for part in folder.parts):
        raise Refused(f"{folder} is under a secrets folder")

    if folder.suffix.lower() == ".app" or (folder / "Contents" / "Info.plist").exists():
        raise Refused(f"{folder} is a bundle, which Finder would launch")

    return folder


def allowed_roots() -> list[Path]:
    """
    The macrospace root (else none) and the user-state folder, both resolved
    """
    roots = [(Path.home() / ".local" / "state" / "fx-agents").resolve()]

    if microspace := os.environ.get("MICA_MICROSPACE_ROOT"):
        here = Path(microspace).resolve()

        if macrospace := next((each for each in (here, *here.parents) if (each / ".macrospace").is_dir()), None):
            roots.append(macrospace)

    return roots


def _create_arg_parser() -> ArgumentParser:
    parser = ArgumentParser(description="Open a folder in Finder")
    parser.add_argument("--path", required=True, help="an existing folder inside the macrospace or the user-state folder")
    return parser


if __name__ == "__main__":
    sys.exit(main())
