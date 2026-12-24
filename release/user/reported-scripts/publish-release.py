# ---
# description: "publish a release's built files on the GitHub release for tag v<version> of this microspace's repo (network op, unsandboxed): writes SHA256SUMS over every file in the assets directory, then creates the release with them attached, or uploads them to the existing one, replacing assets of the same name (so it also backfills a current release). When gh's own upload retry meets the asset (HTTP 422 \"ReleaseAsset.name already exists\") and deletes its draft, it looks for the release again and reruns the create once. A draft an interrupted run left is published, and marked latest only when it is not a pre-release and no newer release is latest. For a non-pre-release it then updates the homebrew tap (tools/homebrew-tap above the microspace, or the tap option, empty meaning none; the variable FX_HOMEBREW_TAP still works, with a deprecation line): each formula or cask whose homepage is this repo gets the new version and the asset's SHA-256, committed and pushed; releases of several repos take turns under a lock, waiting up to tap-wait seconds (default 300; FX_HOMEBREW_TAP_WAIT still works, with a deprecation line). Refuses a tag not pushed to origin, an origin not on GitHub, and an empty directory. Use after tagging and pushing, as the publish step of a release"
#
# args:
#   - name:        item
#     description: "the 6-digit backlog id of the item being released: it must be at publish-doing, else the publish is refused naming the publish queue's threshold; none is refused"
#     required:    true
#
#   - name:        version
#     description: the release's version, without the v (e.g. 1.4.0); the tag v<version> must be pushed
#     required:    true
#
#   - name:        assets
#     description: "the directory holding the release's files, relative to the microspace root (e.g. tmp/release/1.4.0); only regular files directly in it, no subdirectories or links; the whole set, since SHA256SUMS covers just these"
#     required:    true
#
#   - name:        tap
#     description: "the homebrew tap's git checkout, an absolute path; empty means no tap; omitted, the tap is looked for above the microspace"
#
#   - name:        tap-wait
#     description: "seconds to wait for the tap's lock (default 300)"
#     arg-type:    integer
#
#   - name:        notes
#     description: "a short summary for a new release's notes; omitted, the tag's annotation is used. ignored when the release exists"
#
# when:        you have tagged and pushed a version and need to publish its release files
# timeout:     900
# stdout:      the files and their sums, whether the release was created or updated (and whether a draft was published), its URL, and what happened to the tap
# ---

import argparse
import fcntl
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time

from collections.abc import Iterator
from contextlib      import contextmanager
from dataclasses     import dataclass
from pathlib         import Path
from typing          import Self

sys.path.insert(0, str(Path(__file__).absolute().parent.parent / "safe-scripts"))

from _git        import TRAILER, git_ok, git_out, github_repo, microspace_root
from _stage_gate import require_item_in_doing


SUMS          = "SHA256SUMS"
TAP_ENV       = "FX_HOMEBREW_TAP"
TAP_WAIT_ENV  = "FX_HOMEBREW_TAP_WAIT"
TAP_LOCK      = "publish-release.lock"
TAP_WAIT      = 300.0
TAP_PUSHES    = 4
GH_RETRY_422  = "ReleaseAsset.name already exists"

URL          = re.compile(r'^\s*url "([^"]+)"', re.MULTILINE)
VERSION_LINE = re.compile(r'^(\s*version )"[^"]*"', re.MULTILINE)
SHA_LINE     = re.compile(r'^(\s*sha256 )"[0-9a-f]{64}"', re.MULTILINE)

VERSION = re.compile(r"\d+\.\d+\.\d+(?:-[0-9A-Za-z.]+)?")

type Tag  = str
type Repo = str


@dataclass(frozen=True)
class Existing:
    """
    A release already on GitHub for the tag
    """
    draft:      bool
    prerelease: bool


@dataclass(frozen=True)
class Release:
    tag:   Tag
    repo:  Repo
    files: list[Path]

    @classmethod
    def from_args(cls, version: str, assets: str) -> Self:
        tag = f"v{version}"
        require_pushed(tag)
        return cls(tag=tag, repo=github_repo(), files=asset_files(assets))


