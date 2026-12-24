# ---
# description: git fetch --prune origin, then show ahead/behind status (network op, unsandboxed). Acts on the checkout you are in (a worktree, or the main checkout), and its first line of output says which.
# args:        []
# when:        you need to see what origin has, or whether the branch is ahead or behind
# timeout:     120
# stdout:      the fetch output plus a `git status -sb` summary line
# ---

from _git import git, follow_caller


def main() -> int:
    follow_caller()
    git("fetch",  "--prune", "origin")
    git("status", "-sb"              )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
