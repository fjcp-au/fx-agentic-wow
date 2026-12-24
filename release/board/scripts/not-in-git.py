#!/usr/bin/env -S uv run --script
"""
What under ~/Development would be lost if the folder were left out of the backups (item 222117).
Usage: not-in-git.py [--root DIR] [--out FILE]
"""

import argparse
import subprocess
import sys
from collections     import Counter
from collections.abc import Sequence
from dataclasses     import dataclass, field
from enum            import Enum
from pathlib         import Path, PurePosixPath
from typing          import Self


type Count     = int
type LocalSort = str

REBUILDABLE_DIRS: frozenset[str] = frozenset({
    "tmp", "target", ".build", "build", "DerivedData", ".venv", "node_modules", "__pycache__",
    ".pytest_cache", ".ruff_cache", ".mypy_cache", ".swiftpm", "worktrees",
})
SCRATCH_DIRS:     frozenset[str] = frozenset({"claude", "transfer", "convos"})
REBUILDABLE_FILES:    frozenset[str] = frozenset({".DS_Store", ".coverage", "_version.py"})
REBUILDABLE_SUFFIXES: frozenset[str] = frozenset({".pyc", ".o", ".d", ".rlib", ".lock", ".tmp", ".log"})
OLD_HARNESS_DIRS:     frozenset[str] = frozenset({".fx-micro-agent", "xdg"})
CODE_NAMES:           frozenset[str] = frozenset({"Makefile", "Dockerfile", "Justfile"})
CODE_SUFFIXES:        frozenset[str] = frozenset({
    ".rs", ".py", ".swift", ".sh", ".zsh", ".toml", ".md", ".json", ".yaml", ".yml", ".c", ".h",
    ".m", ".js", ".ts", ".html", ".css", ".svg", ".plist", ".entitlements", ".xcconfig", ".ino",
})


class Kind(Enum):
    REBUILDABLE = "rebuildable"
    LOCAL       = "local state"
    CODE        = "looks like code"
    OTHER       = "other"


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="What under ~/Development is not in git")
    parser.add_argument("--root", type=Path, default=Path.home() / "Development")
    parser.add_argument("--out",  type=Path, help="write the markdown report here instead of stdout")
    args   = parser.parse_args(argv)
    report = Report.from_root(args.root.resolve())
    if args.out:
        args.out.write_text(report.to_markdown(), encoding="utf-8")
        print(f"wrote {args.out}: {len(report.flagged)} flagged, {len(report.repo_notes)} repo notes")
    else:
        sys.stdout.write(report.to_markdown())


@dataclass
class Report:
    root:       Path
    flagged:    list[tuple[Path, Kind]] = field(default_factory=list)
    local:      Counter[LocalSort]      = field(default_factory=Counter)
    rebuild:    Count                   = 0
    repo_notes: list[tuple[Path, str]]  = field(default_factory=list)

    @classmethod
    def from_root(cls, root: Path) -> Self:
        report = cls(root)
        report.walk(root)
        return report

    def walk(self, folder: Path) -> None:
        """
        Scan each repo found; a file outside every repo is not in git.
        """
        if (folder / ".git").exists():
            self.scan_repo(folder)
            return
        for child in sorted(folder.iterdir()):
            match child:
                case _ if child.is_symlink():                                          pass
                case _ if child.is_dir() and child.name in REBUILDABLE_DIRS:            self.rebuild += 1
                case _ if child.is_dir():                                               self.walk(child)
                case _:                                                                 self.add(child, PurePosixPath(self.rel(child)))

    def scan_repo(self, repo: Path) -> None:
        """
        Untracked and ignored paths (folders collapsed), then work that no remote has.
        """
        status = git(repo, "status", "--porcelain=v1", "-z", "--ignored=matching", "--untracked-files=normal")
        for entry in filter(None, status.split("\0")):
            if entry[:2] in ("??", "!!"):
                inner = entry[3:].rstrip("/")
                self.add(repo / inner, PurePosixPath(repo.name, inner))
        self.repo_notes.extend((repo, note) for note in repo_notes(repo))

    def add(self, path: Path, rel: PurePosixPath) -> None:
        kind, sort = classify(rel)
        match kind:
            case Kind.REBUILDABLE: self.rebuild += 1
            case Kind.LOCAL:       self.local[sort] += 1
            case _:                self.flagged.append((path, kind))

    def rel(self, path: Path) -> str:
        return path.relative_to(self.root).as_posix()

    def to_markdown(self) -> str:
        lines = [f"# Not in git under {self.root}", "", "", "## Repos with work on no remote", ""]
        lines += [f"- `{self.rel(repo)}`: {note}" for repo, note in self.repo_notes] or ["- none"]
        for kind in (Kind.CODE, Kind.OTHER):
            paths  = [path for path, flagged in self.flagged if flagged is kind]
            lines += ["", "", f"## Not in git, {kind.value} ({len(paths)})", ""]
            lines += [f"- `{self.rel(path)}`" for path in paths] or ["- none"]
        lines += ["", "", "## Known local state, not in git (left out of the backups too)", ""]
        lines += [f"- {sort}: {count} paths" for sort, count in sorted(self.local.items())] or ["- none"]
        lines += [f"- rebuildable, skipped: {self.rebuild} paths", ""]
        return "\n".join(lines)


def repo_notes(repo: Path) -> list[str]:
    if not git(repo, "remote").strip():
        return ["no remote"]
    unpushed = git(repo, "log", "--branches", "--not", "--remotes", "--oneline").splitlines()
    stashes  = git(repo, "stash", "list").splitlines()
    return [note for count, note in ((len(unpushed), f"{len(unpushed)} commits on no remote"), (len(stashes), f"{len(stashes)} stashes")) if count]


def classify(path: PurePosixPath) -> tuple[Kind, LocalSort]:
    """
    Sort one path that no repo tracks; for local state, say which sort.
    """
    if sort := local_state(path):                                                   return Kind.LOCAL, sort
    if any(part in REBUILDABLE_DIRS or part.startswith("pytest-of-") for part in path.parts): return Kind.REBUILDABLE, ""
    if path.name in REBUILDABLE_FILES or path.suffix in REBUILDABLE_SUFFIXES:       return Kind.REBUILDABLE, ""
    if path.name in CODE_NAMES or path.suffix in CODE_SUFFIXES:                     return Kind.CODE, ""
    return Kind.OTHER, ""


def local_state(path: PurePosixPath) -> LocalSort | None:
    parts  = path.parts
    config = ".microspace" in parts or ".macrospace" in parts
    match path:
        case _ if any(part.endswith(".agent") for part in parts) and "conversation" in parts: return "agent conversations"
        case _ if any(part.endswith(".agent") for part in parts):                            return "agent state"
        case _ if "z_archive" in parts:                                                      return "archived agents"
        case _ if any(part in OLD_HARNESS_DIRS for part in parts):                           return "old harness state"
        case _ if ".claude" in parts:                                                        return "Claude scratch"
        case _ if ".microbox" in parts:                                                      return "microbox lock"
        case _ if config and SCRATCH_DIRS & set(parts):                                      return "microspace scratch"
        case _ if config and "mail" in parts:                                                return "macromail"
        case _ if config and "agents" in parts:                                              return "agent histories (old store)"
        case _ if "secrets" in parts:                                                        return "secrets"
        case _ if any(".local" in part for part in parts):                                   return ".local files"
        case _:                                                                              return None


def git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, check=False).stdout


if __name__ == "__main__":  # pragma: no cover
    main()