def main() -> int:
    args    = parse_args()
    require_item_in_doing(args.item, "publish", "publish-release", allow_none=False)
    release = Release.from_args(args.version, args.assets)
    gh      = gh_path()

    sums  = write_sums(release.files)
    files = [*release.files, release.files[0].parent / SUMS]

    existing   = find_release(gh, release)
    prerelease = "-" in args.version or (existing is not None and existing.prerelease)

    if existing is None:
        existing = create_release(gh, release, args.notes or annotation(release.tag), files)

        if existing is None:
            print(f"created the release {release.tag} of {release.repo}")
        else:
            prerelease = "-" in args.version or existing.prerelease

    if existing is not None:
        run(gh, "release", "upload", release.tag, "--repo", release.repo, "--clobber", "--", *map(str, files))
        print(f"updated the release {release.tag} of {release.repo}")

        if existing.draft:
            publish_draft(gh, release, args.version, prerelease)

    run(gh, "release", "view", release.tag, "--repo", release.repo, "--json", "url", "--jq", ".url")

    tap  = setting(args.tap, TAP_ENV, "tap")
    wait = setting(args.tap_wait, TAP_WAIT_ENV, "tap-wait")
    update_tap(release.repo, args.version, sums, prerelease, tap, float(wait) if wait is not None else TAP_WAIT)
    return 0


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="publish-release")
    parser.add_argument("--item")
    parser.add_argument("--version", required=True, type=version_arg)
    parser.add_argument("--assets",  required=True)
    parser.add_argument("--notes")
    parser.add_argument("--tap")
    parser.add_argument("--tap-wait", type=float)
    return parser.parse_args()


def setting(option: object, variable: str, name: str) -> str | None:
    """
    An option's value, else the old environment variable's, with one deprecation line
    """
    if option is not None:
        return str(option)

    if (value := os.environ.get(variable)) is not None:
        print(f"{variable} is deprecated: pass the {name} option instead", file=sys.stderr)

    return value


def version_arg(raw: str) -> str:
    if not VERSION.fullmatch(raw):
        raise argparse.ArgumentTypeError(f"expected a version like 1.4.0, without the v; got {raw!r}")
    return raw


def require_pushed(tag: Tag) -> None:
    """
    The tag must exist here and on origin, naming the same object, so the release is of what was pushed
    """
    if not git_ok("rev-parse", "--verify", "--quiet", f"refs/tags/{tag}"):
        raise SystemExit(f"ERROR: there is no tag {tag}; tag the release first")

    local  = git_out("rev-parse", f"refs/tags/{tag}").strip()
    remote = git_out("ls-remote", "--tags", "origin", f"refs/tags/{tag}").split()

    if not remote or remote[0] != local:
        raise SystemExit(f"ERROR: the tag {tag} is not pushed to origin; push it first")


def asset_files(assets: str) -> list[Path]:
    """
    The files to publish: the directory must be inside the microspace, outside any hidden directory, and hold only regular files
    """
    root      = microspace_root().resolve()
    directory = (root / assets).resolve()

    if not directory.is_relative_to(root) or directory == root:
        raise SystemExit(f"ERROR: {assets!r} is not a directory inside the microspace")

    if any(part.startswith(".") for part in directory.relative_to(root).parts):
        raise SystemExit(f"ERROR: {assets!r} is inside a hidden directory")

    if not directory.is_dir():
        raise SystemExit(f"ERROR: {assets!r} is not a directory")

    entries = sorted(p for p in directory.iterdir() if p.name != SUMS)

    if odd := [p.name for p in entries if p.is_symlink() or not p.is_file() or p.name.startswith(".")]:
        raise SystemExit(f"ERROR: {assets!r} holds more than regular files: {', '.join(odd)}")

    if not entries:
        raise SystemExit(f"ERROR: {assets!r} is empty; there is nothing to publish")

    return entries


def annotation(tag: Tag) -> str:
    """
    The tag's message, which gh's own --notes-from-tag can't read when given --repo
    """
    return git_out("for-each-ref", "--format=%(contents)", f"refs/tags/{tag}").strip() or tag


