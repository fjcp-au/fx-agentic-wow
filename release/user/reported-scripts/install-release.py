# ---
# description: "install the latest published release of this microspace's repo with fx-agents-install (network op, unsandboxed; replaces the installed programs in ~/.cargo/bin, the app in ~/Applications, commands in ~/.local/bin, or the uv tool). the repo comes from origin and must be in fx-agents-install's catalogue. with version, first waits (up to 2 minutes) for v<version> to be the latest release, and fails if a newer one is. use as the install step of ship it, right after publish-release; never relaunches an app"
#
# args:
#   - name:        item
#     description: "the 6-digit backlog id of the item being released: it must be at install-doing, else the install is refused naming the install queue's threshold; none (for the human's own install, with no item) skips the check"
#     required:    true
#
#   - name:        version
#     description: "the version just published, without the v (e.g. 1.70.3): wait for it to be the latest release, then install it"
#
# when:        you have just published a release and need to install it on this machine
# timeout:     900
# stdout:      fx-agents-install's report (what it installed, or that it was up to date, and the relaunch hint for an app)
# ---

import argparse
import re
import shutil
import subprocess
import sys
import time

from pathlib import Path

sys.path.insert(0, str(Path(__file__).absolute().parent.parent / "safe-scripts"))

from _git        import github_repo, microspace_root
from _stage_gate import require_item_in_doing


OWNER     = "fjcp-au"
INSTALLER = Path.home() / ".config" / "fx-agents" / "skills" / "fx-agents-install" / "fx-agents-install.py"  # stays in misk, loaded at the user level
VERSION   = re.compile(r"\d+\.\d+\.\d+(?:-[0-9A-Za-z.]+)?")
WAIT      = 120
POLL      = 5

type Tag = str


def main() -> int:
    args        = parse_args()
    require_item_in_doing(args.item, "install", "install-release", allow_none=True)
    owner, name = github_repo().split("/", 1)
    gh, uv      = command("gh"), command("uv")

    if owner != OWNER or f"({name})" not in installer(uv, "--help").stdout:
        raise SystemExit(f"ERROR: {owner}/{name} isn't in fx-agents-install's catalogue, so it has no release to install")

    if args.version:
        wait_for(gh, f"{owner}/{name}", f"v{args.version}")

    return installer(uv, name, capture=False).returncode


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="install-release")
    parser.add_argument("--item")
    parser.add_argument("--version", type=version_arg)
    return parser.parse_args()


def version_arg(raw: str) -> str:
    if not VERSION.fullmatch(raw):
        raise argparse.ArgumentTypeError(f"expected a version like 1.4.0, without the v; got {raw!r}")
    return raw


def command(name: str) -> str:
    if found := shutil.which(name):
        return found

    raise SystemExit(f"ERROR: the {name} command isn't installed")


def installer(uv: str, *args: str, capture: bool = True) -> subprocess.CompletedProcess[str]:
    if not INSTALLER.is_file():
        raise SystemExit(f"ERROR: fx-agents-install isn't at {INSTALLER}")

    return subprocess.run([uv, "run", "--script", str(INSTALLER), *args], cwd=microspace_root(), check=False, text=True, capture_output=capture)


def wait_for(gh: str, slug: str, tag: Tag) -> None:
    """
    A release just created can take a moment to show as the latest; a newer one means this one never will
    """
    deadline = time.monotonic() + WAIT

    while (latest := latest_tag(gh, slug)) != tag:
        if latest and numbers(latest) > numbers(tag):
            raise SystemExit(f"ERROR: the latest release of {slug} is {latest}, newer than {tag}; install-release installs only the latest")
        if time.monotonic() >= deadline:
            raise SystemExit(f"ERROR: {tag} still isn't the latest release of {slug} after {WAIT}s (latest: {latest or 'none'}); was it published?")
        time.sleep(POLL)

    print(f"{tag} is the latest release of {slug}")


def latest_tag(gh: str, slug: str) -> Tag | None:
    result = subprocess.run([gh, "release", "view", "--repo", slug, "--json", "tagName", "--jq", ".tagName"], check=False, text=True, capture_output=True)
    if result.returncode != 0:
        return None
    return result.stdout.strip() or None


def numbers(tag: Tag) -> tuple[int, ...]:
    return tuple(int(n) for n in re.findall(r"\d+", tag.removeprefix("v").split("-")[0]))


if __name__ == "__main__":
    raise SystemExit(main())
