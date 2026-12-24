#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.14"
# ///
"""
Builds the release asset of fx-agentic-wow: release/ and bin/ packed as fx-agentic-wow-VERSION.tar.gz, with a VERSION file at its top (release/ files at the top, bin/ files under bin/)

Usage: build-release.py VERSION [--out DIR]   (default DIR: tmp/release/VERSION)
"""
import argparse
import gzip
import io
import re
import tarfile
from pathlib import Path

ROOT    = Path(__file__).resolve().parent.parent
CONTENT = ROOT / "release"
BIN     = ROOT / "bin"
VERSION = re.compile(r"\d+\.\d+\.\d+")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.strip().splitlines()[0])
    parser.add_argument("version")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    print(build(args.version, args.out or ROOT / "tmp" / "release" / args.version))


def build(version: str, out: Path, content: Path = CONTENT, bin_dir: Path = BIN) -> Path:
    """
    The tarball of the content folder: files sorted, owner and time fixed, so the same content gives the same bytes
    """
    if not VERSION.fullmatch(version):
        raise SystemExit(f"ERROR: version {version!r} is not X.Y.Z")
    if not (files := shipped(content)):
        raise SystemExit(f"ERROR: nothing to release in {content}")
    out.mkdir(parents=True, exist_ok=True)
    asset = out / f"fx-agentic-wow-{version}.tar.gz"
    with asset.open("wb") as raw, gzip.GzipFile(fileobj=raw, mode="wb", mtime=0) as zipped, tarfile.open(fileobj=zipped, mode="w", format=tarfile.PAX_FORMAT) as tar:
        add(tar, "VERSION", f"{version}\n".encode())
        for path in files:
            add(tar, path.relative_to(content).as_posix(), path.read_bytes())
        for path in shipped(bin_dir) if bin_dir.is_dir() else []:
            add(tar, f"bin/{path.relative_to(bin_dir).as_posix()}", path.read_bytes(), mode=0o755)
    return asset


def shipped(content: Path) -> list[Path]:
    """
    The regular files under the content folder, none hidden and no link (a linked folder isn't entered)
    """
    return sorted(
        path for path in content.rglob("*")
        if path.is_file() and not path.is_symlink() and not any(part.startswith(".") for part in path.relative_to(content).parts)
    )


def add(tar: tarfile.TarFile, name: str, data: bytes, mode: int = 0o644) -> None:
    info = tarfile.TarInfo(name)
    info.size  = len(data)
    info.mtime = 0
    info.mode  = mode
    tar.addfile(info, io.BytesIO(data))


if __name__ == "__main__":
    main()