def write_sums(files: list[Path]) -> dict[str, str]:
    sums  = {f.name: hashlib.sha256(f.read_bytes()).hexdigest() for f in files}
    lines = [f"{sha}  {name}\n" for name, sha in sums.items()]
    (files[0].parent / SUMS).write_text("".join(lines), encoding="utf-8")
    print("".join(lines), end="")
    return sums


def update_tap(repo: Repo, version: str, sums: dict[str, str], prerelease: bool, tap_option: str | None, wait: float) -> None:
    """
    Write the release's version and SHA-256 into the tap's formulae and casks for this repo, then commit and push
    """
    if prerelease:
        print(f"{version} is a pre-release: the tap is left alone")
        return

    if (tap := find_tap(tap_option)) is None:
        print("no homebrew tap found: the tap is left alone")
        return

    with tap_lock(tap, wait):
        print(publish_to_tap(tap, repo, version, sums))


def publish_to_tap(tap: Path, repo: Repo, version: str, sums: dict[str, str]) -> str:
    """
    Under the tap's lock: bring the tap up to date, edit, commit and push; when another machine pushed first, drop our commit and go round again
    """
    for _ in range(TAP_PUSHES):
        if tap_git(tap, "status", "--porcelain", "--untracked-files=no"):
            raise tap_error(f"{tap} has uncommitted changes")

        tap_git(tap, "pull", "--ff-only", "--quiet")

        homepage = f'homepage "https://github.com/{repo}"'
        changes  = {
            path: updated_text(path, version, sums)
            for path in sorted((*tap.glob("Formula/*.rb"), *tap.glob("Casks/*.rb")))
            if homepage in path.read_text(encoding="utf-8")
        }

        if not changes:
            return f"the tap has nothing for {repo}"

        for path, text in changes.items():
            path.write_text(text, encoding="utf-8")

        tap_git(tap, "add", "--", *map(str, changes))

        if not tap_git(tap, "status", "--porcelain", "--untracked-files=no"):
            return f"the tap already holds {version} of {repo}"

        tap_git(tap, "commit", "--quiet", "--message", f"{repo.split('/')[1]} {version}", "--message", TRAILER)

        if tap_run(tap, "push", "--quiet").returncode == 0:
            return f"updated the tap: {', '.join(p.name for p in changes)} to {version}"

        tap_git(tap, "reset", "--hard", "--quiet", "HEAD~1")

    raise tap_error(f"{TAP_PUSHES} pushes in a row were refused")


@contextmanager
def tap_lock(tap: Path, wait: float) -> Iterator[None]:
    """
    Hold the tap's lock, so releases of several repos at once update it one after the other; waits, then gives up
    """
    deadline = time.monotonic() + wait
    waiting  = False

    with (tap / ".git" / TAP_LOCK).open("a") as lock:
        while True:
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except BlockingIOError:
                if time.monotonic() >= deadline:
                    raise tap_error("another release held the tap's lock for too long") from None

                if not waiting:
                    print("waiting for another release to finish with the tap", flush=True)
                    waiting = True

                time.sleep(0.1)

        yield


def find_tap(override: str | None) -> Path | None:
    if override is not None:
        if not override:
            return None

        if not (Path(override) / ".git").exists():
            raise tap_error(f"the tap option names {override}, which is not a git checkout")

        return Path(override)

    parents    = microspace_root().resolve().parents
    candidates = (parent / name for parent in parents for name in ("homebrew-tap", "tools/homebrew-tap"))
    return next((c for c in candidates if (c / ".git").exists()), None)


def updated_text(path: Path, version: str, sums: dict[str, str]) -> str:
    """
    The formula or cask with its version and SHA-256 set for the asset its url names
    """
    text = path.read_text(encoding="utf-8")

    if (url := URL.search(text)) is None:
        raise tap_error(f"{path.name} has no url")

    asset = url.group(1).replace("#{version}", version).rsplit("/", 1)[-1]

    if asset not in sums:
        raise tap_error(f"{path.name} names {asset}, which the release doesn't hold")

    text = VERSION_LINE.sub(rf'\g<1>"{version}"', text, count=1)
    return SHA_LINE.sub(rf'\g<1>"{sums[asset]}"', text, count=1)


