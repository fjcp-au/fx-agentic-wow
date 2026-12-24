# ---
# description: "Copy one file the human named from ~/Downloads into a folder of this microspace (e.g. a screenshot into docs/tour-screenshots/), on the host, with no prompt; every run is in the audit trail. Takes a plain file name in ~/Downloads (no folders, no hidden files) and a folder relative to the microspace root, made if missing. Refuses a link at either end, a hidden or special folder (.git, .microspace, an agent's package), a file over 100 MiB, anything but a regular file, and an existing file at the destination (it never overwrites). Use it only for a file the human has said to take from his Downloads."
#
# args:
#   - name:        name
#     description: the file's name in ~/Downloads, exactly as it is there (e.g. "Screenshot 2026-11-30 at 18.33.00.png")
#     required:    true
#
#   - name:        dest
#     description: the folder to copy it into, relative to the microspace root (e.g. docs/tour-screenshots)
#     required:    true
#
#   - name:        rename
#     description: optional new name for the copy, a plain file name; by default it keeps its name
#
# when:        the human asks you to take a file from his Downloads folder into the microspace
# timeout:     60
# stdout:      the path of the copy, relative to the microspace root, and its size
# ---
"""Copy one named file from ~/Downloads into a folder of the microspace."""

import argparse
import os
import stat
import sys

from dataclasses import dataclass
from pathlib     import Path
from typing      import Self


type FileName = str
type Bytes    = int

MAX_SIZE:    Bytes = 100 * 1024 * 1024
CHUNK:       Bytes = 1024 * 1024
FILE_MODE          = 0o644
DIR_MODE           = 0o755
READ_FLAGS         = os.O_RDONLY | os.O_NOFOLLOW
DIR_FLAGS          = os.O_RDONLY | os.O_NOFOLLOW | os.O_DIRECTORY
WRITE_FLAGS        = os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW


class Refusal(Exception): ...


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--name",   required=True)
    parser.add_argument("--dest",   required=True)
    parser.add_argument("--rename", default=None)
    args = parser.parse_args()
    try:
        request = CopyRequest.from_args(args.name, args.dest, args.rename)
        size = request.copy()
    except Refusal as refusal:
        print(f"ERROR: {refusal}", file=sys.stderr)
        return 2
    except OSError as failure:
        print(f"ERROR: {failure.strerror or failure}", file=sys.stderr)
        return 1
    print(f"copied to {request.target_label} ({size} bytes)")
    return 0


@dataclass(frozen=True)
class CopyRequest:
    downloads: Path
    root:      Path
    name:      FileName
    folders:   tuple[str, ...]
    target:    FileName

    @classmethod
    def from_args(cls, name: str, dest: str, rename: str | None) -> Self:
        return cls(
            downloads = Path.home() / "Downloads",
            root      = microspace_root(),
            name      = plain_name(name),
            folders   = folders_of(dest),
            target    = plain_name(rename if rename is not None else name),
        )

    @property
    def target_label(self) -> str:
        return "/".join((*self.folders, self.target))

    def copy(self) -> Bytes:
        source = os.open(self.downloads / self.name, READ_FLAGS)
        try:
            size = regular_size(source, self.name)
            folder = self.open_folder()
            try:
                write_copy(source, folder, self.target, self.target_label)
            finally:
                os.close(folder)
        finally:
            os.close(source)
        return size

    def open_folder(self) -> int:
        current = os.open(self.root, DIR_FLAGS)
        for part in self.folders:
            try:
                os.mkdir(part, DIR_MODE, dir_fd=current)
            except FileExistsError:
                pass
            try:
                child = os.open(part, DIR_FLAGS, dir_fd=current)
            except OSError as failure:
                os.close(current)
                raise Refusal(f"{part!r} in the destination is not a plain folder (a link, or a file)") from failure
            os.close(current)
            current = child
        return current


def microspace_root() -> Path:
    if not (root := os.environ.get("MICA_MICROSPACE_ROOT", "")):
        raise Refusal("MICA_MICROSPACE_ROOT is not set")
    return Path(root)


def plain_name(name: str) -> FileName:
    if name in ("", ".", "..") or "/" in name or "\0" in name or name.startswith((".", "-")):
        raise Refusal(f"not a plain file name: {name!r}")
    return name


def folders_of(dest: str) -> tuple[str, ...]:
    parts = tuple(part for part in dest.split("/") if part not in ("", "."))
    if dest.startswith("/") or not parts:
        raise Refusal(f"the destination must be a folder relative to the microspace root: {dest!r}")
    for part in parts:
        if part.startswith(".") or part.endswith(".agent") or "\0" in part:
            raise Refusal(f"a hidden or special folder in the destination: {part!r}")
    return parts


def regular_size(descriptor: int, name: FileName) -> Bytes:
    info = os.fstat(descriptor)
    if not stat.S_ISREG(info.st_mode):
        raise Refusal(f"{name!r} is not a regular file")
    if info.st_size > MAX_SIZE:
        raise Refusal(f"{name!r} is {info.st_size} bytes, over the {MAX_SIZE}-byte limit")
    return info.st_size


def write_copy(source: int, folder: int, target: FileName, label: str) -> None:
    try:
        destination = os.open(target, WRITE_FLAGS, FILE_MODE, dir_fd=folder)
    except FileExistsError as failure:
        raise Refusal(f"{label} already exists: never overwritten") from failure
    try:
        while chunk := os.read(source, CHUNK):
            os.write(destination, chunk)
    finally:
        os.close(destination)


if __name__ == "__main__":
    sys.exit(main())
