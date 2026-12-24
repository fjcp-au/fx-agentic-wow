# ---
# description: "install this repo's binaries into ~/.cargo/bin with cargo install --locked --force, from the repo's own checkout (needs the host --- writes outside the sandbox's rules). Which crates, whether to check a binary is on PATH, and which retired binaries to remove come from the repo's .microspace/install-binaries.toml; the repo is the microspace root, whatever the working directory. It refuses when tmp/ or the target directory the repo's .cargo/config.toml names has a link below the repo root, and builds into the path it checked. ~/.cargo/bin is what every running harness starts from, so it refuses a tree with modified or staged tracked files (untracked files don't count) unless allow-dirty is true; install a release from a clean tree"
#
# args:
#   - name:        item
#     description: "the 6-digit backlog id of the item this install is for: it must be at install-doing, else the install is refused naming the install queue's threshold; none (for the human's own request, with no item) skips the check"
#     required:    true
#
#   - name:        allow-dirty
#     description: "install even with modified or staged tracked files (true), to try work in progress; false (the default) refuses them"
#     arg-type:    boolean
#
# when:        you need the binaries built from this checkout installed to ~/.cargo/bin
# timeout:     1800
# stdout:      cargo install's output for each crate, any retired binary removed, then the installed binary's --version when the repo asks for it
# ---

import os
import shutil
import subprocess
import sys

from argparse import ArgumentParser
from pathlib  import Path

sys.path.insert(0, str(Path(__file__).absolute().parent.parent / "safe-scripts"))

from _git         import boolean_arg, is_clean_tree, microspace_root
from _links       import LinkError, cargo_target, walk
from _repo_config import REQUIRED, file_names, load_config, text, texts
from _stage_gate  import require_item_in_doing


RULES = {
    "crates":  (texts, REQUIRED),
    "binary":  (text,  ""),
    "retired": (file_names, []),
    "note":    (text,  "Installed --- restart any running session to pick it up"),
}


def main() -> int:
    args   = _create_arg_parser().parse_args()
    require_item_in_doing(args.item, "install", "install-binaries", allow_none=True)
    root   = microspace_root()
    config = load_config(root, "install-binaries", RULES)

    if not args.allow_dirty and not is_clean_tree(untracked=False):
        print("ERROR: the working tree has modified or staged tracked files, and cargo install would put uncommitted code into ~/.cargo/bin, which every running harness uses; commit them, or pass allow-dirty true to install work in progress")
        return 1

    try:
        walk(root, "tmp")
        target = cargo_target(root)
    except LinkError as error:
        print(f"ERROR: {error}, and cargo install builds there, on the host; remove the link")
        return 1

    env = os.environ | ({} if target is None else {"CARGO_TARGET_DIR": str(target)})

    for crate in config["crates"]:
        command = ["cargo", "install", "--locked", "--force", "--path", crate]
        print(f"$ {' '.join(command)}", flush=True)

        if (result := subprocess.run(command, cwd=root, env=env, check=False)).returncode != 0:
            print(f"Install FAILED at {crate} (exit {result.returncode})")
            return result.returncode

    _remove_retired(config["retired"])

    if config["binary"] and not _show_installed(config["binary"], root):
        return 1

    print(config["note"])
    return 0


def _remove_retired(names: list[str]) -> None:
    """
    Binaries an earlier release installed under names since retired; some are symlinks to their successors, which exists() would miss if dangling
    """
    for retired in (Path.home() / ".cargo" / "bin" / name for name in names):
        if retired.is_symlink() or retired.exists():
            retired.unlink()
            print(f"removed the retired {retired}", flush=True)


def _show_installed(binary: str, root: Path) -> bool:
    if (installed := shutil.which(binary)) is None:
        print(f"Installed, but {binary} is not on PATH")
        return False

    print(f"Installed {installed}:", flush=True)
    subprocess.run([installed, "--version"], cwd=root, check=False)
    return True


def _create_arg_parser() -> ArgumentParser:
    parser = ArgumentParser(description="Install this repo's binaries into ~/.cargo/bin")
    parser.add_argument("--item", help="the backlog item being installed for (must be at install-doing), or none")
    parser.add_argument("--allow-dirty", default=False, type=boolean_arg, help="install even with modified or staged tracked files (true or false)")
    return parser


if __name__ == "__main__":
    raise SystemExit(main())