def tap_run(tap: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(["git", "-C", str(tap), *args], check=False, text=True, capture_output=True)


def tap_git(tap: Path, *args: str) -> str:
    result = tap_run(tap, *args)

    if result.returncode != 0:
        sys.stderr.write(result.stderr)
        raise tap_error(f"git {args[0]} failed in {tap}")

    return result.stdout.strip()


def tap_error(reason: str) -> SystemExit:
    return SystemExit(f"ERROR: the release is published, but the tap is not updated: {reason}")


def gh_path() -> str:
    if found := shutil.which("gh"):
        return found

    raise SystemExit("ERROR: the gh command isn't installed")


def publish_draft(gh: str, release: Release, version: str, prerelease: bool) -> None:
    """
    Undraft a release an interrupted run left behind
    """
    mark, how = latest_decision(gh, release, version, prerelease)

    run(gh, "release", "edit", release.tag, "--repo", release.repo, "--draft=false", *(["--latest"] if mark else []))
    print(f"the release {release.tag} was a draft: published it, {how}")


def latest_decision(gh: str, release: Release, version: str, prerelease: bool) -> tuple[bool, str]:
    """
    Whether to mark the release latest: never a pre-release, and never over a newer latest (a re-run for an old version must not move latest back)
    """
    if prerelease:
        return False, "as a pre-release (not marked latest)"

    if (current := view_release(gh, release.repo, None, "tagName", "the latest release")) is None:
        return True, "and marked it latest (there was none)"

    latest = str(current["tagName"])

    if (ours := version_key(version)) is None or (theirs := version_key(latest.removeprefix("v"))) is None:
        return False, f"not marked latest: couldn't compare it with the latest release {latest}"

    if theirs > ours:
        return False, f"not marked latest: {latest} is newer"

    return True, "and marked it latest"


def version_key(version: str) -> tuple[int, ...] | None:
    return tuple(int(part) for part in version.split("-")[0].split(".")) if VERSION.fullmatch(version) else None


def find_release(gh: str, release: Release) -> Existing | None:
    found = view_release(gh, release.repo, release.tag, "tagName,isDraft,isPrerelease", f"whether the release {release.tag} exists")

    if found is None or found["tagName"] != release.tag:
        return None

    return Existing(draft=found["isDraft"], prerelease=found["isPrerelease"])


def view_release(gh: str, repo: Repo, tag: Tag | None, fields: str, what: str) -> dict[str, object] | None:
    """
    gh release view as JSON, for a tag or, without one, the latest release; None when there is no such release
    """
    result = subprocess.run(
        [gh, "release", "view", *([tag] if tag else []), "--repo", repo, "--json", fields],
        cwd            = microspace_root(),
        check          = False,
        text           = True,
        capture_output = True,
    )

    if result.returncode == 0:
        return json.loads(result.stdout)

    if "not found" in result.stderr:
        return None

    sys.stderr.write(result.stderr)
    raise SystemExit(f"ERROR: couldn't tell {what}")


def create_release(gh: str, release: Release, notes: str, files: list[Path]) -> Existing | None:
    """
    Create the release; None when created, else the release found after gh's own upload retry met the asset and deleted its draft (HTTP 422)
    """
    command = [gh, "release", "create", release.tag, "--repo", release.repo, "--verify-tag", "--title", release.tag, "--notes", notes, "--", *map(str, files)]
    result  = subprocess.run(command, cwd=microspace_root(), check=False, text=True, stderr=subprocess.PIPE)
    sys.stderr.write(result.stderr)

    if result.returncode == 0:
        return None

    if GH_RETRY_422 not in result.stderr:
        raise SystemExit(f"ERROR: {' '.join(command[1:4])} failed")

    print(f"gh's own upload retry met the asset and deleted the draft of {release.tag} (HTTP 422): looking for the release, then rerunning once")

    if (found := find_release(gh, release)) is not None:
        return found

    run(*command)
    return None


def run(*command: str) -> None:
    if subprocess.run(command, cwd=microspace_root(), check=False).returncode != 0:
        raise SystemExit(f"ERROR: {' '.join(command[1:4])} failed")


if __name__ == "__main__":
    raise SystemExit(main())
